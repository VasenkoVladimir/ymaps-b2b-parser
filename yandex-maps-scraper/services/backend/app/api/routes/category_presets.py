from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.category_preset_repository import CategoryPresetRepository
from app.schemas.category_preset import CategoryPresetCreate, CategoryPresetRead

router = APIRouter()


@router.get("", response_model=list[CategoryPresetRead])
def list_presets(db: Session = Depends(get_db)) -> list[CategoryPresetRead]:
    return CategoryPresetRepository(db).list()


@router.post("", response_model=CategoryPresetRead)
def create_preset(payload: CategoryPresetCreate, db: Session = Depends(get_db)) -> CategoryPresetRead:
    return CategoryPresetRepository(db).create(payload)

