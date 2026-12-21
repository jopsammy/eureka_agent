# -*- coding: utf-8 -*-
"""f13 T9-N6d：dev 精确重启（tree-kill npm 根 + 经 python subprocess 重起；循 T9-N6c 先例）。

- 先清理端口 5173 占用者的整棵 dev 树（npm 根 PID 由 ppid 链定位）；
- 桥（8770，python/start_dev 托管）不在本树内、不动；
- 重起 `npm run dev`（cwd=cherry），日志落 test_reports/dev_restart_t9n6d.log。
"""
import subprocess
import sys
import time

NODE = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe'
NPMCLI = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node_modules\npm\bin\npm-cli.js'
CHERRY = r'd:\eureka_agent\cherry-studio-v1.9'
LOG = r'd:\eureka_agent\test_reports\dev_restart_t9n6d.log'

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def ps(cmd):
    return subprocess.run(['powershell', '-NoProfile', '-Command', cmd],
                          capture_output=True, text=True, encoding='utf-8', errors='replace')


def find_dev_root():
    """定位 npm run dev 根：node.exe 且命令行含 npm-cli 且含 run dev。"""
    out = ps("Get-CimInstance Win32_Process -Filter \"Name='node.exe'\" | "
             "Select-Object ProcessId,ParentProcessId,CommandLine | ConvertTo-Json -Compress")
    import json
    try:
        rows = json.loads(out.stdout or '[]')
    except Exception:
        rows = []
    if isinstance(rows, dict):
        rows = [rows]
    cands = []
    for r in rows:
        cl = (r.get('CommandLine') or '')
        if 'npm-cli.js' in cl and 'run' in cl and 'dev' in cl:
            cands.append(r['ProcessId'])
    return cands


def main():
    roots = find_dev_root()
    print('dev root candidates:', roots)
    killed = []
    for pid in roots:
        p = ps(f"taskkill /PID {pid} /T /F")
        print('kill', pid, p.stdout.strip() or p.stderr.strip())
        killed.append(pid)
    time.sleep(4)
    # 兜底：残留 electron（dev 树）——仅在 5173 仍占用时按名清理
    still = ps("(Get-NetTCPConnection -State Listen -LocalPort 5173 -ErrorAction SilentlyContinue | "
               "Measure-Object).Count")
    if still.stdout.strip() not in ('0', ''):
        print('5173 still listening → 兜底 taskkill electron.exe')
        print(ps("taskkill /IM electron.exe /F").stdout.strip())
        time.sleep(3)
    logf = open(LOG, 'w', encoding='utf-8')
    p = subprocess.Popen([NODE, NPMCLI, 'run', 'dev'], cwd=CHERRY,
                         stdout=logf, stderr=subprocess.STDOUT, text=True,
                         encoding='utf-8', errors='replace',
                         creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    print(f"DEV_PID={p.pid}")
    print(f"killed_roots={killed}")


if __name__ == '__main__':
    main()
