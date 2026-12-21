# -*- coding: utf-8 -*-
"""Read-only probe #2: current topic last messages from renderer store entities."""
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
  const msgs = ids.map(id=>ents[id]).filter(Boolean).slice(-8).map(x=>({
    id:x.id, role:x.role, topicId:x.topicId, assistantId:x.assistantId,
    status:x.status, model: x.model ? {id:x.model.id, provider:x.model.provider} : null,
    content: typeof x.content === 'string' ? x.content.slice(0,200) : JSON.stringify(x.content||'').slice(0,300),
    blocks: x.blocks ? x.blocks.map(b=>({type:b.type, content:(b.content||'').slice?.(0,120), status:b.status})) : null
  }));
  return {topic, total:ids.length, msgs};
})()"""


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp(CDP, timeout=15000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if "5218" in p.url), pages[0])
        out = await page.evaluate(JS)
        open(os.path.join(HERE, "_probe_messages2.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=2))
        print(json.dumps(out, ensure_ascii=True, indent=2)[:6000])


if __name__ == "__main__":
    asyncio.run(main())
