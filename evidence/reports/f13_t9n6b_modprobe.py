# -*- coding: utf-8 -*-
"""f13 T9-N6b 备选真实 reveal 触发：取应用同实例的模块8 store → requestJump（程序化真实触达链）。"""
import asyncio, json, sys, time
import requests, websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CDP = 'http://127.0.0.1:9333'

JS = r"""(async () => {
  const cands = [
    '/@fs/D:/eureka_agent/modules/模块8_IDE协同面/dist/index.js',
    '/@fs/d:/eureka_agent/modules/模块8_IDE协同面/dist/index.js',
    '/@id/@ide-panel'
  ];
  let mod = null, url = null;
  for (const u of cands) {
    try { const m = await import(u); if (m && m.ideActivityProbe && m.idePanelStore) { mod = m; url = u; break; } }
    catch (e) { }
  }
  if (!mod) return { got: false, tried: cands };
  const before = mod.ideActivityProbe.snapshot();
  return { got: true, url, before, hasRequestJump: typeof mod.idePanelStore.requestJump === 'function' };
})()"""

async def main():
    targets = requests.get(f'{CDP}/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=80 * 1024 * 1024) as ws:
        async def ev(expr, timeout=60):
            mid = int(time.time() * 1000) % 999999
            await ws.send(json.dumps({'id': mid, 'method': 'Runtime.evaluate',
                                      'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True}}))
            while True:
                m = json.loads(await asyncio.wait_for(ws.recv(), timeout + 15))
                if m.get('id') == mid:
                    det = m.get('result', {}).get('exceptionDetails')
                    if det: raise RuntimeError('JS: ' + json.dumps(det, ensure_ascii=False)[:300])
                    return m.get('result', {}).get('result', {}).get('value')
        print(json.dumps(await ev(JS), ensure_ascii=False, indent=2))

asyncio.run(main())
