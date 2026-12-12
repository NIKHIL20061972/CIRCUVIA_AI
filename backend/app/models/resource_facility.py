
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Float,
    Boolean,
    DateTime,
    ForeignKey
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


class ResourceFacility(Base):
    __tablename__ = "resource_facilities"

    id = Column(Integer, primary_key=True, index=True)

    owner_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    facility_name = Column(
        String(150),
        nullable=False
    )

    facility_type = Column(
        String(50),
        nullable=False
    )

    accepted_categories = Column(
        String(500),
        nullable=False
    )

    processing_capacity_kg = Column(
        Float,
        nullable=False
    )

    available_capacity_kg = Column(
        Float,
        nullable=False
    )

    city = Column(
        String(100),
        nullable=False
    )

    address = Column(
        Text,
        nullable=False
    )

    latitude = Column(Float, nullable=True)

    longitude = Column(Float, nullable=True)

    is_available = Column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    owner = relationship("User")
