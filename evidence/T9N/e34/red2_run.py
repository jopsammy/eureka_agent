# -*- coding: utf-8 -*-
"""E34 RED r2（r1 归因修正后的精确注入）：预置 B disk-cache(enabled:true, port:23333)
——「配置过的第二实例」真实多开形态 → fallback load enabled=true → shouldStart=true →
start() → 23333 被占口器占 → EADDRINUSE → 顺延 23334 绑定成功 →
config.setPort(23334) → reduxService.dispatch → waitForStoreReady 10s 超时抛错（D1 断点）→
server.ts T-15A 路径 stop 顺延 listener + throw → index.ts:270 吞错 → B API server 死亡。

r1 教训（登记）：全新 userData（enabled:false 诚实缺省）+ bootstrap select 超时链耗尽 →
shouldStart=false → start 未调用 → FAIL 无法归因 D1（Guardrail ④ 回到注入设计）。

窗口标定：240s = r1 实测 B 渲染层 150s 仍未 ready（独立 userData 首启 vite 冷启动慢，
含 deps 预构建）→ 预算放宽至 240s；D1 断点（顺延→dispatch 10s 超时）发生在 started 行
后即时，采样 3s 粒度可捕 23334 短暂 LISTENING。

RED 断言（反事实，预期 FAIL）：窗口内 23334 出现 LISTENING 且结束态 owner 为 B electron。
产出：red2_result.json / red2_b_dev.log / red2_bridge.log
"""
import json
import os
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
CHERRY_DIR = os.path.join(ROOT, 'cherry-studio-v1.9')
MODULES_DIR = os.path.join(ROOT, 'modules')
NODE = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe'
NPMCLI = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node_modules\npm\bin\npm-cli.js'
B_USER_DATA = os.path.join(ROOT, 'test_reports', 'e34_B_userData')
B_LOG = os.path.join(HERE, 'red2_b_dev.log')
BRIDGE_LOG = os.path.join(HERE, 'red2_bridge.log')
RESULT = os.path.join(HERE, 'red2_result.json')
WINDOW_S = 240  # 标定见 docstring
_NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0

B_DISK_CACHE = {
    "enabled": True, "port": 23333, "host": "127.0.0.1",
    "apiKey": "cs-sk-REDACTED"
}


def port_listening(port):
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=0.3):
            return True
    except OSError:
        return False


def http_ok(url, timeout_s=3):
    import urllib.request
    try:
        with urllib.request.urlopen(url, timeout=timeout_s) as r:
            return r.status < 500
    except Exception:
        return False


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
        result = []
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
            result.append({'port': r.get('LocalPort'), 'pid': pid, 'proc': pname})
        return result
    except Exception as e:
        return [{'error': str(e)}]


def read_disk_cache():
    p = os.path.join(B_USER_DATA, 'api-server-config-cache.json')
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def log_anchors():
    keys = ['Port in use, trying next port', 'API server started', 'fallback port',
            'Failed to dispatch', 'Post-listen step failed', 'Failed to check/start API server',
            'Timeout waiting for Redux', 'Redux store not ready', 'reevaluat',
            'restarting with healed', 'API server stopped']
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
    # 预置 B disk-cache：配置过的第二实例形态（enabled=true, port=23333）
    with open(os.path.join(B_USER_DATA, 'api-server-config-cache.json'), 'w',
              encoding='utf-8') as f:
        json.dump(B_DISK_CACHE, f)

    # 起桥（8770，去 GES 噪声；多开真实形态桥共享）
    benv = dict(os.environ)
    benv['PYTHONPATH'] = MODULES_DIR
    blf = open(BRIDGE_LOG, 'w', encoding='utf-8')
    bridge = subprocess.Popen(
        [sys.executable, '-m', '模块0_核适配层.u0_http_bridge'],
        cwd=os.path.join(MODULES_DIR, '模块0_核适配层'), env=benv,
        stdout=blf, stderr=subprocess.STDOUT, creationflags=_NO_WINDOW)
    print(f'[red2] bridge spawned pid={bridge.pid}', flush=True)
    for _ in range(30):
        if http_ok('http://127.0.0.1:8770/healthz'):
            break
        time.sleep(0.5)

    blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    blocker.bind(('127.0.0.1', 23333))
    blocker.listen(8)
    print('[red2] blocker bound 127.0.0.1:23333 (preset disk-cache enabled=true)', flush=True)

    env = dict(os.environ)
    env['EUREKA_DEV_USER_DATA'] = B_USER_DATA
    with open(B_LOG, 'w', encoding='utf-8') as lf:
        dev = subprocess.Popen([NODE, NPMCLI, 'run', 'dev'], cwd=CHERRY_DIR,
                               stdout=lf, stderr=subprocess.STDOUT,
                               env=env, creationflags=_NO_WINDOW)
    print(f'[red2] B dev spawned npm pid={dev.pid}', flush=True)

    samples = []
    saw_23334 = False
    first_23334_t = None
    t0 = time.time()
    while time.time() - t0 < WINDOW_S:
        p34 = port_listening(23334)
        samples.append({'t': round(time.time() - t0, 1),
                        'p23333': port_listening(23333), 'p23334': p34})
        if p34 and not saw_23334:
            saw_23334 = True
            first_23334_t = round(time.time() - t0, 1)
        time.sleep(3)
        if dev.poll() is not None:
            print(f'[red2] B dev exited rc={dev.returncode}', flush=True)
            break

    owners_end = owners_json()
    anchors = log_anchors()

    owner_23334_electron = any(
        o.get('port') == 23334 and o.get('proc') == 'electron' for o in owners_end)
    # 反事实断言（预期 FAIL）：B 存活于备胎口
    assertion_pass = saw_23334 and owner_23334_electron

    if dev.poll() is None:
        subprocess.run(['taskkill', '/PID', str(dev.pid), '/T', '/F'],
                       capture_output=True, creationflags=_NO_WINDOW)
    bridge.terminate()
    blf.close()
    blocker.close()
    time.sleep(2)
    owners_post = owners_json()

    result = {
        'purpose': 'E34 RED r2：预置 disk-cache(enabled) + 占口 23333 → D1 断点（setPort dispatch 超时炸顺延）',
        'window_s': WINDOW_S,
        'b_disk_cache_preset': B_DISK_CACHE,
        'b_disk_cache_after': read_disk_cache(),
        'npm_pid': dev.pid,
        'dev_exit_rc': dev.returncode,
        'saw_23334_listening': saw_23334,
        'first_23334_at_s': first_23334_t,
        'samples_every10': samples[::10],
        'owners_at_end': owners_end,
        'owners_after_cleanup': owners_post,
        'log_anchors': anchors,
        'assertion': '23334 LISTENING with electron owner at end (B survives on fallback port)',
        'assertion_pass': assertion_pass,
        'expected': 'FAIL (RED) —— D1: 顺延绑定 23334 成功后 setPort dispatch 10s 超时 → stop listener → B API server 死亡',
    }
    with open(RESULT, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: result[k] for k in
                      ('saw_23334_listening', 'first_23334_at_s', 'owners_at_end',
                       'b_disk_cache_after', 'assertion_pass')}, ensure_ascii=False, indent=2),
          flush=True)
    print(f'[red2] anchors ({len(anchors)}):', flush=True)
    for a in anchors[-20:]:
        print('   ', a, flush=True)
    print(f'[red2] -> {RESULT}', flush=True)
    return 0 if not assertion_pass else 2


if __name__ == '__main__':
    sys.exit(main())
