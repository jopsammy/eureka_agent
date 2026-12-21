# -*- coding: utf-8 -*-
"""E31 诊断：Inputbar 阻断源——topicLoading/delegated/streaming 三态直读。"""
import asyncio
import json
import sys
import time

import requests
import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

JS = r"""(() => {
  const st = window.store.getState();
  const chat = st.runtime.chat;
  const agentId = chat.activeAgentId;
  const sid = agentId ? (chat.activeSessionIdMap[agentId] || null) : null;
  const topicId = sid ? ('agent-session-' + sid) : null;
  const loadingMap = (st.newMessages && st.newMessages.topicLoading) || {};
  const msgs = st.messages;
  const ids = topicId && msgs.messageIdsByTopic ? (msgs.messageIdsByTopic[topicId] || []) : [];
  const ents = msgs.entities || {};
  const streaming = ids.map(i => ents[i]).filter(m => m && (m.status === 'processing' || m.status === 'pending'))
                       .map(m => ({ id: (m.id || '').slice(0, 14), askId: (m.askId || '').slice(0, 14) }));
  const delegated = (window.store.getState().messages ? [] : []);
  return { sid, topicId, topicLoading: topicId ? loadingMap[topicId] : null,
           loadingMapKeys: Object.keys(loadingMap).slice(0, 5),
           streamingCount: streaming.length, streaming: streaming.slice(0, 4),
           msgCount: ids.length };
})()"""


async def main():
    targets = requests.get('http://127.0.0.1:9333/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=10 * 1024 * 1024) as ws:
        mid = 3001
        await ws.send(json.dumps({'id': mid, 'method': 'Runtime.evaluate',
                                  'params': {'expression': JS, 'returnByValue': True, 'awaitPromise': True}}))
        while True:
            m = json.loads(await asyncio.wait_for(ws.recv(), 45))
            if m.get('id') == mid:
                det = m.get('result', {}).get('exceptionDetails')
                if det:
                    print('JS_ERR', json.dumps(det)[:300])
                    return
                print(json.dumps(m.get('result', {}).get('result', {}).get('value'), ensure_ascii=False, indent=1))
                return


asyncio.run(main())
