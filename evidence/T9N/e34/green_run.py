# -*- coding: utf-8 -*-
"""E34 GREEN 矩阵（F1~F3 修复后）：真实双实例 + 单实例零回归。

矩阵格（ledger/33 §十.10 E34 判据）：
  G1 A 实例占 23333（owner=electron pid_A）
  G2 B 实例落备胎口 23334（owner=electron pid_B ≠ pid_A）
  G3 A 侧导出正确（A userData 最新 ring apiPort=23333 ∧ owner(23333)=pid_A）
  G4 B 侧导出正确（B userData 最新 ring apiPort=23334 ∧ owner(23334)=pid_B）
  G5 外部可探（curl GET /health 双口 200）
  G6 配置不漂移（B 顺延后 B disk-cache 仍 port=23333；A disk-cache 仍 23333）
  G7 A 不受 B 干扰（pid_A 恒定且 23333 持续 LISTENING）
  G8 零野进程（清场后 23333/23334/5173/5174 全释放）
  G9 单实例零回归（清场后 A 单开：绑 23333 + ring apiPort=23333 + /health 200）

窗口标定：A 就绪 ≤180s（既有库实测底噪 +12~18s，×10 安全余量上限）；B ≤240s
（r1 实测独立 userData 首启渲染层 >150s；D1 修复后顺延链即时）。
ring 采样：写盘节奏 30s（ring 文件时间戳序列实测），B 就绪后等待 ≥65s（2×30s+5s）再采样。
产出：green_matrix.json / green_a_dev.log / green_b_dev.log / green2_solo.json（单实例轮）
用法：python green_run.py matrix   # 双实例矩阵
      python green_run.py solo     # 单实例零回归轮（矩阵清场后跑）
"""
import glob
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
CHERRY_DIR = os.path.join(ROOT, 'cherry-studio-v1.9')
MODULES_DIR = os.path.join(ROOT, 'modules')
NODE = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe'
NPMCLI = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node_modules\npm\bin\npm-cli.js'
A_USER_DATA = os.path.join(os.environ.get('APPDATA', ''), 'cherrystudioDev')
B_USER_DATA = os.path.join(ROOT, 'test_reports', 'e34_B_userData')
_NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0

B_DISK_CACHE = {"enabled": True, "port": 23333, "host": "127.0.0.1",
                "apiKey": "cs-sk-REDACTED"}


def port_listening(port):
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=0.3):
            return True
    except OSError:
        return False


def wait_port(port, timeout_s, label):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        if port_listening(port):
            return round(time.time() - t0, 1)
        time.sleep(1)
    print(f'[green] {label} 等待超时（{timeout_s}s，端口 {port}）', flush=True)
    return None


def http_status(url, timeout_s=3):
    try:
        with urllib.request.urlopen(url, timeout=timeout_s) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return f'ERR:{type(e).__name__}'


def owners_json():
    cmd = ("Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | "
           "Where-Object { $_.LocalPort -in 23333,23334,5173,5174 } | "
           "Select-Object LocalPort,OwningProcess | ConvertTo-Json -Compress")
    try:
        out = subprocess.run(['powershell', '-NoProfile', '-Command', cmd],
                             capture_output=True, text=True, timeout=15,
                             creationflags=_NO_WINDOW)
        rows = json.loads(out.stdout) if out.stdout.strip() else []
        if isinstance(rows, dict):
            rows = [rows]
        res = []
        for r in rows:
            pid = r.get('OwningProcess')
            pname = None
            if pid:
                gp = subprocess.run(
                    ['powershell', '-NoProfile', '-Command',
                     f"(Get-Process -Id {pid} -ErrorAction SilentlyContinue | "
                     f"Select-Object -ExpandProperty ProcessName)"],
                    capture_output=True, text=True, timeout=10, creationflags=_NO_WINDOW)
                pname = gp.stdout.strip() if gp.returncode == 0 else None
            res.append({'port': r.get('LocalPort'), 'pid': pid, 'proc': pname})
        return res
    except Exception as e:
        return [{'error': str(e)}]


def owner_of(owners, port, proc='electron'):
    for o in owners:
        if o.get('port') == port and (proc is None or o.get('proc') == proc):
            return o
    return None


def latest_ring_apiport(user_data):
    """该 userData 最新 ring 文件 processBus.APP.detail 的 apiPort（pid+port 对账源）。"""
    rings = sorted(glob.glob(os.path.join(user_data, 'blackbox_ring', 'ring_*.json')))
    if not rings:
        return None, None
    latest = rings[-1]
    try:
        raw = open(latest, encoding='utf-8', errors='replace').read()
        j = json.loads(raw)
        bus = j.get('processBus') or []
        for m in bus:
            if m.get('member') == 'APP':
                d = m.get('detail') or {}
                return d.get('apiPort'), os.path.basename(latest)
    except Exception:
        pass
    return None, os.path.basename(latest)


def read_disk_cache(user_data):
    try:
        with open(os.path.join(user_data, 'api-server-config-cache.json'),
                  encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def spawn_dev(log_path, extra_env=None):
    env = dict(os.environ)
    if extra_env:
        env.update(extra_env)
    lf = open(log_path, 'w', encoding='utf-8')
    p = subprocess.Popen([NODE, NPMCLI, 'run', 'dev'], cwd=CHERRY_DIR,
                         stdout=lf, stderr=subprocess.STDOUT,
                         env=env, creationflags=_NO_WINDOW)
    return p, lf


def spawn_bridge(log_path):
    env = dict(os.environ)
    env['PYTHONPATH'] = MODULES_DIR
    lf = open(log_path, 'w', encoding='utf-8')
    p = subprocess.Popen([sys.executable, '-m', '模块0_核适配层.u0_http_bridge'],
                         cwd=os.path.join(MODULES_DIR, '模块0_核适配层'), env=env,
                         stdout=lf, stderr=subprocess.STDOUT, creationflags=_NO_WINDOW)
    return p, lf


def kill_tree(pid):
    subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'],
                   capture_output=True, creationflags=_NO_WINDOW)


def run_matrix():
    a_log = os.path.join(HERE, 'green_a_dev.log')
    b_log = os.path.join(HERE, 'green_b_dev.log')
    os.makedirs(B_USER_DATA, exist_ok=True)
    with open(os.path.join(B_USER_DATA, 'api-server-config-cache.json'), 'w',
              encoding='utf-8') as f:
        json.dump(B_DISK_CACHE, f)

    bridge, blf = spawn_bridge(os.path.join(HERE, 'green_bridge.log'))
    t0 = time.time()
    while time.time() - t0 < 30 and http_status('http://127.0.0.1:8770/healthz') == 'ERR':
        time.sleep(0.5)

    # A：正常 dev（userData=cherrystudioDev，disk-cache 23333）
    a_disk_before = read_disk_cache(A_USER_DATA)
    a, alf = spawn_dev(a_log)
    print(f'[green] A npm pid={a.pid}; 等待 23333（≤180s）…', flush=True)
    a_ready_t = wait_port(23333, 180, 'A API server')
    owners_mid = owners_json()
    o33 = owner_of(owners_mid, 23333)
    pid_a = o33['pid'] if o33 else None
    print(f'[green] A ready at +{a_ready_t}s owner(23333)={o33}', flush=True)

    # B：独立 userData + 预置 disk-cache(enabled,23333) → 23333 被占 → 应落 23334
    b, blf2 = spawn_dev(b_log, {'EUREKA_DEV_USER_DATA': B_USER_DATA})
    print(f'[green] B npm pid={b.pid}; 等待 23334（≤240s）…', flush=True)
    b_ready_t = wait_port(23334, 240, 'B API server(fallback)')
    # ring 写盘节奏 30s：B 就绪后等 ≥65s 保证两侧 ring 含最新观测
    time.sleep(65)

    owners_end = owners_json()
    o33e = owner_of(owners_end, 23333)
    o34e = owner_of(owners_end, 23334)
    pid_b = o34e['pid'] if o34e else None
    a_apiport, a_ring = latest_ring_apiport(A_USER_DATA)
    b_apiport, b_ring = latest_ring_apiport(B_USER_DATA)
    a_disk_after = read_disk_cache(A_USER_DATA)
    b_disk_after = read_disk_cache(B_USER_DATA)
    h33 = http_status('http://127.0.0.1:23333/health')
    h34 = http_status('http://127.0.0.1:23334/health')

    cells = {
        'G1_A_owns_23333': bool(o33e and o33e.get('proc') == 'electron'),
        'G2_B_on_fallback_23334': bool(o34e and o34e.get('proc') == 'electron'
                                       and pid_a and pid_b and pid_a != pid_b),
        'G3_A_export_matches_owner': a_apiport == 23333 and o33e and o33e.get('pid') == pid_a,
        'G4_B_export_matches_owner': b_apiport == 23334 and o34e and o34e.get('pid') == pid_b,
        'G5_external_probe_both': h33 == 200 and h34 == 200,
        'G6_no_config_drift': (b_disk_after or {}).get('port') == 23333
                              and (a_disk_after or {}).get('port') == 23333,
        'G7_A_unaffected': o33e is not None and pid_a is not None
                           and o33e.get('pid') == pid_a,
    }
    snapshot = {
        'purpose': 'E34 GREEN 多开矩阵（F1-F3 后）',
        'a_ready_s': a_ready_t, 'b_ready_s': b_ready_t,
        'pid_a': pid_a, 'pid_b': pid_b,
        'owners_mid': owners_mid, 'owners_end': owners_end,
        'a_ring': {'file': a_ring, 'apiPort': a_apiport},
        'b_ring': {'file': b_ring, 'apiPort': b_apiport},
        'a_disk_before': a_disk_before, 'a_disk_after': a_disk_after,
        'b_disk_preset': B_DISK_CACHE, 'b_disk_after': b_disk_after,
        'health': {'23333': h33, '23334': h34},
        'cells': cells,
    }

    # 清场
    if a.poll() is None:
        kill_tree(a.pid)
    if b.poll() is None:
        kill_tree(b.pid)
    bridge.terminate()
    for f in (alf, blf2, blf):
        f.close()
    time.sleep(3)
    owners_post = owners_json()
    cells['G8_no_stray_process'] = all(
        o.get('port') not in (23333, 23334, 5173, 5174) for o in owners_post)
    snapshot['owners_after_cleanup'] = owners_post
    snapshot['all_pass'] = all(cells.values())

    with open(os.path.join(HERE, 'green_matrix.json'), 'w', encoding='utf-8') as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2)
    print(json.dumps({'cells': cells, 'all_pass': snapshot['all_pass'],
                      'health': snapshot['health'],
                      'a_ring': snapshot['a_ring'], 'b_ring': snapshot['b_ring'],
                      'b_disk_after': b_disk_after},
                     ensure_ascii=False, indent=2), flush=True)
    return 0 if snapshot['all_pass'] else 1


def run_solo():
    """单实例零回归：A 单开（无 B、无占口）→ 绑 23333 + apiPort=23333 + /health 200。"""
    a_log = os.path.join(HERE, 'green2_a_solo.log')
    a, alf = spawn_dev(a_log)
    ready = wait_port(23333, 180, 'solo A')
    time.sleep(65)  # ring 节奏 30s ×2 + 余量
    owners = owners_json()
    o33 = owner_of(owners, 23333)
    apiport, ring = latest_ring_apiport(A_USER_DATA)
    h33 = http_status('http://127.0.0.1:23333/health')
    kill_tree(a.pid)
    alf.close()
    time.sleep(3)
    owners_post = owners_json()
    res = {
        'purpose': 'E34 G9 单实例零回归（A 单开）',
        'ready_s': ready,
        'owner_23333': o33,
        'ring': {'file': ring, 'apiPort': apiport},
        'health_23333': h33,
        'pass': bool(o33 and o33.get('proc') == 'electron' and apiport == 23333
                     and h33 == 200),
        'owners_after_cleanup': owners_post,
    }
    with open(os.path.join(HERE, 'green2_solo.json'), 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2), flush=True)
    return 0 if res['pass'] else 1


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'matrix'
    sys.exit(run_matrix() if mode == 'matrix' else run_solo())
