import json
from datetime import datetime, timezone

from audit_logger import AuditLogger
from delivery_queue import DeliveryQueue
from event_consumer import EventConsumer
from notifier import Notifier
from subscription_manager import NotificationTarget, SubscriptionManager

FIXED_TIME = datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc)


def payload(**overrides):
    p = {"schema_version": "2.0.0", "device_id": "dev-1", "severity": "HIGH",
         "labels": ["lab"], "raised_at": "2026-01-02T03:04:05+00:00"}
    p.update(overrides)
    return p


def body(**overrides):
    return json.dumps(payload(**overrides))


def make_env():
    subs = SubscriptionManager()
    subs.subscribe(NotificationTarget("email", "ops@example.invalid"))
    subs.subscribe(NotificationTarget("slack", "#lab", label_filter=["lab"]))
    subs.subscribe(NotificationTarget("email", "boss@example.invalid", min_severity="HIGH"))
    queue = DeliveryQueue()
    audit = AuditLogger(clock=lambda: FIXED_TIME)
    notifier = Notifier(subs, queue, audit)
    return EventConsumer(notifier, audit), notifier, queue, audit
