from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.search_job_repository import SearchJobRepository
from app.schemas.search_job import SearchJobCreate, SearchJobListResponse, SearchJobRead
from app.scraper.jobs.search_job_runner import SearchJobRunner
from app.services.job_runner import job_runner

router = APIRouter()


@router.get("", response_model=SearchJobListResponse)
def list_jobs(db: Session = Depends(get_db)) -> SearchJobListResponse:
    repo = SearchJobRepository(db)
    items, total = repo.list()
    return SearchJobListResponse(items=items, total=total)


@router.post("", response_model=SearchJobRead)
async def create_job(payload: SearchJobCreate, db: Session = Depends(get_db)) -> SearchJobRead:
    repo = SearchJobRepository(db)
    job = repo.create(payload)
    runner = SearchJobRunner()
    job_runner.start(job.id, runner.run(job.id))
    return job


@router.get("/{job_id}", response_model=SearchJobRead)
def get_job(job_id: int, db: Session = Depends(get_db)) -> SearchJobRead:
    repo = SearchJobRepository(db)
    job = repo.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
