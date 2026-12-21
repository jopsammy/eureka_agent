# -*- coding: utf-8 -*-
"""E34 RED 先证（I8）：端口被占时旧逻辑（顺延后 setPort 经渲染层 dispatch）的多开 B 实例死亡取证。

变式：python 占口器占 127.0.0.1:23333（= A 实例占口的确定性替代；变因对照基线 =
start_dev_latest.log 近 10 次无占口启动全部 'API server started {port:23333}' 全绿）
     + B 实例 = dev + EUREKA_DEV_USER_DATA 独立 userData（config.ts isDev 钩子，器械基建恒在场）。

RED 断言（反事实，预期 FAIL）：窗口内 23334 出现 LISTENING 且 owner 为 B 的 electron 进程。
窗口标定：150s = B 独立 userData 首启建库（sqlite bootstrap，无既有实测，保守 60s）
         + API server started 实测底噪 +12~18s（start_dev_latest.log 近 10 次）
         + 顺延链即时 + dispatch 超时 10s（ReduxService STORE_READY_TIMEOUT=10000），
         ×1.5 安全系数 ≈ 132s → 取 150s。

轮询纪律（弹窗风暴教训 ledger/20 器械缺陷）：热路径纯 socket 探测零子进程；
owner 对账仅在结束采样点执行（PowerShell Get-NetTCPConnection，CREATE_NO_WINDOW）。

产出：evidence/T9N/e34/red_result.json + red_b_dev.log（B 实例全量 stdout）
"""
import json
import os
import socket
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))  # d:\eureka_agent
CHERRY_DIR = os.path.join(ROOT, 'cherry-studio-v1.9')
NODE = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe'
NPMCLI = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node_modules\npm\bin\npm-cli.js'
B_USER_DATA = os.path.join(ROOT, 'test_reports', 'e34_B_userData')
B_LOG = os.path.join(HERE, 'red_b_dev.log')
RESULT = os.path.join(HERE, 'red_result.json')
WINDOW_S = 150  # 标定见 docstring
_NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0


def port_listening(port):
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=0.3):
            return True
    except OSError:
        return False


def owners_json():
    """冷路径 owner 对账：23333/23334/5173 的 LISTENING owner（pid+进程名+路径）。"""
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
        result = []
        for r in rows:
            pid = r.get('OwningProcess')
            pname = ppath = None
            if pid:
                gp = subprocess.run(
                    ['powershell', '-NoProfile', '-Command',
                     f"(Get-Process -Id {pid} -ErrorAction SilentlyContinue | "
                     f"Select-Object -ExpandProperty ProcessName)"],
                    capture_output=True, text=True, timeout=10, creationflags=_NO_WINDOW)
                pname = gp.stdout.strip() if gp.returncode == 0 else None
                pp = subprocess.run(
                    ['powershell', '-NoProfile', '-Command',
                     f"(Get-Process -Id {pid} -ErrorAction SilentlyContinue | "
                     f"Select-Object -ExpandProperty Path)"],
                    capture_output=True, text=True, timeout=10, creationflags=_NO_WINDOW)
                ppath = pp.stdout.strip() if pp.returncode == 0 else None
            result.append({'port': r.get('LocalPort'), 'pid': pid, 'proc': pname, 'path': ppath})
        return result
    except Exception as e:
        return [{'error': str(e)}]


def read_disk_cache(user_data):
    p = os.path.join(user_data, 'api-server-config-cache.json')
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def log_anchors():
    """B 日志锚行（缺陷栈+系统侧行）：顺延链四类行。"""
    keys = ['Port in use, trying next port', 'API server started',
            'fallback port', 'Failed to dispatch', 'Post-listen step failed',
            'Failed to check/start API server', 'Timeout waiting for Redux',
            'Redux store not ready']
    hits = []
    try:
        with open(B_LOG, encoding='utf-8', errors='replace') as f:
            for line in f:
                if any(k in line for k in keys):
                    hits.append(line.rstrip()[:260])
    except Exception as e:
        hits.append(f'<read error: {e}>')
    return hits


def main():
    os.makedirs(B_USER_DATA, exist_ok=True)
    # 占口器：绑 127.0.0.1:23333（A 实例占口的确定性替代）
    blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    blocker.bind(('127.0.0.1', 23333))
    blocker.listen(8)
    print('[red] blocker bound 127.0.0.1:23333', flush=True)

    disk_cache_before = read_disk_cache(B_USER_DATA)
    env = dict(os.environ)
    env['EUREKA_DEV_USER_DATA'] = B_USER_DATA
    with open(B_LOG, 'w', encoding='utf-8') as lf:
        dev = subprocess.Popen([NODE, NPMCLI, 'run', 'dev'], cwd=CHERRY_DIR,
                               stdout=lf, stderr=subprocess.STDOUT,
                               env=env, creationflags=_NO_WINDOW)
    print(f'[red] B dev spawned npm pid={dev.pid}', flush=True)

    samples = []
    t0 = time.time()
    saw_23334 = False
    while time.time() - t0 < WINDOW_S:
        p33, p34 = port_listening(23333), port_listening(23334)
        samples.append({'t': round(time.time() - t0, 1), 'p23333': p33, 'p23334': p34})
        if p34:
            saw_23334 = True
        time.sleep(3)
        if dev.poll() is not None:
            print(f'[red] B dev exited early rc={dev.returncode}', flush=True)
            break

    owners_end = owners_json()
    disk_cache_after = read_disk_cache(B_USER_DATA)
    anchors = log_anchors()

    # 反事实断言（预期 FAIL = RED）：23334 曾 LISTENING 且 owner 是 electron（B）
    owner_23334_electron = any(
        o.get('port') == 23334 and o.get('proc') == 'electron' for o in owners_end)
    assertion_pass = saw_23334 and (owner_23334_electron or any(
        o.get('port') == 23334 and o.get('proc') == 'electron' for o in owners_end))
    # 注：若顺延窗 <3s 轮询粒度且结束前已被 stop，saw_23334 可能 False——此时以日志锚行为主证据

    # 清场：杀 dev 树 + 关占口器
    if dev.poll() is None:
        subprocess.run(['taskkill', '/PID', str(dev.pid), '/T', '/F'],
                       capture_output=True, creationflags=_NO_WINDOW)
        time.sleep(2)
    blocker.close()
    time.sleep(1)
    owners_post = owners_json()

    result = {
        'purpose': 'E34 RED 先证：端口被占（占口器=23333）时 B 实例顺延链行为（修复前）',
        'window_s': WINDOW_S,
        'b_user_data': B_USER_DATA,
        'npm_pid': dev.pid,
        'dev_exit_rc': dev.returncode,
        'samples_first10': samples[:10],
        'samples_last10': samples[-10:],
        'saw_23334_listening': saw_23334,
        'owners_at_end': owners_end,
        'owners_after_cleanup': owners_post,
        'b_disk_cache_before': disk_cache_before,
        'b_disk_cache_after': disk_cache_after,
        'log_anchors': anchors,
        'assertion': '23334 LISTENING with electron owner (B survives on fallback port)',
        'assertion_pass': assertion_pass,
        'expected': 'FAIL (RED) —— D1: setPort dispatch 在渲染层就绪前 10s 超时 -> stop 顺延 listener -> B API server 死亡',
    }
    with open(RESULT, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: result[k] for k in
                      ('saw_23334_listening', 'owners_at_end', 'assertion_pass',
                       'b_disk_cache_after')}, ensure_ascii=False, indent=2), flush=True)
    print(f'[red] anchors ({len(anchors)} lines):', flush=True)
    for a in anchors[-14:]:
        print('   ', a, flush=True)
    print(f'[red] result -> {RESULT}', flush=True)
    # RED 期望 assertion_pass=False；若 True 说明 D1 未复现，须回到勘察
    return 0 if not assertion_pass else 2


if __name__ == '__main__':
    sys.exit(main())
