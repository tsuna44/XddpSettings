import unittest

from alert_event import InvalidEventError, parse_alert_event
from tests.helpers import payload


class ParseAlertEventTest(unittest.TestCase):
    def test_valid(self):
        e = parse_alert_event(payload())
        self.assertEqual((e.device_id, e.severity, e.labels), ("dev-1", "HIGH", ["lab"]))

    def test_v1_without_labels(self):  # TC-102 equivalent
        p = payload(schema_version="1.0.0")
        del p["labels"]
        self.assertEqual(parse_alert_event(p).labels, [])

    def test_invalid_cases(self):
        for bad in (payload(severity="CRITICAL"), payload(device_id=""), payload(raised_at="yesterday"),
                    payload(schema_version="3.0.0"), payload(labels="lab"), payload(labels=[1])):
            with self.subTest(bad=bad), self.assertRaises(InvalidEventError):
                parse_alert_event(bad)
