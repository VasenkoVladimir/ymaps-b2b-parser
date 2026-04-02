from __future__ import annotations

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.models.job_organization_link import JobOrganizationLink
from app.models.organization import Organization
from app.models.search_job import SearchJob
from app.models.mixins import utcnow
from app.schemas.organization import OrganizationBase


class OrganizationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self) -> list[Organization]:
        return list(self.db.scalars(select(Organization).order_by(Organization.updated_at.desc())).all())

    def get(self, organization_id: int) -> Organization | None:
        return self.db.get(Organization, organization_id)

    def for_job(self, job_id: int) -> list[Organization]:
        stmt = (
            select(Organization)
            .join(JobOrganizationLink, JobOrganizationLink.organization_id == Organization.id)
            .where(JobOrganizationLink.job_id == job_id)
            .order_by(JobOrganizationLink.position.asc())
        )
        return list(self.db.scalars(stmt).all())

    def upsert(self, payload: OrganizationBase) -> Organization:
        org = self._find_duplicate(payload)
        now = utcnow()

        if org is None:
            org = Organization(**payload.model_dump(), first_seen_at=now, last_seen_at=now)
            self.db.add(org)
        else:
            for field, value in payload.model_dump().items():
                merged = self._merge_value(getattr(org, field), value)
                setattr(org, field, merged)
            org.last_seen_at = now

        self.db.flush()
        return org

    def link_to_job(self, job: SearchJob, organization: Organization, search_query: str, position: int | None) -> None:
        exists_stmt = select(JobOrganizationLink).where(
            JobOrganizationLink.job_id == job.id,
            JobOrganizationLink.organization_id == organization.id,
        )
        existing = self.db.scalar(exists_stmt)
        if existing is not None:
            return

        link = JobOrganizationLink(
            job_id=job.id,
            organization_id=organization.id,
            search_query=search_query,
            position=position,
        )
        self.db.add(link)

    def commit(self) -> None:
        self.db.commit()

    def _find_duplicate(self, payload: OrganizationBase) -> Organization | None:
        if payload.source_org_id:
            stmt = select(Organization).where(
                Organization.source == payload.source,
                Organization.source_org_id == payload.source_org_id,
            )
            match = self.db.scalar(stmt)
            if match:
                return match

        if payload.title and payload.address_full:
            stmt = select(Organization).where(
                func.lower(Organization.title) == payload.title.lower(),
                func.lower(Organization.address_full) == payload.address_full.lower(),
            )
            match = self.db.scalar(stmt)
            if match:
                return match

        if payload.title and payload.phones_json:
            phone = payload.phones_json[0]
            stmt = select(Organization).where(
                and_(
                    func.lower(Organization.title) == payload.title.lower(),
                    Organization.phones_json.is_not(None),
                )
            )
            candidates = list(self.db.scalars(stmt).all())
            for candidate in candidates:
                if phone in (candidate.phones_json or []):
                    return candidate

        return None

    def _merge_value(self, current: object, incoming: object) -> object:
        if incoming is None:
            return current

        if isinstance(incoming, str):
            return incoming or current

        if isinstance(incoming, list):
            if not incoming:
                return current
            result: list = []
            for value in [*(current or []), *incoming]:
                if value not in result:
                    result.append(value)
            return result

        if isinstance(incoming, dict):
            if not incoming:
                return current
            merged = dict(current or {})
            merged.update(incoming)
            return merged

        return incoming
