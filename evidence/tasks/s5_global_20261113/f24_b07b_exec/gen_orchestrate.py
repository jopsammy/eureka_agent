# -*- coding: utf-8 -*-
"""f24 B-07b exec leaf: shard orchestrator. ALL official execution goes through the
single test entry adapter (test_reports/_harness/test_entry_adapter.py).

Usage: gen_orchestrate.py <read|src|test|recalc>
Each shard must finish well inside the 5-minute single-round limit; per-case walls are
enforced by the adapter (case<=120s / whole<=120s / step 30s / stall 30s / rss 1024MB).
"""
import json
import os
import re
import subprocess
import sys
import time

ROOT = r"d:\eureka_agent"
EXEC_ROOT = os.path.join(ROOT, "test_reports", "s5_global_20261113", "f24_b07b_exec")
ADAPTER = os.path.join(ROOT, "test_reports", "_harness", "test_entry_adapter.py")
NO_WINDOW = 0x08000000
SHARD_DEADLINE_S = 290.0

READ_ITEMS = ["D-B6-B", "OB-3", "OB-6", "OB-7", "OB-11", "OB-20", "D-T9C-2",
              "OB-25", "OB-26", "OB-28", "T17-2", "T17-3", "T17-4", "case47"]
SRC_ITEMS = ["OB-31", "OB-32", "OB-33"]
RECALC_ITEMS = ["case20", "case22", "case23", "case35"]

# S-test: (id, script, args)
TEST_ITEMS = [
    ("CS-05", "modules/模块6_人机信号网关/test_u6.py", []),
    ("CS-07", "modules/模块0_核适配层/test_u0_governance_submission.py", []),
    ("CS-08", "modules/模块3_控制面闸门/test_madoka_orchestrator.py", []),
    ("CS-09", "modules/模块2_状态投影引擎/test_u2_b2.py", []),
    ("CS-11", "modules/模块3_控制面闸门/test_geass_agent_config.py", []),
    ("CS-14", None, ["module", "--dir", "modules/模块9_IDE监视宿主", "run",
                     "src/host/__tests__/stress/concurrency.6a4.test.ts"]),
    ("CS-15", "modules/模块0_核适配层/test_u0_timing.py", []),
    ("CS-16", "modules/模块0_核适配层/test_u0_governance_submission.py", []),
    ("CS-17", "tests/contract/blackbox/test_blackbox_contract.py", []),
    ("CS-18", "tests/contract/ide_panel/test_host_protocol_contract.py", []),
]


def adapter_run(case_id, script, script_args, shard):
    ev_root = os.path.join(EXEC_ROOT, "f40_" + shard)
    ev = os.path.join(ev_root, case_id)
    cmd = [sys.executable, ADAPTER,
           "--script", script]
    for a in script_args:
        cmd += ["--script-arg", a]
    cmd += ["--case-id", case_id,
            "--case-timeout-s", "120", "--whole-timeout-s", "120",
            "--step-timeout-s", "30", "--stall-s", "30",
            "--rss-limit-mb", "1024", "--avail-floor-mb", "6144",
            "--no-window", "--parallel", "1",
            "--evidence-dir", ev_root,
            "--json-out", os.path.join(ev, "summary.json")]
    t0 = time.monotonic()
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                       creationflags=NO_WINDOW, timeout=180)
    wall = round(time.monotonic() - t0, 3)
    return p.returncode, p.stdout, p.stderr, wall, ev


def parse_payload(stdout):
    for tag in ("CHECK_RESULT ", "RECALC_RESULT ", "PYTEST_SUMMARY "):
        m = re.search(tag + r"(\{.*\})", stdout)
        if m:
            try:
                return tag.strip(), json.loads(m.group(1))
            except Exception:
                pass
    return None, None


def run_shard(shard):
    t_start = time.monotonic()
    results = []
    if shard == "read":
        plan = [("gen_check_read.py", i, [i], "S-read") for i in READ_ITEMS]
    elif shard == "src":
        plan = [("gen_check_src.py", i, [i], "S-src") for i in SRC_ITEMS]
    elif shard == "recalc":
        plan = [("gen_recalc.py", i, [i], "S-recalc") for i in RECALC_ITEMS]
    elif shard == "test":
        plan = []
        for cid, tgt, extra in TEST_ITEMS:
            if cid == "CS-14":
                plan.append(("f13_run_suite.py(B-07b wrapper via adapter)", cid, extra, "S-test"))
            else:
                plan.append(("gen_run_pytest.py", cid, [tgt], "S-test"))
    else:
        raise SystemExit("unknown shard " + shard)

    for kind, cid, args, subtype in plan:
        if time.monotonic() - t_start > SHARD_DEADLINE_S:
            results.append({"id": cid, "subtype": subtype, "status": "BLOCKED",
                            "reason": "shard_deadline_exceeded", "wall_s": 0.0})
            continue
        if kind.startswith("f13_run_suite"):
            script = os.path.join(ROOT, "test_reports", "f13_run_suite.py")
            sargs = args
        else:
            script = os.path.join(EXEC_ROOT, kind)
            sargs = args
        rc, out, err, wall, ev = adapter_run(cid, script, sargs, shard)
        child_stdout = ""
        try:
            with open(os.path.join(ev, "stdout.log"), "r", encoding="utf-8", errors="replace") as f:
                child_stdout = f.read()
        except OSError:
            pass
        tag, payload = parse_payload(child_stdout)
        if tag is None:
            tag, payload = parse_payload(out)
        rec = {"id": cid, "subtype": subtype, "adapter_rc": rc,
               "adapter_wall_s": wall, "evidence_dir": os.path.relpath(ev, ROOT),
               "payload_tag": tag, "payload": payload,
               "child_stdout_tail": child_stdout[-1200:],
               "stdout_tail": out[-1200:], "stderr_tail": err[-800:]}
        results.append(rec)
        print("CASE %s adapter_rc=%s wall=%.1fs tag=%s" % (cid, rc, wall, tag))
    out_path = os.path.join(EXEC_ROOT, "exec_shard_" + shard + ".json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"shard": shard, "seconds": round(time.monotonic() - t_start, 2),
                   "results": results}, f, ensure_ascii=False, indent=1)
    print("SHARD_DONE %s %.1fs -> %s" % (shard, time.monotonic() - t_start, out_path))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: gen_orchestrate.py <read|src|test|recalc>")
    sys.exit(run_shard(sys.argv[1]))
