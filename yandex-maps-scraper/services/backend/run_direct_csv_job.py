from __future__ import annotations

import argparse
import asyncio
import json
from datetime import datetime
from pathlib import Path

from app.core.enums import ExportFormat
from app.schemas.organization import OrganizationBase
from app.scraper.browser.session import BrowserSession
from app.scraper.pages.org_card_page import OrgCardPage
from app.scraper.pages.results_panel import ResultsPanel
from app.scraper.pages.search_page import SearchPage
from app.scraper.parsers.organization_parser import OrganizationParser
from app.scraper.utils.artifacts import save_html, save_screenshot
from app.scraper.utils.random_delay import random_delay_ms
from app.services.export_service import ExportService


class DirectCsvRunner:
    INTERACTIVE_CAPTCHA_TIMEOUT_MS = 15 * 60 * 1000
    INTERACTIVE_POLL_INTERVAL_MS = 2000

    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.org_parser = OrganizationParser()
        self.run_id = int(datetime.utcnow().timestamp())
        self.log_path = Path(__file__).resolve().parents[1] / "data" / "logs" / f"direct_run_{self.run_id}.log"
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    async def run(self) -> str:
        seen_organization_keys: set[str] = set()
        results: list[dict] = []

        async with BrowserSession(
            headless=self.args.headless and not self.args.interactive,
            interactive=self.args.interactive,
        ) as session:
            assert session.page is not None
            page = session.page
            search_page = SearchPage(page)
            results_panel = ResultsPanel(page)
            org_card_page = OrgCardPage(
                page,
                enable_website_email_fallback=self.args.enable_website_email_fallback,
            )

            await search_page.open()
            self._log("Yandex Maps opened")
            if not await self._handle_manual_intervention(search_page, "open"):
                raise RuntimeError("Captcha/manual intervention timeout on open")

            await search_page.set_region_context(self.args.region, self.args.city)
            if self.args.interactive:
                self._log("Interactive mode enabled: browser is visible")

            for query in self._build_queries():
                if len(results) >= self.args.max_results:
                    break

                await search_page.search(query)
                self._log(f"Search submitted: {query}")
                if not await self._handle_manual_intervention(search_page, f"query: {query}"):
                    raise RuntimeError(f"Captcha/manual intervention timeout on query: {query}")

                collected_by_key: dict[str, dict] = {}
                no_growth_scrolls = 0
                last_count = 0

                for scroll_idx in range(self.args.max_scrolls):
                    for snapshot in await results_panel.collect_item_snapshots():
                        snapshot_key = self._build_snapshot_key(snapshot)
                        if snapshot_key:
                            collected_by_key.setdefault(snapshot_key, snapshot)

                    current_count = len(collected_by_key)
                    self._log(f"Query '{query}': collected {current_count} unique cards after scroll {scroll_idx + 1}")

                    if len(results) + current_count >= self.args.max_results:
                        break

                    if current_count <= last_count:
                        no_growth_scrolls += 1
                    else:
                        no_growth_scrolls = 0

                    if no_growth_scrolls >= 3:
                        break

                    last_count = current_count
                    if not await results_panel.scroll_once():
                        self._log(f"Query '{query}': results panel not found for scroll {scroll_idx + 1}")
                        break

                limit = min(len(collected_by_key), max(self.args.max_results - len(results), 0))

                for snapshot in list(collected_by_key.values())[:limit]:
                    if len(results) >= self.args.max_results:
                        break

                    raw_html_path = None
                    raw_data = dict(snapshot)

                    try:
                        should_open_card = (
                            snapshot.get("source_url")
                            and (
                                self.args.open_each_card
                                or self._should_enrich_contacts(snapshot)
                            )
                        )
                        if should_open_card:
                            self._log(f"Opening card: {snapshot.get('title') or snapshot.get('source_url')}")
                            await page.goto(snapshot["source_url"], wait_until="domcontentloaded", timeout=15000)
                            await page.wait_for_timeout(3000)
                            if self.args.save_raw_html:
                                raw_html_path = await save_html(page, self.run_id, f"query_{len(results) + 1}")
                            card_data = await org_card_page.extract()
                            raw_data = self._merge_scraped_data(snapshot, card_data)
                            self._dump_debug_payload(len(results) + 1, raw_data)
                        elif self.args.save_raw_html:
                            raw_html_path = await save_html(page, self.run_id, f"query_{len(results) + 1}")
                    except Exception as item_exc:
                        screenshot_path = await save_screenshot(page, self.run_id, f"item_{len(results) + 1}_failure")
                        self._log(
                            f"Skipped broken card: {snapshot.get('title') or snapshot.get('source_url')} ({item_exc}). Screenshot: {screenshot_path}"
                        )
                        continue

                    parsed = self.org_parser.parse(
                        raw_data=raw_data,
                        region=self.args.region,
                        city=self.args.city,
                        search_query=query,
                        raw_html_path=raw_html_path,
                    )

                    organization_key = self._build_org_key(parsed)
                    if organization_key in seen_organization_keys:
                        self._log(f"Skipped duplicate organization: {parsed.title}")
                        continue

                    results.append(parsed.model_dump())
                    seen_organization_keys.add(organization_key)
                    self._log(f"Saved organization #{len(results)}: {parsed.title}")
                    await page.wait_for_timeout(random_delay_ms(self.args.delay_min_ms, self.args.delay_max_ms))

        export_result = ExportService().export_payloads(
            payloads=results,
            export_format=ExportFormat.CSV,
            suffix=self.args.output_suffix,
        )
        self._log(f"CSV export created: {export_result.path}")
        return export_result.path

    async def _handle_manual_intervention(self, search_page: SearchPage, stage: str) -> bool:
        if not await search_page.has_captcha():
            return True

        if not self.args.interactive:
            self._log(f"Captcha or manual intervention detected on {stage}")
            return False

        self._log(f"Captcha detected on {stage}. Solve it manually in the browser, waiting up to 15 minutes")
        elapsed_ms = 0
        while elapsed_ms < self.INTERACTIVE_CAPTCHA_TIMEOUT_MS:
            await search_page.page.wait_for_timeout(self.INTERACTIVE_POLL_INTERVAL_MS)
            elapsed_ms += self.INTERACTIVE_POLL_INTERVAL_MS
            if not await search_page.has_captcha():
                self._log(f"Manual intervention completed on {stage}, resuming run")
                return True
            if elapsed_ms % 30000 == 0:
                self._log(f"Still waiting for manual intervention on {stage}: {elapsed_ms // 1000}s")
        return False

    def _build_queries(self) -> list[str]:
        queries: list[str] = []
        for query in self.args.query or []:
            cleaned_query = " ".join((query or "").split())
            if cleaned_query and cleaned_query not in queries:
                queries.append(cleaned_query)

        if queries:
            return queries

        items = []
        keyword = (self.args.keyword or "").strip()
        category = (self.args.category or "").strip()
        if keyword:
            items.append(keyword)
        if category:
            items.append(category)
        return [f"{item} {self.args.city}".strip() for item in items]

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

    def _should_enrich_contacts(self, snapshot: dict) -> bool:
        if not self.args.enrich_missing_contacts:
            return False
        contact_fields = (
            snapshot.get("phones_json"),
            snapshot.get("emails_json"),
            snapshot.get("websites_json"),
            snapshot.get("social_links_json"),
        )
        return not any(contact_fields)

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

    def _dump_debug_payload(self, position: int, payload: dict) -> None:
        artifact_dir = Path(__file__).resolve().parents[1] / "data" / "artifacts" / f"direct_run_{self.run_id}"
        artifact_dir.mkdir(parents=True, exist_ok=True)
        debug_path = artifact_dir / f"merged_{position}.json"
        debug_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _log(self, message: str) -> None:
        with self.log_path.open("a", encoding="utf-8") as file:
            file.write(message.rstrip() + "\n")
        print(message, flush=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Direct CSV scraping without SQLite persistence")
    parser.add_argument(
        "--query",
        action="append",
        default=[],
        help="Полный поисковый запрос. Параметр можно передавать много раз.",
    )
    parser.add_argument("--keyword", default="стоматология")
    parser.add_argument("--category", default="")
    parser.add_argument("--region", default="Москва")
    parser.add_argument("--city", default="Москва")
    parser.add_argument("--max-results", type=int, default=1000)
    parser.add_argument("--max-scrolls", type=int, default=120)
    # Для массового режима держим короткий, но не нулевой джиттер.
    parser.add_argument("--delay-min-ms", type=int, default=250)
    parser.add_argument("--delay-max-ms", type=int, default=500)
    parser.add_argument("--open-each-card", action="store_true", default=False)
    parser.add_argument("--save-raw-html", action="store_true", default=False)
    parser.add_argument("--headless", action="store_true", default=False)
    parser.add_argument("--interactive", action="store_true", default=True)
    parser.add_argument("--enrich-missing-contacts", action="store_true", default=True)
    parser.add_argument("--enable-website-email-fallback", action="store_true", default=False)
    parser.add_argument("--output-suffix", default="direct_moscow_dentistry_bulk")
    return parser


async def main() -> None:
    args = build_parser().parse_args()
    runner = DirectCsvRunner(args)
    result_path = await runner.run()
    print(f"CSV_PATH={result_path}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
