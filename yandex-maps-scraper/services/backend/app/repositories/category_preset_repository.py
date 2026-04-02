from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.category_preset import CategoryPreset
from app.schemas.category_preset import CategoryPresetCreate


class CategoryPresetRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self) -> list[CategoryPreset]:
        return list(self.db.scalars(select(CategoryPreset).order_by(CategoryPreset.name.asc())).all())

    def create(self, payload: CategoryPresetCreate) -> CategoryPreset:
        preset = CategoryPreset(
            name=payload.name,
            categories_json=payload.categories,
            description=payload.description,
        )
        self.db.add(preset)
        self.db.commit()
        self.db.refresh(preset)
        return preset

