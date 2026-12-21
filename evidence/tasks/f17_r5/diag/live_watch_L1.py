# -*- coding: utf-8 -*-
"""E-R5-1 诊断实验 L1：自管桥 8778 -> 4096 只读 SSE 观测 + 共享桥 8770 对照观测。

不创建会话、不发 prompt（共享栈零触碰，只做 SSE 订阅）。观测窗口 ~70s。
产出：diag/live_watch_L1.txt + diag/live_watch_L1_frames.json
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
PORT = 8778
BASE = f"http://127.0.0.1:{PORT}"
SIDECAR = HERE / "l1_bridge_sidecar.json"
OUT = HERE / "live_watch_L1.txt"
OUTJ = HERE / "live_watch_L1_frames.json"

results = {}
stop = False


def reader(base, label, timeout=(8, 70)):
    frames = []
    stats = {"label": label, "status": None, "err": None, "frames": []}
    results[label] = stats
    try:
        r = requests.get(f"{base}/api/event", stream=True, timeout=timeout)
        stats["status"] = r.status_code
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
                sess = props.get("sessionID") or (props.get("info") or {}).get("id")
                frames.append({"t": time.strftime("%H:%M:%S"), "type": obj.get("type"), "sid": sess,
                               "keys": sorted(props.keys())[:6]})
                if len(frames) <= 12 or len(frames) % 200 == 0:
                    print(f"[{label}] frame#{len(frames)} {obj.get('type')} sid={sess}", flush=True)
    except Exception as e:
        stats["err"] = f"{type(e).__name__}: {e}"
    stats["frames"] = frames
    print(f"[{label}] done total={len(frames)} err={stats['err']}", flush=True)


def main():
    logf = open(HERE / "l1_bridge_8778.log", "ab")
    env = dict(os.environ)
    env["PYTHONPATH"] = r"d:\eureka_agent\modules;d:\eureka_agent"
    env["EUREKA_BRIDGE_PORT"] = str(PORT)
    env["EUREKA_BRIDGE_SIDECAR_PATH"] = str(SIDECAR)
    proc = subprocess.Popen([sys.executable, "-m", "modules.模块0_核适配层.u0_http_bridge"],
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
            print("[L1] bridge 8778 not healthy"); return 2
        print("[L1] bridge 8778 healthy; starting watchers", flush=True)
        t1 = threading.Thread(target=reader, args=(BASE, "self8778->4096"))
        t2 = threading.Thread(target=reader, args=("http://127.0.0.1:8770", "shared8770"))
        t1.start(); t2.start()
        t1.join(timeout=80); t2.join(timeout=80)
        global stop
        stop = True
        time.sleep(1)
        # 统计
        lines = []
        for label, st in results.items():
            types = {}
            sids = {}
            for f in st["frames"]:
                types[f["type"]] = types.get(f["type"], 0) + 1
                if f["sid"]:
                    sids[f["sid"]] = sids.get(f["sid"], 0) + 1
            lines.append(f"=== {label} status={st['status']} err={st['err']} total={len(st['frames'])}")
            lines.append(f"    types={types}")
            lines.append(f"    sessions={sids}")
        (OUT).write_text("\n".join(lines), encoding="utf-8")
        (OUTJ).write_text(json.dumps({k: v["frames"] for k, v in results.items()}, ensure_ascii=False, indent=1), encoding="utf-8")
        print("\n".join(lines))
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
        print("[L1] bridge 8778 reaped", flush=True)


if __name__ == "__main__":
    sys.exit(main())
