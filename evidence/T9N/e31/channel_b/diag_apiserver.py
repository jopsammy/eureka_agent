# -*- coding: utf-8 -*-
"""E31 通道 B 诊断·apiServer.enabled 归因探测：
  ① 「添加会话」元素态（createSessionDisabled = creatingSession || !apiServer.enabled——与 inputEmpty 无关）
  ② window.api.apiServer.getStatus() IPC 真值（主进程侧 running）
  ③ 发送钮 aria-disabled 复核
四象归因：addSession 禁用 + getStatus.running=true → apiServer.enabled=false 实锤（渲染层 store 与主进程分叉）。
"""
import asyncio
import json
import time
from pathlib import Path

import requests
import websockets

OUT = Path(r'd:\eureka_agent\evidence\T9N\e31\channel_b\diag_apiserver.json')

JS = r"""(async () => {
  const addBtnEl = Array.from(document.querySelectorAll('button, [role="button"], div, span'))
    .find(x => (x.textContent || '').trim() === '添加会话' && x.children.length === 0);
  let getStatus = null;
  try {
    const r = await window.api.apiServer.getStatus();
    getStatus = { running: r && r.running, port: r && r.port, keys: r ? Object.keys(r).slice(0, 10) : null };
  } catch (e) { getStatus = { err: String(e).slice(0, 120) }; }
  const sendIcon = document.querySelector('.icon-ic_send');
  return {
    addSession: addBtnEl ? { tag: addBtnEl.tagName, disabled: addBtnEl.disabled === undefined ? null : addBtnEl.disabled,
                             ariaDisabled: addBtnEl.getAttribute('aria-disabled'), cls: String(addBtnEl.className).slice(0, 50) }
                         : { present: false },
    sendIcon: sendIcon ? { ariaDisabled: sendIcon.getAttribute('aria-disabled'), cursor: window.getComputedStyle(sendIcon).cursor } : null,
    getStatus
  };
})()"""


async def main():
    ts = requests.get('http://127.0.0.1:9333/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in ts if t.get('type') == 'page' and '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=10 * 1024 * 1024) as ws:
        await ws.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate',
                                  'params': {'expression': JS, 'returnByValue': True, 'awaitPromise': True}}))
        m = json.loads(await asyncio.wait_for(ws.recv(), 20))
        v = m.get('result', {}).get('result', {}).get('value')
        r = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'probe': v}
        OUT.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(v, ensure_ascii=False, indent=1)[:1500])


asyncio.run(main())
