# -*- coding: utf-8 -*-
"""案50 收口补采：修正后环结构的三方对账（恢复态终值）。只读。"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b6_lib import save  # noqa: E402
from test_reports.f13_b6a_lib import recon3  # noqa: E402

rec = recon3("c50-recovered-v2")
# 环与 DB 同源判读（AGENTS §4.14）
rec["ring_equals_db"] = (rec.get("ring_totalCount") == rec.get("db_valid_n"))
path = save("case50_killoff/recon_recovered_v2.json", rec)
print(json.dumps(rec, ensure_ascii=False, indent=1))
print("saved:", path)
