import unittest

from device_registry import DeviceNotFoundError
from sensor_reader import SensorReader, SensorReading
from tests.helpers import FIXED_TIME, make_env


class SensorReaderTest(unittest.TestCase):
    def setUp(self):
        self.registry, self.transport, dispatcher = make_env()
        self.values = {"dev-1": 10.0, "dev-2": 10.0}
        self.reader = SensorReader(self.registry, self.values.get, dispatcher, clock=lambda: FIXED_TIME)

    def check(self, value):
        return self.reader.check_threshold(SensorReading("dev-1", value, FIXED_TIME))

    def test_equal_to_threshold_does_not_alert(self):
        self.assertIsNone(self.check(50.0))

    def test_over_threshold_is_medium(self):
        self.assertEqual(self.check(50.1)["severity"], "MEDIUM")

    def test_over_twice_threshold_is_high(self):
        self.assertEqual(self.check(100.1)["severity"], "HIGH")

    def test_no_threshold_never_alerts(self):
        self.assertIsNone(self.reader.check_threshold(SensorReading("dev-2", 1e9, FIXED_TIME)))

    def test_unknown_device(self):
        with self.assertRaises(DeviceNotFoundError):
            self.reader.read("dev-x")

    def test_poll(self):
        self.values["dev-1"] = 60.0
        results = self.reader.poll(["dev-1", "dev-2"])
        self.assertEqual([r[1] is not None for r in results], [True, False])
