# -*- coding: utf-8 -*-
"""补采：reveal 收敛窗后 monaco 是否最终挂载（E25b 复验证据完整性补充）。"""
import asyncio
import json
import sys
import time

import requests
import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CDP = 'http://127.0.0.1:9333'

JS = """((t) => {
  const tree = document.querySelector('[data-testid=ide-panel-tree]');
  if (!tree) return { tree: false };
  for (const el of tree.querySelectorAll('[data-path]')) {
    const p = (el.getAttribute('data-path') || '').toLowerCase();
    if (p.endsWith(t)) {
      const w = el.closest('.ant-tree-node-content-wrapper');
      const r = el.getBoundingClientRect(), tr = tree.getBoundingClientRect();
      const tb = document.querySelector('[data-testid=ide-panel-editor-toolbar]');
      return { tree: true, node: true, nodePath: el.getAttribute('data-path'),
               selected: !!(w && w.classList.contains('ant-tree-node-selected')),
               inView: r.bottom > tr.top && r.top < tr.bottom,
               editorPath: tb ? tb.getAttribute('data-path') : null,
               ideMonaco: !!document.querySelector('.monaco-editor'),
               atMs: Date.now() };
    }
  }
  return { tree: true, node: false };
})"""


async def main():
    targets = requests.get(f'{CDP}/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=80 * 1024 * 1024) as ws:
        async def ev(expr):
            mid = int(time.time() * 1000) % 999999
            await ws.send(json.dumps({'id': mid, 'method': 'Runtime.evaluate',
                                      'params': {'expression': expr, 'returnByValue': True}}))
            while True:
                m = json.loads(await asyncio.wait_for(ws.recv(), 45))
                if m.get('id') == mid:
                    return m.get('result', {}).get('result', {}).get('value')
        r = await ev(JS + '(' + json.dumps('e25b2_probe.md') + ')')
        print(json.dumps(r, ensure_ascii=False))


asyncio.run(main())
