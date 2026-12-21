# -*- coding: utf-8 -*-
import sys, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\longrun_soak\wave4\L-R3")
import cdp, drive, ui

def st():
    return {"state": ui.state(), "cluster": ui.metrics().get("cluster"),
            "govDock": ui.metrics().get("govDock"), "govOpen": ui.metrics().get("govOpen"),
            "govFams": ui.metrics().get("govFams"), "nodes": ui.metrics().get("nodes")}

print("CURRENT", json.dumps(ui.state(), ensure_ascii=False))
# clean reload
drive.reload(); time.sleep(6)
ui.ensure_eureka()
time.sleep(3)
print("AFTER_RELOAD", json.dumps(st(), ensure_ascii=False))

# open cluster
print("OPEN_CLUSTER", json.dumps(ui.open_cluster(), ensure_ascii=False))
time.sleep(1.5)
print("AFTER_CLUSTER", json.dumps(st(), ensure_ascii=False))

# find candidate 治理 elements and their info
cands = ui.ev(r"""(()=>{
  const out=[];
  for(const e of document.querySelectorAll('button,[role=button],[role=tab],a,span,div')){
    const t=(e.innerText||'').trim();
    if(t.startsWith('治理') && t.length<=12){
      const r=e.getBoundingClientRect();
      out.push({tag:e.tagName, cls:(e.className||'').toString().slice(0,50), txt:t,
                rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],
                vis:r.width>0&&r.height>0});
    }
  }
  return out.slice(0,15);
})()""")
print("GOV_CANDS", json.dumps(cands, ensure_ascii=False, indent=1))

# click first visible candidate and see
r = ui.ev(r"""(()=>{
  const els=[...document.querySelectorAll('button,[role=button],[role=tab],a')];
  for(const e of els){const t=(e.innerText||'').trim();
    if(t.startsWith('治理')){const r=e.getBoundingClientRect();if(r.width>0){e.click();return {ok:true,txt:t,rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]};}}}
  return {ok:false};})()""")
print("CLICK1", json.dumps(r, ensure_ascii=False)); time.sleep(0.8)
print("AFTER_CLICK1", json.dumps(st(), ensure_ascii=False))
r2 = ui.ev(r"""(()=>{
  const els=[...document.querySelectorAll('button,[role=button],[role=tab],a')];
  for(const e of els){const t=(e.innerText||'').trim();
    if(t.startsWith('治理')){const r=e.getBoundingClientRect();if(r.width>0){e.click();return {ok:true,txt:t};}}}
  return {ok:false};})()""")
print("CLICK2", json.dumps(r2, ensure_ascii=False)); time.sleep(0.8)
print("AFTER_CLICK2", json.dumps(st(), ensure_ascii=False))
