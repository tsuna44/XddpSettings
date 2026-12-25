"""Parsing and validation of received device.alert.raised payloads."""

from dataclasses import dataclass, field
from datetime import datetime

from severity import ALL_SEVERITIES

SUPPORTED_MAJOR = "2"
REQUIRED_FIELDS = ("device_id", "severity", "raised_at")


class InvalidEventError(ValueError):
    pass


@dataclass
class AlertEvent:
    device_id: str
    severity: str
    raised_at: datetime
    labels: list = field(default_factory=list)


def parse_alert_event(payload):
    """Build an AlertEvent from a decoded payload dict.

    - A payload without "labels" (v1 format) is accepted with labels = [].
    - Missing required fields, unknown severity, bad timestamp or an unsupported
      major schema version raise InvalidEventError.
    """
    if not isinstance(payload, dict):
        raise InvalidEventError("payload must be an object")
    version = str(payload.get("schema_version", "1.0.0"))
    if version.split(".")[0] not in ("1", SUPPORTED_MAJOR):
        raise InvalidEventError("unsupported schema_version: %s" % version)
    for name in REQUIRED_FIELDS:
        if not payload.get(name):
            raise InvalidEventError("missing field: %s" % name)
    if payload["severity"] not in ALL_SEVERITIES:
        raise InvalidEventError("invalid severity: %r" % (payload["severity"],))
    try:
        raised_at = datetime.fromisoformat(payload["raised_at"])
    except (TypeError, ValueError):
        raise InvalidEventError("invalid raised_at: %r" % (payload["raised_at"],))
    labels = payload.get("labels", [])
    if not isinstance(labels, list) or not all(isinstance(x, str) for x in labels):
        raise InvalidEventError("labels must be a list of strings")
    return AlertEvent(payload["device_id"], payload["severity"], raised_at, list(labels))
