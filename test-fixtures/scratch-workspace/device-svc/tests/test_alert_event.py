import unittest

from alert_event import SCHEMA_VERSION, AlertEvent
from tests.helpers import FIXED_TIME


class AlertEventTest(unittest.TestCase):
    def test_to_payload(self):
        p = AlertEvent("dev-1", "HIGH", FIXED_TIME, ["a"]).to_payload()
        self.assertEqual(p["schema_version"], SCHEMA_VERSION)
        self.assertEqual(p["labels"], ["a"])
        self.assertEqual(p["raised_at"], "2026-01-02T03:04:05+00:00")

    def test_invalid_severity(self):
        with self.assertRaises(ValueError):
            AlertEvent("dev-1", "CRITICAL", FIXED_TIME)

    def test_device_id_required(self):
        with self.assertRaises(ValueError):
            AlertEvent("", "LOW", FIXED_TIME)
