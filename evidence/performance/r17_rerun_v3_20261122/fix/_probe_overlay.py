# -*- coding: utf-8 -*-
"""Read-only: identify the element topping the composer buttons and the cluster panel state."""
import asyncio
import json
import os
import socket
import sys
import time

FIX = r"D:\eureka_agent\test_reports\r17_rerun_v3_20261122\fix"
PROBES = r"D:\eureka_agent\test_reports\f27\r9\probes"
CDP_PORT = 9403
OUT = os.path.join(FIX, "pointer_overlay_probe.json")

JS = r"""
(() => {
  const desc = (e) => { if(!e) return null; const t=(e.tagName||'').toLowerCase();
    let c=''; try{const x=e.getAttribute&&e.getAttribute('class'); if(x)c=(String(x).trim().split(/\s+/)[0])||'';}catch(_){}
    return c?(t+'.'+c):t; };
  const cs = (e) => { if(!e) return null; try{const s=getComputedStyle(e); return {
    position:s.position, zIndex:s.zIndex, pointerEvents:s.pointerEvents,
    background:s.backgroundColor, opacity:s.opacity, visibility:s.visibility,
    overflow:s.overflow, inset:s.inset};}catch(_){return null;} };
  const rect = (e)=>{ if(!e) return null; const r=e.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; };

  const tas = Array.from(document.querySelectorAll('textarea'));
  const ta = tas.find(t => (t.getAttribute('placeholder')||'').includes('输入')) || tas[0] || null;
  let btn = null;
  if (ta) {
    let box = ta.closest('form') || ta.parentElement;
    for (let i=0;i<8 && box && box.parentElement;i++){ if(box.querySelector&&box.querySelector('button')) break; box=box.parentElement; }
    const bs = box ? Array.from(box.querySelectorAll('button')) : [];
    btn = bs.length ? bs[bs.length-1] : null;
  }
  const br = btn ? btn.getBoundingClientRect() : null;
  let efp = [], top = null;
  if (br && br.width>0 && br.height>0) {
    const x=br.x+br.width/2, y=br.y+br.height/2;
    try { top = document.elementFromPoint(x,y); } catch(e) {}
    try { efp = (document.elementsFromPoint?document.elementsFromPoint(x,y):[]).slice(0,8)
      .map(e=>({tag:desc(e), rect:rect(e), cs:cs(e)})); } catch(e) {}
  }
  const topDiv = document.querySelector('div.sc-gvzBWh');
  const panel = document.querySelector('[data-cluster-panel-root]');
  const fst = document.querySelector('[data-cluster-fs-toggle]');
  return {
    ok: true,
    textarea_present: !!ta,
    composer_btn: desc(btn), composer_btn_rect: rect(btn),
    elements_at_btn_center: efp,
    top_at_btn_center: desc(top),
    top_contains_btn: !!(top && btn && top.contains(btn)),
    btn_contains_top: !!(top && btn && btn.contains(top)),
    div_sc_gvzBWh: topDiv ? { tag: desc(topDiv), rect: rect(topDiv), cs: cs(topDiv),
      contains_btn: !!(topDiv && btn && topDiv.contains(btn)),
      contains_textarea: !!(topDiv && ta && topDiv.contains(ta)) } : null,
    panel_present: !!panel, panel_rect: rect(panel),
    fs_toggle_present: !!fst,
    fs_toggle_attrs: fst ? { open: fst.getAttribute('data-cluster-fs-toggle'),
      aria: fst.getAttribute('aria-label'), title: fst.getAttribute('title') } : null,
    body_children_top3: Array.from(document.body.children).slice(0,8).map(e=>({tag:desc(e), rect:rect(e)})),
  };
})()
"""


def up(p):
    s = socket.socket(); s.settimeout(2)
    try: s.connect(("127.0.0.1", p)); return True
    except OSError: return False
    finally: s.close()


async def run():
    sys.path.insert(0, PROBES)
    os.environ["R9_CDP_PORT"] = str(CDP_PORT)
    os.environ.setdefault("R9_VITE_PORT", "5243")
    import cdp_common as C
    async with C.Cdp() as cdp:
        d = await cdp.eval(JS, timeout=10) or {}
        d["page_url"] = (getattr(cdp, "page", None) or {}).get("url")
        return d


def main():
    os.makedirs(FIX, exist_ok=True)
    res = {"cdp_port": CDP_PORT, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    if not (up(CDP_PORT) and up(5243)):
        res["blocked"] = "BLOCKED(cdp_unavailable)"
    else:
        try:
            res["facts"] = asyncio.run(run())
        except Exception as exc:  # noqa: BLE001
            res["blocked"] = "BLOCKED(probe_error)"
            res["error"] = "%s:%s" % (type(exc).__name__, str(exc)[:300])
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    print(json.dumps(res.get("facts") or res, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
