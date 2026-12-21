# -*- coding: utf-8 -*-
"""E31 通道 B 诊断·终验：textarea fiber 链上找 props 含 value/onChange 的节点，直读 text state 真值。"""
import asyncio
import json
import time
from pathlib import Path

import requests
import websockets

OUT = Path(r'd:\eureka_agent\evidence\T9N\e31\channel_b\diag_fiber_value.json')

JS = r"""(function(){
  var ta = document.querySelector('textarea');
  if (!ta) return { ta: false };
  var fk = Object.keys(ta).find(function(k){ return k.indexOf('__reactFiber$') === 0; });
  if (!fk) return { ta: true, fiber: false };
  var f = ta[fk];
  var hits = [];
  var hops = 0;
  while (f && hops < 40) {
    var p = f.memoizedProps;
    if (p && typeof p === 'object' && !Array.isArray(p) && ('value' in p || 'onChange' in p)) {
      hits.push({
        hops: hops,
        name: (f.type && (f.type.displayName || f.type.name)) || (typeof f.type === 'string' ? f.type : 'anon'),
        value: typeof p.value === 'string' ? { len: p.value.length, head: p.value.slice(0, 16) } : p.value === undefined ? '__undef__' : String(p.value).slice(0, 20),
        hasOnChange: typeof p.onChange === 'function',
        hasOnKeyDown: typeof p.onKeyDown === 'function',
        disabled: p.disabled === undefined ? '__undef__' : p.disabled
      });
    }
    f = f.return; hops++;
  }
  return { ta: true, domValueLen: ta.value.length, hits: hits };
})()"""


async def main():
    ts = requests.get('http://127.0.0.1:9333/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in ts if t.get('type') == 'page' and '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=10 * 1024 * 1024) as ws:
        await ws.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate',
                                  'params': {'expression': JS, 'returnByValue': True}}))
        m = json.loads(await asyncio.wait_for(ws.recv(), 15))
        v = m.get('result', {}).get('result', {}).get('value')
        r = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'fiberValue': v}
        OUT.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(v, ensure_ascii=False, indent=1)[:2000])


asyncio.run(main())
