
import csv
import math
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps


ROOT = Path(__file__).resolve().parents[2]

REPORT = (
    ROOT / "ml/waste_classification/outputs/"
    "perceptual_duplicates.csv"
)

OUTPUT_DIR = (
    ROOT / "ml/waste_classification/outputs/"
    "same_category_pages"
)

GROUPS_PER_PAGE = 6

GROUP_WIDTH = 1000
GROUP_HEIGHT = 420

IMAGE_WIDTH = 290
IMAGE_HEIGHT = 330

groups = defaultdict(list)

with open(REPORT, newline="", encoding="utf-8") as file:
    for row in csv.DictReader(file):
        groups[row["group"]].append(row)

same_groups = [
    (group_id, items)
    for group_id, items in groups.items()
    if len({item["category"] for item in items}) == 1
]

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

total_pages = math.ceil(len(same_groups) / GROUPS_PER_PAGE)

print("Same-category groups:", len(same_groups))
print("Pages to create:", total_pages)

for page_number in range(total_pages):
    page_groups = same_groups[
        page_number * GROUPS_PER_PAGE:
        (page_number + 1) * GROUPS_PER_PAGE
    ]

    rows = math.ceil(len(page_groups) / 2)

    page = Image.new(
        "RGB",
        (GROUP_WIDTH * 2, GROUP_HEIGHT * rows),
        "white"
    )

    draw = ImageDraw.Draw(page)

    for index, (group_id, items) in enumerate(page_groups):
        grid_x = index % 2
        grid_y = index // 2

        x_offset = grid_x * GROUP_WIDTH
        y_offset = grid_y * GROUP_HEIGHT

        category = items[0]["category"]

        draw.text(
            (x_offset + 15, y_offset + 12),
            f"GROUP {group_id} | {category}",
            fill="black"
        )

        for image_index, item in enumerate(items):
            image_x = x_offset + 15 + image_index * 325
            image_y = y_offset + 55

            path = Path(item["path"])

            with Image.open(path) as original:
                image = ImageOps.contain(
                    original.convert("RGB"),
                    (IMAGE_WIDTH, IMAGE_HEIGHT)
                )

            paste_x = image_x + (IMAGE_WIDTH - image.width) // 2

            page.paste(image, (paste_x, image_y))

            filename = path.name

            draw.text(
                (image_x, y_offset + 395),
                filename[:43],
                fill="black"
            )

    output_path = OUTPUT_DIR / f"review_page_{page_number + 1:02d}.jpg"

    page.save(output_path, quality=95)

    print("Created:", output_path)

print("\nAll review pages created successfully.")
