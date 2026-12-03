from __future__ import annotations

from datetime import UTC, datetime, timedelta

from ..models import ImpactAlertRow, NotificationDeliverySummary


def _format_timestamp(value: datetime) -> str:
    return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class NotificationRetryPolicy:
    _CHANNEL_PLANS = {
        "critical": ["email", "teams", "ui"],
        "high": ["email", "teams", "ui"],
        "medium": ["email", "ui"],
        "low": ["ui", "email"],
    }
    _REMINDER_CHANNELS = {
        "critical": ["ui", "email"],
        "high": ["ui"],
        "medium": ["ui"],
        "low": ["ui"],
    }
    _RETRY_BACKOFF_HOURS = {
        "critical": [1, 2, 4],
        "high": [4, 8, 12],
        "medium": [8, 24],
        "low": [24, 48],
    }
    _CHANNEL_ATTEMPT_BUDGET = {
        "email": 2,
        "teams": 1,
        "ui": 1,
    }

    def retry_plan(self, *, delivery: NotificationDeliverySummary, alert: ImpactAlertRow, now: str) -> tuple[NotificationDeliverySummary, list[NotificationDeliverySummary]]:
        channels = list(self._CHANNEL_PLANS.get(alert.severity, ["ui", "email"]))
        current_channel = delivery.channel if delivery.channel in channels else channels[0]
        current_index = channels.index(current_channel)
        attempt_number = delivery.attempt_count + 1
        retry_budget = self._CHANNEL_ATTEMPT_BUDGET.get(current_channel, 1)

        if attempt_number <= retry_budget:
            backoff_hours = self._backoff_hours(severity=alert.severity, attempt_number=attempt_number)
            updated = delivery.model_copy(
                update={
                    "attempt_count": attempt_number,
                    "last_attempt_at": now,
                    "status": "retry_pending",
                    "next_attempt_at": _format_timestamp(_parse_timestamp(now) + timedelta(hours=backoff_hours)),
                    "error_message": delivery.error_message or f"{current_channel} delivery retry scheduled",
                }
            )
            return updated, []

        if current_index + 1 < len(channels):
            fallback_channel = channels[current_index + 1]
            retired = delivery.model_copy(
                update={
                    "attempt_count": attempt_number,
                    "last_attempt_at": now,
                    "status": "rerouted",
                    "next_attempt_at": None,
                    "error_message": f"{current_channel} delivery rerouted to {fallback_channel}",
                }
            )
            fallback = NotificationDeliverySummary(
                notification_id=f"{delivery.notification_id}_rt_{fallback_channel}",
                alert_id=delivery.alert_id,
                channel=fallback_channel,
                recipient=delivery.recipient,
                status="sent",
                sent_at=now,
                attempt_count=1,
                last_attempt_at=now,
                next_attempt_at=None,
                purpose="retry",
                reminder_round=delivery.reminder_round,
            )
            return retired, [fallback]

        escalated = delivery.model_copy(
            update={
                "attempt_count": attempt_number,
                "last_attempt_at": now,
                "status": "escalated",
                "next_attempt_at": None,
                "error_message": "manual escalation required after retry budget exhaustion",
            }
        )
        return escalated, []

    def reminder_deliveries(self, *, alert: ImpactAlertRow, existing_deliveries: list[NotificationDeliverySummary], now: str) -> list[NotificationDeliverySummary]:
        existing_rounds = [
            item.reminder_round
            for item in existing_deliveries
            if item.alert_id == alert.alert_id and item.purpose == "reminder"
        ]
        reminder_round = (max(existing_rounds) + 1) if existing_rounds else 1
        recipients = [alert.owner, "Regional compliance lead"]
        channels = self._REMINDER_CHANNELS.get(alert.severity, ["ui"])
        deliveries: list[NotificationDeliverySummary] = []
        ordinal = 1
        for recipient in recipients:
            for channel in channels:
                deliveries.append(
                    NotificationDeliverySummary(
                        notification_id=f"ntf_reminder_{alert.alert_id.lower()}_{reminder_round}_{ordinal}",
                        alert_id=alert.alert_id,
                        channel=channel,
                        recipient=recipient,
                        status="sent",
                        sent_at=now,
                        attempt_count=1,
                        last_attempt_at=now,
                        next_attempt_at=None,
                        purpose="reminder",
                        reminder_round=reminder_round,
                    )
                )
                ordinal += 1
        return deliveries

    def should_send_reminder(self, *, alert: ImpactAlertRow, existing_deliveries: list[NotificationDeliverySummary]) -> bool:
        if alert.status == "closed":
            return False
        if alert.severity not in {"critical", "high"}:
            return False
        return not any(item.alert_id == alert.alert_id and item.purpose == "reminder" for item in existing_deliveries)

    def _backoff_hours(self, *, severity: str, attempt_number: int) -> int:
        values = self._RETRY_BACKOFF_HOURS.get(severity, [24])
        index = min(max(attempt_number - 1, 0), len(values) - 1)
        return values[index]