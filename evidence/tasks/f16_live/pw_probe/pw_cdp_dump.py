# -*- coding: utf-8 -*-
"""原始 CDP dump：setAutoAttach 后 4s 内所有消息全量打印 + Target.getTargets 清单。"""
import asyncio
import json
import time
import urllib.request

import websockets


def browser_ws():
    d = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json/version", timeout=5).read())
    return d["webSocketDebuggerUrl"]


async def main():
    ws_url = browser_ws()
    print(f"ws: {ws_url[:80]}")
    async with websockets.connect(ws_url, max_size=64 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Target.setAutoAttach",
                                  "params": {"autoAttach": True, "waitForDebuggerOnStart": True,
                                             "flatten": True}}))
        await ws.send(json.dumps({"id": 2, "method": "Target.getTargets", "params": {}}))
        t0 = time.monotonic()
        while time.monotonic() - t0 < 5:
            try:
                raw = await asyncio.wait_for(ws.recv(), timeout=0.5)
            except asyncio.TimeoutError:
                continue
            d = json.loads(raw)
            tag = "RESP" if "id" in d else "EVENT"
            meth = d.get("method", f"result-of-{d.get('id')}")
            sid = d.get("sessionId", "-")
            if "result" in d and d.get("id") == 2:
                targets = d["result"].get("targetInfos", [])
                print(f"{tag} Target.getTargets -> {len(targets)} targets:")
                for t in targets:
                    print(f"    type={t.get('type'):16} attached={t.get('attached')} url={(t.get('url') or '')[:90]}")
                continue
            if meth == "Target.attachedToTarget":
                p = d.get("params", {})
                ti = p.get("targetInfo", {})
                print(f"{tag} attachedToTarget sid={sid[:14]} type={ti.get('type')} wfd={p.get('waitingForDebugger')} url={(ti.get('url') or '')[:80]}")
                continue
            if tag == "RESP":
                print(f"{tag} id={d.get('id')} sid={sid[:14]} result={json.dumps(d.get('result'))[:80]}")
            else:
                print(f"{tag} {meth} sid={sid[:14]}")


asyncio.run(main())
