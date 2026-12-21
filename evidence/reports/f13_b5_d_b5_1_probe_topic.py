# -*- coding: utf-8 -*-
"""D-B5-1 探针10：Dexie 块 metadata.topicId vs 当前 topicId 匹配 + 首屏消息块挂载实况。"""
import asyncio
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import cdp_eval  # noqa: E402

PROBE = r"""
(async () => {
  // 1) Dexie 全量 SUBAGENT 块的 topicId 分布
  function readBlocks(name) {
    return new Promise((resolve) => {
      const req = indexedDB.open(name);
      req.onsuccess = () => {
        const db = req.result;
        if (!db.objectStoreNames.contains('message_blocks')) { resolve([]); return; }
        const all = db.transaction('message_blocks','readonly').objectStore('message_blocks').getAll();
        all.onsuccess = () => {
          const sub = (all.result||[]).filter(r => String(r.type||'').toLowerCase().includes('subagent'));
          resolve(sub.map(r => ({ id: String(r.id).slice(0,8), topicId: r.metadata && r.metadata.topicId,
            msgId: String(r.messageId||'').slice(0,10), status: r.status,
            created: r.createdAt, child: String(r.childSessionId||'').slice(0,12) })));
          db.close();
        };
      };
      req.onerror = () => resolve([]);
    });
  }
  const dbs = await indexedDB.databases();
  let blocks = [];
  for (const n of dbs.map(d=>d.name).filter(n=>n&&n.includes('Cherry'))) {
    const rows = await readBlocks(n);
    if (rows.length) { blocks = rows; break; }
  }
  // 2) messages 表里的合成消息（当前 topic）与 blocks 数组
  function readMsgs(name) {
    return new Promise((resolve) => {
      const req = indexedDB.open(name);
      req.onsuccess = () => {
        const db = req.result;
        if (!db.objectStoreNames.contains('messages')) { resolve([]); return; }
        const all = db.transaction('messages','readonly').objectStore('messages').getAll();
        all.onsuccess = () => {
          resolve((all.result||[]).slice(-8).map(m => ({ id: String(m.id).slice(0,10),
            topic: m.topicId, role: m.role, nBlocks: (m.blocks||[]).length })));
          db.close();
        };
        req.onerror = () => resolve([]);
      };
    });
  }
  let msgs = [];
  for (const n of dbs.map(d=>d.name).filter(n=>n&&n.includes('Cherry'))) {
    const rows = await readMsgs(n);
    if (rows.length) { msgs = rows; break; }
  }
  return JSON.stringify({ subBlocks: blocks.slice(-6), recentMsgs: msgs });
})()"""


async def main():
    print(await cdp_eval(PROBE))

asyncio.run(main())
