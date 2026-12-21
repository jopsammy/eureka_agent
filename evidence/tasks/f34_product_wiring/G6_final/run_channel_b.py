# -*- coding: utf-8 -*-
"""G6 channel-B runner: two separate F40-adapter invocations (sole entry).

Case e2e   : arms preflight,e2e            (whole wall 120s)
Case guard : arms preflight,guard_restart  (whole wall 120s)

Probe evidence dirs are run-scoped and separate from the adapter case dirs so the
probe's native result.json is not overwritten by the adapter's per-case result.json.
Each adapter invocation is under 120s so the adapter's own >120s approval branch is
not triggered (task budget: per-case <=120s, whole <=300s).
"""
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


def run_case(run, case_id, arms):
    probe_ev = os.path.join(run, case_id)
    adapter_ev = os.path.join(run, "adapter_" + case_id)
    argv = [sys.executable, ADAPTER]
    argv += group(["--live", "--offset", "302", "--arms", arms,
                   "--window-ms", "8000", "--case-wall", "110", "--evidence-dir", probe_ev])
    argv += ["--case-id", case_id, "--evidence-dir", adapter_ev,
             "--mdlt-gate", "hard", "--manifest", MANIFEST,
             "--case-timeout-s", "120", "--whole-timeout-s", "120",
             "--step-timeout-s", "30", "--stall-s", "30", "--no-window"]
    print("\n===== CASE %s (arms=%s) =====" % (case_id, arms))
    print("PROBE_EVIDENCE=" + probe_ev)
    print("ADAPTER_ARGV=" + repr(argv))
    sys.stdout.flush()
    p = subprocess.run(argv, cwd=BASE, env=ENV)
    print("ADAPTER_RC=%d" % p.returncode)
    summ = os.path.join(adapter_ev, "summary.json")
    if os.path.isfile(summ):
        print("SUMMARY=" + summ)
        try:
            print(open(summ, "r", encoding="utf-8").read())
        except Exception as exc:  # noqa: BLE001
            print("summary read error: %r" % exc)
    return p.returncode


def main():
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    run = os.path.join(BASE, "test_reports", "f34_product_wiring", "G6_final", "runs", "g6_" + ts)
    os.makedirs(run, exist_ok=True)
    print("RUN_DIR=" + run)
    sys.stdout.flush()
    rc1 = run_case(run, "e2e", "preflight,e2e")
    rc2 = run_case(run, "guard", "preflight,guard_restart")
    print("\nCOMBINED_RC=%s" % ([rc1, rc2],))
    return 0 if (rc1 == 0 and rc2 == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
