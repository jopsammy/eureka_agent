# -*- coding: utf-8 -*-
"""E31 通道 B 器械诊断·二分定位：哪一步 DOM 求值卡死。"""
import asyncio
import json
import requests
import websockets

STEPS = [
    ('btn_count', 'document.querySelectorAll("button").length'),
    ('ta_present', '(function(){ var t = document.querySelector("textarea"); return !!t; })()'),
    ('ta_valuelen', '(function(){ var t = document.querySelector("textarea"); return t ? t.value.length : -1; })()'),
    ('footer_cls', '(function(){ var f = document.querySelector("footer"); return f ? String(f.className).slice(0, 100) : null; })()'),
    ('btn_first10', '(function(){ var bs = document.querySelectorAll("button"); var out = []; for (var i = 0; i < Math.min(10, bs.length); i++) { var b = bs[i]; out.push({ t: (b.textContent || "").trim().slice(0, 10), a: b.getAttribute("aria-label"), d: b.disabled }); } return out; })()'),
]


async def main():
    ts = requests.get('http://127.0.0.1:9333/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in ts if t.get('type') == 'page' and '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=10 * 1024 * 1024) as ws:
        for i, (name, expr) in enumerate(STEPS, 1):
            try:
                await ws.send(json.dumps({'id': i, 'method': 'Runtime.evaluate',
                                          'params': {'expression': expr, 'returnByValue': True}}))
                m = json.loads(await asyncio.wait_for(ws.recv(), 8))
                det = m.get('result', {}).get('exceptionDetails')
                v = m.get('result', {}).get('result', {}).get('value')
                print(f'{name} = {json.dumps(v, ensure_ascii=False)[:400]}' + (f'  [EXC: {json.dumps(det)[:150]}]' if det else ''))
            except Exception as e:
                print(f'{name} FAIL {type(e).__name__}')


asyncio.run(main())
