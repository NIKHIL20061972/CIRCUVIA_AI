
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Numeric,
    DateTime,
    ForeignKey,
    Boolean
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


class ResourceListing(Base):
    __tablename__ = "resource_listings"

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

    title = Column(
        String(150),
        nullable=False
    )

    description = Column(
        Text,
        nullable=True
    )

    resource_category = Column(
        String(50),
        nullable=False
    )

    listing_type = Column(
        String(20),
        nullable=False
    )

    quantity = Column(
        Numeric(10, 2),
        nullable=False
    )

    quantity_unit = Column(
        String(30),
        nullable=False,
        default="kg"
    )

    item_condition = Column(
        String(30),
        nullable=False,
        default="usable"
    )

    exchange_preference = Column(
        String(30),
        nullable=False,
        default="free"
    )

    city = Column(
        String(100),
        nullable=False
    )

    address = Column(
        Text,
        nullable=False
    )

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

    user = relationship("User")

    community = relationship("Community")
