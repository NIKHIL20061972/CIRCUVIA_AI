
import csv
import hashlib
import shutil
from collections import Counter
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

OUTPUT_DIR = ROOT / "datasets/waste/combined_staging_v1"

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

# Exclude both files from each conflicting duplicate group.
EXCLUDED_TRASHNET = {
    ("glass", "glass115.jpg"),
    ("metal", "metal91.jpg"),
    ("glass", "glass176.jpg"),
    ("plastic", "plastic152.jpg"),
    ("glass", "glass389.jpg"),
    ("plastic", "plastic332.jpg"),
}

REALWASTE_MAPPING = {
    "Cardboard": "cardboard",
    "Food Organics": "organic",
    "Glass": "glass",
    "Metal": "metal",
    "Miscellaneous Trash": "trash",
    "Paper": "paper",
    "Plastic": "plastic",
    "Textile Trash": "textile",
    "Vegetation": "organic",
}

TARGET_CLASSES = [
    "cardboard",
    "glass",
    "metal",
    "paper",
    "plastic",
    "trash",
    "organic",
    "textile",
    "e_waste",
]


def sha256_file(path):
    digest = hashlib.sha256()

    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def add_image(records, source, category, path):
    if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
        records.append({
            "source": source,
            "category": category,
            "path": path
        })


def collect_images():
    records = []

    # Collect TrashNet images.
    for folder in sorted(TRASHNET.iterdir()):
        if not folder.is_dir():
            continue

        category = folder.name.lower()

        for path in folder.rglob("*"):
            if (category, path.name) in EXCLUDED_TRASHNET:
                continue

            add_image(records, "TrashNet", category, path)

    # Collect RealWaste images using the approved mapping.
    for folder in sorted(REALWASTE.iterdir()):
        if not folder.is_dir():
            continue

        category = REALWASTE_MAPPING.get(folder.name)

        if category is None:
            continue

        for path in folder.rglob("*"):
            add_image(records, "RealWaste", category, path)

    # Collect Hugging Face e-waste images.
    for path in HF_EWASTE.rglob("*"):
        add_image(records, "HF_EWaste", "e_waste", path)

    return records


def main():
    print("CIRCUVIA AI - Combined Dataset Preparation")
    print("=" * 55)

    # Never overwrite an existing staging dataset.
    if OUTPUT_DIR.exists():
        print("ERROR: Staging folder already exists:")
        print(OUTPUT_DIR)
        print("No files were changed.")
        print("Use a new output folder name if another run is needed.")
        return

    for source_dir in [TRASHNET, REALWASTE, HF_EWASTE]:
        if not source_dir.exists():
            raise FileNotFoundError(
                f"Required dataset folder not found: {source_dir}"
            )

    records = collect_images()

    print("Eligible images collected:", len(records))

    OUTPUT_DIR.mkdir(parents=True)

    for category in TARGET_CLASSES:
        (OUTPUT_DIR / category).mkdir()

    manifest_path = OUTPUT_DIR / "dataset_manifest.csv"

    category_counts = Counter()
    source_counts = Counter()
    manifest_rows = []

    try:
        for index, record in enumerate(records, start=1):
            source_path = record["path"]
            category = record["category"]
            source = record["source"]

            if category not in TARGET_CLASSES:
                raise ValueError(
                    f"Unexpected category '{category}' for {source_path}"
                )

            # Confirm that the image can be opened.
            with Image.open(source_path) as image:
                image.verify()

            file_hash = sha256_file(source_path)

            # Unique filename prevents collisions between sources.
            destination_name = (
                f"{source}__{file_hash[:12]}__{source_path.name}"
            )

            destination_path = OUTPUT_DIR / category / destination_name

            shutil.copy2(source_path, destination_path)

            category_counts[category] += 1
            source_counts[source] += 1

            manifest_rows.append({
                "source": source,
                "category": category,
                "original_path": str(source_path),
                "staged_path": str(destination_path),
                "sha256": file_hash
            })

            if index % 500 == 0:
                print(f"Copied {index}/{len(records)} images")

        with open(
            manifest_path,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=[
                    "source",
                    "category",
                    "original_path",
                    "staged_path",
                    "sha256"
                ]
            )
            writer.writeheader()
            writer.writerows(manifest_rows)

    except Exception:
        print("\nERROR during preparation.")
        print("The staging folder may contain a partial copy.")
        print("Original datasets remain untouched.")
        raise

    print("\nPREPARATION COMPLETE")
    print("=" * 55)

    print("Total staged images:", sum(category_counts.values()))

    print("\nCategory counts:")
    for category in TARGET_CLASSES:
        print(f"  {category}: {category_counts[category]}")

    print("\nSource counts:")
    for source, count in sorted(source_counts.items()):
        print(f"  {source}: {count}")

    print("\nStaging folder:")
    print(OUTPUT_DIR)

    print("\nManifest:")
    print(manifest_path)

    print("\nOriginal datasets and existing model were not modified.")


if __name__ == "__main__":
    main()
