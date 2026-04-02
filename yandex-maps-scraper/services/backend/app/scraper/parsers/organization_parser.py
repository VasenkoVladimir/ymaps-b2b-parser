from __future__ import annotations

import re
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from app.schemas.organization import OrganizationBase

WORKING_STATUS_RE = re.compile(r"\b(am|pm)\b|открыто|закрыто|до \d{1,2}:\d{2}", re.IGNORECASE)
EMAIL_RE = re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[A-Za-z]{2,}\b")
BLOCKED_EMAIL_DOMAIN_PARTS = (
    "supportmaps.yandex.ru",
    "support.yandex.ru",
    "yandex-team.ru",
    "webmaps-revolution",
    "m-maps",
)
ADDRESS_HINT_RE = re.compile(r"\b(ул\.|улица|просп\.|проспект|дом|д\.|этаж|вход|лит\.|строение|корпус)\b", re.IGNORECASE)


class OrganizationParser:
    def parse(self, raw_data: dict, region: str, city: str, search_query: str, raw_html_path: str | None = None) -> OrganizationBase:
        payload = dict(raw_data)
        state_business = self._get_state_business(payload)

        categories = self._extract_categories(payload, state_business)
        full_address = self._normalize_full_address(
            self._first_non_empty(
                self._state_text(state_business, "fullAddress"),
                payload.get("address_full"),
                self._state_text(state_business, "address"),
            )
        )
        short_address = self._normalize_short_address(
            self._first_non_empty(
                self._state_text(state_business, "address"),
                payload.get("short_address"),
                payload.get("address_full"),
            )
        )

        phones = self._normalize_phones(payload.get("phones_json"), state_business)
        emails = self._normalize_emails(payload.get("emails_json"))
        websites = self._normalize_websites(payload.get("websites_json"), state_business)
        socials = self._normalize_social_links(payload.get("social_links_json"), state_business)
        hours_json = self._normalize_hours_json(payload.get("hours_json"), state_business)

        normalized = {
            **payload,
            "region": region or payload.get("region"),
            "city": city or payload.get("city"),
            "search_query": search_query,
            "raw_html_path": raw_html_path,
            "primary_category": categories[0] if categories else None,
            "all_categories_json": categories,
            "address_full": full_address,
            "short_address": short_address,
            "phones_json": phones,
            "emails_json": emails,
            "websites_json": websites,
            "social_links_json": socials,
            "hours_text": self._normalize_hours_text(payload.get("hours_text"), state_business, hours_json),
            "hours_json": hours_json,
            "description": self._normalize_description(payload.get("description"), full_address, short_address),
            "features_json": self._normalize_features(payload.get("features_json"), state_business, categories),
            "source_url": self._normalize_source_url(payload.get("source_url")),
            "title": self._clean_text(payload.get("title")) or "Unknown organization",
        }

        return OrganizationBase(**normalized)

    def _get_state_business(self, payload: dict) -> dict | None:
        raw_payload = payload.get("raw_payload_json")
        if not isinstance(raw_payload, dict):
            return None
        state_business = raw_payload.get("state_business")
        return state_business if isinstance(state_business, dict) else None

    def _extract_categories(self, payload: dict, state_business: dict | None) -> list[str]:
        categories = []
        if state_business:
            for item in state_business.get("categories", []):
                if isinstance(item, dict):
                    name = self._state_text(item, "name")
                    if name:
                        categories.append(name)

        if not categories:
            raw_categories = payload.get("all_categories_json") or []
            if isinstance(raw_categories, list):
                categories.extend(str(item) for item in raw_categories)

        cleaned = []
        for category in categories:
            normalized = self._clean_text(category)
            if not normalized or WORKING_STATUS_RE.search(normalized):
                continue
            if normalized not in cleaned:
                cleaned.append(normalized)
        return cleaned

    def _normalize_full_address(self, value: str | None) -> str | None:
        text = self._clean_text(value)
        if not text:
            return None

        text = re.sub(r"(\d)(этаж\b)", r"\1, этаж", text, flags=re.IGNORECASE)
        text = re.sub(r"(\d)(вход\b)", r"\1, вход", text, flags=re.IGNORECASE)
        text = re.sub(r"([А-Яа-яA-Za-z])(\d+/\d+)", r"\1 \2", text)
        text = re.sub(r"\s*,\s*", ", ", text)
        text = re.sub(r"\s{2,}", " ", text)
        return text.strip(" ,")

    def _normalize_short_address(self, value: str | None) -> str | None:
        text = self._clean_text(value)
        if not text:
            return None
        text = re.sub(r"\s*,\s*", ", ", text)
        text = re.sub(r"\s{2,}", " ", text)
        return text.strip(" ,")

    def _normalize_description(self, value: str | None, full_address: str | None, short_address: str | None) -> str | None:
        text = self._clean_text(value)
        if not text:
            return None

        candidates = {self._normalize_compare_text(full_address), self._normalize_compare_text(short_address)}
        normalized = self._normalize_compare_text(text)
        if normalized in candidates:
            return None

        if ADDRESS_HINT_RE.search(text) and len(text) < 120:
            return None
        return text

    def _normalize_phones(self, values: object, state_business: dict | None) -> list[str]:
        raw_values: list[str] = []
        if isinstance(values, list):
            raw_values.extend(str(value) for value in values if value)
        if state_business:
            for phone in state_business.get("phones", []):
                if not isinstance(phone, dict):
                    continue
                number = phone.get("number") or phone.get("formattedNumber")
                if isinstance(number, str):
                    raw_values.append(number)

        result: list[str] = []
        seen: set[str] = set()
        for value in raw_values:
            cleaned = self._clean_text(value)
            if not cleaned:
                continue
            key = re.sub(r"\D+", "", cleaned)
            if not key or key in seen:
                continue
            seen.add(key)
            result.append(cleaned)
        return result

    def _normalize_emails(self, values: object) -> list[str]:
        raw_values: list[str] = []
        if isinstance(values, list):
            raw_values.extend(str(value) for value in values if value)
        elif isinstance(values, str):
            raw_values.extend(EMAIL_RE.findall(values))

        result: list[str] = []
        for value in raw_values:
            cleaned = value.strip().lower()
            if cleaned and self._is_allowed_email(cleaned) and cleaned not in result:
                result.append(cleaned)
        return result

    def _normalize_websites(self, values: object, state_business: dict | None) -> list[str]:
        raw_values: list[str] = []
        if isinstance(values, list):
            raw_values.extend(str(value) for value in values if value)
        if state_business:
            raw_values.extend(str(value) for value in state_business.get("urls", []) if isinstance(value, str))

        result: list[str] = []
        seen: set[str] = set()
        for value in raw_values:
            normalized = self._normalize_url(value, strip_marketing=True)
            if not normalized:
                continue
            if normalized in seen:
                continue
            seen.add(normalized)
            result.append(normalized)
        return result

    def _normalize_social_links(self, values: object, state_business: dict | None) -> list[str]:
        raw_values: list[str] = []
        if isinstance(values, list):
            raw_values.extend(str(value) for value in values if value)
        if state_business:
            for item in state_business.get("socialLinks", []):
                if isinstance(item, dict) and isinstance(item.get("href"), str):
                    raw_values.append(item["href"])
                elif isinstance(item, str):
                    raw_values.append(item)

        result: list[str] = []
        seen: set[str] = set()
        for value in raw_values:
            normalized = self._normalize_url(value, strip_marketing=True)
            if not normalized or not self._is_valid_social_url(normalized):
                continue
            if normalized in seen:
                continue
            seen.add(normalized)
            result.append(normalized)
        return result

    def _is_allowed_email(self, email: str) -> bool:
        if "@" not in email:
            return False
        domain = email.split("@", 1)[1]
        if any(part in domain for part in BLOCKED_EMAIL_DOMAIN_PARTS):
            return False
        return True

    def _normalize_hours_json(self, value: object, state_business: dict | None) -> dict:
        if isinstance(value, dict) and value:
            return value
        if not state_business:
            return {}

        result: dict = {}
        schedule = state_business.get("workingTime")
        status = state_business.get("currentWorkingStatus")
        if isinstance(schedule, list):
            result["schedule"] = schedule
        if isinstance(status, dict) and status:
            result["status"] = status
        return result

    def _normalize_hours_text(self, raw_value: object, state_business: dict | None, hours_json: dict) -> str | None:
        status_text = None
        schedule_text = None

        if state_business:
            current_status = state_business.get("currentWorkingStatus")
            if isinstance(current_status, dict):
                status_text = self._translate_time_text(self._state_text(current_status, "text"))

            working_time_text = self._state_text(state_business, "workingTimeText")
            schedule_text = self._translate_schedule_text(working_time_text)

        if not schedule_text:
            schedule_text = self._format_schedule(hours_json.get("schedule"))

        if not status_text:
            status_text = self._translate_time_text(self._clean_text(raw_value) if isinstance(raw_value, str) else None)

        return status_text or schedule_text

    def _normalize_features(self, value: object, state_business: dict | None, categories: list[str]) -> dict:
        result: dict = {}
        if isinstance(value, dict) and value:
            result.update(value)
        if categories:
            result["categories"] = categories

        if state_business:
            features = []
            for item in state_business.get("features", []):
                if isinstance(item, dict):
                    name = self._state_text(item, "name")
                    if name:
                        features.append(name)
            if features:
                result["features"] = self._dedupe_preserve_order(features)
        return result

    def _normalize_source_url(self, url: object) -> str | None:
        if not isinstance(url, str):
            return None
        parsed = urlparse(url.strip())
        if not parsed.scheme or not parsed.netloc:
            return url.strip() or None
        query_pairs = [(key, value) for key, value in parse_qsl(parsed.query, keep_blank_values=True) if not key.lower().startswith("utm_")]
        normalized = parsed._replace(
            scheme="https",
            netloc="yandex.ru" if "yandex." in parsed.netloc else parsed.netloc.lower(),
            path=parsed.path.rstrip("/") + "/",
            query=urlencode(query_pairs, doseq=True) if query_pairs else "",
            fragment="",
        )
        return urlunparse(normalized)

    def _normalize_url(self, value: str, strip_marketing: bool = False) -> str | None:
        raw = value.strip()
        if not raw:
            return None
        parsed = urlparse(raw)
        if not parsed.scheme or not parsed.netloc:
            return None

        query_pairs = parse_qsl(parsed.query, keep_blank_values=True)
        if strip_marketing:
            filtered = []
            for key, item_value in query_pairs:
                lowered = key.lower()
                if lowered.startswith("utm_") or lowered in {"yclid", "gclid", "fbclid", "_openstat"}:
                    continue
                filtered.append((key, item_value))
            query_pairs = filtered

        normalized = parsed._replace(
            netloc=parsed.netloc.lower(),
            path=parsed.path.rstrip("/"),
            query=urlencode(query_pairs, doseq=True) if query_pairs else "",
            fragment="",
        )
        return urlunparse(normalized)

    def _is_valid_social_url(self, url: str) -> bool:
        parsed = urlparse(url)
        host = parsed.netloc.lower()
        path = parsed.path.lower()

        social_hosts = (
            "vk.com",
            "t.me",
            "telegram.me",
            "instagram.com",
            "facebook.com",
            "youtube.com",
            "youtu.be",
            "x.com",
            "twitter.com",
            "tiktok.com",
            "linkedin.com",
            "wa.me",
            "whatsapp.com",
        )
        if not any(domain in host for domain in social_hosts):
            return False

        blocked_parts = ("/signin", "/login", "/watch", "/redirect", "/share", "/intent/")
        if any(part in path for part in blocked_parts):
            return False
        if "youtube.com" in host and path in {"", "/"}:
            return False
        return True

    def _format_schedule(self, schedule: object) -> str | None:
        if not isinstance(schedule, list) or len(schedule) != 7:
            return None

        days = ["вс", "пн", "вт", "ср", "чт", "пт", "сб"]
        day_labels = ["вс", "пн", "вт", "ср", "чт", "пт", "сб"]
        formatted: list[tuple[str, str]] = []

        for index, intervals in enumerate(schedule):
            if not isinstance(intervals, list) or not intervals:
                formatted.append((day_labels[index], "выходной"))
                continue

            parts = []
            for interval in intervals:
                if not isinstance(interval, dict):
                    continue
                start = self._format_hm(interval.get("from"))
                end = self._format_hm(interval.get("to"))
                if start and end:
                    parts.append(f"{start}-{end}")
            formatted.append((days[index], ", ".join(parts) if parts else "выходной"))

        collapsed: list[str] = []
        start_day, start_value = formatted[0]
        prev_day = start_day
        prev_value = start_value
        prev_index = 0
        for index, (day, value) in enumerate(formatted[1:], start=1):
            if value == prev_value and index == prev_index + 1:
                prev_day = day
                prev_index = index
                continue
            collapsed.append(f"{start_day}-{prev_day}, {prev_value}" if start_day != prev_day else f"{start_day}, {prev_value}")
            start_day = day
            prev_day = day
            prev_value = value
            prev_index = index
        collapsed.append(f"{start_day}-{prev_day}, {prev_value}" if start_day != prev_day else f"{start_day}, {prev_value}")
        return "; ".join(collapsed)

    def _format_hm(self, value: object) -> str | None:
        if not isinstance(value, dict):
            return None
        hours = value.get("hours")
        minutes = value.get("minutes")
        if not isinstance(hours, int) or not isinstance(minutes, int):
            return None
        return f"{hours:02d}:{minutes:02d}"

    def _translate_time_text(self, value: str | None) -> str | None:
        text = self._clean_text(value)
        if not text:
            return None

        text = text.replace(" ", " ")
        text = re.sub(r"(\d{1,2}):(\d{2})\s*AM", lambda m: f"{self._to_24h(m.group(1), m.group(2), False)}", text, flags=re.IGNORECASE)
        text = re.sub(r"(\d{1,2}):(\d{2})\s*PM", lambda m: f"{self._to_24h(m.group(1), m.group(2), True)}", text, flags=re.IGNORECASE)
        text = re.sub(r"\s{2,}", " ", text)
        return text

    def _translate_schedule_text(self, value: str | None) -> str | None:
        text = self._translate_time_text(value)
        if not text:
            return None
        text = text.replace("–", "-")
        return text

    def _to_24h(self, hour: str, minute: str, is_pm: bool) -> str:
        hours = int(hour)
        if is_pm and hours != 12:
            hours += 12
        if not is_pm and hours == 12:
            hours = 0
        return f"{hours:02d}:{int(minute):02d}"

    def _first_non_empty(self, *values: object) -> str | None:
        for value in values:
            cleaned = self._clean_text(value)
            if cleaned:
                return cleaned
        return None

    def _clean_text(self, value: object) -> str | None:
        if not isinstance(value, str):
            return None
        cleaned = " ".join(value.replace(" ", " ").split())
        return cleaned or None

    def _normalize_compare_text(self, value: str | None) -> str:
        if not value:
            return ""
        return re.sub(r"[^a-zа-я0-9]+", "", value.lower())

    def _state_text(self, payload: dict | None, key: str) -> str | None:
        if not payload:
            return None
        value = payload.get(key)
        return self._clean_text(value)

    def _dedupe_preserve_order(self, values: list[str]) -> list[str]:
        result: list[str] = []
        for value in values:
            cleaned = self._clean_text(value)
            if cleaned and cleaned not in result:
                result.append(cleaned)
        return result
