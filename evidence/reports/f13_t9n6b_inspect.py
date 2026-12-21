# -*- coding: utf-8 -*-
"""f13 T9-N6b 活测失败勘察 v2：定位含 t9n6b_probe 的 DOM 节点形态（是否 role=link）。"""
import asyncio, json, sys, time
import requests, websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CDP = 'http://127.0.0.1:9333'

JS = r"""(() => {
  const out = [];
  const walk = (el) => {
    if (!el || el.nodeType !== 1) return;
    const t = el.textContent || '';
    if (t.includes('t9n6b_probe') && t.length < 400) {
      out.push({ tag: el.tagName.toLowerCase(), role: el.getAttribute('role'), cls: (el.className||'').toString().slice(0,80),
                 text: t.trim().slice(0,120), kids: el.children.length });
    }
    if (out.length > 60) return;
    for (const c of el.children) walk(c);
  };
  walk(document.body);
  const clickable = Array.from(document.querySelectorAll('[role=link]')).map(e => (e.textContent||'').trim().slice(0,100));
  return { matches: out.slice(0, 40), roleLinkCount: clickable.length, roleLinks: clickable,
           editToolPresent: !!document.body.innerText.match(/edit\s*工具/),
           collapseItems: document.querySelectorAll('.ant-collapse-item').length };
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
