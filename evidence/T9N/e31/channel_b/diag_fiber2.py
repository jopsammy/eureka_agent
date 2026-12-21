# -*- coding: utf-8 -*-
"""E31 通道 B 诊断·fiber 精确版：无截断全链扫 textarea→root，抓 props 含 isSendDisabled 的节点，
dump isSendDisabled / sendMessageShortcut / text / inputEmpty 等真值（区分 inputEmpty vs apiServer.enabled）。"""
import asyncio
import json
import time
from pathlib import Path

import requests
import websockets

OUT = Path(r'd:\eureka_agent\evidence\T9N\e31\channel_b\diag_fiber2.json')

JS = r"""(function(){
  var ta = document.querySelector('textarea');
  if (!ta) return { ta: false };
  var fk = Object.keys(ta).find(function(k){ return k.indexOf('__reactFiber$') === 0; });
  if (!fk) return { ta: true, fiber: false };
  var f = ta[fk];
  var all = [];
  var hops = 0;
  while (f && hops < 120) {
    var p = f.memoizedProps;
    if (p && typeof p === 'object' && !Array.isArray(p)) {
      if ('isSendDisabled' in p || 'isSendMessageDisabled' in p) {
        var snap = { hops: hops, typeName: (f.type && (f.type.displayName || f.type.name)) || (typeof f.type === 'string' ? f.type : 'anon'), props: {} };
        ['isSendDisabled', 'isSendMessageDisabled', 'sendMessageShortcut', 'text', 'inputEmpty', 'isLoading', 'isTranslating', 'placeholder'].forEach(function(k){
          if (k in p) {
            var v = p[k];
            if (v === null || typeof v !== 'object') snap.props[k] = v;
            else if (Array.isArray(v)) snap.props[k] = 'Array(' + v.length + ')';
            else snap.props[k] = String(v).slice(0, 50);
          }
        });
        all.push(snap);
      }
    }
    f = f.return; hops++;
  }
  return { ta: true, fiber: true, domValueLen: ta.value.length, sendNodes: all };
})()"""


async def main():
    ts = requests.get('http://127.0.0.1:9333/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in ts if t.get('type') == 'page' and '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=10 * 1024 * 1024) as ws:
        await ws.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate',
                                  'params': {'expression': JS, 'returnByValue': True}}))
        m = json.loads(await asyncio.wait_for(ws.recv(), 15))
        v = m.get('result', {}).get('result', {}).get('value')
        r = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'fiber2': v}
        OUT.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(v, ensure_ascii=False, indent=1)[:3000])


asyncio.run(main())
