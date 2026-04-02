import unittest

from app.scraper.pages.results_panel import ResultsPanel


class ResultsPanelTests(unittest.TestCase):
    def test_normalize_relative_href_uses_configured_base_url(self) -> None:
        panel = ResultsPanel(page=None)  # type: ignore[arg-type]

        normalized = panel._normalize_href("/maps/org/test/123/?ll=1,2")

        self.assertEqual(normalized, "https://yandex.ru/maps/org/test/123/")

    def test_normalize_href_strips_suffixes_and_query(self) -> None:
        panel = ResultsPanel(page=None)  # type: ignore[arg-type]

        normalized = panel._normalize_href("https://yandex.ru/maps/org/test/123/reviews/?from=tabbar")

        self.assertEqual(normalized, "https://yandex.ru/maps/org/test/123/")


if __name__ == "__main__":
    unittest.main()
