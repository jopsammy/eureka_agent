# -*- coding: utf-8 -*-
"""f13 B5 案组 γ 共享器械（D-B5-3 并发 / D-B5-4 异步长挂，通道 B · K4）：
新会话创建（桥接 POST /api/session）/ awaiting_human·④-8 状态条 DOM 采样 /
②-3 重喂标记（AwaitingElsewhereBanner）/ Dexie subagent 块差分 / v3 reload。

复用 f13_b5_lib（桥接 prompt 通路 + permission reply + 委派对账）与 f13_b4b_lib（直投/裁决）。
纪律：注入一律桥接 prompt 通路（OB-8）；badge 一律差分口径（存量无键条目规避）。
锚点（源码勘察 2026-09-24）：
  awaiting 状态条   U6SignalPresenter.tsx:136  [data-testid="u6-awaiting-human"] role=status
  裁决中心常驻条   U6AdjudicationCenter.tsx:153 [data-testid="u6-adjudication-center"] role=status
  ②-3 重喂标记     AwaitingElsewhereBanner.tsx:100 [data-testid="u6-awaiting-elsewhere"] role=alert
  裁决卡提交控件   [data-testid="u6-question-submit"]（卡列表 [data-testid="u6-question-card-list"]）
  awaiting 信号仅在 wait=true 直投时发布（u0_http_bridge.py:1143 P2a-d 四时点）。
"""
import json
import sys
import threading
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import messages, now_ms  # noqa: E402
from test_reports.f13_b4_lib import brg_post  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync, save  # noqa: E402

AWAITING_DOM = r"""
(() => {
  const q = (s) => Array.from(document.querySelectorAll(s));
  const bar = document.querySelector('[data-testid="u6-awaiting-human"]');
  const center = document.querySelector('[data-testid="u6-adjudication-center"]');
  const banner = document.querySelector('[data-testid="u6-awaiting-elsewhere"]');
  const badgeLeaf = q('*').filter(el => el.children.length === 0 && /待裁决/.test(el.textContent || ''));
  return JSON.stringify({
    ts: Date.now(),
    awaitingBar: !!bar ? {
      role: bar.getAttribute('role'),
      cls: String(bar.className).slice(0, 80),
      text: (bar.textContent || '').trim().slice(0, 120)
    } : null,
    adjudCenter: !!center ? {
      role: (center.querySelector('button') || {}).getAttribute ? (center.querySelector('button') || {}).getAttribute('role') : null,
      cls: String(center.className).slice(0, 80),
      text: (center.textContent || '').trim().slice(0, 160),
      queueOpen: !!document.querySelector('[data-testid="u6-adjudication-queue"]')
    } : null,
    elsewhereBanner: !!banner ? {
      role: banner.getAttribute('role'),
      text: (banner.textContent || '').trim().slice(0, 120)
    } : null,
    badgeText: (badgeLeaf[0] || {}).textContent || '',
    cardList: !!document.querySelector('[data-testid="u6-question-card-list"]'),
    questionCards: q('[data-testid="u6-question-card"]').length,
    submitBtns: q('[data-testid="u6-question-submit"]').length,
    href: location.href
  });
})()"""


def awaiting_dom():
    try:
        return json.loads(cdp_eval_sync(AWAITING_DOM))
    except Exception as e:
        return {"err": str(e)[:200]}


def badge_n(dom=None):
    """badge 数字：从「N 项待裁决」叶子解析（无 badge 时 0）。"""
    d = dom or awaiting_dom()
    t = d.get("badgeText") or ""
    import re
    m = re.search(r"(\d+)\s*项待裁决", t)
    return int(m.group(1)) if m else 0


DEXIE_SUBS = r"""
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
          resolve({db: name, total: rows.length, subCount: sub.length});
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


def dexie_sub_count():
    """各 Cherry Dexie 库 subagent 块计数（生产链差分口径）。"""
    try:
        rows = json.loads(cdp_eval_sync(DEXIE_SUBS))
        return {r.get("db"): r.get("subCount") for r in rows if isinstance(r, dict)}
    except Exception as e:
        return {"err": str(e)[:120]}


def brg_create_session(agent="eureka"):
    """桥接新建核会话：POST /api/session {agent} → {"id": ...}。"""
    code, body = brg_post("/api/session", {"agent": agent}, timeout=60)
    sid = ""
    if isinstance(body, dict):
        d = body.get("data") if isinstance(body.get("data"), dict) else body
        sid = (d or {}).get("id") or ""
    return sid, code


def fire_prompt_async(sid, prompt, agent="eureka"):
    """桥接 prompt 注入（核 prompt_async，204 快速返回，回合在核内异步推进）。
    用于并发注入：立即返回，不等回合完成。"""
    t0 = now_ms()
    code, body = brg_post(f"/api/session/{sid}/prompt",
                          {"prompt": {"text": prompt}, "agent": agent}, timeout=60)
    return {"http": code, "ret_ms": now_ms() - t0,
            "ok": code == 200 and (not isinstance(body, dict) or body.get("ok", True))}


def marker_hit(sid, marker, t0_ms, timeout=300, interval=4):
    """轮询会话：新增 assistant 文本含 marker → (done, hit, snaps)。"""
    from test_reports.f13_b3_lib import new_msgs, is_done
    snaps, deadline = [], time.time() + timeout
    while time.time() < deadline:
        try:
            msgs = messages(sid)
        except Exception as e:
            snaps.append({"t": round(time.time() - t0_ms / 1000, 1), "err": str(e)[:60]})
            time.sleep(interval)
            continue
        m0 = new_msgs(msgs, t0_ms)
        blob = " ".join((p.get("text") or "") for m in m0 for p in m.get("parts", [])
                        if p.get("type") == "text")
        hit = marker in blob
        done = is_done(m0)
        snaps.append({"t": round(time.time() - t0_ms / 1000, 1), "n_new": len(m0), "hit": hit, "done": done})
        if hit and done:
            return True, True, snaps
        time.sleep(interval)
    return False, False, snaps


def env_anchor(sub_id, session_id, target, what, why, excluded=None):
    """anchor 型治理信封（案20 da_* 模板同构；target=逻辑 ref 非物理路径）。"""
    return {
        "submission_type": "anchor",
        "submission_id": sub_id,
        "initiator": "f13-infra-sweep-B5-caseG",
        "target": target,
        "what": what,
        "why": why,
        "excluded_alternatives": excluded or ["contract 型（非契约语义）", "GN-004 型（非审查语义）"],
        "evidence_refs": [f"evidence/B5/（{sub_id}）"],
        "anchor": {
            "handover_status": "未闭合",
            "next_steps": "案组 γ 判据复算",
            "closure_criteria": {"file_exists": [], "tests_passed": [], "review_records": []},
            "evidence_refs": [],
        },
        "session_id": session_id,
    }


def submit_wait_bg(envelope):
    """后台线程直投 wait=true 信封（HTTP 阻塞至终态/超时；结果写入 rec['wait_result']）。"""
    box = {"thread": None, "result": None, "error": None, "t_submit": now_ms(), "t_ret": None}

    def _run():
        try:
            code, body = brg_post("/api/governance/submit", envelope, timeout=360)
            box["result"] = {"http": code, "body": body}
        except Exception as e:
            box["error"] = f"{type(e).__name__}: {str(e)[:200]}"
        finally:
            box["t_ret"] = now_ms()

    th = threading.Thread(target=_run, daemon=True)
    th.start()
    box["thread"] = th
    return box


def v3_reload(settle_s=6):
    """v3 reload 范式：timeOrigin 自校验（guard 已修 D-3a'）。返回 {before, after, effective}。
    reload 触发调用会因页面立即重载而断 ws（响应无 value）——预期形态，吞掉。"""
    to_b = cdp_eval_sync("performance.timeOrigin")
    try:
        cdp_eval_sync("location.reload()")
    except Exception:
        pass  # 页面重载断开 = reload 已触发
    time.sleep(settle_s)
    to_a = cdp_eval_sync("performance.timeOrigin")
    return {"before": to_b, "after": to_a, "effective": to_a != to_b}


def wait_dom_pred(pred, timeout=60, interval=2):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        last = awaiting_dom()
        try:
            if pred(last):
                return True, last
        except Exception:
            pass
        time.sleep(interval)
    return False, last


U6_STORE = r"""
(() => {
  const rootEl = document.getElementById('root');
  const fkey = rootEl && Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
  if (!fkey) return JSON.stringify({ err: 'no container' });
  let f = rootEl[fkey]; let store = null; let hop = 0;
  while (f && hop < 4000 && !store) {
    if (f.memoizedProps && f.memoizedProps.store && typeof f.memoizedProps.store.getState === 'function') { store = f.memoizedProps.store; break; }
    f = f.child !== null && f.child !== undefined ? f.child : (f.sibling !== null && f.sibling !== undefined ? f.sibling : (f.return ? f.return.sibling : null));
    hop++;
  }
  if (!store) return JSON.stringify({ err: 'no store' });
  const s = store.getState();
  const u6 = s.u6Signal || {};
  const adj = s.u6Adjudication || {};
  const chat = (s.runtime || {}).chat || {};
  // pending 裁决条目（selectPendingEntries 语义：byQuestionId 中未 decided/expired）
  const pend = Object.entries(adj.byQuestionId || {})
    .filter(([, v]) => v && (v.status || 'pending') === 'pending')
    .map(([k, v]) => ({ q: k.slice(0, 10), sub: (v || {}).submission_id || '', sig: (v || {}).signal_id || '' }));
  return JSON.stringify({
    activeSession: (chat.activeSessionIdMap || {})[chat.activeAgentId] || null,
    awaitingHuman: (u6.awaitingHuman || []).length,
    awaitingTail: (u6.awaitingHuman || []).slice(-2),
    adjPending: pend.length,
    adjPendingTail: pend.slice(-3),
  });
})()"""


def u6store():
    """Redux store 直读：u6Signal/u6Adjudication 桶 + active 会话（案组 γ ④-8/②-3 观测面）。"""
    try:
        return json.loads(cdp_eval_sync(U6_STORE))
    except Exception as e:
        return {"err": str(e)[:200]}


EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B5"


def saveg(rel, obj):
    """案组 γ 落盘（同 f13_b5_lib.save，独立入口便于溯源）。"""
    return save(rel, obj)
