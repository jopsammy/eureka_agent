# -*- coding: utf-8 -*-
"""R11 探针2：渲染层 Dexie message_blocks 只读取证（SUBAGENT 块真值）+ 思考块上下文。"""
import asyncio
import io
import json
import sys

sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

OUT = r"D:\eureka_agent\test_reports\f21\r11\probe2_dexie.json"

JS = r"""(async () => {
  const out = {};
  const dbs = await indexedDB.databases();
  out.dbNames = dbs.map(d => d.name);
  for (const d of dbs) {
    const name = d.name;
    if (!name) continue;
    let conn;
    try {
      conn = await new Promise((res, rej) => {
        const r = indexedDB.open(name);
        r.onsuccess = () => res(r.result);
        r.onerror = () => rej(r.error);
      });
    } catch (e) { continue; }
    const stores = [...conn.objectStoreNames];
    if (!stores.includes('message_blocks')) { conn.close(); continue; }
    out.db = name;
    out.stores = stores;
    const tx = conn.transaction('message_blocks', 'readonly');
    const req = tx.objectStore('message_blocks').getAll();
    const all = await new Promise((res, rej) => { req.onsuccess = () => res(req.result); req.onerror = () => rej(req.error); });
    conn.close();
    out.totalBlocks = all.length;
    const subs = all.filter(b => b && (b.type === 'SUBAGENT' || b.childSessionId));
    out.subagentBlocks = subs.map(b => ({
      id: String(b.id), type: b.type, status: b.status,
      decision: (b.decision || '').slice(0, 260),
      failureReason: b.failureReason || null,
      childSessionId: b.childSessionId || null,
      name: (b.subagent && (b.subagent.name || b.subagent.kind)) || null,
      task: (b.task || '').slice(0, 80),
      createdAt: b.createdAt, updatedAt: b.updatedAt,
      error: b.error ? String((b.error && b.error.message) || b.error).slice(0, 150) : null
    }));
    // 思考块（type THOUGHT/REASONING）统计
    const thought = all.filter(b => b && (b.type === 'THINKING' || b.type === 'THOUGHT' || String(b.type).toLowerCase().includes('think')));
    out.thoughtBlocks = thought.slice(-20).map(b => ({
      id: String(b.id), type: b.type, status: b.status,
      contentLen: (b.content || b.thinking || '').length,
      created: b.createdAt || b.created_at || null
    }));
    out.thoughtCount = thought.length;
    break;
  }
  // DOM：思考块上下文
  out.thoughtCtx = [...document.querySelectorAll('.message-thought-container')].map(c => {
    const msg = c.closest('[class*="message"]');
    let prev = '';
    let p = c.parentElement;
    for (let i = 0; i < 3 && p; i++) { prev = p.className ? String(p.className).slice(0, 80) : prev; p = p.parentElement; }
    return { msgCls: msg ? String(msg.className).slice(0, 100) : null, text: (c.textContent || '').slice(0, 50) };
  });
  return out;
})()"""


async def main():
    from e1_cdp_lib import connect_page
    async with connect_page() as cdp:
        res = await cdp.eval_js(JS, timeout=30)
    with io.open(OUT, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print("ok, subagent blocks:", len(res.get("subagentBlocks", [])), "thought:", res.get("thoughtCount"))


if __name__ == "__main__":
    asyncio.run(main())
