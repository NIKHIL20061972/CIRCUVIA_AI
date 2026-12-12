
from sqlalchemy import (
    Column,
    Integer,
    Float,
    String,
    DateTime,
    ForeignKey,
    Text
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


class WaterReading(Base):
    __tablename__ = "water_readings"

    id = Column(Integer, primary_key=True, index=True)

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

    location_name = Column(
        String(150),
        nullable=False
    )

    water_source = Column(
        String(50),
        nullable=False
    )

    ph_value = Column(Float, nullable=True)

    turbidity_ntu = Column(Float, nullable=True)

    conductivity_us_cm = Column(Float, nullable=True)

    temperature_c = Column(Float, nullable=True)

    water_level_cm = Column(Float, nullable=True)

    reading_source = Column(
        String(30),
        nullable=False,
        default="manual"
    )

    notes = Column(Text, nullable=True)

    recorded_at = Column(
        DateTime,
        nullable=False
    )

    created_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    user = relationship("User")

    community = relationship("Community")
