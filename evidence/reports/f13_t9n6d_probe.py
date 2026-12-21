# -*- coding: utf-8 -*-
"""f13 T9-N6d 环境探针：找「新建会话」按钮 + 读 store（activeAgentId / apiServer / 会话）+ 当前 rendererProbe 键。"""
import asyncio, json, sys, time
import requests, websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CDP = 'http://127.0.0.1:9333'

PROBE_JS = r"""(async () => {
  const st = (window.store && window.store.getState) ? window.store.getState() : null;
  const out = { hasStore: !!st };
  if (st) {
    out.chat = { activeAgentId: st.runtime.chat.activeAgentId, activeSessionIdMap: st.runtime.chat.activeSessionIdMap };
    out.apiServer = st.settings && st.settings.apiServer ? { host: st.settings.apiServer.host, port: st.settings.apiServer.port, hasKey: !!st.settings.apiServer.apiKey } : null;
    out.u6Node = { order: st.u6Adjudication.order.length, centerBySession: st.u6Adjudication.centerLevelBySessionId || null };
    const chat = st.runtime.chat; const ag = chat.activeAgentId;
    const sid = ag ? (chat.activeSessionIdMap[ag] || null) : null;
    const topic = sid ? ('agent-session:' + sid) : null;
    out.activeSessionId = sid;
    out.messageKeys = Object.keys(st.messages.messageIdsByTopic || {}).slice(0, 5);
    out.activeTopicKeyPresent = topic ? (topic in (st.messages.messageIdsByTopic || {})) : null;
    out.activeTopicCount = topic ? (((st.messages.messageIdsByTopic || {})[topic] || []).length) : null;
  }
  try {
    const bb = (window.api || {}).blackbox;
    if (bb && bb.getSnapshot) {
      const r = await bb.getSnapshot(); const s = r && r.snapshot; const rp = s && s.rendererProbe;
      out.rp = rp ? { activeSessionId: rp.activeSessionId, messageCount: rp.messageCount,
                      historyUnavailableBannerPresent: rp.historyUnavailableBannerPresent, u6Card: rp.u6Card } : null;
      out.rpKeys = rp ? Object.keys(rp).sort() : [];
    }
  } catch (e) { out.rpErr = String(e).slice(0, 120); }
  out.path = location.pathname + location.hash;
  out.bannerPresent = !!document.querySelector('[data-testid="history-unavailable-banner"]');
  out.u6CenterPresent = !!document.querySelector('[data-testid="u6-adjudication-center"]');
  out.navbar = !!document.querySelector('.agent-navbar');
  return out;
})()"""


async def main():
    targets = requests.get(f'{CDP}/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=80 * 1024 * 1024) as ws:
        async def ev(expr, timeout=60):
            mid = int(time.time() * 1000) % 999999
            await ws.send(json.dumps({'id': mid, 'method': 'Runtime.evaluate',
                                      'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True}}))
            while True:
                m = json.loads(await asyncio.wait_for(ws.recv(), timeout + 15))
                if m.get('id') == mid:
                    det = m.get('result', {}).get('exceptionDetails')
                    if det:
                        raise RuntimeError('JS: ' + json.dumps(det, ensure_ascii=False)[:400])
                    return m.get('result', {}).get('result', {}).get('value')
        out = await ev(PROBE_JS)
        print(json.dumps(out, ensure_ascii=False, indent=2))


asyncio.run(main())
