from __future__ import annotations

import json
import re
from urllib.parse import parse_qs, urlparse, urlunparse

import httpx
from playwright.async_api import Page

from app.scraper.selectors import yandex_maps as sel

EMAIL_RE = re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[A-Za-z]{2,}\b")
BLOCKED_EMAIL_DOMAIN_PARTS = (
    "supportmaps.yandex.ru",
    "support.yandex.ru",
    "yandex-team.ru",
    "webmaps-revolution",
    "m-maps",
)


class OrgCardPage:
    def __init__(self, page: Page, enable_website_email_fallback: bool = True) -> None:
        self.page = page
        self.enable_website_email_fallback = enable_website_email_fallback

    async def extract(self) -> dict:
        page_url = self.page.url
        source_url = self._normalize_source_url(page_url)
        source_org_id = self._extract_org_id(source_url)
        preloaded_state = await self._extract_preloaded_state()
        state_business = self._extract_business_from_state(
            state=preloaded_state,
            source_org_id=source_org_id,
        )

        # В некоторых карточках контакты скрыты за отдельной кнопкой.
        await self._expand_contacts_if_needed()

        dom_title = await self._safe_text(sel.ORG_TITLE)
        dom_short_address = await self._safe_text(sel.ORG_ADDRESS)
        dom_hours_text = await self._safe_text(sel.ORG_HOURS)
        dom_rating_text = await self._safe_text(sel.ORG_RATING)
        dom_reviews_count_text = await self._safe_text(sel.ORG_REVIEWS_COUNT)
        dom_phones = await self._extract_texts(sel.ORG_PHONE)
        dom_websites = await self._extract_links(sel.ORG_WEBSITE)
        dom_social_links = await self._extract_links(sel.ORG_SOCIAL_LINKS)
        dom_categories = await self._extract_categories()
        html = await self.page.content()

        state_categories = self._extract_categories_from_state(state_business)
        categories = state_categories or dom_categories

        title = dom_title or self._state_text(state_business, "title") or "Unknown organization"
        short_address = dom_short_address or self._state_text(state_business, "address")
        full_address = self._state_text(state_business, "fullAddress") or short_address
        rating = self._parse_float(dom_rating_text) or self._extract_rating_from_state(state_business)
        reviews_count = self._parse_reviews_count(dom_reviews_count_text)
        if reviews_count is None:
            reviews_count = self._extract_reviews_count_from_state(state_business)

        hours_text = dom_hours_text or self._extract_hours_text_from_state(state_business)
        hours_json = self._extract_hours_json_from_state(state_business)
        phones = self._dedupe([*dom_phones, *self._extract_phones_from_state(state_business)])
        websites = self._dedupe([*dom_websites, *self._extract_websites_from_state(state_business)])
        social_links = self._dedupe([*dom_social_links, *self._extract_social_links_from_state(state_business)])
        emails = await self._extract_emails(html=html, raw_html=html, websites=websites)

        region, city, district, metro = self._extract_location_from_state(state_business)
        coordinates = self._extract_coordinates(page_url)
        state_coordinates = self._extract_coordinates_from_state(state_business)
        if state_coordinates != (None, None):
            coordinates = state_coordinates

        description = self._extract_description_from_state(state_business)
        features_json = self._extract_features_from_state(state_business)
        source_org_id = source_org_id or self._state_text(state_business, "id")

        return {
            "source": "yandex_maps",
            "source_org_id": source_org_id,
            "title": title,
            "primary_category": categories[0] if categories else None,
            "all_categories_json": categories,
            "address_full": full_address,
            "short_address": short_address,
            "region": region,
            "city": city,
            "district": district,
            "metro": metro,
            "phones_json": phones,
            "emails_json": emails,
            "websites_json": websites,
            "social_links_json": social_links,
            "hours_text": hours_text,
            "hours_json": hours_json,
            "rating": rating,
            "reviews_count": reviews_count,
            "description": description,
            "features_json": features_json,
            "coordinates_lat": coordinates[0],
            "coordinates_lon": coordinates[1],
            "source_url": source_url,
            "raw_payload_json": {
                "source_url": source_url,
                "page_url": page_url,
                "state_business": state_business or {},
            },
        }

    async def _safe_text(self, selector: str) -> str | None:
        locator = self.page.locator(selector).first
        if await locator.count() == 0:
            return None
        text = await locator.text_content()
        if text is None:
            return None
        cleaned = " ".join(text.split())
        return cleaned or None

    async def _extract_texts(self, selector: str) -> list[str]:
        values = await self.page.locator(selector).evaluate_all(
            "(nodes) => nodes.map(node => (node.textContent || '').trim()).filter(Boolean)"
        )
        return self._dedupe(values)

    async def _extract_links(self, selector: str) -> list[str]:
        values = await self.page.locator(selector).evaluate_all(
            "(nodes) => nodes.map(node => node.getAttribute('href') || '').filter(Boolean)"
        )
        return self._dedupe(values)

    async def _extract_mailto_links(self) -> list[str]:
        values = await self.page.locator("a[href^='mailto:']").evaluate_all(
            "(nodes) => nodes.map(node => node.getAttribute('href') || '').filter(Boolean)"
        )
        emails = []
        for value in values:
            cleaned = value.replace("mailto:", "", 1).split("?", 1)[0].strip().lower()
            if cleaned:
                emails.append(cleaned)
        return self._dedupe(emails)

    async def _extract_categories(self) -> list[str]:
        categories = await self._extract_texts(sel.ORG_CATEGORIES)
        fallback = await self._safe_text(sel.ORG_CATEGORY)
        if fallback:
            categories = [*categories, fallback]
        return self._dedupe(categories)

    async def _expand_contacts_if_needed(self) -> None:
        try:
            button = self.page.locator(sel.ORG_SHOW_CONTACTS).first
            if await button.count() == 0:
                return
            await button.click(timeout=3000)
            await self.page.wait_for_timeout(1200)
        except Exception:
            return

    def _extract_org_id(self, url: str) -> str | None:
        parsed = urlparse(url)
        parts = [part for part in parsed.path.split("/") if part]
        if "org" in parts:
            idx = parts.index("org")
            if idx + 2 < len(parts):
                return parts[idx + 2]
            if idx + 1 < len(parts):
                return parts[idx + 1]
        return None

    def _extract_coordinates(self, url: str) -> tuple[float | None, float | None]:
        parsed = urlparse(url)
        ll = parse_qs(parsed.query).get("ll")
        if not ll:
            return None, None
        try:
            lon, lat = ll[0].split(",")
            return float(lat), float(lon)
        except (TypeError, ValueError):
            return None, None

    def _normalize_source_url(self, url: str) -> str:
        parsed = urlparse(url)
        cleaned = re.sub(r"/(reviews|photos|gallery|menu|prices|services)/?$", "", parsed.path)
        base = urlparse(sel.BASE_URL)
        normalized = parsed._replace(scheme=base.scheme, netloc=base.netloc, path=cleaned.rstrip("/") + "/", query="")
        return urlunparse(normalized)

    def _parse_float(self, value: str | None) -> float | None:
        if not value:
            return None
        normalized = value.strip().replace(",", ".")
        if self._looks_like_non_rating_text(normalized):
            return None
        match = re.search(r"\d+(?:\.\d+)?", normalized)
        if not match:
            return None
        parsed = float(match.group(0))
        if parsed <= 0 or parsed > 5:
            return None
        return parsed

    def _parse_reviews_count(self, value: str | None) -> int | None:
        if not value:
            return None
        digits = "".join(symbol for symbol in value if symbol.isdigit())
        return int(digits) if digits else None

    def _dedupe(self, values: list[str]) -> list[str]:
        result: list[str] = []
        for value in values:
            cleaned = " ".join(str(value).split())
            if cleaned and cleaned not in result:
                result.append(cleaned)
        return result

    def _looks_like_non_rating_text(self, value: str) -> bool:
        lowered = value.lower()
        if any(token in lowered for token in ("am", "pm", "открыто", "закрыто")):
            return True
        if re.search(r"\d{4}-\d{2}-\d{2}", lowered):
            return True
        if re.search(r"\d{1,2}:\d{2}", lowered) and len(lowered) > 8:
            return True
        if len(lowered) > 12:
            return True
        return False

    async def _extract_preloaded_state(self) -> dict | None:
        html = await self.page.content()
        script_matches = re.findall(r"<script[^>]*>(.*?)</script>", html, flags=re.DOTALL | re.IGNORECASE)
        for script_content in script_matches:
            if '"stack":[' not in script_content:
                continue
            candidate = script_content.strip()
            start = candidate.find("{")
            end = candidate.rfind("}")
            if start == -1 or end == -1 or end <= start:
                continue
            json_text = candidate[start : end + 1]
            try:
                parsed = json.loads(json_text)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict) and "stack" in parsed:
                return parsed
        return None

    def _extract_business_from_state(self, state: dict | None, source_org_id: str | None) -> dict | None:
        if not state:
            return None
        stack = state.get("stack")
        if not isinstance(stack, list):
            return None

        for entry in stack:
            if not isinstance(entry, dict):
                continue
            results = entry.get("results")
            if not isinstance(results, dict):
                continue
            items = results.get("items")
            if not isinstance(items, list):
                continue
            for item in items:
                if not isinstance(item, dict):
                    continue
                if source_org_id and str(item.get("id")) == str(source_org_id):
                    return item
            if items and isinstance(items[0], dict):
                return items[0]
        return None

    def _extract_categories_from_state(self, state_business: dict | None) -> list[str]:
        if not state_business:
            return []
        categories = []
        for item in state_business.get("categories", []):
            if not isinstance(item, dict):
                continue
            name = self._state_text(item, "name")
            if name:
                categories.append(name)
        return self._dedupe(categories)

    def _extract_rating_from_state(self, state_business: dict | None) -> float | None:
        if not state_business:
            return None
        rating_data = state_business.get("ratingData")
        if isinstance(rating_data, dict):
            value = rating_data.get("ratingValue")
            if isinstance(value, (int, float)) and value > 0:
                return float(value)
        return None

    def _extract_reviews_count_from_state(self, state_business: dict | None) -> int | None:
        if not state_business:
            return None
        rating_data = state_business.get("ratingData")
        if isinstance(rating_data, dict):
            review_count = rating_data.get("reviewCount")
            if isinstance(review_count, int) and review_count >= 0:
                return review_count

        review_results = state_business.get("reviewResults")
        if isinstance(review_results, dict):
            params = review_results.get("params")
            if isinstance(params, dict):
                count = params.get("count")
                if isinstance(count, int) and count >= 0:
                    return count
        return None

    def _extract_hours_text_from_state(self, state_business: dict | None) -> str | None:
        if not state_business:
            return None
        status = state_business.get("currentWorkingStatus")
        if isinstance(status, dict):
            text = self._state_text(status, "text")
            if text:
                return text
        return self._state_text(state_business, "workingTimeText")

    def _extract_hours_json_from_state(self, state_business: dict | None) -> dict:
        if not state_business:
            return {}
        hours = state_business.get("workingTime")
        status = state_business.get("currentWorkingStatus")
        result: dict = {}
        if isinstance(hours, list):
            result["schedule"] = hours
        if isinstance(status, dict) and status:
            result["status"] = status
        return result

    def _extract_phones_from_state(self, state_business: dict | None) -> list[str]:
        if not state_business:
            return []
        result: list[str] = []
        for phone in state_business.get("phones", []):
            if not isinstance(phone, dict):
                continue
            number = self._state_text(phone, "number") or self._state_text(phone, "formattedNumber")
            if number:
                result.append(number)
        return self._dedupe(result)

    def _extract_websites_from_state(self, state_business: dict | None) -> list[str]:
        if not state_business:
            return []
        values: list[str] = []
        for value in state_business.get("urls", []):
            if isinstance(value, str):
                values.append(value)
        return values

    def _extract_social_links_from_state(self, state_business: dict | None) -> list[str]:
        if not state_business:
            return []
        values: list[str] = []
        for item in state_business.get("socialLinks", []):
            if isinstance(item, str):
                values.append(item)
            elif isinstance(item, dict):
                href = item.get("href")
                if isinstance(href, str):
                    values.append(href)
        return values

    def _extract_location_from_state(self, state_business: dict | None) -> tuple[str | None, str | None, str | None, str | None]:
        if not state_business:
            return None, None, None, None
        composite = state_business.get("compositeAddress")
        if not isinstance(composite, dict):
            return None, None, None, None
        region = self._state_text(composite, "area")
        city = self._state_text(composite, "locality")
        district = self._state_text(composite, "district")
        metro = None
        return region, city, district, metro

    def _extract_coordinates_from_state(self, state_business: dict | None) -> tuple[float | None, float | None]:
        if not state_business:
            return None, None
        coordinates = state_business.get("coordinates")
        if isinstance(coordinates, list) and len(coordinates) >= 2:
            lon, lat = coordinates[0], coordinates[1]
            if isinstance(lat, (int, float)) and isinstance(lon, (int, float)):
                return float(lat), float(lon)
        return None, None

    def _extract_description_from_state(self, state_business: dict | None) -> str | None:
        if not state_business:
            return None
        for key in ("description", "shortDescription", "text"):
            value = self._state_text(state_business, key)
            if value:
                return value
        return None

    def _extract_features_from_state(self, state_business: dict | None) -> dict:
        if not state_business:
            return {}

        result: dict = {}
        categories = self._extract_categories_from_state(state_business)
        if categories:
            result["categories"] = categories

        features = []
        for item in state_business.get("features", []):
            if isinstance(item, dict):
                name = self._state_text(item, "name")
                if name:
                    features.append(name)
            elif isinstance(item, str):
                features.append(item)
        if features:
            result["features"] = self._dedupe(features)
        return result

    def _state_text(self, payload: dict | None, key: str) -> str | None:
        if not payload:
            return None
        value = payload.get(key)
        if isinstance(value, str):
            cleaned = " ".join(value.split())
            return cleaned or None
        return None

    async def _extract_emails(self, html: str, raw_html: str | None, websites: list[str]) -> list[str]:
        emails = []
        emails.extend(await self._extract_mailto_links())
        emails.extend(self._extract_emails_from_text(html))
        if raw_html:
            emails.extend(self._extract_emails_from_text(raw_html))
        if self.enable_website_email_fallback and websites:
            emails.extend(await self._extract_emails_from_websites(websites))
        return self._dedupe([email.lower() for email in emails if self._is_allowed_email(email)])

    def _extract_emails_from_text(self, text: str | None) -> list[str]:
        if not text:
            return []
        return self._dedupe(EMAIL_RE.findall(text))

    def _is_allowed_email(self, email: str | None) -> bool:
        if not email:
            return False
        normalized = email.strip().lower()
        if "@" not in normalized:
            return False
        domain = normalized.split("@", 1)[1]
        if any(part in domain for part in BLOCKED_EMAIL_DOMAIN_PARTS):
            return False
        return True

    async def _extract_emails_from_websites(self, websites: list[str]) -> list[str]:
        candidate_paths = ("", "/contacts", "/contact", "/about", "/o-kompanii", "/rekvizity")
        emails: list[str] = []
        timeout = httpx.Timeout(5.0, connect=5.0)
        headers = {"User-Agent": "Mozilla/5.0"}

        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers=headers) as client:
            for website in websites[:3]:
                base = website.rstrip("/")
                for path in candidate_paths:
                    url = f"{base}{path}"
                    try:
                        response = await client.get(url)
                    except Exception:
                        continue
                    if response.status_code >= 400:
                        continue
                    emails.extend(self._extract_emails_from_text(response.text))
                    mailto_matches = re.findall(r"mailto:([^\"'>?\s]+)", response.text, flags=re.IGNORECASE)
                    emails.extend(mailto_matches)
        return self._dedupe([email.lower() for email in emails])
