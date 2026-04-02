from app.core.config import get_settings
from fastapi import APIRouter

router = APIRouter()


@router.get("")
def get_settings_payload() -> dict:
    settings = get_settings()
    return {
        "app_name": settings.app_name,
        "app_env": settings.app_env,
        "playwright_browser": settings.playwright_browser,
        "playwright_timeout_ms": settings.playwright_timeout_ms,
        "exports_dir": str(settings.exports_dir),
        "artifacts_dir": str(settings.artifacts_dir),
        "logs_dir": str(settings.logs_dir),
    }

