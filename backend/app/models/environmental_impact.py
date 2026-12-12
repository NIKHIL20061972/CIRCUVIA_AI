
from sqlalchemy import (
    Column,
    Integer,
    Float,
    String,
    Text,
    DateTime,
    ForeignKey
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


class EnvironmentalImpact(Base):
    __tablename__ = "environmental_impacts"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    community_id = Column(
        Integer,
        ForeignKey("communities.id"),
        nullable=True
    )

    activity_type = Column(
        String(50),
        nullable=False
    )

    waste_diverted_kg = Column(
        Float,
        nullable=False,
        default=0
    )

    food_rescued_kg = Column(
        Float,
        nullable=False,
        default=0
    )

    resources_reused_kg = Column(
        Float,
        nullable=False,
        default=0
    )

    water_saved_liters = Column(
        Float,
        nullable=False,
        default=0
    )

    co2e_saved_kg = Column(
        Float,
        nullable=False,
        default=0
    )

    description = Column(
        Text,
        nullable=True
    )

    reference_id = Column(
        Integer,
        nullable=True
    )

    created_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    user = relationship("User")

    community = relationship("Community")
