from __future__ import annotations

from datetime import datetime, timezone

from app.core.enums import JobStatus
from app.models.search_job import SearchJob
from app.services.job_log_service import JobLogService


class JobService:
    def __init__(self) -> None:
        self.log_service = JobLogService()

    def mark_running(self, job: SearchJob) -> None:
        job.status = JobStatus.RUNNING.value
        job.started_at = datetime.now(timezone.utc)
        job.last_message = "Job started"
        job.log_path = self.log_service.append(job.id, "Job started")

    def mark_progress(self, job: SearchJob, message: str, current: int | None = None, total: int | None = None) -> None:
        if current is not None:
            job.progress_current = current
        if total is not None:
            job.progress_total = total
        job.last_message = message
        job.log_path = self.log_service.append(job.id, message)

    def mark_completed(self, job: SearchJob, message: str) -> None:
        job.status = JobStatus.COMPLETED.value
        job.finished_at = datetime.now(timezone.utc)
        job.last_message = message
        job.log_path = self.log_service.append(job.id, message)

    def mark_failed(self, job: SearchJob, message: str) -> None:
        job.status = JobStatus.FAILED.value
        job.finished_at = datetime.now(timezone.utc)
        job.error_message = message
        job.last_message = message
        job.log_path = self.log_service.append(job.id, message)

    def mark_attention(self, job: SearchJob, message: str) -> None:
        job.status = JobStatus.NEEDS_ATTENTION.value
        job.last_message = message
        job.log_path = self.log_service.append(job.id, message)

