# -*- coding: utf-8 -*-
"""READ-ONLY recon #2 on dev-58: complete enabled-provider model list + model picker dump.

No binding change. Opens the current model selector, dumps selectable items, ESC.
Writes JSON to stdout; code-level wall 60s.
"""
import asyncio
import json
import re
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

        OUT["enabled_providers"] = await page.evaluate("""() => {
          const s = window.store.getState();
          return (s.llm.providers||[]).filter(p=>p.enabled).map(p=>({id:p.id,
            modelIds:(p.models||[]).map(m=>m.id)}));
        }""")
        OUT["any_model_named_deepseek_flash"] = await page.evaluate("""() => {
          const s = window.store.getState();
          const hits = [];
          for (const p of (s.llm.providers||[])) {
            for (const m of (p.models||[])) {
              if (String(m.id) === 'deepseek-flash') hits.push({provider:p.id, enabled:!!p.enabled, model:m.id});
            }
          }
          return hits;
        }""")

        OUT["selector_candidates"] = await page.evaluate("""() => {
          const vis = e => e && e.offsetParent !== null;
          const out = [];
          for (const el of document.querySelectorAll('button, [role=button], [data-insp-path]')) {
            if (!vis(el)) continue;
            const t = (el.innerText||'').trim();
            const p = el.getAttribute('data-insp-path')||'';
            if (/deepseek|閫夋嫨妯″瀷|model/i.test(t + ' ' + p)) {
              const r = el.getBoundingClientRect();
              out.push({tag:el.tagName, text:t.slice(0,60), path:p.slice(-80),
                        x:Math.round(r.x+r.width/2), y:Math.round(r.y+r.height/2),
                        w:Math.round(r.width), h:Math.round(r.height)});
            }
          }
          return out.slice(0, 20);
        }""")

        OUT["picker"] = {"opened": None, "items": []}
        cands = OUT["selector_candidates"]
        pick = next((c for c in cands if c["tag"] == "BUTTON" and c["w"] > 0 and c["h"] > 0
                     and re.search(r"deepseek|閫夋嫨妯″瀷|model", c["text"] + " " + c["path"], re.I)), None)
        if pick:
            try:
                await page.mouse.click(pick["x"], pick["y"])
                OUT["picker"]["opened"] = {"clicked_text": pick["text"], "path": pick["path"]}
                await asyncio.sleep(1.5)
                dump = await page.evaluate("""() => {
                  const vis = e => e && e.offsetParent !== null;
                  const panels = Array.from(document.querySelectorAll('.ant-dropdown, .ant-popover, [role="dialog"], .ant-modal, .ant-select-dropdown')).filter(vis);
                  const items = [];
                  for (const p of panels) {
                    for (const el of p.querySelectorAll('*')) {
                      if (el.children.length !== 0) continue;
                      const t = (el.innerText||'').trim();
                      if (t && t.length < 80) items.push(t);
                    }
                  }
                  return {panels: panels.length, items: Array.from(new Set(items)).slice(0, 200),
                          tail: document.body.innerText.slice(-700)};
                }""")
                OUT["picker"].update(dump)
            except Exception as e:
                OUT["picker"]["error"] = "%s: %s" % (type(e).__name__, str(e)[:160])
        else:
            OUT["picker"]["note"] = "no selector candidate found"

        # bound model readback
        OUT["agents_v1"] = await page.evaluate("""async () => {
          try {
            const st = await window.api.apiServer.getStatus();
            const key = (st && st.config && st.config.apiKey) || '';
            const r = await fetch('http://127.0.0.1:23391/v1/agents', {headers: key ? {'x-api-key': key} : {}});
            const j = await r.json();
            return {status: r.status, eureka: (j.data||[]).filter(a=>a.type==='eureka').map(a=>({id:a.id,name:a.name,model:a.model}))};
          } catch(e) { return {err: String(e)}; }
        }""")

        # close any popup
        for _ in range(2):
            try:
                await page.keyboard.press("Escape")
                await asyncio.sleep(0.3)
            except Exception:
                pass

    OUT["elapsed_s"] = round(time.time() - t0, 2)
    print(json.dumps(OUT, ensure_ascii=False, indent=2)[:14000])
    return 0


if __name__ == "__main__":
    try:
        rc = asyncio.run(asyncio.wait_for(main(), 60))
    except Exception as e:
        print(json.dumps({"fatal": "%s: %s" % (type(e).__name__, str(e)[:300]), "partial": OUT}, ensure_ascii=False))
        rc = 4
    sys.exit(rc)

