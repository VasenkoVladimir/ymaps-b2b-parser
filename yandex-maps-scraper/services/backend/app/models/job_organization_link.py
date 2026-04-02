from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import utcnow


class JobOrganizationLink(Base):
    __tablename__ = "job_organization_links"
    __table_args__ = (UniqueConstraint("job_id", "organization_id", name="uq_job_organization"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("search_jobs.id"))
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"))
    search_query: Mapped[str] = mapped_column(String(500))
    position: Mapped[int | None] = mapped_column(Integer, nullable=True)
    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    job = relationship("SearchJob", back_populates="organization_links")
    organization = relationship("Organization", back_populates="job_links")

