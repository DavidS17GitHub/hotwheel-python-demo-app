"""Database models for the Hot Wheels collection app."""

from sqlalchemy import Column, Integer, String, Float, Text, Boolean, DateTime, func
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class HotWheel(Base):
    __tablename__ = "hotwheels"

    id = Column(Integer, primary_key=True, autoincrement=True)
    model_name = Column(String(200), nullable=False)
    series = Column(String(200), nullable=True)
    year = Column(Integer, nullable=True)
    color = Column(String(100), nullable=True)
    treasure_hunt = Column(Boolean, default=False)
    super_treasure_hunt = Column(Boolean, default=False)
    purchase_price = Column(Float, nullable=True)
    current_value = Column(Float, nullable=True)
    notes = Column(Text, nullable=True)
    image_url = Column(String(500), nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<HotWheel(id={self.id}, model='{self.model_name}', year={self.year})>"
