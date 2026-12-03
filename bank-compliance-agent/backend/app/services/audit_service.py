from __future__ import annotations

import logging
from datetime import UTC, datetime
from uuid import uuid4

from ..models import AuditEvent
from ..repositories import PersistenceRepository


logger = logging.getLogger(__name__)


class AuditService:
    def __init__(self, repository: PersistenceRepository) -> None:
        self._repository = repository

    def record_api_event(self, *, event_type: str, entity_type: str, entity_id: str, summary: str) -> None:
        timestamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        event = AuditEvent(
            id=f"evt_api_{uuid4().hex}",
            event_type=event_type,
            timestamp=timestamp,
            actor="api",
            summary=summary,
            entity_type=entity_type,
            entity_id=entity_id,
            evidence_refs=[entity_id],
        )
        try:
            self._repository.append_audit_event(event)
        except Exception:
            logger.warning(
                "Failed to persist API audit event for %s %s",
                entity_type,
                entity_id,
                exc_info=True,
            )
