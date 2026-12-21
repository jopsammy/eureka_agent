# -*- coding: utf-8 -*-
"""Read-only: current cluster view state (fullscreen vs compact) + composer button top."""
import asyncio, json, os, socket, sys, time
FIX = r"D:\eureka_agent\test_reports\r17_rerun_v3_20261122\fix"
PROBES = r"D:\eureka_agent\test_reports\f27\r9\probes"
OUT = os.path.join(FIX, "view_state_probe.json")
JS = r"""
(() => {
  const rct = (e)=>{ if(!e) return null; const r=e.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height,bottom:r.bottom}; };
  const t=document.querySelector('[data-cluster-fs-toggle]');
  const p=document.querySelector('[data-cluster-panel-root]');
  const labels=document.querySelectorAll('[data-label]').length;
  const nodes=document.querySelectorAll('[data-cluster-node],[data-cluster-render-node]').length;
  const pause=document.querySelector('svg.lucide-circle-pause');
  let pr=null, pHit=null, pSvgPe=null, pBtn=null;
  if(pause){ pr=rct(pause); const b=pause.closest('button')||pause; pBtn=b; pSvgPe=getComputedStyle(pause).pointerEvents;
    const x=pr.x+pr.w/2,y=pr.y+pr.h/2; let top=null; try{top=document.elementFromPoint(x,y);}catch(_){}
    pHit={top: top?((top.tagName||'').toLowerCase()):null, in_button:!!(top&&(top===b||b.contains(top)))}; }
  // composer rightmost button top (proxy when pause absent)
  const tas=Array.from(document.querySelectorAll('textarea'));
  const ta=tas.find(x=>(x.getAttribute('placeholder')||'').includes('输入'))||tas[0]||null;
  let cbtn=null; if(ta){ let box=ta.closest('form')||ta.parentElement; for(let i=0;i<8&&box&&box.parentElement;i++){ if(box.querySelector&&box.querySelector('button'))break; box=box.parentElement; } const bs=box?Array.from(box.querySelectorAll('button')):[]; cbtn=bs.length?bs[bs.length-1]:null; }
  return {ok:true, toggle_present:!!t, toggle_text:t?String(t.textContent||'').trim().slice(0,40):null,
    toggle_title:t?(t.getAttribute('title')||null):null, panel_present:!!p, panel_rect:rct(p),
    labels:labels, nodes:nodes, vw:window.innerWidth, vh:window.innerHeight,
    pause_present:!!pause, pause_rect:pr, pause_svg_pointer_events:pSvgPe, pause_hit:pHit,
    composer_btn_rect:rct(cbtn)};
})()
"""
def up(p):
    s=socket.socket(); s.settimeout(2)
    try: s.connect(("127.0.0.1",p)); return True
    except OSError: return False
    finally: s.close()
async def run():
    sys.path.insert(0,PROBES); os.environ["R9_CDP_PORT"]="9403"; os.environ.setdefault("R9_VITE_PORT","5243")
    import cdp_common as C
    async with C.Cdp() as cdp:
        d=await cdp.eval(JS,timeout=10) or {}; d["page_url"]=(getattr(cdp,"page",None) or {}).get("url"); return d
def main():
    os.makedirs(FIX,exist_ok=True); res={"ts":time.strftime("%Y-%m-%dT%H:%M:%S")}
    if not (up(9403) and up(5243)): res["blocked"]="BLOCKED(cdp_unavailable)"
    else:
        try: res["facts"]=asyncio.run(run())
        except Exception as exc: res["blocked"]="BLOCKED(probe_error)"; res["error"]="%s:%s"%(type(exc).__name__,str(exc)[:300])
    with open(OUT,"w",encoding="utf-8",newline="") as fh: json.dump(res,fh,ensure_ascii=False,indent=1)
    print(json.dumps(res.get("facts") or res,ensure_ascii=False,indent=1)); return 0
if __name__=="__main__": raise SystemExit(main())
