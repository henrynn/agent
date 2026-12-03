from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .database import connect, initialize_database
from .models import RegSource


class SourceRegistryRepository:
    def __init__(self, db_path: Path | None = None) -> None:
        self._db_path = initialize_database(db_path)

    def initialize(self, registry_path: Path | None = None) -> None:
        self.seed_from_registry_file(registry_path or self._default_registry_path())

    def _default_registry_path(self) -> Path:
        return Path(__file__).resolve().parents[2] / "doc" / "source-registry.json"

    def seed_from_registry_file(self, registry_path: Path) -> None:
        payload = json.loads(registry_path.read_text(encoding="utf-8"))
        sources = payload["sources"]
        incoming_ids = {item["source_id"] for item in sources}
        with connect(self._db_path) as connection:
            for item in sources:
                connection.execute(
                    """
                    INSERT INTO reg_source (
                        source_id,
                        tier,
                        jurisdiction,
                        domain,
                        regulator,
                        section_name,
                        official_domain,
                        section_locator,
                        fetch_frequency,
                        fetch_interval_hours,
                        priority,
                        parse_type,
                        language,
                        is_authoritative,
                        effective_date_supported,
                        attachment_expected,
                        impact_tags,
                        notes,
                        is_active
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(source_id) DO UPDATE SET
                        tier = excluded.tier,
                        jurisdiction = excluded.jurisdiction,
                        domain = excluded.domain,
                        regulator = excluded.regulator,
                        section_name = excluded.section_name,
                        official_domain = excluded.official_domain,
                        section_locator = excluded.section_locator,
                        fetch_frequency = excluded.fetch_frequency,
                        fetch_interval_hours = excluded.fetch_interval_hours,
                        priority = excluded.priority,
                        parse_type = excluded.parse_type,
                        language = excluded.language,
                        is_authoritative = excluded.is_authoritative,
                        effective_date_supported = excluded.effective_date_supported,
                        attachment_expected = excluded.attachment_expected,
                        impact_tags = excluded.impact_tags,
                        notes = excluded.notes,
                        is_active = excluded.is_active,
                        seeded_at = CURRENT_TIMESTAMP
                    """,
                    (
                        item["source_id"],
                        item["tier"],
                        item["jurisdiction"],
                        item["domain"],
                        item["regulator"],
                        item["section_name"],
                        item["official_domain"],
                        item["section_locator"],
                        item["fetch_frequency"],
                        item["fetch_interval_hours"],
                        item["priority"],
                        item["parse_type"],
                        item["language"],
                        int(item["is_authoritative"]),
                        int(item["effective_date_supported"]),
                        int(item["attachment_expected"]),
                        json.dumps(item["impact_tags"]),
                        item.get("notes", ""),
                        1,
                    ),
                )

            existing_ids = {
                row["source_id"] for row in connection.execute("SELECT source_id FROM reg_source").fetchall()
            }
            stale_ids = existing_ids - incoming_ids
            if stale_ids:
                connection.executemany(
                    "UPDATE reg_source SET is_active = 0 WHERE source_id = ?",
                    [(source_id,) for source_id in stale_ids],
                )

    def list_sources(self, active_only: bool = True) -> list[RegSource]:
        query = "SELECT * FROM reg_source"
        params: tuple[object, ...] = ()
        if active_only:
            query += " WHERE is_active = 1"
        query += " ORDER BY tier, jurisdiction, regulator, source_id"
        with connect(self._db_path) as connection:
            rows = connection.execute(query, params).fetchall()
        return [self._row_to_model(row) for row in rows]

    def _row_to_model(self, row: Any) -> RegSource:
        return RegSource(
            source_id=row["source_id"],
            tier=row["tier"],
            jurisdiction=row["jurisdiction"],
            domain=row["domain"],
            regulator=row["regulator"],
            section_name=row["section_name"],
            official_domain=row["official_domain"],
            section_locator=row["section_locator"],
            fetch_frequency=row["fetch_frequency"],
            fetch_interval_hours=row["fetch_interval_hours"],
            priority=row["priority"],
            parse_type=row["parse_type"],
            language=row["language"],
            is_authoritative=bool(row["is_authoritative"]),
            effective_date_supported=bool(row["effective_date_supported"]),
            attachment_expected=bool(row["attachment_expected"]),
            impact_tags=json.loads(row["impact_tags"]),
            notes=row["notes"],
            is_active=bool(row["is_active"]),
        )
