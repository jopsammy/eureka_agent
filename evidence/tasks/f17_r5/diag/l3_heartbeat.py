# -*- coding: utf-8 -*-
"""E-R5-1 L3 心跳探针：核 4096 /event 直连 vs 共享桥 8770，30s 读帧（只读，无会话）。

判据（器械自检 + 红先证内置）：
  - 若核直连 30s 无任何帧（连 server.connected/server.heartbeat 都无）⇒ 观测链失效或核流异常；
  - 若核直连有帧而桥无 ⇒ 桥→客户端链路缺陷（活体复现，零写入）；
  - 若两者皆有 ⇒ 通道正常（当时的「零帧」为窗口噪声或状态性缺陷）。
"""
import json
import sys
import threading
import time
from pathlib import Path

import requests

HERE = Path(r"d:\eureka_agent\test_reports\f17_r5\diag")
DUR = 32
results = {}
stop = False


def reader(url, label):
    frames = []
    st = {"status": None, "err": None, "frames": frames}
    results[label] = st
    t0 = time.time()
    try:
        r = requests.get(url, stream=True, timeout=(8, DUR + 8))
        st["status"] = r.status_code
        buf = ""
        for chunk in r.iter_content(chunk_size=None, decode_unicode=False):
            if stop:
                break
            txt = chunk.decode("utf-8", "replace")
            buf += txt
            while "\n\n" in buf:
                raw, buf = buf.split("\n\n", 1)
                data = "".join(l[5:].strip() for l in raw.splitlines() if l.startswith("data:"))
                if not data:
                    continue
                try:
                    obj = json.loads(data)
                except Exception:
                    frames.append({"t": round(time.time() - t0, 1), "type": "unparsed:" + data[:50]})
                    continue
                props = obj.get("properties") or {}
                frames.append({"t": round(time.time() - t0, 1), "type": obj.get("type"),
                               "sid": props.get("sessionID")})
    except Exception as e:
        st["err"] = f"{type(e).__name__}: {e}"
    print(f"[{label}] status={st['status']} err={st['err']} frames={len(frames)}", flush=True)
    for f in frames[:6]:
        print(f"   {f}", flush=True)


def main():
    t1 = threading.Thread(target=reader, args=("http://127.0.0.1:4096/event", "KERNEL4096_direct"))
    t2 = threading.Thread(target=reader, args=("http://127.0.0.1:8770/api/event", "BRIDGE8770_shared"))
    t1.start(); time.sleep(0.5); t2.start()
    t1.join(timeout=DUR + 15); t2.join(timeout=DUR + 15)
    global stop
    stop = True
    time.sleep(0.5)
    out = []
    for label, st in results.items():
        types = {}
        for f in st["frames"]:
            types[f["type"]] = types.get(f["type"], 0) + 1
        out.append(f"=== {label} status={st['status']} err={st['err']} total={len(st['frames'])} types={types}")
        out.append(f"    first={st['frames'][:5]}")
    (HERE / "l3_heartbeat.txt").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
