# -*- coding: utf-8 -*-
"""DIAGNOSTIC ONLY: renderer resource entries for :23391 + sessions.configuration sample."""
import asyncio
import json
import sqlite3
import urllib.request

from websockets.asyncio.client import connect

JS = """(async () => {
  const names = performance.getEntriesByType('resource').map(e => e.name);
  let st = null; try { st = window.store.getState(); } catch (e) {}
  return {entries_23391: names.filter(n => n.indexOf(':23391') >= 0).length,
          sample: names.filter(n => n.indexOf(':23391') >= 0).slice(0, 3),
          settings_api_port: (st && st.settings && st.settings.apiServer) ? st.settings.apiServer.port : null};
})()"""


async def main():
    info = json.loads(urllib.request.urlopen("http://127.0.0.1:9391/json/list", timeout=5).read())
    page = next(p for p in info if p.get("type") == "page" and "5231" in (p.get("url") or ""))
    async with connect(page["webSocketDebuggerUrl"], open_timeout=5, max_size=8 << 20) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {
            "expression": JS, "returnByValue": True, "awaitPromise": True}}))
        while True:
            m = json.loads(await asyncio.wait_for(ws.recv(), timeout=10))
            if m.get("id") == 1:
                print("RENDERER", json.dumps(m.get("result", {}).get("result", {}).get("value", m), ensure_ascii=False))
                break
    c = sqlite3.connect("file:D:/eureka_agent/test_reports/instances/dev-58/userData/Data/agents.db?mode=ro",
                        uri=True)
    c.row_factory = sqlite3.Row
    for r in c.execute("select id,name,source,configuration from sessions "
                       "where parent_session_id is not null order by rowid desc limit 6"):
        print("ROW", json.dumps(dict(r), ensure_ascii=False)[:400])


asyncio.run(main())
