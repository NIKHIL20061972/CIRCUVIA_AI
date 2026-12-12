
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


class WasteClassification(Base):
    __tablename__ = "waste_classifications"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    image_path = Column(String(255), nullable=False)

    predicted_category = Column(
        String(50),
        nullable=False
    )

    confidence_score = Column(Float, nullable=False)

    disposal_guidance = Column(Text, nullable=True)

    confirmed_category = Column(
        String(50),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    user = relationship("User")
