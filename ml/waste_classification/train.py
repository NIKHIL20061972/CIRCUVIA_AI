
import json
import random
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader, Subset
from torchvision import datasets, transforms, models
from torchvision.models import MobileNet_V3_Small_Weights

from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix


# -------------------------------
# 1. Configuration
# -------------------------------

RANDOM_SEED = 42
BATCH_SIZE = 16
EPOCHS = 10
IMAGE_SIZE = 224
LEARNING_RATE = 0.001

ROOT_DIR = Path(__file__).resolve().parents[2]

DATASET_DIR = ROOT_DIR / "datasets" / "waste" / "dataset-resized"
MODEL_DIR = ROOT_DIR / "ml" / "trained_models"
OUTPUT_DIR = ROOT_DIR / "ml" / "waste_classification" / "outputs"

MODEL_PATH = MODEL_DIR / "waste_mobilenetv3.pth"

random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)
torch.manual_seed(RANDOM_SEED)

MODEL_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

device = torch.device("cpu")

print("CIRCUVIA AI - Waste Classification Training")
print("Device:", device)
print("Dataset:", DATASET_DIR)


# -------------------------------
# 2. Image transformations
# -------------------------------

train_transform = transforms.Compose([
    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
    transforms.RandomHorizontalFlip(),
    transforms.RandomRotation(10),
    transforms.ColorJitter(
        brightness=0.15,
        contrast=0.15
    ),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])

valid_transform = transforms.Compose([
    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])


# -------------------------------
# 3. Dataset preparation
# -------------------------------

if not DATASET_DIR.exists():
    raise FileNotFoundError(
        f"Dataset folder not found: {DATASET_DIR}"
    )

base_dataset = datasets.ImageFolder(DATASET_DIR)

class_names = base_dataset.classes
labels = np.array(base_dataset.targets)
indices = np.arange(len(base_dataset))

print("\nWaste categories:", class_names)
print("Total images:", len(base_dataset))

train_indices, valid_indices = train_test_split(
    indices,
    test_size=0.20,
    random_state=RANDOM_SEED,
    stratify=labels
)


class TransformedSubset(Dataset):
    def __init__(self, original_dataset, indices, transform):
        self.original_dataset = original_dataset
        self.indices = indices
        self.transform = transform

    def __len__(self):
        return len(self.indices)

    def __getitem__(self, index):
        original_index = self.indices[index]

        image, label = self.original_dataset.samples[original_index]

        from PIL import Image

        image = Image.open(image).convert("RGB")
        image = self.transform(image)

        return image, label


train_dataset = TransformedSubset(
    base_dataset,
    train_indices,
    train_transform
)

valid_dataset = TransformedSubset(
    base_dataset,
    valid_indices,
    valid_transform
)

train_loader = DataLoader(
    train_dataset,
    batch_size=BATCH_SIZE,
    shuffle=True,
    num_workers=0
)

valid_loader = DataLoader(
    valid_dataset,
    batch_size=BATCH_SIZE,
    shuffle=False,
    num_workers=0
)

print("Training images:", len(train_dataset))
print("Validation images:", len(valid_dataset))


# -------------------------------
# 4. Load MobileNetV3-Small
# -------------------------------

print("\nLoading pretrained MobileNetV3-Small...")

weights = MobileNet_V3_Small_Weights.DEFAULT

model = models.mobilenet_v3_small(weights=weights)

# Freeze pretrained feature extractor
for parameter in model.features.parameters():
    parameter.requires_grad = False

# Replace final classification layer
input_features = model.classifier[3].in_features

model.classifier[3] = nn.Linear(
    input_features,
    len(class_names)
)

model = model.to(device)

criterion = nn.CrossEntropyLoss()

optimizer = torch.optim.Adam(
    model.classifier.parameters(),
    lr=LEARNING_RATE
)


# -------------------------------
# 5. Training
# -------------------------------

history = {
    "train_loss": [],
    "train_accuracy": [],
    "valid_loss": [],
    "valid_accuracy": []
}

best_accuracy = 0.0

for epoch in range(EPOCHS):

    model.train()

    running_loss = 0.0
    correct = 0
    total = 0

    for images, targets in train_loader:

        images = images.to(device)
        targets = targets.to(device)

        optimizer.zero_grad()

        outputs = model(images)

        loss = criterion(outputs, targets)

        loss.backward()
        optimizer.step()

        running_loss += loss.item() * images.size(0)

        predictions = outputs.argmax(dim=1)

        correct += (predictions == targets).sum().item()
        total += targets.size(0)

    train_loss = running_loss / total
    train_accuracy = correct / total

    # Validation
    model.eval()

    valid_running_loss = 0.0
    valid_correct = 0
    valid_total = 0

    with torch.no_grad():

        for images, targets in valid_loader:

            images = images.to(device)
            targets = targets.to(device)

            outputs = model(images)

            loss = criterion(outputs, targets)

            valid_running_loss += loss.item() * images.size(0)

            predictions = outputs.argmax(dim=1)

            valid_correct += (
                predictions == targets
            ).sum().item()

            valid_total += targets.size(0)

    valid_loss = valid_running_loss / valid_total
    valid_accuracy = valid_correct / valid_total

    history["train_loss"].append(train_loss)
    history["train_accuracy"].append(train_accuracy)

    history["valid_loss"].append(valid_loss)
    history["valid_accuracy"].append(valid_accuracy)

    print(
        f"Epoch [{epoch + 1}/{EPOCHS}] "
        f"Train Loss: {train_loss:.4f} "
        f"Train Accuracy: {train_accuracy:.4f} "
        f"Validation Loss: {valid_loss:.4f} "
        f"Validation Accuracy: {valid_accuracy:.4f}"
    )

    # Save best model
    if valid_accuracy > best_accuracy:

        best_accuracy = valid_accuracy

        torch.save(
            {
                "model_state_dict": model.state_dict(),
                "class_names": class_names,
                "image_size": IMAGE_SIZE,
                "architecture": "mobilenet_v3_small"
            },
            MODEL_PATH
        )


# -------------------------------
# 6. Final evaluation
# -------------------------------

checkpoint = torch.load(
    MODEL_PATH,
    map_location=device,
    weights_only=True
)

model.load_state_dict(checkpoint["model_state_dict"])
model.eval()

all_predictions = []
all_targets = []

with torch.no_grad():

    for images, targets in valid_loader:

        outputs = model(images.to(device))

        predictions = outputs.argmax(dim=1)

        all_predictions.extend(predictions.cpu().numpy())
        all_targets.extend(targets.numpy())

print("\nClassification Report:\n")

report = classification_report(
    all_targets,
    all_predictions,
    target_names=class_names,
    zero_division=0
)

print(report)

with open(
    OUTPUT_DIR / "classification_report.txt",
    "w",
    encoding="utf-8"
) as file:
    file.write(report)


# Confusion matrix
matrix = confusion_matrix(
    all_targets,
    all_predictions
)

plt.figure(figsize=(9, 7))

plt.imshow(matrix, interpolation="nearest")
plt.title("Waste Classification Confusion Matrix")
plt.xlabel("Predicted Category")
plt.ylabel("Actual Category")

plt.xticks(
    range(len(class_names)),
    class_names,
    rotation=45
)

plt.yticks(
    range(len(class_names)),
    class_names
)

for i in range(len(class_names)):
    for j in range(len(class_names)):
        plt.text(j, i, matrix[i, j], ha="center", va="center")

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "confusion_matrix.png"
)

plt.close()


# Training history
plt.figure(figsize=(10, 5))

plt.plot(
    history["train_accuracy"],
    label="Training Accuracy"
)

plt.plot(
    history["valid_accuracy"],
    label="Validation Accuracy"
)

plt.xlabel("Epoch")
plt.ylabel("Accuracy")
plt.title("Waste Classification Accuracy")

plt.legend()
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "accuracy_graph.png"
)

plt.close()


# Save training metrics
with open(
    OUTPUT_DIR / "training_metrics.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(
        {
            "best_validation_accuracy": best_accuracy,
            "epochs": EPOCHS,
            "categories": class_names,
            "history": history
        },
        file,
        indent=4
    )


print("\n===================================")
print("WASTE CLASSIFICATION TRAINING DONE")
print("Best validation accuracy:", round(best_accuracy, 4))
print("Model saved at:", MODEL_PATH)
print("Outputs saved at:", OUTPUT_DIR)
print("===================================")
