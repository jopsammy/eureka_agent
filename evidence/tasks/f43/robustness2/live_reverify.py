# -*- coding: utf-8 -*-
"""f43 robustness2 端到端复验：还原 stale -> 自动 build -> prebuilt chatbox_ready -> prewarm。

不含 UI 点选；以 bringup/runtime 事件 + 日志为真实证据。
代码级总时限 ~230s；结束用 start_dev --stop 精确清理本实例。
"""
import glob
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PY = sys.executable
MODE = 'degrade' if '--degrade' in sys.argv else 'normal'
START = os.path.join(ROOT, 'start_dev.py')
TAG = 'dev-default'
RUNTIME_DIR = os.path.join(ROOT, 'test_reports', 'instances', TAG, 'runtime')
BRINGUP_DIR = os.path.join(ROOT, 'test_reports', 'instances', TAG, 'bringup')
SRC = os.path.join(ROOT, 'cherry-studio-v1.9', 'src', 'renderer', 'src', 'hooks',
                   'useLocalModelFallback.ts')
LOG = os.path.join(ROOT, 'test_reports', 'start_dev_latest.log')
out_dir = os.path.join(ROOT, 'cherry-studio-v1.9', 'out')
DEADLINE_S = 230


def read_jsonl_newest(dirpath, min_mtime=None):
    if not os.path.isdir(dirpath):
        return []
    files = sorted(glob.glob(os.path.join(dirpath, '*.jsonl')), key=os.path.getmtime)
    if min_mtime is not None:
        files = [f for f in files if os.path.getmtime(f) >= min_mtime]
    if not files:
        return []
    evs = []
    with open(files[-1], 'r', encoding='utf-8', errors='replace') as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                evs.append(json.loads(line))
            except Exception:
                pass
    return evs


def log_tail(n=120):
    try:
        with open(LOG, 'r', encoding='utf-8', errors='replace') as fh:
            return fh.readlines()[-n:]
    except Exception:
        return []


def main():
    result = {'tag': TAG, 'mode': MODE}
    orig_mtime = os.path.getmtime(SRC)
    try:
        # 1) 还原人类报告的 stale 场景：源文件比 out 新
        os.utime(SRC, None)
        result['pre_run'] = {
            'src_mtime': os.path.getmtime(SRC),
            'out_index_mtime': os.path.getmtime(os.path.join(out_dir, 'renderer', 'index.html')),
        }
        result['pre_run']['stale_by_s'] = round(
            result['pre_run']['src_mtime'] - result['pre_run']['out_index_mtime'], 1)

        env = dict(os.environ)
        env.update({
            'PYTHONPATH': os.path.join(ROOT, 'modules'),
            'EUREKA_TARGET': 'chatbox',
            'EUREKA_RENDERER': 'prebuilt',
            'EUREKA_LAZY_RUNTIME': '1',
            'EUREKA_PREWARM': '1',
            'EUREKA_SPECTRUM_OFFSET': '',
            'EUREKA_INSTANCE_TAG': '',
            'EUREKA_SELF_ITERATION': '',
        })
        env.pop('EUREKA_PREBUILT_AUTO_BUILD', None)
        env.pop('EUREKA_PREBUILT_BUILD_CMD', None)
        if MODE == 'degrade':
            # 模拟构建失败：强制 stale 下的自动构建实际执行并失败
            env['EUREKA_PREBUILT_BUILD_CMD'] = (
                '"%s" -c "import sys; sys.exit(3)"' % PY)
        t0 = time.time()
        min_mtime = t0 - 2  # 只认本次 run 新增的事件文件（防旧 jsonl 冒充）

        try:
            proc = subprocess.run(
                [PY, START, '--target', 'chatbox', '--renderer', 'prebuilt'],
                cwd=ROOT, env=env, capture_output=True, text=True,
                encoding='utf-8', errors='replace', timeout=DEADLINE_S)
            result['parent_rc'] = proc.returncode
            result['parent_stdout'] = (proc.stdout or '')[-2000:]
            result['parent_stderr'] = (proc.stderr or '')[-2000:]
        except subprocess.TimeoutExpired as exc:
            result['parent_rc'] = 'timeout'
            result['parent_stdout'] = str(exc.stdout)[-2000:]
        result['parent_elapsed_s'] = round(time.time() - t0, 1)

        # 2) 等待 chatbox_ready / prewarm（bounded）
        ready = False
        prewarm_started = False
        poll_deadline = time.time() + 45
        while time.time() < poll_deadline:
            rt = read_jsonl_newest(RUNTIME_DIR, min_mtime)
            ready = any(e.get('event') == 'chatbox_ready' and e.get('status') == 'ok'
                        for e in rt)
            prewarm_started = any(e.get('event') in ('prewarm_started', 'prewarm_step')
                                  for e in rt)
            if ready and prewarm_started:
                break
            time.sleep(1.0)

        bringup = read_jsonl_newest(BRINGUP_DIR, min_mtime)
        runtime = read_jsonl_newest(RUNTIME_DIR, min_mtime)
        result['bringup_phases'] = [
            {'phase_id': e.get('phase_id'), 'status': e.get('status'),
             'error_code': e.get('error_code'), 'duration_ms': e.get('duration_ms')}
            for e in bringup if e.get('phase_id') != 'run'
        ]
        result['bringup_run_terminal'] = [
            {'status': e.get('status'), 'degraded': e.get('degraded'),
             'degraded_reasons': e.get('degraded_reasons')}
            for e in bringup if e.get('phase_id') == 'run' and e.get('terminal')
        ]
        result['runtime_events'] = [
            {'event': e.get('event'), 'phase_id': e.get('phase_id'),
             'status': e.get('status'), 'detail': (e.get('detail') or '')[:160]}
            for e in runtime
        ]
        result['ready'] = ready
        result['prewarm_seen'] = prewarm_started
        markers = ('prebuilt 自动构建', '自动构建成功', '自动构建失败', '构建失败',
                   '降级 dev', 'chatbox 就绪', 'chatbox_ready', 'prebuilt 检查通过',
                   'prewarm')
        result['log_markers'] = [
            ln.strip() for ln in log_tail()
            if any(k in ln for k in markers)
        ][-40:]

        # 3) 精确停止本实例
        try:
            stop = subprocess.run([PY, START, '--stop'], cwd=ROOT, capture_output=True,
                                  text=True, encoding='utf-8', errors='replace', timeout=120)
            result['stop_rc'] = stop.returncode
        except subprocess.TimeoutExpired:
            result['stop_rc'] = 'timeout'

        build_ok = any(p.get('phase_id') == 'prebuilt_build' and p.get('status') == 'ok'
                       for p in result['bringup_phases'])
        build_fail = any(p.get('phase_id') == 'prebuilt_build' and p.get('status') == 'fail'
                         for p in result['bringup_phases'])
        dev_ok = any(p.get('phase_id') == 'dev_spawn' and p.get('status') == 'ok'
                     for p in result['bringup_phases'])
        no_stale_error = not any(p.get('error_code') == 'prebuilt_stale'
                                 for p in result['bringup_phases'])
        degraded = any(bool(t.get('degraded')) for t in result['bringup_run_terminal']) or any(
            e.get('event') == 'prewarm_degraded' for e in result['runtime_events'])
        result['ASSERT'] = {
            'auto_built': build_ok,
            'build_failed': build_fail,
            'dev_started_ok': dev_ok,
            'no_stale_hard_fail': no_stale_error,
            'chatbox_ready': ready,
            'prewarm_seen': prewarm_started,
            'degraded': degraded,
        }
        if MODE == 'degrade':
            # 降级路径：构建必须失败（不假绿）+ dev 起来 + 首屏可交互；不得 stale 硬炸
            result['ALL_PASS'] = bool(build_fail and dev_ok and ready and no_stale_error)
        else:
            result['ALL_PASS'] = bool(build_ok and no_stale_error and ready)
    finally:
        try:
            os.utime(SRC, (orig_mtime, orig_mtime))
        except Exception:
            pass

    ev_path = os.path.join(HERE, 'live_evidence_%s.json' % MODE)
    with open(ev_path, 'w', encoding='utf-8') as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print(json.dumps({'ALL_PASS': result.get('ALL_PASS'),
                      'ASSERT': result.get('ASSERT'),
                      'pre_run': result.get('pre_run'),
                      'parent_rc': result.get('parent_rc'),
                      'bringup_phases': result.get('bringup_phases'),
                      'log_markers': result.get('log_markers'),
                      'evidence': ev_path}, ensure_ascii=False))
    return 0 if result.get('ALL_PASS') else 1


if __name__ == '__main__':
    sys.exit(main())
