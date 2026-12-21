# -*- coding: utf-8 -*-
"""E51-b 第二轮 DIAG3：会话挂载链卡死定位（C1 三连 session-not-ready 红证勘察）。

对已在跑的 dev 实例（须先由 e51b2_launch_dev.py 启动且 CDP 可连）：
  1. python 侧直接打 API（apiKey 身份）：GET /v1/agents、GET /v1/agents/{aid}/sessions
     ——验证 oy505msi7 是否经 API 可达（E62 过滤是否排除）；
  2. CDP 侧：注入 getStatus 补丁→reload→等 store→dump runtime.chat / agents 态 /
     bodyText 摘要 / textarea 数 / 会话面板 DOM 条目数；
  3. C_SELECT 派发后再 dump 一轮（topic/ta/DOM 变化）。
零写入产品码；结果落 diag_DIAG3.json。
"""
import asyncio
import json
import os
import sys
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from lib import runtime_ports as rp  # noqa: E402

sys.path.insert(0, HERE)
from e51b2_run_arm import (  # noqa: E402
    C_AGENT_ID,
    C_SESSION_ID,
    C_SELECT_JS,
    Cdp,
    ENSURE_API_JS,
    SNAP_JS,
    discover_our_api_port,
    read_api_key,
)

CDP = rp.cdp_url()
OUT = os.path.join(HERE, "diag_DIAG3.json")


async def main():
    rec = {"ts": time.strftime("%H:%M:%S")}
    api_key = read_api_key()
    port, how = await asyncio.to_thread(discover_our_api_port, api_key)
    rec["api_port"] = {"our_port": port, "how": how}
    if port:
        h = {"Authorization": f"Bearer {api_key}"}
        try:
            r = requests.get(f"http://127.0.0.1:{port}/v1/agents?limit=50", headers=h, timeout=8)
            rec["api_agents"] = {"status": r.status_code, "body": r.json() if r.status_code == 200 else r.text[:300]}
        except Exception as e:  # noqa: BLE001
            rec["api_agents"] = {"err": str(e)}
        try:
            r = requests.get(f"http://127.0.0.1:{port}/v1/agents/{C_AGENT_ID}/sessions?limit=200",
                             headers=h, timeout=10)
            body = r.json() if r.status_code == 200 else {"text": r.text[:300]}
            items = body.get("data") or body.get("items") or body if isinstance(body, list) else body
            rec["api_sessions_status"] = r.status_code
            if isinstance(body, dict):
                data = body.get("data")
                if isinstance(data, dict):
                    items = data.get("items") or data.get("sessions") or []
                else:
                    items = data or []
            else:
                items = body
            rec["api_sessions_n"] = len(items) if isinstance(items, list) else "?"
            if isinstance(items, list):
                hit = [s for s in items if isinstance(s, dict) and C_SESSION_ID in str(s.get("id", ""))]
                rec["api_sessions_target_present"] = bool(hit)
                rec["api_sessions_first3"] = [
                    {k: s.get(k) for k in ("id", "name", "parent_session_id", "workspace_key", "updated_at")}
                    for s in items[:3] if isinstance(s, dict)
                ]
                if hit:
                    rec["api_sessions_target"] = {k: hit[0].get(k) for k in
                                                  ("id", "name", "parent_session_id", "workspace_key")}
        except Exception as e:  # noqa: BLE001
            rec["api_sessions"] = {"err": str(e)}

    async with Cdp() as cdp:
        await cdp.call("Page.enable")
        await cdp.ev(ENSURE_API_JS)
        await cdp.call("Page.reload")
        # 等 store
        for _ in range(60):
            v = await cdp.ev("(() => ({ok: !!(window.store && window.store.getState), "
                             "ta: document.querySelectorAll('textarea').length}))()")
            if isinstance(v, dict) and v.get("ok"):
                break
            await asyncio.sleep(3)
        await asyncio.sleep(20)  # 让 SWR/挂载链跑一段
        dump1 = await cdp.ev(r"""
(() => {
  const s = window.store.getState();
  const chat = (s.runtime || {}).chat || {};
  return {
    actualPort: (s.runtime || {}).apiServerActualPort,
    activeAgentId: chat.activeAgentId || null,
    activeSessionIdMap: chat.activeSessionIdMap || {},
    currentTopicId: (s.messages || {}).currentTopicId || null,
    ta: document.querySelectorAll('textarea').length,
    bodyText: (document.body.innerText || '').replace(/\s+/g, ' ').slice(0, 500),
    nButtons: document.querySelectorAll('button').length,
    hash: location.hash
  };
})()""")
        rec["dump_after_boot"] = dump1
        # C_SELECT 派发 → 观察 30s
        await cdp.ev(C_SELECT_JS % (json.dumps(C_AGENT_ID), json.dumps(C_SESSION_ID)))
        await asyncio.sleep(15)
        rec["snap_after_select_15s"] = await cdp.ev(SNAP_JS)
        await asyncio.sleep(15)
        rec["snap_after_select_30s"] = await cdp.ev(SNAP_JS)
        rec["dump_after_select"] = await cdp.ev(r"""
(() => {
  const s = window.store.getState();
  return {
    currentTopicId: (s.messages || {}).currentTopicId || null,
    ta: document.querySelectorAll('textarea').length,
    bodyText: (document.body.innerText || '').replace(/\s+/g, ' ').slice(0, 500),
    nButtons: document.querySelectorAll('button').length
  };
})()""")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=2)
    print(json.dumps(rec, ensure_ascii=False, indent=1)[:3000])


if __name__ == "__main__":
    asyncio.run(main())
