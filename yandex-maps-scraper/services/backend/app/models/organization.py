from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, utcnow


class Organization(TimestampMixin, Base):
    __tablename__ = "organizations"

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(100), default="yandex_maps")
    source_org_id: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)
    title: Mapped[str] = mapped_column(String(500))
    primary_category: Mapped[str | None] = mapped_column(String(255), nullable=True)
    all_categories_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    address_full: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    short_address: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    region: Mapped[str | None] = mapped_column(String(255), nullable=True)
    city: Mapped[str | None] = mapped_column(String(255), nullable=True)
    district: Mapped[str | None] = mapped_column(String(255), nullable=True)
    metro: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phones_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    emails_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    websites_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    social_links_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    hours_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    hours_json: Mapped[dict] = mapped_column(JSON, default=dict)
    rating: Mapped[float | None] = mapped_column(Float, nullable=True)
    reviews_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    features_json: Mapped[dict] = mapped_column(JSON, default=dict)
    coordinates_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    coordinates_lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    search_query: Mapped[str | None] = mapped_column(String(500), nullable=True)
    raw_html_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    raw_payload_json: Mapped[dict] = mapped_column(JSON, default=dict)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    job_links = relationship("JobOrganizationLink", back_populates="organization", cascade="all, delete-orphan")
