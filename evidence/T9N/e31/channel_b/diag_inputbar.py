# -*- coding: utf-8 -*-
"""E31 通道 B 器械诊断（只读 DOM + 按钮态勘察）——定位「成功提交一次后合成 Enter 失效」的断因。

观测面：
  ① textarea：value（fill 是否被 React 接住）/ disabled / placeholder
  ② 输入区按钮群：text/aria-label/title/disabled——找发送按钮与「停止」按钮（stop 在场 = isGenerating 未复位证据）
  ③ 渲染层 console 无关；纯 DOM 快照，零注入零点击。
"""
import asyncio
import json
import sys
import time
from pathlib import Path

import requests
import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CDP = 'http://127.0.0.1:9333'
OUT = Path(r'd:\eureka_agent\evidence\T9N\e31\channel_b\diag_inputbar.json')

DIAG_JS = r"""(() => {
  const ta = document.querySelector('textarea');
  const btns = Array.from(document.querySelectorAll('button'));
  const describe = b => ({
    text: (b.textContent || '').trim().slice(0, 16),
    aria: b.getAttribute('aria-label'),
    title: b.getAttribute('title'),
    disabled: b.disabled,
    cls: (b.className || '').toString().replace(/\s+/g, ' ').slice(0, 80)
  });
  const inputArea = document.querySelector('[class*="inputbar"], [class*="input-bar"], footer');
  return {
    ts: Date.now(),
    textarea: ta ? {
      value_len: (ta.value || '').length,
      value_head: (ta.value || '').slice(0, 24),
      disabled: ta.disabled,
      readOnly: ta.readOnly,
      placeholder: (ta.placeholder || '').slice(0, 30)
    } : null,
    input_area_present: !!inputArea,
    input_area_cls: inputArea ? (inputArea.className || '').toString().replace(/\s+/g, ' ').slice(0, 120) : null,
    buttons: btns.map(describe).filter(x => (x.aria || x.title || x.text) && !x.disabled).slice(0, 30),
    buttons_disabled: btns.map(describe).filter(x => x.disabled).slice(0, 10)
  };
})()"""


async def main():
    targets = requests.get(f'{CDP}/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=80 * 1024 * 1024) as ws:
        mid = 0
        async def ev(expr):
            nonlocal mid
            mid += 1
            fut = asyncio.get_event_loop().create_future()
            await ws.send(json.dumps({'id': mid, 'method': 'Runtime.evaluate',
                                      'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True}}))
            m = await asyncio.wait_for(fut, 30)
            det = m.get('result', {}).get('exceptionDetails')
            if det:
                raise RuntimeError('JS: ' + json.dumps(det, ensure_ascii=False)[:300])
            return m.get('result', {}).get('result', {}).get('value')

        r = {'ts': time.strftime('%Y-%m-%d %H:%M:%S')}
        # 双时点采样（3s 间隔）观察态稳定性
        r['snapshot_1'] = await ev(DIAG_JS)
        await asyncio.sleep(3)
        r['snapshot_2'] = await ev(DIAG_JS)
        OUT.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(r, ensure_ascii=False, indent=2))


asyncio.run(main())
