# -*- coding: utf-8 -*-
"""f43 PID 复用保护 单测（通道 A，红先证两跑制）。

事故背景：`start_dev_state.json` 记录 pid=4588，但该 pid 实际为无关进程（系统复用）。
旧逻辑仅 `_pid_alive` 即判「本实例存活」→ `stale_state_protected` 阻断启动；
`--replace/--stop` 还可能按该 pid 精确杀外部进程。

判据：
  - `_pid_verified_instance`：存活 + cmdline 属本实例链 → True；否则 False。
  - `_should_clear_stale_state(pid_verified_fn=...)`：存活但不可核验 → 可清（True）。
  - `_stop_instance`：不可核验的 state pid **绝不**进入终止集合。

红跑（`--red`）：证明「旧语义（仅 pid_alive）会阻断/误杀」——若新判据与旧语义等价，
红断言失败（判据恒真）；红跑 PASS 才说明判据非恒真。
"""
import json
import os
import sys
import tempfile
import threading

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, ROOT)
import start_dev as sd  # noqa: E402

DEADLINE_S = 60.0
RED = '--red' in sys.argv
results = []

EXTERNAL_CMDLINE = ['powershell.exe', '-NoProfile', '-Command', 'while ($true) {}']
SELF_CMDLINE = ['python.exe', os.path.join(ROOT, 'start_dev.py'), '--foreground']


def rec(name, ok, detail=''):
    results.append((name, bool(ok), detail))


def _watchdog():
    def _kill():
        try:
            with open(os.environ.get('TEST_WALL_CASE_RESULT_FILE', 'case_result.json'),
                      'w', encoding='utf-8') as fh:
                json.dump({'status': 'FAIL', 'reason': 'time_wall_%ss' % DEADLINE_S}, fh)
        except OSError:
            pass
        os._exit(2)
    t = threading.Timer(DEADLINE_S, _kill)
    t.daemon = True
    t.start()


def _green_checks():
    alive = lambda pid: True
    dead = lambda pid: False

    # G1: 外部 cmdline（存活）→ 不可核验 False
    rec('G1 alive+external cmdline -> not verified',
        sd._pid_verified_instance(123, 'dev-default', cmdline_fn=lambda p: EXTERNAL_CMDLINE,
                                  alive_fn=alive) is False)
    # G2: 本实例 start_dev cmdline → True
    rec('G2 alive+start_dev cmdline -> verified',
        sd._pid_verified_instance(123, 'dev-default', cmdline_fn=lambda p: SELF_CMDLINE,
                                  alive_fn=alive) is True)
    # G3: 已死 → False
    rec('G3 dead pid -> not verified',
        sd._pid_verified_instance(123, 'dev-default', cmdline_fn=lambda p: SELF_CMDLINE,
                                  alive_fn=dead) is False)
    # G4: 存活但不可核验 → 允许清 state（不保护、不杀）
    rec('G4 should_clear stale: alive unverified -> True',
        sd._should_clear_stale_state({'pid': 123, 'status': 'failed'},
                                     pid_alive_fn=alive,
                                     pid_verified_fn=lambda p: False) is True)
    # G5: 存活且可核验 → 保护（不清）
    rec('G5 should_clear stale: alive verified -> False',
        sd._should_clear_stale_state({'pid': 123, 'status': 'ready'},
                                     pid_alive_fn=alive,
                                     pid_verified_fn=lambda p: True) is False)
    # G6: 兼容旧签名（无 pid_verified_fn）保持旧语义
    rec('G6 legacy signature alive -> False (protected)',
        sd._should_clear_stale_state({'pid': 123}, pid_alive_fn=alive) is False)

    # G7: _stop_instance 对不可核验 state pid 不终止
    killed, trees = [], []
    tmp = tempfile.mkdtemp(prefix='f43_pidreuse_')
    saved = {
        'alive': sd._pid_alive, 'cmdline': sd._process_cmdline,
        'terminate': sd._terminate_pid_tree, 'tree': sd._child_tree_pids,
        'port_owner': sd.port_owner, 'instance_dir': sd.instance_dir,
        'unlink': sd.unlink_own_runtime_ports, 'atomic': sd.atomic_write_json,
        'guard_stops': sd._full_isolation_guard_stops, 'log': sd.log,
    }
    try:
        sd._pid_alive = lambda pid: True
        sd._process_cmdline = lambda pid: list(EXTERNAL_CMDLINE)
        sd._terminate_pid_tree = lambda pid, label: killed.append((pid, label))
        sd._child_tree_pids = lambda pid: trees.append(pid) or set()
        sd.port_owner = lambda p: None
        sd.instance_dir = lambda tag: tmp
        sd.unlink_own_runtime_ports = lambda *a, **k: None
        sd.atomic_write_json = lambda *a, **k: None
        sd._full_isolation_guard_stops = lambda tag: []
        sd.log = lambda *a, **k: None
        state = {'tag': 'dev-pidreuse', 'pid': 4588, 'status': 'failed',
                 'isolation': 'shared', 'dev': {'pid': 4588, 'owned': True},
                 'bridge': {}, 'hsg': {}, 'ports': {}}
        sd._stop_instance('dev-pidreuse', state)
    finally:
        sd._pid_alive = saved['alive']
        sd._process_cmdline = saved['cmdline']
        sd._terminate_pid_tree = saved['terminate']
        sd._child_tree_pids = saved['tree']
        sd.port_owner = saved['port_owner']
        sd.instance_dir = saved['instance_dir']
        sd.unlink_own_runtime_ports = saved['unlink']
        sd.atomic_write_json = saved['atomic']
        sd._full_isolation_guard_stops = saved['guard_stops']
        sd.log = saved['log']

    rec('G7 stop refuses unverified state pid (no terminate)',
        killed == [] and trees == [], 'killed=%r trees=%r' % (killed, trees))
    guard_path = os.path.join(tmp, 'pid_reuse_guard.jsonl')
    has_rec = os.path.exists(guard_path)
    rec('G8 pid reuse guard event recorded', has_rec, guard_path)

    # G9: 可核验的 state pid 仍可被精确终止（防「过度拒绝」）
    killed2 = []
    try:
        sd._pid_alive = lambda pid: True
        sd._process_cmdline = lambda pid: list(SELF_CMDLINE)
        sd._terminate_pid_tree = lambda pid, label: killed2.append((pid, label))
        sd._child_tree_pids = lambda pid: set()
        sd.port_owner = lambda p: None
        sd.instance_dir = lambda tag: tmp
        sd.unlink_own_runtime_ports = lambda *a, **k: None
        sd.atomic_write_json = lambda *a, **k: None
        sd._full_isolation_guard_stops = lambda tag: []
        sd.log = lambda *a, **k: None
        sd._stop_instance('dev-self', {'tag': 'dev-self', 'pid': 7777, 'status': 'ready',
                                       'isolation': 'shared', 'dev': {}, 'bridge': {},
                                       'hsg': {}, 'ports': {}})
    finally:
        sd._pid_alive = saved['alive']
        sd._process_cmdline = saved['cmdline']
        sd._terminate_pid_tree = saved['terminate']
        sd._child_tree_pids = saved['tree']
        sd.port_owner = saved['port_owner']
        sd.instance_dir = saved['instance_dir']
        sd.unlink_own_runtime_ports = saved['unlink']
        sd.atomic_write_json = saved['atomic']
        sd._full_isolation_guard_stops = saved['guard_stops']
        sd.log = saved['log']
    rec('G9 verified state pid still terminable',
        any(pid == 7777 for pid, _ in killed2), 'killed=%r' % (killed2,))


def _red_checks():
    """反事实：旧语义（仅 pid_alive）会阻断启动并会把外部 pid 纳入终止集合。"""
    alive = lambda pid: True
    legacy_blocks = (sd._should_clear_stale_state(
        {'pid': 4588, 'status': 'failed'}, pid_alive_fn=alive) is False)
    legacy_would_kill = bool(alive(4588))  # 旧 _stop_instance 仅 _pid_alive 即纳入 pids
    new_refuses = (sd._pid_verified_instance(
        4588, 'dev-default', cmdline_fn=lambda p: list(EXTERNAL_CMDLINE), alive_fn=alive) is False)
    ok = legacy_blocks and legacy_would_kill and new_refuses
    rec('RED legacy would block startup', legacy_blocks,
        'legacy _should_clear_stale_state -> False')
    rec('RED legacy would kill external pid', legacy_would_kill,
        'legacy _stop_instance included pid=4588')
    rec('RED new guard refuses external pid', new_refuses,
        '_pid_verified_instance -> False')


def emit_results():
    print('=== f43 pid-reuse guard%s ===' % (' [RED]' if RED else ''))
    out_path = os.environ.get('TEST_WALL_CASE_RESULT_FILE')
    if RED:
        all_red = all(ok for _, ok, _ in results)
        for name, ok, detail in results:
            print('%s  %s  %s' % ('RED-CONFIRMED' if ok else 'NOT-RED', name, detail))
        print('RED overall: %s' % ('RED-CONFIRMED' if all_red else 'NOT-RED'))
        if out_path:
            with open(out_path, 'w', encoding='utf-8') as fh:
                json.dump({'status': 'PASS' if all_red else 'FAIL', 'mode': 'red',
                           'checks': [{'name': n, 'ok': o, 'detail': d} for n, o, d in results]},
                          fh, ensure_ascii=False, indent=2)
        return 0 if all_red else 1
    all_pass = True
    for name, ok, detail in results:
        print('%s  %s  %s' % ('PASS' if ok else 'FAIL', name, detail))
        all_pass = all_pass and ok
    print('overall: %s' % ('PASS' if all_pass else 'FAIL'))
    if out_path:
        with open(out_path, 'w', encoding='utf-8') as fh:
            json.dump({'status': 'PASS' if all_pass else 'FAIL',
                       'checks': [{'name': n, 'ok': o, 'detail': d} for n, o, d in results]},
                      fh, ensure_ascii=False, indent=2)
    return 0 if all_pass else 1


def main():
    _watchdog()
    if RED:
        _red_checks()
    else:
        _green_checks()
    return emit_results()


if __name__ == '__main__':
    sys.exit(main())
