import unittest

from app.schemas.search_job import SearchJobCreate


class SearchJobSchemaTests(unittest.TestCase):
    def test_search_job_requires_keyword_or_category(self) -> None:
        with self.assertRaises(ValueError):
            SearchJobCreate(
                keywords=[],
                categories=[],
                region="Свердловская область",
                city="Екатеринбург",
            )

    def test_search_job_rejects_invalid_delay_range(self) -> None:
        with self.assertRaises(ValueError):
            SearchJobCreate(
                keywords=["кафе"],
                categories=[],
                region="Свердловская область",
                city="Екатеринбург",
                delay_min_ms=1500,
                delay_max_ms=700,
            )

    def test_search_job_accepts_interactive_mode(self) -> None:
        payload = SearchJobCreate(
            keywords=["стоматология"],
            categories=[],
            region="Свердловская область",
            city="Екатеринбург",
            interactive=True,
        )

        self.assertTrue(payload.interactive)

    def test_search_job_defaults_to_fast_mode_without_opening_cards(self) -> None:
        payload = SearchJobCreate(
            keywords=["стоматология"],
            categories=[],
            region="Свердловская область",
            city="Екатеринбург",
        )

        self.assertFalse(payload.open_each_card)


if __name__ == "__main__":
    unittest.main()
