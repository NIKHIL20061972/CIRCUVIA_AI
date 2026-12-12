
from sqlalchemy import (
    Column,
    Integer,
    String,
    Numeric,
    DateTime,
    ForeignKey,
    Text
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


class ExchangeTransaction(Base):
    __tablename__ = "exchange_transactions"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    # Resource offer being fulfilled
    offer_listing_id = Column(
        Integer,
        ForeignKey("resource_listings.id"),
        nullable=False
    )

    # Resource request being fulfilled
    request_listing_id = Column(
        Integer,
        ForeignKey("resource_listings.id"),
        nullable=False
    )

    # User who requested the resource
    requester_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    # User who owns the resource offer
    provider_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    # Quantity agreed for exchange
    quantity = Column(
        Numeric(10, 2),
        nullable=False
    )

    quantity_unit = Column(
        String(30),
        nullable=False
    )

    # pending, accepted, completed, rejected, cancelled
    status = Column(
        String(30),
        nullable=False,
        default="pending"
    )

    # Confirmation by both exchange participants
    requester_confirmed_at = Column(
        DateTime,
        nullable=True
    )

    provider_confirmed_at = Column(
        DateTime,
        nullable=True
    )

    completed_at = Column(
        DateTime,
        nullable=True
    )

    notes = Column(
        Text,
        nullable=True
    )

    created_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    # Relationships
    offer_listing = relationship(
        "ResourceListing",
        foreign_keys=[offer_listing_id]
    )

    request_listing = relationship(
        "ResourceListing",
        foreign_keys=[request_listing_id]
    )

    requester = relationship(
        "User",
        foreign_keys=[requester_id]
    )

    provider = relationship(
        "User",
        foreign_keys=[provider_id]
    )
