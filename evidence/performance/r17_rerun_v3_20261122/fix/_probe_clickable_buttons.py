# -*- coding: utf-8 -*-
"""Read-only search for real, in-viewport, hit-testable icon buttons whose svg has
pointer-events:none (the hypothesized pause-control condition). Reports old (svg-only)
vs new (clickable-ancestor) predicate per candidate."""
import asyncio
import json
import os
import socket
import sys
import time

FIX = r"D:\eureka_agent\test_reports\r17_rerun_v3_20261122\fix"
PROBES = r"D:\eureka_agent\test_reports\f27\r9\probes"
CDP_PORT = 9403
OUT = os.path.join(FIX, "pointer_clickable_buttons.json")

JS = r"""
(() => {
  const desc = (e) => { if(!e) return null; const t=(e.tagName||'').toLowerCase();
    let c=''; try{const x=e.getAttribute&&e.getAttribute('class'); if(x)c=(String(x).trim().split(/\s+/)[0])||'';}catch(_){}
    return c?(t+'.'+c):t; };
  const cs = (e)=>{try{const s=getComputedStyle(e);return{pointer_events:s.pointerEvents,visibility:s.visibility,display:s.display};}catch(_){return null;}};
  const iw=window.innerWidth, ih=window.innerHeight;
  const out=[];
  const btns=Array.from(document.querySelectorAll('button')).slice(0,400);
  for(const b of btns){
    const svg=b.querySelector('svg');
    if(!svg) continue;
    const br=b.getBoundingClientRect();
    if(!(br.width>0&&br.height>0)) continue;
    if(br.x<0||br.y<0||br.x+br.width>iw||br.y+br.height>ih) continue; // in viewport
    const sr=svg.getBoundingClientRect();
    if(!(sr.width>0&&sr.height>0)) continue;
    // hit-test at button center and svg center
    let tb=null, ts=null;
    try{tb=document.elementFromPoint(br.x+br.width/2, br.y+br.height/2);}catch(e){}
    try{ts=document.elementFromPoint(sr.x+sr.width/2, sr.y+sr.height/2);}catch(e){}
    const inBtn=(t)=>(t && (t===b || b.contains(t)));
    const old=(t)=>(t && (t===svg || svg.contains(t)));
    const newp=(t)=>(t && (t===b || b.contains(t) || (t.closest && t.closest('button')===b)));
    out.push({
      button:desc(b), aria:b.getAttribute('aria-label'),
      button_rect:{x:br.x,y:br.y,w:br.width,h:br.height},
      svg:desc(svg), svg_pe:svg?(cs(svg)||{}).pointer_events:null,
      svg_rect:{x:sr.x,y:sr.y,w:sr.width,h:sr.height},
      btn_center_top:desc(tb), svg_center_top:desc(ts),
      btn_center_in_button:inBtn(tb), svg_center_in_button:inBtn(ts),
      btn_center_old:old(tb), svg_center_old:old(ts),
      btn_center_new:newp(tb), svg_center_new:newp(ts),
    });
  }
  const noneClickable = out.filter(c=> c.svg_pe==='none' && (c.btn_center_in_button||c.svg_center_in_button));
  const peNoneRejectedByOld = out.filter(c=> c.svg_pe==='none' && (c.btn_center_new||c.svg_center_new) && !(c.btn_center_old||c.svg_center_old));
  return {
    ok:true, iw:iw, ih:ih, n_buttons:out.length,
    n_svg_pe_none: out.filter(c=>c.svg_pe==='none').length,
    none_clickable: noneClickable,
    pe_none_rejected_by_old_predicate: peNoneRejectedByOld,
    sample_clickable: out.filter(c=> (c.btn_center_in_button||c.svg_center_in_button)).slice(0,8),
  };
})()
"""


def up(p):
    s=socket.socket(); s.settimeout(2)
    try: s.connect(("127.0.0.1",p)); return True
    except OSError: return False
    finally: s.close()


async def run():
    sys.path.insert(0, PROBES)
    os.environ["R9_CDP_PORT"]=str(CDP_PORT)
    os.environ.setdefault("R9_VITE_PORT","5243")
    import cdp_common as C
    async with C.Cdp() as cdp:
        d=await cdp.eval(JS,timeout=12) or {}
        d["page_url"]=(getattr(cdp,"page",None) or {}).get("url")
        return d


def main():
    os.makedirs(FIX, exist_ok=True)
    res={"cdp_port":CDP_PORT,"ts":time.strftime("%Y-%m-%dT%H:%M:%S")}
    if not (up(CDP_PORT) and up(5243)):
        res["blocked"]="BLOCKED(cdp_unavailable)"
    else:
        try: res["facts"]=asyncio.run(run())
        except Exception as exc:  # noqa: BLE001
            res["blocked"]="BLOCKED(probe_error)"; res["error"]="%s:%s"%(type(exc).__name__,str(exc)[:300])
    with open(OUT,"w",encoding="utf-8",newline="") as fh:
        json.dump(res,fh,ensure_ascii=False,indent=1)
    f=res.get("facts") or {}
    if f:
        print(json.dumps({k:f.get(k) for k in ("n_buttons","n_svg_pe_none",
            "none_clickable","pe_none_rejected_by_old_predicate","sample_clickable","page_url")},
            ensure_ascii=False, indent=1))
    else:
        print(json.dumps(res,ensure_ascii=False,indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
