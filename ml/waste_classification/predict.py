import json
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from PIL import Image, ImageFile, ImageOps
from torchvision import transforms, models


# Camera JPEGs are sometimes truncated or carry broken EXIF blocks.
# Refusing to decode them would reject perfectly usable phone photos.
ImageFile.LOAD_TRUNCATED_IMAGES = True


ROOT_DIR = Path(__file__).resolve().parents[2]

MODEL_PATH = (
    ROOT_DIR
    / "ml"
    / "trained_models"
    / "waste_mobilenetv3_grouped.pth"
)

IMAGE_SIZE = 224
RESIZE_SHORT_SIDE = 256

device = torch.device("cpu")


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


DISPOSAL_GUIDANCE = {
    "cardboard": (
        "Keep cardboard clean and dry. Flatten it and send it "
        "for paper or cardboard recycling."
    ),
    "e_waste": (
        "Do not dispose of electronic waste with regular garbage. "
        "Send electronic items to an authorized e-waste collection "
        "or recycling center."
    ),
    "glass": (
        "Separate glass from other waste. Handle broken glass "
        "carefully and use a designated glass recycling facility."
    ),
    "metal": (
        "Separate metal cans and scrap. Clean containers and "
        "send them to an authorized metal recycler."
    ),
    "organic": (
        "Separate food scraps and biodegradable waste. Use "
        "composting or an authorized organic waste collection service."
    ),
    "paper": (
        "Keep paper clean and dry. Send recyclable paper "
        "to a paper recycling facility."
    ),
    "plastic": (
        "Clean and dry recyclable plastic. Separate it by type "
        "where required and send it to an authorized recycler."
    ),
    "textile": (
        "Reuse or donate wearable textiles where possible. "
        "Send damaged textiles to an appropriate textile "
        "collection or recycling facility."
    ),
    "trash": (
        "This item may be non-recyclable or mixed waste. "
        "Check local disposal rules and use the appropriate "
        "waste collection service."
    )
}


# Below this top-1 probability the prediction is only a suggestion.
MIN_CONFIDENT_PROBABILITY = 0.60

# Below this gap between the first and second choice the model is
# effectively undecided between two categories.
MIN_CONFIDENT_MARGIN = 0.15

# Focus and exposure limits for the image-quality warnings.
BLUR_THRESHOLD = 80.0
DARK_THRESHOLD = 45.0
BRIGHT_THRESHOLD = 215.0
MIN_USEFUL_SIDE = 320


normalize = transforms.Normalize(
    mean=[0.485, 0.456, 0.406],
    std=[0.229, 0.224, 0.225]
)

# The single view the model was trained on (square squash).
to_tensor = transforms.Compose([
    transforms.ToTensor(),
    normalize
])


_model = None
_class_names = None


def load_model():
    global _model, _class_names

    if _model is not None:
        return _model, _class_names

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Grouped waste classification model not found: {MODEL_PATH}"
        )

    checkpoint = torch.load(
        MODEL_PATH,
        map_location=device,
        weights_only=True
    )

    class_names = checkpoint.get("class_names")

    if not class_names:
        raise ValueError(
            "The model checkpoint does not contain class_names."
        )

    if set(class_names) != set(EXPECTED_CLASSES):
        raise ValueError(
            f"Unexpected model classes: {class_names}"
        )

    model = models.mobilenet_v3_small(weights=None)

    input_features = model.classifier[3].in_features

    model.classifier[3] = nn.Linear(
        input_features,
        len(class_names)
    )

    model.load_state_dict(checkpoint["model_state_dict"])

    model.to(device)
    model.eval()

    _model = model
    _class_names = class_names

    return _model, _class_names


def _aspect_preserving_view(image):
    """
    Resize the short side to 256 and take the central 224 square.

    Camera photos are rarely square, so this view keeps the object's real
    proportions instead of stretching the picture to a square.
    """

    width, height = image.size
    short_side = min(width, height)

    scale = RESIZE_SHORT_SIDE / short_side

    resized = image.resize(
        (
            max(RESIZE_SHORT_SIDE, int(round(width * scale))),
            max(RESIZE_SHORT_SIDE, int(round(height * scale)))
        ),
        Image.BICUBIC
    )

    left = (resized.width - IMAGE_SIZE) // 2
    top = (resized.height - IMAGE_SIZE) // 2

    return resized.crop(
        (left, top, left + IMAGE_SIZE, top + IMAGE_SIZE)
    )


def build_views(image):
    """
    Test-time views.

    The square squash is the geometry the model was trained on, so it is
    always included (plus its mirror). A phone photo is usually not square,
    and squashing a 4:3 shot visibly stretches the item, so for clearly
    non-square images an aspect-preserving centre crop is averaged in as
    well. Square photos skip those views: they would be nearly identical
    and measurement showed they add no accuracy.
    """

    squashed = image.resize((IMAGE_SIZE, IMAGE_SIZE), Image.BICUBIC)

    views = [squashed, ImageOps.mirror(squashed)]

    width, height = image.size
    aspect_offset = abs(width - height) / max(width, height)

    if aspect_offset > 0.05:
        cropped = _aspect_preserving_view(image)

        views.append(cropped)
        views.append(ImageOps.mirror(cropped))

    return views


def _laplacian_variance(gray):
    """Variance of the Laplacian - the standard cheap sharpness measure."""

    if gray.shape[0] < 3 or gray.shape[1] < 3:
        return 0.0

    centre = -4.0 * gray[1:-1, 1:-1]

    neighbours = (
        gray[:-2, 1:-1]
        + gray[2:, 1:-1]
        + gray[1:-1, :-2]
        + gray[1:-1, 2:]
    )

    return float((centre + neighbours).var())


def assess_quality(image):
    """
    Reject nothing, but tell the user when the photo itself is the problem.

    A blurry, dark or tiny camera photo gives the classifier almost nothing
    to work with, so the warning matters as much as the prediction.
    """

    working = image.copy()
    working.thumbnail((512, 512), Image.BICUBIC)

    gray = np.asarray(working.convert("L"), dtype=np.float32)

    blur_score = _laplacian_variance(gray)
    brightness = float(gray.mean())

    width, height = image.size

    warnings = []

    if blur_score < BLUR_THRESHOLD:
        warnings.append(
            "The photo looks blurry. Hold the phone steady, tap to focus "
            "on the item and try again."
        )

    if brightness < DARK_THRESHOLD:
        warnings.append(
            "The photo is very dark. Add light or use the flash so the "
            "item is easier to identify."
        )
    elif brightness > BRIGHT_THRESHOLD:
        warnings.append(
            "The photo is overexposed. Avoid pointing the camera at a "
            "strong light source or window."
        )

    if min(width, height) < MIN_USEFUL_SIDE:
        warnings.append(
            "The image is small. Capture the item at a higher resolution "
            "for a more reliable result."
        )

    return {
        "width": width,
        "height": height,
        "blur_score": round(blur_score, 1),
        "brightness": round(brightness, 1),
        "is_blurry": blur_score < BLUR_THRESHOLD,
        "is_dark": brightness < DARK_THRESHOLD,
        "is_overexposed": brightness > BRIGHT_THRESHOLD,
        "is_low_resolution": min(width, height) < MIN_USEFUL_SIDE,
        "warnings": warnings
    }


def predict_waste(image_path):

    image_path = Path(image_path)

    if not image_path.exists():
        raise FileNotFoundError(
            f"Image not found: {image_path}"
        )

    model, class_names = load_model()

    with Image.open(image_path) as source:
        # Phone cameras store rotation in EXIF; without this a portrait
        # photo reaches the model lying on its side.
        image = ImageOps.exif_transpose(source).convert("RGB")

    views = build_views(image)

    batch = torch.stack([
        to_tensor(view) for view in views
    ]).to(device)

    with torch.inference_mode():
        logits = model(batch)
        probabilities = torch.softmax(logits, dim=1).mean(dim=0)

    scores, indices = torch.topk(
        probabilities,
        k=min(3, len(class_names))
    )

    ranked = [
        {
            "category": class_names[index],
            "confidence_score": round(float(score), 4),
            "confidence_percentage": round(float(score) * 100, 2)
        }
        for score, index in zip(
            scores.tolist(),
            indices.tolist()
        )
    ]

    category = ranked[0]["category"]
    confidence_score = ranked[0]["confidence_score"]

    runner_up = ranked[1]["confidence_score"] if len(ranked) > 1 else 0.0

    margin = confidence_score - runner_up

    quality = assess_quality(image)

    low_confidence = confidence_score < MIN_CONFIDENT_PROBABILITY
    close_call = margin < MIN_CONFIDENT_MARGIN

    # A degraded photo makes even a confident score unreliable, because the
    # model never saw input like that during training.
    quality_problem = bool(quality["warnings"])

    warnings = list(quality["warnings"])

    if quality_problem:
        warnings.append(
            "Photo quality is limiting this result. Retake the photo with "
            "the item centred, in focus and evenly lit for a category you "
            "can rely on."
        )

    if low_confidence:
        warnings.append(
            "The model is not confident about this item. Check the "
            "alternatives below or confirm the correct category yourself."
        )
    elif close_call:
        warnings.append(
            "Two categories scored almost the same. Confirm the correct "
            "one below if the suggested category looks wrong."
        )

    return {
        "predicted_category": category,
        "confidence_score": confidence_score,
        "confidence_percentage": ranked[0]["confidence_percentage"],
        "disposal_guidance": DISPOSAL_GUIDANCE.get(
            category,
            "Follow local waste disposal guidelines."
        ),
        "top_predictions": ranked,
        "needs_review": bool(
            low_confidence or close_call or quality_problem
        ),
        "margin": round(margin, 4),
        "quality": quality,
        "warnings": warnings,
        "preprocessing": (
            "squash_flip" if len(views) == 2
            else "squash_flip_center_crop"
        )
    }


if __name__ == "__main__":

    if len(sys.argv) != 2:
        print(json.dumps({
            "error": "Image path is required"
        }))
        sys.exit(1)

    try:
        result = predict_waste(sys.argv[1])
        print(json.dumps(result, indent=4))

    except Exception as error:
        print(json.dumps({
            "error": str(error)
        }))
        sys.exit(1)
