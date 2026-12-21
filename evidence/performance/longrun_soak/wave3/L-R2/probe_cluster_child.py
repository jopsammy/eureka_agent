# -*- coding: utf-8 -*-
import sys, json, time
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r'D:\eureka_agent\test_reports\longrun_soak\wave3\L-R2')
import drive

print('hash', drive.ev('location.hash'))
print('click', json.dumps(drive.click_text_contains('集群树'), ensure_ascii=False))
time.sleep(1.2)
attrs = drive.ev(r"""(()=>{const e=document.querySelector('[data-cluster-panel-root]');if(!e)return null;
  const a={};for(const x of e.attributes){if(/cluster|r9/.test(x.name))a[x.name]=String(x.value).slice(0,50);}
  const g={};for(const n of ['Geass','Homura','GN-004'])g[n]=([...document.querySelectorAll('[data-cluster-panel] *')].filter(x=>(x.innerText||'').includes(n)).length);
  return {attrs:a, govern:g, nodes:e.getAttribute('data-cluster-node-count'), delegates:e.getAttribute('data-cluster-delegates')};})()""")
print('CLUSTER', json.dumps(attrs, ensure_ascii=False, indent=2))
print('BODY', (drive.body_text() or '')[:600])
