# -*- coding: utf-8 -*-
"""R17-CLEAN3 P0 helper: start the ISOLATED offset-77 kernel with `--db` cmdline
(so start_dev's fail-loud identity check accepts it), using start_dev's own
ensure_prokaryon_kernel + provider env builder. No product source change.

Evidence: writes test_reports/r17_clean3/p0/kernel_start.json (no key printed).
"""
from __future__ import annotations

import json
import os
import sys
import time

ROOT = r"D:\eureka_agent"
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "modules"))

PORT = int(os.environ.get("R17_KERNEL_PORT", "23349"))
DATA = os.path.join(ROOT, "test_reports", "r17", "arms", "clean", "kernel-data-77")
DB = os.path.join(DATA, "truth_eureka.db")
LOGDIR = os.path.join(DATA, "logs")
LOG = os.path.join(LOGDIR, "kernel_r155f.log")
SIDECAR = os.path.join(LOGDIR, "kernel_r155f.json")
OUT = os.path.join(ROOT, "test_reports", "r17_clean3", "p0", "kernel_start.json")

WINDOW = {
    "EUREKA_LEASE_TTL_MS": "180000",
    "EUREKA_TASK_MAX_DEPTH": "3",
    "EUREKA_MAX_TOOL_ROUNDS": "12",
    "EUREKA_MAX_MODEL_CALLS": "16",
}


def main() -> int:
    import start_dev as sd

    os.makedirs(LOGDIR, exist_ok=True)
    provider = sd.read_provider_config()
    env = sd.build_prokaryon_kernel_env(
        os.environ.copy(), PORT, DB, provider,
        sd.PROKARYON_DEFAULT_CONTRACT, sd.PROKARYON_DEFAULT_MODEL_REF)
    env.update(WINDOW)
    env["EUREKA_AEP_SETTINGS_PATH"] = os.path.join(DATA, "settings.json")
    env["EUREKA_PROKARYON_LOG_DIR"] = LOGDIR
    env["EUREKA_PROKARYON_SIDECAR"] = SIDECAR
    env["EUREKA_INSTANCE_TAG"] = "dev-77"
    env["EUREKA_SPECTRUM_OFFSET"] = "77"
    env["R17_OFFSET"] = "77"
    env["R17_KERNEL_DATA"] = DATA

    payload = sd.ensure_prokaryon_kernel(
        env, PORT, DB, LOG, SIDECAR, deadline_s=90.0, stall_s=30.0)

    out = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "port": PORT,
        "truth_db": DB,
        "window_env": WINDOW,
        "provider_present": bool(provider and provider.get("api_key")),
        "payload": payload,
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps({k: out[k] for k in ("port", "provider_present")}, ensure_ascii=True))
    print(json.dumps(payload, ensure_ascii=True)[:1200])
    return 0 if payload else 1


if __name__ == "__main__":
    raise SystemExit(main())
