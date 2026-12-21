# -*- coding: utf-8 -*-
import sys, json
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r'D:\eureka_agent\test_reports\longrun_soak\wave3\L-R2')
import drive, cdp

print('BODY_TEXT:', repr(drive.ev("document.body?document.body.innerText:''")))
print('HASH', drive.ev("location.hash"))
els = drive.ev(r"""(()=>{
  const out=[];
  for(const el of document.querySelectorAll('button,a,[role=button],[role=tab],[role=link],[data-testid]')){
    const r=el.getBoundingClientRect();
    if(r.width<2||r.height<2) continue;
    out.push({tag:el.tagName, t:(el.innerText||el.getAttribute('aria-label')||el.getAttribute('data-testid')||'').trim().slice(0,40),
      x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)});
  }
  return out.slice(0,80);
})()""")
print('ELS', json.dumps(els, ensure_ascii=False, indent=0)[:4000])
tas = drive.ev(r"""(()=>{return [...document.querySelectorAll('textarea,input')].map(e=>{const r=e.getBoundingClientRect();return {tag:e.tagName,ph:e.placeholder||'',x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height),vis:r.width>0};});})()""")
print('INPUTS', json.dumps(tas, ensure_ascii=False))
print('METRICS', json.dumps(drive.page_metrics(), ensure_ascii=False)[:600])
