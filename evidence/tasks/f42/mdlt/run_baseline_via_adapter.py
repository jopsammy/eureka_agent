# -*- coding: utf-8 -*-
"""Formal baseline: route every domain case through test_entry_adapter.py (mdlt-gate hard).

One adapter invocation per domain (its manifest). Each case is a --script pointing at
harness/runner.py in single-case mode, so per-case evidence (result.json, case_result.json,
stdout/stderr/progress, screen.*) is produced by the adapter. Aggregates BASELINE_RESULTS.md
+ defects.json.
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
MANIFEST = ROOT / ".opencode/skills/mdlt-machinery/references/manifests"
TS = time.strftime("%Y%m%d_%H%M%S")
EV = MDLT / "runs" / ("adapter_baseline_" + TS)

DOMAINS = {
    "shell": "f42_tui_shell",
    "session_view": "f42_tui_session_view",
    "stream_sync": "f42_tui_stream_sync",
    "prompt": "f42_tui_prompt",
    "dialog": "f42_tui_dialog",
    "chrome": "f42_tui_chrome",
}

# candidate defect refs (module16, read-only; labels = 候选, from GAP + METHODS)
CANDIDATES = {
    "ch.spinner_motion": {"area": "modules/模块16_TUI终端面/src/ui/layout.rs",
                          "ref": "layout.rs:126-138,205-238", "severity": "体验",
                          "note": "加载/等待态 spinner 字形存在但 1.6s 内帧 0 变化（相位不推进）"},
    "smoke.spinner_motion": {"area": "modules/模块16_TUI终端面/src/ui/layout.rs",
                             "ref": "layout.rs:126-138,205-238", "severity": "体验",
                             "note": "同上"},
    "ch.sidebar_toggle": {"area": "modules/模块16_TUI终端面/src/ui/layout.rs",
                          "ref": "layout.rs(键处理/侧栏开关)", "severity": "体验",
                          "note": "Ctrl-B 第一次无效，第二次才隐藏侧栏"},
    "pr.newline_multiline": {"area": "modules/模块16_TUI终端面/src/ui/layout.rs",
                             "ref": "layout.rs:321-335 / composer.rs", "severity": "挡用",
                             "note": "Ctrl-J（footer 宣称换行）不插入换行，且其后键入被吞（输入失活）"},
    "pr.bracketed_paste": {"area": "modules/模块16_TUI终端面/src/ui/layout.rs",
                           "ref": "layout.rs:258-269 (仅处理 Paste/Key, 未 EnableBracketedPaste)", "severity": "挡用",
                           "note": "bracketed paste 第二行丢失（多行粘贴不可用）"},
}


def load_cases():
    out = []
    for f in sorted(RECIPES.glob("*.yaml")):
        if f.name.startswith("_"):
            continue
        data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        for c in data.get("cases") or []:
            if c.get("id"):
                c["_file"] = f.name
                out.append(c)
    return out


def run_domain(dom, rid, cases):
    ev = EV / dom
    ev.mkdir(parents=True, exist_ok=True)
    argv = [sys.executable, str(ADAPTER)]
    for c in cases:
        argv += [
            "--script", sys.executable,
            "--script-arg", str(RUNNER),
            "--script-arg", "--cases", "--script-arg", str(RECIPES),
            "--script-arg", "--case-id", "--script-arg", c["id"],
            "--script-arg", "--out", "--script-arg", str(ev / c["id"]),
            "--script-arg", "--deadline-s", "--script-arg", "105",
            "--case-id", c["id"],
        ]
    argv += ["--evidence-dir", str(ev), "--mdlt-gate", "hard",
             "--manifest", str(MANIFEST / (rid + ".md")),
             "--case-timeout-s", "120", "--whole-timeout-s", "290",
             "--approved-overrun", "--approval-ref", "f42_w0_mdlt_baseline_20261126",
             "--parallel", "1", "--no-window"]
    t0 = time.time()
    print("[%s] adapter start cases=%d" % (dom, len(cases)), flush=True)
    try:
        p = subprocess.run(argv, cwd=str(ROOT), capture_output=True, text=True,
                           timeout=330, encoding="utf-8", errors="replace")
        rc = p.returncode
        tail = (p.stdout or "")[-800:]
    except subprocess.TimeoutExpired:
        rc = "timeout"
        tail = "adapter timeout"
    el = round(time.time() - t0, 1)
    print("[%s] adapter rc=%s %.1fs" % (dom, rc, el), flush=True)
    # collect per-case result.json
    rows = []
    for c in cases:
        rp = ev / c["id"] / "harness_result.json"
        if not rp.is_file():
            rp = ev / c["id"] / "result.json"
        if rp.is_file():
            try:
                row = json.loads(rp.read_text(encoding="utf-8"))
                if isinstance(row, dict) and "verdict" in row:
                    rows.append(row)
                else:
                    rows.append({"id": c["id"], "verdict": "UNDECIDABLE",
                                 "reason": "non_runner_result"})
            except Exception as e:
                rows.append({"id": c["id"], "verdict": "UNDECIDABLE",
                             "reason": "unreadable_result:%r" % e})
        else:
            rows.append({"id": c["id"], "verdict": "UNDECIDABLE",
                         "reason": "adapter_no_result"})
    summary = {}
    sp = ev / "summary.json"
    if sp.is_file():
        try:
            summary = json.loads(sp.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"domain": dom, "recipe_id": rid, "rc": rc, "elapsed_s": el,
            "cases": rows, "adapter_summary_path": str(sp), "tail": tail}


def main():
    cases = load_cases()
    by_dom = {}
    for c in cases:
        by_dom.setdefault(c.get("domain"), []).append(c)
    allres = []
    for dom, rid in DOMAINS.items():
        dcs = by_dom.get(dom, [])
        if dcs:
            allres.append(run_domain(dom, rid, dcs))

    # aggregate
    flat = []
    for d in allres:
        for r in d["cases"]:
            if not isinstance(r, dict) or "id" not in r:
                r = {"id": str(r)[:40], "verdict": "UNDECIDABLE",
                     "reason": "malformed_case_result"}
            r["_domain"] = d["domain"]
            flat.append(r)
    counts = {v: sum(1 for r in flat if r.get("verdict") == v)
              for v in ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE")}
    defects = []
    for r in flat:
        if r.get("verdict") in ("FAIL", "BLOCKED", "UNDECIDABLE"):
            cand = CANDIDATES.get(r["id"], {})
            defects.append({
                "id": r["id"], "domain": r.get("_domain"), "verdict": r.get("verdict"),
                "reason": r.get("reason"),
                "failed_assertions": [a for a in r.get("assertions", []) if not a.get("ok")],
                "semantic_ids": r.get("semantic_ids", []),
                "candidate_ref": cand,
                "evidence": (r.get("capture") or {}).get("screen_path"),
            })
    agg = {"run": TS, "evidence_dir": str(EV), "cases": len(flat),
           "verdicts": counts, "domains": [
               {"domain": d["domain"], "recipe_id": d["recipe_id"], "rc": d["rc"],
                "elapsed_s": d["elapsed_s"],
                "verdicts": {v: sum(1 for r in d["cases"] if r.get("verdict") == v)
                             for v in ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE")}}
               for d in allres],
           "results": [{"id": r["id"], "domain": r.get("_domain"),
                        "priority": r.get("priority"),
                        "semantic_ids": r.get("semantic_ids", []),
                        "verdict": r.get("verdict"), "reason": r.get("reason"),
                        "passed": r.get("assertions_passed"), "total": r.get("assertions_total")}
                       for r in flat],
           "defects": defects}
    agg.update({"deadline_s": WALL_S, "iterations": len(flat),
                "wall_ms": round((time.time() - _T0) * 1000, 1)})
    (MDLT / "baseline_adapter.json").write_text(
        json.dumps(agg, ensure_ascii=False, indent=2), encoding="utf-8")
    (MDLT / "defects.json").write_text(
        json.dumps(defects, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"verdicts": counts, "cases": len(flat),
                      "evidence": str(EV)}, ensure_ascii=False))


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        run_with_wall(lambda: time.sleep(0.05), WALL_S, label="self-test")
        print(json.dumps({"self_test": "PASS", "deadline_s": WALL_S,
                          "iterations": 0,
                          "wall_ms": round((time.time() - _T0) * 1000, 1)},
                         ensure_ascii=False))
        raise SystemExit(0)
    run_with_wall(main, WALL_S, label="run_baseline_via_adapter")
