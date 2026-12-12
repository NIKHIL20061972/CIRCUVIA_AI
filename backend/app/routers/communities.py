
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.community import Community
from app.models.user import User
from app.schemas.community import CommunityCreate, CommunityResponse
from app.core.dependencies import get_current_user

router = APIRouter(
    prefix="/api/communities",
    tags=["Communities"]
)


# 1. Create a new community
@router.post(
    "/",
    response_model=CommunityResponse,
    status_code=status.HTTP_201_CREATED
)
def create_community(
    community_data: CommunityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    new_community = Community(
        name=community_data.name.strip(),
        description=community_data.description,
        city=community_data.city.strip(),
        state=community_data.state.strip(),
        country=community_data.country.strip(),
        postal_code=community_data.postal_code,
        created_by=current_user.id
    )

    db.add(new_community)
    db.commit()
    db.refresh(new_community)

    return new_community


# 2. Get all active communities
@router.get(
    "/",
    response_model=list[CommunityResponse]
)
def get_communities(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    communities = (
        db.query(Community)
        .filter(Community.is_active.is_(True))
        .order_by(Community.created_at.desc())
        .all()
    )

    return communities


# 3. Get a specific community
@router.get(
    "/{community_id}",
    response_model=CommunityResponse
)
def get_community(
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
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Community not found"
        )

    return community
