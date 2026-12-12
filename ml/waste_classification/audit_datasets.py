
import csv
import hashlib
from collections import defaultdict
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[2]

TRASHNET = ROOT / "datasets/waste/dataset-resized"
REALWASTE = (
    ROOT / "datasets/waste/external/realwaste/"
    "realwaste-main/RealWaste"
)
HF_EWASTE = (
    ROOT / "datasets/waste/external/"
    "waste-segregation-hf/train/ewaste"
)

OUTPUT_DIR = ROOT / "ml/waste_classification/outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def sha256_file(path):
    digest = hashlib.sha256()

    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def collect_images():
    records = []

    # TrashNet
    for folder in sorted(TRASHNET.iterdir()):
        if folder.is_dir():
            for path in folder.rglob("*"):
                if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
                    records.append({
                        "source": "TrashNet",
                        "category": folder.name.lower(),
                        "path": path
                    })

    # RealWaste
    realwaste_mapping = {
        "Cardboard": "cardboard",
        "Food Organics": "organic",
        "Glass": "glass",
        "Metal": "metal",
        "Miscellaneous Trash": "trash",
        "Paper": "paper",
        "Plastic": "plastic",
        "Textile Trash": "textile",
        "Vegetation": "organic"
    }

    for folder in sorted(REALWASTE.iterdir()):
        if folder.is_dir() and folder.name in realwaste_mapping:
            category = realwaste_mapping[folder.name]

            for path in folder.rglob("*"):
                if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
                    records.append({
                        "source": "RealWaste",
                        "category": category,
                        "path": path
                    })

    # Hugging Face e-waste
    for path in HF_EWASTE.rglob("*"):
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
            records.append({
                "source": "HF_EWaste",
                "category": "e_waste",
                "path": path
            })

    return records


def main():
    print("CIRCUVIA AI - Dataset Duplicate Audit")
    print("=" * 50)

    records = collect_images()

    print("Total image files found:", len(records))

    hashes = defaultdict(list)
    invalid_images = []

    for index, record in enumerate(records, start=1):
        path = record["path"]

        try:
            with Image.open(path) as image:
                image.verify()

            file_hash = sha256_file(path)

            hashes[file_hash].append(record)

        except Exception as error:
            invalid_images.append({
                "source": record["source"],
                "category": record["category"],
                "path": str(path),
                "error": str(error)
            })

        if index % 500 == 0:
            print(f"Checked {index}/{len(records)} images")

    duplicate_groups = [
        group for group in hashes.values()
        if len(group) > 1
    ]

    duplicate_rows = []

    for group_number, group in enumerate(duplicate_groups, start=1):
        categories = sorted({item["category"] for item in group})

        for item in group:
            duplicate_rows.append({
                "duplicate_group": group_number,
                "category": item["category"],
                "source": item["source"],
                "path": str(item["path"]),
                "cross_category_conflict": len(categories) > 1
            })

    duplicate_file = OUTPUT_DIR / "dataset_duplicates.csv"

    with open(duplicate_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "duplicate_group",
                "category",
                "source",
                "path",
                "cross_category_conflict"
            ]
        )
        writer.writeheader()
        writer.writerows(duplicate_rows)

    invalid_file = OUTPUT_DIR / "invalid_dataset_images.csv"

    with open(invalid_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["source", "category", "path", "error"]
        )
        writer.writeheader()
        writer.writerows(invalid_images)

    cross_category_groups = [
        group for group in duplicate_groups
        if len({item["category"] for item in group}) > 1
    ]

    exact_duplicate_files = sum(
        len(group) - 1 for group in duplicate_groups
    )

    print("\nAUDIT RESULTS")
    print("=" * 50)
    print("Files scanned:", len(records))
    print("Valid unique hashes:", len(hashes))
    print("Duplicate groups:", len(duplicate_groups))
    print("Extra duplicate files:", exact_duplicate_files)
    print("Cross-category conflict groups:", len(cross_category_groups))
    print("Invalid images:", len(invalid_images))

    print("\nReports saved:")
    print(duplicate_file)
    print(invalid_file)

    print("\nNo original images were modified or deleted.")


if __name__ == "__main__":
    main()
