"""
Measure the effect of the multi-view preprocessing used by predict.py.

Compares the original single-view inference against the pipeline's actual
view set on the grouped validation split, so the accuracy claim is measured
rather than assumed.

    python evaluate_tta.py             # full validation split
    python evaluate_tta.py --limit 405
"""

import argparse
import json
import time
from pathlib import Path

import torch
from PIL import Image
from sklearn.metrics import accuracy_score, f1_score

import predict as pipeline


VALID_DIR = (
    pipeline.ROOT_DIR
    / "datasets"
    / "waste"
    / "combined_split_v1"
    / "validation"
)


def collect_samples(limit):
    samples = []

    for class_name in pipeline.EXPECTED_CLASSES:
        class_dir = VALID_DIR / class_name

        if not class_dir.is_dir():
            raise FileNotFoundError(f"Missing folder: {class_dir}")

        for image_path in sorted(class_dir.rglob("*")):
            if image_path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                samples.append((image_path, class_name))

    if limit:
        per_class = max(1, limit // len(pipeline.EXPECTED_CLASSES))
        selected = []

        for class_name in pipeline.EXPECTED_CLASSES:
            class_samples = [
                sample for sample in samples if sample[1] == class_name
            ]
            selected.extend(class_samples[:per_class])

        samples = selected

    return samples


def run(samples, model, class_names, use_pipeline_views):
    predicted = []

    to_tensor = pipeline.to_tensor

    for image_path, _ in samples:
        with Image.open(image_path) as source:
            image = source.convert("RGB")

        views = pipeline.build_views(image) if use_pipeline_views else [
            image.resize(
                (pipeline.IMAGE_SIZE, pipeline.IMAGE_SIZE),
                Image.BICUBIC
            )
        ]

        batch = torch.stack([to_tensor(view) for view in views])

        with torch.inference_mode():
            logits = model(batch)
            probabilities = torch.softmax(logits, dim=1).mean(dim=0)

        predicted.append(class_names[int(probabilities.argmax())])

    return predicted


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    samples = collect_samples(args.limit)
    truth = [label for _, label in samples]

    print(f"Validation images: {len(samples)}", flush=True)

    model, class_names = pipeline.load_model()

    results = {}

    for name, use_pipeline_views in (
        ("baseline_single_view", False),
        ("pipeline_views", True)
    ):
        start = time.time()

        predicted = run(samples, model, class_names, use_pipeline_views)

        accuracy = accuracy_score(truth, predicted)
        macro_f1 = f1_score(truth, predicted, average="macro", zero_division=0)

        results[name] = {
            "accuracy": round(accuracy, 4),
            "macro_f1": round(macro_f1, 4),
            "seconds": round(time.time() - start, 1)
        }

        print(
            f"{name:21} accuracy={accuracy:.4f} macro_f1={macro_f1:.4f} "
            f"({results[name]['seconds']}s)",
            flush=True
        )

    delta = (
        results["pipeline_views"]["accuracy"]
        - results["baseline_single_view"]["accuracy"]
    )

    results["accuracy_delta"] = round(delta, 4)
    results["images"] = len(samples)

    print(f"delta accuracy: {delta:+.4f}")

    output_path = Path(__file__).resolve().parent / "outputs" / "tta_evaluation.json"

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4)

    print("Saved:", output_path)


if __name__ == "__main__":
    main()
