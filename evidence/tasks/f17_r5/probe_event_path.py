# -*- coding: utf-8 -*-
"""F17 R5 B1 事件通路探针：桥 8777 → /api/event SSE + 创建会话 + prompt → 帧到达判定。"""
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import requests

HERE = Path(r"d:\eureka_agent\test_reports\f17_r5")
PY = sys.executable
PORT = 8777
BASE = f"http://127.0.0.1:{PORT}"
SIDECAR = Path(os.environ.get("TEMP", r"C:\Users\jopsa\AppData\Local\Temp")) / "f17_r5_probe_sidecar.json"

frames = []
stop = False


def reader():
    try:
        r = requests.get(f"{BASE}/api/event", stream=True, timeout=(8, 40))
        print("[probe] SSE status:", r.status_code, flush=True)
        buf = ""
        for chunk in r.iter_content(chunk_size=None, decode_unicode=False):
            if stop:
                break
            buf += chunk.decode("utf-8", "replace")
            while "\n\n" in buf:
                raw, buf = buf.split("\n\n", 1)
                data = ""
                for line in raw.splitlines():
                    if line.startswith("data:"):
                        data += line[5:].strip()
                if not data:
                    continue
                try:
                    obj = json.loads(data)
                    frames.append((time.strftime("%H:%M:%S"), obj.get("type"), (obj.get("data") or {}).get("sessionID") or obj.get("sessionID")))
                except Exception:
                    frames.append((time.strftime("%H:%M:%S"), "unparsed:" + data[:60], None))
    except Exception as e:
        print("[probe] SSE reader err:", e, flush=True)


def main():
    env = dict(os.environ)
    env["PYTHONPATH"] = r"d:\eureka_agent\modules;d:\eureka_agent"
    env["EUREKA_BRIDGE_PORT"] = str(PORT)
    env["EUREKA_BRIDGE_SIDECAR_PATH"] = str(SIDECAR)
    logf = open(HERE / "probe_bridge.log", "ab")
    proc = subprocess.Popen([PY, "-m", "modules.模块0_核适配层.u0_http_bridge"], cwd=r"d:\eureka_agent",
                            env=env, stdout=logf, stderr=subprocess.STDOUT)
    try:
        for _ in range(30):
            time.sleep(1)
            try:
                if requests.get(f"{BASE}/healthz", timeout=2).status_code == 200:
                    break
            except Exception:
                pass
        else:
            print("[probe] bridge not healthy"); return 2

        t = threading.Thread(target=reader, daemon=True)
        t.start()
        time.sleep(3)
        resp = requests.post(f"{BASE}/api/session", json={"agent": "eureka"}, timeout=15)
        print("[probe] create session:", resp.status_code, resp.text[:200], flush=True)
        sid = None
        try:
            sid = resp.json().get("data", {}).get("id") or resp.json().get("id")
        except Exception:
            pass
        print("[probe] sid:", sid, flush=True)
        time.sleep(3)
        if sid:
            pr = requests.post(f"{BASE}/api/session/{sid}/prompt",
                               json={"prompt": {"text": "Reply with exactly: pong"}}, timeout=20)
            print("[probe] prompt:", pr.status_code, pr.text[:120], flush=True)
        time.sleep(15)
        stop = True
        time.sleep(1)
        print("[probe] frames total:", len(frames), flush=True)
        my = [f for f in frames if f[2] == sid]
        print("[probe] frames for my session:", len(my), flush=True)
        for f in frames[:40]:
            print("   ", f)
        print("   ...")
        for f in my[:30]:
            print("  MY", f)
        return 0
    finally:
        try:
            pids = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
            owners = {l.split()[4] for l in pids.splitlines() if len(l.split()) >= 5 and f":{PORT}" in l.split()[1] and l.split()[3] == "LISTENING"}
            for pid in owners:
                subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)
        except Exception:
            pass
        proc.terminate()


if __name__ == "__main__":
    sys.exit(main())
