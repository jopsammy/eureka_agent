# -*- coding: utf-8 -*-
"""E2·playwright 版 — 当前 dev 实例状态刺探（只读）。

产物：pw_recon.result.json（页面结构快照 + 委派区 + 活动会话 + onboarding）
"""
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from pw_lib import pw_connect, ev, snapshot, log  # noqa: E402

RECON_JS = r"""(() => {
  const qa = (s) => Array.from(document.querySelectorAll(s));
  const st = window.store && window.store.getState ? window.store.getState() : null;
  const chat = st && st.runtime ? (st.runtime.chat || {}) : {};
  return {
    hash: location.hash,
    textareas: qa('textarea').length,
    onboardingFlag: localStorage.getItem('onboarding-completed'),
    delegated: qa('[data-delegation-role]').map(e => ({
      role: e.getAttribute('data-delegation-role'),
      text: (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 80),
    })),
    delegationSections: qa('[data-delegation-section]').map(e => ({
      sec: e.getAttribute('data-delegation-section'),
      text: (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 60),
    })),
    govBlocks: qa('[data-gov-block]').map(e => e.getAttribute('data-gov-block')),
    collapseHeaders: qa('.ant-collapse-header').length,
    activeMap: chat.activeSessionIdMap || null,
    activeAgent: chat.activeAgentId || null,
    loadingMap: st && st.runtime ? (st.runtime.loadingMap || null) : null,
    bannerTexts: qa('*').filter(e => e.children.length === 0 && /只读视图/.test(e.textContent || '')).length,
    backButtons: qa('[title="返回主会话"]').length,
    pause: qa('svg.lucide-circle-pause').length,
    bodyTextHead: (document.body.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 300),
  };
})()"""


async def main():
    result = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "recon": None, "snapshot": None, "notes": []}
    async with pw_connect() as w:
        result["prewarm"] = w.prewarm_result
        result["recon"] = await ev(w.page, RECON_JS)
        result["snapshot"] = await snapshot(w.page)
        log(f"hash={result['recon']['hash']} textareas={result['recon']['textareas']} "
            f"delegated={len(result['recon']['delegated'])} sections={len(result['recon']['delegationSections'])}")
        for d in result["recon"]["delegated"]:
            log(f"  delegation: role={d['role']} text={d['text'][:60]}")
    out = os.path.join(HERE, "pw_recon.result.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    log(f"-> {out}")


asyncio.run(main())
