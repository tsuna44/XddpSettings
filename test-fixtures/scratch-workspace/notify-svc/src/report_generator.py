"""Report generator: summarizes audit entries for a period."""

from collections import Counter

from severity import ALL_SEVERITIES


def generate_report(audit, start, end):
    entries = [e for e in audit.entries if start <= e["at"] < end]
    by_outcome = Counter(e["outcome"] for e in entries)
    by_severity = Counter(e["severity"] for e in entries if e["severity"])
    by_device = Counter(e["device_id"] for e in entries if e["device_id"])
    lines = ["Alert report %s - %s" % (start.isoformat(), end.isoformat()),
             "total: %d" % len(entries)]
    lines += ["outcome %s: %d" % (k, by_outcome[k]) for k in sorted(by_outcome)]
    lines += ["severity %s: %d" % (s, by_severity[s]) for s in ALL_SEVERITIES if by_severity[s]]
    lines += ["device %s: %d" % (d, n) for d, n in by_device.most_common(5)]
    return "\n".join(lines)
