# -*- coding: utf-8 -*-
"""e6c · V4.3 live 对照勘察（只读）：双块残留 topic 复查 + 核侧可达性。

前批结论：全库 3 个双块残留 topic 的核侧 404 不可载 ⇒ 数据性不可达。
本脚本在新实例（23:0x 起，同 userData）复核：
  1) Dexie message_blocks 全量扫：按 childSessionId 分组找 >1 块的双块残留；
  2) 每个残留 childSessionId → agents.db 映射核 id → GET :4096/session/{kid} + /message
     记录 HTTP 状态（404 = 核侧不可载证据）；
  3) 若有核侧可达的双块样本 ⇒ 采集 DOM 锚计数（同 block id 主/子视图渲染一次）对照数据。
零写入、零 UI 驱动、零进程操作。产出 e6c_v43_scan.json。
"""
import asyncio
import json
import os
import sqlite3
import sys
import time
import urllib.request
import urllib.error

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "f16_live")))
from e1_cdp_lib import connect_page, log  # noqa: E402

CORE = "http://127.0.0.1:4096"
AGENTS_DB = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")

DEXIE_DUP_SCAN_JS = r"""(async () => {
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
      const rq = store.getAll(); rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
    });
    const subs = (all || []).filter(b => b && b.type === 'subagent');
    const byChild = {};
    for (const b of subs) {
      const cid = b.childSessionId || null;
      if (!cid) continue;
      byChild[cid] = byChild[cid] || [];
      byChild[cid].push({ id: b.id, status: b.status, messageId: b.messageId,
                          topicId: (b.metadata && b.metadata.topicId) || null,
                          createdAt: b.createdAt, decision: (b.decision || '').slice(0, 24) });
    }
    const dups = {};
    for (const [cid, arr] of Object.entries(byChild)) {
      if (arr.length > 1) dups[cid] = arr;
    }
    return { ok: true, subagentTotal: subs.length, withChild: Object.keys(byChild).length,
             dupChildren: Object.keys(dups).length, dups };
  } catch (e) { return { ok: false, reason: 'scan-fail:' + e }; }
})()"""


def kernel_probe(kernel_id):
    out = {"kernel_id": kernel_id}
    for name, path in (("session", f"/session/{kernel_id}"), ("messages", f"/session/{kernel_id}/message")):
        try:
            with urllib.request.urlopen(f"{CORE}{path}", timeout=6) as r:
                body = r.read()
                out[name] = {"http": r.status, "bytes": len(body)}
                if name == "messages":
                    try:
                        out[name]["n"] = len(json.loads(body))
                    except Exception:
                        pass
        except urllib.error.HTTPError as e:
            out[name] = {"http": e.code}
        except Exception as e:  # noqa: BLE001
            out[name] = {"err": str(e)[:100]}
    return out


async def main():
    doc = {"case": "e6c_v43_scan", "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    async with connect_page() as cdp:
        doc["S1_cdp"] = await cdp.eval_js("1+1") == 2
        scan = await cdp.eval_js(DEXIE_DUP_SCAN_JS)
        doc["dexie_scan"] = scan
        if not scan.get("ok"):
            doc["verdict"] = "当前不可判定（Dexie 扫描失败）"
            return doc
        dups = scan.get("dups") or {}
        doc["dup_topics"] = sorted({(arr[0].get("topicId") or "?") for arr in dups.values()})
        # 核侧可达性
        c = sqlite3.connect(AGENTS_DB)
        rows = {r[0]: r[1] for r in c.execute("SELECT id, agent_session_id FROM sessions WHERE agent_session_id IS NOT NULL")}
        c.close()
        probes = {}
        for cid in dups:
            kid = rows.get(cid)
            probes[cid] = {"kernel_id": kid, "blocks": dups[cid],
                           "kernel": kernel_probe(kid) if kid else {"note": "无 agents.db 映射"}}
        doc["kernel_probes"] = probes
        reachable = [cid for cid, p in probes.items()
                     if isinstance(p.get("kernel"), dict) and p["kernel"].get("messages", {}).get("http") == 200]
        doc["summary"] = {
            "dup_children": len(dups),
            "kernel_reachable": len(reachable),
            "kernel_404": sum(1 for p in probes.values()
                              if isinstance(p.get("kernel"), dict) and p["kernel"].get("messages", {}).get("http") == 404),
        }
        if not dups:
            doc["verdict"] = "无双块残留 ⇒ V4.3 live 对照无对象（当前不可判定·无样本）"
        elif not reachable:
            doc["verdict"] = "当前不可判定（双块残留核侧全不可载——数据性 404，同前批结论）"
        else:
            doc["verdict"] = f"可采集：{len(reachable)} 个双块子会话核侧可达"
    return doc


if __name__ == "__main__":
    d = asyncio.run(main())
    out = os.path.join(HERE, "e6c_v43_scan.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=str)
    log(f"written {out}")
    print(json.dumps({k: d.get(k) for k in ("summary", "dup_topics", "verdict")}, ensure_ascii=False, indent=1))
