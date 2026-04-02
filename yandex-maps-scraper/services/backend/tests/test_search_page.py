import unittest

from app.scraper.pages.search_page import SearchPage


class SearchPageTests(unittest.TestCase):
    def test_detects_captcha_url(self) -> None:
        page = SearchPage(page=None)  # type: ignore[arg-type]

        self.assertTrue(page._is_captcha_url("https://yandex.ru/showcaptcha?foo=bar"))

    def test_ignores_regular_maps_url(self) -> None:
        page = SearchPage(page=None)  # type: ignore[arg-type]

        self.assertFalse(page._is_captcha_url("https://yandex.ru/maps/search/%D1%81%D1%82%D0%BE%D0%BC%D0%B0%D1%82%D0%BE%D0%BB%D0%BE%D0%B3%D0%B8%D0%B8/"))


if __name__ == "__main__":
    unittest.main()
