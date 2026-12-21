# -*- coding: utf-8 -*-
"""E2 临时探针：store 形态与当前页面状态（只读 + 短锁）。"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

from e2_human_input import cdp_lock, connect_page

JS = r"""(() => {
  const qa=(s)=>Array.from(document.querySelectorAll(s));
  const st = window.store.getState();
  return {
    hash: location.hash,
    storeKeys: Object.keys(st),
    agentsKeys: st.agents ? Object.keys(st.agents) : null,
    agentsLen: st.agents && Array.isArray(st.agents.agents) ? st.agents.agents.length : 'n/a',
    agentsSample: st.agents && Array.isArray(st.agents.agents) ? st.agents.agents.slice(0,5).map(a=>({id:a.id,name:a.name,type:a.type})) : null,
    bodyHead: (document.body.textContent||'').replace(/\s+/g,' ').slice(0,300),
    textareaPH: qa('textarea').map(t=>t.placeholder||''),
  };
})()"""


async def main():
    async with cdp_lock("e2_probe_state", expected_seconds=30):
        async with connect_page() as cdp:
            v = await cdp.eval_js(JS)
            print(json.dumps(v, ensure_ascii=False, indent=1))


asyncio.run(main())
