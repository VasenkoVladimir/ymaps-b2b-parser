from __future__ import annotations

from pathlib import Path

from playwright.async_api import Page

from app.core.config import get_settings

settings = get_settings()


async def save_screenshot(page: Page, job_id: int, name: str) -> str:
    job_dir = settings.artifacts_dir / f"job_{job_id}"
    job_dir.mkdir(parents=True, exist_ok=True)
    path = job_dir / f"{name}.png"
    await page.screenshot(path=str(path), full_page=True)
    return str(path)


async def save_html(page: Page, job_id: int, name: str) -> str:
    job_dir = settings.artifacts_dir / f"job_{job_id}"
    job_dir.mkdir(parents=True, exist_ok=True)
    path = job_dir / f"{name}.html"
    path.write_text(await page.content(), encoding="utf-8")
    return str(path)

