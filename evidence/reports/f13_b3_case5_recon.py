# -*- coding: utf-8 -*-
"""案组2 案5 前置只读侦察：核会话字段/UI 现状/agents.db/生产账本。零写入。"""
import asyncio
import json
import os
import sqlite3
import urllib.request

import websockets

CORE = "http://127.0.0.1:4096"
DB = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
STORE = r"d:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl"

print("== 核 /session 字段结构（最新 2 条）==")
lst = json.loads(urllib.request.urlopen(CORE + "/session", timeout=10).read())
print("count:", len(lst))
for s in lst[:2]:
    print(json.dumps({k: (str(v)[:60] if not isinstance(v, (int, float, bool)) else v)
                      for k, v in s.items()}, ensure_ascii=False))

print("\n== agents.db sessions 表（最新 5 行 + 统计）==")
con = sqlite3.connect(DB)
cur = con.cursor()
print("total:", cur.execute("select count(*) from sessions").fetchone()[0])
for r in cur.execute("select id,name,agent_session_id,parent_session_id,updated_at from sessions order by updated_at desc limit 5"):
    print(" ", str(r[2])[:34], "|", str(r[1])[:24], "| parent:", str(r[3])[:20], "| upd:", str(r[4])[:19])
print("columns:", [d[0] for d in cur.execute("select * from sessions limit 1").description])
con.close()

print("\n== 生产 submission 账本 ==")
if os.path.exists(STORE):
    with open(STORE, encoding="utf-8") as f:
        lines = [l for l in f if l.strip()]
    print("path:", STORE, "| lines:", len(lines))
    if lines:
        ev = json.loads(lines[-1])
        print("last event keys:", sorted(ev.keys()))
        print("last:", json.dumps(ev, ensure_ascii=False)[:300])
else:
    print("NOT FOUND:", STORE)


print("\n== UI 现状（CDP）==")
VIEW = r"""
(() => {
  const ta = document.querySelector('textarea');
  const msgs = [...document.querySelectorAll('[class*="message" i]')].length;
  const gn = [...document.querySelectorAll('*')].filter(el => /GN-004/i.test(el.textContent || '') && el.children.length === 0).length;
  return JSON.stringify({hash: location.hash, ta: !!ta, msgNodes: msgs, gnTextLeaves: gn, bodyLen: (document.body.innerText||'').length});
})()"""


async def main():
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=5).read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=16 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": VIEW, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                print("ui:", json.dumps(m["result"]["result"].get("value"), ensure_ascii=False))
                return


asyncio.run(main())
