from __future__ import annotations

import json
from pathlib import Path

from app.db.session import SessionLocal
from app.core.enums import ExportFormat
from app.models.search_job import SearchJob
from app.repositories.organization_repository import OrganizationRepository
from app.repositories.search_job_repository import SearchJobRepository
from app.schemas.organization import OrganizationBase
from app.scraper.browser.session import BrowserSession
from app.scraper.pages.org_card_page import OrgCardPage
from app.scraper.pages.results_panel import ResultsPanel
from app.scraper.pages.search_page import SearchPage
from app.scraper.parsers.organization_parser import OrganizationParser
from app.scraper.utils.artifacts import save_html, save_screenshot
from app.scraper.utils.random_delay import random_delay_ms
from app.services.export_service import ExportService
from app.services.job_service import JobService


class SearchJobRunner:
    INTERACTIVE_CAPTCHA_TIMEOUT_MS = 15 * 60 * 1000
    INTERACTIVE_POLL_INTERVAL_MS = 2000

    def __init__(self) -> None:
        self.job_service = JobService()
        self.org_parser = OrganizationParser()

    async def run(self, job_id: int) -> None:
        db = SessionLocal()
        try:
            job_repo = SearchJobRepository(db)
            job = job_repo.get(job_id)
            if job is None:
                return

            self.job_service.mark_running(job)
            if job.max_results is not None:
                job.progress_total = job.max_results
            job_repo.save(job)

            async with BrowserSession(headless=job.headless and not job.interactive, interactive=job.interactive) as session:
                assert session.page is not None
                page = session.page
                search_page = SearchPage(page)
                results_panel = ResultsPanel(page)
                org_card_page = OrgCardPage(page)

                await search_page.open()
                self.job_service.mark_progress(job, "Yandex Maps opened", current=0)
                job_repo.save(job)
                if not await self._handle_manual_intervention(job, job_repo, search_page, "open"):
                    job_repo.save(job)
                    return

                await search_page.set_region_context(job.region, job.city)
                if job.interactive:
                    self.job_service.mark_progress(
                        job,
                        "Interactive mode enabled: browser is visible, you can watch the scraping flow",
                        current=0,
                    )
                    job_repo.save(job)

                queries = self._build_queries(job)
                processed_total = 0
                seen_organization_keys: set[str] = set()

                for query in queries:
                    if job.max_results is not None and processed_total >= job.max_results:
                        self.job_service.mark_completed(job, "Stopped by max_results")
                        job_repo.save(job)
                        return

                    await search_page.search(query)
                    self.job_service.mark_progress(job, f"Search submitted: {query}", current=processed_total)
                    job_repo.save(job)
                    if not await self._handle_manual_intervention(job, job_repo, search_page, f"query: {query}"):
                        job_repo.save(job)
                        return

                    collected_by_key: dict[str, dict] = {}
                    no_growth_scrolls = 0
                    last_count = 0

                    for scroll_idx in range(job.max_scrolls):
                        for snapshot in await results_panel.collect_item_snapshots():
                            snapshot_key = self._build_snapshot_key(snapshot)
                            if snapshot_key:
                                collected_by_key.setdefault(snapshot_key, snapshot)

                        current_count = len(collected_by_key)
                        self.job_service.mark_progress(
                            job,
                            f"Query '{query}': collected {current_count} unique cards after scroll {scroll_idx + 1}",
                            current=processed_total,
                        )
                        job_repo.save(job)

                        if job.max_results is not None and processed_total + current_count >= job.max_results:
                            break

                        if current_count <= last_count:
                            no_growth_scrolls += 1
                        else:
                            no_growth_scrolls = 0

                        if no_growth_scrolls >= 3:
                            break

                        last_count = current_count
                        if not await results_panel.scroll_once():
                            self.job_service.mark_progress(
                                job,
                                f"Query '{query}': results panel not found for scroll {scroll_idx + 1}",
                                current=processed_total,
                            )
                            job_repo.save(job)
                            break

                    limit = len(collected_by_key)
                    if job.max_results is not None:
                        limit = min(limit, max(job.max_results - processed_total, 0))

                    for snapshot in list(collected_by_key.values())[:limit]:
                        if job.max_results is not None and processed_total >= job.max_results:
                            self.job_service.mark_completed(job, "Stopped by max_results")
                            job_repo.save(job)
                            return

                        raw_html_path = None
                        raw_data = dict(snapshot)

                        try:
                            if job.open_each_card and snapshot.get("source_url"):
                                self._append_job_log(job.id, f"Opening card: {snapshot.get('title') or snapshot.get('source_url')}")
                                await page.goto(snapshot["source_url"], wait_until="domcontentloaded", timeout=15000)
                                self._append_job_log(job.id, f"Card opened: {snapshot.get('title') or snapshot.get('source_url')}")
                                await page.wait_for_timeout(3000)
                                if job.save_raw_html:
                                    raw_html_path = await save_html(page, job.id, f"query_{processed_total + 1}")
                                    self._append_job_log(job.id, f"Saved raw HTML for: {snapshot.get('title') or snapshot.get('source_url')}")
                                card_data = await org_card_page.extract()
                                self._append_job_log(job.id, f"Extracted card data: {card_data.get('title') or snapshot.get('source_url')}")
                                raw_data = self._merge_scraped_data(snapshot, card_data)
                                self._append_job_log(job.id, f"Merged snippet and card data: {raw_data.get('title') or snapshot.get('source_url')}")
                                self._dump_debug_payload(job.id, processed_total + 1, raw_data)
                            elif job.save_raw_html:
                                raw_html_path = await save_html(page, job.id, f"query_{processed_total + 1}")
                        except Exception as item_exc:
                            screenshot_path = await save_screenshot(page, job.id, f"item_{processed_total + 1}_failure")
                            self.job_service.mark_progress(
                                job,
                                f"Skipped broken card: {snapshot.get('title') or snapshot.get('source_url')} ({item_exc}). Screenshot: {screenshot_path}",
                                current=processed_total,
                            )
                            job_repo.save(job)
                            continue

                        parsed = self.org_parser.parse(
                            raw_data=raw_data,
                            region=job.region,
                            city=job.city,
                            search_query=query,
                            raw_html_path=raw_html_path,
                        )
                        self._append_job_log(job.id, f"Parsed organization payload: {parsed.title}")

                        organization_key = self._build_org_key(parsed)
                        if organization_key in seen_organization_keys:
                            self.job_service.mark_progress(
                                job,
                                f"Skipped duplicate organization: {parsed.title}",
                                current=processed_total,
                            )
                            job_repo.save(job)
                            continue

                        self._save_organization(db, job, parsed, query, processed_total + 1)
                        self._append_job_log(job.id, f"Organization persisted: {parsed.title}")
                        seen_organization_keys.add(organization_key)
                        processed_total += 1

                        self.job_service.mark_progress(
                            job,
                            f"Saved organization #{processed_total}: {parsed.title}",
                            current=processed_total,
                        )
                        job_repo.save(job)
                        await page.wait_for_timeout(random_delay_ms(job.delay_min_ms, job.delay_max_ms))

                self.job_service.mark_completed(job, f"Completed. Saved organizations: {processed_total}")
                job_repo.save(job)
                self._export_csv_for_job(db, job)
        except Exception as exc:
            try:
                if "page" in locals():
                    screenshot_path = await save_screenshot(page, job.id, "failure")
                    self.job_service.mark_failed(job, f"{exc}. Screenshot: {screenshot_path}")
                else:
                    self.job_service.mark_failed(job, str(exc))
            finally:
                if "job" in locals():
                    SearchJobRepository(db).save(job)
        finally:
            db.close()

    def _build_queries(self, job: SearchJob) -> list[str]:
        items = []
        items.extend(job.keywords_json)
        items.extend(job.categories_json)
        return [f"{item} {job.city}".strip() for item in items]

    def _save_organization(
        self,
        db,
        job: SearchJob,
        org_payload: OrganizationBase,
        query: str,
        position: int,
    ) -> None:
        fresh_job = SearchJobRepository(db).get(job.id)
        if fresh_job is None:
            return
        org_repo = OrganizationRepository(db)
        organization = org_repo.upsert(org_payload)
        org_repo.link_to_job(fresh_job, organization, query, position)
        org_repo.commit()

    def _build_org_key(self, payload: OrganizationBase) -> str:
        if payload.source_org_id:
            return f"id:{payload.source_org_id}"
        if payload.title and payload.address_full:
            return f"title_address:{payload.title.lower()}::{payload.address_full.lower()}"
        if payload.title and payload.phones_json:
            return f"title_phone:{payload.title.lower()}::{payload.phones_json[0]}"
        return f"url:{payload.source_url or payload.title}"

    def _build_snapshot_key(self, snapshot: dict) -> str | None:
        source_org_id = snapshot.get("source_org_id")
        if source_org_id:
            return f"id:{source_org_id}"

        title = snapshot.get("title")
        address = snapshot.get("address_full")
        if title and address:
            return f"title_address:{title.lower()}::{address.lower()}"

        source_url = snapshot.get("source_url")
        if source_url:
            return f"url:{source_url}"

        return None

    def _append_job_log(self, job_id: int, message: str) -> None:
        self.job_service.log_service.append(job_id, message)

    def _dump_debug_payload(self, job_id: int, position: int, payload: dict) -> None:
        artifact_dir = Path(__file__).resolve().parents[5] / "data" / "artifacts" / f"job_{job_id}"
        artifact_dir.mkdir(parents=True, exist_ok=True)
        debug_path = artifact_dir / f"merged_{position}.json"
        debug_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _merge_scraped_data(self, snapshot: dict, card_data: dict) -> dict:
        merged = dict(snapshot)
        for field, value in card_data.items():
            merged[field] = self._prefer_value(merged.get(field), value)
        return merged

    def _prefer_value(self, current: object, incoming: object) -> object:
        if incoming is None:
            return current
        if isinstance(incoming, str):
            return incoming or current
        if isinstance(incoming, list):
            if not incoming:
                return current if current is not None else []
            result: list = []
            for item in [*(current or []), *incoming]:
                if item not in result:
                    result.append(item)
            return result
        if isinstance(incoming, dict):
            if not incoming:
                return current if current is not None else {}
            merged = dict(current or {})
            merged.update(incoming)
            return merged
        return incoming

    def _export_csv_for_job(self, db, job: SearchJob) -> None:
        try:
            organizations = OrganizationRepository(db).for_job(job.id)
            if not organizations:
                self.job_service.log_service.append(job.id, "CSV export skipped: no organizations saved")
                return

            export_result = ExportService().export(
                organizations,
                ExportFormat.CSV,
                suffix=f"job_{job.id}",
            )
            self.job_service.log_service.append(job.id, f"CSV export created: {export_result.path}")
        except Exception as exc:
            self.job_service.log_service.append(job.id, f"CSV export failed: {exc}")

    async def _handle_manual_intervention(
        self,
        job: SearchJob,
        job_repo: SearchJobRepository,
        search_page: SearchPage,
        stage: str,
    ) -> bool:
        if not await search_page.has_captcha():
            return True

        if not job.interactive:
            self.job_service.mark_attention(job, f"Captcha or manual intervention detected on {stage}")
            return False

        self.job_service.mark_attention(
            job,
            f"Captcha detected on {stage}. Solve it manually in the browser, waiting up to 15 minutes",
        )
        job_repo.save(job)

        elapsed_ms = 0
        while elapsed_ms < self.INTERACTIVE_CAPTCHA_TIMEOUT_MS:
            await search_page.page.wait_for_timeout(self.INTERACTIVE_POLL_INTERVAL_MS)
            elapsed_ms += self.INTERACTIVE_POLL_INTERVAL_MS
            if not await search_page.has_captcha():
                self.job_service.mark_progress(job, f"Manual intervention completed on {stage}, resuming job")
                job_repo.save(job)
                return True

            if elapsed_ms % 30000 == 0:
                waited_seconds = elapsed_ms // 1000
                self.job_service.mark_progress(
                    job,
                    f"Still waiting for manual intervention on {stage}: {waited_seconds}s",
                )
                job_repo.save(job)

        self.job_service.mark_attention(job, f"Manual intervention timeout on {stage}")
        return False
