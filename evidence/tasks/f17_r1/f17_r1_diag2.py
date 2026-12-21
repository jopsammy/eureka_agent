# -*- coding: utf-8 -*-
"""F17 R1 诊断2：抓渲染层 agents 请求实际寻址口 + 双口直连对照。"""
import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from f17_r1_seq import launch, read_runtime, wait_cdp_target, shutdown_own, RP_FILE  # noqa: E402

import requests  # noqa: E402
import websockets  # noqa: E402


async def main():
    tag = "DIAG2"
    try:
        RP_FILE.unlink()
    except OSError:
        pass
    launch(tag)
    ports = read_runtime()
    print(f"ports={ports}")
    ok = wait_cdp_target(ports["cdp"])
    if not ok:
        shutdown_own(tag, ports)
        return 1
    await asyncio.sleep(25)
    pages = [t for t in requests.get(f"http://127.0.0.1:{ports['cdp']}/json/list", timeout=5).json()
             if t.get("type") == "page" and t.get("url")]
    ws = await websockets.connect(pages[0]["webSocketDebuggerUrl"], max_size=10 * 1024 * 1024)
    _id = 0
    pending, events = {}, []

    async def call(method, params=None, timeout=30):
        nonlocal _id
        _id += 1
        mid = _id
        await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            raw = await asyncio.wait_for(ws.recv(), timeout)
            msg = json.loads(raw)
            if msg.get("id") == mid:
                return msg.get("result", {})
            m = msg.get("method")
            p = msg.get("params", {})
            if m == "Network.requestWillBeSent":
                pending[p["requestId"]] = p["request"]["url"]
            elif m == "Network.responseReceived":
                u = pending.get(p["requestId"], "?")
                if "/agent" in u or "2333" in u or "877" in u:
                    events.append((u[:110], p["response"]["status"]))

    async def ev(expr, timeout=45):
        res = await call("Runtime.evaluate",
                         {"expression": expr, "awaitPromise": True, "returnByValue": True}, timeout)
        return res.get("result", {}).get("value")

    await call("Network.enable")
    await call("Page.enable")
    await call("Page.reload")
    await asyncio.sleep(20)
    print("--- network events (agents/api/bridge) ---")
    for u, s in events[-25:]:
        print(f"  {s} {u}")

    probe = await ev(r"""
(async () => {
  const st = await window.api.apiServer.getStatus();
  const key = st.config && st.config.apiKey;
  const outs = { status: { running: st.running, port: st.config && st.config.port } };
  for (const p of [23333, 23334, 23335]) {
    try {
      const r = await fetch(`http://127.0.0.1:${p}/agents`, { headers: { Authorization: 'Bearer ' + key } });
      const t = await r.text();
      outs['p' + p] = { status: r.status, body: t.slice(0, 120) };
    } catch (e) { outs['p' + p] = { err: String(e).slice(0, 120) }; }
  }
  try {
    outs.actualPortGetter = typeof window.api.apiServer.getActualPort;
  } catch (e) {}
  return JSON.stringify(outs);
})()
""", timeout=60)
    print("--- dual-port probe ---")
    print(probe)
    await ws.close()
    shutdown_own(tag, ports)
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
