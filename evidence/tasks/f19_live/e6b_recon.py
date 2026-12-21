# -*- coding: utf-8 -*-
"""F19 Task6 补跑批（e6b）· 勘道——核窗/Dexie restored/子会话核可达性/i18n 词表。

三块场景构造的依据采集（纯只读观测）：
  A. 核 GET /session 窗口画像（含 parentID 关系、时间分布）；
  B. agents.db 行id→核id 映射 + parent 关系；
  C. Dexie restored 族块 byTopic（含每块 status 明细）；
  D. 每个 restored 子会话的核可达性分类：succeeded(消息面代理)/failed/empty/404；
  E. i18n 四桶词表精确词核验（zh-cn.json）。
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
F16 = os.path.abspath(os.path.join(HERE, "..", "f16_live"))
sys.path.insert(0, F16)

from e1_cdp_lib import connect_page, log  # noqa: E402
from e1_r1_live_red2 import DEXIE_SCAN_JS, AGENTS_DB, CORE, row_to_kernel_map  # noqa: E402

I18N = os.path.expandvars(
    r"D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\i18n\locales\zh-cn.json")


def kernel_sessions():
    with urllib.request.urlopen(f"{CORE}/session", timeout=8) as r:
        return json.loads(r.read())


def kernel_msg_probe(kernel_id):
    try:
        with urllib.request.urlopen(f"{CORE}/session/{kernel_id}/message", timeout=6) as r:
            data = json.loads(r.read())
        msgs = data if isinstance(data, list) else (data.get("messages") or [])
        info = {"msg_count": len(msgs)}
        last_role, last_text_len = None, 0
        for m in reversed(msgs):
            role = (m.get("info") or m).get("role") or (m.get("info") or m).get("type")
            if role == "assistant":
                txt = json.dumps(m, ensure_ascii=False)
                last_role, last_text_len = "assistant", len(txt)
                break
        info.update(last_assistant_len=last_text_len)
        return info
    except urllib.error.HTTPError as e:
        return {"http": e.code}
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:100]}


def i18n_words():
    with open(I18N, encoding="utf-8") as f:
        data = json.load(f)
    out = {}
    def walk(node, path):
        if isinstance(node, dict):
            for k, v in node.items():
                walk(v, path + "." + k)
        elif isinstance(node, str):
            for kw in ("委派", "历史重放"):
                if kw in node:
                    out[path] = node
    walk(data, "")
    return out


async def main():
    doc = {"case": "e6b_recon", "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    # A. 核窗画像
    ks = kernel_sessions()
    doc["kernel_window"] = {
        "count": len(ks),
        "time_range": [min(s.get("time", {}) .get("created", 0) for s in ks),
                       max(s.get("time", {}).get("created", 0) for s in ks)] if ks else [],
        "with_parent": sum(1 for s in ks if s.get("parentID")),
        "sample_latest": [{"id": s.get("id"), "title": (s.get("title") or "")[:40],
                           "parentID": s.get("parentID"),
                           "time": s.get("time", {}).get("created")}
                          for s in sorted(ks, key=lambda s: s.get("time", {}).get("created", 0))[-12:]],
    }
    # B. agents.db 映射（行id→核id）+ 亲子关系
    r2k = row_to_kernel_map()
    try:
        c = sqlite3.connect(AGENTS_DB)
        rows = list(c.execute("SELECT id, parent_session_id, agent_session_id, title FROM sessions"))
        c.close()
    except Exception as e:  # noqa: BLE001
        rows = []
        doc["agents_db_error"] = str(e)[:200]
    sess = {r[0]: {"parent": r[1], "kernel": r[2], "title": (r[3] or "")[:40]} for r in rows}
    doc["agents_db"] = {"rows": len(rows), "with_kernel": len(r2k)}

    kernel_ids_in_window = {s.get("id") for s in ks}

    # C+D. Dexie restored 块 + 子会话核可达性
    async with connect_page() as cdp:
        dex = await cdp.eval_js(DEXIE_SCAN_JS)
        doc["dexie_scan"] = dex
        # 每个含 restored 块的 topic 的子会话明细（直接读 store 镜像太窄，用 Dexie 块级明细）
        detail = await cdp.eval_js(r"""(async () => {
          const open = (name) => new Promise((res, rej) => {
            const rq = indexedDB.open(name);
            rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
          });
          const dbx = await open('CherryStudio');
          const tx = dbx.transaction('message_blocks', 'readonly');
          const all = await new Promise((res, rej) => {
            const rq = tx.objectStore('message_blocks').getAll();
            rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
          });
          const subs = (all || []).filter(b => b && b.type === 'subagent');
          const restored = subs.filter(b => (b.decision || '').startsWith('状态对账：历史会话重放'));
          return {
            subagentTotal: subs.length,
            restoredTotal: restored.length,
            blocks: restored.map(b => ({
              id: b.id, status: b.status, childSessionId: b.childSessionId || null,
              topicId: (b.metadata && b.metadata.topicId) || null,
              createdAt: b.createdAt, updatedAt: b.updatedAt || null })),
            nonRestoredByStatus: subs.filter(b => !(b.decision||'').startsWith('状态对账：历史会话重放'))
              .reduce((m, b) => { m[b.status] = (m[b.status]||0)+1; return m; }, {}),
          };
        })()""")
        doc["dexie_detail"] = detail
    # 子会话核可达性（restored 块的 childSessionId）
    child_cls = {}
    for b in (detail.get("blocks") or []):
        cid = b.get("childSessionId")
        if not cid or cid in child_cls:
            continue
        kid = r2k.get(cid)
        if not kid:
            child_cls[cid] = {"kernel": None, "cls": "no-mapping"}
            continue
        probe = kernel_msg_probe(kid)
        if probe.get("http") == 404:
            cls = "kernel-404"
        elif probe.get("error"):
            cls = "kernel-err"
        elif probe.get("msg_count") and (probe.get("last_assistant_len") or 0) > 40:
            cls = "succeeded-proxy"
        else:
            cls = "reachable-noterminal"
        child_cls[cid] = {"kernel": kid, **probe, "cls": cls, "in_window": kid in kernel_ids_in_window}
    doc["restored_children_classification"] = child_cls

    # 亲子对画像（在窗内的核会话的 parent 关系 + 对应 cherry 行）
    k2row = {v.get("kernel"): (rid, v) for rid, v in sess.items() if v.get("kernel")}
    fam = []
    for s in ks:
        pid = s.get("parentID")
        if not pid:
            continue
        row = k2row.get(s.get("id"))
        fam.append({"child_kernel": s.get("id"), "child_title": (s.get("title") or "")[:30],
                    "parent_kernel": pid, "child_row": row[0] if row else None,
                    "parent_row": k2row.get(pid, (None, None))[0]})
    doc["kernel_families"] = fam[-15:]
    # E. i18n 词表
    doc["i18n_subagent_words"] = i18n_words()
    out = os.path.join(HERE, "e6b_recon.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: doc.get(k) for k in (
        "kernel_window", "dexie_scan", "restored_children_classification",
        "kernel_families", "i18n_subagent_words")}, ensure_ascii=False, indent=1)[:4000])


if __name__ == "__main__":
    asyncio.run(main())
