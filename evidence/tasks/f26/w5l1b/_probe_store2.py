# -*- coding: utf-8 -*-
"""Read-only store shape probe #2 (assistant/defaultAssistant/llm.defaultModel)."""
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
  const a = s.assistants || {};
  const p = (x) => x ? {id:x.id, name:x.name, model: x.model?{id:x.model.id, provider:x.model.provider, name:x.model.name}:null,
    topics: (x.topics||[]).map(t=>({id:t.id,name:t.name,assistantId:t.assistantId}))} : null;
  return {
    defaultAssistant: p(a.defaultAssistant),
    assistants: (a.assistants||[]).map(p),
    llm_defaultModel: s.llm&&s.llm.defaultModel ? {id:s.llm.defaultModel.id, provider:s.llm.defaultModel.provider, name:s.llm.defaultModel.name} : null,
    tabs: s.tabs ? Object.keys(s.tabs) : null,
    currentTab: s.tabs && (s.tabs.activeTabId||s.tabs.currentTabId) || null
  };
})()"""


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp(CDP, timeout=15000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if "5218" in p.url), pages[0])
        out = await page.evaluate(JS)
        open(os.path.join(HERE, "_probe_store2.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=2))
        print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
