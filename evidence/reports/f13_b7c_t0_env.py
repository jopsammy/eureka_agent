# -*- coding: utf-8 -*-
"""f13 B7 案组C t0 环境自检（X-8/X-3/X-6）：
四端口 + 核 health + CDP 暖 relay（D-B6-G 纪律）+ GES channelAlive（D-B7-A 修复后
应 true）+ 核 permission pending 基线 + U1/账本行数基线（差分锚）+ .anchors 目录
清单基线（案61 写盘差分锚）+ UI active 主会话（OB-9 信封挂点）。
"""
import json
import os
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b6a_lib import core_health, ports_green, u1_n, ledger_n  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b7_lib import core_permission_pending_raw, save  # noqa: E402

ANCHORS_DIR = r"d:\eureka_agent\.anchors"

rec = {}
rec["ports"] = ports_green()

# CDP 暖 relay：导航 #/agents（触发 UI invoke → SessionRelay 登记）
try:
    rec["cdp_nav"] = cdp_eval_sync("location.hash = '#/agents'; 'nav1_ok'")
except Exception as e:
    rec["cdp_nav"] = f"ERR {str(e)[:150]}"

rec["active_eureka_session"] = active_eureka_session()

# GES channelAlive（黑盒快照 eventTail——D-B7-A 修复后生产路径应 true）
ALIVE = r"""
(async () => {
  try {
    const s = await window.api.blackbox.getSnapshot();
    const snap = s.snapshot || {};
    return JSON.stringify({channelAlive: snap.eventTail?.channelAlive ?? null,
      seqCursor: snap.eventTail?.seqCursor ?? null});
  } catch (e) { return JSON.stringify({err: String(e).slice(0,100)}); }
})()"""
try:
    rec["ges_alive"] = json.loads(cdp_eval_sync(ALIVE))
except Exception as e:
    rec["ges_alive"] = {"err": str(e)[:150]}

# 核 permission pending 基线（收口 pending=0 判据锚）
try:
    pending = core_permission_pending_raw()
    rec["core_pending_n"] = len(pending)
except Exception as e:
    rec["core_pending_n"] = f"ERR {str(e)[:100]}"

# U1/账本行数基线（差分锚）
rec["u1_n"] = u1_n()
rec["ledger_n"] = ledger_n()

# .anchors 目录清单基线（案61 写盘差分锚——只读指纹，写盘属被测系统行为）
rec["anchors_t0"] = sorted(os.listdir(ANCHORS_DIR)) if os.path.isdir(ANCHORS_DIR) else None

p = save("t0_env_casegroupC/t0.json", rec)
print(json.dumps(rec, ensure_ascii=False, indent=1)[:2400])
print("saved:", p)
