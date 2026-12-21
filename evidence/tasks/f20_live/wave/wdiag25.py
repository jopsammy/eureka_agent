# -*- coding: utf-8 -*-
"""wdiag25 — run2 后：页面委派面 DOM 实勘 + cherry DB 子会话登记核查（run1/run2 两批）。"""
from __future__ import annotations

import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wlib import CHERRY_DB, db_core_id, db_rows_by_kernel_ids, save, log  # noqa: E402
from pw_lib import pw_connect  # noqa: E402
from pw_e2lib import GET_ACTIVE_JS, ev  # noqa: E402

DOM_JS = r"""(() => {
  const qa = (s) => document.querySelectorAll(s).length;
  const sec = document.querySelector('[data-testid="delegated-section"]');
  return {
    hash: location.hash, url: location.href,
    textareas: qa('textarea'),
    active: (() => { try { const st = window.store.getState(); const c = st.runtime.chat;
      return { agentId: c.activeAgentId, sid: c.activeSessionIdMap[c.activeAgentId] }; } catch(e) { return String(e); } })(),
    delegation_items: qa('[data-delegation-role]'),
    delegation_sections: qa('[data-delegation-section]'),
    delegated_blocks: qa('[data-gov-block="delegated-block"]'),
    delegation_group: qa('[data-gov-block="delegation-group"]'),
    terminal_chips: qa('[data-subagent-terminal]'),
    readonly_badges: Array.from(document.querySelectorAll('div,span')).filter(e =>
      e.children.length === 0 && (e.textContent || '').trim() === '只读视图').length,
    pause_btns: qa('svg.lucide-circle-pause'),
    section_text: sec ? (sec.textContent || '').replace(/\s+/g, ' ').slice(0, 200) : null,
    session_items: Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]'))
      .map(e => e.getAttribute('data-rfd-drag-handle-draggable-id')).filter(v => /^session_/.test(v || '')).length,
  };
})()"""


async def main():
    rec = {"entry": "wdiag25 run2 后 DOM+DB 核查"}
    # DB: run1 / run2 子会话行
    run1 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "w6_p1p2_run1_1840.json"), encoding="utf-8"))
    run2 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "w6_p1p2.json"), encoding="utf-8"))
    r1_ids = run1.get("scenario_ids") or []
    r2_ids = run2.get("scenario_ids") or []
    rec["db"] = {
        "run1_children": db_rows_by_kernel_ids(r1_ids),
        "run2_children": db_rows_by_kernel_ids(r2_ids),
        "run1_cherry_map": db_core_id((run1.get("session") or {}).get("cherry_id") or ""),
        "run2_cherry_map": db_core_id((run2.get("session") or {}).get("cherry_id") or ""),
    }
    log(f"db: {json.dumps(rec['db'], ensure_ascii=False)[:800]}")
    async with pw_connect() as w:
        page = w.page
        rec["dom"] = await ev(page, DOM_JS, timeout_ms=30000)
        log(f"dom: {json.dumps(rec['dom'], ensure_ascii=False)[:800]}")
    save("wdiag25_after_run2", rec)


if __name__ == "__main__":
    asyncio.run(main())
