
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.community import Community
from app.models.environmental_impact import EnvironmentalImpact
from app.schemas.environmental_impact import (
    EnvironmentalImpactResponse,
    EnvironmentalImpactSummary
)
from app.core.dependencies import get_current_user
from app.services.environmental_impact_service import (
    get_environmental_impact_summary
)


router = APIRouter(
    prefix="/api/environmental-impact",
    tags=["Environmental Impact"]
)


# 1. GET CURRENT USER'S ENVIRONMENTAL IMPACT HISTORY

@router.get(
    "/history",
    response_model=list[EnvironmentalImpactResponse]
)
def get_my_impact_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    return (
        db.query(EnvironmentalImpact)
        .filter(
            EnvironmentalImpact.user_id == current_user.id
        )
        .order_by(
            EnvironmentalImpact.created_at.desc()
        )
        .all()
    )


# 2. GET CURRENT USER'S ENVIRONMENTAL IMPACT SUMMARY

@router.get(
    "/summary",
    response_model=EnvironmentalImpactSummary
)
def get_my_impact_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    return get_environmental_impact_summary(
        db=db,
        user_id=current_user.id
    )


# 3. GET COMMUNITY ENVIRONMENTAL IMPACT SUMMARY

@router.get(
    "/communities/{community_id}/summary",
    response_model=EnvironmentalImpactSummary
)
def get_community_impact_summary(
    community_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    community = (
        db.query(Community)
        .filter(
            Community.id == community_id,
            Community.is_active.is_(True)
        )
        .first()
    )

    if community is None:
        raise HTTPException(
            status_code=404,
            detail="Community not found"
        )

    return get_environmental_impact_summary(
        db=db,
        community_id=community_id
    )
