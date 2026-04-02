from pydantic import BaseModel

from app.core.enums import ExportFormat


class ExportRequest(BaseModel):
    job_id: int | None = None
    format: ExportFormat


class ExportRead(BaseModel):
    file_name: str
    format: ExportFormat
    path: str

