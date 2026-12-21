# -*- coding: utf-8 -*-
"""f43 bringup 事件发射器 单测 + start_dev 缝合点接线验证（通道A）。

判据：
  U1 seq 从 1 起严格 +1；首事件 = run started；末事件 = run terminal。
  U2 schema/status 枚举合法；detail 非空；evidence_ref >=1。
  U3 BoundedEventRing FIFO 有界；read_events(limit) 取尾部。
  U4 fail-open：不可写路径下 emit/finish 不抛异常。
  U5 接线：run_foreground 走到 preflight-stop 时产出 JSONL（boot/preflight + terminal），
     seq 连续、current.json 存在。
  --red：把发射器改成「不写文件/不递增 seq」的反事实实现，U1/U4/U5 应 FAIL。
"""
import importlib
import json
import os
import shutil
import sys
import tempfile
import threading

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
MODULES = os.path.join(ROOT, 'modules', '模块0_核适配层')
sys.path.insert(0, ROOT)
sys.path.insert(0, MODULES)
import start_dev as sd  # noqa: E402
import bringup_events as be  # noqa: E402

DEADLINE_S = 120.0
RED = '--red' in sys.argv
results = []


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


def _event_checks(tmpdir):
    base = os.path.join(tmpdir, 'unit')
    em = be.BringupEmitter(tag='dev-u', offset=0, base_dir=base,
                           log_fn=lambda *a, **k: None)
    em.emit('boot', 'ok', 'boot ok', ['pid=1'])
    em.emit('preflight', 'ok', 'prov', ['x'])
    em.finish('ok', 'done', ['s'])
    events = be.read_events(em.events_path)
    rec('U1 seq 从1连续 + run started + run terminal',
        bool(events) and events[0]['phase_id'] == 'run'
        and events[0]['status'] == 'started'
        and events[-1]['terminal'] is True and events[-1]['phase_id'] == 'run'
        and [e['seq'] for e in events] == list(range(1, len(events) + 1)),
        'seqs=%s' % ([e.get('seq') for e in events],))
    ok_seq, problems = be.validate_sequence(events)
    rec('U2 schema/status 合法 + seq 校验通过', ok_seq, str(problems))
    rec('U2b detail 非空 + evidence_ref>=1',
        all(e.get('detail') for e in events) and all(len(e.get('evidence_ref') or []) >= 1
                                                     for e in events))
    rec('U3 current.json 存在', os.path.isfile(em.current_path), em.current_path)

    # BoundedEventRing
    ring = be.BoundedEventRing(3)
    for i in range(1, 6):
        ring.push({'seq': i})
    snap = ring.snapshot()
    rec('U3c BoundedEventRing 有界 FIFO',
        len(snap) == 3 and [x['seq'] for x in snap] == [3, 4, 5], str(snap))
    tail = be.read_events(em.events_path, limit=2)
    rec('U3d read_events(limit=2) 取尾部',
        len(tail) == 2 and tail[-1]['seq'] == events[-1]['seq'], str([t.get('seq') for t in tail]))

    # fail-open：父路径是文件 → 不可写
    blocker = os.path.join(tmpdir, 'blocker')
    with open(blocker, 'w', encoding='utf-8') as fh:
        fh.write('x')
    bad = be.BringupEmitter(tag='dev-bad', offset=0,
                            events_path=os.path.join(blocker, 'sub', 'e.jsonl'),
                            log_fn=lambda *a, **k: None)
    raised = False
    try:
        bad.emit('boot', 'ok', 'x', ['y'])
        bad.finish('ok', 'done', ['z'])
    except Exception:  # noqa: BLE001
        raised = True
    rec('U4 fail-open：不可写路径 emit/finish 不抛异常', not raised)


def _wiring_check(tmpdir):
    """run_foreground 走到 preflight-stop，验证 start_dev 缝合点产出事件。"""
    tag = 'dev-f43wire-%d' % os.getpid()
    bringup_dir = os.path.join(tmpdir, 'wire')
    inst_dir = sd.instance_dir(tag)
    saved = {}
    restore_fns = []

    def _patch(name, value):
        saved[name] = getattr(sd, name)
        setattr(sd, name, value)
        restore_fns.append((name, saved[name]))

    try:
        os.environ['EUREKA_INSTANCE_TAG'] = tag
        os.environ['EUREKA_SPECTRUM_OFFSET'] = '430'
        os.environ['EUREKA_BRINGUP_DIR'] = bringup_dir
        os.environ['EUREKA_START_DEV_TEST_STOP_AFTER_PREFLIGHT'] = '1'
        os.environ.pop('EUREKA_SELF_ITERATION', None)

        contract = os.path.join(tmpdir, 'contract.json')
        with open(contract, 'w', encoding='utf-8') as fh:
            fh.write('{}')
        _patch('cleanup_stale_runtime_ports', lambda *a, **k: [])
        _patch('check_provider_preflight',
               lambda args: {'status': 'present', 'reason': None, 'error': None,
                             'provider': {'id': 'test'}})
        _patch('resolve_prokaryon_paths',
               lambda t: {'contract_path': contract,
                          'truth_db': os.path.join(tmpdir, 'truth.db'),
                          'log_path': os.path.join(tmpdir, 'k.log'),
                          'sidecar_path': os.path.join(tmpdir, 'k.json'),
                          'model_ref': 'x'})
        _patch('build_prokaryon_kernel_env', lambda *a, **k: {})

        args = sd.build_arg_parser().parse_args([])
        rc = sd.run_foreground(args, ['--foreground'])

        files = []
        if os.path.isdir(bringup_dir):
            files = [os.path.join(bringup_dir, f) for f in os.listdir(bringup_dir)
                     if f.endswith('.jsonl')]
        ok_rc = rc == 0
        rec('U5a run_foreground preflight-stop 返回 0', ok_rc, 'rc=%s' % rc)
        rec('U5b 产出 bringup JSONL', len(files) == 1, str(files))
        if files:
            events = be.read_events(files[0])
            phases = [e.get('phase_id') for e in events]
            ok_seq, problems = be.validate_sequence(events)
            rec('U5c 接线 seq 连续 + 含 boot/preflight + terminal',
                ok_seq and 'boot' in phases and 'preflight' in phases
                and events[-1].get('terminal') is True,
                'phases=%s problems=%s' % (phases, problems))
        else:
            rec('U5c 接线 seq/阶段', False, 'no events')
    finally:
        for name, value in restore_fns:
            setattr(sd, name, value)
        for key in ('EUREKA_INSTANCE_TAG', 'EUREKA_SPECTRUM_OFFSET', 'EUREKA_BRINGUP_DIR',
                    'EUREKA_START_DEV_TEST_STOP_AFTER_PREFLIGHT'):
            os.environ.pop(key, None)
        shutil.rmtree(inst_dir, ignore_errors=True)
        try:
            os.remove(os.path.join(ROOT, 'test_reports', 'start_dev_%s.log' % tag))
        except OSError:
            pass


def _apply_red_regression():
    """反事实：事件不落盘（_write_locked no-op）→ 序列/接线检查应失败。"""
    orig_write = be.BringupEmitter._write_locked

    def _bad_write(self, event):
        return None

    be.BringupEmitter._write_locked = _bad_write

    def _restore():
        be.BringupEmitter._write_locked = orig_write
    return _restore


def emit_results(results):
    print('=== f43 bringup%s ===' % (' [RED]' if RED else ''))
    out_path = os.environ.get('TEST_WALL_CASE_RESULT_FILE')
    if RED:
        targets = ('U1 ', 'U5c')
        red_ok = True
        for name, ok, detail in results:
            if name.startswith(targets):
                hit = not ok
                print('%s  [RED-target] %s  %s'
                      % ('RED-CONFIRMED' if hit else 'NOT-RED', name, detail))
                red_ok = red_ok and hit
        print('RED overall: %s' % ('RED-CONFIRMED' if red_ok else 'NOT-RED'))
        if out_path:
            with open(out_path, 'w', encoding='utf-8') as fh:
                json.dump({'status': 'PASS' if red_ok else 'FAIL', 'mode': 'red',
                           'checks': [{'name': n,
                                       'ok': (not o) if n.startswith(targets) else o,
                                       'detail': d}
                                      for n, o, d in results]},
                          fh, ensure_ascii=False, indent=2)
        return 0 if red_ok else 1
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
    tmpdir = tempfile.mkdtemp(prefix='f43bringup_')
    restore = _apply_red_regression() if RED else None
    try:
        _event_checks(tmpdir)
        _wiring_check(tmpdir)
    finally:
        if restore is not None:
            restore()
        shutil.rmtree(tmpdir, ignore_errors=True)
    return emit_results(results)


if __name__ == '__main__':
    sys.exit(main())
