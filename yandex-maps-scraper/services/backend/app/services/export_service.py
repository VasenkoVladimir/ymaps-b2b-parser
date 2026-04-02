from __future__ import annotations

import json
from datetime import datetime

from app.core.config import get_settings
from app.core.enums import ExportFormat
from app.exports.csv_exporter import CsvExporter
from app.exports.jsonl_exporter import JsonlExporter
from app.models.organization import Organization
from app.schemas.export import ExportRead

settings = get_settings()


class ExportService:
    # Коммерческий CSV: только поля, нужные для лидогенерации, прозвона и рассылок.
    export_fields = [
        ("title", "Название"),
        ("primary_category", "Основная_категория"),
        ("address_full", "Полный_адрес"),
        ("city", "Город"),
        ("district", "Район"),
        ("phones_json", "Телефоны"),
        ("emails_json", "Email"),
        ("websites_json", "Сайты"),
        ("social_links_json", "Соцсети"),
        ("hours_text", "Часы_работы_текст"),
        ("rating", "Рейтинг"),
        ("reviews_count", "Количество_отзывов"),
        ("source_url", "Ссылка_источника"),
    ]

    def export(self, organizations: list[Organization], export_format: ExportFormat, suffix: str = "all") -> ExportRead:
        rows = [self._serialize_item(org) for org in organizations]
        return self._write_rows(rows, export_format, suffix)

    def export_payloads(self, payloads: list[dict], export_format: ExportFormat, suffix: str = "all") -> ExportRead:
        rows = [self._serialize_item(payload) for payload in payloads]
        return self._write_rows(rows, export_format, suffix)

    def _write_rows(self, rows: list[dict], export_format: ExportFormat, suffix: str) -> ExportRead:
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        file_name = f"organizations_{suffix}_{timestamp}.{export_format}"
        path = settings.exports_dir / file_name

        if export_format == ExportFormat.CSV:
            CsvExporter().write(path, rows)
        else:
            JsonlExporter().write(path, rows)

        return ExportRead(file_name=file_name, format=export_format, path=str(path))

    def _serialize_item(self, item: Organization | dict) -> dict:
        data = {}
        for field, label in self.export_fields:
            data[label] = self._format_value(field, self._get_field_value(item, field))
        return data

    def _get_field_value(self, item: Organization | dict, field: str):
        if isinstance(item, dict):
            return item.get(field)
        return getattr(item, field)

    def _format_value(self, field: str, value):
        if field == "rating" and isinstance(value, (int, float)):
            return self._clean_cell_value(f"{float(value):.2f}".replace(".", ","))
        if hasattr(value, "isoformat"):
            return self._clean_cell_value(value.isoformat())
        if isinstance(value, list):
            return self._clean_cell_value("  ".join(str(item) for item in value))
        if isinstance(value, dict):
            return self._clean_cell_value(json.dumps(value, ensure_ascii=False))
        if value is None:
            return ""
        return self._clean_cell_value(value)

    def _clean_cell_value(self, value: object) -> str:
        text = str(value)
        # Убираем переводы строк и табы, чтобы одна компания всегда занимала одну строку в CSV.
        text = text.replace("\r\n", " ").replace("\n", " ").replace("\r", " ").replace("\t", " ")
        return " ".join(text.split())
