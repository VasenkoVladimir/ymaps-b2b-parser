from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.organization_repository import OrganizationRepository
from app.schemas.organization import OrganizationRead

router = APIRouter()


@router.get("", response_model=list[OrganizationRead])
def list_organizations(job_id: int | None = Query(default=None), db: Session = Depends(get_db)) -> list[OrganizationRead]:
    repo = OrganizationRepository(db)
    if job_id is not None:
        return repo.for_job(job_id)
    return repo.list()


@router.get("/{organization_id}", response_model=OrganizationRead)
def get_organization(organization_id: int, db: Session = Depends(get_db)) -> OrganizationRead:
    repo = OrganizationRepository(db)
    organization = repo.get(organization_id)
    if organization is None:
        raise HTTPException(status_code=404, detail="Organization not found")
    return organization

