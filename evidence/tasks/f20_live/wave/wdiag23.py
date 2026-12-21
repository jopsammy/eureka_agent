# -*- coding: utf-8 -*-
"""diag23: 输入区结构 + 当前会话视图判定"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev, GET_ACTIVE_JS

JS = r"""(() => {
  const vis = (e) => !!(e.offsetWidth || e.offsetHeight);
  const tas = Array.from(document.querySelectorAll('textarea')).map((t, i) => {
    let bar = t; let container = null;
    for (let k = 0; k < 8 && bar; k++) {
      const cls = (bar.className || '').toString();
      if (/input|Input|bar|Bar|chat|Chat/.test(cls)) { container = cls.slice(0, 60); break; }
      bar = bar.parentElement;
    }
    const r = t.getBoundingClientRect();
    return {i, ph: t.placeholder || null, y: Math.round(r.y), h: Math.round(r.height),
            disabled: t.disabled, readOnly: t.readOnly, container};
  });
  const sendBtns = Array.from(document.querySelectorAll('button')).filter(b => vis(b)).map(b => ({
    title: b.title || null, aria: b.getAttribute('aria-label') || null,
    svg: b.querySelector('svg') ? (b.querySelector('svg').getAttribute('class') || '').slice(0, 50) : null
  })).filter(x => x.svg && /send|arrow|circle/i.test(x.svg + (x.title || '')));
  const body = (document.querySelector('main') || document.body).textContent.replace(/\s+/g, ' ');
  return {tas, sendBtns, main_head: body.slice(0, 150), main_tail: body.slice(-260)};
})()"""

async def main():
    async with pw_connect(do_prewarm=False) as w:
        print(json.dumps(await ev(w.page, JS, timeout_ms=20000), ensure_ascii=False, indent=1))
        print("active:", json.dumps(await ev(w.page, GET_ACTIVE_JS)))

asyncio.run(main())
