# -*- coding: utf-8 -*-
"""f43 P3 · prebuilt app-log 第二观测源单测（L1，经 test_entry_adapter.py 可执行）。

oracle：start_dev 的 app-log 首屏扫描器必须
  - 只读 spawn 后新增字节（旧 marker 不冒充）；
  - 只接受 strict 首屏门（marker/reason=first-screen-interactive, hasInput=true,
    strict=true, recentLongTaskMs<50）；
  - 识别 renderer-interactive-blocked（快速失败），不把 blocked 当 ready；
  - 过期 timestamp 不冒充本轮 ready。

反事实红先证：把 strict 字段置 false / 用旧 offset 预置 marker → 必须返回 None。
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
import start_dev as sd  # noqa: E402

CASE_RESULT = os.environ.get('TEST_WALL_CASE_RESULT_FILE', 'case_result.json')


def _write_ready(path, strict=True, has_input=True, long_task=0, ts=None):
    payload = {
        'marker': 'first-screen-interactive',
        'reason': 'first-screen-interactive',
        'hasInput': has_input,
        'strict': strict,
        'recentLongTaskMs': long_task,
    }
    line = {
        'timestamp': ts or time.strftime('%Y-%m-%d %H:%M:%S'),
        'message': '[bb-probe] module-top ' + json.dumps(payload),
    }
    with open(path, 'a', encoding='utf-8') as fh:
        fh.write(json.dumps(line) + '\n')


def _write_blocked(path, ts=None):
    payload = {'marker': 'first-screen-interactive', 'reason': 'longtask-blocking',
               'hasInput': False, 'strict': True, 'recentLongTaskMs': 120}
    line = {
        'timestamp': ts or time.strftime('%Y-%m-%d %H:%M:%S'),
        'message': '[bb-probe] renderer-interactive-blocked ' + json.dumps(payload),
    }
    with open(path, 'a', encoding='utf-8') as fh:
        fh.write(json.dumps(line) + '\n')


def main():
    checks = []

    def check(name, ok, detail=''):
        checks.append({'name': name, 'ok': bool(ok), 'detail': str(detail)})

    d = tempfile.mkdtemp(prefix='f43p3obs-')
    log = os.path.join(d, 'app.2099-01-01.log')

    # 预置一条旧 marker；快照后必须忽略（防旧日志冒充）。
    _write_ready(log)
    offsets = sd.snapshot_app_log_offsets([d])
    launch = time.time()
    check('RED old marker before snapshot ignored',
          sd.scan_app_logs_for_first_screen([d], offsets, launch) is None,
          'offsets=%s' % offsets)

    # RED：非 strict 不得判 ready。
    _write_ready(log, strict=False)
    check('RED non-strict ignored',
          sd.scan_app_logs_for_first_screen([d], offsets, launch) is None)

    # RED：无输入不得判 ready。
    _write_ready(log, has_input=False)
    check('RED no-input ignored',
          sd.scan_app_logs_for_first_screen([d], offsets, launch) is None)

    # RED：长任务 >=50ms 不得判 ready。
    _write_ready(log, long_task=120)
    check('RED longtask ignored',
          sd.scan_app_logs_for_first_screen([d], offsets, launch) is None)

    # RED：过期 timestamp 不得判本轮 ready。
    old_ts = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(launch - 3600))
    _write_ready(log, strict=True, ts=old_ts)
    check('RED stale timestamp ignored',
          sd.scan_app_logs_for_first_screen([d], offsets, launch) is None)

    # GREEN：strict 首屏 → ready，且只消费一次（offsets 推进）。
    _write_ready(log)
    ev = sd.scan_app_logs_for_first_screen([d], offsets, launch)
    check('GREEN strict first-screen -> ready',
          bool(ev) and ev.get('kind') == 'ready'
          and (ev.get('payload') or {}).get('strict') is True,
          ev)
    check('GREEN consumed once (no duplicate)',
          sd.scan_app_logs_for_first_screen([d], offsets, launch) is None)

    # blocked 事件识别（不冒充 ready）。
    _write_blocked(log)
    ev2 = sd.scan_app_logs_for_first_screen([d], offsets, launch)
    check('GREEN blocked detected as blocked',
          bool(ev2) and ev2.get('kind') == 'blocked', ev2)

    # 目录解析：APPDATA 兜底含 EurekaAgent / EurekaAgentDev。
    dirs = sd.app_log_dirs({'APPDATA': r'C:\Users\x\AppData\Roaming'})
    check('GREEN app_log_dirs covers EurekaAgent+Dev',
          any(d.endswith(os.path.join('EurekaAgent', 'logs')) for d in dirs)
          and any(d.endswith(os.path.join('EurekaAgentDev', 'logs')) for d in dirs), dirs)

    ok = all(c['ok'] for c in checks)
    result = {'status': 'PASS' if ok else 'FAIL', 'measurement': 'p3_app_log_observation_unit',
              'checks': checks}
    try:
        with open(CASE_RESULT, 'w', encoding='utf-8') as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
