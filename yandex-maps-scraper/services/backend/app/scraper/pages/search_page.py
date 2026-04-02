from __future__ import annotations

from urllib.parse import quote, urljoin

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import Page

from app.scraper.selectors import yandex_maps as sel


class SearchPage:
    def __init__(self, page: Page) -> None:
        self.page = page

    async def open(self) -> None:
        await self.page.goto(sel.BASE_URL, wait_until="domcontentloaded")
        await self.page.wait_for_timeout(2500)
        await self.accept_cookies_if_needed()

    async def has_captcha(self) -> bool:
        if self._is_captcha_url(self.page.url):
            return True
        return await self.page.locator(sel.CAPTCHA_MARKERS).count() > 0

    async def set_region_context(self, region: str, city: str) -> None:
        # Для MVP регион задается внутри поискового запроса.
        return None

    async def search(self, query: str) -> None:
        search_input = self.page.locator(sel.SEARCH_INPUT).first
        try:
            await search_input.click(timeout=5000)
            await search_input.fill(query, timeout=5000)
            await search_input.press("Enter", timeout=5000)
            await self.page.wait_for_timeout(5000)
        except PlaywrightError:
            # Если поле поиска не отвечает, открываем страницу результатов напрямую.
            search_url = self._build_search_url(query)
            await self.page.goto(search_url, wait_until="domcontentloaded")
            await self.page.wait_for_timeout(5000)

    async def accept_cookies_if_needed(self) -> None:
        button = self.page.locator(sel.GDPR_ACCEPT_ALL)
        if await button.count():
            await button.click()
            await self.page.wait_for_timeout(1500)

    def _build_search_url(self, query: str) -> str:
        encoded_query = quote(query.strip())
        return urljoin(sel.BASE_URL, f"search/{encoded_query}/")

    def _is_captcha_url(self, url: str) -> bool:
        current_url = url.lower()
        return any(marker in current_url for marker in sel.CAPTCHA_URL_MARKERS)
