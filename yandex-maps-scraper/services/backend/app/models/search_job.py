from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import JobStatus
from app.db.base import Base
from app.models.mixins import TimestampMixin


class SearchJob(TimestampMixin, Base):
    __tablename__ = "search_jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[str] = mapped_column(String(50), default=JobStatus.PENDING.value)
    keywords_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    categories_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    region: Mapped[str] = mapped_column(String(255))
    city: Mapped[str] = mapped_column(String(255))
    max_results: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_scrolls: Mapped[int] = mapped_column(Integer, default=20)
    open_each_card: Mapped[bool] = mapped_column(Boolean, default=False)
    save_raw_html: Mapped[bool] = mapped_column(Boolean, default=False)
    headless: Mapped[bool] = mapped_column(Boolean, default=True)
    interactive: Mapped[bool] = mapped_column(Boolean, default=False)
    delay_min_ms: Mapped[int] = mapped_column(Integer, default=700)
    delay_max_ms: Mapped[int] = mapped_column(Integer, default=1500)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    progress_current: Mapped[int] = mapped_column(Integer, default=0)
    progress_total: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    log_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    organization_links = relationship("JobOrganizationLink", back_populates="job", cascade="all, delete-orphan")
