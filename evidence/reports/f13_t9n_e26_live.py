# -*- coding: utf-8 -*-
"""f13 T9-N2 批 E26 通道B 活测（分时段执行：先通道A后活测）。

与 e27 活测（f13_t9n_e27_live.py）的入口分野：
  e27 = 模型工具链端到端（核会话 → governance_submit → 桥 → U6 → DOM）
  E26 = renderer 呈现层修复验证——信号经页面真 store dispatch（u6Signal/
        signalReceived 裸 action，含 channel_session_id 到达频道戳），链路只省略
        SSE 传输层（F1/e27 已覆盖）；验证面 = activeSessionId prop 过滤 +
        hidden 最小化 + level 按会话键控（全部经真实 UI 点击与真实 DOM 断言）。

判据（绿判据4）：
  1. 会话A注入裁决（channel_session_id=A）→ 切会话B → A 的裁决卡不出现
  2. 切回A → 裁决卡恢复在场（dot）
  3. dot → bar → hide(最小化) → 整体收起仅恢复把手 → restore(恢复) → dot
器械自检（I7）：所有 DOM 断言附 scope 容器命中数（u6-adjudication-center
  count——E.1 run3 教训：防同 qid 双渲染面误判）。
收口：markIgnored 呈现层忽略（不触账本/reply——本测不产生治理悬挂；
  信号为 store 直注合成件，主进程无对应 submission 记录）。
产出：evidence/T9N/e26/live_e26.json
"""
import asyncio
import json
import sys
import time
from pathlib import Path

import requests
import websockets

API = "http://127.0.0.1:23333"
CDP = "http://127.0.0.1:9333"
CFG = Path(r"C:\Users\jopsa\AppData\Roaming\cherrystudioDev\api-server-config-cache.json")
OUT_DIR = Path(r"d:\eureka_agent\evidence\T9N\e26")
AGENT_ID = "agent_1786455138768_4d2dad0c"

CLICK_SETTLE_S = 1.5   # 切会话/点击后 UI 稳定窗（动画+重渲染，×3 余量）
SNAP_POLL_S = 0.5


def api_key():
    cfg = json.loads(CFG.read_text(encoding="utf-8"))
    return cfg["apiKey"]


def hdr():
    return {"x-api-key": api_key(), "Content-Type": "application/json"}


def create_session(tag: str) -> str:
    r = requests.post(
        f"{API}/v1/agents/{AGENT_ID}/sessions",
        headers=hdr(),
        json={"name": tag, "model": "deepseek:deepseek-flash", "accessible_paths": ["d:\\eureka_agent"]},
        timeout=30,
    )
    r.raise_for_status()
    body = r.json()
    if not isinstance(body, dict) or not body.get("id"):
        raise RuntimeError("create_session 响应异常: %s" % json.dumps(body, ensure_ascii=False)[:300])
    return body["id"]


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页 target 未找到（dev 5173）")


class Cdp:
    def __init__(self):
        self._id = 0

    async def __aenter__(self):
        self.ws = await websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024)
        return self

    async def __aexit__(self, *a):
        await self.ws.close()

    async def call(self, method, params=None, timeout=60):
        self._id += 1
        mid = self._id
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(await asyncio.wait_for(self.ws.recv(), timeout))
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"CDP error: {msg['error']}")
                return msg.get("result", {})

    async def eval(self, expr, timeout=45):
        res = await self.call(
            "Runtime.evaluate",
            {"expression": expr, "awaitPromise": True, "returnByValue": True},
            timeout=timeout + 15,
        )
        if res.get("exceptionDetails"):
            raise RuntimeError("JS exception: " + json.dumps(res.get("exceptionDetails"), ensure_ascii=False)[:1500])
        return res.get("result", {}).get("value")


# ---- 页面侧探针（I7：DOM 断言一律附 scope 容器命中数） --------------------------

READ_CENTER_JS = """
(() => {
  const centers = document.querySelectorAll('[data-testid="u6-adjudication-center"]');
  const inA = centers.length > 0 ? {
    center_count: centers.length,
    dot: !!centers[0].querySelector('[data-testid="u6-adjudication-dot"], [data-testid="u6-adjudication-dot"]') ||
         !!document.querySelectorAll('[data-testid="u6-adjudication-dot"]').length,
    dot_count: document.querySelectorAll('[data-testid="u6-adjudication-dot"]').length,
    bar_count: document.querySelectorAll('[data-testid="u6-adjudication-center"] [role="status"]').length,
    queue_count: document.querySelectorAll('[data-testid="u6-adjudication-queue"]').length,
    restore_count: document.querySelectorAll('[data-testid="u6-adjudication-restore"]').length,
    hide_count: document.querySelectorAll('[data-testid="u6-adjudication-hide"]').length,
  } : { center_count: 0 };
  const entries = window.store ? Object.values(window.store.getState().u6Adjudication.byQuestionId) : [];
  return { dom: inA, store_pending: entries.filter(e => e.status === 'pending').map(e => ({
    q: e.question_id, ch: e.channel_session_id || null, st: e.status })) };
})()
"""


def CLICK_SESSION_JS(title: str) -> str:
    t = json.dumps(title)
    return """
(() => {
  const el = document.querySelector('[title=""" + t + """]');
  if (!el) return {clicked: false, found: false};
  el.click();
  return {clicked: true, found: true};
})()
"""


def INJECT_SIGNAL_JS(session_a: str, question_id: str) -> str:
    ch = json.dumps(session_a)
    q = json.dumps(question_id)
    now = "new Date().toISOString()"
    return """
(() => {
  const sig = {
    signal_id: 'sig_live_e26', signal_type: 'question_card', level: 'L3',
    session_id: 'ses_live_e26_kernel', parent_session_id: null,
    created_at: """ + now + """,
    channel_session_id: """ + ch + """,
    payload: { source: 'governance_submission', question: {
      question_id: """ + q + """, session_id: 'ses_live_e26_kernel',
      submission_id: 'sub_live_e26',
      context_summary: 'E26活测：跨会话盯守与最小化验证',
      deadline_if_any: null,
      options: [ {label: '批准'}, {label: '拒绝'} ] } }
  };
  window.store.dispatch({ type: 'u6Signal/signalReceived', payload: sig });
  return {dispatched: true, q: """ + q + """, channel: """ + ch + """};
})()
"""


async def click_testid(cdp, tid):
    expr = (
        "(() => { const el = document.querySelector('[data-testid=" + json.dumps(tid) + "]');"
        " if (!el) return {clicked: false}; el.click(); return {clicked: true}; })()"
    )
    return await cdp.eval(expr)


async def mark_ignored(cdp, qid):
    expr = (
        "(() => { window.store.dispatch({ type: 'u6Adjudication/markIgnored',"
        " payload: { question_id: " + json.dumps(qid) + " } }); return {ignored: true}; })()"
    )
    return await cdp.eval(expr)


async def main():
    result = {"t_start": time.strftime("%Y-%m-%d %H:%M:%S"), "steps": []}
    t0 = time.time()

    # 步骤1：建双会话（A=注裁决归属 / B=旁观切换）
    tag_a = "E26活测A_%d" % (int(time.time()) % 100000)
    tag_b = "E26活测B_%d" % (int(time.time()) % 100000)
    sess_a = create_session(tag_a)
    sess_b = create_session(tag_b)
    result["sessions"] = {"a": {"id": sess_a, "name": tag_a}, "b": {"id": sess_b, "name": tag_b}}

    qid = "q_live_e26_%d" % (int(time.time()) % 100000)

    async with Cdp() as cdp:
        # 步骤2：导航 agents 页（U6 呈现位挂载页）。先强制 reload——确保 HMR 后
        # 新组件代码完全生效（props/styled 大改，不信任热替换残留态）
        result["reload"] = await cdp.eval("location.reload(); 'reloading'")
        await asyncio.sleep(6.0)
        nav = await cdp.eval(
            "(() => { const u = location.href;"
            " if (!u.includes('/agents')) { location.hash = '#/agents'; return {navigated: true, from: u}; }"
            " return {navigated: false, from: u}; })()"
        )
        result["nav"] = nav
        await asyncio.sleep(2.0)

        # 步骤2.5：确保会话面板打开（showTopics+topicPosition=left——E36 后 eureka 约定
        # 左栏（AgentSidePanel 承载）；折叠态下列表不渲染，title 定位必落空；
        # 幂等 dispatch，已是目标态则无变化）
        ensure = await cdp.eval(
            "(() => { const s = window.store.getState().settings;"
            " if (!s.showTopics) window.store.dispatch({ type: 'settings/setShowTopics', payload: true });"
            " if (s.topicPosition !== 'left') window.store.dispatch({ type: 'settings/setTopicPosition', payload: 'left' });"
            " return { showTopics: window.store.getState().settings.showTopics,"
            " topicPosition: window.store.getState().settings.topicPosition }; })()"
        )
        result["steps"].append({"step": "ensure_sessions_panel", "data": ensure})
        await asyncio.sleep(1.5)

        # 步骤3：切到会话B（先在无裁决视角建立基线）
        r = await cdp.eval(CLICK_SESSION_JS(tag_b))
        result["steps"].append({"step": "click_session_b", "data": r})
        if not (r or {}).get("clicked"):
            # 面板开后列表需再等一拍（AnimatePresence 宽度动画）——二次尝试
            await asyncio.sleep(2.0)
            r = await cdp.eval(CLICK_SESSION_JS(tag_b))
            result["steps"].append({"step": "click_session_b_retry", "data": r})
        await asyncio.sleep(CLICK_SETTLE_S)

        # 步骤4：注入裁决信号（channel_session_id = A）
        inj = await cdp.eval(INJECT_SIGNAL_JS(sess_a, qid))
        result["steps"].append({"step": "inject_signal_channel_a", "data": inj})
        await asyncio.sleep(0.8)

        # 判据1a：会话B视图下，A 的裁决卡不出现（缺陷①修复）
        snap_b1 = await cdp.eval(READ_CENTER_JS)
        result["snap_b_after_inject"] = snap_b1

        # 判据1b：切回会话A → 裁决卡恢复在场（store 不漏）
        ra = await cdp.eval(CLICK_SESSION_JS(tag_a))
        await asyncio.sleep(CLICK_SETTLE_S)
        snap_a1 = await cdp.eval(READ_CENTER_JS)
        result["snap_a_restored"] = {"click": ra, **snap_a1}

        # 判据2a：dot → bar
        c1 = await click_testid(cdp, "u6-adjudication-dot")
        await asyncio.sleep(0.6)
        snap_bar = await cdp.eval(READ_CENTER_JS)

        # 判据2b：bar → hide（最小化：整体收起仅恢复把手）
        c2 = await click_testid(cdp, "u6-adjudication-hide")
        await asyncio.sleep(0.6)
        snap_hidden = await cdp.eval(READ_CENTER_JS)

        # 判据2c：hidden 切走B再切回A——形态记忆（键控：切回仍是 hidden）
        rb = await cdp.eval(CLICK_SESSION_JS(tag_b))
        await asyncio.sleep(CLICK_SETTLE_S)
        snap_b_hidden = await cdp.eval(READ_CENTER_JS)
        ra2 = await cdp.eval(CLICK_SESSION_JS(tag_a))
        await asyncio.sleep(CLICK_SETTLE_S)
        snap_a_back = await cdp.eval(READ_CENTER_JS)

        # 判据2d：restore（恢复）→ dot
        c3 = await click_testid(cdp, "u6-adjudication-restore")
        await asyncio.sleep(0.6)
        snap_restored = await cdp.eval(READ_CENTER_JS)

        result["snap_sequence"] = {
            "bar": {"click_dot": c1, **snap_bar},
            "hidden": {"click_hide": c2, **snap_hidden},
            "b_while_a_hidden": {"click_b": rb, **snap_b_hidden},
            "a_back_still_hidden": {"click_a": ra2, **snap_a_back},
            "restored_dot": {"click_restore": c3, **snap_restored},
        }

        # 步骤5：收口（呈现层忽略——不触账本；合成信号无主进程 submission 记录）
        cleanup = await mark_ignored(cdp, qid)
        await asyncio.sleep(0.8)
        snap_final = await cdp.eval(READ_CENTER_JS)
        result["cleanup"] = {"mark_ignored": cleanup, "snap_final": snap_final}

    # 判定
    d_b1 = (result.get("snap_b_after_inject") or {}).get("dom") or {}
    d_a1 = (result.get("snap_a_restored") or {}).get("dom") or {}
    seq = result.get("snap_sequence") or {}
    d_bar = seq.get("bar", {}).get("dom") or {}
    d_hid = seq.get("hidden", {}).get("dom") or {}
    d_b_hid = seq.get("b_while_a_hidden", {}).get("dom") or {}
    d_a_back = seq.get("a_back_still_hidden", {}).get("dom") or {}
    d_rst = seq.get("restored_dot", {}).get("dom") or {}
    store_pending_ch = {
        e.get("q"): e.get("ch") for e in (result.get("snap_b_after_inject") or {}).get("store_pending") or []
    }

    verdict = {
        # 判据1：切会话后当前会话不显示他会话裁决卡（B 视角 center 零占位）
        "c1_b_view_center_absent": d_b1.get("center_count") == 0,
        # 判据1：切回 A 恢复在场（dot）
        "c1_a_view_center_present_dot": d_a1.get("center_count", 0) >= 1 and d_a1.get("dot_count", 0) >= 1,
        # 判据2：dot→bar→hide 链路
        "c2_bar_opened": d_bar.get("bar_count", 0) >= 1,
        "c2_hidden_collapsed": (
            d_hid.get("center_count", 0) >= 1
            and d_hid.get("restore_count", 0) >= 1
            and d_hid.get("bar_count", 0) == 0
            and d_hid.get("dot_count", 0) == 0
            and d_hid.get("queue_count", 0) == 0
        ),
        # 判据2：hidden 期间他会话（B）零占位
        "c2_b_view_zero_while_hidden": d_b_hid.get("center_count") == 0,
        # 判据3：键控记忆——A 切走再切回仍为 hidden（恢复把手在场）
        "c3_a_back_still_hidden": d_a_back.get("restore_count", 0) >= 1 and d_a_back.get("dot_count", 0) == 0,
        # 判据2：restore → dot 恢复
        "c2_restore_to_dot": d_rst.get("dot_count", 0) >= 1 and d_rst.get("restore_count", 0) == 0,
        # 证据链：store 注入条目带 A 频道戳（器械自检：注入内容可核对）
        "ev_store_pending_channel_is_a": store_pending_ch.get(qid) == sess_a,
        # 收口：忽略后退场（不留悬挂呈现）
        "cleanup_center_exited": ((result.get("cleanup") or {}).get("snap_final") or {}).get("dom", {}).get("center_count") == 0,
    }
    verdict["E26_LIVE_PASS"] = all(verdict.values())
    result["verdict"] = verdict
    result["elapsed_s"] = round(time.time() - t0, 1)
    result["t_end"] = time.strftime("%Y-%m-%d %H:%M:%S")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "live_e26.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(verdict, ensure_ascii=False, indent=2))
    return 0 if verdict["E26_LIVE_PASS"] else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
