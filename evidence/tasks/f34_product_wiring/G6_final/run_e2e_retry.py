# -*- coding: utf-8 -*-
"""One-shot e2e retry (single allowed retry) through the F40 adapter."""
import datetime
import os
import subprocess
import sys

BASE = r"D:\eureka_agent"
ADAPTER = os.path.join(BASE, "test_reports", "_harness", "test_entry_adapter.py")
PROBE = os.path.join(BASE, "test_reports", "f34_product_wiring", "probe", "f34_hang_guard_live_probe.py")
MANIFEST = os.path.join(BASE, ".opencode", "skills", "mdlt-machinery", "references", "manifests", "f34_hang_guard_live.md")

ENV = dict(os.environ)
ENV.update({
    "EUREKA_SPECTRUM_OFFSET": "302",
    "EUREKA_ISOLATION": "full",
    "EUREKA_F34_WINDOW_MS": "8000",
    "EUREKA_F34_TICK_MS": "1000",
})


def group(args):
    out = ["--script", PROBE]
    for a in args:
        out += ["--script-arg", a]
    return out


def main():
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    run = os.path.join(BASE, "test_reports", "f34_product_wiring", "G6_final", "runs", "g6_e2e_retry_" + ts)
    os.makedirs(run, exist_ok=True)
    probe_ev = os.path.join(run, "e2e")
    argv = [sys.executable, ADAPTER]
    argv += group(["--live", "--offset", "302", "--arms", "preflight,e2e",
                   "--window-ms", "8000", "--case-wall", "110", "--evidence-dir", probe_ev])
    argv += ["--case-id", "e2e", "--evidence-dir", os.path.join(run, "adapter_e2e"),
             "--mdlt-gate", "hard", "--manifest", MANIFEST,
             "--case-timeout-s", "120", "--whole-timeout-s", "120",
             "--step-timeout-s", "30", "--stall-s", "30", "--no-window"]
    print("RUN_DIR=" + run)
    sys.stdout.flush()
    p = subprocess.run(argv, cwd=BASE, env=ENV)
    print("ADAPTER_RC=%d" % p.returncode)
    print("PROBE_RESULT=" + os.path.join(probe_ev, "result.json"))
    return p.returncode


if __name__ == "__main__":
    sys.exit(main())
