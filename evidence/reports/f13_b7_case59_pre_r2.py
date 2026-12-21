# -*- coding: utf-8 -*-
"""f13 B7 案59 r2 前置：reload 清 awaiting 桶重放幽灵（桶无 persist，reload 即清；
GES 通道在主进程侧不受 reload 影响）+ 复核通道活性与基线归零。"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b5c_lib import u6store, v3_reload  # noqa: E402
from test_reports.f13_b7_lib import save  # noqa: E402

ALIVE = r"""
(async () => {
  try {
    const s = await window.api.blackbox.getSnapshot();
    return JSON.stringify({channelAlive: (s.snapshot||{}).eventTail?.channelAlive ?? null});
  } catch (e) { return JSON.stringify({err: String(e).slice(0,100)}); }
})()"""


def alive():
    try:
        return json.loads(cdp_eval_sync(ALIVE))
    except Exception as e:
        return {"err": str(e)[:120]}


rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
rec["store_before"] = u6store()
rec["alive_before"] = alive()
rec["reload"] = v3_reload(settle_s=8)
time.sleep(2)
rec["store_after"] = u6store()
rec["alive_after"] = alive()
save("case59_x2_dualpending/r2_prep_reload.json", rec)
print(json.dumps(rec, ensure_ascii=False, indent=1)[:900])
