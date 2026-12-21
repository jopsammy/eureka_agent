# -*- coding: utf-8 -*-
"""F19 Task6 E6 · 会话切换 dispatch + y9 消息加载验证（case3 前置）。"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")

from e1_cdp_lib import connect_page, log  # noqa: E402
from e1_r1_live_red2 import acquire_lock_cautious, GET_ACTIVE_JS  # noqa: E402
import e3_lock  # noqa: E402

AGENT_ID = "agent_1786455138768_4d2dad0c"
Y9 = "session_1790511177578_y9ic1nt3d"

TOPIC_STATE_JS = r"""(() => {
  const st = window.store.getState();
  const topics = Object.keys(st.messages.messageIdsByTopic || {});
  const out = {};
  for (const t of topics) out[t] = (st.messages.messageIdsByTopic[t] || []).length;
  return { topics: out, subBlocks: Object.values(st.messageBlocks.entities || {})
      .filter(b => b && b.type === 'subagent').length };
})()"""

HIST_JS = """(async () => {
  const raw = await window.electron.ipcRenderer.invoke('agent-message:get-history', { sessionId: __SID__ });
  if (Array.isArray(raw)) return { env: 'legacy-array', n: raw.length };
  if (raw && typeof raw === 'object') return { env: raw.status, reason: raw.reason || null,
    n: Array.isArray(raw.messages) ? raw.messages.length : null };
  return { env: 'malformed' };
})()"""


async def main():
    if not acquire_lock_cautious("f19-task6-e6-switch", expected_s=120)[0]:
        print("lock unavailable")
        return
    try:
        async with connect_page() as cdp:
            await cdp.eval_js("(() => { if (location.hash !== '#/agents') location.hash = '#/agents'; return 1; })()")
            await asyncio.sleep(3)
            await cdp.eval_js(f"window.store.dispatch({{type:'runtime/setActiveAgentId',payload:'{AGENT_ID}'}})")
            await asyncio.sleep(1)
            await cdp.eval_js(
                "window.store.dispatch({type:'runtime/setActiveSessionIdAction',"
                f"payload:{{agentId:'{AGENT_ID}',sessionId:'{Y9}'}}}})")
            await asyncio.sleep(8)
            active = await cdp.eval_js(GET_ACTIVE_JS)
            log(f"active: {json.dumps(active)}")
            t = await cdp.eval_js(TOPIC_STATE_JS)
            log(f"topics: {json.dumps(t, ensure_ascii=False)}")
            h = await cdp.eval_js(HIST_JS.replace("__SID__", json.dumps(Y9)))
            log(f"history: {json.dumps(h)}")
    finally:
        e3_lock.release()


asyncio.run(main())
