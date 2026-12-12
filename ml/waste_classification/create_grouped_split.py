
import csv
import shutil
from collections import Counter
from pathlib import Path

from sklearn.model_selection import StratifiedGroupKFold


ROOT = Path(__file__).resolve().parents[2]

MANIFEST_PATH = ROOT / "datasets/waste/combined_staging_v1/dataset_manifest.csv"
DUPLICATES_PATH = ROOT / "ml/waste_classification/outputs/perceptual_duplicates.csv"
OUTPUT_DIR = ROOT / "datasets/waste/combined_split_v1"

RANDOM_STATE = 42
PROGRESS_INTERVAL = 100


def resolve_path(path):
    path = Path(path)
    if not path.is_absolute():
        path = ROOT / path
    return path.resolve()


def normalize_path(path):
    return str(resolve_path(path)).lower()


def main():
    if OUTPUT_DIR.exists():
        raise SystemExit(
            f"STOP: Output folder already exists:\n{OUTPUT_DIR}\n"
            "Inspect or remove it before running this script."
        )

    if not MANIFEST_PATH.is_file():
        raise SystemExit(f"Dataset manifest not found: {MANIFEST_PATH}")

    if not DUPLICATES_PATH.is_file():
        raise SystemExit(f"Perceptual duplicate report not found: {DUPLICATES_PATH}")

    print("Loading dataset manifest...", flush=True)

    with open(MANIFEST_PATH, newline="", encoding="utf-8-sig") as file:
        manifest = list(csv.DictReader(file))

    with open(DUPLICATES_PATH, newline="", encoding="utf-8-sig") as file:
        duplicate_rows = list(csv.DictReader(file))

    if not manifest:
        raise SystemExit("Manifest is empty.")

    required_columns = {"category", "staged_path"}
    if not required_columns.issubset(manifest[0].keys()):
        raise SystemExit(
            f"Manifest must contain columns: {sorted(required_columns)}"
        )

    print(f"Manifest entries: {len(manifest)}", flush=True)
    print(f"Perceptual duplicate entries: {len(duplicate_rows)}", flush=True)

    path_to_index = {
        normalize_path(row["staged_path"]): index
        for index, row in enumerate(manifest)
    }

    if len(path_to_index) != len(manifest):
        raise SystemExit("Duplicate staged paths found in the dataset manifest.")

    # Each perceptual group stays together during splitting.
    group_ids = [f"single_{index}" for index in range(len(manifest))]
    assigned = set()

    for row in duplicate_rows:
        key = normalize_path(row["path"])

        if key not in path_to_index:
            raise SystemExit(
                f"Duplicate audit path missing from manifest: {row['path']}"
            )

        index = path_to_index[key]

        if index in assigned:
            raise SystemExit(
                f"Image appears more than once in duplicate report: {row['path']}"
            )

        assigned.add(index)
        group_ids[index] = f"perceptual_group_{row['group']}"

    categories = [row["category"] for row in manifest]

    print("\nChecking source images...", flush=True)

    missing_sources = [
        resolve_path(row["staged_path"])
        for row in manifest
        if not resolve_path(row["staged_path"]).is_file()
    ]

    if missing_sources:
        print(f"Missing source images: {len(missing_sources)}")
        for path in missing_sources[:10]:
            print(path)
        raise SystemExit("STOP: Fix missing source images before splitting.")

    print("All source images are present.", flush=True)

    print("\nCreating grouped 80:20 split...", flush=True)

    splitter = StratifiedGroupKFold(
        n_splits=5,
        shuffle=True,
        random_state=RANDOM_STATE
    )

    train_indices, validation_indices = next(
        splitter.split(
            X=list(range(len(manifest))),
            y=categories,
            groups=group_ids
        )
    )

    train_indices = set(train_indices.tolist())
    validation_indices = set(validation_indices.tolist())

    if train_indices & validation_indices:
        raise SystemExit("Split error: image index overlap.")

    if len(train_indices) + len(validation_indices) != len(manifest):
        raise SystemExit("Split error: some images were not assigned.")

    train_groups = {group_ids[i] for i in train_indices}
    validation_groups = {group_ids[i] for i in validation_indices}

    overlap = train_groups & validation_groups

    if overlap:
        raise SystemExit(
            f"Split error: perceptual groups cross splits: {overlap}"
        )

    print(f"Training images planned: {len(train_indices)}", flush=True)
    print(f"Validation images planned: {len(validation_indices)}", flush=True)
    print("Perceptual group overlap: 0", flush=True)

    split_manifest = []

    try:
        OUTPUT_DIR.mkdir(parents=True)

        print("\nCopying images. Please wait...", flush=True)

        for index, row in enumerate(manifest, start=1):
            split = (
                "train" if (index - 1) in train_indices
                else "validation"
            )

            category = row["category"]
            source_path = resolve_path(row["staged_path"])

            destination_dir = OUTPUT_DIR / split / category
            destination_dir.mkdir(parents=True, exist_ok=True)

            destination_path = destination_dir / source_path.name

            if destination_path.exists():
                raise RuntimeError(
                    f"Destination filename collision: {destination_path}"
                )

            shutil.copy2(source_path, destination_path)

            split_manifest.append({
                **row,
                "split": split,
                "group_id": group_ids[index - 1],
                "split_path": str(destination_path.resolve())
            })

            if index % PROGRESS_INTERVAL == 0 or index == len(manifest):
                print(
                    f"Copied {index}/{len(manifest)} images "
                    f"({index / len(manifest) * 100:.1f}%)",
                    flush=True
                )

        if len(split_manifest) != len(manifest):
            raise RuntimeError("Copied image count does not match manifest.")

        output_manifest = OUTPUT_DIR / "split_manifest.csv"

        with open(
            output_manifest,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=list(split_manifest[0].keys())
            )
            writer.writeheader()
            writer.writerows(split_manifest)

        print("\nVerifying copied images...", flush=True)

        copied_count = sum(
            1
            for path in OUTPUT_DIR.rglob("*")
            if path.is_file() and path.suffix.lower() in {
                ".jpg", ".jpeg", ".png", ".webp"
            }
        )

        if copied_count != len(manifest):
            raise RuntimeError(
                f"Verification failed: expected {len(manifest)}, "
                f"found {copied_count} images."
            )

    except BaseException:
        print(
            "\nCopying did not finish. Removing incomplete output folder...",
            flush=True
        )
        if OUTPUT_DIR.exists():
            shutil.rmtree(OUTPUT_DIR)
        raise

    train_counts = Counter(
        manifest[i]["category"] for i in train_indices
    )
    validation_counts = Counter(
        manifest[i]["category"] for i in validation_indices
    )

    perceptual_group_count = len({
        group for group in group_ids
        if group.startswith("perceptual_group_")
    })

    print("\nCIRCUVIA AI - GROUPED DATASET SPLIT")
    print("=" * 55)
    print("Total images:", len(manifest))
    print("Training images:", len(train_indices))
    print("Validation images:", len(validation_indices))
    print("Perceptual groups:", perceptual_group_count)
    print("Training groups:", len(train_groups))
    print("Validation groups:", len(validation_groups))
    print("Group overlap:", len(overlap))
    print("Verified copied images:", copied_count)

    print("\nCATEGORY DISTRIBUTION")
    print("-" * 55)

    for category in sorted(set(categories)):
        print(
            f"{category:12} "
            f"train={train_counts[category]:4} "
            f"validation={validation_counts[category]:4}"
        )

    print("\nSplit manifest:")
    print(output_manifest)

    print("\nOutput folder:")
    print(OUTPUT_DIR)

    print("\nRESULT: GROUPED SPLIT CREATED SUCCESSFULLY")


if __name__ == "__main__":
    main()
