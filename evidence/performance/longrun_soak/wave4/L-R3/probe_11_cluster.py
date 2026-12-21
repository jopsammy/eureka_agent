# -*- coding: utf-8 -*-
import sys, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\longrun_soak\wave4\L-R3")
import drive

def met():
    return drive.page_metrics() or {}

def dump():
    return drive.ev(r"""(()=>{
      const q=s=>document.querySelectorAll(s).length;
      const fams=[...document.querySelectorAll('[data-gov-family]')].map(e=>({f:e.getAttribute('data-gov-family'),c:e.getAttribute('data-gov-family-count')}));
      const members=[...document.querySelectorAll('[data-gov-member]')].map(e=>({id:e.getAttribute('data-gov-member'),st:e.getAttribute('data-state'),fam:e.getAttribute('data-gov-family-of-member')}));
      const dock=document.querySelector('[data-gov-dock]');
      return {clusterPanel:q('[data-cluster-panel],[data-cluster-tree-panel],[data-cluster-panel-root]'),
        clusterRoot:q('[data-cluster-panel-root]'),
        clusterNodeCount:(()=>{const e=document.querySelector('[data-cluster-panel-root]');return e?e.getAttribute('data-cluster-node-count'):null;})(),
        blackbox:q('[data-blackbox]'),
        govDock:!!dock, govOpen:dock?dock.getAttribute('data-gov-open'):null,
        govMainTotal:dock?dock.getAttribute('data-gov-main-total'):null,
        govCount:dock?dock.getAttribute('data-gov-governance-count'):null,
        fams:fams, members:members,
        nodes:document.getElementsByTagName('*').length};
    })()""")

print("PRE", json.dumps(met() and {k: met().get(k) for k in ('nodes','cluster','blackbox')}, ensure_ascii=False))
r = drive.click_text_contains("集群树")
print("CLICK_CLUSTER", json.dumps(r, ensure_ascii=False))
time.sleep(2.0)
print("AFTER", json.dumps(dump(), ensure_ascii=False))
print("LABELS", json.dumps(drive.onclick_texts(), ensure_ascii=False))
