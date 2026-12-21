# -*- coding: utf-8 -*-
"""D-B5-1 探针14：store 全量消息扫描——subagent 块 id 的挂载分布 + 块实体 messageId 字段。"""
import asyncio
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import cdp_eval  # noqa: E402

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
  // 全扫：哪些消息的 blocks 含 subagent
  const withSub = [];
  for (const id of ids) {
    const m = s.messages.entities[id];
    if (!m) continue;
    for (const bid of (m.blocks || [])) {
      const b = s.messageBlocks.entities[bid];
      if (b && b.type === 'subagent') { withSub.push({ msg: id.slice(0,14), role: m.role, created: m.createdAt, block: bid.slice(0,8) }); break; }
    }
  }
  // subagent 实体的 messageId / 状态
  const subs = [];
  for (const b of Object.values(s.messageBlocks.entities)) {
    if (b && b.type === 'subagent') subs.push({ id: b.id.slice(0,8), msgId: String(b.messageId||'').slice(0,14), status: b.status, created: b.createdAt });
  }
  return JSON.stringify({ total: ids.length, msgsWithSub: withSub.length, withSubSample: withSub.slice(-5), subEntities: subs });
})()"""


async def main():
    print(await cdp_eval(PROBE))

asyncio.run(main())
