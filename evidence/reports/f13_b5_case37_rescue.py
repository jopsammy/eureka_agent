# -*- coding: utf-8 -*-
"""f13 B5 案37 r1 救援接管：主脚本 reload 触发成功后崩溃（CDP 断 ws 响应无 value——
器械容错缺失，已修 f13_b5c_lib.v3_reload）。挂起在场（sub 已直投），reload 已发生。
本脚本补采恢复面 + 收口 + 落盘（r1 有效轮以本脚本证据闭合，判据同案37）。"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import now_ms  # noqa: E402
from test_reports.f13_b4b_lib import poll_status, reply, status  # noqa: E402
from test_reports.f13_b5_lib import save  # noqa: E402
from test_reports.f13_b5c_lib import awaiting_dom, badge_n, u6store  # noqa: E402

RAND = 5630786  # 案37 r1 崩溃轮 rand（主脚本 stdout 未及打印——从桥接日志按 f13b5-c37-r1 前缀反查见 rec 构造前 assert）
# 反查本日 c37 r1 的 submission id
import urllib.request  # noqa: E402

code, body = 0, None
import glob  # noqa: E402
# 反查本日 c37 r1 的 submission id（账本——桥接 URL 日志不含 body）
sub = ""
for line in open(r"d:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl", encoding="utf-8"):
    if "f13b5-c37-r1-" in line:
        sub = json.loads(line).get("submission_id") or sub
print("sub located:", sub)
assert sub, "未从账本定位 c37 r1 sub"

b0 = 16  # badge 基线（案36 r2 后实测回落值）
rec = {"run": "r1_rescue", "sub": sub, "note": "主脚本 reload 触发成功后崩溃（器械容错），本脚本接管补采+收口"}
rec["recovery_late"] = {
    "ledger_status": status(sub).get("status"),
    "bar": bool((awaiting_dom() or {}).get("awaitingBar")),
    "badge": badge_n(),
    "store": u6store(),
    "ts": time.time(),
}
rr = reply(sub, "deny", "f13-B5 案37 r1 救援收口（reload 恢复一致性采样后）")
ok_rej, prej = poll_status(sub, lambda p: p.get("status") == "rejected", timeout=60, interval=2)
t_r = now_ms()
bar_gone, badge_gone = None, None
while (bar_gone is None or badge_gone is None) and now_ms() - t_r < 20000:
    dd = awaiting_dom()
    if bar_gone is None and not dd.get("awaitingBar"):
        bar_gone = now_ms() - t_r
    if badge_gone is None and badge_n(dd) <= b0:
        badge_gone = now_ms() - t_r
    time.sleep(1)
rec["closeout"] = {"reply_http": rr[0], "rejected": ok_rej,
                   "bar_gone_ms": bar_gone, "badge_gone_ms": badge_gone}
rec["verdict_items"] = {
    "恢复后账本仍awaiting(迟到采样)": rec["recovery_late"]["ledger_status"] == "awaiting_human",
    "恢复后bar在场": rec["recovery_late"]["bar"],
    "恢复后badge不丢(≥+1)": (rec["recovery_late"]["badge"] - b0) >= 1,
    "收口rejected+badge消散": ok_rej and badge_gone is not None,
}
save("case37_d_b5_4b_reload_recover/r1_rescue.json", rec)
for k, v in rec["verdict_items"].items():
    print(" ", k, "=", v)
print("recovery_late:", {k: rec["recovery_late"][k] for k in ("ledger_status", "bar", "badge")})
print("store:", rec["recovery_late"]["store"])
print("closeout:", rec["closeout"])
