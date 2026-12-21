# -*- coding: utf-8 -*-
import sys, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\longrun_soak\wave4\L-R3")
import cdp, drive

def met():
    return drive.page_metrics() or {}

def listtree():
    return drive.ev(r"""(()=>[...document.querySelectorAll('[role=treeitem],.monaco-list-row')].map(e=>(e.innerText||'').trim()).filter(Boolean))()""") or []

def click_text(needle, dbl=False):
    js = r"""(function(n,dbl){const els=[...document.querySelectorAll('[role=treeitem],.monaco-list-row')];
      for(const e of els){if(((e.innerText||'').trim())===n){
        const r=e.getBoundingClientRect();
        e.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,clientX:r.x+10,clientY:r.y+5}));
        e.dispatchEvent(new MouseEvent('mouseup',{bubbles:true,clientX:r.x+10,clientY:r.y+5}));
        e.dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:r.x+10,clientY:r.y+5}));
        if(dbl){e.dispatchEvent(new MouseEvent('dblclick',{bubbles:true,clientX:r.x+10,clientY:r.y+5}));}
        return {ok:true,rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]};}}
      return {ok:false,needle:n};})(%s,%s)""" % (json.dumps(needle), "true" if dbl else "false")
    return drive.ev(js)

print("T0", json.dumps({k: met().get(k) for k in ('nodes','ideTree','monaco','xterm')}, ensure_ascii=False))
# expand modules folder
print("EXPAND", json.dumps(click_text("modules", dbl=False), ensure_ascii=False))
time.sleep(1.8)
rows = listtree()
print("ROWS_AFTER_EXPAND", json.dumps(rows[:40], ensure_ascii=False))

target = None
for lab in rows:
    if lab and lab not in ("modules",) and any(lab.endswith(s) for s in ('.ts', '.tsx', '.py', '.json', '.js')):
        target = lab
        break
print("TARGET", target)
if target:
    print("CLICK", json.dumps(click_text(target, dbl=False), ensure_ascii=False))
    time.sleep(2.5)
    m = met()
    print("AFTER_CLICK", json.dumps({k: m.get(k) for k in ('nodes','monaco','xterm')}, ensure_ascii=False))
    if (m.get('monaco') or 0) == 0:
        print("DBLCLICK", json.dumps(click_text(target, dbl=True), ensure_ascii=False))
        time.sleep(2.5)
        m = met()
        print("AFTER_DBLCLICK", json.dumps({k: m.get(k) for k in ('nodes','monaco','xterm')}, ensure_ascii=False))

disc = drive.ev(r"""(()=>({
  monacoUrls: performance.getEntriesByType('resource').map(e=>e.name).filter(n=>/monaco/i.test(n)).slice(0,20),
  monacoGlobal: typeof window.monaco,
  editorEls: document.querySelectorAll('.monaco-editor').length,
  viewLines: document.querySelectorAll('.monaco-editor .view-lines').length,
}))()""", await_promise=True)
print("DISC", json.dumps(disc, ensure_ascii=False))
