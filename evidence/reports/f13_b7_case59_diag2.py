# -*- coding: utf-8 -*-
"""f13 B7 案59 投影面归因诊断 2：黑盒快照 eventTail——channelAlive（主进程桥 SSE
连接活性）+ 近窗事件（r1b 时窗 u6 信号是否入流）。"""
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b7_lib import save  # noqa: E402

EXPR = r"""
(async () => {
  try {
    const s = await window.api.blackbox.getSnapshot();
    const snap = s.snapshot || {};
    const et = snap.eventTail || {};
    return JSON.stringify({
      channelAlive: et.channelAlive,
      seqCursor: et.seqCursor,
      events_n: (et.events || []).length,
      events_tail: (et.events || []).slice(-12).map(e => JSON.stringify(e).slice(0, 200)),
      ts: Date.now()
    });
  } catch (e) { return JSON.stringify({err: String(e).slice(0,150)}); }
})()"""

try:
    v = json.loads(cdp_eval_sync(EXPR))
except Exception as e:
    v = {"err": str(e)[:200]}
save("case59_x2_dualpending/diag2_eventtail.json", v)
print(json.dumps(v, ensure_ascii=False, indent=1))
