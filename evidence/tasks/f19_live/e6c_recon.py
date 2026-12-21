# -*- coding: utf-8 -*-
"""e6c 勘察：当前实例（23:0x 起）restored 构造可行性三方对照。

只读：CDP store/Dexie + agents.db + 核 :4096/session。零进程操作。
产出：e6c_recon.json
"""
import asyncio
import json
import os
import sqlite3
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "f16_live")))

from e1_cdp_lib import connect_page, log  # noqa: E402

CORE = "http://127.0.0.1:4096"
AGENTS_DB = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
TASK_SIG = "subagent)"

DEXIE_SCAN_JS = r"""(async () => {
  const open = (name) => new Promise((res, rej) => {
    const rq = indexedDB.open(name);
    rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
  });
  let dbx;
  try { dbx = await open('CherryStudio'); } catch (e) { return { ok: false, reason: 'open-fail:' + e }; }
  try {
    const tx = dbx.transaction('message_blocks', 'readonly');
    const store = tx.objectStore('message_blocks');
    const all = await new Promise((res, rej) => {
      const rq = store.getAll();
      rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
    });
    const subs = (all || []).filter(b => b && b.type === 'subagent');
    const restored = subs.filter(b => (b.decision || '').startsWith('状态对账：历史会话重放'));
    const byTopic = {};
    for (const b of subs) {
      const t = (b.metadata && b.metadata.topicId) || 'NO_TOPIC';
      byTopic[t] = byTopic[t] || { total: 0, restored: 0, statuses: {}, restoredStatuses: {} };
      byTopic[t].total += 1;
      byTopic[t].statuses[b.status] = (byTopic[t].statuses[b.status] || 0) + 1;
    }
    for (const b of restored) {
      const t = (b.metadata && b.metadata.topicId) || 'NO_TOPIC';
      byTopic[t].restored += 1;
      byTopic[t].restoredStatuses[b.status] = (byTopic[t].restoredStatuses[b.status] || 0) + 1;
    }
    const restoredBlocks = restored.map(b => ({
      id: b.id, status: b.status, childSessionId: b.childSessionId || null,
      topicId: (b.metadata && b.metadata.topicId) || null,
      createdAt: b.createdAt, decision: (b.decision || '').slice(0, 30)
    }));
    return { ok: true, subagentTotal: subs.length, restoredTotal: restored.length, byTopic, restoredBlocks };
  } catch (e) {
    return { ok: false, reason: 'scan-fail:' + e };
  }
})()"""

GET_ACTIVE_JS = r"""(() => {
  const st = window.store.getState();
  const chat = (st.runtime && st.runtime.chat) || {};
  return { agentId: chat.activeAgentId, sessionId: chat.activeSessionIdMap[chat.activeAgentId] || null,
           hash: location.hash, onboarding: localStorage.getItem('onboarding-completed') };
})()"""

STORE_BLOCKS_JS = r"""(() => {
  const st = window.store.getState();
  const out = [];
  for (const b of Object.values(st.messageBlocks.entities || {})) {
    if (b && b.type === 'subagent') {
      out.push({ id: b.id, status: b.status, childSessionId: b.childSessionId || null,
                 decision: (b.decision || '').slice(0, 30),
                 topicId: (b.metadata && b.metadata.topicId) || null, createdAt: b.createdAt });
    }
  }
  return out;
})()"""


def kernel_sessions():
    with urllib.request.urlopen(f"{CORE}/session", timeout=8) as r:
        return json.loads(r.read())


def agents_rows():
    c = sqlite3.connect(AGENTS_DB)
    rows = list(c.execute(
        "SELECT id, agent_session_id, agent_id, name, updated_at FROM sessions"))
    c.close()
    return rows


async def main():
    doc = {"case": "e6c_recon", "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    rows = agents_rows()
    row_by_kernel = {r[1]: r for r in rows if r[1]}
    doc["agents_db"] = {"total": len(rows), "with_kernel": len(row_by_kernel)}

    sessions = kernel_sessions()
    doc["kernel_total"] = len(sessions)
    # 核时间范围（判定本实例窗）
    ts_list = [s.get("time", {}).get("created") for s in sessions if isinstance(s.get("time"), dict)]
    doc["kernel_time_range"] = [min(ts_list), max(ts_list)] if ts_list else None

    children = []
    for s in sessions:
        pid = s.get("parentID") or s.get("parent_id")
        title = s.get("title") or ""
        if pid and TASK_SIG in title:
            children.append({
                "id": s.get("id"), "parent": pid, "title": title[:60],
                "agent": s.get("agent"),
                "created": (s.get("time") or {}).get("created"),
                "parent_row": (row_by_kernel.get(pid) or [None])[0],
            })
    doc["task_children_total"] = len(children)
    with_row = [c for c in children if c["parent_row"]]
    doc["task_children_with_activatable_parent"] = len(with_row)

    # 按父聚合，列候选父（有 cherry 行 ⇒ 可激活）
    by_parent = {}
    for c in with_row:
        by_parent.setdefault(c["parent"], {"row": c["parent_row"], "children": []})
        by_parent[c["parent"]]["children"].append({"id": c["id"], "title": c["title"], "created": c["created"]})
    doc["candidate_parents"] = [
        {"parent_kernel": k, "row": v["row"], "n_children": len(v["children"]),
         "children": sorted(v["children"], key=lambda x: x["created"] or 0)}
        for k, v in sorted(by_parent.items(), key=lambda kv: -len(kv[1]["children"]))
    ]

    async with connect_page() as cdp:
        doc["cdp_roundtrip"] = await cdp.eval_js("1+1") == 2
        doc["active"] = await cdp.eval_js(GET_ACTIVE_JS)
        dex = await cdp.eval_js(DEXIE_SCAN_JS)
        doc["dexie"] = dex
        doc["store_subagent_blocks"] = await cdp.eval_js(STORE_BLOCKS_JS)
        doc["has_kernel_api"] = await cdp.eval_js(
            "(() => ({kernel: !!(window.api && window.api.kernel && window.api.kernel.ensureReady),"
            " blackbox: !!(window.api && window.api.blackbox)}))()")

    out = os.path.join(HERE, "e6c_recon.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1, default=str)
    log(f"written {out}")
    print(json.dumps({k: doc[k] for k in ("agents_db", "kernel_total", "task_children_total",
                                           "task_children_with_activatable_parent", "active",
                                           "has_kernel_api")}, ensure_ascii=False, indent=1))
    print("candidate_parents:", len(doc["candidate_parents"]))
    for p in doc["candidate_parents"][:8]:
        print(" ", p["parent_kernel"], p["row"], "n=", p["n_children"])


if __name__ == "__main__":
    asyncio.run(main())
