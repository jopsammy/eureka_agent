# -*- coding: utf-8 -*-
"""e6b · 快勘——侧栏按钮/新建入口/textarea 状态（10s 内出结果）。"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = __file__.rsplit("\\", 1)[0]
F16 = HERE + r"\..\f16_live"
sys.path.insert(0, F16)
sys.path.insert(0, F16 + r"\pw_probe")

from pw_lib import pw_connect, ev  # noqa: E402

JS = r"""(() => {
  const out = { hash: location.hash, textareas: document.querySelectorAll('textarea').length,
               buttons: [], titled: [], sessions: [] };
  document.querySelectorAll('button').forEach((b, i) => {
    const t = (b.textContent || '').trim();
    if (t && t.length < 24) out.buttons.push({ i, t, title: (b.getAttribute('title') || '').slice(0, 20) });
  });
  document.querySelectorAll('[title]').forEach(e => {
    const ti = e.getAttribute('title') || '';
    if (/新建|new|创建|添加|session|会话/i.test(ti) && ti.length < 30)
      out.titled.push({ tag: e.tagName, ti, txt: (e.textContent || '').trim().slice(0, 20) });
  });
  document.querySelectorAll('[data-rfd-drag-handle-draggable-id]').forEach(e => {
    const id = e.getAttribute('data-rfd-drag-handle-draggable-id') || '';
    if (/^session_\d+_/.test(id)) out.sessions.push(id.slice(0, 44));
  });
  out.buttons = out.buttons.slice(0, 40);
  out.titled = out.titled.slice(0, 20);
  out.sessions = out.sessions.slice(0, 6);
  return out;
})()"""


async def main():
    async with pw_connect() as w:
        r = await ev(w.page, JS)
        print(json.dumps(r, ensure_ascii=False, indent=1)[:3000])

asyncio.run(main())
