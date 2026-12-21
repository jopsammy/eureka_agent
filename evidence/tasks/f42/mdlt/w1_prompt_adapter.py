# -*- coding: utf-8 -*-
"""W1 formal run: route the prompt-domain cases through test_entry_adapter.py
(--mdlt-gate hard, manifest f42_tui_prompt). One adapter invocation for the domain,
each case = a --script point at harness/runner.py single-case mode.

Writes WAVES/W1_prompt_adapter.json (aggregate) and leaves run-scoped evidence
under runs/w1_prompt_adapter_<ts>/.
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
WALL_S = float(_os.environ.get("F42_WALL_S", "400"))

ROOT = Path(r"D:\eureka_agent")
MDLT = ROOT / "test_reports/f42/mdlt"
ADAPTER = ROOT / "test_reports/_harness/test_entry_adapter.py"
RUNNER = MDLT / "harness/runner.py"
RECIPES = MDLT / "recipes"
MANIFEST = ROOT / ".opencode/skills/mdlt-machinery/references/manifests/f42_tui_prompt.md"
TS = time.strftime("%Y%m%d_%H%M%S")
EV = MDLT / "runs" / ("w1_prompt_adapter_" + TS)
DOMAIN = "prompt"
RECIPE_ID = "f42_tui_prompt"


def load_cases():
    data = yaml.safe_load((RECIPES / "prompt.yaml").read_text(encoding="utf-8")) or {}
    return [c for c in (data.get("cases") or []) if c.get("id")]


def main():
    cases = load_cases()
    ev = EV / DOMAIN
    ev.mkdir(parents=True, exist_ok=True)
    argv = [sys.executable, str(ADAPTER)]
    for c in cases:
        argv += [
            "--script", sys.executable,
            "--script-arg", str(RUNNER),
            "--script-arg", "--cases", "--script-arg", str(RECIPES / "prompt.yaml"),
            "--script-arg", "--case-id", "--script-arg", c["id"],
            "--script-arg", "--out", "--script-arg", str(ev / c["id"]),
            "--script-arg", "--deadline-s", "--script-arg", "105",
            "--case-id", c["id"],
        ]
    argv += ["--evidence-dir", str(ev), "--mdlt-gate", "hard",
             "--manifest", str(MANIFEST),
             "--case-timeout-s", "120", "--whole-timeout-s", "290",
             "--approved-overrun", "--approval-ref", "f42_w1_prompt_20261126",
             "--parallel", "1", "--no-window"]
    t0 = time.time()
    print("adapter start cases=%d" % len(cases), flush=True)
    try:
        p = subprocess.run(argv, cwd=str(ROOT), capture_output=True, text=True,
                           timeout=320, encoding="utf-8", errors="replace")
        rc = p.returncode
        tail = (p.stdout or "")[-1200:]
    except subprocess.TimeoutExpired:
        rc = "timeout"
        tail = "adapter timeout"
    el = round(time.time() - t0, 1)
    print("adapter rc=%s %.1fs" % (rc, el), flush=True)

    rows = []
    for c in cases:
        rp = ev / c["id"] / "harness_result.json"
        if not rp.is_file():
            rp = ev / c["id"] / "result.json"
        if rp.is_file():
            try:
                row = json.loads(rp.read_text(encoding="utf-8"))
            except Exception as e:  # noqa: BLE001
                row = {"id": c["id"], "verdict": "UNDECIDABLE", "reason": "unreadable:%r" % e}
        else:
            row = {"id": c["id"], "verdict": "UNDECIDABLE", "reason": "adapter_no_result"}
        rows.append({"id": c["id"], "priority": c.get("priority"),
                     "semantic_ids": c.get("semantic_ids", []),
                     "verdict": row.get("verdict"), "reason": row.get("reason"),
                     "passed": row.get("assertions_passed"),
                     "total": row.get("assertions_total"),
                     "failed_assertions": [a for a in row.get("assertions", []) if not a.get("ok")]})

    counts = {v: sum(1 for r in rows if r["verdict"] == v)
              for v in ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE")}
    agg = {"run": TS, "domain": DOMAIN, "recipe_id": RECIPE_ID,
           "evidence_dir": str(ev), "adapter_rc": rc, "elapsed_s": el,
           "cases": len(rows), "verdicts": counts, "results": rows,
           "adapter_tail": tail}
    (MDLT / "WAVES").mkdir(parents=True, exist_ok=True)
    out = MDLT / "WAVES" / "W1_prompt_adapter.json"
    agg.update({"deadline_s": WALL_S, "iterations": len(rows),
                "wall_ms": round((time.time() - _T0) * 1000, 1)})
    out.write_text(json.dumps(agg, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"verdicts": counts, "cases": len(rows),
                      "evidence": str(ev)}, ensure_ascii=False))


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        # no-drive wall self-test: proves the code-level wall without spawning TUI
        run_with_wall(lambda: time.sleep(0.05), WALL_S, label="self-test")
        print(json.dumps({"self_test": "PASS", "deadline_s": WALL_S,
                          "iterations": 0,
                          "wall_ms": round((time.time() - _T0) * 1000, 1)},
                         ensure_ascii=False))
        raise SystemExit(0)
    run_with_wall(main, WALL_S, label="w1_prompt_adapter")
