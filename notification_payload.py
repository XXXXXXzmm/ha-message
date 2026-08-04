"""Parse backward-compatible MQTT notification payloads."""
import json
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class NotificationPayload:
    """Content used to render a Windows notification."""

    message: str
    title: Optional[str] = None
    copy_text: Optional[str] = None


def parse_notification_payload(payload: str) -> NotificationPayload:
    """Parse a structured notification or fall back to the original plain text."""
    try:
        data = json.loads(payload)
    except (json.JSONDecodeError, TypeError):
        return NotificationPayload(message=payload)

    if not isinstance(data, dict):
        return NotificationPayload(message=payload)

    message = data.get("message")
    title = data.get("title")

    if not isinstance(message, str) or not message:
        return NotificationPayload(message=payload)
    if title is not None and not isinstance(title, str):
        title = None

    copy_text = None
    if data.get("type") == "copy":
        copy_text = data.get("copy_text", message)
        if not isinstance(copy_text, str) or not copy_text:
            return NotificationPayload(message=payload)

    return NotificationPayload(
        message=message,
        title=title or None,
        copy_text=copy_text,
    )
