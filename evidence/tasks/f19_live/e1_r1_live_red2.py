# -*- coding: utf-8 -*-
"""F19 E1 · R1 先红 live（v2：Dexie 扫描 + 会话切换回灌 + store/DOM 双观测）。

构造链（产品行为，非注入）：真实历史委派块（backfill 投递落库）→ dispatch
runtime/setActiveSessionId（与 Sessions.tsx:150 UI 点击同一 redux 链）→
AgentSessionMessages 挂载 fetchMessages 回灌 → store/DOM 观测 restored 族块形态。

红侧签名（修前）：restored 族块 status=='failed' ∧ DOM 出现「委派失败」。
器械自检：S1 CDP 往返 / S2 Dexie 可扫 / S3 store 锚点>0 / S4 核+DB 可达 / S5 会话切换确实发生
（activeSessionIdMap 变更断言——观测动作发生性）。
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
F16 = os.path.join(HERE, "..", "f16_live")
sys.path.insert(0, os.path.abspath(F16))

from e1_cdp_lib import connect_page, log  # noqa: E402
import e3_lock  # noqa: E402


def acquire_lock_cautious(owner, expected_s=180):
    """锁协议碎片化防御（2026-10-05 事故登记：F18 锁含 pid 无 epoch ⇒ e3_lock 误判陈旧被破）。

    对无 epoch 键的异构锁（如 f18 pid 锁），按其 ts/ts_iso 尽力判龄；10min 内一律视为
    新鲜（等待），只有确实超时才允许破锁。返回 (ok, broke)。
    """
    import time as _t
    LOCK = e3_lock.LOCK_PATH
    waited = 0.0
    while True:
        if not os.path.exists(LOCK):
            return e3_lock.acquire(owner, expected_s), None
        try:
            with open(LOCK, encoding="utf-8") as f:
                info = json.load(f)
        except Exception:  # noqa: BLE001
            info = {}
        if "epoch" in info:
            return e3_lock.acquire(owner, expected_s), None  # 同构锁交还 e3_lock
        # 异构锁：按 ts_iso/ts 尽力判龄
        age = None
        ts_iso = info.get("ts_iso") or info.get("ts")
        if isinstance(ts_iso, str):
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
                try:
                    import datetime as _dt
                    age = _t.time() - _dt.datetime.strptime(ts_iso[:19], fmt).timestamp()
                    break
                except ValueError:
                    continue
        if age is not None and age > e3_lock.FRESH_S:
            log(f"lock: hetero lock genuinely stale ({age:.0f}s, owner={info.get('owner')}) — breaking")
            return e3_lock.acquire(owner, expected_s), info
        if waited >= 300:
            log("lock: TIMEOUT waiting hetero lock")
            return False, info
        log(f"lock: hetero holder={info.get('owner')} age={age if age is None else f'{age:.0f}s'}; wait 15s")
        _t.sleep(15)
        waited += 15

CORE = "http://127.0.0.1:4096"
AGENTS_DB = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
RESTORED_PREFIX = "状态对账：历史会话重放"

DEXIE_SCAN_JS = r"""(async () => {
  // 原生 indexedDB 扫 CherryStudio.message_blocks 的 SUBAGENT 块（只读）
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
    for (const b of restored) {
      const t = (b.metadata && b.metadata.topicId) || 'NO_TOPIC';
      byTopic[t] = byTopic[t] || { count: 0, failed: 0, statuses: {} };
      byTopic[t].count += 1;
      if (b.status === 'failed') byTopic[t].failed += 1;
      byTopic[t].statuses[b.status] = (byTopic[t].statuses[b.status] || 0) + 1;
    }
    return { ok: true, subagentTotal: subs.length, restoredTotal: restored.length, byTopic };
  } catch (e) {
    return { ok: false, reason: 'scan-fail:' + e };
  }
})()"""

SWITCH_NOTE = "action 真身 = runtime/setActiveSessionIdAction（RTK slice 'runtime' + reducerKey；测试 mock 的 'runtime/setActiveSessionId' 非真身）"

SWITCH_SESSION_JS = r"""((agentId, sessionId) => {
  window.store.dispatch({ type: 'runtime/setActiveSessionIdAction', payload: { agentId, sessionId } });
  return { dispatched: true, agentId, sessionId };
})(arguments[0], arguments[1])"""

GET_ACTIVE_JS = r"""(() => {
  const st = window.store.getState();
  const chat = (st.runtime && st.runtime.chat) || {};
  return { agentId: chat.activeAgentId, sessionId: chat.activeSessionIdMap[chat.activeAgentId] || null };
})()"""

STORE_BLOCKS_JS = r"""(() => {
  const st = window.store.getState();
  const out = [];
  for (const b of Object.values(st.messageBlocks.entities || {})) {
    if (b && b.type === 'subagent') {
      out.push({ id: b.id, messageId: b.messageId, status: b.status, decision: (b.decision || null),
                 childSessionId: b.childSessionId || null, createdAt: b.createdAt, updatedAt: b.updatedAt || null,
                 topicId: (b.metadata && b.metadata.topicId) || null });
    }
  }
  return out;
})()"""

DOM_FAILED_JS = r"""(() => {
  // DOM 类锚点：委派失败文案命中数（SubagentBlock FailedText 渲染）
  const hits = Array.from(document.querySelectorAll('*')).filter(
    e => e.children.length === 0 && (e.textContent || '').trim() === '委派失败').length;
  const hist = Array.from(document.querySelectorAll('*')).filter(
    e => e.children.length === 0 && ((e.textContent || '').trim().startsWith('历史重放'))).length;
  return { dom_failed_text: hits, dom_third_state_text: hist };
})()"""


def row_to_kernel_map():
    try:
        c = sqlite3.connect(AGENTS_DB)
        rows = list(c.execute("SELECT id, agent_session_id FROM sessions WHERE agent_session_id IS NOT NULL"))
        c.close()
        return {r[0]: r[1] for r in rows}
    except Exception:  # noqa: BLE001
        return {}


def kernel_session_msgs(kernel_id):
    try:
        with urllib.request.urlopen(f"{CORE}/session/{kernel_id}/message", timeout=6) as r:
            data = json.loads(r.read())
        msgs = data if isinstance(data, list) else data.get("messages") or []
        assistant_text = 0
        for m in msgs:
            if m.get("role") == "assistant":
                for p in m.get("parts") or []:
                    if p.get("type") == "text":
                        assistant_text += len(str(p.get("text") or ""))
        return {"msg_count": len(msgs), "assistant_text_len": assistant_text}
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:100]}


async def main(tag):
    doc = {"case": "f19_e1_r1_live_v2", "tag": tag, "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
           "overall": None, "verdict": None}
    if not acquire_lock_cautious(f"f19-task2-e1-r1v2-{tag}", expected_s=180)[0]:
        doc["verdict"] = "当前不可判定（CDP 锁超时）"
        return doc
    try:
        async with connect_page() as cdp:
            sc = {}
            sc["S1_cdp_roundtrip"] = await cdp.eval_js("1+1") == 2
            dex = await cdp.eval_js(DEXIE_SCAN_JS)
            sc["S2_dexie_scannable"] = bool(dex.get("ok"))
            r2k = row_to_kernel_map()
            sc["S4_agents_db"] = len(r2k) > 0
            try:
                urllib.request.urlopen(f"{CORE}/session", timeout=5)
                sc["S4_kernel"] = True
            except Exception:
                sc["S4_kernel"] = False
            doc["dexie_scan"] = dex
            base_ok = (sc["S1_cdp_roundtrip"] and sc["S2_dexie_scannable"] and sc["S4_agents_db"] and sc["S4_kernel"])

            topics = (dex.get("byTopic") or {}) if dex.get("ok") else {}
            restored_topics = {t: v for t, v in topics.items() if t.startswith("agent-session:")}
            if not base_ok:
                doc["instrument_selfcheck"] = sc
                doc["verdict"] = "当前不可判定（器械自检基础项未过）"
                return doc
            if not restored_topics:
                doc["instrument_selfcheck"] = sc
                doc["verdict"] = "当前不可判定（Dexie 无 restored 族块——需重启回灌构造）"
                doc["overall"] = None
                return doc

            # 选 restored-failed 最多的 topic → 切会话
            target_topic = max(restored_topics, key=lambda t: restored_topics[t]["failed"])
            target_session = target_topic.replace("agent-session:", "", 1)
            active0 = await cdp.eval_js(GET_ACTIVE_JS)
            agent_id = active0.get("agentId")
            if not agent_id:
                doc["verdict"] = "当前不可判定（无 activeAgentId）"
                return doc
            sw = await cdp.eval_js_args(SWITCH_SESSION_JS, agent_id, target_session) if hasattr(cdp, "eval_js_args") else None
            if sw is None:
                # e1_cdp_lib 无带参 eval：字符串内联（幂等安全——id 来自受控 DB）
                js = ("((agentId, sessionId) => { window.store.dispatch({type:'runtime/setActiveSessionIdAction',"
                      f"payload:{{agentId,sessionId}}}}); return {{dispatched:true}}; }})('{agent_id}','{target_session}')")
                sw = await cdp.eval_js(js)
            await asyncio.sleep(6)  # fetchMessages 回灌窗口
            active1 = await cdp.eval_js(GET_ACTIVE_JS)
            sc["S5_session_switched"] = active1.get("sessionId") == target_session
            doc["session_switch"] = {"from": active0, "to": active1, "target": target_session}

            blocks = await cdp.eval_js(STORE_BLOCKS_JS)
            sc["S3_store_blocks"] = len(blocks)
            sc["S3_anchor_hit_positive"] = len(blocks) > 0
            doc["instrument_selfcheck"] = sc

            store_restored = [b for b in blocks if (b.get("decision") or "").startswith(RESTORED_PREFIX)]
            store_hits = [b for b in store_restored if b.get("status") == "failed"]
            dom = await cdp.eval_js(DOM_FAILED_JS)
            doc["evidence"] = {
                "target_topic": target_topic,
                "dexie_restored": restored_topics[target_topic],
                "store_restored": len(store_restored),
                "store_restored_failed": len(store_hits),
                "store_third_state_unknown": len([b for b in store_restored if b.get("status") == "unknown"]),
                "dom": dom,
                "red_detail": [
                    {"blockId": b["id"][:18], "childSessionId": b.get("childSessionId"),
                     "kernel": r2k.get(b.get("childSessionId") or ""),
                     "kernel_msgs": kernel_session_msgs(r2k.get(b.get("childSessionId") or "")) if r2k.get(b.get("childSessionId")) else None,
                     "decision": (b.get("decision") or "")[:36]}
                    for b in store_hits[:8]
                ],
            }
            sc_ok = sc.get("S5_session_switched") and sc["S3_anchor_hit_positive"]
            if not sc_ok:
                doc["verdict"] = "当前不可判定（会话切换或 store 锚点未确证）"
                return doc
            if tag == "red":
                doc["overall"] = len(store_hits) > 0
                doc["verdict"] = ("RED 成立：回灌后 restored 块以 FAILED 呈现" if store_hits else "未见红签名")
            else:
                dom_third = (dom.get("dom_third_state_text") or 0) > 0
                dom_failed = (dom.get("dom_failed_text") or 0) > 0
                doc["overall"] = (len(store_hits) == 0) and (not dom_failed)
                doc["verdict"] = (f"GREEN：store 无 restored∧failed；DOM failed={dom_failed} third={dom_third}"
                                  if doc["overall"] else f"未达绿：store_hits={len(store_hits)} dom={dom}")
    finally:
        e3_lock.release()
    return doc


if __name__ == "__main__":
    tag = sys.argv[1] if len(sys.argv) > 1 else "red"
    d = asyncio.run(main(tag))
    out = os.path.join(HERE, f"e1_case1_live_v2_{tag}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    log(f"written {out}")
    print(json.dumps({k: d.get(k) for k in ("tag", "overall", "verdict")}, ensure_ascii=False))
    print(json.dumps(d.get("dexie_scan", {}), ensure_ascii=False)[:800])
    print(json.dumps(d.get("evidence", {}), ensure_ascii=False, indent=1)[:1500])
