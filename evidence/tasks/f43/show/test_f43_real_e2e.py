# -*- coding: utf-8 -*-
"""f43 真实 E2E：等价双击 bat（先起启动演出窗口，再起 start_dev）——脏现场。

起点（真实脏现场）：
  - api 23333 被外部 Cherry（历史 pid 22768；S5 干净窗口用 dummy 等价占用）占用；
  - 核 23336、桥 8770 在跑（共享，复用不杀）；
  - state=dev-default status=failed/stopped 且带陈旧 pid。

判据（逐环机判）：
  E1 启动成功（run terminal ok；state ready/degraded）；
  E2 api 外占非 fatal，实际口顺延（!=23333）；
  E3 事件 seq 连续、run_id 恒定；真实阶段按序到达（preflight..renderer_interactive）；
  E4 renderer_interactive ok 早于 run terminal；UI 在 terminal 后自动关闭；
  E5 UI 显示阶段 == 事件阶段（observation.displayed_phases）；
  E6 外部/dummy/共享核桥全程存活，不误杀；
  E7 记录各阶段 elapsed_ms（首批真实启动计时）。

外部存活面：DEFAULT_EXTERNAL_PIDS 中启动时仍存活者 + env `F43_E2E_EXTERNAL_PIDS`
（逗号分隔 pid）+ 可选 `F43_E2E_DUMMY_23333=1`（自起 dummy 监听 23333 等价外部占用）。

只清本实例 dev（`start_dev.py --stop`）与自起的 UI / dummy 进程；不杀核/桥/外部 Cherry。
"""
import json
import os
import socket
import subprocess
import sys
import threading
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
START_DEV = os.path.join(ROOT, 'start_dev.py')
UI_RUN = os.path.join(ROOT, 'modules', '模块0_核适配层', 'startup_ui', 'run.py')
STATE = os.path.join(ROOT, 'test_reports', 'instances', 'dev-default', 'start_dev_state.json')

DEADLINE_S = 240.0
# 历史口径外部 pid（W2 现场：外部 Cherry 22768 / 核 25248 / 桥 26840 / HSG 4224）。
# S5 干净窗口里 22768/4224 可能本就不在 → 用 DEFAULT 中「启动时仍存活」者 + env 追加 + dummy。
DEFAULT_EXTERNAL_PIDS = (22768, 25248, 26840, 4224)
REQUIRED_PHASES = ('boot', 'config_seed', 'preflight', 'disk_gate', 'kernel', 'bridge',
                   'dev_spawn', 'vite', 'api', 'runtime_ports', 'hsg', 'ports_ready',
                   'renderer_interactive')
NO_WINDOW = 0x08000000 if os.name == 'nt' else 0

checks = []
_progress = os.environ.get('TEST_WALL_PROGRESS_FILE')


def rec(name, ok, detail=''):
    checks.append({'name': name, 'ok': bool(ok), 'detail': str(detail)})
    heartbeat(name)


def heartbeat(tag=''):
    if not _progress:
        return
    try:
        with open(_progress, 'a', encoding='utf-8') as fh:
            fh.write('%s %s %s\n' % (time.strftime('%H:%M:%S'), tag, int(time.time())))
    except OSError:
        pass


def _kill_self():
    try:
        with open(os.environ.get('TEST_WALL_CASE_RESULT_FILE', 'case_result.json'),
                  'w', encoding='utf-8') as fh:
            json.dump({'status': 'FAIL', 'reason': 'time_wall_%ss' % DEADLINE_S,
                       'checks': checks}, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass
    os._exit(2)


def watchdog():
    t = threading.Timer(DEADLINE_S, _kill_self)
    t.daemon = True
    t.start()
    return t


def _pid_alive(pid):
    try:
        import psutil
        return bool(psutil.pid_exists(int(pid)))
    except Exception:
        return False


def _kill_external_ui(proc):
    if proc is None or proc.poll() is not None:
        return
    try:
        proc.terminate()
        proc.wait(timeout=5)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def _start_dummy_23333():
    """占住 23333（等价外部 Cherry 占用），用于验证 api 顺延 + 占用方不被误杀。"""
    code = (
        "import socket,time\n"
        "s=socket.socket()\n"
        "s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)\n"
        "s.bind(('127.0.0.1',23333))\n"
        "s.listen(16)\n"
        "time.sleep(1200)\n"
    )
    return subprocess.Popen([sys.executable, '-c', code], cwd=ROOT,
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)


def _read_json(path):
    try:
        with open(path, 'r', encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def _read_events(path):
    rows = []
    try:
        with open(path, 'r', encoding='utf-8') as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    continue
    except OSError:
        pass
    return rows


def _events_path(bringup_dir):
    cur = _read_json(os.path.join(bringup_dir, 'current.json'))
    p = cur.get('events')
    if not p:
        return None
    return p.replace('/', os.sep)


def _wait_terminal(bringup_dir, timeout_s):
    end = time.time() + timeout_s
    last = None
    while time.time() < end:
        ev_path = _events_path(bringup_dir)
        if ev_path and os.path.exists(ev_path):
            rows = _read_events(ev_path)
            last = rows[-1] if rows else None
            for ev in rows:
                if ev.get('phase_id') == 'run' and ev.get('terminal'):
                    return rows, ev_path
            heartbeat('wait_terminal seq=%s' % (last.get('seq') if last else '-'))
        else:
            heartbeat('wait_current')
        time.sleep(1.0)
    ev_path = _events_path(bringup_dir)
    return (_read_events(ev_path) if ev_path else []), ev_path


def _phase_terminal(events, phase_id, statuses=('ok', 'fail', 'skip')):
    for ev in events:
        if ev.get('phase_id') == phase_id and ev.get('status') in statuses:
            return ev
    return None


def _phase_elapsed(events):
    out = {}
    started = {}
    for ev in events:
        pid = ev.get('phase_id')
        st = ev.get('status')
        if st == 'started':
            started[pid] = ev.get('elapsed_ms')
        elif st in ('ok', 'fail', 'skip'):
            s = started.get(pid)
            t = ev.get('elapsed_ms')
            if isinstance(t, int):
                out[pid] = (t - s) if isinstance(s, int) else None
    return out


def _self_pids_from_state():
    st = _read_json(STATE)
    pids = set()
    for k in ('pid',):
        v = st.get(k)
        if isinstance(v, int):
            pids.add(v)
    dev = st.get('dev') or {}
    if isinstance(dev.get('pid'), int):
        pids.add(dev['pid'])
    return pids


def main():
    watchdog()
    ts = time.strftime('%Y%m%d_%H%M%S')
    case_dir = os.path.dirname(os.environ.get('TEST_WALL_CASE_RESULT_FILE', '')) or \
        os.path.join(ROOT, 'test_reports', 'f43', 'show', '_runs', 'e2e_' + ts)
    bringup_dir = os.path.join(case_dir, 'bringup')
    os.makedirs(bringup_dir, exist_ok=True)

    env = dict(os.environ)
    for key in ('EUREKA_SPECTRUM_OFFSET', 'EUREKA_INSTANCE_TAG', 'EUREKA_BRINGUP_EVENTS'):
        env.pop(key, None)
    env['EUREKA_BRINGUP_DIR'] = bringup_dir
    env['EUREKA_INSTANCE_TAG'] = 'dev-default'

    # 外部存活面：默认中启动时仍存活者 + env 追加；可选起 dummy 占 23333（等价外部 Cherry 占用）。
    dummy = None
    external_pids = [p for p in DEFAULT_EXTERNAL_PIDS if _pid_alive(p)]
    for token in (os.environ.get('F43_E2E_EXTERNAL_PIDS') or '').split(','):
        token = token.strip()
        if token.isdigit() and _pid_alive(int(token)):
            external_pids.append(int(token))
    if os.environ.get('F43_E2E_DUMMY_23333') == '1':
        try:
            dummy = _start_dummy_23333()
            external_pids.append(dummy.pid)
        except Exception as exc:
            rec('E0 dummy 23333 launched', False, '%s: %s' % (type(exc).__name__, exc))
    external_pids = sorted(set(external_pids))

    pre_external = {p: _pid_alive(p) for p in external_pids}
    stale_state = _read_json(STATE)
    rec('E0 preflight: external pids alive',
        bool(pre_external) and all(pre_external.values()), pre_external)
    rec('E0b dirty state observed',
        stale_state.get('status') == 'failed' or stale_state.get('pid') is not None,
        'state status=%s pid=%s' % (stale_state.get('status'), stale_state.get('pid')))

    # 1) 先起启动演出窗口（pythonw 无控制台；缺失回退 python）
    py_dir = os.path.dirname(sys.executable)
    pythonw = os.path.join(py_dir, 'pythonw.exe')
    ui_exe = pythonw if os.path.exists(pythonw) else sys.executable
    ui = None
    try:
        ui = subprocess.Popen(
            [ui_exe, UI_RUN, '--tag', 'dev-default', '--bringup-dir', bringup_dir,
             '--always-on-top', '--grace-ms', '500', '--degraded-dwell-ms', '1500'],
            cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
            creationflags=NO_WINDOW)
        rec('E1 UI process launched', ui.poll() is None,
            'exe=%s pid=%s' % (os.path.basename(ui_exe), ui.pid))
    except Exception as exc:
        rec('E1 UI process launched', False, '%s: %s' % (type(exc).__name__, exc))

    # 2) 再起 start_dev（等价双击；默认 detached，父就绪后返回）
    t0 = time.time()
    try:
        parent = subprocess.Popen(
            [sys.executable, START_DEV], cwd=ROOT, env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding='utf-8', errors='replace',
            creationflags=NO_WINDOW)
        try:
            out, _ = parent.communicate(timeout=150)
        except subprocess.TimeoutExpired:
            out = ''
            rec('E2 start_dev parent finished within 150s', False, 'parent still running')
            parent.kill()
        else:
            rec('E2 start_dev parent finished within 150s', True,
                'rc=%s elapsed=%.1fs' % (parent.returncode, time.time() - t0))
    except Exception as exc:
        out = ''
        rec('E2 start_dev parent finished within 150s', False, '%s: %s' % (type(exc).__name__, exc))

    events, ev_path = _wait_terminal(bringup_dir, 120)
    terminal = next((e for e in events
                     if e.get('phase_id') == 'run' and e.get('terminal')), None)
    rec('E3 run terminal ok',
        bool(terminal) and terminal.get('status') == 'ok',
        'terminal=%s events=%d' % ((terminal or {}).get('status'), len(events)))

    # E4 事件序列 / 真实阶段
    seqs = [e.get('seq') for e in events]
    seq_ok = bool(seqs) and seqs == list(range(1, len(seqs) + 1))
    run_ids = {e.get('run_id') for e in events}
    rec('E4a seq contiguous & single run_id',
        seq_ok and len(run_ids) == 1,
        'seq_ok=%s run_ids=%s' % (seq_ok, len(run_ids)))
    missing = [p for p in REQUIRED_PHASES if _phase_terminal(events, p) is None]
    rec('E4b all required real phases reached', not missing, 'missing=%s' % (missing,))

    renderer_ok = _phase_terminal(events, 'renderer_interactive', ('ok',))
    term_seq = terminal.get('seq') if terminal else None
    rec('E4c renderer_interactive ok before run terminal',
        bool(renderer_ok) and isinstance(term_seq, int)
        and isinstance(renderer_ok.get('seq'), int) and renderer_ok['seq'] < term_seq,
        'renderer_seq=%s terminal_seq=%s' % ((renderer_ok or {}).get('seq'), term_seq))

    # E5 api 外占非 fatal，实际口顺延
    st = _read_json(STATE)
    actual_api = ((st.get('ports') or {}).get('api'))
    rec('E5 actual api port != 23333 (fallback)',
        isinstance(actual_api, int) and actual_api != 23333,
        'actual_api=%s state=%s' % (actual_api, st.get('status')))

    # E6 UI 自动关闭 + 显示 == 事件
    ui_closed = False
    if ui is not None:
        end = time.time() + 25
        while time.time() < end:
            if ui.poll() is not None:
                ui_closed = True
                break
            time.sleep(0.5)
        if not ui_closed:
            _kill_external_ui(ui)
    rec('E6 UI auto-closed after ready', ui_closed,
        'ui_pid=%s rc=%s' % ((ui.pid if ui else None), (ui.poll() if ui else None)))

    obs = _read_json(os.path.join(bringup_dir, 'ui', 'observation.json'))
    disp = obs.get('displayed_phases') or []
    disp_ids = [d.get('phase_id') for d in disp]
    event_term_ids = [p for p in REQUIRED_PHASES if _phase_terminal(events, p) is not None]
    rec('E7 UI displayed phases == event phases',
        disp_ids[:len(event_term_ids)] == event_term_ids,
        'ui=%s event=%s auto_closed=%s' % (disp_ids, event_term_ids, obs.get('auto_closed')))

    # E8 外部进程存活（前后一致）
    post_external = {p: _pid_alive(p) for p in external_pids}
    rec('E8 external pids still alive', post_external == pre_external,
        'pre=%s post=%s' % (pre_external, post_external))

    # 阶段耗时（首批真实启动计时）
    elapsed = _phase_elapsed(events)
    total_ms = terminal.get('elapsed_ms') if terminal else None
    try:
        with open(os.path.join(case_dir, 'phase_elapsed.json'), 'w', encoding='utf-8') as fh:
            json.dump({'total_ms': total_ms, 'phases': elapsed,
                       'run_id': (terminal or {}).get('run_id'),
                       'actual_api': actual_api}, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass
    rec('E9 phase elapsed captured for >=8 phases',
        sum(1 for v in elapsed.values() if isinstance(v, int)) >= 8,
        'total_ms=%s phases=%s' % (total_ms, elapsed))

    # 清理：只停本实例 dev；自起 UI 已退出/受控终止
    try:
        subprocess.run([sys.executable, START_DEV, '--stop'], cwd=ROOT, env=env,
                       capture_output=True, text=True, timeout=60,
                       creationflags=NO_WINDOW)
        rec('E10 own dev instance stopped (kernel/bridge untouched)', True, '--stop issued')
    except Exception as exc:
        rec('E10 own dev instance stopped (kernel/bridge untouched)', False, str(exc))

    # 收口：外部进程仍存活
    post2 = {p: _pid_alive(p) for p in external_pids}
    rec('E11 external pids alive after cleanup', post2 == pre_external,
        'pre=%s post=%s' % (pre_external, post2))

    # 收尾 dummy（自起，非外部；在 E8/E11 判定之后清理）
    if dummy is not None:
        _kill_external_ui(dummy)

    summary = {'checks': checks}
    try:
        with open(os.path.join(case_dir, 'e2e_summary.json'), 'w', encoding='utf-8') as fh:
            json.dump(summary, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass

    return finish(checks, parent_output=locals().get('out', ''))


def finish(checks_list, parent_output=''):
    all_ok = all(c['ok'] for c in checks_list)
    print('=== f43 real E2E ===')
    for c in checks_list:
        print('%s  %s  %s' % ('PASS' if c['ok'] else 'FAIL', c['name'], c['detail']))
    print('overall:', 'PASS' if all_ok else 'FAIL')
    out_path = os.environ.get('TEST_WALL_CASE_RESULT_FILE')
    if out_path:
        with open(out_path, 'w', encoding='utf-8') as fh:
            json.dump({'status': 'PASS' if all_ok else 'FAIL',
                       'checks': checks_list,
                       'parent_tail': (parent_output or '')[-1500:]},
                      fh, ensure_ascii=False, indent=2)
    return 0 if all_ok else 1


if __name__ == '__main__':
    sys.exit(main())
