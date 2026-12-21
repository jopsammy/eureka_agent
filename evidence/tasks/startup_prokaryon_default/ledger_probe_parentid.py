# -*- coding: utf-8 -*-
"""dev-58 ledger 探针：经桥 POST 一条无害 GN-004，验证账本仍写 dev-58（全局账本不变）。

- 提交：`POST http://127.0.0.1:8770/api/governance/submit`，session_id=ses_e18fd0690ffeS4ELh6us3M0Qsk
  （retry1 同源 eureka 会话），submission_id=startup-prokaryon-default-20261117-retry2。
- 判据：dev-58 `test_reports/instances/dev-58/submission_events.jsonl` 新增该 id（accepted 起）；
  `modules/模块3_控制面闸门/data/submission_events.jsonl` mtime/size 不变。
- 时间墙：step 30 / case 120 / whole 300 / stall 10（代码级：内置 deadline+stall）。
"""
from __future__ import annotations

import datetime
import io
import json
import os
import sys
import time
import urllib.request

ROOT = r'D:\eureka_agent'
OUT_DIR = os.environ.get('LEDGER_PROBE_OUT') or os.path.join(
    ROOT, 'test_reports', 'startup_prokaryon_default', '20261117_1012', 'ledger_probe')
os.makedirs(OUT_DIR, exist_ok=True)
OUT_JSON = os.path.join(OUT_DIR, 'ledger_probe.json')

DEV_LEDGER = os.path.join(ROOT, 'test_reports', 'instances', 'dev-58', 'submission_events.jsonl')
GLOBAL_LEDGER = os.path.join(ROOT, 'modules', '模块3_控制面闸门', 'data', 'submission_events.jsonl')
SUBMISSION_ID = os.environ.get('LEDGER_PROBE_ID') or 'startup-prokaryon-default-20261117-retry2'
SESSION_ID = 'ses_e18fd0690ffeS4ELh6us3M0Qsk'

EV = {'startedAt': datetime.datetime.now().astimezone().isoformat()}


def stat(path):
    try:
        st = os.stat(path)
        return {'mtime_ns': st.st_mtime_ns, 'size': st.st_size}
    except OSError:
        return {'mtime_ns': None, 'size': None}


def ids(path):
    out = []
    try:
        with io.open(path, 'r', encoding='utf-8', errors='replace') as f:
            for line in f:
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                if o.get('submission_id') == SUBMISSION_ID:
                    out.append(o.get('event_type'))
    except OSError:
        pass
    return out


EV['pre'] = {'global': stat(GLOBAL_LEDGER), 'dev58_size': stat(DEV_LEDGER)['size'],
             'dev58_events_for_id': ids(DEV_LEDGER)}

body = {
    'session_id': SESSION_ID,
    'submission_type': 'GN-004',
    'submission_id': SUBMISSION_ID,
    'initiator': 'startup-prokaryon-default-leaf',
    'target': 'test_reports/startup_prokaryon_default/20261117_091113/',
    'what': (
        'dev-58 共享桥 supervisor 自动重起后的 ledger 归属探针 + parentID 兼容修复核验：'
        '本次为无害 GN-004（仅验证账本写入落点与提交通路），沿用 retry1 的 target 与证据，'
        '并追加本轮 parentID 修复证据。'
    ),
    'why': (
        '需确认重起后桥进程所用 env 仍把 submission_events 写入 dev-58 实例账本'
        '（EUREKA_SUBMISSION_LEDGER_PATH），而非污染全局 modules/模块3 账本；'
        '同时为 prokaryon parentID 兼容修复留下可复核的治理提交记录。'
    ),
    'excluded_alternatives': [
        '直接写 dev-58 submission_events.jsonl 伪造记录（绕过治理层）',
        '改用全局账本路径验证（无法证明 dev-58 env 生效）',
        '等待 retry1 自然重放（已被重起标记 execution_failed）',
    ],
    'evidence_refs': [
        'test_reports/startup_prokaryon_default/20261117_091113/setup/setup.json',
        'test_reports/startup_prokaryon_default/20261117_091113/probe/result.json',
        'test_reports/startup_prokaryon_default/20261117_091113/probe/healthz.json',
        'test_reports/startup_prokaryon_default/20261117_091113/probe/runtime_ports_snapshot.json',
        'test_reports/startup_prokaryon_default/20261117_091113/probe/bridge_target_evidence.json',
        'test_reports/startup_prokaryon_default/20261117_091113/probe/cleanup.json',
        'test_reports/startup_prokaryon_default/20261117_091600/dev58_persist/result.json',
        'test_reports/startup_prokaryon_default/20261117_091600/dev58_persist/remaining_processes.json',
        'test_reports/startup_prokaryon_default/20261117_100854/dev58_restart_eureka/ui_before.json',
        'test_reports/startup_prokaryon_default/20261117_100854/dev58_restart_eureka/ui_after.json',
        'test_reports/startup_prokaryon_default/20261117_100854/dev58_restart_eureka/step1_result.json',
        'test_reports/startup_prokaryon_default/20261117_1012/parentid_fix/red/01_python/red_first.json',
        'test_reports/startup_prokaryon_default/20261117_1012/parentid_fix/green/01_python/red_first.json',
        'test_reports/startup_prokaryon_default/20261117_1012/parentid_fix/regression/01_python/selfcheck.json',
        'modules/模块0_核适配层/test_u0_spawn_parentid_compat.py',
        '.trae/documents/20261117_模块0_start_dev默认新核与旧核参数.md',
    ],
    'wait': False,
}

req = urllib.request.Request('http://127.0.0.1:8770/api/governance/submit',
                             data=json.dumps(body, ensure_ascii=False).encode('utf-8'),
                             headers={'Content-Type': 'application/json'}, method='POST')
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        EV['submit'] = {'status': int(r.status), 'body': r.read(4000).decode('utf-8', 'replace')}
except Exception as exc:
    EV['submit'] = {'error': '%s: %s' % (type(exc).__name__, exc)}

# 有界等待 dev-58 账本出现该 id（stall 10s / deadline 45s）
deadline = time.monotonic() + 45.0
stall = 10.0
last = time.monotonic()
seen = []
while time.monotonic() < deadline:
    seen = ids(DEV_LEDGER)
    if seen:
        break
    if time.monotonic() - last > stall:
        break
    time.sleep(0.5)

EV['dev58_events_for_id'] = seen
EV['post'] = {'global': stat(GLOBAL_LEDGER), 'dev58_size': stat(DEV_LEDGER)['size']}
EV['global_unchanged'] = (EV['post']['global'] == EV['pre']['global'])
EV['dev58_has_id'] = bool(seen)
EV['ok'] = bool(seen) and EV['global_unchanged']
EV['verdict'] = 'PASS' if EV['ok'] else ('BLOCKED' if not seen else 'FAIL')
EV['finishedAt'] = datetime.datetime.now().astimezone().isoformat()

with io.open(OUT_JSON, 'w', encoding='utf-8') as f:
    json.dump(EV, f, ensure_ascii=False, indent=2)
print(json.dumps({'ok': EV['ok'], 'verdict': EV['verdict'], 'events': seen,
                  'global_unchanged': EV['global_unchanged'],
                  'pre_global': EV['pre']['global'], 'post_global': EV['post']['global']},
                 ensure_ascii=False))
sys.exit(0 if EV['ok'] else 1)
