# -*- coding: utf-8 -*-
"""D-B5-1 归因探针：CDP 运行时状态（apiServer 配置 / 活动会话 / 委派区 DOM 实况）。"""
import asyncio
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import cdp_eval  # noqa: E402

PROBE = r"""
(async () => {
  // 1) apiServer 配置（persist:settings）
  let api = null;
  try {
    const raw = localStorage.getItem('persist:settings');
    if (raw) {
      const s = JSON.parse(raw);
      const apis = typeof s.apiServer === 'string' ? JSON.parse(s.apiServer) : s.apiServer;
      api = { host: apis?.host, port: apis?.port, hasKey: !!(apis?.apiKey) };
    }
  } catch (e) { api = { err: String(e) }; }
  // 2) 运行时 activeSessionIdMap（persist:runtime）
  let runtime = null;
  try {
    const raw = localStorage.getItem('persist:runtime');
    if (raw) {
      const s = JSON.parse(raw);
      const chat = typeof s.chat === 'string' ? JSON.parse(s.chat) : s.chat;
      runtime = { activeSessionIdMap: chat?.activeSessionIdMap };
    }
  } catch (e) { runtime = { err: String(e) }; }
  // 3) 当前视图与委派区实况
  const zoneDivs = [...document.querySelectorAll('div')].filter(d => {
    const t = d.textContent || '';
    return t.includes('Delegated') && t.length < 300 && d.getBoundingClientRect().height > 30;
  });
  const zoneText = zoneDivs.sort((a,b)=>a.textContent.length-b.textContent.length)[0]?.textContent?.trim().slice(0,200) || null;
  // 4) 主线 SubagentBlock 实况（gov-block--delegated-block 锚点 + writing/done 文案）
  const govDeleg = [...document.querySelectorAll('.gov-block--delegated-block')].filter(e => e.getBoundingClientRect().height > 5);
  const leaf = [...document.querySelectorAll('span,div')].filter(el => el.children.length === 0 && el.getBoundingClientRect().width > 0);
  const titles = leaf.filter(el => /委派|Delegated/.test(el.textContent || '')).map(el => (el.textContent||'').trim().slice(0,50));
  const dlgBtn = [...document.querySelectorAll('button')].filter(b => (b.textContent||'').includes('在委派区查看')).length;
  return JSON.stringify({ hash: location.hash, api, runtime, zoneText,
    govDelegBlocks: govDeleg.length, subagentClassBlocks: document.querySelectorAll('[class*="subagent" i]').length,
    groupTitles: titles.slice(0,8), dlgBtn });
})()"""


async def main():
    out = await cdp_eval(PROBE)
    print(out)

asyncio.run(main())
