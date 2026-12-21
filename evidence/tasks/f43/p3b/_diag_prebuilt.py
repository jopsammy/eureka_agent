# -*- coding: utf-8 -*-
"""f43 P3b DIAGNOSTIC (not formal evidence): prebuilt chatbox CDP timeline.

Launches prebuilt chatbox at offset 0, polls CDP :9333 to read
window.__EUREKA_FIRST_SCREEN__ + document state, records a timeline, then stops.
"""
from __future__ import annotations
import asyncio
import json
import os
import subprocess
import sys
import time

ROOT = r'D:\eureka_agent'
CDP = 9333
CREATE_NO_WINDOW = 0x08000000 if os.name == 'nt' else 0
OUT = os.path.join(ROOT, 'test_reports', 'f43', 'p3b', '_diag_prebuilt.log')
TIMELINE = os.path.join(ROOT, 'test_reports', 'f43', 'p3b', '_diag_timeline.json')

EXPR = ("(()=>{const s=window.__EUREKA_FIRST_SCREEN__;"
        "return {rs:document.readyState, href:location.href, title:document.title,"
        " first:(s?{ready:!!s.ready,reason:String(s.reason||'')}:null),"
        " body:(document.body?document.body.innerText.length:-1),"
        " root:(document.getElementById('root')?1:0)};})()")


def cdp_eval(timeout=2.0):
    import requests
    import websockets
    try:
        targets = requests.get('http://127.0.0.1:%d/json/list' % CDP, timeout=1.0).json()
    except Exception:
        return {'_err': 'no_cdp'}
    url = None
    tgt = None
    for t in targets:
        u = t.get('url') or ''
        if t.get('type') == 'page' and 'devtools' not in u:
            url = t.get('webSocketDebuggerUrl')
            tgt = u
            break
    if not url:
        return {'_err': 'no_page', 'n_targets': len(targets)}

    async def _go():
        ws = await websockets.connect(url, max_size=8 * 1024 * 1024)
        try:
            await ws.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate',
                                      'params': {'expression': EXPR, 'returnByValue': True}}))
            raw = await asyncio.wait_for(ws.recv(), timeout)
            return json.loads(raw)
        finally:
            await ws.close()

    try:
        msg = asyncio.run(_go())
        val = (msg.get('result') or {}).get('result', {}).get('value')
        if isinstance(val, dict):
            val['_tgt'] = tgt
            return val
        return {'_err': 'no_value', 'raw': str(msg)[:200]}
    except Exception as e:  # noqa: BLE001
        return {'_err': 'eval_err:%s' % e}


def main():
    env = dict(os.environ)
    env.pop('EUREKA_SPECTRUM_OFFSET', None)
    env['EUREKA_RENDERER'] = 'prebuilt'
    env['F43_CHATBOX_TAG'] = 'dev-default'
    logf = open(OUT, 'w', encoding='utf-8', errors='replace')
    t0 = time.monotonic()
    proc = subprocess.Popen(
        [sys.executable, os.path.join(ROOT, 'start_dev.py'), '--target', 'chatbox',
         '--renderer', 'prebuilt', '--detach', '--json', '--allow-no-provider', '--no-cui'],
        cwd=ROOT, env=env, stdout=logf, stderr=subprocess.STDOUT,
        creationflags=CREATE_NO_WINDOW)
    timeline = []
    last = None
    deadline = t0 + float(os.environ.get('DIAG_SECONDS', '165'))
    try:
        while time.monotonic() < deadline:
            r = cdp_eval()
            t = round(time.monotonic() - t0, 1)
            key = json.dumps({k: r.get(k) for k in ('rs', 'first', 'root', 'body', '_err')}, sort_keys=True)
            if key != last:
                entry = {'t': t, **{k: r.get(k) for k in ('rs', 'href', 'title', 'first', 'body', 'root', '_err', '_tgt')}}
                timeline.append(entry)
                print(json.dumps(entry, ensure_ascii=False))
                last = key
                fr = (r.get('first') or {}).get('ready') if isinstance(r.get('first'), dict) else None
                if fr:
                    print('[diag] READY at t=%.1fs' % t)
                    break
            time.sleep(1.2)
    finally:
        try:
            proc.wait(timeout=5)
        except Exception:
            pass
        subprocess.run([sys.executable, os.path.join(ROOT, 'start_dev.py'),
                        '--target', 'chatbox', '--stop', '--json'], cwd=ROOT, env=env,
                       capture_output=True, timeout=90, creationflags=CREATE_NO_WINDOW)
        logf.close()
    with open(TIMELINE, 'w', encoding='utf-8') as fh:
        json.dump(timeline, fh, ensure_ascii=False, indent=2)
    print('[diag] done, timeline entries=%d' % len(timeline))


if __name__ == '__main__':
    main()
