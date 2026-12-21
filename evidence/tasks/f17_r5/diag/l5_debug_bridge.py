# -*- coding: utf-8 -*-
"""E-R5-1 L5：DEBUG 级自管桥（8779->4096）观测——读侧 vs 写侧定位。

只读：桥订阅核 /event；客户端连桥观测 40s。核无写入。
产出：diag/l5_bridge_debug.log（桥 DEBUG 日志）+ 控制台结果 + diag/l5_summary.txt
"""
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import requests

HERE = Path(r"d:\eureka_agent\test_reports\f17_r5\diag")
PORT = 8779
BASE = f"http://127.0.0.1:{PORT}"
SIDECAR = HERE / "l5_bridge_sidecar.json"
LOG = HERE / "l5_bridge_debug.log"

frames = []
stop = False


def reader():
    t0 = time.time()
    try:
        r = requests.get(f"{BASE}/api/event", stream=True, timeout=(8, 55))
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
        print(f"[L5] client err {type(e).__name__}: {e}", flush=True)


def main():
    logf = open(LOG, "wb")
    env = dict(os.environ)
    env["PYTHONPATH"] = r"d:\eureka_agent\modules;d:\eureka_agent"
    env["EUREKA_BRIDGE_PORT"] = str(PORT)
    env["EUREKA_BRIDGE_SIDECAR_PATH"] = str(SIDECAR)
    proc = subprocess.Popen([sys.executable, str(HERE / "bridge_debug_wrapper.py")],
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
            print("[L5] bridge not healthy"); return 2
        print("[L5] bridge 8779 healthy", flush=True)
        t = threading.Thread(target=reader, daemon=True)
        t.start()
        time.sleep(40)
        global stop
        stop = True
        time.sleep(1)
        print(f"[L5] client frames={len(frames)} first={frames[:8]}", flush=True)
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
        time.sleep(1)
        # 摘录桥日志中的关键行
        try:
            text = LOG.read_text(encoding="utf-8", errors="replace")
            keys = [l for l in text.splitlines()
                    if any(k in l for k in ("帧#", "GET /api/event", "localhost:4096/event", "SSE", "WARN", "ERROR", "connect_tcp", "receive_response", "断流", "重连"))]
            (HERE / "l5_summary.txt").write_text("\n".join(keys[-80:]), encoding="utf-8")
            print(f"[L5] bridge log key lines={len(keys)} (-> l5_summary.txt)")
        except Exception as e:
            print("[L5] summary err", e)


if __name__ == "__main__":
    sys.exit(main())
