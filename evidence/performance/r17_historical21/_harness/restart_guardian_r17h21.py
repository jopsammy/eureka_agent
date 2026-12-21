# -*- coding: utf-8 -*-
"""R17-HISTORICAL-21 P0 helper: restart the ISOLATED offset-77 kernel guardian with a
180s AEP lease window (ONE stack; shared kernel/bridge never touched).

Why the guardian (not just the kernel): kernel_guardian spawns AND respawns the kernel.
Its spawn env is derived from its own env (kernel_guardian.py:3088,3095-3096) and only
INSTANCE_ENV_KEYS are stripped, so `--env EUREKA_LEASE_TTL_MS=180000` is inherited by the
kernel and by every future respawn. Writing only the kernel's env would be lost on the next
guardian respawn (observed: 15:52 / 16:03 respawns lost the window).

Evidence: test_reports/r17_historical21/p0/guardian_restart.json (no key printed).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
MODULES = os.path.join(ROOT, "modules")
PORT = 23349
DATA = os.path.join(ROOT, "test_reports", "r17", "arms", "clean", "kernel-data-77")
LOGDIR = os.path.join(DATA, "logs")
OUT_DIR = os.path.join(ROOT, "test_reports", "r17_historical21", "p0")
OUT = os.path.join(OUT_DIR, "guardian_restart.json")

CONTRACT = os.path.join(MODULES, "模块i_EurekaProkaryon", "contracts", "provider_contract.json")
MODEL_REF = "Cherry-deepseek/deepseek-v4-flash"
TRUTH_DB = os.path.join(DATA, "truth_eureka.db")

WINDOW = {
    "EUREKA_LEASE_TTL_MS": "180000",
    "EUREKA_TASK_MAX_DEPTH": "3",
    "EUREKA_MAX_TOOL_ROUNDS": "12",
    "EUREKA_MAX_MODEL_CALLS": "16",
}

DETACHED = 0x00000008
NEW_GROUP = 0x00000200
NO_WINDOW = 0x08000000


def _env():
    """Full kernel env: start_dev provider/env builder + the lease window.

    The guardian derives the kernel spawn env from its own env (kernel_guardian.py:3088),
    so the provider credential MUST be present here; otherwise the kernel answers
    `session.terminal.reason=failed error_code=model_credential_missing`.
    """
    sys.path.insert(0, ROOT)
    import start_dev as sd

    provider = sd.read_provider_config()
    env = sd.build_prokaryon_kernel_env(
        os.environ.copy(), PORT, TRUTH_DB, provider,
        sd.PROKARYON_DEFAULT_CONTRACT, sd.PROKARYON_DEFAULT_MODEL_REF)
    env.update(WINDOW)
    env["EUREKA_AEP_SETTINGS_PATH"] = os.path.join(DATA, "settings.json")
    env["EUREKA_PROKARYON_LOG_DIR"] = LOGDIR
    env["EUREKA_PROKARYON_SIDECAR"] = os.path.join(LOGDIR, "kernel_r17h21.json")
    env["EUREKA_INSTANCE_TAG"] = "dev-77"
    env["EUREKA_SPECTRUM_OFFSET"] = "77"
    env["R17_OFFSET"] = "77"
    env["R17_KERNEL_DATA"] = DATA
    env["PYTHONPATH"] = os.pathsep.join(
        [ROOT, MODULES, os.path.join(MODULES, "模块0_核适配层")] + [env.get("PYTHONPATH", "")]).strip(os.pathsep)
    return env


def _guardian_cmd():
    cmd = [sys.executable, "-m", "模块0_核适配层.kernel_guardian",
           "--backend", "prokaryon", "--port", str(PORT),
           "--truth-db", TRUTH_DB, "--provider-contract", CONTRACT,
           "--model-ref", MODEL_REF]
    for k, v in WINDOW.items():
        cmd += ["--env", "%s=%s" % (k, v)]
    return cmd


def main() -> int:
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(LOGDIR, exist_ok=True)
    out_log = os.path.join(LOGDIR, "guardian_r17h21_stdout.log")
    err_log = os.path.join(LOGDIR, "guardian_r17h21_stderr.log")

    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "port": PORT, "window_env": WINDOW,
           "truth_db": TRUTH_DB, "steps": []}
    env = _env()
    rec["provider_present"] = any("API_KEY" in k.upper() and bool(v) for k, v in env.items())

    # 1) exact-PID stop of the CURRENT guard + kernel (its own stop flow; never by name/port kill)
    cmd = _guardian_cmd()[:7] + ["--stop"]
    cp = subprocess.run(cmd, cwd=MODULES, env=env, capture_output=True, text=True,
                        timeout=60, creationflags=NO_WINDOW)
    rec["steps"].append({"action": "stop", "rc": cp.returncode,
                         "stdout": (cp.stdout or "")[-1500:], "stderr": (cp.stderr or "")[-800:]})

    # 2) spawn replacement guardian (detached, no window) carrying the lease window
    fh_out = open(out_log, "ab")
    fh_err = open(err_log, "ab")
    proc = subprocess.Popen(_guardian_cmd(), cwd=MODULES, env=env,
                            stdin=subprocess.DEVNULL, stdout=fh_out, stderr=fh_err,
                            creationflags=DETACHED | NEW_GROUP | NO_WINDOW)
    rec["steps"].append({"action": "spawn", "guardian_pid": proc.pid,
                         "stdout": out_log, "stderr": err_log})

    # 3) bounded health wait (<=90s), read back lease pid/port
    import urllib.request

    def health():
        try:
            with urllib.request.urlopen("http://127.0.0.1:%d/api/health" % PORT, timeout=3) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}

    t0 = time.monotonic()
    last = {}
    while time.monotonic() - t0 < 90:
        last = health()
        if last.get("ok") and last.get("ready"):
            break
        time.sleep(1.0)
    rec["kernel_health"] = last
    rec["ready_after_s"] = round(time.monotonic() - t0, 1)

    lease_path = os.path.join(ROOT, "test_reports", "kernel_standalone_guard.json")
    try:
        with open(lease_path, "r", encoding="utf-8") as fh:
            rec["guard_record"] = json.load(fh)
    except (OSError, ValueError) as exc:
        rec["guard_record"] = {"error": str(exc)[:200]}

    rec["ok"] = bool(last.get("ok") and last.get("ready"))
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"ok": rec["ok"], "guardian_pid": proc.pid,
                      "kernel_pid": last.get("pid"), "ready_after_s": rec["ready_after_s"],
                      "out": OUT}, ensure_ascii=True))
    return 0 if rec["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
