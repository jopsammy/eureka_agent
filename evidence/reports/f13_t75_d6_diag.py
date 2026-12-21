# -*- coding: utf-8 -*-
"""f13 T7.5 / D6 活测器械自检失败归因（2026-09-25）：
r1 轮「reload 前 bar 即未出现」→ 按 I7 不报产品红。本脚本取三源判断信号链断点：
①GES channelAlive（D-B7-A 同族：死窗则渲染层收不到信号）
②u6Signal.bySignalId 是否含新信号（渲染层消费面）
③消息区是否挂载 / UI active 会话 / hash（订阅前提）
"""
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b5c_lib import awaiting_dom, u6store  # noqa: E402

ALIVE = r"""
(async () => {
  try {
    const s = await window.api.blackbox.getSnapshot();
    const snap = s.snapshot || {};
    return JSON.stringify({channelAlive: snap.eventTail?.channelAlive ?? null,
      seqCursor: snap.eventTail?.seqCursor ?? null});
  } catch (e) { return JSON.stringify({err: String(e).slice(0,120)}); }
})()"""

SIGS = r"""
(() => {
  const rootEl = document.getElementById('root');
  const fkey = rootEl && Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
  if (!fkey) return JSON.stringify({ err: 'no container' });
  let f = rootEl[fkey]; let store = null; let hop = 0;
  while (f && hop < 4000 && !store) {
    if (f.memoizedProps && f.memoizedProps.store && typeof f.memoizedProps.store.getState === 'function') { store = f.memoizedProps.store; break; }
    f = f.child !== null && f.child !== undefined ? f.child : (f.sibling !== null && f.sibling !== undefined ? f.sibling : (f.return ? f.return.sibling : null));
    hop++;
  }
  if (!store) return JSON.stringify({ err: 'no store' });
  const s = store.getState();
  const by = Object.keys((s.u6Signal || {}).bySignalId || {});
  const adj = Object.entries((s.u6Adjudication || {}).byQuestionId || {}).map(([k, v]) => ({
    q: k.slice(0, 14), status: (v || {}).status, ch: ((v || {}).channel_session_id || '').slice(-12),
    sig: ((v || {}).signal_session_id || '').slice(-12), sub: ((v || {}).submission_id || '').slice(-14)
  }));
  return JSON.stringify({
    bySignalId_n: by.length,
    bySignalId_tail: by.slice(-5),
    awaitingHuman: (s.u6Signal || {}).awaitingHuman || [],
    adjTail: adj.slice(-4),
    hash: location.hash
  });
})()"""

DOM = r"""
(() => JSON.stringify({
  hash: location.hash,
  messagesContainer: !!document.querySelector('[data-testid="messages-container"], #messages'),
  msgCount: document.querySelectorAll('[data-testid="message"]').length,
  adjudCenter: !!document.querySelector('[data-testid="u6-adjudication-center"]'),
  awaitingBar: !!document.querySelector('[data-testid="u6-awaiting-human"]')
}))()"""

out = {}
for tag, expr in (("ges", ALIVE), ("signals", SIGS), ("dom", DOM)):
    try:
        out[tag] = json.loads(cdp_eval_sync(expr))
    except Exception as e:
        out[tag] = {"err": f"{type(e).__name__}: {str(e)[:160]}"}
out["u6store"] = u6store()
out["awaiting_dom"] = {k: v for k, v in (awaiting_dom() or {}).items() if k in ("awaitingBar", "adjudCenter", "badgeText", "href")}
print(json.dumps(out, ensure_ascii=False, indent=1)[:3000])
