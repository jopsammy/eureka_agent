# -*- coding: utf-8 -*-
"""D10 活测采集：连桥接 /api/event 抓 session.next.tool.* 事件（限时）。"""
import asyncio
import json
import sys
import time

import httpx

BRIDGE = "http://127.0.0.1:8770/api/event"
OUT = r"d:\eureka_agent\evidence\T75\d10_fix\d10_live_sse.json"
DURATION = float(sys.argv[1]) if len(sys.argv) > 1 else 75.0


async def main() -> None:
    events = []
    deadline = time.monotonic() + DURATION
    async with httpx.AsyncClient(trust_env=False, timeout=DURATION + 10) as client:
        async with client.stream("GET", BRIDGE) as resp:
            print(f"[probe] connected status={resp.status_code}", flush=True)
            async for line in resp.aiter_lines():
                if time.monotonic() > deadline:
                    break
                if not line.startswith("data:"):
                    continue
                try:
                    payload = json.loads(line[5:])
                except Exception:
                    continue
                etype = payload.get("type", "")
                if etype.startswith("session.next.tool"):
                    events.append({
                        "id": payload.get("id"),
                        "type": etype,
                        "data": payload.get("data"),
                    })
                    print(f"[probe] {etype} tool={payload.get('data', {}).get('tool')} "
                          f"input={json.dumps(payload.get('data', {}).get('input'), ensure_ascii=False)}",
                          flush=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "n_tool_events": len(events),
                   "tool_events": events}, f, ensure_ascii=False, indent=1)
    print(f"[probe] done n={len(events)} -> {OUT}", flush=True)


asyncio.run(main())
