
import argparse
import csv
import json
import random
import time
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn as nn
from PIL import Image, ImageFile
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms, models
from torchvision.models import MobileNet_V3_Small_Weights

from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    accuracy_score,
    f1_score
)


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

RANDOM_SEED = 42
BATCH_SIZE = 8
EPOCHS = 10
IMAGE_SIZE = 224
LEARNING_RATE = 0.001
NUM_WORKERS = 0
PROGRESS_INTERVAL = 50

ROOT_DIR = Path(__file__).resolve().parents[2]

DATASET_DIR = ROOT_DIR / "datasets" / "waste" / "combined_split_v1"

TRAIN_DIR = DATASET_DIR / "train"
VALID_DIR = DATASET_DIR / "validation"
SPLIT_MANIFEST = DATASET_DIR / "split_manifest.csv"

MODEL_DIR = ROOT_DIR / "ml" / "trained_models"
OUTPUT_DIR = (
    ROOT_DIR / "ml" / "waste_classification" /
    "outputs" / "grouped_training"
)

MODEL_PATH = MODEL_DIR / "waste_mobilenetv3_grouped.pth"

EXPECTED_CLASSES = [
    "cardboard",
    "e_waste",
    "glass",
    "metal",
    "organic",
    "paper",
    "plastic",
    "textile",
    "trash"
]

ImageFile.LOAD_TRUNCATED_IMAGES = False

random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)
torch.manual_seed(RANDOM_SEED)

device = torch.device("cpu")

torch.set_num_threads(4)

MODEL_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 2. DATA TRANSFORMS
# --------------------------------------------------

# Phone photos rarely look like a centred dataset crop: the item is
# off-centre, framed at an angle, unevenly lit, slightly blurred and often
# not square. These augmentations imitate that so the model generalises to
# camera pictures instead of memorising the dataset's clean framing.
train_transform = transforms.Compose([
    transforms.RandomResizedCrop(
        IMAGE_SIZE,
        scale=(0.60, 1.0),
        ratio=(0.75, 1.3333),
        interpolation=transforms.InterpolationMode.BICUBIC
    ),
    transforms.RandomHorizontalFlip(),
    transforms.RandomApply(
        [transforms.RandomRotation(
            20,
            interpolation=transforms.InterpolationMode.BILINEAR
        )],
        p=0.5
    ),
    transforms.RandomPerspective(distortion_scale=0.15, p=0.3),
    transforms.RandomApply(
        [transforms.ColorJitter(
            brightness=0.35,
            contrast=0.35,
            saturation=0.30,
            hue=0.03
        )],
        p=0.8
    ),
    transforms.RandomApply(
        [transforms.GaussianBlur(kernel_size=5, sigma=(0.1, 1.6))],
        p=0.25
    ),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    ),
    transforms.RandomErasing(p=0.2, scale=(0.02, 0.08))
])

valid_transform = transforms.Compose([
    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])


# --------------------------------------------------
# 3. DATASET CLASS
# --------------------------------------------------

class WasteDataset(Dataset):

    def __init__(self, root_dir, class_names, transform=None):

        self.root_dir = Path(root_dir)
        self.class_names = class_names
        self.class_to_index = {
            name: index
            for index, name in enumerate(class_names)
        }

        self.transform = transform
        self.samples = []

        extensions = {".jpg", ".jpeg", ".png", ".webp"}

        for category in class_names:

            category_dir = self.root_dir / category

            if not category_dir.is_dir():
                raise FileNotFoundError(
                    f"Missing category folder: {category_dir}"
                )

            for image_path in sorted(category_dir.rglob("*")):

                if (
                    image_path.is_file()
                    and image_path.suffix.lower() in extensions
                ):
                    self.samples.append((
                        image_path,
                        self.class_to_index[category]
                    ))

        if not self.samples:
            raise RuntimeError(
                f"No images found in {self.root_dir}"
            )

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, index):

        image_path, label = self.samples[index]

        with Image.open(image_path) as source:
            image = source.convert("RGB")

        if self.transform:
            image = self.transform(image)

        return image, label


# --------------------------------------------------
# 4. VALIDATE DATASET AND MANIFEST
# --------------------------------------------------

def validate_dataset():

    print("\nChecking grouped dataset...", flush=True)

    if not TRAIN_DIR.is_dir() or not VALID_DIR.is_dir():
        raise FileNotFoundError(
            "Train or validation directory is missing."
        )

    if not SPLIT_MANIFEST.is_file():
        raise FileNotFoundError(
            f"Split manifest missing: {SPLIT_MANIFEST}"
        )

    with open(
        SPLIT_MANIFEST,
        newline="",
        encoding="utf-8-sig"
    ) as file:
        rows = list(csv.DictReader(file))

    if len(rows) != 8062:
        raise RuntimeError(
            f"Expected 8062 manifest rows, found {len(rows)}"
        )

    train_count = sum(
        1 for row in rows if row["split"] == "train"
    )

    valid_count = sum(
        1 for row in rows if row["split"] == "validation"
    )

    if train_count != 6450 or valid_count != 1612:
        raise RuntimeError(
            f"Unexpected split counts: train={train_count}, "
            f"validation={valid_count}"
        )

    train_groups = {
        row["group_id"]
        for row in rows
        if row["split"] == "train"
    }

    valid_groups = {
        row["group_id"]
        for row in rows
        if row["split"] == "validation"
    }

    if train_groups & valid_groups:
        raise RuntimeError(
            "Perceptual group leakage detected."
        )

    print("Manifest entries:", len(rows))
    print("Training entries:", train_count)
    print("Validation entries:", valid_count)
    print("Perceptual group overlap:", 0)

    return rows


# --------------------------------------------------
# 5. TRAINING AND VALIDATION
# --------------------------------------------------

def run_training_epoch(model, loader, criterion, optimizer):

    model.train()

    total_loss = 0.0
    correct = 0
    total = 0

    for batch_index, (images, targets) in enumerate(loader, 1):

        images = images.to(device)
        targets = targets.to(device)

        optimizer.zero_grad(set_to_none=True)

        outputs = model(images)
        loss = criterion(outputs, targets)

        loss.backward()
        optimizer.step()

        total_loss += loss.item() * images.size(0)

        predictions = outputs.argmax(dim=1)

        correct += (predictions == targets).sum().item()
        total += targets.size(0)

        if batch_index % PROGRESS_INTERVAL == 0:
            print(
                f"  Training batches: {batch_index}/{len(loader)}",
                flush=True
            )

    return total_loss / total, correct / total


def evaluate(model, loader, criterion):

    model.eval()

    total_loss = 0.0
    correct = 0
    total = 0

    all_predictions = []
    all_targets = []

    with torch.no_grad():

        for images, targets in loader:

            images = images.to(device)
            targets = targets.to(device)

            outputs = model(images)
            loss = criterion(outputs, targets)

            predictions = outputs.argmax(dim=1)

            total_loss += loss.item() * images.size(0)
            correct += (predictions == targets).sum().item()
            total += targets.size(0)

            all_predictions.extend(
                predictions.cpu().numpy().tolist()
            )

            all_targets.extend(
                targets.cpu().numpy().tolist()
            )

    return (
        total_loss / total,
        correct / total,
        all_targets,
        all_predictions
    )


# --------------------------------------------------
# 6. COMMAND LINE OPTIONS
# --------------------------------------------------

def parse_args():

    parser = argparse.ArgumentParser(
        description="Train the grouped waste classifier."
    )

    parser.add_argument("--epochs", type=int, default=EPOCHS)
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE)
    parser.add_argument("--lr", type=float, default=LEARNING_RATE)

    parser.add_argument(
        "--unfreeze",
        type=int,
        default=0,
        help=(
            "Number of final MobileNetV3 feature blocks to fine-tune. "
            "0 keeps the backbone frozen (the original, faster setup); "
            "3-6 adapts the features themselves and gives noticeably "
            "better accuracy on real photos."
        )
    )

    parser.add_argument(
        "--output",
        type=str,
        default=str(MODEL_PATH),
        help=(
            "Checkpoint path. Point this at a new file (for example "
            "waste_mobilenetv3_grouped_v2.pth) so the working model is "
            "not overwritten while a better one is still training."
        )
    )

    return parser.parse_args()


# --------------------------------------------------
# 7. MAIN
# --------------------------------------------------

def main():

    args = parse_args()

    epochs = args.epochs
    batch_size = args.batch_size
    output_path = Path(args.output)

    start_time = time.time()

    print("=" * 60)
    print("CIRCUVIA AI - GROUPED WASTE CLASSIFICATION TRAINING")
    print("=" * 60)

    print("Device:", device)
    print("Dataset:", DATASET_DIR)
    print("Batch size:", batch_size)
    print("Epochs:", epochs)
    print("Image size:", IMAGE_SIZE)
    print("Unfrozen feature blocks:", args.unfreeze)
    print("Output checkpoint:", output_path)

    validate_dataset()

    train_dataset = WasteDataset(
        TRAIN_DIR,
        EXPECTED_CLASSES,
        train_transform
    )

    valid_dataset = WasteDataset(
        VALID_DIR,
        EXPECTED_CLASSES,
        valid_transform
    )

    if len(train_dataset) != 6450:
        raise RuntimeError(
            f"Expected 6450 training images, found {len(train_dataset)}"
        )

    if len(valid_dataset) != 1612:
        raise RuntimeError(
            f"Expected 1612 validation images, found {len(valid_dataset)}"
        )

    print("\nTraining category distribution:")

    train_counts = Counter(
        EXPECTED_CLASSES[label]
        for _, label in train_dataset.samples
    )

    valid_counts = Counter(
        EXPECTED_CLASSES[label]
        for _, label in valid_dataset.samples
    )

    for category in EXPECTED_CLASSES:
        print(
            f"{category:12} "
            f"train={train_counts[category]:4} "
            f"validation={valid_counts[category]:4}"
        )

    train_loader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True,
        num_workers=NUM_WORKERS,
        pin_memory=False
    )

    valid_loader = DataLoader(
        valid_dataset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=NUM_WORKERS,
        pin_memory=False
    )

    # --------------------------------------------------
    # LOAD MODEL
    # --------------------------------------------------

    print("\nLoading MobileNetV3-Small pretrained weights...")

    weights = MobileNet_V3_Small_Weights.DEFAULT

    model = models.mobilenet_v3_small(weights=weights)

    for parameter in model.features.parameters():
        parameter.requires_grad = False

    blocks = list(model.features.children())
    unfrozen_blocks = blocks[-args.unfreeze:] if args.unfreeze > 0 else []

    # Fine-tuning the last feature blocks adapts the backbone to real
    # photos instead of reusing features learned for clean dataset crops.
    for block in unfrozen_blocks:
        for parameter in block.parameters():
            parameter.requires_grad = True

    input_features = model.classifier[3].in_features

    model.classifier[3] = nn.Linear(
        input_features,
        len(EXPECTED_CLASSES)
    )

    model = model.to(device)

    criterion = nn.CrossEntropyLoss()

    parameter_groups = [
        {
            "params": [
                parameter
                for parameter in model.classifier.parameters()
                if parameter.requires_grad
            ],
            "lr": args.lr
        }
    ]

    if unfrozen_blocks:
        parameter_groups.append({
            "params": [
                parameter
                for block in unfrozen_blocks
                for parameter in block.parameters()
            ],
            "lr": args.lr / 10.0
        })

    optimizer = torch.optim.AdamW(
        parameter_groups,
        weight_decay=1e-4
    )

    # --------------------------------------------------
    # TRAIN
    # --------------------------------------------------

    history = {
        "train_loss": [],
        "train_accuracy": [],
        "validation_loss": [],
        "validation_accuracy": []
    }

    best_accuracy = -1.0
    best_epoch = 0

    for epoch in range(epochs):

        epoch_start = time.time()

        print(
            f"\nEpoch [{epoch + 1}/{epochs}]",
            flush=True
        )

        train_loss, train_accuracy = run_training_epoch(
            model,
            train_loader,
            criterion,
            optimizer
        )

        valid_loss, valid_accuracy, _, _ = evaluate(
            model,
            valid_loader,
            criterion
        )

        history["train_loss"].append(train_loss)
        history["train_accuracy"].append(train_accuracy)
        history["validation_loss"].append(valid_loss)
        history["validation_accuracy"].append(valid_accuracy)

        print(
            f"Train Loss: {train_loss:.4f} | "
            f"Train Accuracy: {train_accuracy:.4f}"
        )

        print(
            f"Validation Loss: {valid_loss:.4f} | "
            f"Validation Accuracy: {valid_accuracy:.4f}"
        )

        print(
            f"Epoch time: {(time.time() - epoch_start) / 60:.2f} minutes",
            flush=True
        )

        if valid_accuracy > best_accuracy:

            best_accuracy = valid_accuracy
            best_epoch = epoch + 1

            torch.save(
                {
                    "model_state_dict": model.state_dict(),
                    "class_names": EXPECTED_CLASSES,
                    "image_size": IMAGE_SIZE,
                    "architecture": "mobilenet_v3_small",
                    "dataset": "combined_split_v1",
                    "best_epoch": best_epoch,
                    "best_validation_accuracy": best_accuracy,
                    "unfrozen_feature_blocks": args.unfreeze,
                    "camera_augmentation": True
                },
                output_path
            )

            print("Best grouped model checkpoint saved.", flush=True)

    # --------------------------------------------------
    # FINAL EVALUATION
    # --------------------------------------------------

    print("\nLoading best grouped model for final evaluation...")

    checkpoint = torch.load(
        output_path,
        map_location=device,
        weights_only=True
    )

    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    valid_loss, valid_accuracy, targets, predictions = evaluate(
        model,
        valid_loader,
        criterion
    )

    report = classification_report(
        targets,
        predictions,
        labels=list(range(len(EXPECTED_CLASSES))),
        target_names=EXPECTED_CLASSES,
        zero_division=0
    )

    macro_f1 = f1_score(
        targets,
        predictions,
        average="macro",
        zero_division=0
    )

    weighted_f1 = f1_score(
        targets,
        predictions,
        average="weighted",
        zero_division=0
    )

    print("\nFINAL CLASSIFICATION REPORT")
    print("=" * 60)
    print(report)

    matrix = confusion_matrix(
        targets,
        predictions,
        labels=list(range(len(EXPECTED_CLASSES)))
    )

    plt.figure(figsize=(10, 8))
    plt.imshow(matrix, interpolation="nearest")
    plt.title("CIRCUVIA AI - Grouped Waste Classification")
    plt.xlabel("Predicted Category")
    plt.ylabel("Actual Category")

    plt.xticks(
        range(len(EXPECTED_CLASSES)),
        EXPECTED_CLASSES,
        rotation=45,
        ha="right"
    )

    plt.yticks(
        range(len(EXPECTED_CLASSES)),
        EXPECTED_CLASSES
    )

    for i in range(len(EXPECTED_CLASSES)):
        for j in range(len(EXPECTED_CLASSES)):
            plt.text(
                j, i, matrix[i, j],
                ha="center",
                va="center"
            )

    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "grouped_confusion_matrix.png", dpi=150)
    plt.close()

    plt.figure(figsize=(10, 5))

    plt.plot(
        range(1, epochs + 1),
        history["train_accuracy"],
        label="Training Accuracy"
    )

    plt.plot(
        range(1, epochs + 1),
        history["validation_accuracy"],
        label="Validation Accuracy"
    )

    plt.xlabel("Epoch")
    plt.ylabel("Accuracy")
    plt.title("Grouped Dataset Training Accuracy")
    plt.legend()
    plt.tight_layout()

    plt.savefig(OUTPUT_DIR / "grouped_accuracy_graph.png", dpi=150)
    plt.close()

    plt.figure(figsize=(10, 5))

    plt.plot(
        range(1, epochs + 1),
        history["train_loss"],
        label="Training Loss"
    )

    plt.plot(
        range(1, epochs + 1),
        history["validation_loss"],
        label="Validation Loss"
    )

    plt.xlabel("Epoch")
    plt.ylabel("Loss")
    plt.title("Grouped Dataset Training Loss")
    plt.legend()
    plt.tight_layout()

    plt.savefig(OUTPUT_DIR / "grouped_loss_graph.png", dpi=150)
    plt.close()

    metrics = {
        "dataset": "combined_split_v1",
        "architecture": "mobilenet_v3_small",
        "device": str(device),
        "image_size": IMAGE_SIZE,
        "batch_size": batch_size,
        "epochs": epochs,
        "unfrozen_feature_blocks": args.unfreeze,
        "best_epoch": best_epoch,
        "best_validation_accuracy": best_accuracy,
        "final_validation_accuracy": accuracy_score(
            targets, predictions
        ),
        "validation_loss": valid_loss,
        "macro_f1": macro_f1,
        "weighted_f1": weighted_f1,
        "training_images": len(train_dataset),
        "validation_images": len(valid_dataset),
        "categories": EXPECTED_CLASSES,
        "history": history,
        "elapsed_minutes": round(
            (time.time() - start_time) / 60, 2
        )
    }

    with open(
        OUTPUT_DIR / "grouped_training_metrics.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(metrics, file, indent=4)

    with open(
        OUTPUT_DIR / "grouped_classification_report.txt",
        "w",
        encoding="utf-8"
    ) as file:
        file.write(report)

    print("\n" + "=" * 60)
    print("GROUPED WASTE CLASSIFICATION TRAINING COMPLETED")
    print("=" * 60)
    print("Best epoch:", best_epoch)
    print("Best validation accuracy:", round(best_accuracy, 4))
    print("Macro F1:", round(macro_f1, 4))
    print("Weighted F1:", round(weighted_f1, 4))
    print("Training time (minutes):", metrics["elapsed_minutes"])
    print("New model:", output_path)
    print("Evaluation outputs:", OUTPUT_DIR)


if __name__ == "__main__":
    main()
