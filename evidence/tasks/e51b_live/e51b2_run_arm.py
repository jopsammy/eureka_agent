# -*- coding: utf-8 -*-
"""E51-b 第二轮扩容实验驱动器（修复后代码；零产品代码改动；探针只落 test_reports/e51b_live/）。

四臂/场景矩阵（人类附加要求「多构造不同的情况来进行复现」）：
  A 臂 = 纯长文本基线（8 轮，不拉 subagent）——与第一轮 A1/A2/A5 同形态，修复后重测
  B 臂 = 委派场景（8 轮 + r3 真实拉起 1 个 explore subagent）——与第一轮 B1/B2/B5 同形态
  C 臂 = 锁线场景（复用带 kernel 会话映射的种子会话 session_1790739802504_oy505msi7，3 轮）
         ——E51-c GN-004 O-1 会话级活测复测：第一轮 A3/B3 同形态（kernel 会话复用回灌残块），
         验证修复后 T6 转阴（subWriting>0 恒真消除 + 提交锁解除）
  D 臂 = 混合负载（8 轮 + r3 与 r6 各拉起 1 个 explore subagent）——剂量-反应增量

相对第一轮的器械增强（第一轮 T4/T5 未决项承接）：
  ① 事件级订阅替代纯 0.6s 轮询：包装 store.dispatch 记录 newMessages/messageBlocks
     动作时序（performance.now 毫秒级），fb/done 双通道（轮询值 + 事件值）对照，
     量化第一轮 T4 轮询量化伪影。
  ② char/s 与 token/s 双指标：SNAP 增 replyChars/usage/metrics；渲染面 char/s 曲线
     逐轮记录。
  ③ 核侧速度对齐：经 kernel HTTP API（GET /session/{id}/message，只读）取 assistant
     消息的 time.created/completed 与 tokens——核侧 token/s、char/s 与渲染面时序对齐，
     分离「慢在核 vs 慢在渲染面」；渲染滞后 = t_done(渲染) - time.completed(核)。
  ④ C 臂锁线判据窗口标定：V-C1 = subBlocks 首次 >0 后 60s 内 subWriting 归 0
     （标定：reconcile 为首次非空同步执行 + persist 异步；第一轮 A3 修前 485 轮询×0.6s
     ≈291s 恒不收敛，修后单次收敛实测预期 <5s，60s = 12× 余量）。
     V-C2 = r2 提交不被锁（FIRE 后 15s 内消息计数增加；第一轮锁检测同口径 5s×3）。
用法：python e51b2_run_arm.py --arm A|B|C|D --run 1 --tag A11
"""
import argparse
import asyncio
import json
import os
import sqlite3
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import requests
import websockets

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import runtime_ports as rp  # noqa: E402

# 语料与委派指令严格复用第一轮（同文同长 = 基线可比性的前提）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e51b_run_arm import (  # noqa: E402
    CORPUS,
    REPLY_GUARD,
    SUBAGENT_PROMPT,
    SUBAGENT_PROMPT_HEAD,
)

CDP = rp.cdp_url()
OUT_DIR = Path(r"d:\eureka_agent\test_reports\e51b_live")
HERE_PS = Path(os.path.dirname(os.path.abspath(__file__)))
USER_DATA = Path(r"d:\eureka_agent\test_reports\e51_userdata")

# （弃用记录）getStatus 猴补丁源：DIAG3 红证——window.api 经 contextBridge 深冻结，
# 包装不可写；处置改为「启动器 EUREKA_API_PORT + 双写对齐」（见 ALIGN_ACTUAL_PORT_JS 注释）。

STABLE_S = float(os.environ.get("E51B_STABLE_S", "75"))  # reload 后稳定窗（同第一轮）
SETTLE_S = 3.0
POLL_S = 0.6
ROUND_TIMEOUT_S = 300.0
GAP_S = 4.0

# C 臂锁线判据窗口（标定依据见模块 docstring ④）
C_SETTLE_WINDOW_S = 60.0
# C 臂目标会话（第一轮 A3/B3 锁线现场同会话；kernel 映射 ses_f0f968ad3ffe8fQQt199wieJjn）
C_AGENT_ID = "agent_1786455138768_4d2dad0c"
C_SESSION_ID = "session_1790739802504_oy505msi7"

ARM_DESIGN = {
    "A": {"rounds": 8, "subagent_rounds": set(), "new_session": True},
    "B": {"rounds": 8, "subagent_rounds": {3}, "new_session": True},
    "C": {"rounds": 3, "subagent_rounds": set(), "new_session": False},
    "D": {"rounds": 8, "subagent_rounds": {3, 6}, "new_session": True},
}

_SUB_TAIL = SUBAGENT_PROMPT[len(SUBAGENT_PROMPT_HEAD):]


def subagent_prompt(corpus_idx: int) -> str:
    """D 臂 r6 等同形委派提示：同指令尾、背景段取对应语料前 700 字符。"""
    return CORPUS[corpus_idx][:700] + _SUB_TAIL


# ---------------- CDP 基建（与第一轮同手法） ----------------

def get_page_ws():
    for t in requests.get(f"{CDP}/json/list", timeout=5).json():
        if t.get("type") == "page" and "127.0.0.1:517" in t.get("url", ""):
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

    async def ev(self, expr, timeout=45):
        for attempt in range(4):
            try:
                res = await self.call("Runtime.evaluate",
                                      {"expression": expr, "awaitPromise": True, "returnByValue": True},
                                      timeout=timeout + 15)
            except RuntimeError as e:
                if "Inspected target navigated" in str(e) and attempt < 3:
                    await asyncio.sleep(1.5)
                    continue
                raise
            if res.get("exceptionDetails"):
                return {"__js_exception__": json.dumps(res["exceptionDetails"], ensure_ascii=False)[:400]}
            return res.get("result", {}).get("value")


FILL_JS = r"""
((t) => {
  const ta = document.querySelector('textarea');
  if (!ta) return { ok: false, why: 'no textarea' };
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, t);
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  return { ok: true, len: String(ta.value).length };
})
"""

FIRE_JS = r"""
(() => {
  const ta = document.querySelector('textarea');
  if (!ta) return { ok: false, why: 'no textarea' };
  const enter = new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true });
  ta.dispatchEvent(enter);
  return { ok: true };
})()
"""

# SNAP 第二轮扩展：replyChars（末条 assistant 文本块字符量）/ usage / metrics / subStatuses
SNAP_JS = r"""
(() => {
  try {
    const s = window.store.getState();
    const nm = s.messages || {};
    const topic = nm.currentTopicId;
    const ids = (nm.messageIdsByTopic || {})[topic] || [];
    const last = ids.length ? (nm.entities || {})[ids[ids.length - 1]] : null;
    const ents = (s.messageBlocks || {}).entities || {};
    const lastBlocks = last && Array.isArray(last.blocks)
      ? last.blocks.map(b => ents[b]).filter(Boolean) : [];
    const allSub = Object.values(ents).filter(b => b && b.type === 'subagent');
    let replyChars = 0;
    for (const b of lastBlocks) {
      if (b && b.type === 'text' && typeof b.content === 'string') replyChars += b.content.length;
    }
    return {
      topic, n: ids.length,
      lastRole: last ? last.role : null,
      lastStatus: last ? (last.status || null) : null,
      lastNBlocks: lastBlocks.length,
      lastWriting: lastBlocks.some(b => b.type === 'subagent' && b.status === 'writing'),
      loading: !!(nm.loadingByTopic || {})[topic],
      subBlocks: allSub.length,
      subWriting: allSub.filter(b => b.status === 'writing').length,
      subStatuses: allSub.map(b => b.status || null),
      replyChars,
      usage: last && last.usage ? last.usage : null,
      metrics: last && last.metrics ? last.metrics : null,
      ta: document.querySelectorAll('textarea').length,
      vis: document.visibilityState
    };
  } catch (e) { return { __err__: String(e) }; }
})()
"""

DO_EXPORT = r"""
(async () => {
  try {
    if (!window.api || !window.api.blackbox || !window.api.blackbox.exportDiagnostics) {
      return JSON.stringify({ok: false, stage: 'preload_missing'});
    }
    const r = await window.api.blackbox.exportDiagnostics(%s);
    return JSON.stringify({ok: true, exportPath: r && r.exportPath});
  } catch (e) {
    return JSON.stringify({ok: false, stage: 'invoke_error', err: String(e).slice(0, 200)});
  }
})()
"""

# C1 红证（2026-10-02，器械红 → 产品副产物红登记）：getStatus→config.get() 在
# 「disk-cache fallback 加载 + 顺延」组合下回报**期望口** 23333（自愈重载覆盖
# syncRuntimePort 的运行时口），而实际绑定 23334（dev_C1.log "API server started
# {port: 23334}"）——渲染层 apiServerActualPort 被回填成期望口 → 寻址串到打包版
# Cherry Studio（pid 28264 持 23333）→ agents 拉取打错实例、activeAgentId 永不选出。
# 处置：ENSURE_API_JS 只负责「确保运行」；真实绑定口改由探针 python 侧以
# **apiKey 身份鉴别**扫描确认（只有本实例接受本实例 apiKey），再经
# runtime/setApiServerActualPortAction 把渲染寻址覆盖层纠正到真实口
# （E60 设计本意；探针级，不写穿持久化期望口）。
ENSURE_API_JS = r"""
(async () => {
  try {
    let st = await window.api.apiServer.getStatus();
    let started = false;
    if (!st.running) { started = true; await window.api.apiServer.start(); }
    for (let i = 0; i < 25; i++) {
      st = await window.api.apiServer.getStatus();
      if (st.running) break;
      await new Promise(r => setTimeout(r, 1000));
    }
    return JSON.stringify({ started, running: st.running,
                            reported_port: st.config ? st.config.port : null });
  } catch (e) { return JSON.stringify({ err: String(e) }); }
})()
"""

# DIAG3 红证（2026-10-02）：window.api 经 contextBridge 暴露（深冻结）——getStatus
# 猴补丁不可写；且渲染寻址回退链 = actualPort ?? settings.apiServer.port，agents 页
# 无人调 getStatus 时 actualPort 恒 null → 回退持久化期望口（23333=打包版）→ 全链串扰。
# 处置第二环（第一环 = 启动器 EUREKA_API_PORT）：双写对齐——settings 期望口（持久化层，
# 第一轮 ENSURE_API 同手法先例）+ runtime 实际口覆盖层，使回退链任一层都落到真实口。
ALIGN_ACTUAL_PORT_JS = r"""
((p) => {
  try {
    window.store.dispatch({ type: 'settings/setApiServerPort', payload: p });
    window.store.dispatch({ type: 'runtime/setApiServerActualPortAction', payload: p });
    return { ok: true,
             settings_port: window.store.getState().settings.apiServer.port,
             readback: window.store.getState().runtime.apiServerActualPort };
  } catch (e) { return { ok: false, err: String(e) }; }
})(%s)
"""


def read_api_key() -> str | None:
    """本实例 apiKey（userData 磁盘缓存配置；只有本实例 apiServer 接受它）。"""
    try:
        cfg = json.loads((USER_DATA / "api-server-config-cache.json").read_text(encoding="utf-8"))
        return cfg.get("apiKey")
    except Exception:  # noqa: BLE001
        return None


def discover_our_api_port(api_key: str | None):
    """apiKey 身份鉴别扫描：23333..23353 中接受本实例 apiKey 的口 = 本实例真实绑定口。"""
    if not api_key:
        return None, "no-api-key"
    hits = []
    for port in range(23333, 23354):
        try:
            r = requests.get(f"http://127.0.0.1:{port}/v1/agents?limit=1",
                             headers={"Authorization": f"Bearer {api_key}"}, timeout=2)
            if r.status_code == 200:
                hits.append(port)
        except Exception:  # noqa: BLE001
            continue
    if len(hits) == 1:
        return hits[0], "ok"
    if hits:
        return hits[0], f"ambiguous:{hits}"
    return None, "no-hit"

BOOTSTRAP_JS = r"""
(async () => {
  const out = {};
  try {
    const s = window.store.getState();
    if (!s.settings.apiServer.enabled) {
      window.store.dispatch({ type: 'settings/setApiServerEnabled', payload: true });
      out.enabled_dispatched = true;
    }
  } catch (e) { out.dispatch_err = String(e); }
  try {
    const st = await window.api.apiServer.getStatus();
    if (!st.running) { await window.api.apiServer.start(); out.started = true; }
    out.running = (await window.api.apiServer.getStatus()).running;
  } catch (e) { out.start_err = String(e); }
  return JSON.stringify(out);
})()
"""

ONBOARD_JS = r"""
(() => {
  const k = 'onboarding-completed';
  try {
    if (localStorage.getItem(k) !== 'true') {
      localStorage.setItem(k, 'true');
      setTimeout(() => location.reload(), 200);
      return { set: true, reloading: true };
    }
    return { set: false, reloading: false };
  } catch (e) { return { err: String(e) }; }
})()
"""

# 增强①：事件级订阅——包装 store.dispatch，毫秒级记录 newMessages/messageBlocks 动作。
# C1-rerun 红证：页面在 wait_page_ready 后发生了一次额外导航（hook 求值时
# performance.now() 仅 141ms、window.store 尚未注入）——改异步版：先等 store 在场
# （≤60s）再包装；并配 ensure_hook 在 baseline 前/轮循环前复检重装。
EVENT_HOOK_JS = r"""
(async () => {
  if (window.__e51b2 && window.__e51b2.wrapped) {
    return { ok: true, already: true, n: window.__e51b2.ev.length, wrapped: true };
  }
  for (let i = 0; i < 60; i++) {
    if (window.store && window.store.getState) break;
    await new Promise(r => setTimeout(r, 1000));
  }
  if (!(window.store && window.store.getState)) return { ok: false, why: 'store-absent-60s' };
  const rec = { ev: [], t0perf: performance.now(), t0wall: Date.now(), wrapped: false, err: null };
  window.__e51b2 = rec;
  try {
    const store = window.store;
    const orig = store.dispatch;
    const wrapped = function (action) {
      try {
        const ty = action && action.type;
        if (typeof ty === 'string' && /^(newMessages|messageBlocks)\//.test(ty)) {
          const p = action.payload || {};
          rec.ev.push([Math.round(performance.now()), ty, {
            id: p.id || p.messageId || (p.message && p.message.id) || null,
            role: p.role || (p.message && p.message.role) || null,
            status: p.status || (p.updates && p.updates.status) || null,
            btype: typeof p.type === 'string' ? p.type : null,
            clen: typeof p.content === 'string' ? p.content.length : null
          }]);
        }
      } catch (e) {}
      return orig.call(this, action);
    };
    // C1 红证：直接赋值静默失败（err 未返回，排障后补 defineProperty 兜底 + err 透出）
    try {
      store.dispatch = wrapped;
      if (store.dispatch !== wrapped) throw new Error('assign-no-op');
    } catch (e1) {
      try {
        Object.defineProperty(store, 'dispatch', { value: wrapped, writable: true, configurable: true });
      } catch (e2) { rec.err = String(e1) + ' | ' + String(e2); }
    }
    rec.wrapped = (store.dispatch === wrapped);
  } catch (e) { rec.err = String(e); }
  return { ok: true, wrapped: rec.wrapped, err: rec.err, t0perf: rec.t0perf, t0wall: rec.t0wall };
})()
"""

EVENT_DRAIN_JS = r"""
(() => {
  const r = window.__e51b2;
  if (!r) return null;
  const ev = r.ev; r.ev = [];
  return { ev, t0perf: r.t0perf, t0wall: r.t0wall, wrapped: r.wrapped };
})()
"""

# C 臂：显式选中锁线种子会话（runtime/setActiveSessionIdAction，Sessions.tsx:141 同动作）
C_SELECT_JS = r"""
((agentId, sessionId) => {
  try {
    window.store.dispatch({ type: 'runtime/setActiveSessionIdAction', payload: { agentId, sessionId } });
    return { ok: true };
  } catch (e) { return { ok: false, err: String(e) }; }
})(%s, %s)
"""


async def ensure_hook(cdp, rec, where: str):
    """事件钩子复检/重装（对抗 C1-rerun 红证的额外导航抹上下文）。"""
    h = await cdp.ev(EVENT_HOOK_JS, timeout=90)
    rec.setdefault("event_hook_checks", []).append({"where": where, "hook": h})
    ok = isinstance(h, dict) and (h.get("wrapped") or h.get("already"))
    if not ok:
        rec["anomalies"].append(f"事件钩子 @{where} 未生效：{h}")
    return ok


async def export_pack(cdp, target_dir: Path):
    target_dir.mkdir(parents=True, exist_ok=True)
    r = json.loads(await cdp.ev(DO_EXPORT % json.dumps(str(target_dir))))
    if not r.get("ok"):
        return None, r
    p = Path(r["exportPath"])
    snap_file = p / "snapshot.json"
    if not snap_file.exists():
        return str(p), {"__missing__": "snapshot.json"}
    probe = (json.loads(snap_file.read_text(encoding="utf-8")).get("rendererProbe")) or {}
    return str(p), probe


async def wait_store(cdp, timeout_s=180):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            v = await cdp.ev("(() => ({ok: !!(window.store && window.store.getState)}))()")
        except Exception:  # noqa: BLE001
            v = None
        if isinstance(v, dict) and v.get("ok"):
            return True
        await asyncio.sleep(3)
    return False


async def ensure_onboarded(cdp, rec):
    ok = await wait_store(cdp)
    if not ok:
        rec["anomalies"].append("ensure_onboarded: store 180s 未就绪")
        return False
    ob = await cdp.ev(ONBOARD_JS)
    rec["onboarding_fix"] = ob
    reloaded = isinstance(ob, dict) and bool(ob.get("reloading"))
    if reloaded:
        if not await wait_store(cdp):
            rec["anomalies"].append("ensure_onboarded: reload 后 store 180s 未就绪")
            return False
        await asyncio.sleep(3)
    return True


async def wait_page_ready(cdp, timeout_s=240, need_textarea=True):
    t0 = time.time()
    boot = None
    while time.time() - t0 < timeout_s:
        v = await cdp.ev("(() => ({ok: !!(window.store && window.store.getState), "
                         "rs: document.readyState, ta: document.querySelectorAll('textarea').length}))()")
        if isinstance(v, dict) and v.get("ok"):
            if v.get("ta", 0) > 0 or not need_textarea:
                if boot is not None:
                    v["bootstrap"] = boot
                return v
            if boot is None and time.time() - t0 > 15:
                boot = await cdp.ev(BOOTSTRAP_JS)
        await asyncio.sleep(3)
    raise RuntimeError("页面在超时内未就绪（store/textarea 缺席）")


async def new_session(cdp):
    """新建空会话（A/B/D 臂；第一轮修复⑤路径原样沿用）。"""
    agent_ready = False
    for _ in range(20):
        v = await cdp.ev("(() => { const c = (window.store.getState().runtime || {}).chat || {};"
                         " return { aid: c.activeAgentId || null }; })()")
        if isinstance(v, dict) and v.get("aid"):
            agent_ready = True
            break
        await asyncio.sleep(2)
    rec = {"agent_ready": agent_ready}
    if not agent_ready:
        rec["click"] = {"clicked": False, "why": "agent-not-selected-40s"}
        return rec
    try:
        await cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "modifiers": 2,
                                                  "key": "n", "code": "KeyN",
                                                  "windowsVirtualKeyCode": 78, "nativeVirtualKeyCode": 78})
        await cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "modifiers": 2,
                                                  "key": "n", "code": "KeyN",
                                                  "windowsVirtualKeyCode": 78, "nativeVirtualKeyCode": 78})
        rec["ctrl_n"] = True
    except Exception as e:  # noqa: BLE001
        rec["ctrl_n_err"] = str(e)
    await asyncio.sleep(SETTLE_S)
    mid = await cdp.ev(SNAP_JS)
    rec["topic_after_ctrl_n"] = (mid or {}).get("topic")
    if (mid or {}).get("topic"):
        rec["click"] = {"clicked": True, "how": "ctrl-n"}
        return rec
    panel = await cdp.ev(r"""
(() => {
  const s = window.store.getState().settings;
  window.store.dispatch({ type: 'settings/setTopicPosition', payload: 'right' });
  window.store.dispatch({ type: 'settings/setShowTopics', payload: true });
  return { topicPosition: window.store.getState().settings.topicPosition,
           showTopics: window.store.getState().settings.showTopics };
})()""")
    rec["panel"] = panel
    for attempt in range(3):
        await asyncio.sleep(2.0)
        clicked = await cdp.ev(r"""
(() => {
  const cands = [...document.querySelectorAll('button')].filter(b => {
    const s = ((b.getAttribute('title') || '') + ' ' + (b.getAttribute('aria-label') || '') + ' '
               + (b.textContent || '') + ' ' + (b.getAttribute('data-testid') || '')).toLowerCase();
    return /添加会话|新建会话|新会话|add session|new session/.test(s)
      && !/导出|export|删除|delete|重命名|rename/.test(s);
  });
  if (!cands.length) return { clicked: false, why: 'no-candidate',
                              nbtn: document.querySelectorAll('button').length };
  cands[0].click();
  return { clicked: true, how: 'add-button', text: (cands[0].textContent || '').trim().slice(0, 24) };
})()""")
        rec[f"click_try{attempt}"] = clicked
        await asyncio.sleep(SETTLE_S)
        after = await cdp.ev(SNAP_JS)
        topic_after = (after or {}).get("topic")
        if (clicked or {}).get("clicked") and topic_after:
            rec["topic_after"] = topic_after
            rec["click"] = {"clicked": True, "how": "add-button"}
            return rec
        if not (clicked or {}).get("clicked"):
            break
    after = await cdp.ev(SNAP_JS)
    rec["topic_after"] = (after or {}).get("topic")
    rec["click"] = {"clicked": False, "why": "topic-still-null"}
    return rec


async def select_lock_session(cdp, rec):
    """C 臂：等 activeAgentId 后显式选中锁线种子会话，等 topic 落位。"""
    agent_ready = False
    for _ in range(20):
        v = await cdp.ev("(() => { const c = (window.store.getState().runtime || {}).chat || {};"
                         " return { aid: c.activeAgentId || null }; })()")
        if isinstance(v, dict) and v.get("aid"):
            agent_ready = True
            break
        await asyncio.sleep(2)
    sel = {"agent_ready": agent_ready}
    if not agent_ready:
        sel["selected"] = False
        sel["why"] = "agent-not-selected-40s"
        return sel
    r = await cdp.ev(C_SELECT_JS % (json.dumps(C_AGENT_ID), json.dumps(C_SESSION_ID)))
    sel["dispatch"] = r
    want_topic = f"agent-session:{C_SESSION_ID}"
    # C1-r5 红证：inputbar（textarea）随 activeSessionId 即渲染、提交按会话寻址——
    # topic 并非提交前提；A3 的 topic 是 r1 核快照 REPLACE→计数变化→effect 重跑
    # →loadTopicMessagesThunk 才被动落位。等 textarea（≤30s）即可；
    # topic 由探针直接 dispatch setCurrentTopicId 落位（=loadTopicMessagesThunk 首步，
    # messageThunk.ts:1986 同动作；A3 时本地无缓存，语义等价），供 SNAP 轮询读对 topic。
    s = None
    ta_ok = False
    for _ in range(15):  # 15 × 2s = 30s
        await asyncio.sleep(2)
        s = await cdp.ev(SNAP_JS)
        if (s or {}).get("ta"):
            ta_ok = True
            break
    sel["ta_ok"] = ta_ok
    topic_ok = False
    if ta_ok:
        st = await cdp.ev(
            "(() => { try { window.store.dispatch({ type: 'newMessages/setCurrentTopicId',"
            f" payload: {json.dumps(want_topic)} }}); return {{ ok: true, topic: window.store.getState().messages.currentTopicId }};"
            " } catch (e) { return { ok: false, err: String(e) }; } })()")
        sel["topic_dispatch"] = st
        topic_ok = isinstance(st, dict) and st.get("topic") == want_topic
    sel["topic_ok"] = topic_ok
    sel["selected"] = bool(agent_ready and ta_ok)
    if not topic_ok:
        rec_anomaly = "topic 直派未落位（提交流程会自行落位，SNAP 读数或受影响）"
        sel["topic_warning"] = rec_anomaly
    return sel


# ---------------- 增强③：核侧只读探针 ----------------

def lookup_kernel_session_id(agent_session_db: Path, session_id: str):
    """从活 agents.db 只读查 cherry 会话 → kernel 会话映射。"""
    try:
        con = sqlite3.connect(f"file:{agent_session_db}?mode=ro", uri=True, timeout=3)
        try:
            row = con.execute(
                "SELECT agent_session_id FROM sessions WHERE id = ?", (session_id,)).fetchone()
            return row[0] if row and row[0] else None
        finally:
            con.close()
    except Exception:  # noqa: BLE001
        return None


def kernel_port_candidates():
    cands = []
    p = rp.discover("kernel")
    if p:
        cands.append(int(p))
    for p in range(4096, 4104):
        if p not in cands:
            cands.append(p)
    return cands


def kernel_probe(t_run_start_ms: float, kernel_sid_hint: str | None):
    """只读探 kernel：找本 run 的 kernel 会话，取 assistant 消息 time/tokens。

    返回 dict（含 raw 摘要）；任何失败如实记录，不伪造。"""
    out = {"kernel_sid_hint": kernel_sid_hint, "found": False}
    base = None
    sessions = None
    fallback = None
    for port in kernel_port_candidates():
        try:
            r = requests.get(f"http://127.0.0.1:{port}/session", timeout=4)
            if r.status_code != 200:
                continue
            slist = r.json()
            if not isinstance(slist, list):
                continue
            if fallback is None:
                fallback = (port, slist)
            # 串扰防护（打包版可能另持 kernel）：优先「会话表含本 run 映射 sid」的口
            if kernel_sid_hint and any(s.get("id") == kernel_sid_hint for s in slist):
                base, sessions = f"http://127.0.0.1:{port}", slist
                out["port"] = port
                out["identity"] = "sid-match"
                break
        except Exception:  # noqa: BLE001
            continue
    if base is None and fallback is not None:
        port, sessions = fallback
        base = f"http://127.0.0.1:{port}"
        out["port"] = port
        out["identity"] = "first-responding(FALLBACK)"
    if not base or not isinstance(sessions, list):
        out["err"] = "kernel /session 不可达或非 list"
        return out
    out["n_sessions"] = len(sessions)
    # 选会话：hint 优先；否则取 run 开始后 updated 最新者
    def s_updated(s):
        t = (s.get("time") or {})
        return t.get("updated") or t.get("created") or 0
    target = None
    if kernel_sid_hint:
        target = next((s for s in sessions if s.get("id") == kernel_sid_hint), None)
    if target is None:
        recent = [s for s in sessions if s_updated(s) >= t_run_start_ms - 10_000]
        if recent:
            target = max(recent, key=s_updated)
    if target is None:
        out["err"] = "未定位本 run kernel 会话"
        return out
    sid = target.get("id")
    out["kernel_session_id"] = sid
    try:
        r = requests.get(f"{base}/session/{sid}/message", timeout=10)
        if r.status_code != 200:
            out["err"] = f"/message HTTP {r.status_code}"
            return out
        msgs = r.json()
    except Exception as e:  # noqa: BLE001
        out["err"] = f"/message 异常 {e}"
        return out
    out["found"] = True
    assistants = []
    for m in (msgs if isinstance(msgs, list) else []):
        info = (m or {}).get("info") or {}
        if info.get("role") != "assistant":
            continue
        tm = info.get("time") or {}
        tok = info.get("tokens") or {}
        parts = (m or {}).get("parts") or []
        chars = sum(len(p.get("text") or "") for p in parts if isinstance(p, dict))
        assistants.append({
            "id": info.get("id"),
            "created": tm.get("created"),
            "completed": tm.get("completed"),
            "tokens_in": tok.get("input"),
            "tokens_out": tok.get("output"),
            "tokens_reasoning": tok.get("reasoning"),
            "chars": chars,
            "in_run": bool(tm.get("created") and tm["created"] >= t_run_start_ms - 2000),
        })
    assistants.sort(key=lambda a: a.get("created") or 0)
    out["assistants"] = assistants
    out["assistants_in_run"] = [a for a in assistants if a["in_run"]]
    return out


def derive_round_from_events(events, t_submit_perf_ms):
    """增强①：事件级 fb/done 推导（离线主通道；此处只给当轮摘要）。

    fb_event = 首个 assistant addMessage 类动作的 perf 时刻 - t_submit。
    事件形态未预先假定——原始事件全量落 json，推导规则见实验报告。"""
    if not events:
        return {}
    evs = events.get("ev") or []
    t0perf = events.get("t0perf")
    t0wall = events.get("t0wall")
    adds = [e for e in evs if isinstance(e, list) and len(e) >= 3
            and "addMessage" in str(e[1]) and (e[2] or {}).get("role") == "assistant"]
    first_add = adds[0] if adds else None
    succ = [e for e in evs if isinstance(e, list) and len(e) >= 3
            and (e[2] or {}).get("status") == "success"]
    last_succ = succ[-1] if succ else None
    return {
        "n_events": len(evs),
        "t0perf": t0perf, "t0wall": t0wall,
        "fb_event_perf": first_add[0] if first_add else None,
        "done_event_perf": last_succ[0] if last_succ else None,
    }


async def run(args):
    tag = args.tag
    arm = args.arm
    design = ARM_DESIGN[arm]
    n_rounds = design["rounds"]
    sub_rounds = design["subagent_rounds"]
    out_json = OUT_DIR / f"run_{tag}.json"
    rec = {
        "tag": tag, "arm": arm, "run_no": args.run, "round": 2,
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "design": {"rounds": n_rounds, "subagent_rounds": sorted(sub_rounds),
                   "new_session": design["new_session"],
                   "stable_s": STABLE_S, "poll_s": POLL_S, "round_timeout_s": ROUND_TIMEOUT_S,
                   "c_settle_window_s": C_SETTLE_WINDOW_S if arm == "C" else None},
        "asserts": {}, "rounds": [], "packs": {}, "events": {}, "kernel_side": {},
        "anomalies": [],
    }
    t0 = time.time()
    t_run_start_ms = t0 * 1000.0

    for _ in range(100):
        try:
            get_page_ws()
            break
        except Exception:  # noqa: BLE001
            await asyncio.sleep(3)
    async with Cdp() as cdp:
        await cdp.call("Page.enable")
        await cdp.call("Page.bringToFront")
        await cdp.ev("(() => { if (!location.hash.includes('/agents')) location.hash = '#/agents'; return location.hash; })()")
        await asyncio.sleep(SETTLE_S)
        if not await ensure_onboarded(cdp, rec):
            raise RuntimeError("引导页修复失败（见 anomalies/onboarding_fix）")
        await wait_page_ready(cdp)

        # ---- 探针级端口自对齐第一步（boot0 上）：确保 apiServer 运行 + apiKey 身份鉴别
        #      发现真实绑定口。C1 红证（2/2 复测）：getStatus 回报期望口 23333 ≠ 实际绑定
        #      23334（顺延）→ 渲染寻址串打包版。须先于正式 reload——补丁要在开窗前注入。----
        align = await cdp.ev(ENSURE_API_JS)
        try:
            rec["probe_alignment"] = json.loads(align) if isinstance(align, str) else {"raw": align}
        except ValueError:
            rec["probe_alignment"] = {"raw": align}
        if not (rec["probe_alignment"] or {}).get("running"):
            rec["anomalies"].append(f"探针级 API Server 未就绪：{rec['probe_alignment']}")
        api_key = read_api_key()
        our_port, how = await asyncio.to_thread(discover_our_api_port, api_key)
        rec["api_port_discovery"] = {"our_port": our_port, "how": how,
                                     "getStatus_reported": (rec["probe_alignment"] or {}).get("reported_port")}
        if not our_port:
            rec["anomalies"].append(f"本实例真实 API 口未发现（{how}）——寻址可能串到他实例")

        # ---- 探针级端口自对齐第二步：双写对齐（DIAG3 修订：settings 期望口 + runtime
        #      实际口；getStatus 猴补丁已被 contextBridge 冻结证伪，弃用）----
        if our_port:
            al = await cdp.ev(ALIGN_ACTUAL_PORT_JS % our_port)
            rec["actual_port_align"] = al
            if not (isinstance(al, dict) and al.get("readback") == our_port
                    and al.get("settings_port") == our_port):
                rec["anomalies"].append(f"端口双写对齐失败：{al}")

        # ---- reload 开窗（longTaskCount 归零；同第一轮口径）----
        rec["t_reload"] = datetime.now().isoformat(timespec="milliseconds")
        await cdp.call("Page.reload")
        await wait_page_ready(cdp)

        # ---- reload 后复核：settings 期望口经 redux-persist 应幸存；actualPort 允许为
        #      null（回退期望口已正确）或被 useApiServer 回填——只复核期望口，缺失补刀。----
        if our_port:
            v = None
            for _ in range(15):
                v = await cdp.ev("(() => ({ s: window.store.getState().settings.apiServer.port, "
                                 "p: (window.store.getState().runtime || {}).apiServerActualPort, "
                                 "h: location.hash }))()")
                if isinstance(v, dict) and v.get("s") == our_port and "/agents" in str(v.get("h")):
                    break
                if isinstance(v, dict) and "/agents" not in str(v.get("h")):
                    await cdp.ev("(() => { location.hash = '#/agents'; return location.hash; })()")
                await asyncio.sleep(2)
            rec["actual_port_readback"] = v
            if not (isinstance(v, dict) and v.get("s") == our_port):
                al2 = await cdp.ev(ALIGN_ACTUAL_PORT_JS % our_port)
                rec["actual_port_realign"] = al2
                if not (isinstance(al2, dict) and al2.get("settings_port") == our_port):
                    rec["anomalies"].append(f"reload 后期望口复核失败：{al2}")

        # ---- 可见性对齐（第一轮全部 run 为 visibility=hidden；C1 实测本轮默认 visible。
        #      C1-rerun 红证：Electron CDP 无 Browser.getWindowForTarget（-32601）——
        #      改经 PowerShell user32 ShowWindowAsync(SW_MINIMIZE)，严格限定本实例进程树）----
        try:
            root_pid = int((OUT_DIR / f"dev_{tag}.pid").read_text(encoding="utf-8").strip())
            mp = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                 "-File", str(HERE_PS / "e51b2_minimize.ps1"), "-RootPid", str(root_pid)],
                capture_output=True, text=True, timeout=60)
            rec["visibility_align"] = {"method": "ps-user32", "rc": mp.returncode,
                                       "out": (mp.stdout or "").strip()[:300]}
            await asyncio.sleep(2)
            vis = await cdp.ev("(() => ({ vis: document.visibilityState }))()")
            rec["visibility_align"]["vis"] = (vis or {}).get("vis")
            if (vis or {}).get("vis") != "hidden":
                rec["anomalies"].append(f"窗口最小化后可见性仍非 hidden（与第一轮基线不同态）：{rec['visibility_align']}")
        except Exception as e:  # noqa: BLE001
            rec["visibility_align"] = {"minimized": False, "err": str(e)[:200]}
            rec["anomalies"].append(f"窗口最小化失败（可见性与第一轮基线不同态）：{str(e)[:160]}")

        # ---- 增强①：事件钩子安装（对齐后、会话准备前；异步等 store 在场）----
        rec["event_hook"] = await ensure_hook(cdp, rec, "post-align")

        # ---- 会话准备：A/B/D 新建空会话（修复⑤路径）；C 显式选中锁线种子会话 ----
        if design["new_session"]:
            ns = await new_session(cdp)
            rec["new_session"] = ns
            session_ready = bool(((ns or {}).get("click") or {}).get("clicked"))
        else:
            sel = await select_lock_session(cdp, rec)
            rec["lock_session_select"] = sel
            session_ready = bool((sel or {}).get("selected"))
        await asyncio.sleep(2.0)
        s_ns = await cdp.ev(SNAP_JS)
        if not (s_ns or {}).get("ta"):
            rec["anomalies"].append(f"会话准备后 textarea 缺席（snap={s_ns}）")

        # ---- 稳定窗前复检钩子（稳定窗内若再导航，baseline 前还有重装机会）----
        await ensure_hook(cdp, rec, "pre-stable")
        await asyncio.sleep(STABLE_S)
        await ensure_hook(cdp, rec, "pre-baseline")

        # ---- baseline 导出 ----
        pdir, probe = await export_pack(cdp, OUT_DIR / f"pack_{tag}_baseline")
        rec["packs"]["baseline"] = {"exportPath": pdir, "rendererProbe": probe}
        rec["asserts"]["baseline_pack_ok"] = bool(pdir) and isinstance(probe.get("longTaskCount"), int)
        rec["baseline_lt"] = {"count": probe.get("longTaskCount"), "max": probe.get("longTaskMaxMs"),
                              "p50": probe.get("elDelayP50Ms"), "p99": probe.get("elDelayP99Ms")}

        s0 = await cdp.ev(SNAP_JS)
        rec["topic"] = (s0 or {}).get("topic")
        n0 = (s0 or {}).get("n") or 0
        rec["n_before"] = n0
        sub0 = (s0 or {}).get("subBlocks") or 0
        rec["sub_blocks_baseline"] = sub0
        if (s0 or {}).get("subWriting", 0) > 0:
            rec["anomalies"].append(
                f"启动即有 writing 残留块 x{s0['subWriting']}（delegatedRunning 恒真风险）")

        # C 臂：kernel 会话映射提示（直接已知；也查 db 验证）
        kernel_sid_hint = None
        if arm == "C":
            kernel_sid_hint = lookup_kernel_session_id(USER_DATA / "Data" / "agents.db", C_SESSION_ID)
            rec["kernel_sid_hint_db"] = kernel_sid_hint

        # ---- 轮循环 ----
        aborted = None
        if not session_ready:
            aborted = "session-not-ready"
            rec["anomalies"].append(f"会话未就绪（{aborted}），快速中止防污染 run")
        for i in ([] if aborted else range(1, n_rounds + 1)):
            is_sub = i in sub_rounds
            prompt = subagent_prompt(i - 1) if is_sub else (CORPUS[i - 1] + REPLY_GUARD)
            fill = await cdp.ev(FILL_JS + "(" + json.dumps(prompt) + ")")
            if not (fill or {}).get("ok"):
                rec["anomalies"].append(f"r{i}: fill 失败 {fill}")
                aborted = f"r{i}-fill"
                break
            await asyncio.sleep(0.8)
            # 排水事件基线（本轮事件从 0 起计）
            await cdp.ev(EVENT_DRAIN_JS)
            t_submit = time.time()
            fire = await cdp.ev(FIRE_JS)
            r_rec = {"i": i, "is_subagent_round": is_sub, "prompt_len": len(prompt),
                     "fill_len": fill.get("len"), "fire": fire, "t_submit": t_submit - t0,
                     "t_submit_wall_ms": round(t_submit * 1000.0, 1)}
            sent = False
            s = None
            for attempt in range(3):
                await asyncio.sleep(5)
                s = await cdp.ev(SNAP_JS)
                if (s or {}).get("n", 0) > n0:
                    sent = True
                    break
                if attempt < 2:
                    await cdp.ev(FIRE_JS)
            if not sent:
                r_rec["submit_locked"] = True
                r_rec["snap_when_locked"] = s
                rec["anomalies"].append(f"r{i}: 提交被锁（isSendDisabled 分量见 snap_when_locked）")
                aborted = f"r{i}-locked"
                rec["rounds"].append(r_rec)
                break

            # 时序轮询 + 渲染面 char/s 曲线 + C 臂锁线时间线
            t_fb = t_done = None
            polls = 0
            sub_seen = False
            char_curve = []
            t_subblocks_first = None
            t_subwriting_zero = None
            while time.time() - t_submit < ROUND_TIMEOUT_S:
                await asyncio.sleep(POLL_S)
                s = await cdp.ev(SNAP_JS)
                polls += 1
                if not isinstance(s, dict) or "__err__" in s:
                    continue
                char_curve.append([round(time.time() - t_submit, 2), s.get("replyChars") or 0])
                if s.get("subBlocks", 0) > sub0:
                    sub_seen = True
                    if t_subblocks_first is None:
                        t_subblocks_first = time.time() - t_submit
                if t_subblocks_first is not None and t_subwriting_zero is None \
                        and (s.get("subWriting") or 0) == 0:
                    t_subwriting_zero = time.time() - t_submit
                # C 臂疾病确证早退（C1-r8：300s 满等无增量信息）——subWriting>0 持续
                # 超过 V-C1 窗口（60s）+15s 余量即定谳疾病，转 r2 锁测试。
                if arm == "C" and t_subblocks_first is not None \
                        and (time.time() - t_submit - t_subblocks_first) > C_SETTLE_WINDOW_S + 15 \
                        and (s.get("subWriting") or 0) > 0:
                    r_rec["disease_confirmed"] = True
                    break
                if t_fb is None and s.get("n", 0) >= n0 + 2 and s.get("lastRole") == "assistant":
                    t_fb = time.time()
                # error 终态早退（C1-r6：error 轮白等 300s ×3；status=error 在消息流为终态）
                if s.get("n", 0) >= n0 + 2 and s.get("lastRole") == "assistant" \
                        and s.get("lastStatus") == "error":
                    r_rec["error_round"] = True
                    break
                if (t_fb is not None and s.get("n", 0) >= n0 + 2
                        and s.get("lastRole") == "assistant"
                        and s.get("lastStatus") == "success"
                        and not s.get("loading") and not s.get("lastWriting")):
                    t_done = time.time()
                    break
            # 收尾快照（usage/metrics 于流闭合后稳定）
            await asyncio.sleep(1.0)
            s_end = await cdp.ev(SNAP_JS)
            drained = await cdp.ev(EVENT_DRAIN_JS)
            ev_summary = derive_round_from_events(drained, None)
            rec["events"][f"r{i}"] = drained
            r_rec.update({
                "t_first_byte_s": round(t_fb - t_submit, 2) if t_fb else None,
                "t_done_s": round(t_done - t_submit, 2) if t_done else None,
                "wall_s": round(time.time() - t_submit, 1),
                "polls": polls, "sub_seen": sub_seen,
                "timeout": t_done is None,
                "replyChars_final": (s_end or {}).get("replyChars"),
                "usage": (s_end or {}).get("usage"),
                "metrics": (s_end or {}).get("metrics"),
                "subStatuses": (s_end or {}).get("subStatuses"),
                "t_subblocks_first_s": round(t_subblocks_first, 2) if t_subblocks_first else None,
                "t_subwriting_zero_s": round(t_subwriting_zero, 2) if t_subwriting_zero else None,
                "event_summary": ev_summary,
                "char_curve_tail": char_curve[-8:],
                "end_snap": {k: (s_end or {}).get(k) for k in
                             ("n", "lastRole", "lastStatus", "subBlocks", "subWriting", "loading")},
            })
            rec["rounds"].append(r_rec)
            n0 = (s_end or {}).get("n") or n0
            # 轮级导出（longTask 累计增量曲线）
            pdir, probe = await export_pack(cdp, OUT_DIR / f"pack_{tag}_r{i}")
            rec["packs"][f"r{i}"] = {"longTaskCount": probe.get("longTaskCount"),
                                     "max": probe.get("longTaskMaxMs"), "p50": probe.get("elDelayP50Ms"),
                                     "p99": probe.get("elDelayP99Ms")}
            if t_done is None:
                if r_rec.get("error_round"):
                    rec["anomalies"].append(f"r{i}: 模型/链路 error 轮（终态早退）end_snap={r_rec['end_snap']}")
                elif r_rec.get("disease_confirmed"):
                    rec["anomalies"].append(f"r{i}: 锁线疾病确证（subWriting>0 超 V-C1 窗口未收敛）end_snap={r_rec['end_snap']}")
                else:
                    rec["anomalies"].append(f"r{i}: 轮超时（writing 悬挂或流未闭合）end_snap={r_rec['end_snap']}")
            await asyncio.sleep(GAP_S)

        # ---- 增强③：核侧只读探针（run 末；kernel 已在场）----
        if arm != "C":
            sess_id = (rec.get("topic") or "").replace("agent-session:", "")
            if sess_id:
                hint = lookup_kernel_session_id(USER_DATA / "Data" / "agents.db", sess_id)
                if hint:
                    kernel_sid_hint = hint
        rec["kernel_sid_used"] = kernel_sid_hint
        rec["kernel_side"] = kernel_probe(t_run_start_ms, kernel_sid_hint)

        # ---- final 导出 ----
        pdir, probe = await export_pack(cdp, OUT_DIR / f"pack_{tag}_final")
        rec["packs"]["final"] = {"exportPath": pdir, "rendererProbe": probe}
        rec["final_lt"] = {"count": probe.get("longTaskCount"), "max": probe.get("longTaskMaxMs"),
                           "p50": probe.get("elDelayP50Ms"), "p99": probe.get("elDelayP99Ms"),
                           "messageCount": probe.get("messageCount"),
                           "activeSessionId": probe.get("activeSessionId")}
        rec["wall_total_s"] = round(time.time() - t0, 1)
        rec["end_snap"] = await cdp.ev(SNAP_JS)

    # ---- I7 断言 + C 臂锁线判据 ----
    a = rec["asserts"]
    done_rounds = [r for r in rec["rounds"] if r.get("t_done_s") is not None]
    a["final_pack_ok"] = bool(rec["packs"]["final"].get("exportPath")) and \
        isinstance(rec["packs"]["final"]["rendererProbe"].get("longTaskCount"), int)
    a["all_done_rounds_have_timing"] = all(
        r.get("t_first_byte_s") is not None and r.get("t_done_s") is not None for r in done_rounds)
    a["polls_nonzero"] = all((r.get("polls") or 0) > 0 for r in rec["rounds"] if r.get("fire"))
    a["event_hook_ok"] = bool(rec.get("event_hook"))
    a["api_port_aligned"] = bool((rec.get("actual_port_align") or {}).get("readback"))
    a["visibility_hidden"] = (rec.get("visibility_align") or {}).get("vis") == "hidden"
    a["kernel_probe_found"] = bool((rec.get("kernel_side") or {}).get("found"))
    a["rounds_completed"] = f"{len(done_rounds)}/{n_rounds}" + (f" (aborted: {aborted})" if aborted else "")
    if arm in ("B", "D"):
        a["subagent_block_seen"] = any(r.get("sub_seen") for r in rec["rounds"])
    if arm == "C":
        r1 = rec["rounds"][0] if rec["rounds"] else {}
        r2 = rec["rounds"][1] if len(rec["rounds"]) > 1 else {}
        # V-C1：subBlocks 首次 >0 后 60s 内 subWriting 归 0（窗口标定见 docstring ④）
        v_c1 = (r1.get("t_subblocks_first_s") is not None
                and r1.get("t_subwriting_zero_s") is not None
                and (r1["t_subwriting_zero_s"] - r1["t_subblocks_first_s"]) <= C_SETTLE_WINDOW_S)
        # V-C2：r2 提交不被锁（FIRE 后 15s 内消息计数增加 = submit_locked 未发生）
        v_c2 = bool(r2) and not r2.get("submit_locked")
        a["lock_V_C1_subwriting_cleared_60s"] = bool(v_c1)
        a["lock_V_C2_r2_submit_not_locked"] = bool(v_c2)
        a["lock_T6_negative"] = bool(v_c1 and v_c2)
    a["window_s"] = round(time.time() - t0, 1)

    rec["finished_at"] = datetime.now().isoformat(timespec="seconds")
    out_json.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({
        "tag": tag, "arm": arm, "aborted": aborted,
        "rounds_done": len(done_rounds),
        "baseline": rec.get("baseline_lt"), "final": rec.get("final_lt"),
        "round_lt_counts": {k: v.get("longTaskCount") for k, v in rec["packs"].items()
                            if k.startswith("r")},
        "timing": [{"i": r["i"], "fb": r.get("t_first_byte_s"), "done": r.get("t_done_s"),
                    "chars": r.get("replyChars_final"),
                    "usage": r.get("usage"),
                    "fb_ev": (r.get("event_summary") or {}).get("fb_event_perf"),
                    "sub": r.get("sub_seen")} for r in rec["rounds"]],
        "kernel_in_run": (rec.get("kernel_side") or {}).get("assistants_in_run"),
        "anomalies": rec["anomalies"], "asserts": a,
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["A", "B", "C", "D"], required=True)
    ap.add_argument("--run", type=int, default=1)
    ap.add_argument("--tag", required=True)
    sys.exit(asyncio.run(run(ap.parse_args())))
