# -*- coding: utf-8 -*-
"""DIAGNOSTIC ONLY: store shape + apiServer.getStatus (apiKey redacted)."""
import asyncio
import json
import urllib.request

from websockets.asyncio.client import connect

CDP = "http://127.0.0.1:9391"
JS = r"""
(async () => {
  const out = {};
  const s = window.store.getState();
  out.top_keys = Object.keys(s);
  out.runtime_keys = s.runtime ? Object.keys(s.runtime) : null;
  out.chat_keys = s.runtime && s.runtime.chat ? Object.keys(s.runtime.chat) : null;
  out.chat = s.runtime && s.runtime.chat ? JSON.parse(JSON.stringify(s.runtime.chat)) : null;
  out.settings_keys = s.settings ? Object.keys(s.settings).filter(k => /madoka|api|port|eureka/i.test(k)) : null;
  out.api_mode = s.runtime && s.runtime.apiServer ? Object.keys(s.runtime.apiServer) : null;
  try {
    const st = await window.api.apiServer.getStatus();
    out.getStatus = st ? {
      running: st.running, port: st.port, config_port: st.config && st.config.port,
      keys: Object.keys(st), config_keys: st.config ? Object.keys(st.config) : null,
      apiKey_present: !!(st.config && st.config.apiKey)
    } : null;
  } catch (e) { out.getStatus_err = String(e); }
  try { out.apiServerActualPort = s.runtime ? s.runtime.apiServerActualPort : null; } catch (e) {}
  return out;
})()
"""


async def main():
    info = json.loads(urllib.request.urlopen(CDP + "/json/list", timeout=5).read())
    page = next(p for p in info if p.get("type") == "page" and "5231" in (p.get("url") or ""))
    async with connect(page["webSocketDebuggerUrl"], open_timeout=5, max_size=8 << 20) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": JS, "returnByValue": True, "awaitPromise": True}}))
        while True:
            m = json.loads(await asyncio.wait_for(ws.recv(), timeout=10))
            if m.get("id") == 1:
                v = m.get("result", {}).get("result", {})
                print(json.dumps(v.get("value", m), ensure_ascii=False, indent=2)[:4000])
                return


asyncio.run(main())
