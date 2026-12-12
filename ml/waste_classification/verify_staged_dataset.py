
import csv
import hashlib
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
DATASET_DIR = ROOT / "datasets/waste/combined_staging_v1"
MANIFEST = DATASET_DIR / "dataset_manifest.csv"

EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def sha256_file(path):
    digest = hashlib.sha256()

    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def main():
    print("CIRCUVIA AI - Staged Dataset Verification")
    print("=" * 55)

    if not DATASET_DIR.exists():
        raise FileNotFoundError(DATASET_DIR)

    if not MANIFEST.exists():
        raise FileNotFoundError(MANIFEST)

    with open(MANIFEST, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    manifest_counts = Counter(row["category"] for row in rows)
    source_counts = Counter(row["source"] for row in rows)

    actual_counts = Counter()
    hash_groups = defaultdict(list)

    missing_files = []
    invalid_images = []
    hash_mismatches = []

    for row in rows:
        path = Path(row["staged_path"])

        if not path.exists():
            missing_files.append(str(path))
            continue

        actual_counts[row["category"]] += 1

        try:
            with Image.open(path) as image:
                image.verify()

            actual_hash = sha256_file(path)

            if actual_hash != row["sha256"]:
                hash_mismatches.append(str(path))

            hash_groups[actual_hash].append(row)

        except Exception as error:
            invalid_images.append((str(path), str(error)))

    duplicate_groups = [
        group for group in hash_groups.values()
        if len(group) > 1
    ]

    cross_category_duplicates = [
        group for group in duplicate_groups
        if len({row["category"] for row in group}) > 1
    ]

    print("Manifest entries:", len(rows))
    print("Actual staged images:", sum(actual_counts.values()))

    print("\nCategory counts:")
    for category in sorted(manifest_counts):
        print(
            f"  {category}: "
            f"manifest={manifest_counts[category]}, "
            f"actual={actual_counts[category]}"
        )

    print("\nSource counts:")
    for source, count in sorted(source_counts.items()):
        print(f"  {source}: {count}")

    print("\nIntegrity checks:")
    print("Missing files:", len(missing_files))
    print("Invalid images:", len(invalid_images))
    print("SHA-256 mismatches:", len(hash_mismatches))
    print("Exact duplicate groups:", len(duplicate_groups))
    print(
        "Cross-category duplicate groups:",
        len(cross_category_duplicates)
    )

    success = (
        len(rows) == 8062
        and sum(actual_counts.values()) == 8062
        and not missing_files
        and not invalid_images
        and not hash_mismatches
        and not duplicate_groups
        and manifest_counts == actual_counts
    )

    print("\nFINAL RESULT:")
    print("PASS" if success else "CHECK REQUIRED")

    if missing_files:
        print("\nMissing files:", missing_files[:10])

    if invalid_images:
        print("\nInvalid images:", invalid_images[:10])

    if hash_mismatches:
        print("\nHash mismatches:", hash_mismatches[:10])

    if duplicate_groups:
        print("\nDuplicate groups:")
        for group in duplicate_groups[:10]:
            for row in group:
                print(row["category"], row["source"], row["staged_path"])


if __name__ == "__main__":
    main()
