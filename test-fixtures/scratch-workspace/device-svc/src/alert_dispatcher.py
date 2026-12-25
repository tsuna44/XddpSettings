"""Alert dispatcher: builds AlertEvent and publishes device.alert.raised."""

import logging

from alert_event import EVENT_TOPIC, AlertEvent, now_utc
from device_registry import DeviceNotFoundError

log = logging.getLogger(__name__)


class AlertDispatcher:
    def __init__(self, registry, bus, clock=now_utc):
        self.registry = registry
        self.bus = bus
        self.clock = clock

    def _labels_for(self, device_id):
        try:
            return self.registry.get_labels(device_id)
        except DeviceNotFoundError:
            log.warning("labels lookup failed for %s; sending empty labels", device_id)
            return []

    def raise_alert(self, device_id, severity):
        """Publish an alert for the device. Returns the published payload."""
        event = AlertEvent(
            device_id=device_id,
            severity=severity,
            raised_at=self.clock(),
            labels=self._labels_for(device_id),
        )
        payload = event.to_payload()
        self.bus.publish(EVENT_TOPIC, payload)
        return payload
