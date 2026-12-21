# -*- coding: utf-8 -*-
"""E31 通道 B 诊断·textarea 多实例排查：querySelector('textarea') 是否拿错目标。"""
import asyncio
import json
import time
from pathlib import Path

import requests
import websockets

OUT = Path(r'd:\eureka_agent\evidence\T9N\e31\channel_b\diag_textareas.json')

JS = r"""(function(){
  var tas = document.querySelectorAll('textarea');
  var out = [];
  for (var i = 0; i < tas.length; i++) {
    var t = tas[i];
    var r = t.getBoundingClientRect();
    // 找最近的带 class 的祖先作位置线索
    var a = t, cls = '';
    for (var j = 0; j < 6 && a; j++) { a = a.parentElement; if (a && a.className && String(a.className).indexOf('inputbar') >= 0) { cls = String(a.className).slice(0, 60); break; } }
    out.push({
      i: i,
      placeholder: (t.placeholder || '').slice(0, 40),
      valueLen: (t.value || '').length,
      valueHead: (t.value || '').slice(0, 16),
      disabled: t.disabled,
      inInputbarCls: cls || null,
      rect: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) },
      visible: r.width > 0 && r.height > 0
    });
  }
  return { count: tas.length, textareas: out };
})()"""


async def main():
    ts = requests.get('http://127.0.0.1:9333/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in ts if t.get('type') == 'page' and '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=10 * 1024 * 1024) as ws:
        await ws.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate',
                                  'params': {'expression': JS, 'returnByValue': True}}))
        m = json.loads(await asyncio.wait_for(ws.recv(), 15))
        v = m.get('result', {}).get('result', {}).get('value')
        r = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'scan': v}
        OUT.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(v, ensure_ascii=False, indent=1)[:2500])


asyncio.run(main())
