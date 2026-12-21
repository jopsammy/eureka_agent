# -*- coding: utf-8 -*-
import sys, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\longrun_soak\wave4\L-R3")
import drive, ui

def snap():
    m = ui.metrics()
    return {k: m.get(k) for k in ('nodes','cluster','govDock','govOpen','govFams','govMembers','govEmpty')}

print("START", json.dumps(ui.state(), ensure_ascii=False), json.dumps(snap(), ensure_ascii=False))
ui.ensure_eureka()
# add/select a session
r = drive.ev(r"""(()=>{const b=[...document.querySelectorAll('button,a,[role=button]')].find(x=>/添加会话|新建|New Chat/.test(x.innerText||''));if(!b)return {ok:false};b.click();return {ok:true,t:(b.innerText||'').trim().slice(0,20)};})()""")
print("ADD_SESSION", json.dumps(r, ensure_ascii=False))
time.sleep(2.5)
print("AFTER_ADD", json.dumps(snap(), ensure_ascii=False))
ui.open_cluster()
time.sleep(1.5)
print("AFTER_CLUSTER", json.dumps(snap(), ensure_ascii=False))

# find the dock toggle chip
chip = ui.ev(r"""(()=>{const e=document.querySelector('[data-gov-dock-toggle="true"]');if(!e)return {found:false};const r=e.getBoundingClientRect();return {found:true,rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],txt:(e.innerText||'').trim()};})()""")
print("CHIP", json.dumps(chip, ensure_ascii=False))
if chip and chip.get("found"):
    ui.ev(r"""(()=>{const e=document.querySelector('[data-gov-dock-toggle="true"]');if(e)e.click();return true;})()""")
    time.sleep(0.8)
    print("AFTER_TOGGLE_ON", json.dumps(snap(), ensure_ascii=False))
    ui.ev(r"""(()=>{const e=document.querySelector('[data-gov-dock-toggle="true"]');if(e)e.click();return true;})()""")
    time.sleep(0.8)
    print("AFTER_TOGGLE_OFF", json.dumps(snap(), ensure_ascii=False))
