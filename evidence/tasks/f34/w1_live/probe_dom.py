import asyncio
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (r"D:\eureka_agent\test_reports\f27\r9\probes", r"D:\eureka_agent\test_reports\f27\r9\t3t5\probes", HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import cdp_common as C  # noqa: E402

JS = r"""
(() => {
  const out = {eurekaEls: [], clickable: [], navTexts: []};
  const all = Array.from(document.querySelectorAll('*'));
  for (const el of all) {
    let blob = '';
    try { blob = (el.className && typeof el.className === 'string' ? el.className : '') + ' ' + (el.id || ''); } catch (e) {}
    const attrs = Array.from(el.attributes || []).map(a => a.name + '=' + String(a.value).slice(0,80)).join(' ');
    const txt = (el.textContent || '').trim().slice(0, 60);
    if (/eureka|madoka/i.test(blob + ' ' + attrs + ' ' + txt)) {
      out.eurekaEls.push({tag: el.tagName, cls: blob.slice(0,120), attrs: attrs.slice(0,300), text: txt, path: (function(){let n=el,acc=[];while(n&&n!==document.body&&acc.length<8){acc.unshift(n.tagName);n=n.parentElement;}return acc.join('>')})()});
      if (out.eurekaEls.length >= 40) break;
    }
  }
  for (const el of all) {
    const role = el.getAttribute && el.getAttribute('role');
    if (role === 'button' || el.tagName === 'BUTTON') {
      const txt = (el.textContent || '').trim().slice(0, 50);
      if (txt) out.clickable.push({tag: el.tagName, text: txt, aria: el.getAttribute('aria-label'), title: el.getAttribute('title'), disabled: !!el.disabled});
      if (out.clickable.length >= 60) break;
    }
  }
  out.navTexts = Array.from(document.querySelectorAll('nav *, [role="tablist"] *')).map(e => (e.textContent||'').trim()).filter(Boolean).slice(0, 40);
  return out;
})()
"""


async def main():
    async with C.Cdp() as cdp:
        data = await cdp.eval(JS)
    target = os.path.join(HERE, "dom_state.json")
    with open(target, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    print("wrote", target, "eurekaEls=", len(data.get("eurekaEls") or []), "clickable=", len(data.get("clickable") or []))


if __name__ == "__main__":
    asyncio.run(main())
