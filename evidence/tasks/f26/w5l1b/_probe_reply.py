# -*- coding: utf-8 -*-
"""Read-only: evaluate the store reply-expression via Playwright (full error surface)."""
import asyncio
import json
import os
import sys

CDP = "http://127.0.0.1:9378"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright  # noqa: E402

FN = r"""(sinceMs) => {
  try {
    const s = window.store.getState();
    const m = s.messages || {};
    const topic = m.currentTopicId;
    const idMap = m.messageIdsByTopic || {};
    const ids = Array.isArray(idMap[topic]) ? idMap[topic] : [];
    const ents = m.entities || {};
    const mb = (s.messageBlocks || {}).entities || {};
    const collect = (v, out) => {
      if (v == null) return;
      if (typeof v === 'string') { out.push(v); return; }
      if (Array.isArray(v)) { v.forEach(x => collect(x, out)); return; }
      if (typeof v === 'object') { for (const k of Object.keys(v)) { if (k === 'error') continue; collect(v[k], out); } }
    };
    const msgs = ids.map(id => ents[id]).filter(Boolean);
    const blocksOf = (x) => (Array.isArray(x.blocks) ? x.blocks : []).map(bid => mb[bid]).filter(Boolean);
    const textOf = (x) => {
      try { const out = []; collect(x.content, out); blocksOf(x).forEach(b => collect(b.content, out)); return out.join('\n'); }
      catch (e) { return ''; }
    };
    const errsOf = (x) => blocksOf(x).map(b => b.error).filter(Boolean).map(e => (e && (e.message || JSON.stringify(e))) || '').filter(Boolean);
    const since = (x) => { const t = Date.parse(x.createdAt || ''); return !isNaN(t) && t >= sinceMs; };
    const users = msgs.filter(x => x.role === 'user' && since(x));
    const assts = msgs.filter(x => x.role === 'assistant' && since(x));
    return {ok:true, topic, user_since:users.length, asst_since:assts.length,
      user_text: users.map(textOf).join('\n').slice(0,900),
      asst: assts.map(x => ({id:x.id, status:x.status, model: x.model ? {id:x.model.id, provider:x.model.provider} : null,
        text: textOf(x).slice(0,1200), errors: errsOf(x).slice(0,3)}))};
  } catch (e) { return {ok:false, err:String(e), stack:String(e && e.stack || '').slice(0,800)}; }
}"""


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp(CDP, timeout=15000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if "5218" in p.url), pages[0])
        try:
            out = await page.evaluate(FN, 0)
        except Exception as e:  # noqa: BLE001
            out = {"playwright_error": type(e).__name__ + ": " + str(e)[:2000]}
        open(os.path.join(HERE, "_probe_reply.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=2))
        print(json.dumps(out, ensure_ascii=True, indent=2)[:6000])


if __name__ == "__main__":
    asyncio.run(main())
