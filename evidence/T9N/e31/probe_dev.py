# -*- coding: utf-8 -*-
"""E31 通道 B 前置器械自检（I7 进程类）：dev 端口 owner 身份 + CDP 活性。"""
import json
import socket
import subprocess

PS = r'''
$pids = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique
foreach ($p in $pids) {
  $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$p"
  $parent = Get-CimInstance Win32_Process -Filter "ProcessId=$($proc.ParentProcessId)" -ErrorAction SilentlyContinue
  [PSCustomObject]@{
    pid = $p
    name = $proc.Name
    created = $proc.CreationDate
    parent = $proc.ParentProcessId
    parentName = $parent.Name
    cmd = ($proc.CommandLine -replace '\s+', ' ').Substring(0, [Math]::Min(220, $proc.CommandLine.Length))
  } | ConvertTo-Json -Compress
}
'''


def probe(port: int) -> str:
    s = socket.socket()
    s.settimeout(1.5)
    ok = s.connect_ex(('127.0.0.1', port)) == 0
    s.close()
    return 'OPEN' if ok else 'closed'


def main() -> int:
    r = subprocess.run(['powershell', '-NoProfile', '-Command', PS],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    print('--- 5173 owner ---')
    print(r.stdout.strip() or '(no listener)')
    print('--- ports ---')
    for p in (5173, 9333, 23333, 8770):
        print(p, probe(p))
    # CDP 活性（9333 = 渲染层调试口，按 N6d 先例）
    try:
        import urllib.request
        with urllib.request.urlopen('http://127.0.0.1:9333/json/version', timeout=2) as resp:
            body = resp.read().decode('utf-8', 'replace')
            print('--- CDP 9333 /json/version ---')
            print(body[:400])
    except Exception as e:  # noqa: BLE001
        print('CDP 9333 unreachable:', e)
    return 0


if __name__ == '__main__':
    main()
