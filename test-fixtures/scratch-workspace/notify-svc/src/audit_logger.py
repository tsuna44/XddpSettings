"""Audit logger: records the outcome of every received event."""

from datetime import datetime, timezone


class AuditLogger:
    def __init__(self, clock=lambda: datetime.now(timezone.utc)):
        self.entries = []
        self.clock = clock

    def record(self, outcome, device_id=None, severity=None, detail=""):
        self.entries.append({
            "at": self.clock(),
            "outcome": outcome,          # "notified" / "no_target" / "rejected"
            "device_id": device_id,
            "severity": severity,
            "detail": detail,
        })

    def by_outcome(self, outcome):
        return [e for e in self.entries if e["outcome"] == outcome]
