# -*- coding: utf-8 -*-
"""T9-I.1 修正版只读取证探针 v2（零注入）：E18 投影层同物双实体采样。

相对首派残留探针 f13_t9i_sample.py 的修正：
  1. role 提取缺陷修复：桥响应 body={data:[...]}, data 直接是列表；字段名是
     `type`（"user"/"assistant"）而非 `role`（首派全 null 的根因，结构证据
     = f13_t9i_probe_structure.json）。
  2. Dexie 盲区修复：首派只读 topics 表 messages 字段（全空）——本版先列
     objectStoreNames，再读 messages 表（若存在）按 topic 分组；kernel_message_map
     按 kernelMessageId 分组统计。
  3. 判定升级：面向 E18 四命题（user 双键 / assistant 双实体 / map 残留 /
     PROCESSING 残留），不再只是前缀分类。

禁止事项遵守：不起停任何进程；不发消息；仅读 GET / 只读 store / 只读 IndexedDB。
产出：test_reports/f13_t9i_duplicate_sample_v2.json
"""
import asyncio
import json
import sqlite3
import sys
from pathlib import Path

import requests
import websockets

BRIDGE = "http://127.0.0.1:8770"
CDP = "http://127.0.0.1:9333"
AGENTS_DB = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9i_duplicate_sample_v2.json")

UUID_RE = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"


def recent_sessions(limit=10):
    con = sqlite3.connect(AGENTS_DB)
    cur = con.cursor()
    rows = cur.execute(
        "SELECT id, agent_session_id, substr(name,1,40), updated_at "
        "FROM sessions WHERE agent_session_id IS NOT NULL AND agent_session_id != '' "
        "ORDER BY updated_at DESC LIMIT ?",
        (limit,),
    ).fetchall()
    con.close()
    return [
        {"cherry_session_id": r[0], "kernel_session_id": r[1], "name": r[2], "updated_at": r[3]} for r in rows
    ]


def kernel_truth(kernel_sid):
    """核真值：桥只读 GET。data 直接是列表，元素 {id, type, time, content}。"""
    try:
        resp = requests.get(f"{BRIDGE}/api/session/{kernel_sid}/message", timeout=30)
        body = resp.json()
        data = body.get("data") if isinstance(body, dict) else None
        if not isinstance(data, list):
            return {"http_status": resp.status_code, "error": f"data 非列表: {type(data).__name__}"}
        recs = []
        for it in data:
            if not isinstance(it, dict):
                continue
            recs.append({
                "id": it.get("id"),
                "role": it.get("type") or it.get("role"),  # 修正点①：字段名实为 type
                "created": (it.get("time") or {}).get("created"),
            })
        return {"http_status": resp.status_code, "records": recs}
    except Exception as e:  # noqa: BLE001
        return {"http_status": None, "error": repr(e)}


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页 target 未找到")


class Cdp:
    def __init__(self):
        self._id = 0

    async def __aenter__(self):
        self.ws = await websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024)
        return self

    async def __aexit__(self, *a):
        await self.ws.close()

    async def call(self, method, params=None, timeout=90):
        self._id += 1
        mid = self._id
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(await asyncio.wait_for(self.ws.recv(), timeout))
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"CDP error: {msg['error']}")
                return msg.get("result", {})

    async def eval(self, expr, timeout=120):
        res = await self.call(
            "Runtime.evaluate",
            {"expression": expr, "awaitPromise": True, "returnByValue": True, "timeout": timeout * 1000},
            timeout=timeout + 15,
        )
        if res.get("exceptionDetails"):
            raise RuntimeError("JS exception: " + json.dumps(res.get("exceptionDetails"), ensure_ascii=False)[:2000])
        return res.get("result", {}).get("value")


CHERRY_READ_JS = """
(async () => {
  // ---- 1. store 全量：所有 agent-session:* topic 的消息实体（不限于请求集） ----
  const storeScan = window.store ? (() => {
    const s = window.store.getState();
    const byTopic = s.messages.messageIdsByTopic || {};
    const out = {};
    for (const [t, ids] of Object.entries(byTopic)) {
      if (!t.startsWith('agent-session:') || !ids || ids.length === 0) continue;
      out[t] = ids.map(id => {
        const m = (s.messages.entities || {})[id] || {};
        return { id, role: m.role, status: m.status, createdAt: m.createdAt,
                 blocks: (m.blocks || []).slice(0, 12) };
      });
    }
    // PROCESSING 残留 / thinking 双块 / 同物形态
    const anomalies = { processingMessages: [], thinkingBlockSamples: [] };
    for (const [t, ids] of Object.entries(byTopic)) {
      if (!t.startsWith('agent-session:')) continue;
      for (const id of (ids || [])) {
        const m = (s.messages.entities || {})[id];
        if (!m) continue;
        if (m.role === 'assistant' && m.status && String(m.status).toUpperCase() === 'PROCESSING') {
          anomalies.processingMessages.push({ topicId: t, id, createdAt: m.createdAt });
        }
        if (m.role === 'assistant') {
          const tb = (m.blocks || []).map(bid => (s.messageBlocks.entities || {})[bid]).filter(Boolean)
            .filter(b => b.type === 'thinking');
          if (tb.length >= 2) anomalies.thinkingBlockSamples.push({ topicId: t, msgId: id, count: tb.length,
            ids: tb.map(b => b.id) });
        }
      }
    }
    return { topics: out, anomalies };
  })() : 'window.store-absent';

  // ---- 2. Dexie：列出全部 object store，读 messages 表（若有）+ kernel_message_map ----
  const dbRead = await new Promise((resolve) => {
    const req = indexedDB.databases ? indexedDB.databases() : Promise.resolve([]);
    Promise.resolve(req).then(dbs => {
      const cherry = (dbs || []).find(d => (d.name || '').includes('CherryStudio'));
      if (!cherry) { resolve('no-cherry-db'); return; }
      const open = indexedDB.open(cherry.name);
      open.onsuccess = () => {
        const db = open.result;
        const names = [...db.objectStoreNames];
        const out = { storeNames: names };
        let pending = [];
        const readStore = (name) => new Promise((res) => {
          try {
            const all = db.transaction([name], 'readonly').objectStore(name).getAll();
            all.onsuccess = () => res({ name, rows: all.result });
            all.onerror = () => res({ name, error: 'read-error' });
          } catch (e) { res({ name, error: String(e) }); }
        });
        // 优先读 messages / message 表（可能的名字），否则扫描含 message 字样的表（限量）
        const msgStores = names.filter(n => /message/i.test(n));
        pending = msgStores.map(n => readStore(n));
        Promise.all(pending).then(results => {
          out.messageStores = {};
          for (const r of results) {
            if (!r || r.error) { out.messageStores[r?.name] = r?.error; continue; }
            const rows = r.rows || [];
            // 每行可能是 {topicId/agentSessionId, message:[...]} 或 message 行本身
            const summary = rows.slice(0, 4000).map(row => {
              const tid = row.topicId || row.agentSessionId || row.sessionId || null;
              const arr = Array.isArray(row.messages) ? row.messages
                : Array.isArray(row.message) ? row.message : null;
              if (arr !== null) {
                return { topicId: tid, count: arr.length,
                  msgs: arr.slice(0, 30).map(m => ({ id: m.id, role: m.role, status: m.status,
                    createdAt: m.createdAt, blocks: (m.blocks || []).slice(0, 12) })) };
              }
              return { row: { id: row.id, topicId: tid, role: row.role, status: row.status,
                createdAt: row.createdAt, blocks: (row.blocks || []).slice(0, 12) } };
            });
            out.messageStores[r.name] = { total: rows.length, sampled: summary };
          }
          resolve(out);
        });
      };
      open.onerror = () => resolve('open-error');
    }).catch(e => resolve('databases-error: ' + String(e)));
  });

  // ---- 3. kernel_message_map 全量 ----
  const kmm = await new Promise((resolve) => {
    const req = indexedDB.databases ? indexedDB.databases() : Promise.resolve([]);
    Promise.resolve(req).then(dbs => {
      const cherry = (dbs || []).find(d => (d.name || '').includes('CherryStudio'));
      if (!cherry) { resolve('no-cherry-db'); return; }
      const open = indexedDB.open(cherry.name);
      open.onsuccess = () => {
        const db = open.result;
        if (![...db.objectStoreNames].includes('kernel_message_map')) { resolve('no-kmm'); return; }
        const all = db.transaction(['kernel_message_map'], 'readonly').objectStore('kernel_message_map').getAll();
        all.onsuccess = () => resolve((all.result || []).map(r => ({
          cherryMessageId: r.cherryMessageId, kernelMessageId: r.kernelMessageId,
          roundMessageId: r.roundMessageId, topicId: r.topicId, updatedAt: r.updatedAt })));
        all.onerror = () => resolve('kmm-error');
      };
      open.onerror = () => resolve('open-error');
    });
  });

  return { storeScan, dbRead, kmm };
})()
"""


def classify_session(kernel_records, cherry_rows):
    """并排判定（三值）。cherry_rows = [{id, role, status,...}]"""
    if kernel_records is None or cherry_rows is None:
        return {"judged": False, "reason": f"kernel={kernel_records is not None} cherry_rows={'None' if cherry_rows is None else len(cherry_rows)}"}
    kernel_users = {r["id"] for r in kernel_records if r["role"] == "user"}
    kernel_asst = {r["id"] for r in kernel_records if r["role"] == "assistant"}
    cherry_users = [c for c in cherry_rows if c.get("role") == "user"]
    cherry_asst = [c for c in cherry_rows if c.get("role") == "assistant"]
    f = {}
    # P1 user 域双键：cherry user 中 uuid 形态 与 msg_ 形态并存，或 uuid 实体能对上核 user（同物异键）
    uuid_users = [c for c in cherry_users if not str(c.get("id", "")).startswith(("msg_", "round_"))]
    msg_users = [c for c in cherry_users if str(c.get("id", "")).startswith("msg_")]
    f["user_domain"] = {
        "kernel_user_n": len(kernel_users),
        "cherry_user_msg_n": len(msg_users),
        "cherry_user_uuid_n": len(uuid_users),
        "uuid_ids_sample": [c["id"] for c in uuid_users][:6],
        "verdict": "DOUBLE-KEYSPACE" if (uuid_users and (msg_users or kernel_users)) else ("UUID-ONLY" if uuid_users else "CONVERGED-OR-ABSENT"),
    }
    # P2 assistant 域双实体：round_ 与非 round（uuid/msg_ 前缀）并存
    round_asst = [c for c in cherry_asst if str(c.get("id", "")).startswith("round_")]
    nonround_asst = [c for c in cherry_asst if not str(c.get("id", "")).startswith("round_")]
    f["assistant_domain"] = {
        "kernel_asst_n": len(kernel_asst),
        "cherry_asst_round_n": len(round_asst),
        "cherry_asst_nonround_n": len(nonround_asst),
        "nonround_ids_sample": [c["id"] for c in nonround_asst][:6],
        # 同物前缀对：cherry round_msg_X 与核 msg_X 后缀一致 = UPC 设计归一形态（非缺陷）
        "suffix_pairs_confirmed": sum(1 for c in round_asst if str(c["id"]).replace("round_", "", 1) in kernel_asst),
        "verdict": "DOUBLE-ENTITY" if (round_asst and nonround_asst) else "SINGLE-KEYSPACE",
    }
    # 数量级对账
    f["counts"] = {
        "kernel_total": len(kernel_records), "cherry_total": len(cherry_rows),
        "surplus_cherry": len(cherry_rows) - len(kernel_records),
    }
    return f


def map_group_analysis(kmm_rows, store_topics):
    """P3 map 残留判定：map 行的 cherryMessageId(uuid) 是否仍在 store 实体集中活着。"""
    if not isinstance(kmm_rows, list) or not kmm_rows:
        return {"judged": False, "reason": f"kmm={type(kmm_rows).__name__}"}
    live_ids = set()
    if isinstance(store_topics, dict):
        for rows in store_topics.values():
            for c in rows or []:
                if isinstance(c, dict) and c.get("id"):
                    live_ids.add(c["id"])
    by_kernel = {}
    for r in kmm_rows:
        by_kernel.setdefault(r.get("kernelMessageId"), []).append(r)
    dup_kernel = {k: v for k, v in by_kernel.items() if len(v) > 1}
    stale_uuid_alive = [
        r for r in kmm_rows
        if isinstance(r.get("cherryMessageId"), str)
        and "-" in r["cherryMessageId"]  # uuid 形态粗判
        and r["cherryMessageId"] in live_ids
    ]
    round_alive = sum(1 for r in kmm_rows if r.get("roundMessageId") in live_ids)
    return {
        "judged": True,
        "kmm_total": len(kmm_rows),
        "dup_kernel_id_groups": {k: [x.get("cherryMessageId") for x in v] for k, v in list(dup_kernel.items())[:8]},
        "stale_uuid_stub_alive_in_store": [r.get("cherryMessageId") for r in stale_uuid_alive][:12],
        "stale_uuid_alive_n": len(stale_uuid_alive),
        "round_id_alive_n": round_alive,
    }


async def main():
    result = {"probe": "f13_t9i_i1_v2_fixed_sample", "bridge": BRIDGE, "cdp": CDP,
              "fix_notes": ["role=body.data[].type", "dexie messages-store scan", "kmm group analysis"]}
    sessions = recent_sessions()
    result["recent_sessions"] = sessions

    truths = {}
    for s in sessions[:8]:
        truths[s["kernel_session_id"]] = kernel_truth(s["kernel_session_id"])
    result["kernel_truth"] = truths

    try:
        async with Cdp() as cdp:
            cherry = await cdp.eval(CHERRY_READ_JS, timeout=120)
        result["cherry_read_ok"] = True
    except Exception as e:  # noqa: BLE001
        result["cherry_read_ok"] = False
        result["cherry_read_error"] = repr(e)
        cherry = None

    pairwise = []
    if cherry:
        store_topics = (cherry.get("storeScan") or {}).get("topics", {})
        for s in sessions[:8]:
            tid = "agent-session:" + s["cherry_session_id"]
            rows = store_topics.get(tid)
            rec = truths.get(s["kernel_session_id"], {}).get("records")
            pairwise.append({
                "cherry_session_id": s["cherry_session_id"],
                "kernel_session_id": s["kernel_session_id"],
                "name": s["name"],
                "findings": classify_session(rec, rows),
            })
        result["pairwise"] = pairwise
        result["anomalies"] = (cherry.get("storeScan") or {}).get("anomalies")
        result["map_analysis"] = map_group_analysis(cherry.get("kmm"), store_topics)
        result["dexie_store_names"] = (cherry.get("dbRead") or {}).get("storeNames")
        result["dexie_message_stores_keys"] = list(((cherry.get("dbRead") or {}).get("messageStores") or {}).keys())
        # dexie messages 表按 topic 重组判定（对每个请求会话）
        msg_store = None
        for name, payload in ((cherry.get("dbRead") or {}).get("messageStores") or {}).items():
            if isinstance(payload, dict) and payload.get("total", 0) > 0:
                msg_store = (name, payload)
                break
        result["dexie_messages_store_summary"] = {
            "name": msg_store[0] if msg_store else None,
            "total_rows": msg_store[1].get("total") if msg_store else 0,
        } if msg_store else {"name": None, "total_rows": 0}

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print("[t9i-v2] written:", OUT, "bytes:", OUT.stat().st_size)
    # GBK 安全摘要
    if cherry:
        for e in pairwise:
            fd = e.get("findings") or {}
            ud = fd.get("user_domain") or {}
            ad = fd.get("assistant_domain") or {}
            print("-", e["kernel_session_id"][:18],
                  "user:", ud.get("verdict"), f"uuid={ud.get('cherry_user_uuid_n')} msg={ud.get('cherry_user_msg_n')}",
                  "asst:", ad.get("verdict"), f"round={ad.get('cherry_asst_round_n')} nonround={ad.get('cherry_asst_nonround_n')}",
                  "counts:", json.dumps(fd.get("counts")))
        ma = result.get("map_analysis") or {}
        print("[kmm]", json.dumps({k: ma.get(k) for k in ("kmm_total", "stale_uuid_alive_n", "round_id_alive_n")}, ensure_ascii=False))
        an = result.get("anomalies") or {}
        print("[anomalies] processing:", len(an.get("processingMessages") or []), "thinkingDup:", len(an.get("thinkingBlockSamples") or []))
        print("[dexie]", json.dumps(result.get("dexie_store_names"), ensure_ascii=False)[:400])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
