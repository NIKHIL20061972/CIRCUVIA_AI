
import csv
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps


ROOT = Path(__file__).resolve().parents[2]

REPORT = (
    ROOT / "ml/waste_classification/outputs/"
    "perceptual_duplicates.csv"
)

OUTPUT = (
    ROOT / "ml/waste_classification/outputs/"
    "cross_category_review.jpg"
)

groups = defaultdict(list)

with open(REPORT, newline="", encoding="utf-8") as file:
    for row in csv.DictReader(file):
        groups[row["group"]].append(row)

cross_groups = {
    group_id: items
    for group_id, items in groups.items()
    if len({item["category"] for item in items}) > 1
}

columns = 3
cell_width = 300
cell_height = 250
header_height = 45

sheet = Image.new(
    "RGB",
    (columns * cell_width, len(cross_groups) * cell_height),
    "white"
)

draw = ImageDraw.Draw(sheet)

for row_index, (group_id, items) in enumerate(cross_groups.items()):
    y = row_index * cell_height

    draw.text(
        (10, y + 8),
        f"GROUP {group_id}",
        fill="black"
    )

    for col_index, item in enumerate(items):
        x = col_index * cell_width

        path = Path(item["path"])

        with Image.open(path) as original:
            image = original.convert("RGB")
            image = ImageOps.contain(image, (270, 190))

        image_x = x + (cell_width - image.width) // 2
        image_y = y + header_height

        sheet.paste(image, (image_x, image_y))

        label = f"{item['category']} | {path.name}"

        draw.text(
            (x + 8, y + 215),
            label[:43],
            fill="black"
        )

        draw.text(
            (x + 8, y + 230),
            label[43:86],
            fill="black"
        )

sheet.save(OUTPUT, quality=90)

print("Cross-category groups:", len(cross_groups))
print("Review image saved:")
print(OUTPUT)
