from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.organization_repository import OrganizationRepository
from app.schemas.export import ExportRead, ExportRequest
from app.services.export_service import ExportService

router = APIRouter()


@router.post("", response_model=ExportRead)
def export_data(payload: ExportRequest, db: Session = Depends(get_db)) -> ExportRead:
    repo = OrganizationRepository(db)
    organizations = repo.for_job(payload.job_id) if payload.job_id else repo.list()
    suffix = f"job_{payload.job_id}" if payload.job_id else "all"
    return ExportService().export(organizations, payload.format, suffix=suffix)

