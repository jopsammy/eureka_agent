#!/usr/bin/env python3
"""test_graceful_and_failure.py — 三件事的可复算证明：

  A. graceful 默认关闭：默认参数运行不调用 graceful_stop；仅 --graceful 调用。
     （in-process 单测：monkeypatch graceful_stop / compute_candidates / kill_pid / _pid_alive，
       无任何真实 OS 杀、无真实 start_dev 调用）
  B1. 杀失败可见性：对“不存在的 PID”走真实 kill_pid 路径，断言 taskkill_rc!=0 且 stderr 被记录（非静默）。
  B2. 结果可见性：把 kill 桩成失败时，report 必含 kill_failures，且残留项附 last_kill（why-not-killed 可见）。

退出码：0=全通过；2=失败。
"""
import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import psutil  # type: ignore

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
KILL = os.path.join(ROOT, "kill_eureka_dev.py")
PY = sys.executable

results = {"assertions": [], "artifacts": {}}
_seq = {"n": 0}


def record_assert(name, ok, detail=""):
    results["assertions"].append({"name": name, "pass": bool(ok), "detail": detail})
    print(("[PASS] " if ok else "[FAIL] ") + name + ((" :: " + str(detail)) if detail else ""))


def load_ked():
    _seq["n"] += 1
    spec = importlib.util.spec_from_file_location("ked_probe_%d" % _seq["n"], KILL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_main(ked, argv):
    old = sys.argv
    buf = io.StringIO()
    try:
        sys.argv = argv
        with contextlib.redirect_stdout(buf):
            rc = ked.main()
    finally:
        sys.argv = old
    out = buf.getvalue()
    try:
        parsed = json.loads(out)
    except Exception:
        parsed = {}
    return rc, out, parsed


def part_A_graceful_gate():
    ked = load_ked()
    calls = {"g": 0}
    ked.graceful_stop = lambda: calls.__setitem__("g", calls["g"] + 1)
    ked._pid_alive = lambda pid: False

    def mk_compute():
        st = {"n": 0}

        def fc(ports, self_pids, sandbox_token=None):
            st["n"] += 1
            if st["n"] <= 1:
                return ([{"pid": 999999, "ppid": 0, "name": "python.exe", "ports": None,
                          "reason": "eureka", "cmd": "stub"}], {},
                        {999999: {"pid": 999999, "ppid": 0, "name": "python.exe", "exe": "", "cmd": "stub"}})
            return ([], {}, {})
        return fc

    ked.compute_candidates = mk_compute()
    ked.kill_pid = lambda pid: {"pid": pid, "taskkill_rc": 0, "taskkill_stderr": "", "fallback": None, "success": True}

    calls["g"] = 0
    rc, _out, rep = run_main(ked, ["kill_eureka_dev.py", "--json"])
    default_calls = calls["g"]
    default_graceful_flag = rep.get("graceful")

    calls["g"] = 0
    ked.compute_candidates = mk_compute()
    rc2, _out2, rep2 = run_main(ked, ["kill_eureka_dev.py", "--json", "--graceful"])
    optin_calls = calls["g"]
    optin_graceful_flag = rep2.get("graceful")

    record_assert("default_graceful_not_called", default_calls == 0, "calls=%d" % default_calls)
    record_assert("default_report_graceful_false", default_graceful_flag is False, "flag=%s" % default_graceful_flag)
    record_assert("optin_graceful_called", optin_calls >= 1, "calls=%d" % optin_calls)
    record_assert("optin_report_graceful_true", optin_graceful_flag is True, "flag=%s" % optin_graceful_flag)
    results["artifacts"]["partA"] = {"default_calls": default_calls, "optin_calls": optin_calls,
                                     "default_flag": default_graceful_flag, "optin_flag": optin_graceful_flag}


def part_B1_kill_failure_visible():
    ked = load_ked()
    existing = set(psutil.pids())
    ghost = 4190000
    while ghost in existing and ghost > 8:
        ghost -= 1
    res = ked.kill_pid(ghost)
    rc = res.get("taskkill_rc")
    err = res.get("taskkill_stderr") or ""
    record_assert("kill_pid_records_nonzero_rc", rc is not None and rc != 0, "rc=%s" % rc)
    record_assert("kill_pid_records_stderr", bool(err.strip()), "stderr=%r" % err[:120])
    results["artifacts"]["partB1"] = {"ghost_pid": ghost, "res": res}


def part_B2_report_visibility():
    ked = load_ked()
    ked._pid_alive = lambda pid: False
    fake = {"pid": 999998, "ppid": 0, "name": "python.exe", "exe": "", "cmd": "stub"}

    def fc(ports, self_pids, sandbox_token=None):
        return ([{"pid": 999998, "ppid": 0, "name": "python.exe", "ports": None,
                  "reason": "eureka", "cmd": "stub"}], {}, {999998: dict(fake)})

    ked.compute_candidates = fc
    ked.kill_pid = lambda pid: {"pid": pid, "taskkill_rc": 5, "taskkill_stderr": "stub-denied",
                                "fallback": "psutil_failed:TestStub", "success": False}
    ked.graceful_stop = lambda: None

    rc, _out, rep = run_main(ked, ["kill_eureka_dev.py", "--json", "--max-rounds", "2"])
    kf = rep.get("kill_failures") or []
    rem = rep.get("remaining_procs") or []
    record_assert("report_ok_false_when_residual", rep.get("ok") is False, "ok=%s" % rep.get("ok"))
    record_assert("report_has_kill_failures", any(f.get("pid") == 999998 for f in kf), "kill_failures=%s" % kf)
    record_assert("residual_has_last_kill",
                  bool(rem) and rem[0].get("pid") == 999998 and "last_kill" in rem[0],
                  "remaining[0]=%s" % (rem[0] if rem else None))
    record_assert("residual_last_kill_has_rc",
                  bool(rem) and rem[0].get("last_kill", {}).get("taskkill_rc") == 5,
                  "last_kill=%s" % (rem[0].get("last_kill") if rem else None))
    results["artifacts"]["partB2"] = {"report": rep}


def main():
    try:
        part_A_graceful_gate()
        part_B1_kill_failure_visible()
        part_B2_report_visibility()
    finally:
        try:
            with open(os.path.join(HERE, "graceful_failure_result.json"), "w", encoding="utf-8") as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
        all_pass = bool(results["assertions"]) and all(a["pass"] for a in results["assertions"])
        print("\nGRACEFUL_FAILURE_ALL_PASS=%s" % all_pass)
        sys.exit(0 if all_pass else 2)


if __name__ == "__main__":
    main()
