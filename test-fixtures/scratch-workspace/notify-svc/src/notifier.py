"""Notifier: routes an AlertEvent to matching subscribers."""

from severity import ALL_SEVERITIES
import template_engine


def _severity_rank(severity):
    return ALL_SEVERITIES.index(severity)


def matches(target, event):
    """A target matches when the severity is high enough and the label filter is empty
    or shares at least one label with the event (OR condition)."""
    if _severity_rank(event.severity) < _severity_rank(target.min_severity):
        return False
    if not target.label_filter:
        return True
    return bool(set(target.label_filter) & set(event.labels))


class Notifier:
    def __init__(self, subscriptions, queue, audit):
        self.subscriptions = subscriptions
        self.queue = queue
        self.audit = audit

    def dispatch(self, event):
        targets = [t for t in self.subscriptions.get_targets() if matches(t, event)]
        for t in targets:
            self.queue.enqueue(t.channel, t.address, template_engine.render(t.channel, event))
        outcome = "notified" if targets else "no_target"
        self.audit.record(outcome, event.device_id, event.severity, "targets=%d" % len(targets))
        return len(targets)
