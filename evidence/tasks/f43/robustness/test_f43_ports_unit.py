# -*- coding: utf-8 -*-
"""f43 端口鲁棒性 通道A 单测（纯逻辑 + 时限 + 日志上限）。

红先证（两跑制）：
  - `--red`：注入改动前语义（api 也 fatal / 200MB / 同步 baselines），目标检查应 FAIL
    → 输出 RED-CONFIRMED；证明判据非恒真。
  - 默认：正向断言应全 PASS（GREEN）。

分类用注入的 listening/owner 假函数（确定性注入，不 spawn、不撞真实端口）。
"""
import json
import os
import socket
import sys
import threading
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, ROOT)
import start_dev as sd  # noqa: E402

DEADLINE_S = 60.0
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


def _run_checks(me):
    def listening_true(_p):
        return True

    def listening_false(_p):
        return False

    def owner_external(_p):
        return 999999  # 明确不属本实例

    def owner_self(_p):
        return me

    def owner_unknown(_p):
        return None

    # T1 FREE
    try:
        c = sd.classify_ports({'vite': 5173}, {me}, listening_fn=listening_false)
        d = sd.decide_preflight_ports({'vite': 5173}, {me}, listening_fn=listening_false)
        rec('T1 FREE -> state=FREE / proceed / no fatal',
            c['vite']['state'] == 'FREE' and d['decision'] == 'proceed' and not d['fatal'], str(d))
    except Exception as exc:  # noqa: BLE001
        rec('T1 FREE', False, '%s: %s' % (type(exc).__name__, exc))

    # T2 EXTERNAL vite -> fail-fast
    try:
        c = sd.classify_ports({'vite': 5173}, {me},
                              listening_fn=listening_true, owner_fn=owner_external)
        d = sd.decide_preflight_ports({'vite': 5173}, {me},
                                      listening_fn=listening_true, owner_fn=owner_external)
        rec('T2 EXTERNAL vite -> EXTERNAL / decision=fail / fatal has vite',
            c['vite']['state'] == 'EXTERNAL' and d['decision'] == 'fail'
            and any(x['name'] == 'vite' for x in d['fatal']), str(d))
    except Exception as exc:  # noqa: BLE001
        rec('T2 EXTERNAL vite', False, '%s: %s' % (type(exc).__name__, exc))

    # T3 EXTERNAL api -> nonfatal
    try:
        c = sd.classify_ports({'api': 23333}, {me},
                              listening_fn=listening_true, owner_fn=owner_external)
        d = sd.decide_preflight_ports({'api': 23333}, {me},
                                      listening_fn=listening_true, owner_fn=owner_external)
        rec('T3 EXTERNAL api -> nonfatal / decision=proceed / no fatal',
            c['api']['state'] == 'EXTERNAL' and d['decision'] == 'proceed'
            and not d['fatal'] and any(x['name'] == 'api' for x in d['nonfatal']), str(d))
    except Exception as exc:  # noqa: BLE001
        rec('T3 EXTERNAL api', False, '%s: %s' % (type(exc).__name__, exc))

    # T4 SELF vite 无 force -> 需 force（fatal）
    try:
        d = sd.decide_preflight_ports({'vite': 5173}, {me}, force=False,
                                      listening_fn=listening_true, owner_fn=owner_self)
        rec('T4 SELF vite 无 force -> fail(self_stale_requires_force)',
            d['decision'] == 'fail' and any(x['reason'] == 'self_stale_requires_force'
                                            for x in d['fatal']), str(d))
    except Exception as exc:  # noqa: BLE001
        rec('T4 SELF vite no-force', False, '%s: %s' % (type(exc).__name__, exc))

    # T5 SELF vite + force -> proceed + 清场候选
    try:
        d = sd.decide_preflight_ports({'vite': 5173}, {me}, force=True,
                                      listening_fn=listening_true, owner_fn=owner_self)
        rec('T5 SELF vite +force -> proceed / cleanup owns pid',
            d['decision'] == 'proceed' and 5173 in d['cleanup_ports'] and me in d['cleanup_pids'],
            str(d))
    except Exception as exc:  # noqa: BLE001
        rec('T5 SELF vite force', False, '%s: %s' % (type(exc).__name__, exc))

    # T6 UNVERIFIED vite (listening but owner unknown) -> fail-fast
    try:
        d = sd.decide_preflight_ports({'vite': 5173}, {me},
                                      listening_fn=listening_true, owner_fn=owner_unknown)
        rec('T6 UNVERIFIED vite -> fail(owner_unverified_fail_fast)',
            d['decision'] == 'fail' and any(x['reason'] == 'owner_unverified_fail_fast'
                                            for x in d['fatal']), str(d))
    except Exception as exc:  # noqa: BLE001
        rec('T6 UNVERIFIED vite', False, '%s: %s' % (type(exc).__name__, exc))

    # T7 日志上限有界（<=20MB）
    try:
        mb = sd.DEV_LOG_DEFAULT_MAX_BYTES
        rec('T7 DEV_LOG_DEFAULT_MAX_BYTES <= 20MB',
            isinstance(mb, int) and 0 < mb <= 20 * 1024 * 1024, 'max_bytes=%s' % mb)
    except Exception as exc:  # noqa: BLE001
        rec('T7 log bound', False, '%s: %s' % (type(exc).__name__, exc))

    # T8 baselines 前台硬时限 <=2s（后台继续）
    try:
        orig = sd.reclaim_userdata_baselines_on_start

        def slow_reclaim(env=None, log_fn=None):
            time.sleep(5.0)
            return {'ran': True, 'ok': True}

        sd.reclaim_userdata_baselines_on_start = slow_reclaim
        try:
            t0 = time.time()
            res = sd.reclaim_userdata_baselines_on_start_async(
                env={}, log_fn=lambda *a, **k: None, join_timeout_s=0.3)
            elapsed = time.time() - t0
        finally:
            sd.reclaim_userdata_baselines_on_start = orig
        rec('T8 baselines async 前台<=2s 且 background=True',
            elapsed < 2.0 and res.get('background') is True and res.get('ran') is True,
            'elapsed=%.3fs res=%s' % (elapsed, res))
    except Exception as exc:  # noqa: BLE001
        rec('T8 baselines timebox', False, '%s: %s' % (type(exc).__name__, exc))

    # T9 本实例已核验 PID 集含本进程 + state pid
    try:
        pids = sd._self_instance_pid_set({'pid': me, 'child_pid': me + 1})
        rec('T9 _self_instance_pid_set 含 self + state pid',
            me in pids and (me + 1) in pids, str(pids))
    except Exception as exc:  # noqa: BLE001
        rec('T9 pid set', False, '%s: %s' % (type(exc).__name__, exc))

    # T10 api+1 外部占用同样 nonfatal
    try:
        d = sd.decide_preflight_ports({'api+1': 23334}, {me},
                                      listening_fn=listening_true, owner_fn=owner_external)
        rec('T10 EXTERNAL api+1 -> nonfatal / proceed',
            d['decision'] == 'proceed' and any(x['name'] == 'api+1' for x in d['nonfatal']), str(d))
    except Exception as exc:  # noqa: BLE001
        rec('T10 api+1', False, '%s: %s' % (type(exc).__name__, exc))

    # T11 空闲口真实 socket 分类为 FREE（真实探测路径）
    try:
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        free = s.getsockname()[1]
        s.close()
        c = sd.classify_ports({'vite': free}, {me})
        rec('T11 real free port -> FREE', c['vite']['state'] == 'FREE', str(c))
    except Exception as exc:  # noqa: BLE001
        rec('T11 real free', False, '%s: %s' % (type(exc).__name__, exc))


def _apply_red_regression():
    """注入改动前语义（反事实），返回 restore 回调。"""
    saved = {
        'decide': sd.decide_preflight_ports,
        'max': sd.DEV_LOG_DEFAULT_MAX_BYTES,
        'async': sd.reclaim_userdata_baselines_on_start_async,
    }

    def _old_decide(port_map, self_pid_set=None, force=False, replace=False,
                    listening_fn=None, owner_fn=None):
        cls = sd.classify_ports(port_map, self_pid_set, listening_fn, owner_fn)
        fatal = [{'name': n, 'port': i['port'], 'owner': i['owner'], 'state': i['state'],
                  'reason': 'old_semantics_all_fatal'}
                 for n, i in cls.items() if i['state'] != 'FREE']
        return {'decision': 'fail' if fatal else 'proceed', 'classifications': cls,
                'fatal': fatal, 'nonfatal': [], 'cleanup_ports': [], 'cleanup_pids': []}

    def _old_async(env=None, log_fn=None, emitter=None, join_timeout_s=30.0):
        time.sleep(3.0)
        return {'ran': True, 'ok': True, 'elapsed_s': 3.0}

    sd.decide_preflight_ports = _old_decide
    sd.DEV_LOG_DEFAULT_MAX_BYTES = 200 * 1024 * 1024
    sd.reclaim_userdata_baselines_on_start_async = _old_async

    def _restore():
        sd.decide_preflight_ports = saved['decide']
        sd.DEV_LOG_DEFAULT_MAX_BYTES = saved['max']
        sd.reclaim_userdata_baselines_on_start_async = saved['async']
    return _restore


def emit_results(results):
    print('=== f43 ports unit%s ===' % (' [RED]' if RED else ''))
    out_path = os.environ.get('TEST_WALL_CASE_RESULT_FILE')
    if RED:
        targets = ('T3 ', 'T7 ', 'T8 ')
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
    me = os.getpid()
    restore = _apply_red_regression() if RED else None
    try:
        _run_checks(me)
    finally:
        if restore is not None:
            restore()
    return emit_results(results)


if __name__ == '__main__':
    sys.exit(main())
