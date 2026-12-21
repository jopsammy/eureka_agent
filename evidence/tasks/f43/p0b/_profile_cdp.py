# -*- coding: utf-8 -*-
"""f43 P0b · 诊断探针（非正式证据）：观察 renderer 真实首屏信号的 reason 时间线。

CDP 端口经 psutil 从 electron 进程 cmdline 的 --remote-debugging-port 发现（offset 无关）。
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import subprocess
import sys
import threading
import time

import psutil
import requests
import websockets

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_profile")
os.makedirs(OUT, exist_ok=True)

SNAP_JS = r"""
(() => {
  try {
    const s = window.__EUREKA_FIRST_SCREEN__ || null;
    const ta = document.querySelector('textarea');
    return {
      now: Math.round(performance.now()),
      hash: location.hash,
      readyState: document.readyState,
      home: !!document.querySelector('#home-page'),
      agent: !!document.querySelector('#agent-page'),
      hasTa: !!ta,
      st: s ? { ready: !!s.ready, reason: String(s.reason||''), hasInput: !!s.hasInput,
                lt: s.recentLongTaskMs, iv: s.inputVisibleMs, strict: !!s.strict,
                elapsed: Math.round(s.elapsedMs||0) } : null
    };
  } catch (e) { return { err: String(e) }; }
})()
"""


def find_cdp_port():
    for p in psutil.process_iter(['name', 'cmdline']):
        try:
            if p.info['name'] and 'electron' in p.info['name'].lower():
                cmd = ' '.join(p.info['cmdline'] or [])
                if 'cherry-studio-v1.9' in cmd:
                    m = re.search(r'--remote-debugging-port=(\d+)', cmd)
                    if m:
                        return int(m.group(1))
        except Exception:  # noqa: BLE001
            pass
    return None


def page_ws(port):
    try:
        for t in requests.get(f'http://127.0.0.1:{port}/json/list', timeout=1).json():
            u = t.get('url') or ''
            if t.get('type') == 'page' and '127.0.0.1:' in u and 'devtools' not in u:
                return t.get('webSocketDebuggerUrl')
    except Exception:  # noqa: BLE001
        return None
    return None


async def poll(stop_ev, out):
    ws = None
    port = None
    last = None
    while not stop_ev.is_set():
        try:
            if ws is None:
                port = port or find_cdp_port()
                if not port:
                    await asyncio.sleep(0.25)
                    continue
                url = page_ws(port)
                if not url:
                    await asyncio.sleep(0.25)
                    continue
                ws = await websockets.connect(url, max_size=8 * 1024 * 1024)
            await ws.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate',
                                      'params': {'expression': SNAP_JS, 'returnByValue': True}}))
            msg = json.loads(await asyncio.wait_for(ws.recv(), 4))
            val = (msg.get('result') or {}).get('result', {}).get('value')
            if isinstance(val, dict):
                val['ts'] = round(time.monotonic() - T0, 1)
                key = (val.get('readyState'), val.get('hash'), val.get('home'), val.get('agent'),
                       val.get('hasTa'), json.dumps(val.get('st'), sort_keys=True))
                if key != last:
                    out.append(val)
                    last = key
        except Exception:  # noqa: BLE001
            try:
                if ws:
                    await ws.close()
            except Exception:  # noqa: BLE001
                pass
            ws = None
            port = None
            await asyncio.sleep(0.3)
        await asyncio.sleep(0.3)


T0 = 0.0


def main():
    global T0
    T0 = time.monotonic()
    proc = subprocess.Popen(
        [sys.executable, os.path.join(ROOT, 'start_dev.py'), '--target', 'chatbox',
         '--detach', '--json', '--allow-no-provider', '--no-cui'],
        cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        encoding='utf-8', errors='replace', bufsize=1,
        creationflags=0x08000000 if os.name == 'nt' else 0)
    lines = []

    def reader():
        for ln in proc.stdout:
            lines.append({'ts': round(time.monotonic() - T0, 1), 'line': ln.rstrip()[:500]})

    threading.Thread(target=reader, daemon=True).start()
    stop_ev = threading.Event()
    snaps = []
    loop = asyncio.new_event_loop()
    threading.Thread(target=lambda: loop.run_until_complete(poll(stop_ev, snaps)), daemon=True).start()

    deadline = T0 + 150
    while proc.poll() is None and time.monotonic() < deadline:
        time.sleep(0.5)
    timed_out = proc.poll() is None
    stop_ev.set()
    time.sleep(0.5)
    try:
        subprocess.run([sys.executable, os.path.join(ROOT, 'start_dev.py'),
                        '--target', 'chatbox', '--stop', '--json'],
                       cwd=ROOT, capture_output=True, timeout=60,
                       creationflags=0x08000000 if os.name == 'nt' else 0)
    except Exception:  # noqa: BLE001
        pass

    path = os.path.join(OUT, 'profile_%s.json' % time.strftime('%Y%m%dT%H%M%S'))
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump({'proc_exit': proc.returncode, 'timed_out': timed_out,
                   'lines': lines, 'transitions': snaps}, fh, ensure_ascii=False, indent=2)
    print(json.dumps({'proc_exit': proc.returncode, 'timed_out': timed_out,
                      'n_transitions': len(snaps)}, ensure_ascii=False))
    for s in snaps:
        print(json.dumps(s, ensure_ascii=False))
    print('evidence:', path)


if __name__ == '__main__':
    main()
