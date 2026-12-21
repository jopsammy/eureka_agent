# -*- coding: utf-8 -*-
import sys, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\longrun_soak\wave4\L-R3")
import drive, ui

def snap():
    m = ui.metrics()
    return {k: m.get(k) for k in ('nodes','cluster','govDock','govOpen','govFams','govMembers','govEmpty','xterm','monaco')}

ui.ensure_eureka()
print("BEFORE_TURN", json.dumps(snap(), ensure_ascii=False))
# send a stub turn
base = (ui.stub_stats() or {}).get("requests", 0)
marker = "govprobe uid=lr3gov turn 1"
drive.set_input("eureka soak %s please acknowledge" % marker)
time.sleep(0.3)
print("SEND", json.dumps(drive.click_send(), ensure_ascii=False))
acked = False
for _ in range(20):
    time.sleep(0.5)
    b = drive.body_text() or ""
    if "SOAK-ACK" in b:
        acked = True; break
print("ACKED", acked, "stub_req", (ui.stub_stats() or {}).get("requests"), "base", base)
print("AFTER_TURN", json.dumps(snap(), ensure_ascii=False))
print("BODYTAIL", json.dumps((drive.body_text() or '')[-200:], ensure_ascii=False))

# open cluster then dock chip
ui.open_cluster(); time.sleep(1.2)
chip = ui.ev(r"""(()=>{const e=document.querySelector('[data-gov-dock-toggle="true"]');if(!e)return {found:false};const r=e.getBoundingClientRect();return {found:true,rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],txt:(e.innerText||'').trim()};})()""")
print("CHIP", json.dumps(chip, ensure_ascii=False))
if chip.get("found"):
    ui.ev("(()=>{const e=document.querySelector('[data-gov-dock-toggle=\"true\"]');if(e)e.click();return true;})()")
    time.sleep(1.0)
    print("DOCK_OPEN", json.dumps(snap(), ensure_ascii=False))
