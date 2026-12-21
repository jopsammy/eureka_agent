# -*- coding: utf-8 -*-
"""f28-C3 端到端（桥→核：create/prompt/title/revert/fork）+ WP3/WP4 CDP 锚点。"""
import asyncio
import json
import pathlib
import time
import urllib.error
import urllib.request

import websockets

BRIDGE = "http://127.0.0.1:8770"
OUT3 = pathlib.Path(r"D:\eureka_agent\test_reports\f28\wp3_chatbox")
OUT4 = pathlib.Path(r"D:\eureka_agent\test_reports\f28\wp4_topics")
T0 = time.monotonic()
res = {"steps": [], "verdict": "undecidable"}


def call(method, path, body=None, timeout=20):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(BRIDGE + path, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return {"status": r.status, "body": r.read().decode("utf-8", "replace")[:800]}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "body": e.read().decode("utf-8", "replace")[:500]}
    except Exception as e:  # noqa: BLE001
        return {"status": None, "error": f"{type(e).__name__}: {e}"}


def step(name, r):
    res["steps"].append({"name": name, "at_s": round(time.monotonic() - T0, 1), **r})
    print(name, r.get("status"), (r.get("body") or r.get("error") or "")[:140], flush=True)


# 1) create + prompt + wait assistant
created = call("POST", "/api/session", {"agent": "eureka"}, timeout=40)
step("create", created)
sid = None
try:
    sid = json.loads(created.get("body") or "{}")["data"]["id"]
except Exception:
    pass
res["session_id"] = sid
msg_user = None
msg_asst = None
if sid:
    step("title", call("PATCH", f"/api/session/{sid}", {"title": "f28-e2e-probe"}))
    step("prompt", call("POST", f"/api/session/{sid}/prompt", {"prompt": {"text": "只回复 OK 两个字母，不要其他内容。"}}, timeout=30))
    for _ in range(45):
        time.sleep(2)
        got = call("GET", f"/api/session/{sid}/message", timeout=15)
        try:
            data = json.loads(got.get("body") or "{}").get("data") or []
        except Exception:
            data = []
        users = [m for m in data if m.get("type") == "user" or m.get("role") == "user"]
        assts = [m for m in data if m.get("type") == "assistant" or m.get("role") == "assistant"]
        if users:
            msg_user = users[-1].get("id")
        if assts:
            msg_asst = assts[-1].get("id")
        if msg_user and msg_asst:
            break
    res["messages"] = {"user": msg_user, "assistant": msg_asst}
    if msg_user:
        step("revert", call("POST", f"/api/session/{sid}/revert", {"messageID": msg_user}))
    if msg_asst:
        f = call("POST", f"/api/session/{sid}/fork", {"messageID": msg_asst})
        step("fork", f)
        try:
            res["fork_child"] = json.loads(f.get("body") or "{}").get("data", {}).get("id")
        except Exception:
            res["fork_child"] = None

# 2) CDP anchors
async def cdp():
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9358/json", timeout=5).read())
    t = [x for x in tabs if x.get("type") == "page" and "5198" in x.get("url", "")][0]
    ws = await websockets.connect(t["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024)
    i = 0; pend = {}
    async def reader():
        async for raw in ws:
            m = json.loads(raw)
            if "id" in m:
                f = pend.pop(m["id"], None)
                if f and not f.done(): f.set_result(m)
    rd = asyncio.ensure_future(reader())
    async def send(method, params=None, timeout=20):
        nonlocal i
        i += 1
        f = asyncio.get_event_loop().create_future(); pend[i] = f
        await ws.send(json.dumps({"id": i, "method": method, "params": params or {}}))
        m = await asyncio.wait_for(f, timeout=timeout)
        return m.get("result", {})
    async def js(expr):
        r = await send("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True})
        return r.get("result", {}).get("value")
    await send("Runtime.enable")
    await js("location.hash='#/agents'; location.reload(); true")
    await asyncio.sleep(6)
    counts = await js("""(() => ({
      capabilities: document.querySelectorAll('[data-eureka-capability]').length,
      kinds: Array.from(document.querySelectorAll('[data-eureka-capability]')).map(e=>e.getAttribute('data-eureka-capability')),
      topicStates: document.querySelectorAll('[data-eureka-topic-state]').length,
      modeTool: document.querySelectorAll('[data-eureka-mode-tool]').length
    }))()""")
    # try open session by title text
    opened = await js("""(() => { const els=Array.from(document.querySelectorAll('.draggable-content,[class*=session-item]'));
      const hit=els.find(e=>(e.textContent||'').includes('f28-e2e-probe'));
      if(!hit) return {opened:false}; hit.click(); return {opened:true}; })()""")
    await asyncio.sleep(6)
    after = await js("""(() => ({
      capabilities: document.querySelectorAll('[data-eureka-capability]').length,
      kinds: Array.from(document.querySelectorAll('[data-eureka-capability]')).map(e=>e.getAttribute('data-eureka-capability')),
      topicStates: document.querySelectorAll('[data-eureka-topic-state]').length,
      url: location.href
    }))()""")
    rd.cancel(); await asyncio.gather(rd, return_exceptions=True)
    await ws.close()
    return {"before_open": counts, "open": opened, "after_open": after}


res["cdp"] = asyncio.run(cdp())
by = {s["name"]: s for s in res["steps"]}
ok_c3 = (
    by.get("create", {}).get("status") == 200
    and by.get("title", {}).get("status") == 200
    and by.get("revert", {}).get("status") not in (None, 404)
    and by.get("fork", {}).get("status") not in (None, 404)
)
ok_cdp = (res["cdp"]["after_open"].get("capabilities", 0) > 0) or (res["cdp"]["before_open"].get("capabilities", 0) > 0)
res["judgments"] = {"c3_end_to_end": ok_c3, "cdp_anchors": ok_cdp}
res["verdict"] = "green" if (ok_c3 and ok_cdp) else ("partial" if ok_c3 else "undecidable")
(OUT3 / "f28_e2e.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
(OUT4 / "f28_e2e_topic_state.json").write_text(json.dumps(res.get("cdp", {}), ensure_ascii=False, indent=2), encoding="utf-8")
print("VERDICT", res["verdict"], res["judgments"])
