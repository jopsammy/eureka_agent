# -*- coding: utf-8 -*-
"""D-B5-1 归因探针3：persist:cherry-studio 内 apiServer 配置 + runtime activeSessionIdMap + 会话视图定位。"""
import asyncio
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import cdp_eval  # noqa: E402

PROBE = r"""
(async () => {
  const raw = localStorage.getItem('persist:cherry-studio');
  const s = JSON.parse(raw);
  const parseMaybe = (v) => { try { return typeof v === 'string' ? JSON.parse(v) : v; } catch { return v; } };
  const settings = parseMaybe(s.settings) || {};
  const runtime = parseMaybe(s.runtime) || {};
  const chat = parseMaybe(runtime.chat) || {};
  const api = settings.apiServer ? parseMaybe(settings.apiServer) : (parseMaybe(s.apiServer) || null);
  // 当前 agents 视图内：会话标题栏/侧栏 session 条目
  const heads = [...document.querySelectorAll('h1,h2,h3')].map(x => (x.textContent||'').trim().slice(0,30)).filter(Boolean).slice(0,5);
  const bodyLen = (document.body.innerText||'').length;
  const msgCount = document.querySelectorAll('.messages-container [class*=message], .messages-container [class*=Message]').length;
  return JSON.stringify({ api, activeSessionIdMap: chat.activeSessionIdMap ?? null,
    runtimeKeys: Object.keys(runtime).slice(0,10), heads, bodyLen, msgCount });
})()"""


async def main():
    print(await cdp_eval(PROBE))

asyncio.run(main())
