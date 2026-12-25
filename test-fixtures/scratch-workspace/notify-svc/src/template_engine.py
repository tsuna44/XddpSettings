"""Template engine: renders notification text from an AlertEvent."""

TEMPLATES = {
    "email": "[{severity}] device {device_id} raised an alert at {raised_at}{label_text}",
    "slack": ":rotating_light: {severity} {device_id}{label_text}",
}


def render(channel, event):
    template = TEMPLATES.get(channel, TEMPLATES["email"])
    label_text = " (labels: %s)" % ", ".join(event.labels) if event.labels else ""
    return template.format(
        severity=event.severity,
        device_id=event.device_id,
        raised_at=event.raised_at.isoformat(),
        label_text=label_text,
    )
