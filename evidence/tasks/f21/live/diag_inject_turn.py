# -*- coding: utf-8 -*-
"""诊断：注入回合实况——会话消息 DOM + 终端 buffer 全量 + xterm 滚动条宽度。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from b1_lib import dump  # noqa: E402
from pw_lib import ev, pw_connect  # noqa: E402

MSG_JS = r"""(() => {
  const main = document.querySelector('main') || document.body;
  // agents 页消息块：取含长文本的最末若干节点
  const blocks = Array.from(document.querySelectorAll('[class*="message"], [class*="Message"]'))
    .filter(e => e.children.length < 60);
  const txt = blocks.map(e => (e.textContent || '').replace(/\s+/g, ' ').trim())
    .filter(t => t.length > 5).slice(-8);
  return txt;
})()"""

TERM_JS = r"""(() => {
  const host = document.querySelector('[data-testid="ide-panel-terminal"]');
  if (!host) return {found: false};
  const body = host.querySelector(':scope > div');
  const fkey = Object.keys(body).find(k => k.startsWith('__reactFiber$'));
  let fiber = body[fkey]; let term = null;
  for (let i = 0; i < 40 && fiber && !term; i++, fiber = fiber.return) {
    let hook = fiber.memoizedState; let g = 0;
    while (hook && !term && g++ < 120) {
      const ms = hook.memoizedState;
      if (ms && typeof ms === 'object' && 'current' in ms) {
        const c = ms.current;
        if (c && c._core && c._core._renderService) term = c;
      }
      hook = hook.next;
    }
  }
  if (!term) return {found: false, reason: 'no term'};
  const buf = term.buffer.active;
  const lines = [];
  for (let i = 0; i < buf.length; i++) {
    const l = buf.getLine(i);
    lines.push(l ? l.translateToString(false) : '');
  }
  const vp = term.element.querySelector('.xterm-viewport');
  return {found: true, bufLen: buf.length, lines,
          scrollbarW: vp ? vp.offsetWidth - vp.clientWidth : null,
          termElW: term.element.getBoundingClientRect().width,
          screenW: term.element.querySelector('.xterm-screen').getBoundingClientRect().width,
          cols: term.cols, rows: term.rows};
})()"""


async def main():
    async with pw_connect() as w:
        page = w.page
        out = {}
        out["messages_tail"] = await ev(page, MSG_JS)
        out["terminal"] = await ev(page, TERM_JS)
        dump("diag_inject_turn", out)
        t = out["terminal"]
        print(json.dumps({
            "bufLen": t.get("bufLen"), "cols": t.get("cols"), "rows": t.get("rows"),
            "scrollbarW": t.get("scrollbarW"), "termElW": t.get("termElW"), "screenW": t.get("screenW"),
            "lines": t.get("lines"),
            "messages_tail": [m[:150] for m in out["messages_tail"][-5:]],
        }, ensure_ascii=False, indent=1))


asyncio.run(main())
