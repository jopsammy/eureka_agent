# -*- coding: utf-8 -*-
"""Read-only renderer diagnostic v2: textareas / send controls / active element."""
import asyncio
import json
import os
import sys

ROOT = r"D:\eureka_agent"
sys.path.insert(0, os.path.join(ROOT, "test_reports", "r17", "_harness"))
import f02deep_common_r17 as L  # noqa: E402

JS = r"""(()=>{
 const tas=[...document.querySelectorAll('textarea')].map((t,i)=>({i, ph:t.getAttribute('placeholder'),
   len:t.value.length, dis:t.disabled, ro:t.readOnly,
   vis:!!(t.offsetWidth||t.offsetHeight||t.getClientRects().length)}));
 const icons=[...document.querySelectorAll('svg')].map(s=>String(s.getAttribute('class')||'')).filter(c=>/lucide-(send|arrow-up|pause|corner-down-left)/.test(c));
 const ae=document.activeElement;
 const sendish=[...document.querySelectorAll('[data-testid*="send"],button[aria-label*="发送"],button[aria-label*="Send"]')]
   .map(b=>({tid:b.getAttribute('data-testid'),al:b.getAttribute('aria-label'),dis:!!b.disabled}));
 return {n_ta:tas.length, tas, icons, sendish,
         active: ae?{tag:ae.tagName, ph:ae.getAttribute&&ae.getAttribute('placeholder')} : null};
})()"""


async def main():
    async with L.C.Cdp() as cdp:
        r = await cdp.eval(JS, timeout=10)
        print(json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
