# -*- coding: utf-8 -*-
"""Read-only: dump madoka switch state / clickability."""
import asyncio
import json
import os
import sys

CDP = "http://127.0.0.1:9378"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright  # noqa: E402

JS = r"""(() => {
  const s = window.store.getState();
  const nodes=[...document.querySelectorAll('[data-madoka-switch]')];
  return {hash:location.hash, madokaEnabled:s.settings.madokaEnabled,
    phase:(s.runtime.madoka||{}).phase, runtimeMadoka: JSON.parse(JSON.stringify(s.runtime.madoka||{})),
    switches:nodes.map(e=>({state:e.getAttribute('data-madoka-state'), phase:e.getAttribute('data-madoka-phase'),
      visible:e.offsetParent!==null, disabled:!!(e.disabled||e.getAttribute('aria-disabled')==='true'),
      rect:(()=>{const r=e.getBoundingClientRect();return {x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)};})(),
      html:e.outerHTML.slice(0,300)})),
    modals:[...document.querySelectorAll('.ant-modal')].filter(e=>e.offsetParent!==null).length
  };
})()"""


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp(CDP, timeout=15000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if "5218" in p.url), pages[0])
        out = await page.evaluate(JS)
        open(os.path.join(HERE, "_probe_madoka.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=2))
        print(json.dumps(out, ensure_ascii=True, indent=2)[:5000])


if __name__ == "__main__":
    asyncio.run(main())
