"""Subscription manager: notification targets and their label filters."""

from dataclasses import dataclass, field


@dataclass
class NotificationTarget:
    channel: str
    address: str
    label_filter: list = field(default_factory=list)   # empty = all events
    min_severity: str = "LOW"


class SubscriptionManager:
    def __init__(self):
        self._targets = []

    def subscribe(self, target):
        self._targets.append(target)

    def unsubscribe(self, address):
        self._targets = [t for t in self._targets if t.address != address]

    def get_targets(self):
        return list(self._targets)
