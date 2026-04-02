from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from app.core.enums import JobStatus
from app.schemas.common import ORMModel


class SearchJobCreate(BaseModel):
    keywords: list[str] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)
    region: str
    city: str
    max_results: int | None = Field(default=None, ge=1)
    max_scrolls: int = Field(default=20, ge=1)
    open_each_card: bool = False
    save_raw_html: bool = False
    headless: bool = True
    interactive: bool = False
    delay_min_ms: int = Field(default=700, ge=0)
    delay_max_ms: int = Field(default=1500, ge=0)

    @model_validator(mode="after")
    def validate_delays(self) -> "SearchJobCreate":
        if self.delay_min_ms > self.delay_max_ms:
            raise ValueError("delay_min_ms must be <= delay_max_ms")
        if not self.keywords and not self.categories:
            raise ValueError("At least one keyword or category is required")
        return self


class SearchJobRead(ORMModel):
    id: int
    status: JobStatus
    keywords_json: list[str]
    categories_json: list[str]
    region: str
    city: str
    max_results: int | None
    max_scrolls: int
    open_each_card: bool
    save_raw_html: bool
    headless: bool
    interactive: bool
    delay_min_ms: int
    delay_max_ms: int
    started_at: datetime | None
    finished_at: datetime | None
    progress_current: int
    progress_total: int | None
    last_message: str | None
    error_message: str | None
    log_path: str | None
    created_at: datetime
    updated_at: datetime


class SearchJobListResponse(BaseModel):
    items: list[SearchJobRead]
    total: int
