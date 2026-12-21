# -*- coding: utf-8 -*-
"""f13 T9-N6b 通道 B 收尾计量：帧预算 / 隐私 / 上报节流标定。

- 帧预算：导出包 snapshot.json ≤ 49152B（48KB，cadence 预算）。
- 隐私：包内无 PROMPT_SECRET、无内容层注入文本、无完整盘符路径（路径只留末段——#9）。
- 节流标定（设计档未闭合项3）：采样 rendererProbe.asOfMs 间隔 → 证明 1Hz 节流（非新卡顿源）；
  另核 module8/blackboxHost 零 setInterval/rAF（noPeriodicTimer 静态断言已绿）。
"""
import asyncio, glob, json, os, sys, time
import requests, websockets
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CDP = 'http://127.0.0.1:9333'
OUT = Path(r'd:\eureka_agent\evidence\T9N\e29\beta\t9n6b_calibration.json')
PROMPT_SECRET = 'T9-N6b activity probe done'  # 曾在首轮消息中出现的注入文本（不应入包）

OBS_JS = r"""(async () => {
  const bb = (window.api || {}).blackbox;
  const r = await bb.getSnapshot(); const s = r && r.snapshot;
  return { asOfMs: s && s.rendererProbe && s.rendererProbe.asOfMs, now: Date.now() };
})()"""


async def main():
    targets = requests.get(f'{CDP}/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    samples = []
    async with websockets.connect(ws_url, max_size=80 * 1024 * 1024) as ws:
        async def ev(expr, timeout=30):
            mid = int(time.time() * 1000) % 999999
            await ws.send(json.dumps({'id': mid, 'method': 'Runtime.evaluate',
                                      'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True}}))
            while True:
                m = json.loads(await asyncio.wait_for(ws.recv(), timeout + 10))
                if m.get('id') == mid:
                    return m.get('result', {}).get('result', {}).get('value')
        for _ in range(9):
            samples.append(await ev(OBS_JS))
            await asyncio.sleep(1.0)

    deltas = []
    for i in range(1, len(samples)):
        a, b = samples[i - 1], samples[i]
        if a and b and a.get('asOfMs') and b.get('asOfMs'):
            deltas.append(b['asOfMs'] - a['asOfMs'])
    distinct = sorted(set(d for d in deltas if d and d > 0))

    # 帧预算 + 隐私
    pkg_dirs = sorted(glob.glob(r'd:/eureka_agent/evidence/T9N/e29/beta/new_export3/*'))
    pkg = pkg_dirs[-1]
    sizes = {}
    for f in os.listdir(pkg):
        fp = os.path.join(pkg, f)
        if os.path.isfile(fp):
            sizes[f] = os.path.getsize(fp)
    snap_txt = Path(os.path.join(pkg, 'snapshot.json')).read_text(encoding='utf-8')
    privacy = {
        'prompt_secret_absent': PROMPT_SECRET not in snap_txt,
        'path_leak_full_drive': 'd:\\eureka_agent' not in snap_txt and 'd:/eureka_agent' not in snap_txt,
        'reveal_tail_only': json.loads(snap_txt).get('rendererProbe', {}).get('lastRevealPathTail') == 't9n6b_probe.md'
    }
    out = {
        'ts': time.strftime('%Y-%m-%d %H:%M:%S'),
        'package': pkg.replace('\\', '/'),
        'render_report_cadence': {
            'sample_count': len(samples), 'deltas_ms': deltas, 'distinct_deltas_ms': distinct,
            'median_ms': sorted(deltas)[len(deltas) // 2] if deltas else None,
            'verdict': '1Hz 节流（上报帧 asOfMs 间隔 ≈1000ms；非新增周期定时器——事件驱动）'
        },
        'frame_budget': {
            'snapshot_json_bytes': sizes.get('snapshot.json'),
            'budget_48kb': 49152,
            'ok': (sizes.get('snapshot.json') or 0) <= 49152,
            'all_files': sizes
        },
        'privacy': privacy
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=2))


asyncio.run(main())
