import json
import unittest

from tests.helpers import make_env


class AlertDispatcherTest(unittest.TestCase):
    def test_publishes_with_labels(self):
        _, transport, dispatcher = make_env()
        dispatcher.raise_alert("dev-1", "MEDIUM")
        topic, body = transport.messages[0]
        self.assertEqual(topic, "device.alert.raised")
        self.assertEqual(json.loads(body)["labels"], ["floor-1", "lab"])

    def test_unknown_device_sends_empty_labels(self):
        _, transport, dispatcher = make_env()
        payload = dispatcher.raise_alert("dev-x", "LOW")
        self.assertEqual(payload["labels"], [])
        self.assertEqual(len(transport.messages), 1)
