# -*- coding: utf-8 -*-
import sys, json, time
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r'D:\eureka_agent\test_reports\longrun_soak\wave3\L-R2')
import drive

def counts():
    expr = r"""(()=>{
      const cls=[...document.querySelectorAll('*')].map(e=>e.className&&e.className.toString?e.className.toString():'').filter(Boolean);
      const all=cls.join(' ');
      const has=(re)=>(all.match(re)||[]).length;
      const attrs=[...document.querySelectorAll('*')].filter(e=>{for(const a of e.attributes||[]){if(/tree|forest|cluster|agent|govern|blackbox|delegat/i.test(a.name)) return true;}return false;});
      return {nodes:document.getElementsByTagName('*').length,
        monaco:document.querySelectorAll('.monaco-editor').length,
        xterm:document.querySelectorAll('.xterm').length,
        clusterCls:has(/cluster/gi), forestCls:has(/forest/gi), treeCls:has(/tree/gi),
        governCls:has(/govern/gi), blackboxCls:has(/blackbox/gi),
        agentCls:has(/agent/gi),
        attrHit:attrs.slice(0,12).map(e=>({tag:e.tagName,a:[...e.attributes].map(a=>a.name+'='+String(a.value).slice(0,30))})),
        body:document.body?document.body.innerText.slice(0,400):''};
    })()"""
    return drive.ev(expr)

print('BEFORE', json.dumps(counts(), ensure_ascii=False))
print('CLICK_CLUSTER', json.dumps(drive.click_text_contains('集群树'), ensure_ascii=False))
time.sleep(1.2)
print('AFTER_CLUSTER', json.dumps(counts(), ensure_ascii=False)[:2500])
print('CLICK_GOV', json.dumps(drive.click_text_contains('治理'), ensure_ascii=False))
time.sleep(1.2)
print('AFTER_GOV', json.dumps(counts(), ensure_ascii=False)[:2000])
print('CLICK_IDE', json.dumps(drive.click_text_contains('展开 IDE 面板'), ensure_ascii=False))
time.sleep(2.5)
print('AFTER_IDE', json.dumps(counts(), ensure_ascii=False)[:2500])
