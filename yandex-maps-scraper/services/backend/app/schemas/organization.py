from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class OrganizationBase(BaseModel):
    source: str = "yandex_maps"
    source_org_id: str | None = None
    title: str
    primary_category: str | None = None
    all_categories_json: list[str] = Field(default_factory=list)
    address_full: str | None = None
    short_address: str | None = None
    region: str | None = None
    city: str | None = None
    district: str | None = None
    metro: str | None = None
    phones_json: list[str] = Field(default_factory=list)
    emails_json: list[str] = Field(default_factory=list)
    websites_json: list[str] = Field(default_factory=list)
    social_links_json: list[str] = Field(default_factory=list)
    hours_text: str | None = None
    hours_json: dict = Field(default_factory=dict)
    rating: float | None = None
    reviews_count: int | None = None
    description: str | None = None
    features_json: dict = Field(default_factory=dict)
    coordinates_lat: float | None = None
    coordinates_lon: float | None = None
    source_url: str | None = None
    search_query: str | None = None
    raw_html_path: str | None = None
    raw_payload_json: dict = Field(default_factory=dict)


class OrganizationRead(OrganizationBase, ORMModel):
    id: int
    first_seen_at: datetime
    last_seen_at: datetime
    created_at: datetime
    updated_at: datetime
