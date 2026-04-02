from __future__ import annotations

from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from app.core.config import get_settings

settings = get_settings()


class BrowserSession:
    def __init__(self, headless: bool, interactive: bool = False) -> None:
        self.headless = headless
        self.interactive = interactive
        self._playwright = None
        self.browser: Browser | None = None
        self.context: BrowserContext | None = None
        self.page: Page | None = None

    async def __aenter__(self) -> "BrowserSession":
        self._playwright = await async_playwright().start()
        browser_factory = getattr(self._playwright, settings.playwright_browser)
        self.browser = await browser_factory.launch(
            headless=self.headless,
            slow_mo=250 if self.interactive else 0,
        )
        self.context = await self.browser.new_context(locale="ru-RU")
        self.page = await self.context.new_page()
        self.page.set_default_timeout(settings.playwright_timeout_ms)
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self._playwright:
            await self._playwright.stop()
