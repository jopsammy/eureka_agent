# -*- coding: utf-8 -*-
"""F16 E2 勘察（短窗口只读 + 导航）：#agents 页 DOM 锚点 / 委派区 / 子会话 / store 态。
产物：e2_recon_<ts>.json"""
import asyncio
import json
import os
import time

from e2_human_input import (HERE, cdp_lock, connect_page, ensure_agents_page,
                            log, probe_onboarding_state, snapshot)

RECON_JS = r"""(() => {
  const q = (s) => document.querySelector(s);
  const qa = (s) => Array.from(document.querySelectorAll(s));
  const out = {};
  out.hash = location.hash;
  out.textarea = qa('textarea').length;
  // 会话条目
  out.session_items = qa('[data-rfd-drag-handle-draggable-id]')
    .map(e => e.getAttribute('data-rfd-drag-handle-draggable-id'))
    .filter(v => /^session_\d+_/.test(v));
  // 委派区
  out.delegated = qa('[data-delegation-role]').map(e => ({
    role: e.getAttribute('data-delegation-role'),
    depth: e.getAttribute('data-delegation-depth'),
    text: (e.textContent || '').slice(0, 50),
  }));
  out.delegation_sections = qa('[data-delegation-section]').map(e => e.getAttribute('data-delegation-section'));
  // data-insp-path 锚点（组件级定位）
  out.insp = {};
  for (const e of qa('[data-insp-path]')) {
    const p = e.getAttribute('data-insp-path');
    const key = p.split(':').slice(0, 2).join(':');
    out.insp[key] = (out.insp[key] || 0) + 1;
  }
  // 消息流 subagent 块 / 展开折叠按钮
  out.subagent_block_insp = qa('[data-insp-path*="SubagentBlock"]').map(e => e.getAttribute('data-insp-path')).slice(0, 10);
  out.buttons_texts = qa('button').map(b => (b.textContent || '').trim()).filter(t => t && t.length < 24).slice(0, 40);
  out.titles = qa('[title]').map(e => e.getAttribute('title')).filter(Boolean).slice(0, 60);
  return out;
})()"""

STORE_JS = r"""(() => {
  try {
    const st = window.store && window.store.getState ? window.store.getState() : null;
    if (!st) return { ok: false };
    const agents = (st.agents && st.agents.agents) || [];
    return {
      ok: true,
      agents: agents.map(a => ({ id: a.id, name: a.name, type: a.type })),
      activeSessionMap: st.agents && st.agents.activeSessionIdMap ? st.agents.activeSessionIdMap : null,
      llm_providers: (st.llm && st.llm.providers || []).map(p => ({ id: p.id, enabled: p.enabled })),
    };
  } catch (e) { return { ok: false, err: String(e) }; }
})()"""


async def main():
    async with cdp_lock("e2_recon", expected_seconds=90):
        async with connect_page() as cdp:
            ob = await probe_onboarding_state(cdp)
            log(f"onboarding: {json.dumps(ob, ensure_ascii=False)}")
            await ensure_agents_page(cdp, timeout=90)
            await asyncio.sleep(3)
            recon = await cdp.eval_js(RECON_JS)
            store = await cdp.eval_js(STORE_JS)
            snap = await snapshot(cdp)
    out = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "onboarding": ob,
           "recon": recon, "store": store, "snapshot": snap}
    path = os.path.join(HERE, f"e2_recon_{time.strftime('%Y%m%d_%H%M%S')}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    log(f"saved {path}")
    print(json.dumps({k: out[k] for k in ("onboarding",)}, ensure_ascii=False))
    print("session_items:", len(recon.get("session_items", [])))
    print("delegated:", json.dumps(recon.get("delegated"), ensure_ascii=False))
    print("delegation_sections:", recon.get("delegation_sections"))
    print("subagent_block_insp:", recon.get("subagent_block_insp"))
    print("store:", json.dumps(store, ensure_ascii=False)[:600])


asyncio.run(main())
