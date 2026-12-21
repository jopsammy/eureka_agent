# -*- coding: utf-8 -*-
"""Read-only grid hit-test over the composer's rightmost (send/pause-area) button and its
svg, to see which points are hit-testable vs covered by a sibling overlay."""
import asyncio
import json
import os
import socket
import sys
import time

FIX = r"D:\eureka_agent\test_reports\r17_rerun_v3_20261122\fix"
PROBES = r"D:\eureka_agent\test_reports\f27\r9\probes"
CDP_PORT = 9403
OUT = os.path.join(FIX, "pointer_grid_probe.json")

JS = r"""
(() => {
  const desc = (e) => { if(!e) return null; const t=(e.tagName||'').toLowerCase();
    let c=''; try{const x=e.getAttribute&&e.getAttribute('class'); if(x)c=(String(x).trim().split(/\s+/)[0])||'';}catch(_){}
    return c?(t+'.'+c):t; };
  const tas = Array.from(document.querySelectorAll('textarea'));
  const ta = tas.find(t => (t.getAttribute('placeholder')||'').includes('输入')) || tas[0] || null;
  if (!ta) return {ok:false, reason:'no_textarea'};
  let box = ta.closest('form') || ta.parentElement;
  for (let i=0;i<8 && box && box.parentElement;i++){ if(box.querySelector&&box.querySelector('button')) break; box=box.parentElement; }
  const bs = box ? Array.from(box.querySelectorAll('button')) : [];
  const btn = bs.length ? bs[bs.length-1] : null;
  if (!btn) return {ok:false, reason:'no_button'};
  const svg = btn.querySelector('svg');
  const br = btn.getBoundingClientRect();
  const sr = svg ? svg.getBoundingClientRect() : null;
  const grid = { button: [], svg: [] };
  const scan = (rect, out) => {
    for (const fy of [0.05,0.15,0.25,0.35,0.45,0.55,0.65,0.75,0.85,0.95]) {
      for (const fx of [0.2,0.5,0.8]) {
        const x = Math.round((rect.x + rect.width*fx)*100)/100;
        const y = Math.round((rect.y + rect.height*fy)*100)/100;
        let top=null; try{ top=document.elementFromPoint(x,y); }catch(e){}
        const inBtn = !!(top && (top===btn || btn.contains(top)));
        const inSvg = !!(top && svg && (top===svg || svg.contains(top)));
        out.push({ fx:fx, fy:fy, x:x, y:y, top: desc(top), in_button: inBtn, in_svg: inSvg });
      }
    }
  };
  scan(br, grid.button);
  if (sr) scan(sr, grid.svg);
  const countIn = (arr, k) => arr.filter(p=>p[k]).length;
  return {
    ok: true,
    button: desc(btn), button_rect: {x:br.x,y:br.y,w:br.width,h:br.height},
    svg: svg?desc(svg):null, svg_rect: sr?{x:sr.x,y:sr.y,w:sr.width,h:sr.height}:null,
    grid_button: grid.button, grid_svg: grid.svg,
    button_points_hitting_button: countIn(grid.button,'in_button'),
    button_points_hitting_svg: countIn(grid.button,'in_svg'),
    svg_points_hitting_svg: countIn(grid.svg,'in_svg'),
    svg_points_hitting_button: countIn(grid.svg,'in_button'),
    any_button_hit: countIn(grid.button,'in_button')>0 || countIn(grid.svg,'in_button')>0,
    any_svg_hit: countIn(grid.button,'in_svg')>0 || countIn(grid.svg,'in_svg')>0,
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
        d = await cdp.eval(JS, timeout=10) or {}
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
        print(json.dumps({k:f.get(k) for k in ("button","button_rect","svg","svg_rect",
            "button_points_hitting_button","button_points_hitting_svg",
            "svg_points_hitting_svg","svg_points_hitting_button","any_button_hit","any_svg_hit")},
            ensure_ascii=False, indent=1))
        # show the svg grid compactly
        print("SVG grid (fy,fx)->top,in_button,in_svg:")
        for p in f.get("grid_svg") or []:
            print("  fy=%.2f fx=%.2f y=%.1f top=%s in_btn=%s in_svg=%s" % (
                p["fy"],p["fx"],p["y"],p["top"],p["in_button"],p["in_svg"]))
    else:
        print(json.dumps(res,ensure_ascii=False,indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
