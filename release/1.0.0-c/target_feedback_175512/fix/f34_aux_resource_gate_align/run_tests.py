# -*- coding: utf-8 -*-
import json
import os
import subprocess
import sys
import time

outdir = os.path.dirname(os.path.abspath(__file__))
cmds = [
    ["modules/模块0_核适配层/test_f34_hang_guard_logic.py", "-q"],
    ["modules/模块0_核适配层/test_f34_hang_guard_integration.py", "-q"],
    ["tests/test_f34_eureka_guard_standalone.py", "-q"],
    ["modules/模块0_核适配层/test_u0_aux_guardian.py", "-q"],
    ["modules/模块0_核适配层/test_u0_aux_guardian_no_kill.py", "-q"],
    ["modules/模块0_核适配层/test_hsg_cui_guardian_integration.py", "-q"],
    ["modules/模块0_核适配层/test_f34_guard_resilience.py", "-q"],
    ["modules/模块0_核适配层/test_f34_eureka_guard.py", "-q"],
]
results = []
for idx, args in enumerate(cmds, 1):
    cmd = [sys.executable, "-m", "pytest"] + args
    t0 = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
    elapsed = round(time.time() - t0, 2)
    log = os.path.join(
        outdir,
        "test_%02d_%s.log" % (idx, os.path.basename(args[0]).replace(".py", "")),
    )
    with open(log, "w", encoding="utf-8") as fh:
        fh.write("$ " + " ".join(cmd) + "\n\n")
        fh.write(proc.stdout)
        if proc.stderr:
            fh.write("\n--- STDERR ---\n" + proc.stderr)
    lines = [l for l in (proc.stdout + "\n" + proc.stderr).splitlines() if l.strip()]
    summary_line = lines[-1] if lines else ""
    results.append(
        {
            "command": "python -m pytest " + " ".join(args),
            "rc": proc.returncode,
            "elapsed_s": elapsed,
            "summary": summary_line,
            "log": log.replace("\\", "/"),
        }
    )
    print(json.dumps(results[-1], ensure_ascii=False))
with open(os.path.join(outdir, "summary.json"), "w", encoding="utf-8") as fh:
    json.dump(
        {
            "fixId": "module0-f34-guard-and-aux-guardian-resource-gate-align",
            "date": "2026-12-19",
            "policy": {
                "hardFloorMb": 3072,
                "warnOnlyMb": 6144,
                "rssLimitMb": 1024,
            },
            "results": results,
        },
        fh,
        ensure_ascii=False,
        indent=2,
    )
