"""Pydantic schemas for request/response validation."""

from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class HotWheelCreate(BaseModel):
    model_name: str
    series: Optional[str] = None
    year: Optional[int] = None
    color: Optional[str] = None
    treasure_hunt: bool = False
    super_treasure_hunt: bool = False
    purchase_price: Optional[float] = None
    current_value: Optional[float] = None
    notes: Optional[str] = None


class HotWheelUpdate(BaseModel):
    model_name: Optional[str] = None
    series: Optional[str] = None
    year: Optional[int] = None
    color: Optional[str] = None
    treasure_hunt: Optional[bool] = None
    super_treasure_hunt: Optional[bool] = None
    purchase_price: Optional[float] = None
    current_value: Optional[float] = None
    notes: Optional[str] = None


class HotWheelResponse(BaseModel):
    id: int
    model_name: str
    series: Optional[str] = None
    year: Optional[int] = None
    color: Optional[str] = None
    treasure_hunt: bool = False
    super_treasure_hunt: bool = False
    purchase_price: Optional[float] = None
    current_value: Optional[float] = None
    notes: Optional[str] = None
    image_url: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class HotWheelListResponse(BaseModel):
    total: int
    items: list[HotWheelResponse]
