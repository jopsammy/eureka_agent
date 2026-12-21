# -*- coding: utf-8 -*-
"""End-to-end self-test: rp_v3.real_click on a harmless button whose svg is
pointer-events:none -> must resolve via the clickable ancestor and report trusted_n>=2,
hit.inAnchor=true. Verifies the fixed real_click path (not just predicates)."""
import asyncio
import json
import os
import socket
import sys
import time

FIX = r"D:\eureka_agent\test_reports\r17_rerun_v3_20261122\fix"
HARNESS = r"D:\eureka_agent\test_reports\r17\_harness"
PROBES = r"D:\eureka_agent\test_reports\f27\r9\probes"
OUT = os.path.join(FIX, "rp_button_selftest.json")

INSTALL = r"""
(() => {
  const old=document.getElementById('__rp_v3_anchor_probe'); if(old) old.remove();
  const b=document.createElement('button'); b.id='__rp_v3_anchor_probe'; b.className='__rp_v3_anchor_probe';
  b.style.cssText='position:fixed;left:300px;top:150px;width:48px;height:36px;z-index:2147483647;background:rgba(0,0,0,0.01);border:0;padding:0;';
  const s=document.createElementNS('http://www.w3.org/2000/svg','svg');
  s.id='__rp_v3_anchor_probe_svg'; s.setAttribute('class','lucide lucide-probe');
  s.setAttribute('width','20'); s.setAttribute('height','20'); s.setAttribute('viewBox','0 0 24 24');
  s.style.cssText='pointer-events:none;display:block;margin:8px auto 0;';
  const p=document.createElementNS('http://www.w3.org/2000/svg','path');
  p.setAttribute('d','M4 4 L20 20'); p.setAttribute('stroke','black'); s.appendChild(p); b.appendChild(s);
  (document.body||document.documentElement).appendChild(b);
  return {ok:true};
})()
"""
REMOVE = r"""(() => { const e=document.getElementById('__rp_v3_anchor_probe'); if(e)e.remove(); return {ok:true}; })()"""


def up(p):
    s=socket.socket(); s.settimeout(2)
    try: s.connect(("127.0.0.1",p)); return True
    except OSError: return False
    finally: s.close()


async def run():
    sys.path.insert(0, HARNESS); sys.path.insert(0, PROBES)
    os.environ["R9_CDP_PORT"]="9403"; os.environ.setdefault("R9_VITE_PORT","5243")
    import cdp_common as C
    import rp_v3 as RP
    async with C.Cdp() as cdp:
        await cdp.eval(INSTALL, timeout=6)
        try:
            res = await RP.real_click(cdp, "#__rp_v3_anchor_probe_svg",
                                      note="button-svg pe:none selftest")
        finally:
            await cdp.eval(REMOVE, timeout=6)
        return res


def main():
    os.makedirs(FIX, exist_ok=True)
    res={"ts":time.strftime("%Y-%m-%dT%H:%M:%S"),"cdp_port":9403}
    if not (up(9403) and up(5243)):
        res["blocked"]="BLOCKED(cdp_unavailable)"
    else:
        try: res["real_click"]=asyncio.run(run())
        except Exception as exc:  # noqa: BLE001
            res["blocked"]="BLOCKED(selftest_error)"; res["error"]="%s:%s"%(type(exc).__name__,str(exc)[:300])
    with open(OUT,"w",encoding="utf-8",newline="") as fh:
        json.dump(res,fh,ensure_ascii=False,indent=1)
    rc=res.get("real_click") or {}
    print(json.dumps({"verdict":rc.get("verdict"),"ok":rc.get("ok"),
                      "trusted_n":rc.get("trusted_n"),"hit":rc.get("hit"),
                      "anchor_tag":(rc.get("trusted") or {}).get("types"),
                      "pointer_mode":rc.get("pointer_mode"),
                      "dom_click_used":rc.get("dom_click_used"),
                      "blocked":res.get("blocked")},ensure_ascii=False,indent=1))
    return 0 if (rc.get("ok") and int(rc.get("trusted_n") or 0)>=2) else 2


if __name__=="__main__":
    raise SystemExit(main())
