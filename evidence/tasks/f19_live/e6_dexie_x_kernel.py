# -*- coding: utf-8 -*-
"""F19 Task6 E6 · Dexie 全量子代理块 × 核存活交叉（case3 目标会话重选）。"""
import asyncio
import json
import os
import sqlite3
import sys
import urllib.request
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")

from e1_cdp_lib import connect_page, log  # noqa: E402
from e1_r1_live_red2 import acquire_lock_cautious, AGENTS_DB  # noqa: E402
import e3_lock  # noqa: E402

JS = r"""(async () => {
  const open = (name) => new Promise((res, rej) => {
    const rq = indexedDB.open(name);
    rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
  });
  let dbx;
  try { dbx = await open('CherryStudio'); } catch (e) { return { ok: false, reason: 'open:' + e }; }
  try {
    const tx = dbx.transaction('message_blocks', 'readonly');
    const all = await new Promise((res, rej) => {
      const rq = tx.objectStore('message_blocks').getAll();
      rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
    });
    const subs = (all || []).filter(b => b && b.type === 'subagent');
    const byTopic = {};
    for (const b of subs) {
      const t = (b.metadata && b.metadata.topicId) || 'NO_TOPIC';
      byTopic[t] = byTopic[t] || [];
      byTopic[t].push({ id: b.id, child: b.childSessionId || null, status: b.status,
                        restored: (b.decision || '').startsWith('状态对账：历史会话重放'),
                        createdAt: b.createdAt });
    }
    return { ok: true, total: subs.length, byTopic };
  } catch (e) { return { ok: false, reason: 'scan:' + e }; }
})()"""


async def main():
    kern = json.loads(urllib.request.urlopen("http://127.0.0.1:4096/session", timeout=8).read())
    kern_ids = {s.get("id") for s in kern}
    c = sqlite3.connect(AGENTS_DB)
    rows = list(c.execute("SELECT id, agent_session_id FROM sessions WHERE agent_session_id IS NOT NULL"))
    c.close()
    r2k = {r[0]: r[1] for r in rows}

    if not acquire_lock_cautious("f19-task6-e6-dexie-x", expected_s=120)[0]:
        print("lock unavailable")
        return
    try:
        async with connect_page() as cdp:
            dex = await cdp.eval_js(JS)
    finally:
        e3_lock.release()
    if not dex.get("ok"):
        print(json.dumps(dex, ensure_ascii=False))
        return
    report = []
    for t, blocks in (dex.get("byTopic") or {}).items():
        sid = t.replace("agent-session:", "", 1) if t.startswith("agent-session:") else None
        kid = r2k.get(sid) if sid else None
        by_child = defaultdict(list)
        for b in blocks:
            if b.get("child"):
                by_child[b["child"]].append(b["id"])
        dups = {c2: v for c2, v in by_child.items() if len(v) > 1}
        report.append({
            "topic": t[:60], "session": sid, "kernel": (kid or "")[:24],
            "kernel_alive": bool(kid and kid in kern_ids),
            "n_blocks": len(blocks),
            "statuses": {s: sum(1 for b in blocks if b["status"] == s)
                         for s in {b["status"] for b in blocks}},
            "n_restored": sum(1 for b in blocks if b["restored"]),
            "dup_children": {c2: len(v) for c2, v in dups.items()},
        })
    report.sort(key=lambda r: (-r["n_blocks"], r["topic"]))
    for r in report:
        print(json.dumps(r, ensure_ascii=False))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "e6_dexie_x_kernel.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"ts": __import__("time").strftime("%Y-%m-%d %H:%M:%S"), "topics": report}, f, ensure_ascii=False, indent=1)
    print("written", out)


asyncio.run(main())
