"""API routes for Hot Wheels CRUD operations."""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.models import HotWheel
from app.schemas import HotWheelCreate, HotWheelUpdate, HotWheelResponse, HotWheelListResponse
from app.azure_storage import upload_image

router = APIRouter(prefix="/api/hotwheels", tags=["Hot Wheels"])


def _model_to_response(hw: HotWheel) -> HotWheelResponse:
    return HotWheelResponse(
        id=hw.id,
        model_name=hw.model_name,
        series=hw.series,
        year=hw.year,
        color=hw.color,
        treasure_hunt=hw.treasure_hunt or False,
        super_treasure_hunt=hw.super_treasure_hunt or False,
        purchase_price=hw.purchase_price,
        current_value=hw.current_value,
        notes=hw.notes,
        image_url=hw.image_url,
        created_at=hw.created_at,
        updated_at=hw.updated_at,
    )


@router.get("", response_model=HotWheelListResponse)
def list_hotwheels(
    search: Optional[str] = Query(None),
    treasure_hunt: Optional[bool] = Query(None),
    db: Session = Depends(get_db),
):
    """List all Hot Wheels, with optional filtering."""
    query = db.query(HotWheel)

    if search:
        pattern = f"%{search}%"
        query = query.filter(
            HotWheel.model_name.ilike(pattern)
            | HotWheel.series.ilike(pattern)
            | HotWheel.color.ilike(pattern)
        )
    if treasure_hunt is not None:
        query = query.filter(HotWheel.treasure_hunt == treasure_hunt)

    items = query.order_by(HotWheel.created_at.desc()).all()
    return HotWheelListResponse(
        total=len(items),
        items=[_model_to_response(hw) for hw in items],
    )


@router.get("/{item_id}", response_model=HotWheelResponse)
def get_hotwheel(item_id: int, db: Session = Depends(get_db)):
    hw = db.query(HotWheel).filter(HotWheel.id == item_id).first()
    if not hw:
        raise HTTPException(status_code=404, detail="Hot Wheel not found")
    return _model_to_response(hw)


@router.post("", response_model=HotWheelResponse, status_code=201)
def create_hotwheel(
    model_name: str = Form(...),
    series: Optional[str] = Form(None),
    year: Optional[int] = Form(None),
    color: Optional[str] = Form(None),
    treasure_hunt: bool = Form(False),
    super_treasure_hunt: bool = Form(False),
    purchase_price: Optional[float] = Form(None),
    current_value: Optional[float] = Form(None),
    notes: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
):
    """Create a new Hot Wheel entry, optionally with an image."""
    image_url = None
    if image and image.filename:
        data = await image.read()
        image_url = upload_image(data, image.filename, image.content_type or "image/jpeg")

    hw = HotWheel(
        model_name=model_name,
        series=series,
        year=year,
        color=color,
        treasure_hunt=treasure_hunt,
        super_treasure_hunt=super_treasure_hunt,
        purchase_price=purchase_price,
        current_value=current_value,
        notes=notes,
        image_url=image_url,
    )
    db.add(hw)
    db.commit()
    db.refresh(hw)
    return _model_to_response(hw)


@router.put("/{item_id}", response_model=HotWheelResponse)
async def update_hotwheel(
    item_id: int,
    model_name: Optional[str] = Form(None),
    series: Optional[str] = Form(None),
    year: Optional[int] = Form(None),
    color: Optional[str] = Form(None),
    treasure_hunt: Optional[bool] = Form(None),
    super_treasure_hunt: Optional[bool] = Form(None),
    purchase_price: Optional[float] = Form(None),
    current_value: Optional[float] = Form(None),
    notes: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
):
    hw = db.query(HotWheel).filter(HotWheel.id == item_id).first()
    if not hw:
        raise HTTPException(status_code=404, detail="Hot Wheel not found")

    if model_name is not None:
        hw.model_name = model_name
    if series is not None:
        hw.series = series
    if year is not None:
        hw.year = year
    if color is not None:
        hw.color = color
    if treasure_hunt is not None:
        hw.treasure_hunt = treasure_hunt
    if super_treasure_hunt is not None:
        hw.super_treasure_hunt = super_treasure_hunt
    if purchase_price is not None:
        hw.purchase_price = purchase_price
    if current_value is not None:
        hw.current_value = current_value
    if notes is not None:
        hw.notes = notes

    if image and image.filename:
        data = await image.read()
        image_url = upload_image(data, image.filename, image.content_type or "image/jpeg")
        if image_url:
            hw.image_url = image_url

    db.commit()
    db.refresh(hw)
    return _model_to_response(hw)


@router.delete("/{item_id}")
def delete_hotwheel(item_id: int, db: Session = Depends(get_db)):
    hw = db.query(HotWheel).filter(HotWheel.id == item_id).first()
    if not hw:
        raise HTTPException(status_code=404, detail="Hot Wheel not found")
    db.delete(hw)
    db.commit()
    return {"message": f"Hot Wheel '{hw.model_name}' deleted successfully"}
