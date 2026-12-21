# -*- coding: utf-8 -*-
"""Read-only renderer diagnostic: composer / send button / modal state (no product action)."""
import asyncio
import json
import os
import sys

ROOT = r"D:\eureka_agent"
HARNESS = os.path.join(ROOT, "test_reports", "r17", "_harness")
sys.path.insert(0, HARNESS)
import f02deep_common_r17 as L  # noqa: E402

JS = r"""(()=>{
 const areas=[...document.querySelectorAll('textarea')];
 const ta=areas[areas.length-1]||null;
 const btns=[...document.querySelectorAll('button')].map(b=>({
   al:b.getAttribute('aria-label')||'', tid:b.getAttribute('data-testid')||'',
   dis:!!b.disabled, txt:String(b.textContent||'').trim().slice(0,20), cls:String(b.className||'').slice(0,60)}));
 const send=btns.filter(b=>/send|发送/i.test(b.al+' '+b.tid+' '+b.cls));
 const modal=[...document.querySelectorAll('[data-terminate-modal="true"],[role="dialog"],.modal')].map(e=>String(e.className||'').slice(0,80));
 return {href:location.href, ta: ta?{len:ta.value.length,dis:ta.disabled,ro:ta.readOnly,ph:ta.getAttribute('placeholder')}:null,
         send:send, buttons:btns.length, modal:modal.slice(0,5),
         bodyText:String(document.body.innerText||'').slice(0,300)};
})()"""


async def main():
    async with L.C.Cdp() as cdp:
        print(json.dumps(await cdp.eval(JS, timeout=10), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
