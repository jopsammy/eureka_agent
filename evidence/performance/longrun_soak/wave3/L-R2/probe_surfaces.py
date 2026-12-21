# -*- coding: utf-8 -*-
import sys, json, time
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r'D:\eureka_agent\test_reports\longrun_soak\wave3\L-R2')
import drive

HERE = r'D:\eureka_agent\test_reports\longrun_soak\wave3\L-R2'
out = {}

def met():
    return drive.page_metrics() or {}

# 1) cluster tree + governance
drive.click_text_contains('集群树')
time.sleep(1.2)
out['cluster_open'] = {k: met().get(k) for k in ('nodes', 'cluster', 'clusterOpen', 'clusterNodes', 'clusterDelegates', 'blackbox', 'govern', 'ideTree', 'monaco', 'xterm')}
out['cluster_panel_attrs'] = drive.ev(r"""(()=>{const e=document.querySelector('[data-cluster-panel-root]');if(!e)return null;
  const a={};for(const x of e.attributes){if(/cluster|r9/.test(x.name))a[x.name]=String(x.value).slice(0,40);}return a;})()""")
# governance sub-area labels
out['govern_labels'] = drive.ev(r"""(()=>[...document.querySelectorAll('[data-cluster-panel] *')].map(e=>(e.innerText||'').trim()).filter(t=>/Geass|Homura|GN-004|治理|成员/.test(t)).slice(0,20))()""")

# 2) IDE panel + try open a file to materialize Monaco
t = drive.click_text_contains('展开 IDE 面板')
time.sleep(2.0)
out['ide_open'] = {k: met().get(k) for k in ('nodes', 'ideTree', 'monaco', 'xterm')}
tree = drive.ev(r"""(()=>[...document.querySelectorAll('[role=treeitem],.monaco-list-row')].map(e=>(e.innerText||'').trim()).filter(Boolean).slice(0,40))()""")
out['ide_tree_items'] = tree
monaco_hit = None
if isinstance(tree, list):
    for label in tree[:40]:
        if any(s in (label or '') for s in ('.ts', '.tsx', '.md', '.json', '.js')):
            r = drive.ev(r"""(function(n){const els=[...document.querySelectorAll('[role=treeitem],.monaco-list-row')];
              for(const e of els){if(((e.innerText||'').trim()).includes(n)){e.click();return {ok:true,label:(e.innerText||'').trim().slice(0,40)};}}return {ok:false};})(%s)""" % json.dumps(label))
            time.sleep(2.0)
            m = met()
            monaco_hit = {"label": label, "click": r, "monaco": m.get('monaco'), "xterm": m.get('xterm'), "nodes": m.get('nodes')}
            if m.get('monaco', 0) > 0:
                break
out['monaco_open_attempt'] = monaco_hit
out['final_metrics'] = {k: met().get(k) for k in ('nodes', 'msgLike', 'msgData', 'cluster', 'clusterOpen', 'clusterNodes', 'clusterDelegates', 'blackbox', 'govern', 'ideTree', 'monaco', 'xterm', 'textareas')}

with open(HERE + r'\surfaces.json', 'w', encoding='utf-8') as fh:
    json.dump(out, fh, ensure_ascii=False, indent=2)
print(json.dumps(out, ensure_ascii=False, indent=2)[:4000])
