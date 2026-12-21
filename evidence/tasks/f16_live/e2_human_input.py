# -*- coding: utf-8 -*-
"""F16 E2 人类输入/点击模拟基座（CP2 → 跃迁 L2）。

复用：E1 CDP 封装（e1_cdp_lib）+ 手册 §二 既有手法（原生 value setter + input + Enter；
React 控件 mousedown+mouseup+click 三连）+ test_reports/lib/onboarding.py（屏障处置，只读复用）。
纪律：手册 §B-增补3（B-1 每步 deadline / B-2 心跳 / B-3 卡死窗口 / B-4 超时≠缺席三值）。

CDP 文件锁协议（与并行 subagent 共享单点观测面 9333，必须遵守）：
- 任何页面交互型 CDP run 前创建本目录 cdp_run.lock（JSON：owner/pid/ts/expected_seconds/note）。
- 锁新鲜（<10min）→ 等 15s 重试，最长 10min；锁陈旧（>=10min）可破并记录。run 毕删锁。
- 禁止重启/杀 dev 任何进程；本库不起/杀任何进程。
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))  # test_reports/

from e1_cdp_lib import CDP, connect_page, get_page_target, log  # noqa: E402,F401

LOCK_PATH = os.path.join(HERE, "cdp_run.lock")
LOCK_STALE_S = 600.0
LOCK_RETRY_S = 15.0
LOCK_WAIT_MAX_S = 600.0

CORE = "http://127.0.0.1:4096"


# ---------------------------------------------------------------- 锁协议

class cdp_lock:
    """async with cdp_lock('e2_replay_xxx', expected_seconds=120) as lease:"""

    def __init__(self, owner: str, expected_seconds: int = 120, note: str = ""):
        self.owner = owner
        self.expected = expected_seconds
        self.note = note
        self.broken = None

    async def __aenter__(self):
        t0 = time.monotonic()
        while True:
            try:
                fd = os.open(LOCK_PATH, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump({
                        "owner": self.owner, "pid": os.getpid(),
                        "ts": time.time(), "ts_iso": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "expected_seconds": self.expected, "note": self.note,
                    }, f, ensure_ascii=False)
                if self.broken:
                    log(f"[lock] broke stale lock of {self.broken.get('owner')} (age {self.broken_age:.0f}s)")
                log(f"[lock] acquired by {self.owner} (expected {self.expected}s)")
                return self
            except FileExistsError:
                age, holder = None, None
                try:
                    holder = json.load(open(LOCK_PATH, encoding="utf-8"))
                    age = time.time() - float(holder.get("ts", 0))
                except Exception:
                    age = LOCK_STALE_S + 1  # 读不出视为陈旧
                if age is not None and age < LOCK_STALE_S:
                    if time.monotonic() - t0 > LOCK_WAIT_MAX_S:
                        raise TimeoutError(f"[lock] wait > {LOCK_WAIT_MAX_S}s for lock held by {holder}")
                    log(f"[lock] held by {holder.get('owner') if holder else '?'} (age {age:.0f}s), retry in {LOCK_RETRY_S}s")
                    await asyncio.sleep(LOCK_RETRY_S)
                else:
                    self.broken = holder or {}
                    self.broken_age = age or -1
                    try:
                        os.remove(LOCK_PATH)
                    except FileNotFoundError:
                        pass

    async def __aexit__(self, *exc):
        try:
            os.remove(LOCK_PATH)
            log(f"[lock] released by {self.owner}")
        except FileNotFoundError:
            log(f"[lock] WARN: lock file already gone at release ({self.owner})")
        return False


# ---------------------------------------------------------------- JS 手法（手册 §二）

def triple_click_js(selector: str) -> str:
    """React 控件 mousedown+mouseup+click 三连（手册 §二 手法6）。"""
    return f"""(() => {{
  const el = document.querySelector({json.dumps(selector)});
  if (!el) return {{ found: false, selector: {json.dumps(selector)} }};
  el.scrollIntoView({{ block: 'nearest' }});
  for (const t of ['mousedown', 'mouseup', 'click']) {{
    el.dispatchEvent(new MouseEvent(t, {{ bubbles: true, cancelable: true, view: window }}));
  }}
  const r = el.getBoundingClientRect();
  return {{ found: true, rect: {{ x: r.x, y: r.y, w: r.width, h: r.height }},
            tag: el.tagName, text: (el.textContent || '').slice(0, 60) }};
}})()"""


def native_fill_js(selector: str, text: str) -> str:
    """原生 value setter + input 事件（手册 §二 手法2）。"""
    return f"""(() => {{
  const el = document.querySelector({json.dumps(selector)});
  if (!el) return {{ found: false }};
  el.focus();
  const proto = el instanceof HTMLTextAreaElement ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, {json.dumps(text)});
  el.dispatchEvent(new Event('input', {{ bubbles: true }}));
  return {{ found: true, value_len: el.value.length }};
}})()"""


ENTER_JS = """(() => {
  const el = document.activeElement && document.activeElement.tagName === 'TEXTAREA'
    ? document.activeElement : document.querySelector('textarea');
  if (!el) return { found: false };
  el.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true, cancelable: true }));
  return { found: true };
})()"""


def scroll_js(selector: str, delta: int) -> str:
    """元素滚动 + scroll 事件（wheel 语义由监听器自然触发）。"""
    return f"""(() => {{
  const el = document.querySelector({json.dumps(selector)});
  if (!el) return {{ found: false }};
  const before = el.scrollTop;
  el.scrollTop = before + ({delta});
  el.dispatchEvent(new Event('scroll', {{ bubbles: true }}));
  return {{ found: true, before, after: el.scrollTop, scrollHeight: el.scrollHeight, clientHeight: el.clientHeight }};
}})()"""


# ---------------------------------------------------------------- CDP Input 域（真实输入管线，升级手法）

async def cdp_click_selector(cdp: CDP, selector: str):
    """Input.dispatchMouseEvent 坐标点击（真 CDP 输入管线）。"""
    rect = await cdp.eval_js(f"""(() => {{
  const el = document.querySelector({json.dumps(selector)});
  if (!el) return null;
  el.scrollIntoView({{ block: 'nearest' }});
  const r = el.getBoundingClientRect();
  return {{ x: r.x + r.width / 2, y: r.y + r.height / 2 }};
}})()""")
    if not rect:
        return {"found": False, "selector": selector}
    for t in ("mousePressed", "mouseReleased"):
        await cdp.send("Input.dispatchMouseEvent", {
            "type": t, "x": rect["x"], "y": rect["y"],
            "button": "left", "clickCount": 1,
        })
    return {"found": True, **rect}


async def cdp_wheel(cdp: CDP, selector: str, dy: int = 240):
    """Input.dispatchMouseEvent mouseWheel（真 CDP 滚动）。"""
    rect = await cdp.eval_js(f"""(() => {{
  const el = document.querySelector({json.dumps(selector)});
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return {{ x: r.x + r.width / 2, y: r.y + r.height / 2, scrollTop: el.scrollTop }};
}})()""")
    if not rect:
        return {"found": False, "selector": selector}
    await cdp.send("Input.dispatchMouseEvent", {
        "type": "mouseWheel", "x": rect["x"], "y": rect["y"], "deltaX": 0, "deltaY": dy,
    })
    await asyncio.sleep(0.3)
    after = await cdp.eval_js(f"document.querySelector({json.dumps(selector)})?.scrollTop ?? null")
    return {"found": True, "before": rect["scrollTop"], "after": after}


# ---------------------------------------------------------------- 等待与心跳（B-1/B-2/B-3/B-4）

async def wait_until(cdp: CDP, js: str, timeout: float, desc: str,
                     poll: float = 1.0, heartbeat: float = 5.0, stall_window: float | None = None):
    """轮询 js 至 truthy。超时 raise TimeoutError（B-4：不返 None 冒充空）。
    stall_window：判据值在窗口内零变化 → 判 STALL（B-3）。"""
    t0 = time.monotonic()
    last_val, last_change = None, t0
    last_hb = t0
    while True:
        el = time.monotonic() - t0
        if el > timeout:
            raise TimeoutError(f"[wait_until] TIMEOUT after {timeout}s: {desc} (last={json.dumps(last_val, ensure_ascii=False)[:200]})")
        try:
            val = await cdp.eval_js(js, timeout=10)
        except Exception as e:
            val = {"__err__": str(e)[:120]}
        if val:
            return val
        if val != last_val:
            last_val, last_change = val, time.monotonic()
        if stall_window and (time.monotonic() - last_change) > stall_window:
            raise RuntimeError(f"[wait_until] STALL {stall_window}s no progress: {desc}")
        if time.monotonic() - last_hb > heartbeat:
            log(f"[wait] {desc} ... {el:.0f}/{timeout}s")
            last_hb = time.monotonic()
        await asyncio.sleep(poll)


# ---------------------------------------------------------------- DOM 快照 diff（I7 动作发生性）

SNAPSHOT_JS = r"""(() => {
  const q = (s) => document.querySelector(s);
  const qa = (s) => Array.from(document.querySelectorAll(s));
  const digest = (el) => {
    if (!el) return null;
    const txt = (el.textContent || '').replace(/\s+/g, ' ').trim();
    let h = 0; for (let i = 0; i < txt.length; i++) h = (h * 31 + txt.charCodeAt(i)) | 0;
    return { len: txt.length, hash: h, head: txt.slice(0, 80) };
  };
  return {
    hash: location.hash,
    textarea: qa('textarea').length,
    delegated_items: qa('[data-delegation-role]').length,
    delegated_texts: qa('[data-delegation-role]').map(e => (e.textContent || '').slice(0, 40)),
    delegation_sections: qa('[data-delegation-section]').length,
    subagent_blocks: qa('[data-insp-path*="SubagentBlock"]').length,
    session_items: qa('[data-rfd-drag-handle-draggable-id]').map(e => e.getAttribute('data-rfd-drag-handle-draggable-id')).filter(v => /^session_\d+_/.test(v)).length,
    stop_btns: qa('button,[role="button"],div').filter(e => /停止|中止|Stop/i.test(e.textContent || '') && (e.textContent || '').length < 30).length,
    body_digest: digest(document.body),
    main_digest: digest(q('main') || q('#root')?.firstElementChild),
  };
})()"""


async def snapshot(cdp: CDP):
    return await cdp.eval_js(SNAPSHOT_JS)


def snap_diff(before: dict, after: dict) -> dict:
    """返回非空 diff 的关键字段集合（空 dict ⇒ I7 动作发生性不成立）。"""
    keys = ["hash", "textarea", "delegated_items", "delegated_texts", "delegation_sections",
            "subagent_blocks", "session_items", "stop_btns"]
    diff = {}
    for k in keys:
        if before.get(k) != after.get(k):
            diff[k] = {"before": before.get(k), "after": after.get(k)}
    for k in ("body_digest", "main_digest"):
        b, a = before.get(k) or {}, after.get(k) or {}
        if b.get("hash") != a.get("hash"):
            diff[k] = {"before_len": b.get("len"), "after_len": a.get("len"),
                       "before_head": b.get("head"), "after_head": a.get("head")}
    return diff


# ---------------------------------------------------------------- 页面就绪

async def ensure_agents_page(cdp: CDP, timeout: float = 90):
    """导航 #/agents 并等待 module-top 可交互（textarea 挂载）。"""
    await cdp.eval_js("(() => { if (location.hash !== '#/agents') location.hash = '#/agents'; return location.hash; })()")
    return await wait_until(
        cdp,
        "(() => ({ ta: document.querySelectorAll('textarea').length, hash: location.hash }))()",
        timeout=timeout, desc="agents page textarea mounted",
        poll=1.0) \
        and await wait_until(cdp, "document.querySelectorAll('textarea').length > 0",
                             timeout=timeout, desc="textarea > 0", poll=1.0)


class EvAdapter:
    """把 e1_cdp_lib.CDP 适配成 lib/onboarding.py 期望的 cdp.ev(expr) 形态。"""

    def __init__(self, cdp: CDP):
        self._cdp = cdp

    async def ev(self, expr: str):
        return await self._cdp.eval_js(expr)


async def probe_onboarding_state(cdp: CDP):
    """只读 onboarding 状态（复用 test_reports/lib/onboarding.py 探针，不置标）。"""
    from lib.onboarding import probe_onboarding
    return await probe_onboarding(EvAdapter(cdp))


# ---------------------------------------------------------------- 核侧取证（I7 注入类）

def core_find_needle(session_id: str, needle: str):
    """核 /session/{id}/message 检索 needle（C-2-1 注入类自检）。返回命中数。"""
    import urllib.request
    try:
        msgs = json.loads(urllib.request.urlopen(f"{CORE}/session/{session_id}/message", timeout=8).read())
    except Exception as e:
        return {"err": str(e), "hits": 0}
    hits = 0
    types = []
    for m in msgs:
        info = m.get("info", {})
        types.append(info.get("role"))
        if needle in json.dumps(m, ensure_ascii=False):
            hits += 1
    return {"hits": hits, "msg_count": len(msgs), "roles": types[-6:]}


def core_sessions():
    import urllib.request
    return json.loads(urllib.request.urlopen(f"{CORE}/session", timeout=8).read())


# ---------------------------------------------------------------- E2 专用锚点（2026-10-05 源码勘察）

GET_ACTIVE_JS = r"""(() => {
  const st = window.store.getState();
  const chat = (st.runtime && st.runtime.chat) || {};
  const m = chat.activeSessionIdMap || {};
  const agentId = chat.activeAgentId;
  return { agentId, sessionId: agentId ? m[agentId] : null, map: m };
})()"""

# 侧栏「会话」tab（AgentSidePanel TabButton，文本=会话）
CLICK_SESSIONS_TAB_JS = r"""(() => {
  const btns = Array.from(document.querySelectorAll('button'));
  const b = btns.find(x => (x.textContent || '').trim() === '会话');
  if (!b) return { found: false };
  for (const t of ['mousedown', 'mouseup', 'click']) b.dispatchEvent(new MouseEvent(t, { bubbles: true, cancelable: true, view: window }));
  return { found: true };
})()"""

# 子视图特征三重判据（手册 §二 手法5 的 E2 版）
SUBVIEW_STATE_JS = r"""(() => {
  const q = (s) => document.querySelector(s);
  const qa = (s) => Array.from(document.querySelectorAll(s));
  const readonly = qa('*').filter(e => e.children.length === 0 && (e.textContent || '').trim() === '只读视图').length;
  // 子视图头部 BackButton：含「只读视图」徽章的容器内的 [title="返回主会话"]
  let subviewBack = 0;
  for (const b of qa('[title="返回主会话"]')) {
    let p = b; let inSub = false;
    for (let i = 0; i < 6 && p; i++) { p = p.parentElement; if (p && /只读视图/.test(p.textContent || '')) { inSub = true; break; } }
    if (inSub) subviewBack++;
  }
  // 委派区条目内 DelegatedParentJump（死按钮，scope 限定在 [data-delegation-role] 内，防 D-1 撞锚）
  const deadBtns = qa('[data-delegation-role] [title="返回主会话"]').length;
  const viewInDelegation = qa('button').filter(b => /在委派区查看/.test(b.textContent || '')).length;
  const stopChild = qa('[title="停止核验"]').length;
  return { readonlyBadge: readonly, subviewBack, deadBtns, viewInDelegation, stopChild,
           inputbar: qa('textarea').length };
})()"""


def inject_marker_js(selector: str, tag: str) -> str:
    """给目标元素挂捕获监听（证明点击事件真实到达），标记入 window.__e2_clicks。"""
    return f"""(() => {{
  window.__e2_clicks = window.__e2_clicks || [];
  const el = document.querySelector({json.dumps(selector)});
  if (!el) return {{ found: false }};
  if (el.__e2_marked) return {{ found: true, already: true }};
  el.__e2_marked = true;
  el.addEventListener('click', (e) => {{
    window.__e2_clicks.push({{ tag: {json.dumps(tag)}, t: performance.now(), stopProp: e.cancelBubble }});
  }}, true);
  return {{ found: true }};
}})()"""


GET_CLICKS_JS = "(() => (window.__e2_clicks || []).slice())()"

# 子视图头部 BackButton（含「只读视图」徽章容器内的返回按钮，与委派区死按钮区分）
CLICK_SUBVIEW_BACK_JS = r"""(() => {
  for (const b of Array.from(document.querySelectorAll('[title="返回主会话"]'))) {
    let p = b, inSub = false;
    for (let i = 0; i < 6 && p; i++) { p = p.parentElement; if (p && /只读视图/.test(p.textContent || '')) { inSub = true; break; } }
    if (inSub) {
      for (const t of ['mousedown', 'mouseup', 'click']) b.dispatchEvent(new MouseEvent(t, { bubbles: true, cancelable: true, view: window }));
      return { found: true };
    }
  }
  return { found: false };
})()"""

# 主输入区暂停/加载态（InputbarCore: isLoading 时出现 CirclePause 按钮）
LOADING_STATE_JS = r"""(() => {
  const pause = document.querySelector('svg.lucide-circle-pause');
  const sendI = document.querySelector('i.icon-ic_send');
  const st = window.store.getState();
  const lm = (st.runtime && st.runtime.loadingMap) || {};
  const loadingTrue = Object.entries(lm).filter(([k, v]) => !!v).map(([k]) => k);
  return {
    pauseBtn: !!pause,
    sendDisabled: sendI ? sendI.getAttribute('aria-disabled') : null,
    loadingTrue,
  };
})()"""


def dump_evidence(name: str, data: dict) -> str:
    """I7 diff / 证据落盘 → e2_i7_diffs/<name>.json"""
    outdir = os.path.join(HERE, "e2_i7_diffs")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, f"{name}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    log(f"[evidence] {path}")
    return path


def db_core_id(cherry_session_id: str):
    """cherry 行 id → 核 ses_ id（agents.db agent_session_id 列）。"""
    import sqlite3
    db = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
    c = sqlite3.connect(db)
    row = c.execute("SELECT agent_session_id FROM sessions WHERE id=?", (cherry_session_id,)).fetchone()
    return row[0] if row else None
