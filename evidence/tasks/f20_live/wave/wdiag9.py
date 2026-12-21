# -*- coding: utf-8 -*-
"""diag9: 首页态结构剖析——找出进入 eureka 会话的真实入口"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev

JS = r"""(() => {
  const vis = (e) => !!(e.offsetWidth || e.offsetHeight);
  const out = {};
  // 顶层可交互元素清单（前 40 个）：tag/text/rect/onclickable
  const cands = Array.from(document.querySelectorAll('button, [role="button"], a, [class*="card"], [class*="Card"], [class*="Agent"]')).filter(vis);
  out.interactives = cands.slice(0, 45).map(e => {
    const r = e.getBoundingClientRect();
    return {tag: e.tagName, cls: (e.className||'').toString().slice(0,50), text: (e.textContent||'').replace(/\s+/g,' ').trim().slice(0,36), x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)};
  });
  // 主区域标题层级
  out.headings = Array.from(document.querySelectorAll('h1,h2,h3,h4')).filter(vis).map(h => (h.textContent||'').trim().slice(0,40));
  // 消息区/输入区归属
  const main = document.querySelector('main');
  out.main_text = main ? (main.textContent||'').replace(/\s+/g,' ').slice(0, 200) : null;
  return out;
})()"""

async def main():
    async with pw_connect(do_prewarm=False) as w:
        page = w.page
        r = await ev(page, JS, timeout_ms=20000)
        print(json.dumps(r, ensure_ascii=False, indent=1)[:4000])

asyncio.run(main())
