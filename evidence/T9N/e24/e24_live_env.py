# -*- coding: utf-8 -*-
"""E24 现场器械自检 + 内核拉起（若未就绪）：
- CDP 连接渲染层 → 调 window.api.kernel.ensureReady()（复用 cherry 官方 spawn 路径，含 D9 旗标）
- 等内核 healthy(4096)
- 读 blackbox 快照 rendererProbe/turnTrace 键在位（E29-β 观测面前置）
产出 evidence/T9N/e24/e24_env.json。"""
import asyncio, json, sys, time, subprocess
from pathlib import Path
import requests, websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CDP = 'http://127.0.0.1:9333'
OUT = Path(r'd:\eureka_agent\evidence\T9N\e24\e24_env.json')

ENSURE_JS = r"""(async () => {
  try {
    const k = (window.api || {}).kernel;
    if (!k) return { ok:false, why:'no window.api.kernel' };
    const methods = Object.keys(k);
    if (typeof k.ensureReady !== 'function') return { ok:false, why:'no ensureReady', methods };
    const r = await k.ensureReady();
    return { ok:true, methods, result: r };
  } catch (e) { return { ok:false, why: String(e).slice(0,200) }; }
})()"""

SNAP_JS = r"""(async () => {
  const bb = (window.api || {}).blackbox;
  if (!bb || typeof bb.getSnapshot !== 'function') return { present:false, why:'no blackbox api' };
  const r = await bb.getSnapshot(); const s = r && r.snapshot;
  if (!s) return { present:true, why:'no snapshot' };
  const rp = s.rendererProbe || null;
  const tt = s.turnTrace || null;
  return { present:true, schemaVersion: s.meta && s.meta.schemaVersion,
           rpKeys: rp ? Object.keys(rp).sort() : [],
           rp: rp ? { asOfMs: rp.asOfMs, longTaskCount: rp.longTaskCount, longTaskMaxMs: rp.longTaskMaxMs,
                      elDelayP50Ms: rp.elDelayP50Ms, elDelayP99Ms: rp.elDelayP99Ms, pulseAgeMs: rp.pulseAgeMs,
                      activeSessionId: rp.activeSessionId, messageCount: rp.messageCount, reportAgeMs: rp.reportAgeMs } : null,
           ttKeys: tt ? Object.keys(tt) : [], ttTurns: tt ? (tt.turns||[]).length : null,
           et: s.eventTail ? { seqCursor: s.eventTail.seqCursor, channelAlive: s.eventTail.channelAlive,
                               firstSeq: s.eventTail.firstSeq, droppedCount: s.eventTail.droppedCount,
                               suppressedCount: s.eventTail.suppressedCount, aggregatedCount: s.eventTail.aggregatedCount } : null,
           nav: { timeOrigin: performance.timeOrigin } };
})()"""


def save(o):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(o, ensure_ascii=False, indent=2), encoding='utf-8')


async def ev(ws, expr, timeout=90):
    mid = int(time.time() * 1000) % 999999
    await ws.send(json.dumps({'id': mid, 'method': 'Runtime.evaluate',
                              'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True}}))
    while True:
        m = json.loads(await asyncio.wait_for(ws.recv(), timeout + 20))
        if m.get('id') == mid:
            det = m.get('result', {}).get('exceptionDetails')
            if det:
                raise RuntimeError('JS: ' + json.dumps(det, ensure_ascii=False)[:300])
            return m.get('result', {}).get('result', {}).get('value')


async def main():
    r = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'cdp': CDP}
    save(r)
    targets = requests.get(f'{CDP}/json/list', timeout=5).json()
    pages = [t for t in targets if t.get('type') == 'page']
    r['pages'] = [{'url': t.get('url'), 'title': t.get('title')} for t in pages]
    ws_url = next(t['webSocketDebuggerUrl'] for t in pages if '5173' in t.get('url', ''))
    save(r)
    async with websockets.connect(ws_url, max_size=80 * 1024 * 1024) as ws:
        await ev(ws, "(() => { if (!location.hash.startsWith('#/agents')) location.hash = '#/agents'; return location.hash; })()")
        await asyncio.sleep(6)
        r['ensure'] = await ev(ws, ENSURE_JS, timeout=120)
        save(r)
        # 等 4096 healthy（最多 60s）
        healthy = False
        for _ in range(20):
            try:
                h = requests.get('http://127.0.0.1:4096/api/health', timeout=3)
                if h.status_code < 500:
                    healthy = True
                    break
            except Exception:
                pass
            await asyncio.sleep(3)
        r['kernel_healthy'] = healthy
        save(r)
        await asyncio.sleep(3)
        r['snapshot'] = await ev(ws, SNAP_JS, timeout=120)
        r['cdp_alive_after'] = requests.get(f'{CDP}/json/version', timeout=5).status_code == 200
        save(r)
        print(json.dumps({'ensure': r['ensure'], 'kernel_healthy': healthy,
                          'rpKeys': (r['snapshot'] or {}).get('rpKeys'),
                          'ttTurns': (r['snapshot'] or {}).get('ttTurns'),
                          'et': (r['snapshot'] or {}).get('et')}, ensure_ascii=False, indent=2))


asyncio.run(main())
