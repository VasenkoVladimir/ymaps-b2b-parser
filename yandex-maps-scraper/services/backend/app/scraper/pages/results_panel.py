from __future__ import annotations

import re
from urllib.parse import urljoin
from urllib.parse import urlparse, urlunparse

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import Locator, Page

from app.core.config import get_settings
from app.scraper.selectors import yandex_maps as sel

settings = get_settings()


class ResultsPanel:
    def __init__(self, page: Page) -> None:
        self.page = page

    @property
    def panel(self) -> Locator:
        return self.page.locator(sel.RESULTS_PANEL).first

    @property
    def items(self) -> Locator:
        return self.page.locator(sel.RESULT_ITEMS)

    async def count_items(self) -> int:
        return await self.items.count()

    async def collect_item_snapshots(self) -> list[dict]:
        raw_items = await self.items.evaluate_all(
            """
            (nodes, selectors) => nodes.map((node) => {
              const snippet = node.closest(selectors.snippet) || node.parentElement;
              const text = (selector) => {
                const element = snippet?.querySelector(selector);
                return element?.textContent?.trim() || null;
              };
              return {
                href: node.getAttribute('href'),
                title: text(selectors.title),
                category: text(selectors.category),
                address: text(selectors.address),
                hours: text(selectors.hours),
                rating: text(selectors.rating),
                reviews_count: text(selectors.reviews_count),
              };
            })
            """,
            {
                "snippet": "[class*='search-business-snippet-view'], [class*='search-snippet-view'], li",
                "title": sel.RESULT_TITLE,
                "category": sel.RESULT_CATEGORY,
                "address": sel.RESULT_ADDRESS,
                "hours": sel.RESULT_HOURS,
                "rating": sel.RESULT_RATING,
                "reviews_count": sel.RESULT_REVIEWS_COUNT,
            },
        )

        collected: list[dict] = []
        for item in raw_items:
            href = item.get("href")
            if not href:
                continue
            source_url = self._normalize_href(href)
            category = item.get("category")
            collected.append(
                {
                    "source": "yandex_maps",
                    "source_org_id": self._extract_org_id(source_url),
                    "source_url": source_url,
                    "title": item.get("title"),
                    "primary_category": None,
                    "all_categories_json": [],
                    "address_full": item.get("address"),
                    "short_address": item.get("address"),
                    "hours_text": item.get("hours"),
                    "rating": self._parse_float(item.get("rating")),
                    "reviews_count": self._parse_int(item.get("reviews_count")),
                    "raw_payload_json": {
                        "source_url": source_url,
                        "source": "results_snippet",
                        "snippet_category": category,
                    },
                }
            )

        return collected

    async def open_item(self, index: int) -> None:
        href = await self.items.nth(index).get_attribute("href")
        if not href:
            return
        await self.page.goto(self._normalize_href(href), wait_until="domcontentloaded")
        await self.page.wait_for_timeout(4000)

    async def scroll_once(self) -> bool:
        try:
            await self.panel.evaluate("(node) => { node.scrollTop = node.scrollHeight; }", timeout=5000)
            await self.page.wait_for_timeout(1500)
            return True
        except PlaywrightError:
            return False

    def _normalize_href(self, href: str) -> str:
        if href.startswith("/"):
            href = urljoin(settings.ya_maps_base_url, href)

        href = href.split("?", 1)[0]
        href = re.sub(r"/(reviews|photos|gallery|menu|prices|services)/?$", "", href)
        parsed = urlparse(href)
        base = urlparse(settings.ya_maps_base_url)
        normalized = parsed._replace(scheme=base.scheme, netloc=base.netloc, path=parsed.path.rstrip("/") + "/", query="", fragment="")
        return urlunparse(normalized)

    def _extract_org_id(self, url: str) -> str | None:
        match = re.search(r"/org/[^/]+/(\d+)", url)
        if match:
            return match.group(1)
        return None

    def _parse_float(self, value: str | None) -> float | None:
        if not value:
            return None
        cleaned = value.replace(",", ".").strip()
        match = re.search(r"\d+(?:\.\d+)?", cleaned)
        return float(match.group(0)) if match else None

    def _parse_int(self, value: str | None) -> int | None:
        if not value:
            return None
        digits = re.sub(r"\D+", "", value)
        return int(digits) if digits else None
