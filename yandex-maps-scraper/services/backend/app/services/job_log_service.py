from __future__ import annotations

from pathlib import Path

from app.core.config import get_settings

settings = get_settings()


class JobLogService:
    def ensure_log_path(self, job_id: int) -> Path:
        path = settings.logs_dir / f"job_{job_id}.log"
        path.touch(exist_ok=True)
        return path

    def append(self, job_id: int, message: str) -> str:
        path = self.ensure_log_path(job_id)
        with path.open("a", encoding="utf-8") as file:
            file.write(message.rstrip() + "\n")
        return str(path)

