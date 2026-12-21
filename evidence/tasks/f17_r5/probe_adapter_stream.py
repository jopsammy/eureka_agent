# -*- coding: utf-8 -*-
"""F17 R5 B1 探针 5：直接调用适配器 connect_event_stream()，判定「适配器客户端」vs「桥写路径」。"""
import asyncio
import json
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, r"d:\eureka_agent\modules")
sys.path.insert(0, r"d:\eureka_agent")

import requests

got = []


def trigger():
    time.sleep(3)
    r = requests.post("http://127.0.0.1:8770/api/session", json={"agent": "eureka"}, timeout=15)
    sid = (r.json().get("data") or {}).get("id")
    print("[probe5] sid:", sid, flush=True)
    time.sleep(2)
    requests.post(f"http://127.0.0.1:8770/api/session/{sid}/prompt",
                  json={"prompt": {"text": "Reply with exactly: p5"}}, timeout=20)
    return sid


async def main():
    from modules.模块0_核适配层.u0_kernel_adapter import connect_event_stream
    handle = await connect_event_stream()
    print("[probe5] upstream connected", flush=True)
    t = threading.Thread(target=trigger, daemon=True)
    t.start()
    t0 = time.time()
    try:
        async for ev in handle.aiter():
            got.append(ev)
            if len(got) <= 8 or len(got) % 10 == 0:
                print("[probe5]", len(got), ev.get("type"), (ev.get("data") or {}).get("sessionID") if isinstance(ev.get("data"), dict) else None, flush=True)
            if time.time() - t0 > 20:
                break
    finally:
        await handle.aclose()
    print("[probe5] total:", len(got), flush=True)
    types = {}
    for e in got:
        types[e.get("type")] = types.get(e.get("type"), 0) + 1
    print("[probe5] types:", types, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
