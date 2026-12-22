"""Aggregate a bounded window of API JSON lines without replaying private fields."""

import json
import math
import sys


def summarize(lines):
    durations = []
    failures = 0
    for line in lines:
        try:
            event = json.loads(line)
            status = event["status"]
            duration = float(event["duration_ms"])
            if (
                not isinstance(status, int)
                or duration < 0
                or not math.isfinite(duration)
            ):
                continue
        except (ValueError, TypeError, KeyError):
            continue
        failures += int(status >= 500)
        durations.append(duration)
    durations.sort()
    p95 = durations[math.ceil(len(durations) * 0.95) - 1] if durations else None
    return {"requests": len(durations), "server_errors": failures, "p95_ms": p95}


if __name__ == "__main__":
    stats = summarize(sys.stdin)
    print(json.dumps(stats))
    if not stats["requests"]:
        raise SystemExit(2)
    if stats["server_errors"]:
        raise SystemExit(1)
