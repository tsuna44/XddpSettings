"""Alert severity levels shared with notify-svc (interface: severity-values)."""

SEVERITY_LOW = "LOW"
SEVERITY_MEDIUM = "MEDIUM"
SEVERITY_HIGH = "HIGH"

ALL_SEVERITIES = (SEVERITY_LOW, SEVERITY_MEDIUM, SEVERITY_HIGH)


def is_valid_severity(value):
    return value in ALL_SEVERITIES
