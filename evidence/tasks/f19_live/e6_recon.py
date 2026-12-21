# -*- coding: utf-8 -*-
"""F19 Task6 E6 · recon（只读勘察 + 环境判别）——真值采集前置。

动作面（全部观测级，零产品码改动、零进程操作）：
  0. ensure_dev_window_visible（陷阱⑰ rAF 前置门）+ CDP 锁
  1. 页面 meta + reload（器械自检：timeOrigin 变 + nav_type=reload ⇒ 页面为当前 renderer 代码）
  2. 导航 #/agents + 打开 eureka agent 目标会话（redux dispatch 同 UI 点击链）
  3. 等 backfill 投递窗（≥60s）→ store/Dexie/DOM 三层扫描 restored 族块新鲜度
  4. agents.db ↔ 核 /session 交叉：核不可达子会话清单（V1.2-B 候选）
  5. 核侧可达性：R1 红证 3 子会话的 /session/{id}/message 深查
产出：e6_recon.json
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
from e5_case_lib import ensure_dev_window_visible  # noqa: E402
from e1_r1_live_red2 import (  # noqa: E402
    DEXIE_SCAN_JS, STORE_BLOCKS_JS, GET_ACTIVE_JS, RESTORED_PREFIX,
    AGENTS_DB, CORE, acquire_lock_cautious,
)
import e3_lock  # noqa: E402

TARGET_SESSION = "session_1791118518465_sdseqj234"
AGENT_ID = "agent_1786455138768_4d2dad0c"

R1_CHILDREN = [
    "session_1791118840004_hii2a0r1x",
    "session_1791118831016_7xtwc35b5",
    "session_1791118831764_u0xb045lq",
]

PAGE_META_JS = r"""(() => ({
  url: location.href, hash: location.hash,
  timeOrigin: performance.timeOrigin,
  navType: (performance.getEntriesByType('navigation')[0] || {}).type || null,
  onboarding: localStorage.getItem('onboarding-completed'),
  storeReady: !!(window.store && window.store.getState),
  electronBridge: !!(window.electron && window.electron.ipcRenderer),
}))()"""

DOM_BUCKETS_JS = r"""(() => {
  const leaf = (txt) => Array.from(document.querySelectorAll('*')).filter(
    e => e.children.length === 0 && (e.textContent || '').trim() === txt).length;
  const contains = (sub) => Array.from(document.querySelectorAll('*')).filter(
    e => e.children.length === 0 && (e.textContent || '').includes(sub)).length;
  return {
    failed_block_text: leaf('委派异常'),
    failed_group_text: contains('个委派失败'),
    third_state_anchor: document.querySelectorAll('[data-delegation-third-state="restored-unknown"]').length,
    third_state_text: leaf('历史重放 · 未判定'),
    writing_text: contains('正在被委派'),
    done_text: contains('治理锚点已写入'),
    delegated_blocks: document.querySelectorAll('[data-gov-block="delegated-block"]').length,
    delegation_groups: document.querySelectorAll('[data-gov-block="delegation-group"]').length,
    human_aborted: document.querySelectorAll('[data-delegation-human-aborted="true"]').length,
  };
})()"""

DExIE_TOPIC_DETAIL_JS = r"""(async () => {
  const open = (name) => new Promise((res, rej) => {
    const rq = indexedDB.open(name);
    rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
  });
  let dbx;
  try { dbx = await open('CherryStudio'); } catch (e) { return { ok: false, reason: 'open:' + e }; }
  try {
    const tx = dbx.transaction('message_blocks', 'readonly');
    const store = tx.objectStore('message_blocks');
    const all = await new Promise((res, rej) => {
      const rq = store.getAll(); rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
    });
    const subs = (all || []).filter(b => b && b.type === 'subagent');
    const detail = subs.map(b => ({
      id: b.id, status: b.status, child: b.childSessionId || null,
      restored: (b.decision || '').startsWith('状态对账：历史会话重放'),
      createdAt: b.createdAt, updatedAt: b.updatedAt || null,
      topic: (b.metadata && b.metadata.topicId) || null,
    }));
    return { ok: true, subagentTotal: subs.length, detail };
  } catch (e) { return { ok: false, reason: 'scan:' + e }; }
})()"""


def kernel_session_list():
    try:
        with urllib.request.urlopen(f"{CORE}/session", timeout=6) as r:
            return json.loads(r.read())
    except Exception as e:  # noqa: BLE001
        return {"__err__": str(e)[:120]}


def kernel_msg_probe(kernel_id):
    try:
        with urllib.request.urlopen(f"{CORE}/session/{kernel_id}/message", timeout=6) as r:
            data = json.loads(r.read())
        msgs = data if isinstance(data, list) else (data.get("messages") or [])
        return {"reachable": True, "msg_count": len(msgs)}
    except Exception as e:  # noqa: BLE001
        return {"reachable": False, "err": str(e)[:100]}


def db_children():
    c = sqlite3.connect(AGENTS_DB)
    rows = list(c.execute(
        "SELECT id, agent_session_id, parent_session_id, updated_at FROM sessions "
        "WHERE parent_session_id IS NOT NULL"))
    c.close()
    return rows


async def main():
    doc = {"case": "f19_task6_e6_recon", "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    env = ensure_dev_window_visible()
    doc["env_window"] = env
    ok_lock = acquire_lock_cautious("f19-task6-e6-recon", expected_s=240)[0]
    if not ok_lock:
        doc["verdict"] = "当前不可判定（CDP 锁不可得）"
        return doc
    try:
        async with connect_page() as cdp:
            pre = await cdp.eval_js(PAGE_META_JS)
            doc["page_pre"] = pre
            # reload：保证页面为当前 renderer 代码（vite HMR 可能已推送，reload 消除不确定性）
            await cdp.eval_js("location.reload()")
            await asyncio.sleep(6)
            post = await cdp.eval_js(PAGE_META_JS)
            reload_ok = (post["timeOrigin"] != pre["timeOrigin"]) and post["navType"] == "reload"
            doc["page_post_reload"] = post
            doc["reload_selfcheck"] = {"timeOrigin_changed": post["timeOrigin"] != pre["timeOrigin"],
                                       "nav_type_reload": post["navType"] == "reload", "ok": reload_ok}

            # 导航 agents 页 + 设 agent/会话（与 e1_live_green_construct 同链）
            await cdp.eval_js("(() => { if (location.hash !== '#/agents') location.hash = '#/agents'; return 1; })()")
            await asyncio.sleep(4)
            for _ in range(20):
                ready = await cdp.eval_js("(() => !!(window.store && window.store.getState && window.store.getState().runtime))()")
                if ready:
                    break
                await asyncio.sleep(1)
            await cdp.eval_js(f"window.store.dispatch({{type:'runtime/setActiveAgentId',payload:'{AGENT_ID}'}})")
            await asyncio.sleep(1)
            await cdp.eval_js(
                "window.store.dispatch({type:'runtime/setActiveSessionIdAction',"
                f"payload:{{agentId:'{AGENT_ID}',sessionId:'{TARGET_SESSION}'}}}})")
            t_open = time.time()
            doc["t_open_epoch"] = t_open

            # backfill 投递窗（锚①/③，给足 60s；期间心跳）
            for i in range(12):
                await asyncio.sleep(5)
                active = await cdp.eval_js(GET_ACTIVE_JS)
                if i % 2 == 0:
                    log(f"waiting backfill... {(i + 1) * 5}s active={active.get('sessionId')}")
            active = await cdp.eval_js(GET_ACTIVE_JS)
            doc["active"] = active
            doc["session_switched"] = active.get("sessionId") == TARGET_SESSION

            blocks = await cdp.eval_js(STORE_BLOCKS_JS)
            dex = await cdp.eval_js(DExIE_TOPIC_DETAIL_JS)
            dom = await cdp.eval_js(DOM_BUCKETS_JS)
            doc["store_subagent_blocks"] = len(blocks)
            doc["dom_buckets"] = dom
            doc["dexie"] = {"ok": dex.get("ok"), "subagentTotal": dex.get("subagentTotal")}

            tgt_topic = f"agent-session:{TARGET_SESSION}"
            tgt_dex = [b for b in (dex.get("detail") or []) if b.get("topic") == tgt_topic]
            restored_store = [b for b in blocks if (b.get("decision") or "").startswith(RESTORED_PREFIX)]

            def ts_ms(iso):
                import datetime
                try:
                    return datetime.datetime.fromisoformat(str(iso).replace("Z", "+00:00")).timestamp() * 1000
                except Exception:  # noqa: BLE001
                    return 0.0

            fresh_store = [b for b in restored_store if ts_ms(b.get("createdAt")) > (t_open - 60) * 1000]
            doc["restored_analysis"] = {
                "target_topic": tgt_topic,
                "dexie_target_topic_blocks": [{
                    "id": (b.get("id") or "")[:40], "status": b.get("status"),
                    "restored": b.get("restored"), "child": b.get("child"),
                    "createdAt": b.get("createdAt")} for b in tgt_dex],
                "store_restored_total": len(restored_store),
                "store_restored_fresh_after_open": len(fresh_store),
                "store_restored_detail": [{
                    "id": (b.get("id") or "")[:40], "status": b.get("status"),
                    "child": b.get("childSessionId"), "createdAt": b.get("createdAt"),
                    "fresh": b in fresh_store} for b in restored_store],
            }

            # 交叉：agents.db 子会话 ↔ 核
            klist = kernel_session_list()
            if isinstance(klist, dict) and "__err__" in klist:
                doc["kernel"] = klist
                kern_ids = set()
            else:
                kern_ids = {s.get("id") for s in klist}
                doc["kernel"] = {"count": len(klist), "err": None}
            rows = db_children()
            r2k = {r[0]: r[1] for r in rows}
            with_kernel = [r for r in rows if r[1] and r[1] in kern_ids]
            missing = [r for r in rows if r[1] and r[1] not in kern_ids]
            no_kernel_id = [r for r in rows if not r[1]]
            doc["children_cross"] = {
                "children_total": len(rows),
                "children_kernel_listed": len(with_kernel),
                "children_kernel_missing": len(missing),
                "children_no_kernel_id": len(no_kernel_id),
                "target_children": [{"row": r[0], "kernel": r2k.get(r[0]),
                                     "in_kernel_list": bool(r2k.get(r[0]) and r2k[r[0]] in kern_ids)}
                                    for r in rows if r[2] == TARGET_SESSION or r[0] in R1_CHILDREN],
            }
            # R1 三子会话核侧深查（消息面可达性）
            doc["r1_children_kernel_probe"] = {
                r: kernel_msg_probe(r2k.get(r) or "") for r in R1_CHILDREN if r2k.get(r)}
    finally:
        e3_lock.release()
    return doc


if __name__ == "__main__":
    d = asyncio.run(main())
    out = os.path.join(HERE, "e6_recon.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=str)
    log(f"written {out}")
    print(json.dumps({k: d.get(k) for k in (
        "reload_selfcheck", "session_switched", "restored_analysis",
        "children_cross", "r1_children_kernel_probe", "dom_buckets")},
        ensure_ascii=False, indent=1)[:3000])
