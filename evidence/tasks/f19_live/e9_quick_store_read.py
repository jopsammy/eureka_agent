# -*- coding: utf-8 -*-
"""e9 quick store/Dexie read（只读）：核读 closure 两轮遗留块的当前状态与 Dexie 记录字段。

问题：
 Q1 主视图 L1 块（run1=22b12b81 / run2=6a0b693b）当前状态（writing 是否延迟收口）；
 Q2 run1 主 topic Dexie 计数 1→2（8f726204 是否 restored 重复落库、其 topicId 归属）；
 Q3 messages 面是否在场（R4a-3 占位检查依赖）。
零进程操作、零 LLM；证据 JSON 落 e9_quick_store_read_<stamp>.json。
"""
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
F16 = os.path.abspath(os.path.join(HERE, "..", "f16_live"))
sys.path.insert(0, F16)
sys.path.insert(0, os.path.join(F16, "pw_probe"))

from pw_lib import pw_connect, ev, log  # noqa: E402
from pw_e2lib import prepare  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402

STAMP = time.strftime("%Y%m%d_%H%M%S")
OUT = os.path.join(HERE, f"e9_quick_store_read_{STAMP}.json")

STORE_READ_JS = r"""(() => {
  const ids = __IDS__;
  const st = window.store.getState();
  const out = [];
  for (const id of ids) {
    const b = (st.messageBlocks.entities || {})[id];
    if (!b) { out.push({ id, present: false }); continue; }
    out.push({ id, present: true, type: b.type, status: b.status,
               childSessionId: b.childSessionId || null, messageId: b.messageId || null,
               decision: (b.decision || '').slice(0, 80),
               metadata: b.metadata || null, ref: b.ref || null });
  }
  const msgs = st.messages && st.messages.entities ? st.messages.entities : null;
  let topicHits = null;
  if (msgs) {
    topicHits = {};
    for (const id of ids) {
      const b = (st.messageBlocks.entities || {})[id];
      if (!b) continue;
      const m = msgs[b.messageId];
      topicHits[id] = m ? (m.topicId || null) : '(message absent)';
    }
  }
  return { blocks: out, messages_face: !!msgs,
           messages_count: msgs ? Object.keys(msgs).length : 0, topic_hits: topicHits };
})()"""

DEXIE_READ_JS = r"""(async () => {
  const open = (name) => new Promise((res, rej) => {
    const rq = indexedDB.open(name); rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
  });
  const dbx = await open('CherryStudio');
  const getAll = () => new Promise((res, rej) => {
    const rq = dbx.transaction('message_blocks', 'readonly').objectStore('message_blocks').getAll();
    rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
  });
  const all = (await getAll()) || [];
  const pick = (id) => { const b = all.find(x => x.id === id); return b ? { id: b.id, status: b.status,
    childSessionId: b.childSessionId || null, topicId: (b.metadata && b.metadata.topicId) || null,
    ref: b.ref || null, decision: (b.decision || '').slice(0, 60) } : { id, present: false }; };
  const topicOf = (t) => all.filter(b => b.type === 'subagent' && b.metadata && b.metadata.topicId === t).length;
  const subIds = all.filter(b => b.type === 'subagent').map(b => b.id);
  return { ok: true, picks: __IDS__.map(pick),
           counts: { run1_main: topicOf('agent-session:session_1791298543056_f6x9tf1xm'),
                     run2_main: topicOf('agent-session:session_1791299012285_hbypwpkyk'),
                     run2_L1: topicOf('agent-session:session_1791299027074_db4t9y8n3') },
           subagent_total: subIds.length };
})()"""


async def main():
    doc = {"case": "e9_quick_store_read", "ts_start": time.strftime("%Y-%m-%d %H:%M:%S")}
    ids = ["22b12b81-2576-4008-b7a7-a536db5f0d20", "6a0b693b-6685-4070-8965-dec744870347",
           "8f726204-993a-499d-a968-dd80d7346985", "5c13b424-15b8-478b-a0ff-95e26421a3bb",
           "a2c5774a-dbf2-4a37-a7de-07f1752127c4", "blk_subagent_session_1791298629507_0wx1dscz9"]
    async with cdp_lock("f19-e9-quick-read", expected_seconds=120):
        async with pw_connect() as w:
            page = w.page
            await prepare(page, require_target_session=False)
            doc["store"] = await ev(page, STORE_READ_JS.replace("__IDS__", json.dumps(ids)), timeout_ms=15000)
            doc["dexie"] = await ev(page, DEXIE_READ_JS.replace("__IDS__", json.dumps(ids)), timeout_ms=20000)
    doc["ts_end"] = time.strftime("%Y-%m-%d %H:%M:%S")
    json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    log(f"written {OUT}")
    print(json.dumps(doc, ensure_ascii=False, indent=1)[:4000])
    return doc


if __name__ == "__main__":
    asyncio.run(main())
