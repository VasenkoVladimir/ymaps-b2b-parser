import unittest

from app.scraper.parsers.organization_parser import OrganizationParser


class OrganizationParserTests(unittest.TestCase):
    def setUp(self) -> None:
        self.parser = OrganizationParser()

    def test_normalizes_categories_description_hours_contacts_and_links(self) -> None:
        raw_data = {
            "title": "Тестовая стоматология",
            "primary_category": "До 9:00 PM",
            "all_categories_json": ["Стоматологическая клиника", "До 9:00 PM", "Детская стоматология"],
            "address_full": "Екатеринбург, ул. Ленина, 10этаж 2",
            "description": "Екатеринбург, ул. Ленина, 10",
            "phones_json": ["+7 (343) 111-11-11"],
            "emails_json": ["INFO@SITE.RU", "info@site.ru"],
            "websites_json": ["https://site.ru/", "https://site.ru/?utm_source=test"],
            "social_links_json": [
                "https://youtube.com/signin",
                "https://vk.com/test_dent",
                "https://youtube.com/watch?v=123",
            ],
            "hours_text": "Открыто до 9:00 PM",
            "raw_payload_json": {
                "state_business": {
                    "fullAddress": "Свердловская область, Екатеринбург, ул. Ленина, 10этаж 2",
                    "address": "Екатеринбург, ул. Ленина, 10",
                    "description": "Екатеринбург, ул. Ленина, 10",
                    "workingTimeText": "ежедневно 8:00 AM–9:00 PM",
                    "currentWorkingStatus": {
                        "text": "Открыто до 9:00 PM",
                        "shortText": "До 9:00 PM",
                    },
                    "workingTime": [
                        [{"from": {"hours": 8, "minutes": 0}, "to": {"hours": 21, "minutes": 0}}],
                        [{"from": {"hours": 8, "minutes": 0}, "to": {"hours": 21, "minutes": 0}}],
                        [{"from": {"hours": 8, "minutes": 0}, "to": {"hours": 21, "minutes": 0}}],
                        [{"from": {"hours": 8, "minutes": 0}, "to": {"hours": 21, "minutes": 0}}],
                        [{"from": {"hours": 8, "minutes": 0}, "to": {"hours": 21, "minutes": 0}}],
                        [{"from": {"hours": 8, "minutes": 0}, "to": {"hours": 21, "minutes": 0}}],
                        [{"from": {"hours": 8, "minutes": 0}, "to": {"hours": 21, "minutes": 0}}],
                    ],
                    "categories": [
                        {"name": "Стоматологическая клиника"},
                        {"name": "Детская стоматология"},
                    ],
                    "phones": [
                        {"number": "+7 (343) 111-11-11"},
                        {"number": "+7 (343) 222-22-22"},
                    ],
                    "urls": ["https://site.ru/", "https://site.ru/?utm_source=test"],
                    "socialLinks": [
                        {"href": "https://vk.com/test_dent"},
                        {"href": "https://youtube.com/signin"},
                    ],
                }
            },
            "source_url": "https://yandex.com/maps/org/test/123/?utm_source=test",
        }

        parsed = self.parser.parse(
            raw_data=raw_data,
            region="Свердловская область",
            city="Екатеринбург",
            search_query="стоматология Екатеринбург",
            raw_html_path=None,
        )

        self.assertEqual(parsed.primary_category, "Стоматологическая клиника")
        self.assertEqual(parsed.all_categories_json, ["Стоматологическая клиника", "Детская стоматология"])
        self.assertEqual(parsed.address_full, "Свердловская область, Екатеринбург, ул. Ленина, 10, этаж 2")
        self.assertEqual(parsed.short_address, "Екатеринбург, ул. Ленина, 10")
        self.assertEqual(parsed.description, None)
        self.assertEqual(parsed.phones_json, ["+7 (343) 111-11-11", "+7 (343) 222-22-22"])
        self.assertEqual(parsed.emails_json, ["info@site.ru"])
        self.assertEqual(parsed.websites_json, ["https://site.ru"])
        self.assertEqual(parsed.social_links_json, ["https://vk.com/test_dent"])
        self.assertEqual(parsed.hours_text, "Открыто до 21:00")
        self.assertEqual(parsed.source_url, "https://yandex.ru/maps/org/test/123/")


    def test_filters_system_emails(self) -> None:
        raw_data = {
            "title": "Test",
            "emails_json": [
                "info@club.ru",
                "support@support.yandex.ru",
                "robot@supportmaps.yandex.ru",
                "team@maps.yandex-team.ru",
                "ops@webmaps-revolution.internal",
                "dev@m-maps.local",
            ],
        }

        parsed = self.parser.parse(
            raw_data=raw_data,
            region="Москва",
            city="Москва",
            search_query="test",
            raw_html_path=None,
        )

        self.assertEqual(parsed.emails_json, ["info@club.ru"])


if __name__ == "__main__":
    unittest.main()
