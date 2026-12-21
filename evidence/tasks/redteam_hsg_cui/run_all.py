# -*- coding: utf-8 -*-
"""Run the whole red-team suite sequentially with per-script deadlines.

Each child enforces its own internal deadline; this runner adds an outer timeout as
a second layer and records a SHA256 snapshot manifest so findings are reproducible
even though the implementation may be edited in parallel.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUTER_TIMEOUT = 115

FILES = [
    "modules/模块0_核适配层/u0_aux_guardian.py",
    "modules/模块0_核适配层/u0_cui_standalone.py",
    "modules/模块0_核适配层/u0_hsg_standalone.py",
    "modules/模块0_核适配层/u0_parent_watchdog.py",
    "modules/模块0_核适配层/u0_cui_producer.py",
    "modules/模块14_崔判官系统/cui/producer.py",
    "modules/模块14_崔判官系统/cui/f1/concurrency/b4/process_learner.py",
    "modules/模块14_崔判官系统/cui/f1/concurrency/b4/learner_process.py",
    "start_dev.py",
    "cherry-studio-v1.9/src/main/services/EurekaAuxServices.ts",
    "cherry-studio-v1.9/scripts/before-pack.js",
    "modules/模块13_Homura-s-gun锚点契约/ui/serve.py",
]

SCRIPTS = [
    "repro_1_learner_orphan.py",
    "repro_1b_mp_child_survival.py",
    "repro_1b_learner_real.py",
    "repro_3_pid_reuse.py",
    "repro_4_kernel_spoof.py",
    "repro_5_lease_stale.py",
    "repro_6_double_launch.py",
    "repro_8_job_fallback.py",
    "repro_job_semantics.py",
    "static_audit.py",
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main() -> int:
    manifest = {"audited_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                "files": {}}
    for rel in FILES:
        abs_path = os.path.join(ROOT, rel.replace("/", os.sep))
        manifest["files"][rel] = sha256(abs_path) if os.path.exists(abs_path) else "MISSING"
    with open(os.path.join(HERE, "snapshot_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONPATH"] = os.path.join(ROOT, "modules")

    results = {}
    for name in SCRIPTS:
        script = os.path.join(HERE, name)
        started = time.time()
        rec = {"script": name}
        try:
            proc = subprocess.run([sys.executable, script], cwd=ROOT, env=env,
                                  capture_output=True, timeout=OUTER_TIMEOUT)
            out = (proc.stdout or b"").decode("utf-8", "replace")
            err = (proc.stderr or b"").decode("utf-8", "replace")
            rec["rc"] = proc.returncode
            rec["elapsed_s"] = round(time.time() - started, 2)
            rec["stdout_tail"] = out[-3000:]
            rec["stderr_tail"] = err[-2000:]
            result_lines = [ln[7:] for ln in out.splitlines() if ln.startswith("RESULT ")]
            rec["results"] = []
            for line in result_lines:
                try:
                    rec["results"].append(json.loads(line))
                except ValueError:
                    pass
            if name == "static_audit.py":
                try:
                    rec["static_json"] = json.loads(out)
                except ValueError:
                    pass
            print("== %s rc=%s %.1fs ==" % (name, proc.returncode,
                                            rec["elapsed_s"]), flush=True)
            for item in rec["results"]:
                print("   ", item.get("case"), item.get("verdict"), flush=True)
        except subprocess.TimeoutExpired:
            rec["rc"] = "OUTER_TIMEOUT"
            rec["elapsed_s"] = round(time.time() - started, 2)
            print("== %s OUTER_TIMEOUT ==" % name, flush=True)
        results[name] = rec

    with open(os.path.join(HERE, "combined_results.json"), "w", encoding="utf-8") as fh:
        json.dump({"manifest": manifest, "results": results}, fh,
                  ensure_ascii=False, indent=2)
    print("wrote combined_results.json", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
