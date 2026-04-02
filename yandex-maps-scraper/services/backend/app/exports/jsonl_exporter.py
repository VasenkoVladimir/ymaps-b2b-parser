from __future__ import annotations

import json
from pathlib import Path


class JsonlExporter:
    def write(self, path: Path, rows: list[dict]) -> None:
        with path.open("w", encoding="utf-8") as file:
            for row in rows:
                file.write(json.dumps(row, ensure_ascii=False) + "\n")

