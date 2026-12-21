# -*- coding: utf-8 -*-
"""F20-B6-1 recon：只读检查（IPC 可插桩性 + 页面 store/DOM 可观测面）。

零副作用（wrap 测试后立即还原）；不触发场景；短锁。落盘 test_reports/f20_live/b6/。
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
WAVE = os.path.join(HERE, "..", "wave")
sys.path.insert(0, os.path.abspath(WAVE))

from wlib import cdp_lock, ev, log, prepare, pw_connect, save  # noqa: E402

CHECK_JS = r"""(() => {
  const out = { ok: false };
  const api = (window.api || {}).agentSessionStream;
  const st = (() => { try { return window.store ? window.store.getState() : null; } catch (e) { return null; } })();
  out.page = {
    timeOrigin: performance.timeOrigin,
    url: location.href.slice(0, 120),
    store: !!st,
    storeKeys: st ? Object.keys(st).slice(0, 30) : null,
  };
  if (st) {
    try {
      out.storeDetail = {
        hasMessageBlocks: !!st.messageBlocks,
        mbKeys: st.messageBlocks ? Object.keys(st.messageBlocks).slice(0, 10) : null,
        entitiesN: st.messageBlocks && st.messageBlocks.entities ? Object.keys(st.messageBlocks.entities).length : -1,
      };
    } catch (e) { out.storeDetail = { err: String(e).slice(0, 120) }; }
  }
  if (!api) {
    out.reason = 'no agentSessionStream';
    out.apiTopKeys = Object.keys(window.api || {});
    return out;
  }
  out.fns = Object.keys(api).filter(k => typeof api[k] === 'function');
  const name = 'getGovernanceChildStatus';
  const d = Object.getOwnPropertyDescriptor(api, name);
  out.desc = d ? { writable: !!d.writable, hasGet: !!d.get, hasSet: !!d.set, configurable: !!d.configurable } : null;
  out.frozen = { api: Object.isFrozen(api), windowApi: Object.isFrozen(window.api) };
  // wrap 试探（记录后立即还原；getGovernanceChildStatus 为查询型，不触发任何请求）
  try {
    const orig = api[name];
    let res = null;
    try {
      api[name] = function () { return orig.apply(this, arguments); };
      res = api[name] !== orig ? 'assign-visible-changed' : 'assign-silent-noop';
    } catch (e) { res = 'assign-throw: ' + String(e).slice(0, 140); }
    try { api[name] = orig; } catch (e) {}
    out.wrapTest = res;
  } catch (e) { out.wrapTest = 'outer-throw ' + String(e).slice(0, 140); }
  const d2 = Object.getOwnPropertyDescriptor(api, name);
  out.descAfter = d2 ? { writable: !!d2.writable, hasGet: !!d2.get } : null;
  return out;
})()"""

DOM_JS = r"""(() => {
  const g = document.querySelector('[data-gov-block="delegation-group"]');
  return {
    t: Math.round(performance.now()), wall: Date.now(),
    group: g ? {
      total: g.getAttribute('data-delegation-total'), running: g.getAttribute('data-delegation-running'),
      done: g.getAttribute('data-delegation-done'), failed: g.getAttribute('data-delegation-failed')
    } : null,
    delegatedItems: document.querySelectorAll('[data-delegation-role]').length,
    blocks: document.querySelectorAll('[data-gov-block="delegated-block"]').length,
    pauseBtn: !!document.querySelector('svg.lucide-circle-pause'),
    subBlocksDom: document.querySelectorAll('[data-insp-path*="SubagentBlock"]').length,
  };
})()"""


async def main():
    rec = {"entry": "F20-B6-1 recon", "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "steps": []}
    async with cdp_lock("f20_b6_1_recon", expected_seconds=180, note="B6-1 只读 recon"):
        async with pw_connect() as w:
            page = w.page
            st = await prepare(page, require_target_session=False)
            rec["prepare"] = st
            if not st.get("ok"):
                rec["verdict"] = f"当前不可判定：prepare 失败 {st.get('reason')}"
                save("b6_1_recon", rec)
                return
            rec["ipc"] = await ev(page, CHECK_JS, timeout_ms=30000)
            rec["dom"] = await ev(page, DOM_JS, timeout_ms=20000)
            # store 采样一次（若可读）
            rec["storeProbe"] = await ev(page, r"""(() => {
              try {
                const st = window.store.getState();
                const ents = st.messageBlocks.entities;
                const arr = Object.values(ents).filter(b => b && b.type === 'subagent')
                  .slice(-8).map(b => ({id: (b.id||'').slice(-10), child: (b.childSessionId||'').slice(-8), status: b.status}));
                return { n: arr.length, arr };
              } catch (e) { return { err: String(e).slice(0, 160) }; }
            })()""", timeout_ms=20000)
            rec["verdict"] = "recon 完成"
            save("b6_1_recon", rec)
            print(json.dumps(rec, ensure_ascii=False, indent=1)[:4000])


if __name__ == "__main__":
    asyncio.run(main())
