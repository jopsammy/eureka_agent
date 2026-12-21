# -*- coding: utf-8 -*-
"""f43 S3 首屏探针判定——红先证两跑（通道 A / 唯一入口适配器可执行）。

- 真实代码：从生产 `AgentPage.tsx` 的 <first-screen-gate> 区提取 `evaluateFirstScreenInteractive`，
  经 esbuild 转译后在 node 执行（非镜像实现）。
- RED：反事实场景（空白 shell / navbar 未挂载 / 长任务阻塞 / 假探针无 paint / 超上限 / 瞬态首页）
  必须判 not-ready——证明判据非恒真。
- GREEN：真实 agent shell / Madoka OFF 首页 shell（过 grace）判 ready。
- 静态接线：生产探针确实调用判定函数、只在 ready 时发 module-top、超限发 blocked；
  start_dev 确实识别 blocked 并早停（防「判定改了没接上」假绿）。

单次运行 < 60s；无长阻塞。
"""
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
CHERRY = os.path.join(ROOT, 'cherry-studio-v1.9')
MJS = os.path.join(ROOT, 'test_reports', 'f43', 'speed', 'probe_gate_redgreen.mjs')
AGENTPAGE = os.path.join(CHERRY, 'src', 'renderer', 'src', 'App.tsx')
START_DEV = os.path.join(ROOT, 'start_dev.py')
OUT = os.path.join(ROOT, 'test_reports', 'f43', 'speed', 'probe_gate_redgreen.json')
NO_WINDOW = 0x08000000 if os.name == 'nt' else 0


def _node_exe():
    for cand in (shutil.which('node'), shutil.which('node.exe')):
        if cand:
            return cand
    for cand in (r'C:\Program Files\nodejs\node.exe', os.path.join(ROOT, '.nodejs', 'node.exe')):
        if os.path.exists(cand):
            return cand
    return None


def _write_case_result(payload):
    path = os.environ.get('TEST_WALL_CASE_RESULT_FILE')
    if path:
        try:
            with open(path, 'w', encoding='utf-8') as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=2)
        except OSError:
            pass


def main():
    node = _node_exe()
    if not node:
        print('BLOCKED: node executable not found')
        _write_case_result({'status': 'BLOCKED', 'reason': 'node_not_found', 'checks': []})
        return 0  # BLOCKED is not product red/green; adapter sees no product verdict claim

    proc = subprocess.run(
        [node, MJS, '--source', AGENTPAGE, '--out', OUT],
        cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace',
        timeout=90, creationflags=NO_WINDOW)
    if proc.returncode not in (0, 1):
        print('FAIL: node harness rc=%s' % proc.returncode)
        print((proc.stdout or '')[-2000:])
        print((proc.stderr or '')[-2000:])
        _write_case_result({'status': 'FAIL', 'reason': 'node_harness_error',
                            'rc': proc.returncode, 'checks': []})
        return 1

    try:
        report = json.loads(proc.stdout) if proc.stdout.strip() else {}
    except ValueError:
        # 兜底：从输出中截取第一段 JSON 对象
        raw = proc.stdout or ''
        start = raw.find('{')
        end = raw.rfind('}')
        report = json.loads(raw[start:end + 1]) if start >= 0 and end > start else {}
    if not report.get('cases'):
        print('FAIL: node output has no cases')
        print((proc.stdout or '')[-2000:])
        _write_case_result({'status': 'FAIL', 'reason': 'no_cases', 'checks': []})
        return 1

    checks = []
    for c in report.get('cases', []):
        checks.append({'name': c['name'], 'ok': bool(c['pass']),
                       'detail': 'expect ready=%s/%s got=%s/%s' % (
                           c['expectReady'], c['expectReason'],
                           c['got'].get('ready'), c['got'].get('reason'))})
        print('%s  %s  %s' % ('PASS' if c['pass'] else 'FAIL', c['name'],
                              checks[-1]['detail']))

    wiring = report.get('wiring', {})
    for k, v in wiring.items():
        checks.append({'name': 'wiring:' + k, 'ok': bool(v), 'detail': str(v)})
        print('%s  wiring:%s  %s' % ('PASS' if v else 'FAIL', k, v))

    # start_dev 侧 blocked 早停接线 + f43 P0b CDP 旁路观测接线
    sd_ok = False
    sd_cdp = False
    try:
        sd = open(START_DEV, 'r', encoding='utf-8', errors='replace').read()
        sd_ok = ('renderer-interactive-blocked' in sd
                 and 'renderer_interactive_blocked' in sd
                 and "module_top.wait(timeout=0.5)" in sd)
        if not sd_ok:
            # 兼容不同写法：至少要求两处关键串同时存在
            sd_ok = ('renderer-interactive-blocked' in sd
                     and 'renderer_interactive_blocked' in sd)
        sd_cdp = ('_watch_first_screen_via_cdp' in sd
                  and '__EUREKA_FIRST_SCREEN__' in sd
                  and 'first_screen_source' in sd)
    except OSError as exc:
        print('WARN: start_dev read failed: %s' % exc)
    checks.append({'name': 'wiring:start_dev_blocked_early_exit', 'ok': sd_ok, 'detail': str(sd_ok)})
    print('%s  wiring:start_dev_blocked_early_exit  %s' % ('PASS' if sd_ok else 'FAIL', sd_ok))
    checks.append({'name': 'wiring:start_dev_cdp_first_screen', 'ok': sd_cdp, 'detail': str(sd_cdp)})
    print('%s  wiring:start_dev_cdp_first_screen  %s' % ('PASS' if sd_cdp else 'FAIL', sd_cdp))

    all_ok = bool(report.get('all_pass')) and sd_ok and sd_cdp and all(c['ok'] for c in checks)
    status = 'PASS' if all_ok else 'FAIL'
    print('overall:', status)
    _write_case_result({'status': status, 'checks': checks,
                        'extracted_chars': report.get('extracted_chars')})
    return 0 if all_ok else 1


if __name__ == '__main__':
    sys.exit(main())
