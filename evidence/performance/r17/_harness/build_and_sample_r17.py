# -*- coding: utf-8 -*-
"""R17-A W2 chain: build a live representative tree, then IMMEDIATELY take one D_total
sample on it (existing-root mode), so the measurement sees the gated round before the
agent starts another round. Both steps go through the F40 adapter (unique test entry)."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
HERE = os.path.dirname(os.path.abspath(__file__))
ADAPTER = os.path.join(ROOT, "test_reports", "_harness", "test_entry_adapter.py")
BUILD = os.path.join(HERE, "build_tree_r17.py")
PROBE = os.path.join(HERE, "probe_r17.py")
NO_WINDOW = 0x08000000
CALL_WALL = 170


def _run(cmd, env=None, wall=CALL_WALL):
    t0 = time.monotonic()
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=wall, creationflags=NO_WINDOW,
                       env=env)
    return {"rc": p.returncode, "wall_s": round(time.monotonic() - t0, 1),
            "stdout_tail": (p.stdout or "")[-1200:], "stderr_tail": (p.stderr or "")[-800:]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", default="clean")
    ap.add_argument("--tag", default="w2-run")
    ap.add_argument("--attempts", type=int, default=5)
    ap.add_argument("--evidence-root", default=os.path.join(ROOT, "test_reports", "r17", "tree"))
    args = ap.parse_args()
    ev_root = args.evidence_root
    tree_out = os.path.join(ROOT, "test_reports", "r17", "tree", args.tag + "-tree")
    ev_build = os.path.join(ev_root, "f40_" + args.tag + "-tree")
    ev_probe = os.path.join(ev_root, "f40_" + args.tag + "-sample")

    attempts = max(1, int(args.attempts))
    env = dict(os.environ)
    env.setdefault("F34_KERNEL_BACKEND", "prokaryon")
    env.setdefault("F34_KERNEL_BASE", "http://127.0.0.1:23342")
    env.setdefault("F34_KERNEL_DB", os.path.join(
        ROOT, "test_reports", "r17", "arms", args.arm, "kernel-data", "truth_eureka.db"))
    env.setdefault("R155F_AGENTS_DB", os.path.join(
        ROOT, "test_reports", "r17", "arms", args.arm, "userData", "Data", "agents.db"))
    env.setdefault("R9_CDP_PORT", "9403")
    env.setdefault("R9_VITE_PORT", "5243")

    out = {"tag": args.tag, "attempts": []}
    tree_res, b = {}, {}
    for ai in range(1, attempts + 1):
        sub = "%s-a%d" % (args.tag, ai)
        t_out = os.path.join(ROOT, "test_reports", "r17", "tree", sub + "-tree")
        e_out = os.path.join(ev_root, "f40_" + sub + "-tree")
        build_cmd = [sys.executable, ADAPTER, "--script", BUILD,
                     "--script-arg", "--arm", "--script-arg", args.arm,
                     "--script-arg", "--case-id", "--script-arg", sub + "-tree",
                     "--script-arg", "--out-dir", "--script-arg", t_out,
                     "--case-timeout-s", "115", "--whole-timeout-s", "120",
                     "--step-timeout-s", "30", "--stall-s", "30",
                     "--evidence-dir", e_out,
                     "--json-out", os.path.join(e_out, "summary.json")]
        b = _run(build_cmd, env)
        tree_res = {}
        try:
            tree_res = json.load(open(os.path.join(t_out, "tree_result.json"), encoding="utf-8"))
        except (OSError, ValueError):
            pass
        out["attempts"].append({"attempt": ai, "case": sub,
                                "verdict": tree_res.get("verdict"),
                                "reason": tree_res.get("reason"),
                                "wall_s": b.get("wall_s")})
        print("ATTEMPT", ai, tree_res.get("verdict"), tree_res.get("reason"))
        if b.get("rc") == 0 and tree_res.get("verdict") == "PASS":
            break
        time.sleep(4.0)
    out["build"] = b
    out["tree"] = {k: tree_res.get(k) for k in
                   ("verdict", "reason", "root_session_id", "root_kernel_id", "layout",
                    "rounds", "selfcheck")}
    if b.get("rc") != 0 or tree_res.get("verdict") != "PASS":
        sm = os.path.join(ev_root, args.tag + "-chain.json")
        with open(sm, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
        print(json.dumps(out, ensure_ascii=True, indent=1)[:4000])
        return 2

    root_sid = tree_res.get("root_session_id") or ""
    out["root_session_id"] = root_sid
    probe_cmd = [sys.executable, ADAPTER, "--script", PROBE,
                 "--script-arg", "--terminal-channel", "--script-arg", "off",
                 "--script-arg", "--facts-store", "--script-arg", "off",
                 "--script-arg", "--skip-terminal-probe", "--script-arg", "off",
                 "--script-arg", "--stable-nodes", "--script-arg", "off",
                 "--script-arg", "--mirror-wake", "--script-arg", "on",
                 "--script-arg", "--tier", "--script-arg", "single",
                 "--script-arg", "--samples", "--script-arg", "1",
                 "--script-arg", "--out-subdir", "--script-arg", args.tag + "-sample",
                 "--script-arg", "--root-mode", "--script-arg", "existing",
                 "--script-arg", "--root-session-id", "--script-arg", root_sid,
                 "--script-arg", "--cluster-fullscreen", "--script-arg", "on",
                 "--script-arg", "--observer", "--script-arg", "off",
                 "--case-timeout-s", "118", "--whole-timeout-s", "120",
                 "--step-timeout-s", "30", "--stall-s", "30",
                 "--evidence-dir", ev_probe,
                 "--json-out", os.path.join(ev_probe, "summary.json")]
    p = _run(probe_cmd, env)
    out["probe"] = p
    tl_path = os.path.join(ROOT, "test_reports", "r17", "out", args.tag + "-sample", "timeline.json")
    tl = {}
    try:
        tl = json.load(open(tl_path, encoding="utf-8"))
    except (OSError, ValueError):
        pass
    s = (tl.get("samples") or [{}])[0] if isinstance(tl, dict) else {}
    inputs = ((s.get("r13_metrics") or {}).get("inputs") or {})
    out["sample"] = {
        "timeline": tl_path,
        "value": tl.get("value") if isinstance(tl, dict) else None,
        "reason": tl.get("reason") if isinstance(tl, dict) else None,
        "gate": tl.get("representative_tree_gate") if isinstance(tl, dict) else None,
        "node_count_pre": tl.get("node_count_pre") if isinstance(tl, dict) else None,
        "label_count_pre": tl.get("label_count_pre") if isinstance(tl, dict) else None,
        "status": s.get("status"), "reason_sample": s.get("reason"),
        "child_kernel": s.get("child_kernel"), "child_cherry": s.get("child_cherry"),
        "dom_hits": s.get("dom_hits"),
        "t_commit": inputs.get("t_commit"), "t_ui": inputs.get("t_ui"),
        "metrics": ((s.get("r13_metrics") or {}).get("metrics") or {}),
        "instr": s.get("instr"),
    }
    summ_path = os.path.join(ev_root, args.tag + "-chain.json")
    with open(summ_path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"tag": args.tag, "tree": out["tree"]["layout"], "sample_status":
                      out["sample"]["status"], "sample_reason": out["sample"]["reason_sample"],
                      "t_ui": out["sample"]["t_ui"], "out": summ_path}, ensure_ascii=True))
    ok = (out["sample"]["status"] not in (None, "UNDECIDABLE", "TIMEOUT", "BLOCKED")
          and out["sample"]["t_ui"] is not None)
    return 0 if ok else 3


if __name__ == "__main__":
    raise SystemExit(main())
