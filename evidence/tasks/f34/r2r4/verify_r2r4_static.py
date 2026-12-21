# -*- coding: utf-8 -*-
"""R2-4 静态证据复核（只读既有 f34 证据，不跑真机 / 不连核桥 / 不启 dev）。

用途：给 T2_STREAM_EVIDENCE.md / T3_TERMINAL_PROJECTION.md 提供可复算的
「存量证据现状」计数与哈希。**这不是实测**——所有产物均早于本轮改动
（2026-10-22 及更早），真机证据在 R2-4 语境下 = 当前不可判定。
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
F34E = os.path.abspath(os.path.join(HERE, "..", "f34e"))

ARTIFACTS = [
    "b6_live/t2_live/events.jsonl",
    "b6_live/t2_direct/events.jsonl",
    "b6_live/t3_nested/events.jsonl",
    "b6_live/e2_live/events.jsonl",
    "b6_live/root_auto/summary.json",
    "live/verify.json",
]


def md5_of(path: str) -> str:
    handle = open(path, "rb")
    try:
        return hashlib.md5(handle.read()).hexdigest()
    finally:
        handle.close()


def load_events(path: str) -> list:
    events = []
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                events.append(json.loads(line))
            except ValueError:
                continue
    return events


def kind_counts(events: list) -> dict:
    counts: dict = {}
    for event in events:
        kind = str(event.get("kind"))
        counts[kind] = counts.get(kind, 0) + 1
    return counts


def main() -> int:
    checks = []
    report = {"generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S"), "artifacts": {}}

    def check(name: str, observed, expected) -> None:
        ok = observed == expected
        checks.append({"check": name, "observed": observed, "expected": expected, "ok": ok})

    for rel in ARTIFACTS:
        path = os.path.join(F34E, rel)
        if not os.path.exists(path):
            report["artifacts"][rel] = {"exists": False}
            check("exists:" + rel, False, True)
            continue
        report["artifacts"][rel] = {
            "exists": True,
            "size": os.path.getsize(path),
            "md5": md5_of(path),
            "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(path))),
        }

    t2 = load_events(os.path.join(F34E, "b6_live/t2_live/events.jsonl"))
    t2_stopped = [e for e in t2 if e.get("kind") == "stopped"]
    t2_stats = (t2_stopped[-1].get("stats") if t2_stopped else {}) or {}
    report["t2"] = {
        "kindCounts": kind_counts(t2),
        "streamStats": t2_stats,
    }
    check("t2 activity_events>0", int(t2_stats.get("activity_events", 0)) > 0, True)
    check("t2 undecidable recorded", int(t2_stats.get("undecidable", 0)) > 0, True)
    check(
        "t2 no terminate event",
        len([e for e in t2 if e.get("status") == "terminated"]),
        0,
    )

    t3 = load_events(os.path.join(F34E, "b6_live/t3_nested/events.jsonl"))
    t3_counts = kind_counts(t3)
    t3_terminated = [
        e for e in t3 if e.get("kind") == "arbitration" and e.get("status") == "terminated"
    ]
    report["t3"] = {
        "kindCounts": t3_counts,
        "terminated": len(t3_terminated),
        "terminatedHasRecord": [
            isinstance((e.get("result") or {}).get("record"), dict) for e in t3_terminated
        ],
        "parentNotification": t3_counts.get("parent_notification", 0),
    }
    check("t3 main_action_ok>=1", t3_counts.get("main_action_ok", 0) >= 1, True)
    check("t3 terminated>=1", len(t3_terminated) >= 1, True)
    check(
        "t3 no TerminalRecord in historical run (pre-R2-1/R2-4)",
        any(report["t3"]["terminatedHasRecord"]),
        False,
    )

    summary = json.load(
        open(os.path.join(F34E, "b6_live/root_auto/summary.json"), "r", encoding="utf-8")
    )
    repacing = summary.get("repacing_result") or {}
    texts = [m.get("text") for m in summary.get("messages") or []]
    report["rootAuto"] = {
        "rootSessionId": summary.get("root"),
        "repacingDelivered": repacing.get("delivered"),
        "repacingState": repacing.get("state"),
        "bridgeBaseUrl": repacing.get("bridgeBaseUrl"),
        "messageCount": len(summary.get("messages") or []),
        "syntheticContinuationMarked": "syntheticContinuation" in repacing,
    }
    check("root repacing delivered (historical)", repacing.get("delivered"), True)
    check("root continuation user message present", any(t and len(t) > 0 for t in texts[2:]), True)
    check(
        "root historical events lack syntheticContinuation (R2-4 additive marker)",
        report["rootAuto"]["syntheticContinuationMarked"],
        False,
    )

    report["checks"] = checks
    report["allStaticChecksOk"] = all(c["ok"] for c in checks)
    report["liveExecutedInThisLeaf"] = False

    out_path = os.path.join(HERE, "STATIC_CHECK.json")
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["allStaticChecksOk"] else 1


if __name__ == "__main__":
    sys.exit(main())
