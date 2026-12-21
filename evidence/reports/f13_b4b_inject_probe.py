# -*- coding: utf-8 -*-
"""注入探路：注入一条带唯一 needle 的短消息 → 轮询核全量会话找 needle 归属。"""
import asyncio
import json
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import inject, locate_target_session, now_ms  # noqa: E402
from test_reports.f13_b4_lib import cdp_page  # noqa: E402

NEEDLE = "f13-b4b-probe-" + str(int(time.time()))[-6:]


def all_user_texts():
    out = []
    sess = json.loads(urllib.request.urlopen("http://127.0.0.1:4096/session", timeout=15).read())
    for s in sess:
        try:
            msgs = json.loads(urllib.request.urlopen(
                "http://127.0.0.1:4096/session/" + s["id"] + "/message", timeout=10).read())
        except Exception:
            continue
        for m in msgs:
            if (m.get("info") or {}).get("role") == "user":
                for p in m.get("parts", []):
                    if p.get("type") == "text" and NEEDLE in (p.get("text") or ""):
                        out.append(s["id"])
    return out


async def main():
    import websockets
    prompt = f"这是一条连通性探针消息（{NEEDLE}），只回复：收到探针。不要做任何其他事。"
    page = cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        r = await inject(ws, 10, prompt)
    print("inject:", r, "needle:", NEEDLE)
    t0 = now_ms()
    deadline = time.time() + 120
    hit = []
    while time.time() < deadline and not hit:
        hit = all_user_texts()
        if not hit:
            time.sleep(4)
    print("needle_in_sessions:", hit or "NOT_FOUND_120s")
    sid = locate_target_session(t0, timeout=20)
    print("locate_target_session:", sid)


if __name__ == "__main__":
    asyncio.run(main())
