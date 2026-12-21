# -*- coding: utf-8 -*-
"""E31 通道 B 诊断·fiber 态直读：从 textarea React fiber 向上扫，读 InputbarCore/AgentSessionInputbar
真实 props（isSendDisabled/text/inputEmpty/apiServer）——区分 inputEmpty(state 未接住) vs apiServer.enabled=false。"""
import asyncio
import json
import time
from pathlib import Path

import requests
import websockets

OUT = Path(r'd:\eureka_agent\evidence\T9N\e31\channel_b\diag_fiber.json')

JS = r"""(function(){
  var ta = document.querySelector('textarea');
  if (!ta) return { ta: false };
  var fk = Object.keys(ta).find(function(k){ return k.indexOf('__reactFiber$') === 0; });
  if (!fk) return { ta: true, fiber: false };
  var f = ta[fk];
  var hits = [];
  var hops = 0;
  while (f && hops < 80) {
    var p = f.memoizedProps;
    if (p && typeof p === 'object') {
      var keys = Object.keys(p);
      var interesting = keys.filter(function(k){
        return /send|disabled|text|input|apiServer|compos/i.test(k);
      });
      if (interesting.length) {
        var snap = {};
        interesting.forEach(function(k){
          var v = p[k];
          if (v === null || typeof v !== 'object') { snap[k] = v; }
          else if (Array.isArray(v)) { snap[k] = 'Array(' + v.length + ')'; }
          else if (k === 'apiServer') { snap[k] = { enabled: v.enabled, port: v.port }; }
          else { snap[k] = String(v).slice(0, 40); }
        });
        hits.push({ hops: hops, name: (f.type && (f.type.displayName || f.type.name)) || (typeof f.type === 'string' ? f.type : 'anon'), props: snap });
      }
    }
    f = f.return; hops++;
  }
  var domValue = ta.value;
  return { ta: true, fiber: true, domValueLen: domValue.length, domValueHead: domValue.slice(0, 20), hits: hits.slice(0, 8) };
})()"""


async def main():
    ts = requests.get('http://127.0.0.1:9333/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in ts if t.get('type') == 'page' and '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=10 * 1024 * 1024) as ws:
        await ws.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate',
                                  'params': {'expression': JS, 'returnByValue': True}}))
        m = json.loads(await asyncio.wait_for(ws.recv(), 15))
        v = m.get('result', {}).get('result', {}).get('value')
        det = m.get('result', {}).get('exceptionDetails')
        r = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'fiber': v, 'exc': det}
        OUT.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(v, ensure_ascii=False, indent=1)[:3500])


asyncio.run(main())
