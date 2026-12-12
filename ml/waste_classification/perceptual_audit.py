
import csv
from collections import defaultdict
from pathlib import Path

import imagehash
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
DATASET_DIR = ROOT / "datasets/waste/combined_staging_v1"
OUTPUT_DIR = ROOT / "ml/waste_classification/outputs"

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

# Conservative threshold: smaller distance means more visually similar.
HAMMING_THRESHOLD = 4


def main():
    print("CIRCUVIA AI - Perceptual Duplicate Audit")
    print("=" * 55)

    records = []

    for category_dir in sorted(DATASET_DIR.iterdir()):
        if not category_dir.is_dir():
            continue

        for path in category_dir.rglob("*"):
            if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
                records.append((category_dir.name, path))

    print("Images to inspect:", len(records))

    hashes = []

    for index, (category, path) in enumerate(records, start=1):
        try:
            with Image.open(path) as image:
                perceptual_hash = imagehash.phash(image.convert("RGB"))

            hashes.append({
                "category": category,
                "path": str(path),
                "hash": perceptual_hash
            })

        except Exception as error:
            print("Could not process:", path, error)

        if index % 500 == 0:
            print(f"Processed {index}/{len(records)} images")

    # Group near-identical hashes using a conservative threshold.
    # Compare only images that have not already been assigned to a group.
    assigned = set()
    groups = []

    for i, first in enumerate(hashes):
        if i in assigned:
            continue

        group = [i]

        for j in range(i + 1, len(hashes)):
            if j in assigned:
                continue

            distance = first["hash"] - hashes[j]["hash"]

            if distance <= HAMMING_THRESHOLD:
                group.append(j)

        if len(group) > 1:
            assigned.update(group)
            groups.append(group)

    report_path = OUTPUT_DIR / "perceptual_duplicates.csv"
    report_rows = []

    for group_number, group in enumerate(groups, start=1):
        for index in group:
            item = hashes[index]

            report_rows.append({
                "group": group_number,
                "category": item["category"],
                "path": item["path"],
                "hash": str(item["hash"])
            })

    with open(report_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["group", "category", "path", "hash"]
        )
        writer.writeheader()
        writer.writerows(report_rows)

    cross_category = sum(
        1 for group in groups
        if len({hashes[index]["category"] for index in group}) > 1
    )

    print("\nPERCEPTUAL AUDIT RESULTS")
    print("=" * 55)
    print("Images processed:", len(hashes))
    print("Near-duplicate groups:", len(groups))
    print("Images in reported groups:", len(report_rows))
    print("Cross-category groups:", cross_category)
    print("Hamming distance threshold:", HAMMING_THRESHOLD)
    print("Report:", report_path)

    print("\nThis is a candidate audit, not proof of duplicate identity.")
    print("No images were modified or deleted.")


if __name__ == "__main__":
    main()
