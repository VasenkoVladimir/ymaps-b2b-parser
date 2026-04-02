from enum import StrEnum


class JobStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    STOPPED = "stopped"
    NEEDS_ATTENTION = "needs_attention"


class ExportFormat(StrEnum):
    CSV = "csv"
    JSONL = "jsonl"

