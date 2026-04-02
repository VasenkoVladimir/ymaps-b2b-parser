from __future__ import annotations

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.models.search_job import SearchJob
from app.schemas.search_job import SearchJobCreate


class SearchJobRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, payload: SearchJobCreate) -> SearchJob:
        job = SearchJob(
            keywords_json=payload.keywords,
            categories_json=payload.categories,
            region=payload.region,
            city=payload.city,
            max_results=payload.max_results,
            max_scrolls=payload.max_scrolls,
            open_each_card=payload.open_each_card,
            save_raw_html=payload.save_raw_html,
            headless=payload.headless,
            interactive=payload.interactive,
            delay_min_ms=payload.delay_min_ms,
            delay_max_ms=payload.delay_max_ms,
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def get(self, job_id: int) -> SearchJob | None:
        return self.db.get(SearchJob, job_id)

    def list(self) -> tuple[list[SearchJob], int]:
        items = self.db.scalars(select(SearchJob).order_by(desc(SearchJob.created_at))).all()
        total = self.db.scalar(select(func.count()).select_from(SearchJob)) or 0
        return list(items), total

    def save(self, job: SearchJob) -> SearchJob:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job
