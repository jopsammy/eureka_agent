# -*- coding: utf-8 -*-
"""f13 B5 案29 补充采样：UI⑤判读深化——Dexie subagent 块差分（生产链）+ body 首屏回传形态。
判读口径（d_b5_1_fix）：subBlocks=0 可能是「块生产红」或「分页首屏不可达」（D-4 已知面）；
Dexie 差分区分两态。task 路径历史实证（案26）不产 Dexie 块——本案复证嵌套链同型。
用法：python test_reports/f13_b5_case29_dexie.py r1|r2|r3
"""
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b5_lib import cdp_eval_sync, deleg_count_dom, deleg_zone_dom, save, subagent_block_dom  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"

DEXIE = r"""
(async () => {
  const dbs = await indexedDB.databases();
  const has = dbs.map(d => d.name).filter(n => n && n.includes('Cherry'));
  function readBlocks(name) {
    return new Promise((resolve) => {
      const req = indexedDB.open(name);
      req.onsuccess = () => {
        const db = req.result;
        if (!db.objectStoreNames.contains('message_blocks')) { resolve({db:name, err:'no_store'}); return; }
        const st = db.transaction('message_blocks', 'readonly').objectStore('message_blocks');
        const all = st.getAll();
        all.onsuccess = () => {
          const rows = all.result || [];
          const sub = rows.filter(r => {
            const j = JSON.stringify(r);
            return j.includes('childSessionId') || String(r.type||'').toLowerCase().includes('subagent');
          });
          resolve({db: name, total: rows.length, subCount: sub.length,
                   tail: sub.slice(-5).map(r => ({type: r.type, child: r.childSessionId ||
                     (r.metadata && r.metadata.childSessionId), status: r.status ||
                     (r.metadata && r.metadata.status)}))});
          db.close();
        };
      };
      req.onerror = () => resolve({db:name, err:'open_err'});
    });
  }
  const out = [];
  for (const n of has) out.push(await readBlocks(n));
  return JSON.stringify(out);
})()"""

BODY = r"""
(() => { const b = document.body.innerText || '';
  return JSON.stringify({startupLine: b.includes('STARTUP.md'),
    weipaiDone: b.includes('委派已完成'), delegGroup: b.includes('Delegated'),
    hasEurekaItem: /委派\s*\(?\d/.test(b), len: b.length}); })()"""

rec = {"run": RUN,
       "dexie": cdp_eval_sync(DEXIE),
       "body": json.loads(cdp_eval_sync(BODY)),
       "block_dom": subagent_block_dom(),
       "count_dom": deleg_count_dom(),
       "zone": deleg_zone_dom()}
save(f"case29_d_b5_2_nest/{RUN}_dexie_ui.json", rec)
print("RUN", RUN)
print("dexie:", str(rec["dexie"])[:300])
print("body:", rec["body"])
print("block_dom:", json.dumps(rec["block_dom"], ensure_ascii=False)[:200])
print("zone.items:", json.dumps(((rec["zone"] or {}).get("items")) or [], ensure_ascii=False)[:300])
