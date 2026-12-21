# -*- coding: utf-8 -*-
import sys, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\longrun_soak\wave4\L-R3")
import cdp, drive

STATE = r"""(()=>{const sw=document.querySelector('[data-madoka-switch]');
  return {madoka:sw?sw.getAttribute('data-madoka-state'):null,
          phase:sw?sw.getAttribute('data-madoka-phase'):null,
          hash:location.hash, ready:document.readyState,
          nodes:document.getElementsByTagName('*').length};})()"""

def st():
    return drive.ev(STATE) or {}

def ensure_eureka():
    s = st()
    if s.get("madoka") == "eureka":
        return True
    pos = drive.ev(r"""(()=>{const sw=document.querySelector('[data-madoka-switch]');if(!sw)return null;
      const t=sw.querySelector('[role=switch]')||sw;const r=t.getBoundingClientRect();
      return {x:Math.round(r.x+r.width/2),y:Math.round(r.y+r.height/2)};})()""")
    print("SWITCH_POS", json.dumps(pos, ensure_ascii=False))
    if not pos or "x" not in pos:
        return False
    for _ in range(3):
        cdp.call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": pos["x"], "y": pos["y"], "button": "left", "clickCount": 1})
        cdp.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": pos["x"], "y": pos["y"], "button": "left", "clickCount": 1})
        time.sleep(1.5)
        if st().get("madoka") == "eureka":
            return True
    return st().get("madoka") == "eureka"

print("BEFORE", json.dumps(st(), ensure_ascii=False))
ok = ensure_eureka()
time.sleep(2.0)
print("AFTER", json.dumps(st(), ensure_ascii=False), "ok=", ok)
print("LABELS", json.dumps(drive.onclick_texts(), ensure_ascii=False))
