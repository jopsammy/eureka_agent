"""E3 element-timing 一次性补测：跨帧 paint 下既有元素动态补属性是否可得条目（3.1 可行性收束）。"""
import asyncio
import json

from e1_cdp_lib import connect_page, log

STEP1 = r"""(() => {
  const cands = Array.from(document.querySelectorAll('h1,h2,h3,span,div,p,button'))
    .filter(e => (e.textContent || '').trim().length > 3 && e.offsetWidth > 0 && !e.getAttribute('elementtiming'))
    .slice(0, 6);
  window.__e3tag = cands.map((el) => {
    el.setAttribute('elementtiming', 'e3-xf-' + window.__e3tag_n++);
    const old = el.style.color;
    el.style.color = 'rgb(11,22,33)';
    return old;
  });
  return { tagged: cands.length };
})()"""

INIT = r"""(() => { window.__e3tag_n = 0; return true; })()"""

STEP2 = r"""(() => {
  const els = Array.from(document.querySelectorAll('[elementtiming^="e3-xf-"]'));
  els.forEach((el, i) => { el.style.color = (window.__e3tag || [])[i] || ''; });
  const l = window.__e3log || { element: [] };
  return { xf: l.element.filter(e => (e.identifier || '').startsWith('e3-xf-')),
           total_element: l.element.length };
})()"""


async def go():
    async with connect_page() as cdp:
        await cdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
        await cdp.eval_js(INIT)
        log(f"step1: {await cdp.eval_js(STEP1)}")
        await asyncio.sleep(0.3)
        r = await cdp.eval_js(STEP2)
        log(f"cross-frame entries: n={len(r['xf'])} total_element={r['total_element']}")
        for e in r["xf"]:
            log(f"  {e.get('identifier')} renderTime={e.get('renderTime')} el={e.get('element')}")
        with open("e3_et_crossframe.json", "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
        log("written e3_et_crossframe.json")


if __name__ == "__main__":
    asyncio.run(go())
