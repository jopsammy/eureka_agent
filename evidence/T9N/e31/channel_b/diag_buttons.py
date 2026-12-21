# -*- coding: utf-8 -*-
"""E31 通道 B 诊断·全按钮清单：找发送/停止按钮形态（isStreaming 未复位的直接证据）。"""
import asyncio
import json
import time
from pathlib import Path

import requests
import websockets

OUT = Path(r'd:\eureka_agent\evidence\T9N\e31\channel_b\diag_buttons.json')

JS = r"""(function(){
  var bs = document.querySelectorAll("button");
  var out = [];
  for (var i = 0; i < bs.length; i++) {
    var b = bs[i];
    var svg = b.querySelector("svg");
    out.push({
      i: i,
      text: (b.textContent || "").trim().slice(0, 14),
      aria: b.getAttribute("aria-label"),
      title: b.getAttribute("title"),
      disabled: b.disabled,
      hasSvg: !!svg,
      svgHtml: svg ? svg.outerHTML.slice(0, 80) : null
    });
  }
  return out;
})()"""


async def main():
    ts = requests.get('http://127.0.0.1:9333/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in ts if t.get('type') == 'page' and '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=10 * 1024 * 1024) as ws:
        await ws.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate',
                                  'params': {'expression': JS, 'returnByValue': True}}))
        m = json.loads(await asyncio.wait_for(ws.recv(), 15))
        btns = m.get('result', {}).get('result', {}).get('value')
        r = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'buttons': btns}
        OUT.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding='utf-8')
        for b in btns or []:
            line = f"[{b['i']:02d}] text={b['text']!r} aria={b['aria']!r} title={b['title']!r} disabled={b['disabled']} svg={b['hasSvg']}"
            print(line)


asyncio.run(main())
