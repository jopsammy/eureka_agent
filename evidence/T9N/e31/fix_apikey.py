# -*- coding: utf-8 -*-
"""E31 修复动作：恢复 settings.apiServer.apiKey 为注入前原值（cs-sk-11afea77-…），
双写保险（dispatch + localStorage persist 修正）并验证。"""
import asyncio
import json
import sys
import time

import requests
import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ORIG_KEY = 'cs-sk-REDACTED'  # v2 第一轮 inject 读到的注入前原值（t9e31_live.json inject.origKey）

FIX = r"""((origKey) => {
  // ① redux 正式 action 还原内存态
  window.store.dispatch({ type: 'settings/setApiServerApiKey', payload: origKey });
  const mem = window.store.getState().settings.apiServer.apiKey;
  // ② persist 存储层双保险：扫描 localStorage 找含坏键的 persist 条目并修正
  const fixed = [];
  for (let i = 0; i < localStorage.length; i++) {
    const k = localStorage.key(i);
    const v = localStorage.getItem(k);
    if (v && v.includes('e31-invalid-key')) {
      const nv = v.split('e31-invalid-key-1790712' + String(780)).join(origKey);
      localStorage.setItem(k, v.includes(origKey) ? v : nv);
      fixed.push(k);
    }
  }
  return { memRestored: mem === origKey, persistKeysFixed: fixed, mem };
})"""


async def main():
    targets = requests.get('http://127.0.0.1:9333/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    out = {'ts': time.strftime('%Y-%m-%d %H:%M:%S')}
    async with websockets.connect(ws_url, max_size=10 * 1024 * 1024) as ws:
        async def ev(expr):
            mid = int(time.time() * 1000) % 99999
            await ws.send(json.dumps({'id': mid, 'method': 'Runtime.evaluate',
                                      'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True}}))
            while True:
                m = json.loads(await asyncio.wait_for(ws.recv(), 60))
                if m.get('id') == mid:
                    det = m.get('result', {}).get('exceptionDetails')
                    if det:
                        raise RuntimeError(json.dumps(det)[:200])
                    return m.get('result', {}).get('result', {}).get('value')

        out['fix'] = await ev(FIX + '(' + json.dumps(ORIG_KEY) + ')')
        # 验证：服务端列表端点以原 key 经渲染层 fetch（真实链路）恢复
        out['verify_list'] = await ev(r"""(async () => {
          try { const r = await fetch('/v1/agents', { headers: { Authorization: 'Bearer ' + window.store.getState().settings.apiServer.apiKey } });
                return { status: r.status, ok: r.ok }; } catch (e) { return { err: String(e).slice(0, 120) }; }
        })()""")
    with open(r'd:\eureka_agent\evidence\T9N\e31\apikey_restore.json', 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=1))


asyncio.run(main())
