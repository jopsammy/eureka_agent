# -*- coding: utf-8 -*-
"""D-B5-1 探针13：Redux store 直读——当前 topic 消息的 blocks 数组 + SUBAGENT 块实体在位性。"""
import asyncio
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import cdp_eval  # noqa: E402

PROBE = r"""
(() => {
  // 从 React root fiber 找 redux store（Provider memoizedState）
  const rootEl = document.getElementById('root');
  const fkey = rootEl && Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
  if (!fkey) return JSON.stringify({ err: 'no container' });
  let f = rootEl[fkey];
  let store = null;
  let hop = 0;
  while (f && hop < 60 && !store) {
    const ms = f.memoizedState;
    if (ms && ms.memoizedState && typeof ms.memoizedState.getState === 'function' && typeof ms.memoizedState.dispatch === 'function') {
      store = ms.memoizedState; break;
    }
    // Provider 的 value 在 memoizedProps.store
    if (f.memoizedProps && f.memoizedProps.store && typeof f.memoizedProps.store.getState === 'function') {
      store = f.memoizedProps.store; break;
    }
    f = f.child || f.return; hop++;
  }
  // 兜底：遍历 fiber 树找 ContextConsumer of Redux
  if (!store) {
    f = rootEl[fkey];
    hop = 0;
    while (f && hop < 4000) {
      if (f.memoizedProps && f.memoizedProps.store && typeof f.memoizedProps.store.getState === 'function') { store = f.memoizedProps.store; break; }
      f = f.child !== null && f.child !== undefined ? f.child : (f.sibling !== null && f.sibling !== undefined ? f.sibling : (f.return ? f.return.sibling : null));
      hop++;
    }
  }
  if (!store) return JSON.stringify({ err: 'store not found', hops: hop });
  const s = store.getState();
  const topics = s.messages && s.messages.messageIdsByTopic ? s.messages.messageIdsByTopic : {};
  const topicKeys = Object.keys(topics);
  const out = { topicKeys: topicKeys.map(k => ({ k, n: (topics[k]||[]).length })) };
  // 当前 topic（agent-session:session_1790141007255）
  const tk = topicKeys.find(k => k.includes('session_1790141007255'));
  if (!tk) return JSON.stringify({ ...out, err: 'topic key not found' });
  const ids = topics[tk] || [];
  // 最后 6 条消息的 blocks 构成
  const msgs = ids.slice(-6).map(id => {
    const m = s.messages.entities[id];
    if (!m) return { id: id.slice(0,8), missing: true };
    const blockTypes = (m.blocks || []).map(bid => {
      const b = s.messageBlocks.entities[bid];
      return b ? b.type : 'MISSING:' + String(bid).slice(0,6);
    });
    return { id: id.slice(0,10), role: m.role, created: m.createdAt, blockTypes };
  });
  // SUBAGENT 块实体在 messageBlocks store 里的数量
  let subInStore = 0;
  for (const b of Object.values(s.messageBlocks.entities)) {
    if (b && b.type === 'subagent') subInStore++;
  }
  return JSON.stringify({ ...out, curTopic: tk, last6: msgs, subagentEntitiesInStore: subInStore });
})()"""


async def main():
    print(await cdp_eval(PROBE))

asyncio.run(main())
