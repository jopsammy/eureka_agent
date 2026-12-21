# -*- coding: utf-8 -*-
"""f13 统一 MDLT 批 · E21 步骤一：导航 + 激活目标会话 + 开 IDE 面板 + 核状态检查。

会话选择（recon5 结论）：ap 非空（roots 挂 d:/eureka_agent）+ 消息流带 read 工具卡。
"""
import asyncio
import json
import socket
import sqlite3
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
AG = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e21_step1.json")
AGENT = "agent_1786455138768_4d2dad0c"

# recon5 hits 里的候选核会话（ap 非空 + read 工具卡）
CANDIDATES = [
    "ses_f1db092b0ffe0h5AC99MFrRNbn",
    "ses_f1daac68fffeOLeK92BrFQ0l7y",
    "ses_f1daad161ffe8kJYwT2JsIry66",
    "ses_f1db0a6c8ffePXfpJvg6JAqWxV",
]


def pick_session():
    con = sqlite3.connect(f"file:{AG}?mode=ro", uri=True, timeout=10)
    cur = con.cursor()
    for k in CANDIDATES:
        rows = cur.execute(
            "SELECT id, name, accessible_paths FROM sessions WHERE agent_session_id=? AND parent_session_id IS NULL",
            (k,),
        ).fetchall()
        if rows:
            con.close()
            return {"kernel": k, "cherry": rows[0][0], "name": rows[0][1], "ap": rows[0][2]}
    con.close()
    return None


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页未找到")


def kernel_alive():
    s = socket.socket()
    s.settimeout(2)
    try:
        s.connect(("127.0.0.1", 4096))
        return True
    except Exception:
        return False
    finally:
        s.close()


class Cdp:
    def __init__(self):
        self._id = 0

    async def __aenter__(self):
        self.ws = await websockets.connect(await asyncio.to_thread(get_page_ws), max_size=80 * 1024 * 1024)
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


JS_CLICK_AGENT = r"""
(() => {
  const cands = [...document.querySelectorAll('button, div, span, li, a')].filter(el => (el.textContent||'').trim() === '⭐️⭐️eureka');
  if (!cands.length) return { clicked: false };
  cands.sort((a,b) => a.querySelectorAll('*').length - b.querySelectorAll('*').length);
  cands[0].dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true };
})()
"""

JS_CLICK_SESSIONS = r"""
(() => {
  const cands = [...document.querySelectorAll('button, div, span, [role=tab], [role=button]')].filter(el => (el.textContent||'').trim() === '会话');
  if (!cands.length) return { clicked: false };
  cands.sort((a,b) => a.querySelectorAll('*').length - b.querySelectorAll('*').length);
  cands[0].dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true };
})()
"""

JS_ACTIVATE = (
    "(() => { const rootEl = document.getElementById('root');"
    " const key = Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));"
    " const seen = new Set(); const stack = [rootEl[key]];"
    " let store = null;"
    " while (stack.length && seen.size < 40000) { const f = stack.pop(); if (!f || seen.has(f)) continue; seen.add(f);"
    "  const v = f.memoizedProps && f.memoizedProps.value;"
    "  if (v && typeof v === 'object') { const s = typeof v.getState === 'function' ? v : (v.store && typeof v.store.getState === 'function' ? v.store : null); if (s) { store = s; break; } }"
    "  if (f.child) stack.push(f.child); if (f.sibling) stack.push(f.sibling); }"
    " if (!store) return { ok: false, step: 'no-store' };"
    " store.dispatch({type:'runtime/setActiveAgentId', payload:'%s'});"
    " store.dispatch({type:'runtime/setActiveSessionIdAction', payload:{agentId:'%s', sessionId:'%s'}});"
    " return { ok: store.getState().runtime.chat.activeSessionIdMap['%s'] === '%s' }; })()"
)

JS_STATUS = r"""
(() => {
  const c = (sel) => document.querySelectorAll(sel).length;
  return {
    href: location.href,
    counts: {
      'ide-panel': c('[data-testid="ide-panel"]'),
      'ide-panel-toggle': c('[data-testid="ide-panel-toggle"]'),
      'toggle-anywhere': c('[data-testid*="ide-panel"]'),
      'search': c('[data-testid="ide-panel-search"]'),
    },
    titles: [...document.querySelectorAll('[data-testid="ide-panel"] [data-path]')].slice(0, 5).map(e => e.dataset.path),
  };
})()
"""

JS_OPEN_PANEL = r"""
(() => {
  const btn = document.querySelector('[data-testid="ide-panel-toggle"]');
  if (!btn) return { clicked: false };
  btn.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true };
})()
"""


async def main():
    result = {"probe": "e21_step1_nav", "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    sess = pick_session()
    result["session"] = sess
    result["kernel_alive_before"] = kernel_alive()

    async with Cdp() as cdp:
        await cdp.eval("location.hash = '#/agents'")
        await asyncio.sleep(2)
        result["click_agent"] = await cdp.eval(JS_CLICK_AGENT)
        await asyncio.sleep(5)
        result["kernel_alive_after_agent_click"] = kernel_alive()
        result["click_sessions"] = await cdp.eval(JS_CLICK_SESSIONS)
        await asyncio.sleep(3)

        # 激活目标会话
        result["activate"] = await cdp.eval(JS_ACTIVATE % (AGENT, AGENT, sess["cherry"], AGENT, sess["cherry"]))
        await asyncio.sleep(3)

        # 开 IDE 面板（toggle 可能在 AgentSessionMessages 侧栏——先查状态）
        result["status_pre_open"] = await cdp.eval(JS_STATUS)
        if result["status_pre_open"]["counts"]["ide-panel"] == 0:
            result["open_panel"] = await cdp.eval(JS_OPEN_PANEL)
            await asyncio.sleep(3)
        result["status_post_open"] = await cdp.eval(JS_STATUS)
        # 再等一拍（lazy chunk + roots init + listTree 首载）
        await asyncio.sleep(4)
        result["status_settled"] = await cdp.eval(JS_STATUS)
        result["kernel_alive_final"] = kernel_alive()

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
