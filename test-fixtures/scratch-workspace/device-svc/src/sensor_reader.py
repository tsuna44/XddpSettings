"""Sensor reader: periodic reads and threshold checks."""

from dataclasses import dataclass
from datetime import datetime

from alert_event import now_utc
from severity import SEVERITY_HIGH, SEVERITY_MEDIUM


@dataclass
class SensorReading:
    device_id: str
    value: float
    timestamp: datetime


class SensorReader:
    def __init__(self, registry, driver, dispatcher, clock=now_utc):
        self.registry = registry
        self.driver = driver          # callable(device_id) -> float
        self.dispatcher = dispatcher
        self.clock = clock

    def read(self, device_id):
        self.registry.get(device_id)  # raises DeviceNotFoundError for unknown devices
        return SensorReading(device_id, float(self.driver(device_id)), self.clock())

    def check_threshold(self, reading):
        """Raise an alert when the reading exceeds the device threshold.

        The comparison is strictly greater-than (a value equal to the threshold does not alert).
        Readings over twice the threshold are HIGH, others MEDIUM.
        """
        threshold = self.registry.get_threshold(reading.device_id)
        if threshold is None or not reading.value > threshold:
            return None
        severity = SEVERITY_HIGH if reading.value > threshold * 2 else SEVERITY_MEDIUM
        return self.dispatcher.raise_alert(reading.device_id, severity)

    def poll(self, device_ids):
        results = []
        for device_id in device_ids:
            reading = self.read(device_id)
            results.append((reading, self.check_threshold(reading)))
        return results
