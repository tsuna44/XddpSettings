"""AlertEvent: payload of the device.alert.raised event (interface: device-alert-raised)."""

from dataclasses import dataclass, field
from datetime import datetime, timezone

from severity import is_valid_severity

EVENT_TOPIC = "device.alert.raised"
SCHEMA_VERSION = "2.0.0"


@dataclass
class AlertEvent:
    device_id: str
    severity: str
    raised_at: datetime
    labels: list = field(default_factory=list)

    def __post_init__(self):
        if not self.device_id:
            raise ValueError("device_id is required")
        if not is_valid_severity(self.severity):
            raise ValueError("invalid severity: %r" % (self.severity,))

    def to_payload(self):
        """Serialize to the wire format sent over the EventBus."""
        return {
            "schema_version": SCHEMA_VERSION,
            "device_id": self.device_id,
            "severity": self.severity,
            "labels": list(self.labels),
            "raised_at": self.raised_at.astimezone(timezone.utc).isoformat(),
        }


def now_utc():
    return datetime.now(timezone.utc)
