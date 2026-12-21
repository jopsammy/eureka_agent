# -*- coding: utf-8 -*-
import sys, json
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\longrun_soak\wave4\L-R3")
import drive

r = drive.ev(r"""(()=>{
  const all = performance.getEntriesByType('resource').map(e=>e.name);
  return {
    count: all.length,
    scripts: all.filter(n=>/\.js(\?|$)/.test(n)).slice(-40),
    editorish: all.filter(n=>/editor|deps|chunk/i.test(n)).slice(-40),
    scriptsDom: [...document.scripts].map(s=>s.src).filter(Boolean).slice(-20),
  };
})()""", await_promise=True, timeout=15.0)
print(json.dumps(r, ensure_ascii=False, indent=1))
