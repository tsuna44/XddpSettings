import unittest

from calibration import Calibration
from firmware_updater import FirmwareUpdater
from manual_alert import ManualAlertService
from power_monitor import PowerMonitor
from sensor_reader import SensorReader
from tests.helpers import FIXED_TIME, make_env


class PowerMonitorTest(unittest.TestCase):
    def test_levels(self):
        _, _, dispatcher = make_env()
        pm = PowerMonitor(dispatcher)
        self.assertIsNone(pm.check_battery("dev-1", 21))
        self.assertEqual(pm.check_battery("dev-1", 20)["severity"], "MEDIUM")
        self.assertEqual(pm.check_battery("dev-1", 5)["severity"], "HIGH")


class FirmwareUpdaterTest(unittest.TestCase):
    def test_success_and_failure(self):
        registry, transport, dispatcher = make_env()
        ok = FirmwareUpdater(registry, dispatcher, lambda d, v: True)
        self.assertTrue(ok.update("dev-1", "2.0.0"))
        self.assertEqual(registry.get("dev-1")["firmware"], "2.0.0")
        ng = FirmwareUpdater(registry, dispatcher, lambda d, v: False)
        self.assertFalse(ng.update("dev-1", "3.0.0"))
        self.assertEqual(len(transport.messages), 1)


class ManualAlertTest(unittest.TestCase):
    def test_raise_and_validate(self):
        _, _, dispatcher = make_env()
        svc = ManualAlertService(dispatcher)
        self.assertEqual(svc.raise_manual("op-1", "dev-1", "LOW")["severity"], "LOW")
        with self.assertRaises(ValueError):
            svc.raise_manual("", "dev-1", "LOW")
        with self.assertRaises(ValueError):
            svc.raise_manual("op-1", "dev-1", "URGENT")


class CalibrationTest(unittest.TestCase):
    def test_offset(self):
        registry, _, dispatcher = make_env()
        reader = SensorReader(registry, lambda d: 10.0, dispatcher, clock=lambda: FIXED_TIME)
        cal = Calibration(reader)
        self.assertEqual(cal.calibrate_from_reference("dev-1", 12.5), 2.5)
        self.assertEqual(cal.calibrated_read("dev-1").value, 12.5)
