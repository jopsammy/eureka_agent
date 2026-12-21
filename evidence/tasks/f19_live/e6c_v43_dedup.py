# -*- coding: utf-8 -*-
"""e6c · Task6：V4.3 去重对照采集——双块残留 topic 的 store 层（经 E4 数据源去重）vs Dexie 层（原始残留）对照。
  判据：激活 topic 后，store 面每 childSessionId ≤1 块 而 Dexie 面同 child ≥2 块 ⇒ 去重证据 GREEN；
        store 面仍 ≥2 ⇒ 去重未生效（RED 实见）。附 DOM delegated-block 计数（虚拟化为辅证）。
  红先证：RED 断言「Dexie 双块 topic 在 store 面也全部 ≥2」⇒ 若去重生效则期望 AssertionError。
"""
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "f16_live")))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "f16_live", "pw_probe")))
from pw_lib import pw_connect, ev, log  # noqa: E402
from e5_case_lib import _assert, expect_assert, record  # noqa: E402

TOPICS = {
    "oy505msi7": "agent-session:session_1790739802504_oy505msi7",
    "fzau9goz9": "agent-session:session_1790701355708_fzau9goz9",
    "sdseqj234": "agent-session:session_1791118518465_sdseqj234",  # 对照：今日 backfill 后含同 child 多块
}
SIDS = {k: v.split(":", 1)[1] for k, v in TOPICS.items()}

ACTIVATE_JS = r"""(() => { const st = window.store.getState(); const c = st.runtime.chat;
  if (c.activeSessionIdMap[c.activeAgentId] === __SID__) return 'already';
  window.store.dispatch({ type: 'runtime/setActiveSessionIdAction',
    payload: { agentId: c.activeAgentId, sessionId: __SID__ } });
  return 'dispatched'; })()"""

COMPARE_JS = r"""(async () => {
  const topic = __TOPIC__;
  const open = (name) => new Promise((res, rej) => {
    const rq = indexedDB.open(name);
    rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
  });
  const dbx = await open('CherryStudio');
  const all = await new Promise((res, rej) => {
    const rq = dbx.transaction('message_blocks', 'readonly').objectStore('message_blocks').getAll();
    rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
  });
  const group = (arr) => { const m = {}; for (const b of arr) {
    const k = b.childSessionId || '?'; (m[k] = m[k] || []).push({ id: b.id.slice(0, 30), status: b.status }); } return m; };
  const dex = (all || []).filter(b => b && b.type === 'subagent' && (b.metadata && b.metadata.topicId) === topic);
  const st = window.store.getState();
  const store = [];
  for (const b of Object.values(st.messageBlocks.entities || {})) {
    if (b && b.type === 'subagent' && (b.metadata && b.metadata.topicId) === topic) {
      store.push({ id: b.id, status: b.status, childSessionId: b.childSessionId || null });
    }
  }
  return { dexie: group(dex), store: group(store),
           dom: { delegated_blocks: document.querySelectorAll('[data-gov-block="delegated-block"]').length,
                  groups: document.querySelectorAll('[data-gov-block="delegation-group"]').length,
                  entries: document.querySelectorAll('[data-delegation-role]').length } };
})()"""


async def main():
    doc = {"case": "e6c_v43_dedup", "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "evidence": [], "topics": {}}
    evd = doc["evidence"]
    async with pw_connect() as w:
        for tag, sid in SIDS.items():
            await ev(w.page, ACTIVATE_JS.replace("__SID__", json.dumps(sid)))
            await asyncio.sleep(10)
            r = await ev(w.page, COMPARE_JS.replace("__TOPIC__", json.dumps(TOPICS[tag])), timeout_ms=20000)
            doc["topics"][tag] = r
            log(f"{tag}: dexie={ {k[-8:]: len(v) for k, v in r['dexie'].items()} } "
                f"store={ {k[-8:]: len(v) for k, v in r['store'].items()} } dom={r['dom']}")

    # 判定：存在至少一个 child 满足 Dexie≥2 且 store≤1 ⇒ 去重生效证据
    dedup_hits, dedup_miss = {}, {}
    for tag, r in doc["topics"].items():
        for cid, dblks in r["dexie"].items():
            s_n = len(r["store"].get(cid, []))
            d_n = len(dblks)
            if d_n >= 2:
                (dedup_hits if s_n <= 1 else dedup_miss).setdefault(tag, []).append(
                    {"child": cid[-12:], "dexie": d_n, "store": s_n})
    doc["dedup_hits"] = dedup_hits
    doc["dedup_miss"] = dedup_miss

    g = record(evd, "①GREEN(V4.3 去重对照·Dexie 双块在 store 面收敛为1)",
               [("存在双块样本", bool(dedup_hits or dedup_miss)),
                ("全部双块样本 store≤1", bool(dedup_hits) and not dedup_miss)],
               key_numbers={"hits": dedup_hits, "miss": dedup_miss})
    r1 = expect_assert(
        lambda: _assert(bool(dedup_miss) and not dedup_hits,
                        "counterfactual held: store 面也保留双块（去重未生效）"),
        "②RED反事实(断言store面双块未去重)", evd)
    doc["i8_steps"] = {"1_green": bool(g), "2_red": bool(r1)}
    doc["overall"] = bool(g and r1)
    doc["verdict"] = "GREEN" if doc["overall"] else "见分项"
    with open(os.path.join(HERE, "e6c_v43_dedup.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: doc.get(k) for k in ("overall", "verdict", "dedup_hits", "dedup_miss")},
                     ensure_ascii=False, indent=1))
    return doc


if __name__ == "__main__":
    asyncio.run(main())
