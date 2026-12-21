# -*- coding: utf-8 -*-
"""F17 R1 诊断：起自有实例后 dump 渲染页真实状态（定位 textarea 缺席根因）。"""
import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from f17_r1_seq import launch, read_runtime, wait_cdp_target, shutdown_own, HERE, RP_FILE  # noqa: E402

import requests  # noqa: E402
import websockets  # noqa: E402

STATE_JS = r"""
(() => {
  const out = { hash: location.hash, rs: document.readyState, ta: document.querySelectorAll('textarea').length,
                buttons: document.querySelectorAll('button').length };
  try {
    const s = window.store.getState();
    out.store = true;
    out.apiEnabled = s.settings && s.settings.apiServer && s.settings.apiServer.enabled;
    out.apiPort = s.settings && s.settings.apiServer && s.settings.apiServer.port;
    out.activeAgentId = (s.runtime || {}).chat && (s.runtime || {}).chat.activeAgentId;
    out.topics = ((s.messages || {}).messageIdsByTopic ? Object.keys(s.messages.messageIdsByTopic).length : null);
  } catch (e) { out.store = false; out.storeErr = String(e).slice(0, 120); }
  out.bodySnippet = (document.body && document.body.innerText || '').replace(/\s+/g, ' ').slice(0, 220);
  return out;
})()
"""

BOOTSTRAP_JS = r"""
(async () => {
  const out = {};
  try {
    const s = window.store.getState();
    if (!s.settings.apiServer.enabled) {
      window.store.dispatch({ type: 'settings/setApiServerEnabled', payload: true });
      out.enabled_dispatched = true;
    }
  } catch (e) { out.dispatch_err = String(e); }
  try {
    const st = await window.api.apiServer.getStatus();
    out.status0 = st;
    if (!st.running) { await window.api.apiServer.start(); out.started = true; }
    out.running = (await window.api.apiServer.getStatus()).running;
  } catch (e) { out.start_err = String(e).slice(0, 300); }
  return JSON.stringify(out);
})()
"""


async def main():
    tag = "DIAG"
    try:
        RP_FILE.unlink()
    except OSError:
        pass
    launch(tag)
    ports = read_runtime()
    print(f"ports={ports}")
    ok = wait_cdp_target(ports["cdp"])
    print(f"cdp_target={'OK' if ok else 'TIMEOUT'}")
    if not ok:
        shutdown_own(tag, ports)
        return 1
    await asyncio.sleep(20)

    pages = [t for t in requests.get(f"http://127.0.0.1:{ports['cdp']}/json/list", timeout=5).json()
             if t.get("type") == "page" and t.get("url")]
    print("pages:", [(p["url"][:60], p["type"]) for p in pages])
    ws = await websockets.connect(pages[0]["webSocketDebuggerUrl"], max_size=10 * 1024 * 1024)
    _id = 0

    async def ev(expr, timeout=45):
        nonlocal _id
        _id += 1
        await ws.send(json.dumps({"id": _id, "method": "Runtime.evaluate",
                                  "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
        while True:
            msg = json.loads(await asyncio.wait_for(ws.recv(), timeout))
            if msg.get("id") == _id:
                if "error" in msg:
                    return {"__cdp_err__": msg["error"]}
                return msg.get("result", {}).get("result", {}).get("value")

    await ev("(() => { if (!location.hash.includes('/agents')) location.hash = '#/agents'; return location.hash; })()")
    boot = None
    for k in range(10):
        st = await ev(STATE_JS)
        print(f"[t+{k * 10}s] {json.dumps(st, ensure_ascii=False)[:600]}")
        if isinstance(st, dict) and st.get("ta", 0) > 0:
            print("TEXTAREA OK")
            break
        if boot is None and k >= 1:
            boot = await ev(BOOTSTRAP_JS, timeout=60)
            print("bootstrap:", str(boot)[:400])
        await asyncio.sleep(10)
    await ws.close()
    shutdown_own(tag, ports)
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
