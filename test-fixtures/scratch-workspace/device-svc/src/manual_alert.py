"""Manual alert: lets an operator raise an alert for a device."""

from severity import is_valid_severity


class ManualAlertService:
    def __init__(self, dispatcher):
        self.dispatcher = dispatcher

    def raise_manual(self, operator_id, device_id, severity):
        if not operator_id:
            raise ValueError("operator_id is required")
        if not is_valid_severity(severity):
            raise ValueError("invalid severity: %r" % (severity,))
        return self.dispatcher.raise_alert(device_id, severity)
