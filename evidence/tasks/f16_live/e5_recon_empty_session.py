# -*- coding: utf-8 -*-
"""E5 空会话用例前置勘察（只读 + 一次新建会话点击）：找空会话视图的 DOM 锚点。
产出：e5_recon_empty.json
"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

from e2_human_input import (cdp_lock, connect_page, dump_evidence,
                            ensure_agents_page, log, probe_onboarding_state,
                            snapshot)

SURVEY_JS = r"""(() => {
  const qa = (s) => Array.from(document.querySelectorAll(s));
  const txt = (e) => (e ? (e.textContent || '').replace(/\s+/g,' ').trim() : null);
  // 候选「新建会话/新话题」按钮
  const newBtns = qa('button, [role="button"], i, span, div').filter(e => {
    const t = (e.textContent || '').trim();
    const ti = (e.getAttribute && (e.getAttribute('title') || '')) ;
    return (/新建|新会话|新话题|New (Chat|Session|Topic)/i.test(t) && t.length < 12) ||
           (/新建|新会话|新话题|New/i.test(ti));
  }).slice(0, 12).map(e => ({ tag: e.tagName, text: txt(e).slice(0,40), title: e.getAttribute('title'),
    cls: (e.className||'').toString().slice(0,60) }));
  // icon 类候选（plus）
  const plusIcons = qa('i, svg').filter(e => /plus|add/i.test((e.className||'').toString() + ' ' + (e.getAttribute('class')||'')))
    .slice(0, 10).map(e => ({ tag: e.tagName, cls: (e.className||e.getAttribute('class')||'').toString().slice(0,60) }));
  // 消息流容器候选
  const msgs = qa('[class*="message"], [class*="Message"], [class*="chat"], [class*="Chat"]')
    .filter(e => e.children.length > 0).length;
  // 空态文案候选
  const empties = qa('*').filter(e => e.children.length === 0 &&
      /空|暂无|开始|输入|ask|empty|start|welcome|有什么/i.test((e.textContent || '')))
    .slice(0, 15).map(e => ({ tag: e.tagName, text: txt(e).slice(0, 50), cls: (e.className||'').toString().slice(0,60) }));
  return { newBtns, plusIcons, msgContainers: msgs, empties, hash: location.hash };
})()"""

SESSION_LIST_JS = r"""(() => {
  const items = Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]'))
    .map(e => e.getAttribute('data-rfd-drag-handle-draggable-id')).filter(Boolean);
  return { count: items.length, head: items.slice(0, 8) };
})()"""


async def main():
    out = {"ts": None, "steps": {}}
    async with cdp_lock("e5_recon_empty", expected_seconds=120):
        async with connect_page() as cdp:
            ob = await probe_onboarding_state(cdp)
            await ensure_agents_page(cdp)
            s1 = await cdp.eval_js(SURVEY_JS)
            out["steps"]["survey_main"] = s1
            log(f"newBtns={json.dumps(s1['newBtns'], ensure_ascii=False)}")
            log(f"plusIcons={json.dumps(s1['plusIcons'], ensure_ascii=False)}")
            log(f"empties={json.dumps(s1['empties'], ensure_ascii=False)[:600]}")
            snap = await snapshot(cdp)
            out["steps"]["snapshot_main"] = snap
            log(f"snapshot: textarea={snap['textarea']} delegated={snap['delegated_items']} sessions={snap['session_items']}")
            sl = await cdp.eval_js(SESSION_LIST_JS)
            out["steps"]["session_list"] = sl
            log(f"session_list: {sl['count']} head={sl['head']}")
    path = dump_evidence("e5_recon_empty", out)
    log(f"written {path}")


asyncio.run(main())
