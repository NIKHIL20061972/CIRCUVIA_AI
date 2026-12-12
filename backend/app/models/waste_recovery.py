
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Text,
    DateTime,
    ForeignKey,
    UniqueConstraint
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


class WasteRecovery(Base):
    __tablename__ = "waste_recoveries"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    classification_id = Column(
        Integer,
        ForeignKey("waste_classifications.id"),
        nullable=False
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    facility_id = Column(
        Integer,
        ForeignKey("resource_facilities.id"),
        nullable=False
    )

    waste_category = Column(
        String(50),
        nullable=False
    )

    quantity_kg = Column(
        Float,
        nullable=False
    )

    status = Column(
        String(30),
        nullable=False,
        default="pending"
    )

    verified_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )

    verification_notes = Column(
        Text,
        nullable=True
    )

    verified_at = Column(
        DateTime,
        nullable=True
    )

    created_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    classification = relationship(
        "WasteClassification"
    )

    user = relationship(
        "User",
        foreign_keys=[user_id]
    )

    facility = relationship(
        "ResourceFacility"
    )

    verifier = relationship(
        "User",
        foreign_keys=[verified_by]
    )

    __table_args__ = (
        UniqueConstraint(
            "classification_id",
            name="uq_waste_recovery_classification"
        ),
    )
