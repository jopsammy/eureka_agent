# -*- coding: utf-8 -*-
"""E-R5-1 L6：追踪桥（8781->4096）复现 + 轨迹采集。"""
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import requests

HERE = Path(r"d:\eureka_agent\test_reports\f17_r5\diag")
PORT = 8781
BASE = f"http://127.0.0.1:{PORT}"
SIDECAR = HERE / "l6_bridge_sidecar.json"
TRACE = HERE / "l6_trace.log"
LOG = HERE / "l6_bridge.log"

frames = []
stop = False


def reader():
    t0 = time.time()
    try:
        r = requests.get(f"{BASE}/api/event", stream=True, timeout=(8, 50))
        buf = ""
        for chunk in r.iter_content(chunk_size=None, decode_unicode=False):
            if stop:
                break
            buf += chunk.decode("utf-8", "replace")
            while "\n\n" in buf:
                raw, buf = buf.split("\n\n", 1)
                data = "".join(l[5:].strip() for l in raw.splitlines() if l.startswith("data:"))
                if not data:
                    continue
                try:
                    obj = json.loads(data)
                    frames.append((round(time.time() - t0, 1), obj.get("type")))
                except Exception:
                    frames.append((round(time.time() - t0, 1), "unparsed"))
    except Exception as e:
        print(f"[L6] client err {type(e).__name__}: {e}", flush=True)


def main():
    for f in (TRACE, LOG):
        try:
            f.unlink()
        except OSError:
            pass
    logf = open(LOG, "wb")
    env = dict(os.environ)
    env["PYTHONPATH"] = r"d:\eureka_agent\modules;d:\eureka_agent"
    env["EUREKA_BRIDGE_PORT"] = str(PORT)
    env["EUREKA_BRIDGE_SIDECAR_PATH"] = str(SIDECAR)
    env["EUREKA_TRACE_FILE"] = str(TRACE)
    proc = subprocess.Popen([sys.executable, str(HERE / "bridge_trace_wrapper.py")],
                            cwd=r"d:\eureka_agent", env=env, stdout=logf, stderr=subprocess.STDOUT)
    try:
        for _ in range(30):
            time.sleep(1)
            try:
                if requests.get(f"{BASE}/healthz", timeout=2).status_code == 200:
                    break
            except Exception:
                pass
        else:
            print("[L6] bridge not healthy"); return 2
        print("[L6] bridge 8781 healthy", flush=True)
        t = threading.Thread(target=reader, daemon=True)
        t.start()
        time.sleep(28)
        global stop
        stop = True
        time.sleep(1)
        print(f"[L6] client frames={len(frames)} first={frames[:6]}", flush=True)
        return 0
    finally:
        try:
            o = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
            owners = {l.split()[4] for l in o.splitlines() if len(l.split()) >= 5 and f":{PORT}" in l.split()[1] and l.split()[3] == "LISTENING"}
            for pid in owners:
                subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)
        except Exception:
            pass
        proc.terminate()
        time.sleep(0.5)


if __name__ == "__main__":
    sys.exit(main())
