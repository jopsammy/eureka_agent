# -*- coding: utf-8 -*-
"""Read-only store shape probe on dev-45 (no writes)."""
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
  const alist = a.assistants || a.list || [];
  const aarr = Array.isArray(alist) ? alist : Object.values(alist||{});
  return {
    topKeys: Object.keys(s),
    assistantsKeys: Object.keys(a),
    activeIdCandidates: {assistants_activeAssistantId: a.activeAssistantId,
      runtime_activeAssistantId: (s.runtime||{}).activeAssistantId,
      runtime_keys: Object.keys(s.runtime||{})},
    assistants: aarr.slice(0,8).map(x=>({id:x.id, name:x.name, active:!!x.active,
      model: x.model?{id:x.model.id, provider:x.model.provider, name:x.model.name}:null,
      topicCount:(x.topics||[]).length})),
    llmKeys: Object.keys(s.llm||{}),
    llm_providers_isArray: Array.isArray((s.llm||{}).providers),
    settingsKeys: Object.keys(s.settings||{}).filter(k=>/model|assistant/i.test(k))
  };
})()"""


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp(CDP, timeout=15000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if "5218" in p.url), pages[0])
        out = await page.evaluate(JS)
        open(os.path.join(HERE, "_probe_store.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=2))
        print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
