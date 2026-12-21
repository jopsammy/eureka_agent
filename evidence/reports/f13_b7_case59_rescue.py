# -*- coding: utf-8 -*-
"""f13 B7 案59 r1 后救援：页面 reload（桥健康态）恢复 active 会话消息视图 +
挂载态复检（msgsTextLen/awaiting 桶基线）。OB-6 间歇风险已知（2/16，>12h 世界线），
失败则重复 reload（≤3 次）。"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b5c_lib import u6store, v3_reload  # noqa: E402
from test_reports.f13_b7_lib import save  # noqa: E402

MOUNT = r"""
(() => {
  const mc = document.querySelector('[class*="messages-container"], [class*="message-list"], #messages');
  return JSON.stringify({href: location.href,
    msgsHost: !!mc, msgsTextLen: mc ? (mc.textContent||'').length : -1});
})()"""


def mount():
    try:
        return json.loads(cdp_eval_sync(MOUNT))
    except Exception as e:
        return {"err": str(e)[:120]}


rec = {"before": mount(), "timeOrigin_before": cdp_eval_sync("performance.timeOrigin")}
attempts = []
for i in range(3):
    r = v3_reload(settle_s=8)
    m = mount()
    attempts.append({"i": i, "effective": r.get("effective"), "mount": m})
    if m.get("msgsTextLen", 0) > 100:
        break
rec["attempts"] = attempts
time.sleep(2)
rec["after"] = mount()
rec["u6store_after"] = u6store()
save("case59_x2_dualpending/r1_rescue_reload.json", rec)
print(json.dumps(rec, ensure_ascii=False, indent=1)[:1200])
