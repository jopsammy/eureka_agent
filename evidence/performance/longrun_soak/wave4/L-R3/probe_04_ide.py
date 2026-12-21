# -*- coding: utf-8 -*-
import sys, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\longrun_soak\wave4\L-R3")
import drive

def met():
    return drive.page_metrics() or {}

print("BEFORE", json.dumps({k: met().get(k) for k in ('nodes','ideTree','monaco','xterm','cluster','blackbox')}, ensure_ascii=False))
r = drive.click_text_contains("展开 IDE 面板")
print("CLICK_IDE", json.dumps(r, ensure_ascii=False))
time.sleep(2.5)
m = met()
print("AFTER_OPEN", json.dumps({k: m.get(k) for k in ('nodes','ideTree','monaco','xterm')}, ensure_ascii=False))

tree = drive.ev(r"""(()=>[...document.querySelectorAll('[role=treeitem],.monaco-list-row')].map(e=>(e.innerText||'').trim()).filter(Boolean).slice(0,80))()""")
print("TREE", json.dumps(tree, ensure_ascii=False))

# discover monaco module resource urls + global
disc = drive.ev(r"""(()=>({
  urls: performance.getEntriesByType('resource').map(e=>e.name).filter(n=>/monaco/i.test(n)).slice(0,20),
  monacoGlobal: typeof window.monaco,
  editorEls: document.querySelectorAll('.monaco-editor').length,
}))()""", await_promise=True)
print("DISC", json.dumps(disc, ensure_ascii=False))
