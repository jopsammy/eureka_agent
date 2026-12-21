# -*- coding: utf-8 -*-
"""e6c 探针3：dump PB/PC 两 topic 当前 Dexie 全部 subagent 块全字段（backfill 合并行为分析）。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "f16_live")))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "f16_live", "pw_probe")))
from pw_lib import pw_connect, ev  # noqa: E402

TOPICS = ["agent-session:session_1791118518465_sdseqj234",
          "agent-session:session_1791118334849_sz8dl5wz1"]

JS = r"""(async () => {
  const topics = __TOPICS__;
  const open = (name) => new Promise((res, rej) => {
    const rq = indexedDB.open(name);
    rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
  });
  const dbx = await open('CherryStudio');
  const all = await new Promise((res, rej) => {
    const rq = dbx.transaction('message_blocks', 'readonly').objectStore('message_blocks').getAll();
    rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
  });
  const out = {};
  for (const t of topics) {
    out[t] = (all || []).filter(b => b && b.type === 'subagent' && (b.metadata && b.metadata.topicId) === t)
      .map(b => ({ id: b.id, status: b.status, childSessionId: b.childSessionId || null,
                   createdAt: b.createdAt, updatedAt: b.updatedAt || null,
                   decision: (b.decision || '').slice(0, 46),
                   msgId: b.messageId, key: (b.metadata && b.metadata.key) || null,
                   dedupKey: (b.metadata && b.metadata.dedupKey) || null,
                   restoredFrom: (b.metadata && b.metadata.restoredFrom) || null }))
      .sort((a, b2) => String(a.createdAt).localeCompare(String(b2.createdAt)));
  }
  const st = window.store.getState();
  const storeOut = {};
  for (const t of topics) {
    storeOut[t] = [];
    for (const b of Object.values(st.messageBlocks.entities || {})) {
      if (b && b.type === 'subagent' && (b.metadata && b.metadata.topicId) === t) {
        storeOut[t].push({ id: b.id, status: b.status, createdAt: b.createdAt,
                           decision: (b.decision || '').slice(0, 46) });
      }
    }
  }
  return { dexie: out, store: storeOut };
})()"""


async def main():
    async with pw_connect() as w:
        r = await ev(w.page, JS.replace("__TOPICS__", json.dumps(TOPICS)), timeout_ms=20000)
        print(json.dumps(r, ensure_ascii=False, indent=1))
        out = os.path.join(HERE, "e6c_blocks_dump.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    asyncio.run(main())
