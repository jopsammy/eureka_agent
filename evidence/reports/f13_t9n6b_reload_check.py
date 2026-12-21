# -*- coding: utf-8 -*-
"""f13 T9-N6b 快速自检：整页 reload 后确认 renderer 载新码（rendererProbe 含 P0-B 五指标键）。"""
import asyncio, json, sys, time
import requests, websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CDP = 'http://127.0.0.1:9333'

NAV_JS = "(() => { const n = performance.getEntriesByType('navigation')[0] || {}; return { timeOrigin: performance.timeOrigin, navType: n.type || null }; })()"
OBS_JS = """(async () => {
  const bb = (window.api || {}).blackbox;
  if (!bb) return { present: false };
  const r = await bb.getSnapshot(); const s = r && r.snapshot; if (!s) return { present: true, why: 'no snapshot' };
  const rp = s.rendererProbe || null;
  return { present: true, rpKeys: rp ? Object.keys(rp).sort() : [], rp,
           m8: (s.moduleMatrix.cells || []).filter(c => c.unitId === 'M8'),
           idePanelMd5: s.meta.distMd5.idePanel, blackboxMd5: s.meta.distMd5.blackbox,
           schemaVersion: s.meta.schemaVersion };
})()"""

async def main():
    targets = requests.get(f'{CDP}/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    out = {}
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
        out['nav_pre'] = await ev(NAV_JS)
        await ev("(() => { location.reload(); return true; })()")
        await asyncio.sleep(7)
        out['nav_post'] = None
        for _ in range(20):
            try:
                np = await ev(NAV_JS)
                if np and np.get('timeOrigin') != (out['nav_pre'] or {}).get('timeOrigin'):
                    out['nav_post'] = np; break
            except Exception:
                pass
            await asyncio.sleep(1)
        out['obs'] = await ev(OBS_JS, timeout=60)
    print(json.dumps(out, ensure_ascii=False, indent=2))

asyncio.run(main())
