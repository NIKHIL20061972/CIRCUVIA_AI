
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    Boolean,
    Numeric
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


class FoodListing(Base):
    __tablename__ = "food_listings"

    id = Column(Integer, primary_key=True, index=True)

    business_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    food_name = Column(String(150), nullable=False)

    description = Column(Text, nullable=True)

    food_category = Column(
        String(50),
        nullable=False
    )

    quantity_available = Column(
        Numeric(10, 2),
        nullable=False
    )

    quantity_unit = Column(
        String(20),
        nullable=False,
        default="servings"
    )

    original_price = Column(
        Numeric(10, 2),
        nullable=False
    )

    discount_percentage = Column(
        Numeric(5, 2),
        nullable=False,
        default=0
    )

    expiry_at = Column(
        DateTime,
        nullable=False
    )

    pickup_start = Column(
        DateTime,
        nullable=False
    )

    pickup_end = Column(
        DateTime,
        nullable=False
    )

    city = Column(String(100), nullable=False)

    pickup_address = Column(Text, nullable=False)

    status = Column(
        String(30),
        nullable=False,
        default="available"
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True
    )

    created_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    business = relationship("User")
