# -*- coding: utf-8 -*-
"""D10 活测采集 v3：直连核 /event 抓原始 message.part.updated(tool) 态序列 + 桥接合成面。"""
import asyncio
import json
import sys
import time

import httpx

KERNEL = "http://127.0.0.1:4096/event"
BRIDGE = "http://127.0.0.1:8770/api/event"
OUT = r"d:\eureka_agent\evidence\T75\d10_fix\d10_live_sse3.json"
DURATION = float(sys.argv[1]) if len(sys.argv) > 1 else 75.0


async def watch_kernel(raw_parts: list) -> None:
    async with httpx.AsyncClient(trust_env=False, timeout=DURATION + 10) as client:
        async with client.stream("GET", KERNEL) as resp:
            print(f"[kernel] connected status={resp.status_code}", flush=True)
            deadline = time.monotonic() + DURATION
            async for line in resp.aiter_lines():
                if time.monotonic() > deadline:
                    break
                if not line.startswith("data:"):
                    continue
                try:
                    payload = json.loads(line[5:])
                except Exception:
                    continue
                if payload.get("type") != "message.part.updated":
                    continue
                part = payload.get("properties", {}).get("part", {})
                if part.get("type") != "tool":
                    continue
                state = part.get("state", {})
                raw_parts.append({"callID": part.get("callID"), "tool": part.get("tool"),
                                  "status": state.get("status"), "input": state.get("input")})
                print(f"[kernel] part.updated status={state.get('status')} "
                      f"input={json.dumps(state.get('input'), ensure_ascii=False)}", flush=True)


async def watch_bridge(tool_events: list) -> None:
    async with httpx.AsyncClient(trust_env=False, timeout=DURATION + 10) as client:
        async with client.stream("GET", BRIDGE) as resp:
            print(f"[bridge] connected status={resp.status_code}", flush=True)
            deadline = time.monotonic() + DURATION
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
                    tool_events.append({"id": payload.get("id"), "type": etype, "data": payload.get("data")})
                    print(f"[bridge] {etype} input={json.dumps(payload.get('data', {}).get('input'), ensure_ascii=False)}",
                          flush=True)


async def main() -> None:
    raw_parts: list = []
    tool_events: list = []
    await asyncio.gather(watch_kernel(raw_parts), watch_bridge(tool_events))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "n_raw_tool_parts": len(raw_parts), "raw_tool_parts": raw_parts,
                   "n_tool_events": len(tool_events), "tool_events": tool_events},
                  f, ensure_ascii=False, indent=1)
    print(f"[probe] done raw={len(raw_parts)} bridge_tool={len(tool_events)} -> {OUT}", flush=True)


asyncio.run(main())
