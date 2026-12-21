# -*- coding: utf-8 -*-
import sys, json, time
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r'D:\eureka_agent\test_reports\longrun_soak\wave3\L-R2')
import drive

def met():
    return drive.page_metrics() or {}

print('start', json.dumps({k: met().get(k) for k in ('nodes', 'ideTree', 'monaco', 'xterm')}, ensure_ascii=False))

def rows():
    return drive.ev(r"""(()=>[...document.querySelectorAll('[role=treeitem],.monaco-list-row')].map(e=>(e.innerText||'').trim()).filter(Boolean).slice(0,80))()""")

# expand modules folder
r = drive.ev(r"""(()=>{const els=[...document.querySelectorAll('[role=treeitem],.monaco-list-row')];
  for(const e of els){if(((e.innerText||'').trim())==='modules'){e.click();return {ok:true};}}return {ok:false};})()""")
time.sleep(1.5)
print('expand modules', json.dumps(r, ensure_ascii=False))
rs = rows() or []
print('rows after expand (first 40)', json.dumps(rs[:40], ensure_ascii=False))

target = None
for label in rs:
    if any(s in (label or '') for s in ('.ts', '.tsx', '.py', '.json')):
        target = label
        break
print('target', target)
if target:
    r2 = drive.ev(r"""(function(n){const els=[...document.querySelectorAll('[role=treeitem],.monaco-list-row')];
      for(const e of els){if(((e.innerText||'').trim()).includes(n)){
        e.dispatchEvent(new MouseEvent('mousedown',{bubbles:true}));
        e.dispatchEvent(new MouseEvent('mouseup',{bubbles:true}));
        e.dispatchEvent(new MouseEvent('click',{bubbles:true}));
        e.dispatchEvent(new MouseEvent('dblclick',{bubbles:true}));
        return {ok:true,label:(e.innerText||'').trim().slice(0,50)};}}return {ok:false};})(%s)""" % json.dumps(target))
    time.sleep(2.5)
    m = met()
    print('after dblclick', json.dumps({"click": r2, "monaco": m.get('monaco'), "xterm": m.get('xterm'), "nodes": m.get('nodes'), "ideTree": m.get('ideTree')}, ensure_ascii=False))
else:
    print('no file row found')
print('end', json.dumps({k: met().get(k) for k in ('nodes', 'ideTree', 'monaco', 'xterm')}, ensure_ascii=False))
