import unittest
from datetime import timedelta

from alert_event import parse_alert_event
from delivery_queue import DeliveryQueue
from report_generator import generate_report
from template_engine import render
from tests.helpers import FIXED_TIME, body, make_env, payload


class TemplateTest(unittest.TestCase):
    def test_render(self):
        e = parse_alert_event(payload())
        self.assertIn("(labels: lab)", render("email", e))
        self.assertNotIn("labels", render("slack", parse_alert_event(payload(labels=[]))))


class DeliveryQueueTest(unittest.TestCase):
    def test_failed_are_requeued(self):
        q = DeliveryQueue(sender=lambda c, a, t: a != "bad")
        q.enqueue("email", "ok", "t")
        q.enqueue("email", "bad", "t")
        self.assertEqual(q.drain(), (1, 1))
        self.assertEqual(len(q), 1)


class ReportTest(unittest.TestCase):
    def test_report(self):
        consumer, _, _, audit = make_env()
        consumer.handle("device.alert.raised", body())
        consumer.handle("device.alert.raised", body(severity="X"))
        text = generate_report(audit, FIXED_TIME, FIXED_TIME + timedelta(seconds=1))
        self.assertIn("total: 2", text)
        self.assertIn("outcome rejected: 1", text)
        self.assertIn("severity HIGH: 1", text)
