
import json
import subprocess
import uuid
from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
    status
)
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.waste import WasteClassification
from app.models.user import User
from app.schemas.waste import (
    WasteClassificationResponse,
    WasteCategoryConfirmation
)
from app.core.dependencies import get_current_user


router = APIRouter(
    prefix="/api/waste",
    tags=["AI Waste Classification"]
)

# Project paths
BASE_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = BASE_DIR.parent

UPLOAD_DIR = BASE_DIR / "uploads" / "waste"

ML_PYTHON = (
    ROOT_DIR / "ml" / ".venv" / "Scripts" / "python.exe"
)

PREDICTION_SCRIPT = (
    ROOT_DIR / "ml" / "waste_classification" / "predict.py"
)

ALLOWED_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp"
}

MAX_FILE_SIZE = 5 * 1024 * 1024


def run_ai_prediction(image_path: Path):

    if not ML_PYTHON.exists():
        raise RuntimeError("ML Python environment not found")

    if not PREDICTION_SCRIPT.exists():
        raise RuntimeError("AI prediction script not found")

    result = subprocess.run(
        [
            str(ML_PYTHON),
            str(PREDICTION_SCRIPT),
            str(image_path)
        ],
        capture_output=True,
        text=True,
        timeout=120
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"AI prediction failed: {result.stderr[-1500:]}"
        )

    try:
        prediction = json.loads(result.stdout)
    except json.JSONDecodeError:
        raise RuntimeError("AI model returned an invalid response")

    if "error" in prediction:
        raise RuntimeError(prediction["error"])

    return prediction


# 1. Upload and classify a waste image
@router.post("/upload")
def upload_waste_image(
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    if image.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Only JPG, PNG and WEBP images are allowed"
        )

    image_data = image.file.read()

    if not image_data:
        raise HTTPException(
            status_code=400,
            detail="Uploaded image is empty"
        )

    if len(image_data) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="Image size must not exceed 5 MB"
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    extension = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp"
    }[image.content_type]

    filename = f"{uuid.uuid4().hex}{extension}"
    file_path = UPLOAD_DIR / filename

    with open(file_path, "wb") as file:
        file.write(image_data)

    relative_path = f"uploads/waste/{filename}"

    try:
        # Run the trained MobileNetV3 model
        prediction = run_ai_prediction(file_path)

        record = WasteClassification(
            user_id=current_user.id,
            image_path=relative_path,
            predicted_category=prediction["predicted_category"],
            confidence_score=prediction["confidence_score"],
            disposal_guidance=prediction["disposal_guidance"],
            confirmed_category=None
        )

        db.add(record)
        db.commit()
        db.refresh(record)

        return {
            "message": "Waste image classified successfully",
            "classification_id": record.id,
            "status": "completed",
            "predicted_category": record.predicted_category,
            "confidence_score": record.confidence_score,
            "confidence_percentage": prediction["confidence_percentage"],
            "disposal_guidance": record.disposal_guidance,
            "image_path": record.image_path,
            # Extra detail so the UI can explain an uncertain prediction
            # instead of presenting a low-confidence guess as fact.
            "top_predictions": prediction.get("top_predictions", []),
            "needs_review": prediction.get("needs_review", False),
            "warnings": prediction.get("warnings", []),
            "quality": prediction.get("quality", {})
        }

    except Exception as error:
        db.rollback()

        if file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=500,
            detail=f"Waste classification failed: {str(error)}"
        )


# 2. View classification history
@router.get(
    "/history",
    response_model=list[WasteClassificationResponse]
)
def get_waste_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    return (
        db.query(WasteClassification)
        .filter(WasteClassification.user_id == current_user.id)
        .order_by(WasteClassification.created_at.desc())
        .all()
    )


# 3. Confirm or correct a predicted category
@router.post(
    "/{classification_id}/confirm",
    response_model=WasteClassificationResponse
)
def confirm_waste_category(
    classification_id: int,
    confirmation: WasteCategoryConfirmation,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    record = (
        db.query(WasteClassification)
        .filter(
            WasteClassification.id == classification_id,
            WasteClassification.user_id == current_user.id
        )
        .first()
    )

    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Waste classification record not found"
        )

    record.confirmed_category = (
        confirmation.confirmed_category.strip().lower()
    )

    db.commit()
    db.refresh(record)

    return record
