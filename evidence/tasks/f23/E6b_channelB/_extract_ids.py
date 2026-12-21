# -*- coding: utf-8 -*-
import io, sys, json, re, os, hashlib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
def task_ids_of(path):
    msgs = json.load(open(path, encoding='utf-8'))
    ids = []
    for m in msgs:
        for pt in m.get('parts', []):
            if pt.get('type') == 'tool':
                st = pt.get('state') or {}
                out = st.get('output')
                if isinstance(out, str):
                    ids += re.findall(r'<task id="(ses_[A-Za-z0-9]+)"', out)
                else:
                    ids += re.findall(r'<task id="(ses_[A-Za-z0-9]+)"', json.dumps(out, ensure_ascii=False))
    return ids

for case in ['genlayer', 's0align', 'mergetsl']:
    p = rf'D:\eureka_agent\test_reports\f23\E6b_channelB\{case}_messages.json'
    print(case, 'subagent task_ids:', task_ids_of(p))
p = r'D:\eureka_agent\test_reports\f23\E6b_channelB\genlayer_messages_run1_overrun.json'
if os.path.exists(p):
    print('genlayer_run1 subagent task_ids:', task_ids_of(p))
print()
snap = r'D:\eureka_agent\test_reports\f23\snapshots\E6b_pre'
root = r'D:\eureka_agent'
man = open(os.path.join(snap, 'MANIFEST.md'), encoding='utf-8').read()
for line in man.splitlines():
    m = re.match(r'- (.+?) \| sha256=([0-9a-f]+)', line)
    if not m:
        continue
    f, h = m.group(1), m.group(2)
    cur = os.path.join(root, f)
    h2 = hashlib.sha256(open(cur, 'rb').read()).hexdigest()
    print(('CHANGED' if h2 != h else 'SAME   '), f)
