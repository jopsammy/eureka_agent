# -*- coding: utf-8 -*-
"""E31 通道 B 诊断·persist 直读：settings.apiServer 持久化现值（判 persist-false vs 运行期翻转）+ 页面路由态。"""
import asyncio
import json
import time
from pathlib import Path

import requests
import websockets

OUT = Path(r'd:\eureka_agent\evidence\T9N\e31\channel_b\diag_persist.json')

JS = r"""(async () => {
  const out = { hash: location.hash };
  try {
    const raw = localStorage.getItem('persist:cherry-studio');
    if (raw) {
      const root = JSON.parse(raw);
      const settings = typeof root.settings === 'string' ? JSON.parse(root.settings) : root.settings;
      out.persistApiServer = settings && settings.apiServer ? settings.apiServer : null;
      out.persistKeys = Object.keys(root).slice(0, 15);
    } else { out.persist = 'NO persist:cherry-studio'; }
  } catch (e) { out.persistErr = String(e).slice(0, 120); }
  try {
    const st = await window.api.apiServer.getStatus();
    out.getStatus = { running: st && st.running, config: st && st.config ? { port: st.config.port, enabled: st.config.enabled } : null };
  } catch (e) { out.getStatusErr = String(e).slice(0, 120); }
  out.settingsPageMounted = !!document.querySelector('[class*="setting"]');
  return out;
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
        print(json.dumps(v, ensure_ascii=False, indent=1)[:1800])


asyncio.run(main())
