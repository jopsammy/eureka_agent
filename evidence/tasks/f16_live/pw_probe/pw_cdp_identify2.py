# -*- coding: utf-8 -*-
"""原始 CDP 探针 v2：完整收集 attach 事件，逐 session 试命令，定位卡住的 target 与可用的 workaround。

修正：setAutoAttach 期间的事件在响应前到达 —— 用统一 recv 循环收集。
"""
import asyncio
import json
import time
import urllib.request

import websockets


def browser_ws():
    d = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json/version", timeout=5).read())
    return d["webSocketDebuggerUrl"]


class Conn:
    def __init__(self, ws):
        self.ws = ws
        self.events = []
        self._mid = 100

    async def recv_until(self, mid, timeout):
        t0 = time.monotonic()
        while time.monotonic() - t0 < timeout:
            remain = timeout - (time.monotonic() - t0)
            try:
                raw = await asyncio.wait_for(self.ws.recv(), timeout=max(0.05, remain))
            except asyncio.TimeoutError:
                return {"__timeout__": True, "elapsed_s": round(time.monotonic() - t0, 2)}
            d = json.loads(raw)
            if "id" in d and d.get("id") == mid:
                return {"__resp__": True, "elapsed_s": round(time.monotonic() - t0, 2), "msg": d}
            if "method" in d:
                self.events.append(d)
        return {"__timeout__": True, "elapsed_s": round(time.monotonic() - t0, 2)}

    async def call(self, method, params=None, session=None, timeout=3.0):
        self._mid += 1
        mid = self._mid
        m = {"id": mid, "method": method, "params": params or {}}
        if session:
            m["sessionId"] = session
        await self.ws.send(json.dumps(m))
        return await self.recv_until(mid, timeout)


async def main():
    result = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "attached": [], "probes": []}
    async with websockets.connect(browser_ws(), max_size=64 * 1024 * 1024) as ws:
        c = Conn(ws)
        r = await c.call("Target.setAutoAttach",
                         {"autoAttach": True, "waitForDebuggerOnStart": True, "flatten": True}, timeout=5)
        # drain 1s for stragglers
        try:
            await asyncio.wait_for(c.recv_until(-1, 1.0), timeout=1.2)
        except Exception:
            pass
        attached = []
        for d in c.events:
            if d.get("method") == "Target.attachedToTarget":
                p = d["params"]
                ti = p.get("targetInfo", {})
                attached.append({"sessionId": p.get("sessionId"), "type": ti.get("type"),
                                 "url": (ti.get("url") or "")[:100], "targetId": ti.get("targetId"),
                                 "waitingForDebugger": p.get("waitingForDebugger")})
        result["attached"] = attached
        print(f"setAutoAttach -> {json.dumps(r)[:120]}")
        for a in attached:
            print(f"  ATTACH sid={a['sessionId'][:14]} type={a['type']:15} wfd={a['waitingForDebugger']} url={a['url'][:70]}")

        # 逐 session 试 Page.enable（3s）；卡住的试激活/导航/unpause 后再试
        for a in attached:
            sid = a["sessionId"]
            r1 = await c.call("Page.enable", session=sid, timeout=3.0)
            ok = "__resp__" in r1
            print(f"Page.enable sid={sid[:12]} type={a['type']:15} -> {'OK ' if ok else 'TIMEOUT'} {json.dumps(r1)[:120]}")
            result["probes"].append({"sessionId": sid, "type": a["type"], "cmd": "Page.enable", "result": r1})
            if not ok:
                # workaround 试验
                for cmd, params in [("Runtime.runIfWaitingForDebugger", {}),
                                    ("Target.activateTarget", {"targetId": a["targetId"]}),
                                    ("Page.navigate", {"url": "about:blank"}),
                                    ("Runtime.enable", {})]:
                    r2 = await c.call(cmd, params, session=sid, timeout=3.0)
                    ok2 = "__resp__" in r2
                    print(f"  {cmd:38} -> {'OK ' if ok2 else 'TIMEOUT'} {json.dumps(r2)[:140]}")
                    result["probes"].append({"sessionId": sid, "type": a["type"], "cmd": cmd, "result": r2})
                r3 = await c.call("Page.enable", session=sid, timeout=3.0)
                print(f"  Page.enable RETRY -> {'OK ' if '__resp__' in r3 else 'TIMEOUT'}")
                result["probes"].append({"sessionId": sid, "type": a["type"], "cmd": "Page.enable(retry)", "result": r3})

        with open("pw_cdp_identify2.result.json", "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
        print("result -> pw_cdp_identify2.result.json")


asyncio.run(main())
