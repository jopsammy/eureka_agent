# -*- coding: utf-8 -*-
import sys, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\longrun_soak\wave4\L-R3")
import drive

def gov():
    return drive.ev(r"""(()=>{
      const q=s=>document.querySelectorAll(s).length;
      const fams=[...document.querySelectorAll('[data-gov-family]')].map(e=>({f:e.getAttribute('data-gov-family'),c:e.getAttribute('data-gov-family-count')}));
      const dock=document.querySelector('[data-gov-dock]');
      return {govDock:!!dock, govOpen:dock?dock.getAttribute('data-gov-open'):null,
        govCount:dock?dock.getAttribute('data-gov-governance-count'):null,
        fams:fams, memberRows:q('[data-gov-member]'),
        emptyFams:q('[data-gov-empty]'), nodes:document.getElementsByTagName('*').length};})()""")

print("OPEN", json.dumps(drive.click_text_contains("治理"), ensure_ascii=False))
time.sleep(1.5)
print("AFTER_OPEN", json.dumps(gov(), ensure_ascii=False))
print("LABELS", json.dumps([x for x in (drive.onclick_texts() or []) if any(k in x for k in ('治理','Geass','Homura','GN-004','成员','关闭'))], ensure_ascii=False))
