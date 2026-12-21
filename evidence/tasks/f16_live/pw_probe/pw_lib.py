# -*- coding: utf-8 -*-
"""F16·playwright 攻坚 — 共享库：prewarm + connect_over_cdp + 页面选择 + 快照/diff。

选型：python playwright（本机全局 1.55.0）。配方 = 先 pw_prewarm.prewarm() 再
connect_over_cdp(http://127.0.0.1:9333)；空 url page target 未唤醒时 connect 恒超时（见 pw_prewarm 文档）。
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time

from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))  # f16_live/
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))  # test_reports/

from pw_prewarm import prewarm  # noqa: E402

ENDPOINT = "http://127.0.0.1:9333"
_T0 = time.monotonic()


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] (+{time.monotonic() - _T0:6.1f}s) {msg}", flush=True)


class pw_connect:
    """async with pw_connect() as w: w.page / w.browser / w.prewarm_result"""

    def __init__(self, timeout_ms: int = 15000, do_prewarm: bool = True):
        self.timeout_ms = timeout_ms
        self.do_prewarm = do_prewarm
        self.prewarm_result = None

    async def __aenter__(self):
        self._pw = await async_playwright().start()
        try:
            if self.do_prewarm:
                self.prewarm_result = await prewarm()
            log(f"connect_over_cdp {ENDPOINT} ...")
            self.browser = await self._pw.chromium.connect_over_cdp(
                ENDPOINT, timeout=self.timeout_ms)
            log(f"connected: {self.browser.version}")
            pages = []
            for ctx in self.browser.contexts:
                pages.extend(ctx.pages)
            self.page = next((p for p in pages if "5173" in p.url), None)
            if self.page is None and pages:
                self.page = pages[0]
            log(f"pages={[p.url[:60] for p in pages]} picked={self.page.url[:60] if self.page else None}")
            return self
        except Exception:
            await self._pw.stop()
            raise

    async def __aexit__(self, *exc):
        try:
            await self.browser.close()
        except Exception:
            pass
        await self._pw.stop()
        return False


async def ev(page, expr: str, timeout_ms: int = 10000):
    """page.evaluate 包装（硬 deadline）。"""
    return await asyncio.wait_for(page.evaluate(expr), timeout=timeout_ms / 1000.0)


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


async def snapshot(page):
    return await ev(page, SNAPSHOT_JS)


def snap_diff(before: dict, after: dict) -> dict:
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


# ---------------------------------------------------------------- 事件可信度（A 验收：trusted 输入证据）

INSTALL_TRUST_PROBE_JS = r"""(() => {
  window.__pw_events = window.__pw_events || [];
  if (window.__pw_trust_installed) return { already: true };
  window.__pw_trust_installed = true;
  const rec = (e) => {
    try {
      window.__pw_events.push({
        type: e.type, isTrusted: e.isTrusted,
        target: (e.target && e.target.tagName) ? e.target.tagName : null,
        t: Math.round(performance.now()),
        key: e.key || null,
      });
    } catch (err) {}
  };
  document.addEventListener('click', rec, true);
  document.addEventListener('mousedown', rec, true);
  document.addEventListener('keydown', rec, true);
  document.addEventListener('input', rec, true);
  return { installed: true };
})()"""

GET_TRUST_EVENTS_JS = "(() => (window.__pw_events || []).slice())()"


def trust_summary(events: list, since_t: float | None = None) -> dict:
    """汇总 trusted 证据：总数 / trusted 数 / 按类型。"""
    evs = [e for e in events if (since_t is None or e.get("t", 0) >= since_t)]
    by_type = {}
    trusted = 0
    for e in evs:
        t = e.get("type")
        by_type.setdefault(t, {"n": 0, "trusted": 0})
        by_type[t]["n"] += 1
        if e.get("isTrusted"):
            by_type[t]["trusted"] += 1
            trusted += 1
    return {"total": len(evs), "trusted": trusted, "by_type": by_type}


DUMP_DIR = os.path.join(os.path.dirname(HERE), "e2_pw_i7")


def dump_evidence(name: str, data) -> str:
    os.makedirs(DUMP_DIR, exist_ok=True)
    path = os.path.join(DUMP_DIR, f"{name}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    log(f"[evidence] {path}")
    return path


def db_core_id(cherry_session_id: str):
    import sqlite3
    db = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
    try:
        c = sqlite3.connect(db)
        row = c.execute("SELECT agent_session_id FROM sessions WHERE id=?",
                        (cherry_session_id,)).fetchone()
        return row[0] if row else None
    except Exception as e:
        return {"err": str(e)}


CORE = "http://127.0.0.1:4096"


def core_find_needle(session_id: str, needle: str):
    import urllib.request
    try:
        msgs = json.loads(urllib.request.urlopen(
            f"{CORE}/session/{session_id}/message", timeout=8).read())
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
