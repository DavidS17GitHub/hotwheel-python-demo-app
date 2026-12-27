"""API routes for Hot Wheels CRUD operations."""

import logging
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import not_, or_
from sqlalchemy.orm import Session
from typing import Optional

from app.config import get_settings
from app.database import get_db
from app.models import HotWheel
from app.schemas import HotWheelResponse, HotWheelListResponse
from app.azure_storage import upload_image, get_image_url, download_image, delete_image

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/hotwheels", tags=["Hot Wheels"])


def _save_image(image: Optional[UploadFile]) -> Optional[str]:
    """Upload the submitted image, if any, and return its blob URL."""
    if not image or not image.filename:
        return None
    try:
        return upload_image(image.file.read(), image.filename, image.content_type or "image/jpeg")
    except Exception as exc:
        logger.exception("Image upload failed")
        raise HTTPException(status_code=502, detail="Image upload to Azure Storage failed") from exc


# Only these are served as images; anything else is sent as a plain download
SAFE_IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp", "image/avif"}


def _public_image_url(hw: HotWheel) -> Optional[str]:
    """The URL the browser should use: through this app, or straight to storage."""
    if hw.image_url and get_settings().image_proxy:
        # The blob name in the query string changes when the image is replaced
        version = quote(hw.image_url.rsplit("/", 1)[-1])
        return f"{router.prefix}/{hw.id}/image?v={version}"
    return get_image_url(hw.image_url)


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
        image_url=_public_image_url(hw),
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
        is_hunt = or_(HotWheel.treasure_hunt.is_(True), HotWheel.super_treasure_hunt.is_(True))
        query = query.filter(is_hunt if treasure_hunt else not_(is_hunt))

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


@router.get("/{item_id}/image")
def get_hotwheel_image(item_id: int, db: Session = Depends(get_db)):
    """Stream a car's image from storage, for when the browser cannot reach it."""
    hw = db.query(HotWheel).filter(HotWheel.id == item_id).first()
    if not hw or not hw.image_url:
        raise HTTPException(status_code=404, detail="Image not found")
    try:
        image = download_image(hw.image_url)
    except Exception as exc:
        logger.exception("Image download failed")
        raise HTTPException(status_code=502, detail="Image download from Azure Storage failed") from exc
    if image is None:
        raise HTTPException(status_code=404, detail="Image not found")

    chunks, content_type = image
    if content_type not in SAFE_IMAGE_TYPES:
        content_type = "application/octet-stream"
    return StreamingResponse(chunks, media_type=content_type, headers={"X-Content-Type-Options": "nosniff"})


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
    image_url = _save_image(image)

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
def update_hotwheel(
    item_id: int,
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
    """Replace a Hot Wheel's details. The image is kept unless a new one is sent."""
    hw = db.query(HotWheel).filter(HotWheel.id == item_id).first()
    if not hw:
        raise HTTPException(status_code=404, detail="Hot Wheel not found")

    hw.model_name = model_name
    hw.series = series
    hw.year = year
    hw.color = color
    hw.treasure_hunt = treasure_hunt
    hw.super_treasure_hunt = super_treasure_hunt
    hw.purchase_price = purchase_price
    hw.current_value = current_value
    hw.notes = notes

    old_image_url = None
    new_image_url = _save_image(image)
    if new_image_url:
        old_image_url, hw.image_url = hw.image_url, new_image_url

    db.commit()
    db.refresh(hw)
    if old_image_url:
        delete_image(old_image_url)
    return _model_to_response(hw)


@router.delete("/{item_id}")
def delete_hotwheel(item_id: int, db: Session = Depends(get_db)):
    hw = db.query(HotWheel).filter(HotWheel.id == item_id).first()
    if not hw:
        raise HTTPException(status_code=404, detail="Hot Wheel not found")
    name, image_url = hw.model_name, hw.image_url
    db.delete(hw)
    db.commit()
    if image_url:
        delete_image(image_url)
    return {"message": f"Hot Wheel '{name}' deleted successfully"}
