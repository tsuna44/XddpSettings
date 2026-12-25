"""Power monitor: raises alerts on low battery."""

from severity import SEVERITY_HIGH, SEVERITY_MEDIUM

LOW_BATTERY_PERCENT = 20
CRITICAL_BATTERY_PERCENT = 5


class PowerMonitor:
    def __init__(self, dispatcher):
        self.dispatcher = dispatcher

    def check_battery(self, device_id, percent):
        if percent <= CRITICAL_BATTERY_PERCENT:
            return self.dispatcher.raise_alert(device_id, SEVERITY_HIGH)
        if percent <= LOW_BATTERY_PERCENT:
            return self.dispatcher.raise_alert(device_id, SEVERITY_MEDIUM)
        return None
