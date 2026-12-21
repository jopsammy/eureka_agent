# -*- coding: utf-8 -*-
"""f43 端口对抗集成（dummy listener 模拟外部占用；不碰真实外部 Cherry 23333）。

验证：
  A1 api 外占不 fatal（classify=EXTERNAL, decide=proceed, nonfatal）
  A2 vite 外占 fail-fast（decide=fail）
  A3 `--force` 清场拒绝杀外部 owner（dummy 存活）
  A4 归属闸门允许杀本实例已核验 PID（自有 dummy 被终止）
器械自检：dummy 端口 owner == 子进程 PID（观测确实发生）。
清理：只按自身 dummy 子进程 PID 精确 taskkill；不碰共享核/桥/人类 Cherry。
"""
import json
import os
import socket
import subprocess
import sys
import threading
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, ROOT)
import start_dev as sd  # noqa: E402

DEADLINE_S = 90.0
NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
RED = '--red' in sys.argv

HOLDER_CODE = (
    "import socket,sys,time\n"
    "port=int(sys.argv[1])\n"
    "s=socket.socket()\n"
    "s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)\n"
    "s.bind(('127.0.0.1',port))\n"
    "s.listen(64)\n"
    "print('READY',flush=True)\n"
    "time.sleep(120)\n"
)

results = []
_children = []


def rec(name, ok, detail=''):
    results.append((name, bool(ok), detail))


def _free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p


def _spawn_holder(port):
    proc = subprocess.Popen(
        [sys.executable, '-c', HOLDER_CODE, str(port)],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
    _children.append(proc)
    return proc


def _wait_owner(port, pid, timeout_s=10.0):
    """有界等待端口 owner == pid（器械自检：观测确实发生）。"""
    t_end = time.time() + timeout_s
    while time.time() < t_end:
        if sd.port_owner(port) == pid:
            return True
        if sd.port_listening(port) and sd.port_owner(port) == pid:
            return True
        time.sleep(0.1)
    return sd.port_owner(port) == pid


def _kill_own(proc):
    if proc is None or proc.poll() is not None:
        return
    try:
        subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'],
                       capture_output=True, creationflags=NO_WINDOW, timeout=10)
    except Exception:  # noqa: BLE001
        try:
            proc.kill()
        except Exception:
            pass


def _watchdog():
    def _kill():
        for p in list(_children):
            _kill_own(p)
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


def main():
    _watchdog()
    me = os.getpid()
    restore = _apply_red_regression() if RED else None
    try:
        # --- A1/A2: 外部 dummy 占口 ---
        port_ext = _free_port()
        holder_ext = _spawn_holder(port_ext)
        observed = _wait_owner(port_ext, holder_ext.pid)
        rec('OBS dummy 外部 owner 观测成立', observed,
            'port=%s owner=%s expect=%s' % (port_ext, sd.port_owner(port_ext), holder_ext.pid))

        c_api = sd.classify_ports({'api': port_ext}, {me})
        d_api = sd.decide_preflight_ports({'api': port_ext}, {me})
        rec('A1 api 外占 -> EXTERNAL / proceed / nonfatal',
            c_api['api']['state'] == 'EXTERNAL' and d_api['decision'] == 'proceed'
            and any(x['name'] == 'api' for x in d_api['nonfatal']), str(d_api))

        d_vite = sd.decide_preflight_ports({'vite': port_ext}, {me})
        rec('A2 vite 外占 -> fail-fast',
            d_vite['decision'] == 'fail' and any(x['name'] == 'vite' for x in d_vite['fatal']),
            str(d_vite))

        # --- A3: --force 清场拒绝杀外部 owner ---
        res = sd.cleanup([port_ext], scope='instance', allowed_pids={me})
        time.sleep(0.2)
        alive = holder_ext.poll() is None
        rec('A3 --force 不杀外部 dummy（存活 + reason=external_owner）',
            alive and res and res[0].get('reason') == 'external_owner', str(res))

        # --- A4: 归属闸门允许杀本实例已核验 PID ---
        port_self = _free_port()
        holder_self = _spawn_holder(port_self)
        ok_self_obs = _wait_owner(port_self, holder_self.pid)
        res2 = sd.cleanup([port_self], scope='instance',
                          allowed_pids={me, holder_self.pid})
        time.sleep(0.5)
        killed_self = holder_self.poll() is not None
        rec('A4 已核验自有 PID 被精确终止（观测成立且 killed）',
            ok_self_obs and killed_self and res2 and res2[0].get('killed') is True, str(res2))
    finally:
        for p in list(_children):
            _kill_own(p)
        if restore is not None:
            restore()
    return emit_results(results)


def _apply_red_regression():
    """注入改动前语义（反事实）：任何占用都 fatal + 清场按端口 owner 无条件 taskkill。"""
    saved = {'decide': sd.decide_preflight_ports, 'kill': sd.kill_port_tree}

    def _old_decide(port_map, self_pid_set=None, force=False, replace=False,
                    listening_fn=None, owner_fn=None):
        cls = sd.classify_ports(port_map, self_pid_set, listening_fn, owner_fn)
        fatal = [{'name': n, 'port': i['port'], 'owner': i['owner'], 'state': i['state'],
                  'reason': 'old_semantics_all_fatal'}
                 for n, i in cls.items() if i['state'] != 'FREE']
        return {'decision': 'fail' if fatal else 'proceed', 'classifications': cls,
                'fatal': fatal, 'nonfatal': [], 'cleanup_ports': [], 'cleanup_pids': []}

    def _old_kill(port, allowed_pids=None):
        pid = sd.port_owner(port)
        if pid:
            subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'],
                           capture_output=True, creationflags=NO_WINDOW)
            return {'killed': True, 'reason': 'old_unconditional', 'port': port, 'owner': pid}
        return {'killed': False, 'reason': 'no_owner', 'port': port, 'owner': None}

    sd.decide_preflight_ports = _old_decide
    sd.kill_port_tree = _old_kill

    def _restore():
        sd.decide_preflight_ports = saved['decide']
        sd.kill_port_tree = saved['kill']
    return _restore


def emit_results(results):
    print('=== f43 adversarial ports%s ===' % (' [RED]' if RED else ''))
    out_path = os.environ.get('TEST_WALL_CASE_RESULT_FILE')
    if RED:
        targets = ('A1 ', 'A3 ')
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


if __name__ == '__main__':
    sys.exit(main())
