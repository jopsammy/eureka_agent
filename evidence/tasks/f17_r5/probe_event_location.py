# -*- coding: utf-8 -*-
"""F17 R5 B1 事件 location 探针：直连核 /event，打印事件 location 字段（判定目录/工作区过滤）。"""
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import requests

HERE = Path(r"d:\eureka_agent\test_reports\f17_r5")
samples = []
stop = False


def reader(url, label):
    try:
        r = requests.get(url, stream=True, timeout=(8, 45))
        print(f"[{label}] SSE {r.status_code}", flush=True)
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
                if obj.get("type") in ("server.connected", "server.heartbeat"):
                    samples.append((label, obj.get("type"), None, None, None))
                    continue
                # new shape: {id, type, properties} where properties may carry sessionID/location
                props = obj.get("properties") or {}
                sess = props.get("sessionID") or (props.get("info") or {}).get("id")
                loc = props.get("location") or (props.get("info") or {}).get("location")
                samples.append((label, obj.get("type"), sess, loc, list(props.keys())[:8]))
    except Exception as e:
        print(f"[{label}] err: {e}", flush=True)


def main():
    for url, label in (("http://localhost:4096/event", "KERNEL"),):
        threading.Thread(target=reader, args=(url, label), daemon=True).start()
    time.sleep(2)
    # 建会话（经共享桥，标准使用路径）
    r = requests.post("http://127.0.0.1:8770/api/session", json={"agent": "eureka"}, timeout=15)
    print("[probe] create:", r.status_code, r.text[:160], flush=True)
    sid = (r.json().get("data") or {}).get("id")
    print("[probe] sid:", sid, flush=True)
    time.sleep(3)
    if sid:
        pr = requests.post(f"http://127.0.0.1:8770/api/session/{sid}/prompt",
                           json={"prompt": {"text": "Reply with exactly: pong"}}, timeout=20)
        print("[probe] prompt:", pr.status_code, flush=True)
    time.sleep(14)
    global stop
    stop = True
    time.sleep(1)
    print("[probe] samples:", len(samples))
    for s in samples[:60]:
        print("   ", s[0], "|", s[1], "|", str(s[2])[:34], "|", json.dumps(s[3], ensure_ascii=False)[:160] if s[3] else None)
    return 0


if __name__ == "__main__":
    sys.exit(main())
