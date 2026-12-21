# -*- coding: utf-8 -*-
"""READ-ONLY recon on dev-58: renderer provider/model list + model picker items.

No state change: opens the model picker, dumps items, closes with ESC.
Prints one JSON object to stdout. Code-level wall: 50s.
"""
import asyncio
import json
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright  # noqa: E402
from pw_prewarm import prewarm  # noqa: E402

CDP = 9391
VITE = "5231"
OUT = {}


async def main():
    t0 = time.time()
    try:
        await asyncio.wait_for(prewarm("http://127.0.0.1:%d" % CDP), timeout=15)
        OUT["prewarm"] = "ok"
    except Exception as e:
        OUT["prewarm"] = "fail:%s" % str(e)[:120]
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp("http://127.0.0.1:%d" % CDP, timeout=10000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if VITE in p.url), pages[0])
        await page.bring_to_front()
        OUT["page_url"] = page.url
        OUT["store"] = await page.evaluate("""() => {
          const s = window.store && window.store.getState ? window.store.getState() : null;
          if (!s) return {err: 'no store'};
          const provs = (s.llm && s.llm.providers) || [];
          const pick = provs.filter(p => /deep/i.test(String(p.id||'')+' '+String(p.name||'')) || (p.models||[]).some(m => /deep/i.test(String(m.id||'')+' '+String(m.name||''))));
          return {
            hash: location.hash,
            madokaEnabled: !!(s.settings && s.settings.madokaEnabled),
            providerTotal: provs.length,
            providers: pick.map(p => ({id:p.id, name:p.name, enabled:!!p.enabled, modelIds:(p.models||[]).map(m=>m.id)})),
            assistant: (s.assistants && s.assistants.assistants || []).map(a => ({id:a.id, name:a.name, model:a.model})).slice(0,10)
          };
        }""")
        # eureka agent binding via main getStatus-independent store lookups
        OUT["agents_v1"] = await page.evaluate("""async () => {
          try {
            const st = await window.api.apiServer.getStatus();
            const key = (st && st.config && st.config.apiKey) || '';
            const r = await fetch('http://127.0.0.1:23391/v1/agents', {headers: key ? {'x-api-key': key} : {}});
            const j = await r.json();
            return {status: r.status, eureka: (j.data||[]).filter(a=>a.type==='eureka').map(a=>({id:a.id,name:a.name,model:a.model}))};
          } catch(e) { return {err: String(e)}; }
        }""")
        # open model picker (read-only inspection)
        OUT["picker"] = {"click": None, "items": [], "text": ""}
        try:
            btn = page.get_by_role("button", name="选择模型").first
            cnt = await btn.count()
            OUT["picker"]["buttonCount"] = cnt
            if cnt > 0 and await btn.is_visible():
                box = await btn.bounding_box()
                if box:
                    await page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                    OUT["picker"]["click"] = "ok"
                    await asyncio.sleep(1.5)
                    dump = await page.evaluate("""() => {
                      const vis = e => e && e.offsetParent !== null;
                      const panels = Array.from(document.querySelectorAll('.ant-dropdown, .ant-popover, [role="dialog"], .ant-modal')).filter(vis);
                      const items = [];
                      for (const p of panels) {
                        for (const el of p.querySelectorAll('*')) {
                          if (el.children.length !== 0) continue;
                          const t = (el.innerText||'').trim();
                          if (t && t.length < 80) items.push(t);
                        }
                      }
                      return {panels: panels.length, items: Array.from(new Set(items)).slice(0, 200),
                              bodyTail: document.body.innerText.slice(-500)};
                    }""")
                    OUT["picker"].update(dump)
                    try:
                        await page.keyboard.press("Escape")
                    except Exception:
                        pass
        except Exception as e:
            OUT["picker"]["error"] = "%s: %s" % (type(e).__name__, str(e)[:160])
        OUT["dom"] = await page.evaluate("""() => ({
          textareas: Array.from(document.querySelectorAll('textarea')).filter(t=>t.offsetParent!==null).length,
          buttons: Array.from(document.querySelectorAll('button')).filter(b=>b.offsetParent!==null).length,
          hash: location.hash
        })""")
    OUT["elapsed_s"] = round(time.time() - t0, 2)
    print(json.dumps(OUT, ensure_ascii=False, indent=2)[:12000])
    return 0


if __name__ == "__main__":
    try:
        rc = asyncio.run(asyncio.wait_for(main(), 50))
    except Exception as e:
        print(json.dumps({"fatal": "%s: %s" % (type(e).__name__, str(e)[:300]), "partial": OUT}, ensure_ascii=False))
        rc = 4
    sys.exit(rc)
