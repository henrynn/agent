from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any


_LOGGER_NAME = "bankcompliance.telemetry"


def _utc_now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _logger() -> logging.Logger:
    logger = logging.getLogger(_LOGGER_NAME)
    if logger.handlers:
        return logger

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger


def emit_structured_telemetry(event_name: str, *, severity: str = "INFO", payload: dict[str, Any] | None = None) -> None:
    envelope = {
        "timestamp": _utc_now_iso(),
        "event_name": event_name,
        "event_domain": "bankcompliance",
        "service_name": "bankcompliance-backend",
        "severity": severity.lower(),
        "schema_version": "2026-05-17",
    }
    for key, value in (payload or {}).items():
        if value is not None:
            envelope[key] = value

    message = json.dumps(envelope, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    _logger().log(getattr(logging, severity.upper(), logging.INFO), message)