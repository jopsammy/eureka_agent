import json, sys, time
from playwright.sync_api import sync_playwright

CDP = "http://127.0.0.1:9455"
out = {}
with sync_playwright() as p:
    b = p.chromium.connect_over_cdp(CDP, timeout=15000)
    ctx = b.contexts[0] if b.contexts else b.new_context()
    page = None
    for pg in ctx.pages:
        if "5295" in (pg.url or ""):
            page = pg
            break
    if page is None and ctx.pages:
        page = ctx.pages[0]
    page.wait_for_load_state("domcontentloaded", timeout=15000)
    out["url"] = page.url
    out["title"] = page.title()
    # dump testids
    info = page.evaluate("""() => {
      const q = (sel) => Array.from(document.querySelectorAll(sel));
      const testids = q('[data-testid]').map(e=>({id:e.getAttribute('data-testid'), tag:e.tagName, txt:(e.innerText||'').slice(0,40)}));
      const textareas = q('textarea').map(e=>({ph:e.getAttribute('placeholder'), id:e.id, cls:e.className.slice(0,60)}));
      const inputs = q('input[type=text],input:not([type])').map(e=>({ph:e.getAttribute('placeholder'), id:e.id, cls:e.className.slice(0,60)}));
      const btns = q('button').slice(0,60).map(e=>({aria:e.getAttribute('aria-label'), txt:(e.innerText||'').slice(0,24), cls:e.className.slice(0,50), tid:e.getAttribute('data-testid')}));
      const bodyText = (document.body.innerText||'').slice(0,1500);
      return {testids, textareas, inputs, btns, bodyText, readyState:document.readyState, timeOrigin: performance.timeOrigin};
    }""")
    out["info"] = info
    print(json.dumps(out, ensure_ascii=False, indent=1)[:9000])
    b.close()
