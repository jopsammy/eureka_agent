# -*- coding: utf-8 -*-
"""f43 S3：HMR 存活验证（改后保 HMR）。

流程：启动 dev-default → 等首屏可交互（first-screen-interactive）→ 追加/还原一处
授权 cherry 源文件注释触发 Vite HMR → 在 start_dev 日志中确认 hmr update/page reload
→ 精确停本实例。仅改 `AgentNavbar.tsx`（授权文件）立即还原；失败也 finally 还原。
"""
import json
import os
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
START_DEV = os.path.join(ROOT, 'start_dev.py')
TARGET = os.path.join(ROOT, 'cherry-studio-v1.9', 'src', 'renderer', 'src', 'pages', 'agents', 'AgentNavbar.tsx')
LOG = os.path.join(ROOT, 'test_reports', 'start_dev_latest.log')
NO_WINDOW = 0x08000000 if os.name == 'nt' else 0
DEADLINE_S = 170.0


def _read(p):
    try:
        return open(p, 'rb').read()
    except OSError:
        return b''


def _write(p, s):
    with open(p, 'wb') as fh:
        fh.write(s)


def _read_text(p):
    try:
        return open(p, 'r', encoding='utf-8', errors='replace').read()
    except OSError:
        return ''


def _stop(env):
    try:
        subprocess.run([sys.executable, START_DEV, '--stop'], cwd=ROOT, env=env,
                       capture_output=True, text=True, timeout=60, creationflags=NO_WINDOW)
    except Exception:
        pass


def main():
    checks = []
    env = dict(os.environ)
    env['EUREKA_INSTANCE_TAG'] = 'dev-default'
    env['EUREKA_SPECTRUM_OFFSET'] = '0'
    env.pop('EUREKA_ISOLATION', None)
    _stop(env)
    time.sleep(1)

    original = _read(TARGET)
    if not original:
        print('BLOCKED: target missing')
        _emit(checks, 'BLOCKED', 'target_missing')
        return 0

    parent = None
    log_start = len(_read_text(LOG))
    try:
        parent = subprocess.Popen([sys.executable, START_DEV, '--json'], cwd=ROOT, env=env,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                  encoding='utf-8', errors='replace', creationflags=NO_WINDOW)
        try:
            parent.communicate(timeout=150)
        except subprocess.TimeoutExpired:
            parent.kill()
        checks.append({'name': 'start_dev parent returned', 'ok': True, 'detail': 'rc=%s' % parent.returncode})

        # 等首屏可交互
        end = time.time() + 90
        interactive = False
        while time.time() < end:
            if 'first-screen-interactive' in _read_text(LOG)[log_start:]:
                interactive = True
                break
            time.sleep(1)
        checks.append({'name': 'first-screen interactive reached', 'ok': interactive, 'detail': ''})

        # 触发 HMR：追加注释，短暂等待后还原
        marker = ('\n// f43-hmr-probe %d\n' % int(time.time())).encode('utf-8')
        _write(TARGET, original + marker)
        hmr_seen = False
        try:
            end = time.time() + 40
            while time.time() < end:
                tail = _read_text(LOG)[log_start:]
                if ('hmr update' in tail.lower() or 'page reload' in tail.lower()
                        or 'hot updated' in tail.lower()):
                    hmr_seen = True
                    break
                time.sleep(0.5)
        finally:
            _write(TARGET, original)
        checks.append({'name': 'HMR update observed after touch', 'ok': hmr_seen, 'detail': ''})
    finally:
        try:
            if _read(TARGET) != original:
                _write(TARGET, original)
        except OSError:
            pass
        _stop(env)

    all_ok = all(c['ok'] for c in checks)
    _emit(checks, 'PASS' if all_ok else 'FAIL', '')
    return 0 if all_ok else 1


def _emit(checks, status, reason):
    out = {'status': status, 'reason': reason, 'checks': checks}
    path = os.environ.get('TEST_WALL_CASE_RESULT_FILE')
    if path:
        try:
            with open(path, 'w', encoding='utf-8') as fh:
                json.dump(out, fh, ensure_ascii=False, indent=2)
        except OSError:
            pass
    print(json.dumps(out, ensure_ascii=False))
    print('overall:', status)


if __name__ == '__main__':
    sys.exit(main())
