# -*- coding: utf-8 -*-
"""D2 单发 reload 工具（CDP 9366 / vite 5206；发送 reload 后等 8s 退出）。"""
import asyncio
import json
import time
import urllib.request

CDP = 'http://127.0.0.1:9366'
TOKEN = '127.0.0.1:5206'


def targets():
    return json.load(urllib.request.urlopen(CDP + '/json/list', timeout=5))


def page():
    ps = [t for t in targets() if t.get('type') == 'page' and TOKEN in (t.get('url') or '')]
    return ps[0] if ps else None


def ev(ws, expr, timeout=20):
    import websockets

    async def _run():
        async with websockets.connect(ws, max_size=1 << 24, open_timeout=10) as s:
            await s.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate',
                                     'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True}}))
            dl = time.time() + timeout
            while True:
                r = json.loads(await asyncio.wait_for(s.recv(), timeout=max(0.5, dl - time.time())))
                if r.get('id') == 1:
                    res = r.get('result', {})
                    if 'exceptionDetails' in res:
                        raise RuntimeError(str(res['exceptionDetails'])[:200])
                    return res.get('result', {}).get('value')

    return asyncio.run(_run())


t = page()
if not t:
    print('NO_TARGET')
    raise SystemExit(2)
print('reload ->', ev(t['webSocketDebuggerUrl'], "(() => { location.reload(); return 'RELOAD_SENT'; })()"))
time.sleep(8)
print('after-8s target present:', bool(page()))
