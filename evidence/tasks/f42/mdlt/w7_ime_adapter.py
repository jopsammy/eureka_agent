# -*- coding: utf-8 -*-
"""W7 IME split formal run (PR-052 -> C1 machine-judgeable + C2 UNDECIDABLE(platform)).

Steps:
  1. RED-FIRST calibration (counterfactual assertions) via harness/runner.py directly:
     a mutated subset of the green cases MUST come back FAIL, proving the screen
     assertions are not vacuous. Written to <run>/redfirst/ and red_first.json.
  2. FORMAL run: route the 7 W7 IME cases through test_entry_adapter.py
     (--mdlt-gate hard --manifest manifests/f42_tui_prompt_w7_ime.md), one adapter
     script point per case.
  3. Aggregate to test_reports/f42/mdlt/WAVES/W7_ime_adapter.json.

Does NOT touch TUI source, the old recipe (prompt.yaml), or the recipes registry.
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
WALL_S = float(_os.environ.get("F42_WALL_S", "700"))

ROOT = Path(r"D:\eureka_agent")
MDLT = ROOT / "test_reports/f42/mdlt"
ADAPTER = ROOT / "test_reports/_harness/test_entry_adapter.py"
RUNNER = MDLT / "harness/runner.py"
RECIPES = MDLT / "recipes"
RECIPE_FILE = RECIPES / "prompt_w7_ime.yaml"
MANIFEST = MDLT / "manifests/f42_tui_prompt_w7_ime.md"
TS = time.strftime("%Y%m%d_%H%M%S")
RUN = MDLT / "runs" / ("w7_ime_adapter_" + TS)
DOMAIN = "prompt"
RECIPE_ID = "f42_tui_prompt"


def load_cases():
    data = yaml.safe_load(RECIPE_FILE.read_text(encoding="utf-8")) or {}
    return [c for c in (data.get("cases") or []) if c.get("id")]


def run_red_first(cases):
    """Counterfactual: mutate one green case so a real assertion must fail."""
    base = next(c for c in cases if c["id"] == "ime.c1_cjk_typed")
    red_a = json.loads(json.dumps(base))
    red_a["id"] = "ime.red.expected_text_missing"
    # point present-text assertion at an absent sentinel -> must FAIL
    red_a["assertions"][0] = dict(red_a["assertions"][0])
    red_a["assertions"][0]["text"] = "› 你好世界__RED__"
    red_b = json.loads(json.dumps(base))
    red_b["id"] = "ime.red.not_contains_present"
    # assert a present token is ABSENT -> must FAIL
    red_b["assertions"].append({"type": "not_contains", "text": "你", "screen": "cjk"})

    rf_dir = RUN / "redfirst"
    rf_dir.mkdir(parents=True, exist_ok=True)
    rf_cases = rf_dir / "red_cases.yaml"
    rf_cases.write_text(
        yaml.safe_dump({"cases": [red_a, red_b]}, allow_unicode=True, sort_keys=False),
        encoding="utf-8")
    rf_out = rf_dir / "run"
    rf_out.mkdir(parents=True, exist_ok=True)
    argv = [sys.executable, str(RUNNER), "--cases", str(rf_cases),
            "--out", str(rf_out), "--deadline-s", "60"]
    t0 = time.time()
    proc = subprocess.run(argv, cwd=str(ROOT), capture_output=True, text=True,
                          timeout=180, encoding="utf-8", errors="replace")
    rows = []
    for rid in (red_a["id"], red_b["id"]):
        p = rf_out / rid.replace(".", ".") / "result.json"
        if not p.is_file():
            # runner sanitizes dir names
            cand = list(rf_out.glob("*/result.json"))
            p = next((c for c in cand if json.loads(c.read_text(encoding="utf-8")).get("id") == rid), None)
        if p and p.is_file():
            r = json.loads(p.read_text(encoding="utf-8"))
            rows.append({"id": rid, "verdict": r.get("verdict"), "reason": r.get("reason")})
        else:
            rows.append({"id": rid, "verdict": "UNDECIDABLE", "reason": "red_no_result"})
    red_ok = bool(rows) and all(r["verdict"] == "FAIL" for r in rows)
    rec = {"red_ok": red_ok, "elapsed_s": round(time.time() - t0, 1),
           "rc": proc.returncode, "rows": rows,
           "note": "RED = counterfactual assertion must FAIL; GREEN = formal C1 cases PASS"}
    (rf_dir / "red_first.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2),
                                           encoding="utf-8")
    print("red-first red_ok=%s %s" % (red_ok, json.dumps(rows, ensure_ascii=False)), flush=True)
    return rec


def main():
    cases = load_cases()
    ev = RUN / DOMAIN
    ev.mkdir(parents=True, exist_ok=True)

    red = run_red_first(cases)

    argv = [sys.executable, str(ADAPTER)]
    for c in cases:
        argv += [
            "--script", sys.executable,
            "--script-arg", str(RUNNER),
            "--script-arg", "--cases", "--script-arg", str(RECIPE_FILE),
            "--script-arg", "--case-id", "--script-arg", c["id"],
            "--script-arg", "--out", "--script-arg", str(ev / c["id"]),
            "--script-arg", "--deadline-s", "--script-arg", "105",
            "--case-id", c["id"],
        ]
    argv += ["--evidence-dir", str(ev), "--mdlt-gate", "hard",
             "--manifest", str(MANIFEST),
             "--case-timeout-s", "120", "--whole-timeout-s", "290",
             "--approved-overrun", "--approval-ref", "f42_w7_ime_20261127",
             "--parallel", "1", "--no-window"]
    t0 = time.time()
    print("adapter start cases=%d" % len(cases), flush=True)
    try:
        p = subprocess.run(argv, cwd=str(ROOT), capture_output=True, text=True,
                           timeout=320, encoding="utf-8", errors="replace")
        rc = p.returncode
        tail = (p.stdout or "")[-1600:]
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
           "recipe_file": str(RECIPE_FILE), "manifest": str(MANIFEST),
           "evidence_dir": str(ev), "adapter_rc": rc, "elapsed_s": el,
           "cases": len(rows), "verdicts": counts, "red_first": red,
           "results": rows, "adapter_tail": tail}
    (MDLT / "WAVES").mkdir(parents=True, exist_ok=True)
    out = MDLT / "WAVES" / "W7_ime_adapter.json"
    agg.update({"deadline_s": WALL_S, "iterations": len(rows),
                "wall_ms": round((time.time() - _T0) * 1000, 1)})
    out.write_text(json.dumps(agg, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"verdicts": counts, "cases": len(rows),
                      "evidence": str(ev)}, ensure_ascii=False))


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        run_with_wall(lambda: time.sleep(0.05), WALL_S, label="self-test")
        print(json.dumps({"self_test": "PASS", "deadline_s": WALL_S,
                          "iterations": 0,
                          "wall_ms": round((time.time() - _T0) * 1000, 1)},
                         ensure_ascii=False))
        raise SystemExit(0)
    run_with_wall(main, WALL_S, label="w7_ime_adapter")
