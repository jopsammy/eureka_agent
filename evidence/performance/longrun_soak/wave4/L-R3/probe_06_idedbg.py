# -*- coding: utf-8 -*-
import sys, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\longrun_soak\wave4\L-R3")
import drive

def met():
    return drive.page_metrics() or {}

def dump_panel():
    return drive.ev(r"""(()=>{
      const p=document.querySelector('[data-testid=ide-panel]');
      const z=document.querySelector('[data-testid=ide-panel-editor-zone]');
      const tw=document.querySelector('[role=treeitem]');
      const out={hasPanel:!!p, hasEditorZone:!!z,
        editorHidden: z?z.getAttribute('data-hidden'):null,
        panelText: p?p.innerText.replace(/\n+/g,' | ').slice(0,300):null,
        testids: p?[...p.querySelectorAll('[data-testid]')].map(e=>e.getAttribute('data-testid')).slice(0,40):[],
        treeRowHtml: tw?tw.outerHTML.slice(0,300):null,
        treeRowClass: tw?(tw.className||'').toString():null };
      return out;})()""")

print("PRE", json.dumps(dump_panel(), ensure_ascii=False))

# try clicking a visible root .py file row via the row's own click + content wrapper
r = drive.ev(r"""(function(n){
  const els=[...document.querySelectorAll('[role=treeitem]')];
  let hit=null;
  for(const e of els){ if(((e.innerText||'').trim())===n){hit=e;break;} }
  if(!hit) return {ok:false,needle:n,count:els.length};
  const r=hit.getBoundingClientRect();
  const wrapper=hit.querySelector('.ant-tree-node-content-wrapper')||hit;
  const ev={(bubbles:true,cancelable:true,view:window,clientX:r.x+20,clientY:r.y+8)};
  for(const t of ['pointerdown','mousedown','pointerup','mouseup','click']){
    try{wrapper.dispatchEvent(new MouseEvent(t,ev));}catch(e){}
  }
  return {ok:true, rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],
          wrapperClass:(wrapper.className||'').toString().slice(0,60)};
})(%s)""" % json.dumps("start_dev.py"))
print("CLICK", json.dumps(r, ensure_ascii=False))
time.sleep(3.0)
print("POST", json.dumps(dump_panel(), ensure_ascii=False))
print("MET", json.dumps({k: met().get(k) for k in ('nodes','monaco','xterm','ideTree')}, ensure_ascii=False))
