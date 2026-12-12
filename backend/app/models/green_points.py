
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


class GreenPointTransaction(Base):
    __tablename__ = "green_point_transactions"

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

    activity_type = Column(
        String(50),
        nullable=False
    )

    points = Column(
        Integer,
        nullable=False
    )

    transaction_type = Column(
        String(20),
        nullable=False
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
