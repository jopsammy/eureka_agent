# -*- coding: utf-8 -*-
import sys, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\longrun_soak\wave4\L-R3")
import drive, ui

def snap():
    m = ui.metrics()
    return {k: m.get(k) for k in ('nodes','cluster','govDock','govOpen','govFams','govEmpty','ideTree','monaco')}

ui.ensure_eureka()
ui.open_ide(); time.sleep(1.6)
ui.open_cluster(); time.sleep(1.0)
print("IDE+CLUSTER", json.dumps(snap(), ensure_ascii=False))
# toggle whichever gov toggle exists; also try clicking text 治理 0
for attempt in range(2):
    ui.ev(r"""(()=>{const e=document.querySelector('[data-gov-dock-toggle="true"]');if(e){e.click();return true;}return false;})()""")
    time.sleep(0.8)
    print("TOGGLE%d" % attempt, json.dumps(snap(), ensure_ascii=False))
# list any element with data-gov-dock-wrap
wraps = ui.ev(r"""(()=>[...document.querySelectorAll('[data-gov-dock-wrap],[data-gov-dock]')].map(e=>({tag:e.tagName,attrs:[...e.attributes].map(a=>a.name+'='+a.value).filter(x=>/gov/.test(x))})))()""")
print("GOVWRAPS", json.dumps(wraps, ensure_ascii=False))
