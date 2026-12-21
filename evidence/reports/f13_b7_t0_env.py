# -*- coding: utf-8 -*-
"""f13 B7 案组A t0 环境自检：四端口 + 核 health + CDP 暖 relay（D-B6-G 纪律）+
UI active 主会话勘察（OB-9 信封挂点）+ 核日志 permission 求值行格式勘察 +
核 DB permission 表结构勘察（三案判据锚预标定）。
"""
import json
import os
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b6a_lib import core_health, ports_green  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b4_lib import LOG, log_size  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b7_lib import db_permission_max_rowid, save  # noqa: E402

rec = {}

rec["ports"] = ports_green()

# CDP 暖 relay：导航 #/agents（触发 UI invoke → SessionRelay 登记）
try:
    rec["cdp_nav"] = cdp_eval_sync("location.hash = '#/agents'; 'nav1_ok'")
except Exception as e:
    rec["cdp_nav"] = f"ERR {str(e)[:150]}"

rec["active_eureka_session"] = active_eureka_session()

# 核日志 permission 求值行格式勘察
size = log_size()
with open(LOG, "rb") as f:
    f.seek(max(0, size - 400_000))
    tail = f.read().decode("utf-8", errors="replace")
lines = [l for l in tail.splitlines() if l.strip()]
rec["log_perm_samples"] = {
    "evaluated": [l[:240] for l in lines if "evaluated permission" in l][-8:],
    "asking": [l[:240] for l in lines if "message=asking" in l][-5:],
    "deny_action": [l[:240] for l in lines if "action.action=deny" in l][-5:],
    "todowrite_any": [l[:240] for l in lines if "todowrite" in l.lower()][-5:],
}
rec["log_size_t0"] = size

# 核 DB permission 表结构 + 基线 rowid（差分锚）
import sqlite3  # noqa: E402
DB = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "opencode-dev.db")
con = sqlite3.connect(DB)
try:
    rec["db_permission_cols"] = [r[1] for r in con.execute("PRAGMA table_info(permission)").fetchall()]
    rec["db_permission_last3"] = [str(r)[:400] for r in con.execute(
        "select * from permission order by rowid desc limit 3").fetchall()]
finally:
    con.close()
rec["db_permission_rowid_t0"] = db_permission_max_rowid()

p = save("t0_env/t0_env.json", rec)
print(json.dumps({k: rec[k] for k in ("ports", "cdp_nav", "active_eureka_session",
                                      "db_permission_cols", "db_permission_rowid_t0")},
                 ensure_ascii=False, indent=1))
print("evaluated_sample:", (rec["log_perm_samples"]["evaluated"] or ["<none>"])[-1][:220])
print("asking_sample:", (rec["log_perm_samples"]["asking"] or ["<none>"])[-1][:220])
print("deny_sample:", (rec["log_perm_samples"]["deny_action"] or ["<none>"])[-1][:220])
print("todowrite_sample:", (rec["log_perm_samples"]["todowrite_any"] or ["<none>"])[-1][:220])
print("saved:", p)
