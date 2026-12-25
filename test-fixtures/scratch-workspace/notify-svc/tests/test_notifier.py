import unittest

from alert_event import parse_alert_event
from notifier import matches
from subscription_manager import NotificationTarget
from tests.helpers import make_env, payload


class NotifierTest(unittest.TestCase):
    def test_label_filter_or(self):
        e = parse_alert_event(payload(labels=["a", "b"]))
        self.assertTrue(matches(NotificationTarget("email", "x", ["b", "c"]), e))
        self.assertFalse(matches(NotificationTarget("email", "x", ["c"]), e))
        self.assertTrue(matches(NotificationTarget("email", "x", []), e))

    def test_min_severity(self):
        e = parse_alert_event(payload(severity="MEDIUM"))
        self.assertFalse(matches(NotificationTarget("email", "x", min_severity="HIGH"), e))

    def test_dispatch_enqueues_and_audits(self):
        _, notifier, queue, audit = make_env()
        self.assertEqual(notifier.dispatch(parse_alert_event(payload())), 3)
        self.assertEqual(len(queue), 3)
        self.assertEqual(audit.entries[-1]["outcome"], "notified")
