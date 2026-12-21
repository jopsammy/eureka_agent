# -*- coding: utf-8 -*-
"""Read-only probe of the renderer message store (chat reply detection)."""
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
  const m = s.messages || {};
  const out = {keys:Object.keys(m)};
  for (const k of Object.keys(m)) {
    const v = m[k];
    if (Array.isArray(v)) out[k] = {type:'array', len:v.length, sample:v.slice(-3).map(x=>({id:x.id, role:x.role, hasContent: !!(x.content), contentHead: JSON.stringify(x.content||'').slice(0,120), topicId:x.topicId, assistantId:x.assistantId}))};
    else if (v && typeof v === 'object') out[k] = {type:'object', keys:Object.keys(v).slice(0,5), len:Object.keys(v).length};
    else out[k] = {type:typeof v, value:String(v).slice(0,60)};
  }
  return out;
})()"""


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp(CDP, timeout=15000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if "5218" in p.url), pages[0])
        out = await page.evaluate(JS)
        open(os.path.join(HERE, "_probe_messages.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=2))
        print(json.dumps(out, ensure_ascii=True, indent=2)[:6000])


if __name__ == "__main__":
    asyncio.run(main())
