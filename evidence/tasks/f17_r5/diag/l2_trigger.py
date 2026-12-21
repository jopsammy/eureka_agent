# -*- coding: utf-8 -*-
"""E-R5-1 触发探针 L2：同一会话——桥链路客户端 vs 核直连客户端 并行观测。

设计（复验 B1 探针 + 差分对照）：
  A 客户端：自管桥 8778 /api/event（默认核 = localhost:4096）
  B 客户端：核 4096 /event 直连
  会话创建与 prompt 经桥 8778（= B1 探针同架构）。
判据：
  - 若 B 收到本会话事件而 A 无 → 桥 fanout 断（桥侧缺陷，可复现）；
  - 若 A/B 都收到 → 缺陷已消失（复验通过）；
  - 若 A/B 都无本会话事件（但有其他事件）→ 核侧会话级事件异常。
产出：diag/l2_trigger.txt + diag/l2_frames.json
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
SIDECAR = HERE / "l2_bridge_sidecar.json"

results = {}
stop = False


def reader(base, label, timeout=(8, 60)):
    frames = []
    st = {"label": label, "status": None, "err": None, "frames": frames}
    results[label] = st
    try:
        r = requests.get(f"{base}/api/event", stream=True, timeout=timeout)
        st["status"] = r.status_code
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
                frames.append({"t": time.strftime("%H:%M:%S"), "type": obj.get("type"), "sid": sess})
    except Exception as e:
        st["err"] = f"{type(e).__name__}: {e}"
    print(f"[{label}] done total={len(frames)} err={st['err']}", flush=True)


def main():
    logf = open(HERE / "l2_bridge_8778.log", "ab")
    env = dict(os.environ)
    env["PYTHONPATH"] = r"d:\eureka_agent\modules;d:\eureka_agent"
    env["EUREKA_BRIDGE_PORT"] = str(PORT)
    env["EUREKA_BRIDGE_SIDECAR_PATH"] = str(SIDECAR)
    proc = subprocess.Popen([sys.executable, "-m", "modules.模块0_核适配层.u0_http_bridge"],
                            cwd=r"d:\eureka_agent", env=env, stdout=logf, stderr=subprocess.STDOUT)
    sid = None
    try:
        for _ in range(30):
            time.sleep(1)
            try:
                if requests.get(f"{BASE}/healthz", timeout=2).status_code == 200:
                    break
            except Exception:
                pass
        else:
            print("[L2] bridge 8778 not healthy"); return 2
        print("[L2] bridge 8778 healthy", flush=True)
        tA = threading.Thread(target=reader, args=(f"{BASE}/api/event", "A_bridge8778"))
        tB = threading.Thread(target=reader, args=("http://127.0.0.1:4096/event", "B_kernel4096"))
        tA.start(); tB.start()
        time.sleep(4)
        # 创建会话（经桥 = B1 探针同架构）
        resp = requests.post(f"{BASE}/api/session", json={"agent": "eureka"}, timeout=15)
        sid = ((resp.json().get("data") or {}).get("id"))
        print(f"[L2] created sid={sid}", flush=True)
        time.sleep(3)
        if sid:
            pr = requests.post(f"{BASE}/api/session/{sid}/prompt",
                               json={"prompt": {"text": "Reply with exactly: l2pong"}}, timeout=20)
            print(f"[L2] prompt status={pr.status_code}", flush=True)
        time.sleep(22)
        global stop
        stop = True
        time.sleep(1.5)
        out = [f"session={sid}"]
        for label, st in results.items():
            mine = [f for f in st["frames"] if f["sid"] == sid]
            types = {}
            for f in st["frames"]:
                types[f["type"]] = types.get(f["type"], 0) + 1
            mt = {}
            for f in mine:
                mt[f["type"]] = mt.get(f["type"], 0) + 1
            out.append(f"=== {label} status={st['status']} err={st['err']} total={len(st['frames'])} mine={len(mine)}")
            out.append(f"    all_types={types}")
            out.append(f"    my_types={mt}")
            out.append(f"    my_first10={mine[:10]}")
        (HERE / "l2_trigger.txt").write_text("\n".join(out), encoding="utf-8")
        (HERE / "l2_frames.json").write_text(
            json.dumps({k: v["frames"] for k, v in results.items()}, ensure_ascii=False, indent=1), encoding="utf-8")
        print("\n".join(out))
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
        print("[L2] bridge reaped", flush=True)


if __name__ == "__main__":
    sys.exit(main())
