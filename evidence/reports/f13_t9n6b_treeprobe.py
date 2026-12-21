# -*- coding: utf-8 -*-
"""f13 T9-N6b IDE 面板树勘察：roots / data-path 命中 / 目标节点。"""
import asyncio, json, sys, time
import requests, websockets
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CDP = 'http://127.0.0.1:9333'
JS = r"""(() => {
  const tree = document.querySelector('[data-testid=ide-panel-tree]');
  const paths = tree ? Array.from(tree.querySelectorAll('[data-path]')).map(e => e.getAttribute('data-path')) : [];
  const hit = paths.filter(p => /t9n6b_probe/i.test(p));
  const roots = Array.from(document.querySelectorAll('[data-testid=ide-panel-tree-root]')).map(e => e.getAttribute('data-root'));
  const expanded = Array.from(document.querySelectorAll('.ant-tree-treenode-switcher-open')).length;
  const selected = Array.from(document.querySelectorAll('.ant-tree-node-selected')).map(e => (e.textContent||'').trim().slice(0,60));
  const toolbar = document.querySelector('[data-testid=ide-panel-editor-toolbar]');
  return { idePanel: !!document.querySelector('[data-testid=ide-panel]'), treePresent: !!tree,
           pathCount: paths.length, hit, roots, expandedCount: expanded, selected,
           editorPath: toolbar ? toolbar.getAttribute('data-path') : null };
})()"""
async def main():
    targets = requests.get(f'{CDP}/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=80*1024*1024) as ws:
        async def ev(expr, timeout=60):
            mid = int(time.time()*1000) % 999999
            await ws.send(json.dumps({'id': mid, 'method': 'Runtime.evaluate', 'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True}}))
            while True:
                m = json.loads(await asyncio.wait_for(ws.recv(), timeout+15))
                if m.get('id') == mid:
                    det = m.get('result', {}).get('exceptionDetails')
                    if det: raise RuntimeError('JS: ' + json.dumps(det, ensure_ascii=False)[:300])
                    return m.get('result', {}).get('result', {}).get('value')
        print(json.dumps(await ev(JS), ensure_ascii=False, indent=2))
asyncio.run(main())
