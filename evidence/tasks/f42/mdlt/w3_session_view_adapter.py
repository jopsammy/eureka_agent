# -*- coding: utf-8 -*-
"""W3 formal run: route session_view cases through test_entry_adapter.py.

Cases = the W0 baseline regressions (recipes/session_view.yaml) + the W3
session/routing/scroll suite + the W3 transcript/tool suite + the W3 P1
implemented subset. We run the suite in bounded batches (each adapter
invocation <= 300s) and aggregate the per-case harness_result.json.

Writes WAVES/W3_session_view_adapter.json and leaves run-scoped evidence under
runs/w3_session_view_adapter_<ts>/.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import yaml

import os as _os
_F42 = Path(__file__).resolve().parents[1]
if str(_F42) not in sys.path:
    sys.path.insert(0, str(_F42))
from _harness.deadline import run_with_wall  # noqa: E402

_T0 = time.time()
WALL_S = float(_os.environ.get("F42_WALL_S", "2400"))

ROOT = Path(r"D:\eureka_agent")
MDLT = ROOT / "test_reports/f42/mdlt"
ADAPTER = ROOT / "test_reports/_harness/test_entry_adapter.py"
RUNNER = MDLT / "harness/runner.py"
RECIPES = MDLT / "recipes"
MANIFEST = ROOT / ".opencode/skills/mdlt-machinery/references/manifests/f42_tui_session_view.md"
TS = time.strftime("%Y%m%d_%H%M%S")
EV = MDLT / "runs" / ("w3_session_view_adapter_" + TS)
DOMAIN = "session_view"
RECIPE_ID = "f42_tui_session_view"
CASE_FILES = [
    RECIPES / "session_view.yaml",
    RECIPES / "session_view_w3_sessions.yaml",
    RECIPES / "session_view_w3_transcript.yaml",
    RECIPES / "session_view_w3_p1.yaml",
]
BATCH_SIZE = 9


def load_cases():
    out = []
    for f in CASE_FILES:
        data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        for c in (data.get("cases") or []):
            if c.get("id"):
                out.append((f, c))
    return out


def run_batch(name, batch, ev_root):
    ev = ev_root / name
    ev.mkdir(parents=True, exist_ok=True)
    argv = [sys.executable, str(ADAPTER)]
    for f, c in batch:
        argv += [
            "--script", sys.executable,
            "--script-arg", str(RUNNER),
            "--script-arg", "--cases", "--script-arg", str(f),
            "--script-arg", "--case-id", "--script-arg", c["id"],
            "--script-arg", "--out", "--script-arg", str(ev / c["id"]),
            "--script-arg", "--deadline-s", "--script-arg", "60",
            "--case-id", c["id"],
        ]
    argv += ["--evidence-dir", str(ev), "--mdlt-gate", "hard",
             "--manifest", str(MANIFEST),
             "--case-timeout-s", "90", "--whole-timeout-s", "290",
             "--approved-overrun", "--approval-ref", "f42_w3_session_view_20261126",
             "--parallel", "1", "--no-window"]
    t0 = time.time()
    print("batch %s cases=%d start" % (name, len(batch)), flush=True)
    try:
        p = subprocess.run(argv, cwd=str(ROOT), capture_output=True, text=True,
                           timeout=320, encoding="utf-8", errors="replace")
        rc = p.returncode
        tail = (p.stdout or "")[-600:]
    except subprocess.TimeoutExpired:
        rc = "timeout"
        tail = "adapter timeout"
    el = round(time.time() - t0, 1)
    print("batch %s rc=%s %.1fs" % (name, rc, el), flush=True)
    return {"batch": name, "cases": len(batch), "adapter_rc": rc,
            "elapsed_s": el, "tail": tail, "evidence": str(ev)}


def main():
    cases = load_cases()
    ev = EV / DOMAIN
    ev.mkdir(parents=True, exist_ok=True)
    batches = [cases[i:i + BATCH_SIZE] for i in range(0, len(cases), BATCH_SIZE)]
    batch_meta = []
    ev_of = {}
    for i, b in enumerate(batches):
        name = "b%d" % (i + 1)
        meta = run_batch(name, b, ev)
        batch_meta.append(meta)
        for f, c in b:
            ev_of[c["id"]] = Path(meta["evidence"])

    rows = []
    for f, c in cases:
        ev_b = ev_of.get(c["id"], ev)
        rp = ev_b / c["id"] / "harness_result.json"
        if not rp.is_file():
            rp = ev_b / c["id"] / "result.json"
        if rp.is_file():
            try:
                row = json.loads(rp.read_text(encoding="utf-8"))
            except Exception as e:  # noqa: BLE001
                row = {"id": c["id"], "verdict": "UNDECIDABLE", "reason": "unreadable:%r" % e}
        else:
            row = {"id": c["id"], "verdict": "UNDECIDABLE", "reason": "adapter_no_result"}
        rows.append({"id": c["id"], "priority": c.get("priority"),
                     "semantic_ids": c.get("semantic_ids", []),
                     "source": Path(f).name,
                     "verdict": row.get("verdict"), "reason": row.get("reason"),
                     "passed": row.get("assertions_passed"),
                     "total": row.get("assertions_total"),
                     "failed_assertions": [a for a in row.get("assertions", []) if not a.get("ok")]})

    counts = {v: sum(1 for r in rows if r["verdict"] == v)
              for v in ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE")}
    agg = {"run": TS, "domain": DOMAIN, "recipe_id": RECIPE_ID,
           "evidence_dir": str(ev), "batches": batch_meta,
           "cases": len(rows), "verdicts": counts, "results": rows}
    (MDLT / "WAVES").mkdir(parents=True, exist_ok=True)
    out = MDLT / "WAVES" / "W3_session_view_adapter.json"
    agg.update({"deadline_s": WALL_S, "iterations": len(rows),
                "wall_ms": round((time.time() - _T0) * 1000, 1)})
    out.write_text(json.dumps(agg, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"verdicts": counts, "cases": len(rows), "evidence": str(ev)},
                     ensure_ascii=False))


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        run_with_wall(lambda: time.sleep(0.05), WALL_S, label="self-test")
        print(json.dumps({"self_test": "PASS", "deadline_s": WALL_S,
                          "iterations": 0,
                          "wall_ms": round((time.time() - _T0) * 1000, 1)},
                         ensure_ascii=False))
        raise SystemExit(0)
    run_with_wall(main, WALL_S, label="w3_session_view_adapter")
