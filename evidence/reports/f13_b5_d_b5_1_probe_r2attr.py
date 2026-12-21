# -*- coding: utf-8 -*-
"""D-B5-1 r2 对账分歧逐条归因：store 挂载 vs displayMessages（首屏5条）边界。"""
import asyncio
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

import websockets  # noqa: E402

from test_reports.f13_b4_lib import cdp_page  # noqa: E402

PROBE = r"""
(() => {
  const rootEl = document.getElementById('root');
  const fkey = Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
  let f = rootEl[fkey];
  let store = null;
  let hop = 0;
  while (f && hop < 6000 && !store) {
    if (f.memoizedProps && f.memoizedProps.store && typeof f.memoizedProps.store.getState === 'function') { store = f.memoizedProps.store; break; }
    f = f.child !== null && f.child !== undefined ? f.child : (f.sibling !== null && f.sibling !== undefined ? f.sibling : (f.return ? f.return.sibling : null));
    hop++;
  }
  if (!store) return JSON.stringify({ err: 'no store' });
  const s = store.getState();
  const tk = Object.keys(s.messages.messageIdsByTopic).find(k => k.includes('session_1790141007255'));
  const ids = s.messages.messageIdsByTopic[tk] || [];
  const last14 = ids.slice(-14).map(id => {
    const m = s.messages.entities[id];
    if (!m) return { id: id.slice(0,12), missing: true };
    const subs = (m.blocks || []).filter(bid => {
      const b = s.messageBlocks.entities[bid];
      return b && b.type === 'subagent';
    });
    return { id: id.slice(0,14), role: m.role, created: m.createdAt,
      hasSub: subs.length, subIds: subs.map(x => x.slice(0,8)) };
  });
  // DOM 里的块（首屏）是哪个块 id——从 DOM 元素反查 React fiber 的 props.block.id
  const domBlocks = [...document.querySelectorAll('.gov-block--delegated-block')].map(el => {
    const fk = Object.keys(el).find(k => k.startsWith('__reactFiber$'));
    let fid = el[fk]; let bid = null; let h = 0;
    while (fid && h < 8) {
      const p = fid.memoizedProps;
      if (p && p.block && p.block.id) { bid = String(p.block.id).slice(0,8); break; }
      fid = fid.return; h++;
    }
    return { domBlock: bid };
  });
  return JSON.stringify({ topicMsgs: ids.length, last14, domBlocks });
})()"""


async def main():
    page = cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": PROBE, "awaitPromise": True, "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                print(msg["result"]["result"]["value"])
                return

asyncio.run(main())
