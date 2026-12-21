# -*- coding: utf-8 -*-
"""f13 T9-P1 地真相探针：读运行中 dev renderer 的 redux-persist 状态。

目的（E35 判据地基）：
- 既有 profile 的 settings.topicPosition 到底是 'left' 还是 'right'？
- _persist.version 当前值？
- DOM 现状：会话栏（left sessions / right sessions）相对会话流的文档序？

只读，不改任何状态。输出落 evidence/T9N/p1/。
"""
import asyncio, json, sys, os
import requests, websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CDP = 'http://127.0.0.1:9333'
OUT = r'd:\eureka_agent\evidence\T9N\p1'

# 读 localStorage 中 persist:cherry-studio 的 topicPosition + _persist.version
PERSIST_JS = r"""(() => {
  const raw = localStorage.getItem('persist:cherry-studio');
  if (!raw) return { present: false };
  let outer;
  try { outer = JSON.parse(raw); } catch (e) { return { present: true, parseError: String(e) }; }
  let settings = null;
  try { settings = typeof outer.settings === 'string' ? JSON.parse(outer.settings) : outer.settings; } catch (e) {}
  let persist = null;
  try { persist = typeof outer._persist === 'string' ? JSON.parse(outer._persist) : outer._persist; } catch (e) {}
  return {
    present: true,
    topicPosition: settings ? settings.topicPosition : null,
    showAssistants: settings ? settings.showAssistants : null,
    showTopics: settings ? settings.showTopics : null,
    persistVersion: persist ? persist.version : null
  };
})()"""

# DOM 现状：找出会话栏与 IDE 面板相对会话流的文档序
DOM_JS = r"""(() => {
  const zones = Array.from(document.querySelectorAll('[data-workspace-zone]')).map(e => e.getAttribute('data-workspace-zone'));
  // 会话栏：cherry 左侧 tabs 含「会话」按钮 / 右侧 right-sessions key
  const sessionsTab = Array.from(document.querySelectorAll('button')).some(b => (b.textContent||'').includes('会话'));
  const rightSessions = !!document.querySelector('[key="right-sessions"]') ||
    Array.from(document.querySelectorAll('div')).some(d => (d.className||'').toString().includes('right-sessions'));
  const leftSidePanel = !!document.querySelector('#agent-page');
  // 会话流容器（消息区）——取 chat 输入框附近
  return { zones, sessionsTab, rightSessions, hasAgentPage: leftSidePanel };
})()"""

async def main():
    os.makedirs(OUT, exist_ok=True)
    targets = requests.get(f'{CDP}/json/list', timeout=5).json()
    pages = [t for t in targets if t.get('type') == 'page' and '5173' in t.get('url', '')]
    ws_url = pages[0]['webSocketDebuggerUrl']
    out = {'cdp_url': pages[0].get('url')}
    async with websockets.connect(ws_url, max_size=80 * 1024 * 1024) as ws:
        async def ev(expr, timeout=30):
            mid = int(asyncio.get_event_loop().time() * 1e6) % 2_000_000_000
            await ws.send(json.dumps({'id': mid, 'method': 'Runtime.evaluate',
                                      'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True}}))
            while True:
                m = json.loads(await asyncio.wait_for(ws.recv(), timeout + 15))
                if m.get('id') == mid:
                    det = m.get('result', {}).get('exceptionDetails')
                    if det:
                        return {'__error__': json.dumps(det, ensure_ascii=False)[:400]}
                    return m.get('result', {}).get('result', {}).get('value')
        out['persist'] = await ev(PERSIST_JS)
        out['dom'] = await ev(DOM_JS)
    with open(os.path.join(OUT, 'profile_ground_truth.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))

asyncio.run(main())
