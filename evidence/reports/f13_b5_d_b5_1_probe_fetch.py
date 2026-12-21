# -*- coding: utf-8 -*-
"""D-B5-1 归因探针5：页面上下文内复现 listChildSessions 请求（同鉴权同参数形态）+ 定位会话列表选中态。"""
import asyncio
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import cdp_eval  # noqa: E402

PROBE = r"""
(async () => {
  // 1) 页面上下文 fetch（与 useAgentClient 同源同鉴权）
  const raw = localStorage.getItem('persist:cherry-studio');
  const s = JSON.parse(raw);
  const settings = typeof s.settings === 'string' ? JSON.parse(s.settings) : s.settings;
  const api = settings.apiServer;
  const base = `http://${api.host}:${api.port}`;
  const hdrs = { Authorization: `Bearer ${api.apiKey}` };
  const AGENT = 'agent_1786455138768_4d2dad0c';
  const out = { base };
  try {
    const agents = await fetch(`${base}/v1/agents`, { headers: hdrs });
    out.agents_status = agents.status;
  } catch (e) { out.agents_err = String(e); }
  try {
    const ch = await fetch(`${base}/v1/agents/${AGENT}/sessions/session_1790141007255_ulhti3qwq/children`, { headers: hdrs });
    out.children_status = ch.status;
    const j = await ch.json();
    out.children_total = j.total ?? (Array.isArray(j.data) ? j.data.length : null);
  } catch (e) { out.children_err = String(e); }
  // 2) 会话列表条目与选中态（右侧栏「会话」区域下的条目）
  const rows = [...document.querySelectorAll('div')].filter(d => {
    const t = (d.textContent || '').trim();
    return t.length > 0 && t.length < 40 && (t.includes('未命名') || /09\/23|09\/22/.test(t)) && d.children.length <= 3;
  }).map(d => ({ text: (d.textContent||'').trim().slice(0,30), cls: String(d.className).slice(0,50) })).slice(0,10);
  out.sessionRows = rows;
  // 3) 消息容器内 gov-block 全量（当前主线里有没有任何治理块）
  out.govBlocks = document.querySelectorAll('[class*="gov-block"]').length;
  return JSON.stringify(out);
})()"""


async def main():
    print(await cdp_eval(PROBE))

asyncio.run(main())
