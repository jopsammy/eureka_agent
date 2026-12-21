# -*- coding: utf-8 -*-
"""D-B6-C 归因收尾：黑盒 eventTail.events 尾部 type 分布——主进程 GlobalEventStream
实际收到的事件流（tool.success 是否到场 / 合成事件全貌）。只读。"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b6_lib import save  # noqa: E402

rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
rec["event_tail"] = cdp_eval_sync(
    "(async () => { try { const s = await window.api.blackbox.getSnapshot();"
    " const tail = (s.snapshot || {}).eventTail || {}; const evs = tail.events || [];"
    " const types = {}; for (const e of evs) { const t = (e && (e.type || (e.event||{}).type)) || '?';"
    " types[t] = (types[t]||0)+1; }"
    " return JSON.stringify({n: evs.length, channelAlive: tail.channelAlive,"
    " types, toolEvs: evs.filter(e => JSON.stringify(e).includes('tool')).slice(-5)"
    " .map(e => JSON.stringify(e).slice(0, 300))});"
    " } catch(e) { return JSON.stringify({err: String(e).slice(0,120)}); } })()")

path = save("case51_killbridge/db6c_verdict4_tail.json", rec)
print(json.dumps(rec, ensure_ascii=False, indent=1)[:3200])
print("saved:", path)
