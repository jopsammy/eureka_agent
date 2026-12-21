# -*- coding: utf-8 -*-
"""原始 CDP 探针：复刻 playwright connectOverCDP 的 auto-attach 动作，识别卡住的 target。

步骤（只读+瞬时，不做持久修改）：
1. 连浏览器 WS，Target.setAutoAttach(autoAttach=true, waitForDebuggerOnStart=true, flatten=true)
2. 收 attachedToTarget 全量事件（sessionId / targetInfo.type / url / waitingForDebugger）
3. 对每个 session 逐命令试发 Page.enable（3s deadline）→ 记录 响应/错误/超时
4. 对超时的 session 试 Runtime.runIfWaitingForDebugger / Target.activateTarget（各 3s）
5. 收尾：对每个 session 发 Runtime.runIfWaitingForDebugger（best-effort），关闭 WS。
"""
import asyncio
import json
import sys
import time
import urllib.request

import websockets

HERE = sys.argv[0]
ENDPOINT = "http://127.0.0.1:9333"


def browser_ws():
    d = json.loads(urllib.request.urlopen(f"{ENDPOINT}/json/version", timeout=5).read())
    return d["webSocketDebuggerUrl"]


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


async def call(ws, mid, method, params=None, session=None, timeout=3.0):
    msg = {"id": mid, "method": method, "params": params or {}}
    if session:
        msg["sessionId"] = session
    await ws.send(json.dumps(msg))
    t0 = time.monotonic()
    while True:
        remain = timeout - (time.monotonic() - t0)
        if remain <= 0:
            return {"__timeout__": True, "elapsed": round(time.monotonic() - t0, 2)}
        raw = await asyncio.wait_for(ws.recv(), timeout=remain)
        d = json.loads(raw)
        if d.get("id") == mid:
            return {"__resp__": True, "elapsed": round(time.monotonic() - t0, 2), "msg": d}


async def main():
    result = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "attached": [], "probes": [], "notes": []}
    ws_url = browser_ws()
    log(f"browser ws: {ws_url[:80]}")
    async with websockets.connect(
            ws_url, max_size=64 * 1024 * 1024) as ws:
        mid = 1000

        # 1) auto-attach
        r = await call(ws, mid, "Target.setAutoAttach",
                       {"autoAttach": True, "waitForDebuggerOnStart": True, "flatten": True}, timeout=5)
        mid += 1
        result["notes"].append(f"setAutoAttach: {json.dumps(r)[:200]}")
        log(f"setAutoAttach -> {json.dumps(r)[:160]}")

        # 2) collect attach events for 2s (and answer pings)
        attached = []
        t0 = time.monotonic()
        while time.monotonic() - t0 < 2.5:
            try:
                raw = await asyncio.wait_for(ws.recv(), timeout=0.3)
            except asyncio.TimeoutError:
                continue
            d = json.loads(raw)
            if d.get("method") == "Target.attachedToTarget":
                p = d.get("params", {})
                ti = p.get("targetInfo", {})
                attached.append({
                    "sessionId": p.get("sessionId"),
                    "type": ti.get("type"), "url": (ti.get("url") or "")[:120],
                    "targetId": ti.get("targetId"),
                    "waitingForDebugger": p.get("waitingForDebugger"),
                })
        result["attached"] = attached
        log(f"attached targets ({len(attached)}):")
        for a in attached:
            log(f"  sid={a['sessionId'][:12]} type={a['type']:16} wfd={a['waitingForDebugger']} url={a['url'][:80]}")

        # 3) probe Page.enable per session
        for a in attached:
            sid = a["sessionId"]
            r = await call(ws, mid, "Page.enable", {}, session=sid, timeout=3.0)
            mid += 1
            probe = {"sessionId": sid, "type": a["type"], "url": a["url"][:80],
                     "cmd": "Page.enable", "result": r}
            result["probes"].append(probe)
            log(f"Page.enable sid={sid[:12]} type={a['type']}: {json.dumps(r)[:180]}")

        # 4) workaround trials on stuck sessions
        for a in attached:
            sid = a["sessionId"]
            if any(p["sessionId"] == sid and p["cmd"] == "Page.enable" and p["result"].get("__timeout__")
                   for p in result["probes"]):
                for cmd, params in [("Runtime.runIfWaitingForDebugger", {}),
                                    ("Target.activateTarget", {"targetId": a["targetId"]})]:
                    r = await call(ws, mid, cmd, params, session=sid, timeout=3.0)
                    mid += 1
                    result["probes"].append({"sessionId": sid, "type": a["type"], "cmd": cmd,
                                             "result": r})
                    log(f"{cmd} sid={sid[:12]}: {json.dumps(r)[:180]}")
                # retry Page.enable after unpause attempt
                r = await call(ws, mid, "Page.enable", {}, session=sid, timeout=3.0)
                mid += 1
                result["probes"].append({"sessionId": sid, "type": a["type"],
                                         "cmd": "Page.enable(retry)", "result": r})
                log(f"Page.enable(retry) sid={sid[:12]}: {json.dumps(r)[:180]}")

        # 5) cleanup: runIfWaitingForDebugger everywhere (best-effort)
        for a in attached:
            try:
                await call(ws, mid, "Runtime.runIfWaitingForDebugger", {}, session=a["sessionId"], timeout=2.0)
                mid += 1
            except Exception:
                pass
        result["notes"].append("cleanup runIfWaitingForDebugger sent to all sessions")

    out = "pw_cdp_identify.result.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    log(f"result -> {out}")


asyncio.run(main())
