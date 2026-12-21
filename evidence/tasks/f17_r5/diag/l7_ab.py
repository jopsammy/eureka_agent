# -*- coding: utf-8 -*-
"""E-R5-1 L7（决定性）：同桥同帧——requests 客户端 vs httpx 客户端 + 会话触发。

假设待证：桥→客户端零帧 = requests 对「HTTP/1.0 无长度无 chunked」流的读法缺陷
（器械假红），非桥缺陷；httpx（增量读）应见帧。
自管桥 8782 -> 4096；会话经桥创建 + prompt（B1 探针同架构，授权复放）。
产出：diag/l7_ab.txt + diag/l7_ab_frames.json
"""
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import httpx
import requests

HERE = Path(r"d:\eureka_agent\test_reports\f17_r5\diag")
PORT = 8782
BASE = f"http://127.0.0.1:{PORT}"
SIDECAR = HERE / "l7_bridge_sidecar.json"
stop = False
results = {}


def req_reader():
    frames = []
    st = {"frames": frames, "err": None, "status": None}
    results["A_requests"] = st
    try:
        r = requests.get(f"{BASE}/api/event", stream=True, timeout=(8, 40))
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
                    frames.append({"t": round(time.time(), 1), "type": obj.get("type")})
                except Exception:
                    pass
    except Exception as e:
        st["err"] = f"{type(e).__name__}: {e}"


def httpx_reader():
    frames = []
    st = {"frames": frames, "err": None, "status": None, "raw_head": None}
    results["B_httpx"] = st
    try:
        with httpx.stream("GET", f"{BASE}/api/event", timeout=httpx.Timeout(connect=8, read=40, write=8, pool=8)) as r:
            st["status"] = r.status_code
            st["http"] = r.http_version
            buf = b""
            for chunk in r.iter_bytes():
                if stop:
                    break
                if st["raw_head"] is None and chunk:
                    st["raw_head"] = chunk[:160].decode("utf-8", "replace")
                buf += chunk
                while b"\n\n" in buf:
                    raw, buf = buf.split(b"\n\n", 1)
                    text = raw.decode("utf-8", "replace")
                    data = "".join(l[5:].strip() for l in text.splitlines() if l.startswith("data:"))
                    if not data:
                        continue
                    try:
                        obj = json.loads(data)
                        frames.append({"t": round(time.time(), 1), "type": obj.get("type"),
                                       "sid": (obj.get("properties") or {}).get("sessionID")})
                    except Exception:
                        pass
    except Exception as e:
        st["err"] = f"{type(e).__name__}: {e}"


def main():
    logf = open(HERE / "l7_bridge.log", "ab")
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
        print("[L7] bridge 8782 healthy", flush=True)
        tA = threading.Thread(target=req_reader, daemon=True)
        tB = threading.Thread(target=httpx_reader, daemon=True)
        tA.start(); time.sleep(0.3); tB.start()
        time.sleep(4)
        resp = requests.post(f"{BASE}/api/session", json={"agent": "eureka"}, timeout=15)
        sid = (resp.json().get("data") or {}).get("id")
        print(f"[L7] created sid={sid}", flush=True)
        time.sleep(3)
        if sid:
            pr = requests.post(f"{BASE}/api/session/{sid}/prompt",
                               json={"prompt": {"text": "Reply with exactly: l7pong"}}, timeout=20)
            print(f"[L7] prompt status={pr.status_code}", flush=True)
        time.sleep(20)
        global stop
        stop = True
        time.sleep(1)
        out = [f"session={sid}"]
        for label, st in results.items():
            mine = [f for f in st["frames"] if f.get("sid") == sid]
            types_all = {}
            for f in st["frames"]:
                types_all[f["type"]] = types_all.get(f["type"], 0) + 1
            types_mine = {}
            for f in mine:
                types_mine[f["type"]] = types_mine.get(f["type"], 0) + 1
            out.append(f"=== {label} status={st.get('status')} http={st.get('http')} err={st.get('err')}")
            out.append(f"    raw_head={st.get('raw_head')!r}")
            out.append(f"    total={len(st['frames'])} all_types={types_all}")
            out.append(f"    mine={len(mine)} my_types={types_mine}")
        (HERE / "l7_ab.txt").write_text("\n".join(out), encoding="utf-8")
        (HERE / "l7_ab_frames.json").write_text(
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
        print("[L7] bridge reaped", flush=True)


if __name__ == "__main__":
    sys.exit(main())
