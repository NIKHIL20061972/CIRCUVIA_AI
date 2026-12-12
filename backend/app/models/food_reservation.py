
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    Numeric
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


class FoodReservation(Base):
    __tablename__ = "food_reservations"

    id = Column(Integer, primary_key=True, index=True)

    listing_id = Column(
        Integer,
        ForeignKey("food_listings.id"),
        nullable=False
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    quantity_reserved = Column(
        Numeric(10, 2),
        nullable=False
    )

    status = Column(
        String(30),
        nullable=False,
        default="reserved"
    )

    reserved_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    collected_at = Column(
        DateTime,
        nullable=True
    )

    listing = relationship("FoodListing")

    user = relationship("User")
