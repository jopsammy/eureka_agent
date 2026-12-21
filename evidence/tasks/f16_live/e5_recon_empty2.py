# -*- coding: utf-8 -*-
"""E5 空会话勘察 2：从 store 找零消息会话 + 确认 messages-container 空态锚点。"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

from e2_human_input import (cdp_lock, connect_page, dump_evidence,
                            ensure_agents_page, log, probe_onboarding_state)

STORE_PROBE_JS = r"""(() => {
  const st = window.store.getState();
  const keys = Object.keys(st);
  const out = { topKeys: keys };
  // 常见位置枚举
  const rt = st.runtime || {};
  out.runtimeKeys = Object.keys(rt);
  const chat = rt.chat || {};
  out.chatKeys = Object.keys(chat);
  // messages 表：{ [sessionId]: Message[] }?
  const msgs = chat.messages || rt.messages || null;
  if (msgs && typeof msgs === 'object') {
    const entries = Object.entries(msgs);
    out.msgTableSize = entries.length;
    out.emptySessions = entries.filter(([k, v]) => Array.isArray(v) && v.length === 0).map(([k]) => k).slice(0, 10);
    out.counts = entries.map(([k, v]) => ({ k, n: Array.isArray(v) ? v.length : -1 })).slice(0, 30);
  }
  // sessions 列表
  const sess = chat.sessions || rt.sessions || null;
  if (sess) {
    out.sessType = Array.isArray(sess) ? 'array' : typeof sess;
    out.sessCount = Array.isArray(sess) ? sess.length : Object.keys(sess).length;
    const arr = Array.isArray(sess) ? sess : Object.values(sess);
    out.sessHead = arr.slice(0, 6).map(s => ({ id: s && s.id, name: (s && (s.name || s.topic || '')) }));
  }
  return out;
})()"""

EMPTY_DOM_JS = r"""(() => {
  const c = document.querySelector('#messages.messages-container') || document.querySelector('#messages');
  if (!c) return { container: 0 };
  return {
    container: 1,
    childCount: c.querySelectorAll('*').length,
    groups: c.querySelectorAll('[class*="group" i], [class*="Group"]').length,
    text: (c.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 120),
    textLen: (c.textContent || '').trim().length,
  };
})()"""


async def main():
    out = {"steps": {}}
    async with cdp_lock("e5_recon_empty2", expected_seconds=120):
        async with connect_page() as cdp:
            await probe_onboarding_state(cdp)
            await ensure_agents_page(cdp)
            sp = await cdp.eval_js(STORE_PROBE_JS)
            out["steps"]["store"] = sp
            log(f"store: topKeys={sp.get('topKeys')}")
            log(f"chatKeys={sp.get('chatKeys')}")
            log(f"msgTableSize={sp.get('msgTableSize')} emptySessions={sp.get('emptySessions')}")
            log(f"counts={json.dumps(sp.get('counts'), ensure_ascii=False)[:800]}")
            log(f"sessCount={sp.get('sessCount')} sessHead={json.dumps(sp.get('sessHead'), ensure_ascii=False)[:400]}")
            ed = await cdp.eval_js(EMPTY_DOM_JS)
            out["steps"]["current_messages_dom"] = ed
            log(f"current #messages DOM: {ed}")
    path = dump_evidence("e5_recon_empty2", out)
    log(f"written {path}")


asyncio.run(main())
