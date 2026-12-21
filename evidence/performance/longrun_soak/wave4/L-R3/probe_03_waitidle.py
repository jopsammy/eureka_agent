# -*- coding: utf-8 -*-
import sys, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\longrun_soak\wave4\L-R3")
import drive

STATE = r"""(()=>{const sw=document.querySelector('[data-madoka-switch]');
  const b=document.body?document.body.innerText:'';
  return {madoka:sw?sw.getAttribute('data-madoka-state'):null,
          phase:sw?sw.getAttribute('data-madoka-phase'):null,
          hash:location.hash, ready:document.readyState,
          nodes:document.getElementsByTagName('*').length,
          skip: b.includes('跳过 SKIP'), tail:b.slice(-160)};})()"""
for i in range(30):
    s = drive.ev(STATE) or {}
    print(i, json.dumps({k:s.get(k) for k in ('madoka','phase','nodes','skip','hash')}, ensure_ascii=False))
    if s.get("phase") in ("idle", None) and not s.get("skip"):
        break
    time.sleep(2)
print("LABELS", json.dumps(drive.onclick_texts(), ensure_ascii=False))
print("BODYTAIL", json.dumps((drive.body_text() or "")[-500:], ensure_ascii=False))
