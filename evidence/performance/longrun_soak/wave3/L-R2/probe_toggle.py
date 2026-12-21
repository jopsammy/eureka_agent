# -*- coding: utf-8 -*-
import sys, json, time
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r'D:\eureka_agent\test_reports\longrun_soak\wave3\L-R2')
import soak, drive, cdp

ctx = {"start": time.monotonic(), "log_lines": []}
ok = soak.ensure_eureka(ctx)
s = soak.state() or {}
print('ENSURE', ok, json.dumps({k: s.get(k) for k in ('madoka', 'phase', 'nodes', 'bodyLen', 'addBtn', 'hash')}, ensure_ascii=False))
print('LABELS', json.dumps((drive.onclick_texts() or [])[:60], ensure_ascii=False))
print('ROWS', json.dumps(drive.session_rows(), ensure_ascii=False)[:1000])
print('LOG', json.dumps(ctx['log_lines'], ensure_ascii=False))
