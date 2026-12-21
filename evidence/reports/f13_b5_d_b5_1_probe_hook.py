# -*- coding: utf-8 -*-
"""D-B5-1 探针8：挂钩 XHR/fetch 观测网络层 + 列出会话条目（结构性触发准备）。"""
import asyncio
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import cdp_eval  # noqa: E402

HOOK = r"""
(() => {
  if (!window.__d51_net_hook) {
    window.__d51_net_hook = [];
    const _open = XMLHttpRequest.prototype.open;
    XMLHttpRequest.prototype.open = function (m, u) {
      window.__d51_net_hook.push({ t: Date.now(), kind: 'xhr', m, u: String(u) });
      return _open.apply(this, arguments);
    };
    const _f = window.fetch;
    window.fetch = function (u, opts) {
      window.__d51_net_hook.push({ t: Date.now(), kind: 'fetch', m: (opts && opts.method) || 'GET', u: String(u) });
      return _f.apply(this, arguments);
    };
  }
  // 列出侧栏会话条目（SessionItem：可点击行）
  const items = [...document.querySelectorAll('[class*="cursor-pointer"]')].map(el => ({
    text: (el.textContent || '').trim().slice(0, 26)
  })).filter(x => x.text && x.text.length < 26);
  return JSON.stringify({ hooked: true, sessionItems: items.slice(0, 12) });
})()"""


async def main():
    print(await cdp_eval(HOOK))

asyncio.run(main())
