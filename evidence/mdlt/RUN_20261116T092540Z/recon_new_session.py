# -*- coding: utf-8 -*-
"""READ-ONLY recon: find new-session control on #/agents + current view state."""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright  # noqa: E402
from pw_prewarm import prewarm  # noqa: E402

CDP, VITE = 9391, "5231"
OUT = {}


async def main():
    try:
        await asyncio.wait_for(prewarm("http://127.0.0.1:%d" % CDP), timeout=15)
        OUT["prewarm"] = "ok"
    except Exception as e:
        OUT["prewarm"] = "fail:%s" % str(e)[:100]
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp("http://127.0.0.1:%d" % CDP, timeout=10000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if VITE in p.url), pages[0])
        await page.bring_to_front()
        OUT["buttons"] = await page.evaluate("""() => {
          const vis = e => e && e.offsetParent !== null;
          const out = [];
          for (const b of document.querySelectorAll('button, [role=button], [data-insp-path]')) {
            if (!vis(b)) continue;
            const t = (b.innerText||'').trim().replace(/\\s+/g,' ');
            const p = b.getAttribute('data-insp-path')||'';
            const al = b.getAttribute('aria-label')||'';
            if (!t && !al && !p) continue;
            if (/新建|新会话|添加会话|会话|new|plus|加号|[+]/i.test(t+' '+al+' '+p) || /Add|New/i.test(p)) {
              const r = b.getBoundingClientRect();
              out.push({tag:b.tagName, text:t.slice(0,40), aria:al.slice(0,40), path:p.slice(-90),
                        x:Math.round(r.x+r.width/2), y:Math.round(r.y+r.height/2), w:Math.round(r.width), h:Math.round(r.height)});
            }
          }
          return out.slice(0, 40);
        }""")
        OUT["state"] = await page.evaluate("""() => {
          const s = window.store.getState();
          return {hash: location.hash,
                  madoka: !!(s.settings && s.settings.madokaEnabled),
                  agents: (s.agents && s.agents.agents || []).map(a=>({id:a.id,name:a.name,model:a.model})).slice(0,5),
                  currentSession: (s.agents && (s.agents.currentSessionId || s.agents.activeSessionId)) || null};
        }""")
        OUT["text_head"] = await page.evaluate("() => document.body.innerText.slice(0,700)")
        OUT["message_counts"] = await page.evaluate("""() => ({
          candidateSelectors: ['[data-msg-id]','[data-message-id]','.message-item','[class*=message]'].map(sel => ({sel, n: document.querySelectorAll(sel).length})),
          textareas: Array.from(document.querySelectorAll('textarea')).filter(t=>t.offsetParent!==null).length
        })""")
    print(json.dumps(OUT, ensure_ascii=False, indent=2)[:9000])
    return 0


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(asyncio.wait_for(main(), 55)))
    except Exception as e:
        print(json.dumps({"fatal": "%s: %s" % (type(e).__name__, str(e)[:200]), "partial": OUT}, ensure_ascii=False))
        sys.exit(4)
