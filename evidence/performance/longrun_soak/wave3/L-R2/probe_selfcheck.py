# -*- coding: utf-8 -*-
import sys, json
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r'D:\eureka_agent\test_reports\longrun_soak\wave3\L-R2')
import cdp, drive

t = cdp.page_target(port=9675, match='5515')
print('TARGET', json.dumps({k: t.get(k) for k in ('url', 'title', 'type')}, ensure_ascii=False))
print('METRICS', json.dumps(drive.page_metrics(), ensure_ascii=False)[:1000])
sw = drive.ev("(()=>{const s=document.querySelector('[data-madoka-switch]');return {has:!!s,state:s&&s.getAttribute('data-madoka-state'),textarea:document.querySelectorAll('textarea').length,send:!!document.querySelector('.icon-ic_send')};})()")
print('STATE_SWITCH', json.dumps(sw, ensure_ascii=False))
print('LABELS', json.dumps((drive.onclick_texts() or [])[:60], ensure_ascii=False))
print('ROWS', json.dumps(drive.session_rows(), ensure_ascii=False)[:1000])
