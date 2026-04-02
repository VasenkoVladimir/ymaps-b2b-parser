from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class CategoryPresetCreate(BaseModel):
    name: str
    categories: list[str] = Field(default_factory=list)
    description: str | None = None


class CategoryPresetRead(ORMModel):
    id: int
    name: str
    categories_json: list[str]
    description: str | None
    created_at: datetime
    updated_at: datetime

