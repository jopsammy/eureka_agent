# -*- coding: utf-8 -*-
"""Count key app-log events in a time window (HH:MM:SS compare strings)."""
import re, json, sys, collections

LOG = r"D:\eureka_agent\test_reports\instances\dev-341\userData\logs\app.2026-12-05.log"
KEYS = [
    "session baseline captured",
    "session baseline truncated",
    "Eureka prompt submitted",
    "Eureka kernel session created",
    "Eureka stream finished",
    "Eureka kernel provider already synced",
    "Eureka turn watchdog",
    "TurnConvergence",
]


def main():
    a, b = sys.argv[1], sys.argv[2]
    c = collections.Counter()
    ts_counts = collections.Counter()
    samples = []
    for line in open(LOG, encoding="utf-8", errors="replace"):
        m = re.search(r'"timestamp":"2026-12-05 (\d\d:\d\d:\d\d)', line)
        if not m:
            continue
        t = m.group(1)
        if not (a <= t <= b):
            continue
        for k in KEYS:
            if k in line:
                c[k] += 1
                if k in ("session baseline captured", "Eureka turn watchdog"):
                    ts_counts[t] += 1
                    if len(samples) < 6:
                        samples.append(line[:200])
    print(json.dumps({"window": [a, b], "counts": dict(c),
                      "baseline_by_second": dict(ts_counts),
                      "samples": samples}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
