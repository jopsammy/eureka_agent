# -*- coding: utf-8 -*-
import asyncio, json, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
import live_common as L

DUMP = r"""
(() => {
  const out = {};
  out.u6 = Array.from(document.querySelectorAll('[data-testid*="u6"],[data-u6], [class*="question"], [class*="Question"]'))
    .slice(0, 12).map(e => ({tag:e.tagName, testid:e.getAttribute('data-testid'),
      cls:String(e.className).slice(0,80), text:String(e.innerText||'').replace(/\s+/g,' ').slice(0,160)}));
  // all buttons with text or aria/title
  out.buttons = Array.from(document.querySelectorAll('button')).map(b => ({
    aria:b.getAttribute('aria-label'), title:b.getAttribute('title'), testid:b.getAttribute('data-testid'),
    disabled:!!b.disabled, cls:String(b.className).slice(0,70),
    text:String(b.innerText||'').replace(/\s+/g,' ').slice(0,30)
  }));
  // elements that look like a send affordance (svg lucide)
  out.svg = Array.from(document.querySelectorAll('svg')).map(s => {
    const p = s.closest('button') || s.parentElement;
    return { cls:String(s.getAttribute('class')||'').slice(0,60),
             parentTag: p?p.tagName:null, parentCls: p?String(p.className).slice(0,60):null,
             parentDisabled: p&&p.tagName==='BUTTON'?!!p.disabled:null };
  }).filter(x => /send|arrow|paper|up/i.test(x.cls));
  // composer container buttons
  const tas = Array.from(document.querySelectorAll('textarea'));
  out.textareas = tas.map(t => ({ph:t.getAttribute('placeholder'), len:t.value.length}));
  return out;
})()
"""


async def main():
    async with L.C.Cdp() as cdp:
        await L.ensure_agents(cdp, 25)
        d = await cdp.eval(DUMP)
        print(json.dumps(d, ensure_ascii=False, indent=1)[:6000])


asyncio.run(main())
