# -*- coding: utf-8 -*-
"""D-B5-1 探针12：Dexie SUBAGENT 块 type 字段精确值（大小写敏感比较的输入）。"""
import asyncio
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import cdp_eval  # noqa: E402

PROBE = r"""
(async () => {
  function read(name) {
    return new Promise((resolve) => {
      const req = indexedDB.open(name);
      req.onsuccess = () => {
        const db = req.result;
        if (!db.objectStoreNames.contains('message_blocks')) { resolve(null); return; }
        const all = db.transaction('message_blocks','readonly').objectStore('message_blocks').getAll();
        all.onsuccess = () => { resolve((all.result||[]).map(r => ({type: r.type, meta: r.metadata && typeof r.metadata}))); db.close(); };
      };
      req.onerror = () => resolve(null);
    });
  }
  const dbs = await indexedDB.databases();
  for (const n of dbs.map(d=>d.name).filter(n=>n&&n.includes('Cherry'))) {
    const rows = await read(n);
    if (rows) {
      const types = {};
      for (const r of rows) { types[JSON.stringify(r.type)] = (types[JSON.stringify(r.type)]||0)+1; }
      return JSON.stringify({ total: rows.length, types });
    }
  }
  return '[]';
})()"""


async def main():
    print(await cdp_eval(PROBE))

asyncio.run(main())
