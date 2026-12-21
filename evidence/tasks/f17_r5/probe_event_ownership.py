# -*- coding: utf-8 -*-
"""F17 R5 B1 探针 4：桥 8777 /api/event 监听 + 会话分别经 8770（共享）/8777（自管）创建——归属判定。"""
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
SIDECAR = Path(os.environ.get("TEMP", r"C:\Users\jopsa\AppData\Local\Temp")) / "f17_r5_probe4_sidecar.json"

frames = []
stop = False


def reader():
    try:
        r = requests.get(f"{BASE}/api/event", stream=True, timeout=(8, 60))
        print("[probe4] SSE", r.status_code, flush=True)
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
                except Exception:
                    continue
                props = obj.get("properties") or {}
                sess = props.get("sessionID") or (props.get("info") or {}).get("id") or (obj.get("data") or {}).get("sessionID")
                frames.append((time.strftime("%H:%M:%S"), obj.get("type"), sess))
    except Exception as e:
        print("[probe4] reader err:", e, flush=True)


def main():
    env = dict(os.environ)
    env["PYTHONPATH"] = r"d:\eureka_agent\modules;d:\eureka_agent"
    env["EUREKA_BRIDGE_PORT"] = str(PORT)
    env["EUREKA_BRIDGE_SIDECAR_PATH"] = str(SIDECAR)
    logf = open(HERE / "probe4_bridge.log", "ab")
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
        threading.Thread(target=reader, daemon=True).start()
        time.sleep(3)
        # A: 经共享桥 8770 创建
        ra = requests.post("http://127.0.0.1:8770/api/session", json={"agent": "eureka"}, timeout=15)
        sid_a = (ra.json().get("data") or {}).get("id")
        print("[probe4] A(shared8770) sid:", sid_a, flush=True)
        time.sleep(2)
        # B: 经自管桥 8777 创建
        rb = requests.post(f"{BASE}/api/session", json={"agent": "eureka"}, timeout=15)
        sid_b = (rb.json().get("data") or {}).get("id")
        print("[probe4] B(self8777) sid:", sid_b, flush=True)
        time.sleep(2)
        # 两个会话各发一个 prompt（经各自桥）
        if sid_a:
            requests.post(f"http://127.0.0.1:8770/api/session/{sid_a}/prompt",
                          json={"prompt": {"text": "Reply with exactly: pa"}}, timeout=20)
        if sid_b:
            requests.post(f"{BASE}/api/session/{sid_b}/prompt",
                          json={"prompt": {"text": "Reply with exactly: pb"}}, timeout=20)
        time.sleep(16)
        stop = True
        time.sleep(1)
        fa = [f for f in frames if f[2] == sid_a]
        fb = [f for f in frames if f[2] == sid_b]
        print("[probe4] total frames:", len(frames), "| A frames:", len(fa), "| B frames:", len(fb), flush=True)
        print("[probe4] sample all:", frames[:20], flush=True)
        print("[probe4] A:", fa[:10], flush=True)
        print("[probe4] B:", fb[:10], flush=True)
        return 0
    finally:
        try:
            out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
            owners = {l.split()[4] for l in out.splitlines() if len(l.split()) >= 5 and f":{PORT}" in l.split()[1] and l.split()[3] == "LISTENING"}
            for pid in owners:
                subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)
        except Exception:
            pass
        proc.terminate()


if __name__ == "__main__":
    sys.exit(main())
