# -*- coding: utf-8 -*-
import sys, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\longrun_soak\wave4\L-R3")
import drive

def met():
    return drive.page_metrics() or {}

def titles():
    return drive.ev(r"""(()=>[...document.querySelectorAll('.ant-tree-title')].map(e=>(e.innerText||'').trim()).filter(Boolean))()""") or []

def click_title(needle):
    return drive.ev(r"""(function(n){
      const ts=[...document.querySelectorAll('.ant-tree-title')];
      for(const t of ts){ if(((t.innerText||'').trim())===n){
        const w=t.closest('.ant-tree-node-content-wrapper')||t;
        const r=w.getBoundingClientRect();
        w.click();
        return {ok:true,rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]};}}
      return {ok:false,needle:n};})(%s)""" % json.dumps(needle))

print("TITLES", json.dumps(titles()[:60], ensure_ascii=False))
print("CLICK_start_dev.py", json.dumps(click_title("start_dev.py"), ensure_ascii=False))
time.sleep(3.0)
print("MET1", json.dumps({k: met().get(k) for k in ('nodes','monaco','xterm','ideTree')}, ensure_ascii=False))
panel = drive.ev(r"""(()=>{const p=document.querySelector('[data-testid=ide-panel]');return p?p.innerText.replace(/\n+/g,' | ').slice(0,200):null;})()""")
print("PANEL", json.dumps(panel, ensure_ascii=False))
