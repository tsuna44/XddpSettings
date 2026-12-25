import json
import os
import tempfile
import unittest

from tests.helpers import body, make_env


class EventConsumerTest(unittest.TestCase):
    def test_ack_and_nack(self):
        consumer, _, _, audit = make_env()
        self.assertEqual(consumer.handle("device.alert.raised", body()), "ack")
        self.assertEqual(consumer.handle("device.alert.raised", body(severity="X")), "nack")
        self.assertEqual(consumer.handle("device.alert.raised", "{not json"), "nack")
        self.assertEqual(len(audit.by_outcome("rejected")), 2)

    def test_other_topic_ignored(self):
        consumer, _, queue, _ = make_env()
        self.assertEqual(consumer.handle("device.power", body()), "ack")
        self.assertEqual(len(queue), 0)

    def test_consume_file(self):
        consumer, _, _, _ = make_env()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "outbox.jsonl")
            with open(path, "w", encoding="utf-8") as f:
                f.write(json.dumps({"topic": "device.alert.raised", "body": body()}) + "\n")
            self.assertEqual(consumer.consume_file(path), ["ack"])
