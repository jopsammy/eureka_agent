# -*- coding: utf-8 -*-
"""案26 对照：reload 后治理路径委派区是否恢复（区分 task 路径特有缺席 vs 委派区整体重建失败）。"""
import asyncio
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

import websockets

from test_reports.f13_b4_lib import cdp_page  # noqa: E402
from test_reports.f13_b5_lib import save, cdp_eval_sync, deleg_count_dom, deleg_zone_dom  # noqa: E402


async def reload_page():
    page = cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 5, "method": "Page.reload"}))
        try:
            while True:
                msg = json.loads(await ws.recv())
                if msg.get("id") == 5:
                    return True
        except Exception:
            return True


rec = {}
rec["before"] = {"zone": deleg_zone_dom(), "count": deleg_count_dom()}
asyncio.run(reload_page())
time.sleep(18)  # reload + 首屏稳定（B3 v3 范式 15s+）
rec["after18"] = {"zone": deleg_zone_dom(), "count": deleg_count_dom(),
                  "view": cdp_eval_sync(r"""(() => ({hash: location.hash,
                    ta: !!document.querySelector('textarea'),
                    msgs: [...document.querySelectorAll('[class*=message]')].filter(m=>m.getBoundingClientRect().height>30).length,
                    bodyLen: (document.body.innerText||'').length}))()""")}
time.sleep(12)
rec["after30"] = {"zone": deleg_zone_dom(), "count": deleg_count_dom()}
save("case26_f5_deleg_zone/reload_control.json", rec)
print(json.dumps(rec, ensure_ascii=False, default=str)[:900])
