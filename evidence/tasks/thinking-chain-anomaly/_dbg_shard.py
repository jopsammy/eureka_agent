#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bounded diagnostic: reproduce aep.shard_worker launch exactly as Pool does.

Starts a real inline WriteGateway (like server.build_runtime does), then spawns
`python -m aep.shard_worker` with the same worker env, captures the FIRST stdout
line and stderr tail, kills by PID tree. No API key printed. Temp DB under
test_reports/thinking-chain-anomaly.
"""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time

ROOT = r"D:\eureka_agent"
MODULE_DIR = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "modules"))

# reuse probe env constructor (reads key from opencode.json, never prints it)
sys.path.insert(0, os.path.join(ROOT, "test_reports", "perf_resp_20261130", "iso"))
from iso_probe import build_env, read_api_key  # noqa: E402

DB = os.path.join(ROOT, "test_reports", "thinking-chain-anomaly", "_dbg_shard.db")
NO_WINDOW = 0x08000000 if os.name == "nt" else 0

from modules.模块i_EurekaProkaryon.event import WriteGateway  # noqa: E402

def main():
    api_key, _ = read_api_key()
    env = build_env("on_default", 23351, DB, api_key)
    gw = WriteGateway(DB, token="tok-dbg", lease_ttl_ms=30000)
    gw.start()
    try:
        env["EUREKA_GATEWAY_WRITE_URL"] = gw.write_url
        env["EUREKA_PROKARYON_WRITE_TOKEN"] = "tok-dbg"
        env["EUREKA_AEP_CONTROL"] = "0"
        env["EUREKA_SHARD_CONTROL"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        cmd = [sys.executable, "-m", "aep.shard_worker",
               "--shard-id", "shard-dbg", "--host", "127.0.0.1", "--port", "0"]
        proc = subprocess.Popen(cmd, cwd=MODULE_DIR, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, encoding="utf-8", errors="replace",
                                creationflags=NO_WINDOW)
        err_lines = []
        def _drain():
            for ln in proc.stderr:
                err_lines.append(ln)
        th = threading.Thread(target=_drain, daemon=True)
        th.start()

        first = None
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                break
            # readline blocks; use a reader thread to bound
            break
        # bounded readline via thread
        q = {}
        def _rd():
            try:
                q["line"] = proc.stdout.readline()
            except Exception as e:
                q["line"] = "ERR:" + repr(e)
        rt = threading.Thread(target=_rd, daemon=True)
        rt.start()
        rt.join(timeout=30)
        first = q.get("line")
        rc = proc.poll()
        # give stderr a moment
        end = time.monotonic() + 3
        while time.monotonic() < end and len(err_lines) < 60:
            time.sleep(0.05)
        out = {
            "worker_cmd": cmd,
            "gateway_write_url": gw.write_url,
            "first_stdout_line": (first or "").rstrip("\r\n"),
            "rc_after_first_line": rc,
            "stderr_line_count": len(err_lines),
            "stderr_tail": "".join(err_lines[-40:]),
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
    finally:
        try:
            proc.kill()
        except Exception:
            pass
        try:
            proc.wait(timeout=5)
        except Exception:
            pass
        try:
            gw.stop()
        except Exception:
            pass

if __name__ == "__main__":
    main()
