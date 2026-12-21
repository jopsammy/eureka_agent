# -*- coding: utf-8 -*-
"""Read-only: composer length vs send-button aria-disabled (state-sync check)."""
import asyncio
import json
import os
import sys

ROOT = r"D:\eureka_agent"
sys.path.insert(0, os.path.join(ROOT, "test_reports", "r17", "_harness"))
import f02deep_common_r17 as L  # noqa: E402

JS = r"""(()=>{
 const t=[...document.querySelectorAll('textarea')][0];
 const s=document.querySelector('i.icon-ic_send') || document.querySelector('[aria-label="发送"]') || document.querySelector('[aria-label="Send"]');
 return {len: t?t.value.length:null,
         send: s?{aria:s.getAttribute('aria-label'), dis:s.getAttribute('aria-disabled'), cls:String(s.className)}:null};
})()"""


async def main():
    async with L.C.Cdp() as cdp:
        print(json.dumps(await cdp.eval(JS, timeout=10), ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
