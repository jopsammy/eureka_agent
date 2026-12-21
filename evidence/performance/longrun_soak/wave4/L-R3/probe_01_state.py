# -*- coding: utf-8 -*-
import sys, json
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\longrun_soak\wave4\L-R3")
import drive

STATE = r"""(()=>{const sw=document.querySelector('[data-madoka-switch]');
  return {madoka:sw?sw.getAttribute('data-madoka-state'):null,
          phase:sw?sw.getAttribute('data-madoka-phase'):null,
          hash:location.hash, ready:document.readyState,
          nodes:document.getElementsByTagName('*').length};})()"""
print("STATE", json.dumps(drive.ev(STATE), ensure_ascii=False))
print("LABELS", json.dumps(drive.onclick_texts(), ensure_ascii=False))
body = drive.body_text() or ""
print("BODYTAIL", json.dumps(body[-400:], ensure_ascii=False))
