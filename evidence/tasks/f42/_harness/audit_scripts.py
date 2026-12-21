#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Static audit of f42 scripts for the SCRIPT_DISCIPLINE (code-level wall).

Reads every target .py and classifies the presence of:
  - code-level wall  : threading.Timer / watchdog() / Deadline( / run_with_wall /
                       signal.alarm / SIGALRM / a background Thread that expires
  - cooperative wall : deadline var + check()/remaining()/expired() per loop
  - external only    : subprocess.run(..., timeout=) / Popen + wait(timeout)
  - iteration cap    : range()/max_attempts/max_iterations/retries cap/... < N
  - finally cleanup  : finally: + close()/terminate/kill/cancel_io/stop()
  - summary fields   : deadline_s + wall_ms + iterations

Emits JSON (for the report) to stdout. Pure stdlib, bounded by Deadline(90).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _harness.deadline import Deadline, run_with_wall  # noqa: E402

F42 = Path(r"D:\eureka_agent\test_reports\f42")
TEMP = Path.home() / "AppData" / "Local" / "Temp" / "opencode"

RE = {
    "timer_wall": re.compile(r"threading\.Timer|watchdog\(|Deadline\(|run_with_wall|signal\.alarm|SIGALRM|Thread\([^)]*daemon"),
    "deadline_var": re.compile(r"deadline|_deadline|remaining\(\)|\.expired\(\)|_expired"),
    "timeout": re.compile(r"timeout\s*=|timeout_ms|timeout_s|TimeoutExpired"),
    "iter_cap": re.compile(r"iterations_cap|max_attempts|max_iterations|MAX_[A-Z_]*ATTEMPT|retries\s*=|attempts?\s*<|range\(\s*\d|<\s*\d+\s*:.*attempt|for\s+\w+\s+in\s+range"),
    "finally": re.compile(r"^\s*finally\s*:", re.M),
    "cleanup": re.compile(r"\.close\(|terminate|\.kill\(|cancel_io|\.stop\(|kill_pid|terminate_pid"),
    "while_true": re.compile(r"^\s*while\s+True\s*:", re.M),
    "has_main": re.compile(r"if\s+__name__\s*==\s*['\"]__main__['\"]"),
    "summary_deadline": re.compile(r"deadline_s"),
    "summary_wall": re.compile(r"wall_ms"),
    "summary_iter": re.compile(r"iterations"),
    "server": re.compile(r"serve_forever|HTTPServer|BaseHTTPRequestHandler|\.accept\(\)|while\s+True"),
    "network": re.compile(r"requests\.|httpx\.|urlopen\(|\.connect\(|socket\."),
}


def classify(rel, text):
    hit = {k: bool(rx.search(text)) for k, rx in RE.items()}
    has_main = hit["has_main"]
    code_wall = hit["timer_wall"]
    coop_wall = hit["deadline_var"] and (
        "check(" in text or "remaining()" in text or "_expired" in text or ".expired()" in text
    )
    ext_only = hit["timeout"] and not (code_wall or coop_wall)

    parts = rel.parts
    name = rel.name
    lib_dir = (
        (len(parts) >= 2 and parts[0] == "mdlt" and parts[1] == "harness" and name != "runner.py")
        or (parts and parts[0] == "_harness")
        or name == "__init__.py"
    )
    if lib_dir:
        kind = "lib"          # imported module, no top-level entry
    elif "adapter" in name or name.endswith("_adapter.py") or "rerun" in name:
        kind = "adapter"
    elif "harness" in parts:
        kind = "harness"
    elif "tier1_ablation" in parts:
        kind = "script"
    elif "phase1" in parts:
        kind = "probe"
    elif "semantics" in parts:
        kind = "generator"
    elif "runs" in parts:
        kind = "historical-run"
    elif "evidence" in parts:
        kind = "evidence"
    else:
        kind = "script"

    # wall status
    if kind == "lib":
        wall = "N/A(库)"
    elif code_wall:
        wall = "有墙(代码级)"
    elif coop_wall:
        wall = "有墙(协作式)"
    elif ext_only:
        wall = "仅外部timeout"
    else:
        wall = "无墙"

    # risk
    risk = "低"
    risky_loop = hit["while_true"] and not hit["iter_cap"]
    if kind == "lib":
        risk = "低"
    elif wall == "无墙" and (has_main):
        risk = "高" if (hit["server"] or risky_loop or hit["network"]) else "中"
    elif wall == "仅外部timeout":
        risk = "中" if (hit["server"] or risky_loop) else "低"
    elif risky_loop:
        risk = "中"

    missing = []
    if wall in ("无墙", "仅外部timeout"):
        missing.append("代码级watchdog")
    if risky_loop:
        missing.append("无界while/迭代上限")
    if not (hit["finally"] and hit["cleanup"]) and wall != "N/A(库)":
        missing.append("finally清理")
    if not (hit["summary_deadline"] and hit["summary_wall"] and hit["summary_iter"]):
        if kind != "lib":
            missing.append("summary(deadline_s/wall_ms/iterations)")

    return {
        "path": rel.as_posix(),
        "kind": kind,
        "wall": wall,
        "risk": risk,
        "code_wall": code_wall,
        "coop_wall": coop_wall,
        "ext_timeout": hit["timeout"],
        "iter_cap": hit["iter_cap"],
        "finally_cleanup": hit["finally"] and hit["cleanup"],
        "summary": {
            "deadline_s": hit["summary_deadline"],
            "wall_ms": hit["summary_wall"],
            "iterations": hit["summary_iter"],
        },
        "has_main": has_main,
        "while_true": hit["while_true"],
        "server": hit["server"],
        "missing": missing,
    }


def scan():
    targets = sorted(F42.rglob("*.py"))
    temps = sorted(TEMP.glob("f42_*.py")) if TEMP.is_dir() else []
    d = Deadline(90, label="audit", iterations_cap=500)
    rows = []
    for p in targets:
        d.tick()
        d.check()
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except Exception as e:  # noqa: BLE001
            rows.append({"path": str(p), "error": repr(e)})
            continue
        try:
            rel = p.relative_to(F42)
        except ValueError:
            rel = p
        rows.append(classify(rel, text))
    for p in temps:
        d.tick()
        d.check()
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except Exception as e:  # noqa: BLE001
            rows.append({"path": "<TEMP>/" + p.name, "error": repr(e)})
            continue
        rows.append(classify(Path("<TEMP>") / p.name, text))

    counts = {}
    for r in rows:
        if "error" in r:
            continue
        counts[r["wall"]] = counts.get(r["wall"], 0) + 1
    risk_counts = {}
    for r in rows:
        if "error" in r:
            continue
        risk_counts[r["risk"]] = risk_counts.get(r["risk"], 0) + 1
    return {
        "total": len(rows),
        "wall_counts": counts,
        "risk_counts": risk_counts,
        "deadline_s": 90,
        "iterations": d.iterations,
        "wall_ms": d.wall_ms(),
        "rows": rows,
    }


if __name__ == "__main__":
    def _main():
        out = scan()
        dest = F42 / "_ledger" / "_audit_raw.json"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"total": out["total"], "wall_counts": out["wall_counts"],
                          "risk_counts": out["risk_counts"], "dest": str(dest)},
                         ensure_ascii=False))

    run_with_wall(_main, 90, label="audit_scripts")
