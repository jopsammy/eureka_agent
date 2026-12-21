# -*- coding: utf-8 -*-
"""T9-I.1 只读取证探针（零注入）：同物双实体采样。
核真值（桥 8770 GET /api/session/:sid/message）vs Cherry 侧实体（CDP window.store + IndexedDB/Dexie）并排。
禁止事项遵守：不起停任何进程；不发消息；仅读。
产出：test_reports/f13_t9i_duplicate_sample.json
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
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9i_duplicate_sample.json")


def recent_sessions(limit=12):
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
    """核真值：经桥拉核消息记录（只读 GET）。失败时返回 None + 原因。"""
    try:
        resp = requests.get(f"{BRIDGE}/api/session/{kernel_sid}/message", timeout=30)
        return {"http_status": resp.status_code, "body": resp.json() if resp.headers.get("content-type", "").startswith("application/json") else resp.text[:2000]}
    except Exception as e:  # noqa: BLE001
        return {"http_status": None, "error": repr(e)}


def extract_records(body):
    """桥响应 -> [{id, role, created}]（形态未知时穷举几个常见键）。"""
    if isinstance(body, dict) and isinstance(body.get("data"), dict):
        body = body["data"]
    if not isinstance(body, dict):
        return None
    for key in ("messages", "records", "data", "items"):
        arr = body.get(key)
        if isinstance(arr, list):
            out = []
            for it in arr:
                if not isinstance(it, dict):
                    continue
                info = it.get("info") if isinstance(it.get("info"), dict) else it
                rid = info.get("id") or it.get("id")
                role = info.get("role") or it.get("role")
                ts = info.get("time") or it.get("createdAt") or ""
                text = ""
                for p in it.get("parts") or []:
                    if isinstance(p, dict) and p.get("type") == "text" and p.get("text"):
                        text = p["text"][:60]
                        break
                out.append({"id": rid, "role": role, "time": ts, "text_head": text})
            return out
    return None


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
        self.ws = await websockets.connect(get_page_ws(), max_size=50 * 1024 * 1024)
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
  const topicIds = (%TOPIC_IDS%);
  const storeIds = (window.store ? (() => {
    const s = window.store.getState();
    const byTopic = s.messages.messageIdsByTopic || {};
    const out = { requested: {}, allNonEmpty: {} };
    for (const t of topicIds) {
      const ids = byTopic[t] || null;
      out.requested[t] = ids ? ids.map(id => {
        const m = (s.messages.entities || {})[id] || {};
        return { id, role: m.role, status: m.status, createdAt: m.createdAt,
                 blocks: (m.blocks || []).slice(0, 12) };
      }) : null;
    }
    for (const [t, ids] of Object.entries(byTopic)) {
      if (ids && ids.length > 0 && t.startsWith('agent-session:')) {
        out.allNonEmpty[t] = ids.map(id => {
          const m = (s.messages.entities || {})[id] || {};
          return { id, role: m.role, status: m.status, createdAt: m.createdAt };
        });
      }
    }
    return out;
  })() : 'window.store-absent');

  // IndexedDB/Dexie 落盘形态：topics 表（每 topic 一行含 messages 数组）+ kernel_message_map 全量
  const dbRead = await new Promise((resolve) => {
    const req = indexedDB.databases ? indexedDB.databases() : Promise.resolve([]);
    Promise.resolve(req).then(dbs => {
      const cherry = (dbs || []).find(d => (d.name || '').includes('CherryStudio'));
      if (!cherry) { resolve('no-cherry-db: ' + JSON.stringify((dbs||[]).map(d=>d.name))); return; }
      const open = indexedDB.open(cherry.name);
      open.onsuccess = () => {
        const db = open.result;
        const names = [...db.objectStoreNames];
        if (!names.includes('topics')) { resolve('no-topics-store: ' + JSON.stringify(names)); return; }
        const tx = db.transaction(['topics', 'kernel_message_map'], 'readonly');
        const out = {};
        const allTopics = tx.objectStore('topics').getAll();
        allTopics.onsuccess = () => {
          // 全量扫描：所有 agent-session topic 行（有 messages 的）+ 请求的具体行
          const agentRows = (allTopics.result || []).filter(r =>
            typeof r.id === 'string' && r.id.startsWith('agent-session:') && (r.messages || []).length > 0);
          out.__agent_topics__ = agentRows.map(row => ({
            topicId: row.id,
            count: (row.messages || []).length,
            msgs: (row.messages || []).map(m => ({ id: m.id, role: m.role, status: m.status,
              createdAt: m.createdAt, blocks: (m.blocks || []).slice(0, 12) }))
          }));
          for (const t of topicIds) {
            const row = (allTopics.result || []).find(r => r.id === t);
            const msgs = (row && row.messages) || null;
            out[t] = msgs ? msgs.map(m => ({ id: m.id, role: m.role, status: m.status,
              createdAt: m.createdAt, blocks: (m.blocks || []).slice(0, 12) })) : null;
          }
          const kmm = tx.objectStore('kernel_message_map').getAll();
          kmm.onsuccess = () => {
            out.__kernel_message_map__ = (kmm.result || []).map(r => ({
              cherryMessageId: r.cherryMessageId, kernelMessageId: r.kernelMessageId,
              roundMessageId: r.roundMessageId, topicId: r.topicId }));
            resolve(out);
          };
          kmm.onerror = () => { out.__kernel_message_map__ = 'kmm-read-error'; resolve(out); };
        };
        allTopics.onerror = () => resolve('topics-getAll-error');
      };
      open.onerror = () => resolve('open-error');
    }).catch(e => resolve('databases-error: ' + String(e)));
  });

  // PROCESSING 残留 / thinking 块重复扫描（blocks 侧）
  const blockScan = window.store ? (() => {
    const s = window.store.getState();
    const out = { processingMessages: [], thinkingBlockSamples: [] };
    for (const t of topicIds) {
      const ids = (s.messages.messageIdsByTopic || {})[t] || [];
      for (const id of ids) {
        const m = (s.messages.entities || {})[id];
        if (m && m.role === 'assistant' && m.status && String(m.status).toUpperCase() === 'PROCESSING') {
          out.processingMessages.push({ topicId: t, id, createdAt: m.createdAt });
        }
        if (m && m.role === 'assistant') {
          const tb = (m.blocks || []).map(bid => (s.messageBlocks.entities || {})[bid]).filter(Boolean)
            .filter(b => b.type === 'thinking');
          if (tb.length >= 2) out.thinkingBlockSamples.push({ topicId: t, msgId: id, count: tb.length,
            ids: tb.map(b => b.id) });
        }
      }
    }
    return out;
  })() : 'window.store-absent';

  return { storeIds, dexie: dbRead, blockScan };
})()
"""


def classify(topic_records, cherry_rows):
    """并排判定：同物双实体。cherry_rows = [{id, role, ...}]（store 或 dexie 形态）"""
    if not topic_records or not cherry_rows:
        return {"judged": False, "reason": "records=%s cherry=%s" % (bool(topic_records), len(cherry_rows or []))}
    findings = {"user_domain": [], "assistant_domain": []}
    kernel_users = [r for r in topic_records if r["role"] == "user"]
    kernel_asst_ids = [r["id"] for r in topic_records if r["role"] == "assistant"]
    cherry_users = [c for c in cherry_rows if c.get("role") == "user"]
    cherry_asst = [c for c in cherry_rows if c.get("role") == "assistant"]
    # user 域：核 user id（msg_*）在场 + 同 topic 还有非 msg_ 前缀的 user（uuid 形态）=> 双键空间并存
    uuid_like_users = [c for c in cherry_users if not str(c["id"]).startswith("msg_")]
    kernel_id_users = [c for c in cherry_users if str(c["id"]).startswith("msg_")]
    if uuid_like_users and (kernel_users or kernel_id_users):
        findings["user_domain"] = {
            "kernel_user_count": len(kernel_users),
            "cherry_user_msg_id": len(kernel_id_users),
            "cherry_user_uuid": [c["id"] for c in uuid_like_users][:6],
            "verdict": "DOUBLE-KEYSPACE-PRESENT" if (kernel_id_users and uuid_like_users) else "UUID-ONLY-LOCAL",
        }
    # assistant 域：round_* 与非 round 并存
    round_asst = [c for c in cherry_asst if str(c["id"]).startswith("round_")]
    nonround_asst = [c for c in cherry_asst if not str(c["id"]).startswith("round_")]
    if round_asst and nonround_asst:
        findings["assistant_domain"] = {
            "round_ids": [c["id"] for c in round_asst][:6],
            "nonround_ids": [c["id"] for c in nonround_asst][:6],
            "kernel_first_asst": kernel_asst_ids[0] if kernel_asst_ids else None,
            "verdict": "DOUBLE-ENTITY-PRESENT",
        }
    return findings


async def main():
    result = {"probe": "f13_t9i_i1_zero_injection_sample", "bridge": BRIDGE, "cdp": CDP}
    sessions = recent_sessions()
    result["recent_sessions"] = sessions

    # 桥侧核真值
    truths = {}
    for s in sessions[:6]:
        truths[s["kernel_session_id"]] = kernel_truth(s["kernel_session_id"])
    result["kernel_truth_raw_head"] = {
        k: {"http_status": v.get("http_status"), "body_keys": list(v.get("body", {}).keys())[:8] if isinstance(v.get("body"), dict) else str(v.get("body"))[:120]}
        for k, v in truths.items()
    }

    # CDP 侧 Cherry 实体
    topic_ids = ["agent-session:" + s["cherry_session_id"] for s in sessions[:6]]
    try:
        async with Cdp() as cdp:
            js = CHERRY_READ_JS.replace("%TOPIC_IDS%", json.dumps(topic_ids))
            cherry = await cdp.eval(js, timeout=90)
        result["cherry_read_ok"] = True
        result["cherry_raw"] = cherry
    except Exception as e:  # noqa: BLE001
        result["cherry_read_ok"] = False
        result["cherry_read_error"] = repr(e)
        cherry = None

    # 并排分析（对 store 与 dexie 两面各自做）
    analysis = []
    for i, s in enumerate(sessions[:6]):
        sid = s["kernel_session_id"]
        rec = extract_records(truths.get(sid, {}).get("body"))
        entry = {"cherry_session_id": s["cherry_session_id"], "kernel_session_id": sid,
                 "kernel_records": rec, "name": s["name"], "updated_at": s["updated_at"]}
        if cherry:
            tid = "agent-session:" + s["cherry_session_id"]
            store_rows = (cherry.get("storeIds") or {}).get(tid) if isinstance(cherry.get("storeIds"), dict) else None
            dexie_rows = (cherry.get("dexie") or {}).get(tid) if isinstance(cherry.get("dexie"), dict) else None
            entry["store_findings"] = classify(rec, store_rows)
            entry["dexie_findings"] = classify(rec, dexie_rows)
        analysis.append(entry)
    result["pairwise_analysis"] = analysis

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print("[t9i] sample written:", OUT, "bytes:", OUT.stat().st_size)
    # 摘要行（GBK 安全）
    for e in analysis:
        print("-", e["kernel_session_id"][:16], "recs:", len(e.get("kernel_records") or []),
              "store:", json.dumps(e.get("store_findings", {}).get("judged", "-"), ensure_ascii=False)[:60] if isinstance(e.get("store_findings"), dict) else "-",
              "dexie:", json.dumps(e.get("dexie_findings", {}).get("judged", "-"), ensure_ascii=False)[:60] if isinstance(e.get("dexie_findings"), dict) else "-")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
