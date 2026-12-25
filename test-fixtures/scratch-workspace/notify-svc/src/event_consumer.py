"""Event consumer: receives device.alert.raised messages from the EventBus."""

import json

from alert_event import InvalidEventError, parse_alert_event

TOPIC = "device.alert.raised"


class EventConsumer:
    def __init__(self, notifier, audit):
        self.notifier = notifier
        self.audit = audit

    def handle(self, topic, body):
        """Returns "ack" when the event was processed, "nack" when it was rejected."""
        if topic != TOPIC:
            return "ack"   # not ours; ignore
        try:
            event = parse_alert_event(json.loads(body))
        except (ValueError, InvalidEventError) as e:
            self.audit.record("rejected", detail=str(e))
            return "nack"
        self.notifier.dispatch(event)
        return "ack"

    def consume_file(self, path):
        """Process an outbox file written by device-svc's FileTransport."""
        results = []
        with open(path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    msg = json.loads(line)
                    results.append(self.handle(msg["topic"], msg["body"]))
        return results
