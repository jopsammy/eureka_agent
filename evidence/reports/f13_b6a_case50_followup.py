# -*- coding: utf-8 -*-
"""案50 补验：blackbox 快照顶层结构 + reload 后消息流 marker 到场 + 主进程日志核重拉链。只读。"""
import json
import os
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b6_lib import save  # noqa: E402

rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}

# 1. blackbox 快照顶层键（环字段勘正）
rec["snap_top"] = cdp_eval_sync(
    "(async () => { try { const s = await window.api.blackbox.getSnapshot();"
    " const ring = s.sessionRing || s.ring || null;"
    " return JSON.stringify({top: Object.keys(s), ringKeys: ring ? Object.keys(ring) : null,"
    " totalCount: ring ? ring.totalCount : null});"
    " } catch(e) { return JSON.stringify({err: String(e).slice(0,150)}); } })()")

# 2. reload 后消息流 marker（R4 补强：POST 回合在场）
rec["dom_markers"] = cdp_eval_sync(
    r"""(() => {
  const host = document.querySelector('[class*="messages-container"], [class*="message-list"]') || document.body;
  const t = host.textContent || '';
  return JSON.stringify({postMarker: t.includes('B6A50-POST'), preMarker: t.includes('B6A50-PREALIVE'), len: t.length});
})()""")

# 3. 主进程日志：核重拉链（06:53-06:55 窗）
LOG = os.path.join(os.environ["APPDATA"], "cherrystudioDev", "logs", f"app.{time.strftime('%Y-%m-%d')}.log")
lines = []
try:
    with open(LOG, encoding="utf-8", errors="replace") as f:
        for l in f:
            if "06:5" in l[:30] and any(k in l for k in
                                        ("Kernel", "opencode", "ensureReady", "Spawning", "healthy")):
                lines.append(l.strip()[:220])
except Exception as e:
    lines = [f"ERR {e}"]
rec["kernel_revive_log"] = lines[-25:]

path = save("case50_killoff/r1_followup.json", rec)
print(json.dumps(rec, ensure_ascii=False, indent=1)[:3000])
print("saved:", path)
