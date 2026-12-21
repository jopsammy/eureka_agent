# -*- coding: utf-8 -*-
"""Read-only: dump messageBlocks for the latest assistant error message."""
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
  const topic = m.currentTopicId;
  const ids = (m.messageIdsByTopic||{})[topic] || [];
  const ents = m.entities || {};
  const last = ids.map(id=>ents[id]).filter(Boolean).slice(-1)[0];
  const mb = s.messageBlocks || {};
  const mbEnts = mb.entities || {};
  const sel = (last && last.blocks || []).map(id => mbEnts[id] || (mb[id]) || null).filter(Boolean);
  const clean = (v, depth) => {
    if (depth>5) return '[deep]';
    if (Array.isArray(v)) return v.map(x=>clean(x, depth+1));
    if (v && typeof v === 'object') {
      const o={}; for (const k of Object.keys(v)) {
        if (/key|token|secret/i.test(k)) { o[k]='[redacted]'; continue; }
        o[k]=clean(v[k], depth+1);
      } return o;
    }
    if (typeof v === 'string' && v.length>800) return v.slice(0,800)+'...';
    return v;
  };
  return {msgId:last&&last.id, blocks:sel.map(b=>clean(b,0))};
})()"""


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp(CDP, timeout=15000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if "5218" in p.url), pages[0])
        out = await page.evaluate(JS)
        open(os.path.join(HERE, "_probe_blocks.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=2))
        print(json.dumps(out, ensure_ascii=True, indent=2)[:8000])


if __name__ == "__main__":
    asyncio.run(main())
