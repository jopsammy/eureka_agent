# -*- coding: utf-8 -*-
"""f13 B7 案组A 收口自检：四端口 + 核 health + pending 零残留 + 三方对账快照
（D1 重判 2026-09-25，变更档 模块0-20260925-02：K2C 应为 0=核有的 cherry 也应有；
非 0 残留须逐条归因到具体会话 id 与成因，未归因即红）+ 三案证据文件存在性核查。
"""
import json
import os
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b6a_lib import ports_green, recon3  # noqa: E402
from test_reports.f13_b7_lib import pending_summary, save  # noqa: E402

rec = {"ports": ports_green(), "pending_final": pending_summary(),
       "recon": recon3("b7_casegroupA_closeout")}

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B7"
expect = ["case56_x1_govdeleg/r1.json", "case56_x1_govdeleg/r2.json",
          "case56_x1_govdeleg/r3.json", "case56_x1_govdeleg/r4.json",
          "case56_x1_govdeleg/r5.json",
          "case57_x4_nested_recall/r1.json", "case57_x4_nested_recall/r2.json",
          "case58_x5_child_todo_deny/r1.json", "case58_x5_child_todo_deny/r2.json",
          "case58_x5_child_todo_deny/r3.json"]
rec["evidence_files"] = {rel: os.path.exists(os.path.join(EV, rel)) for rel in expect}

save("closeout_casegroupA.json", rec)
print(json.dumps({"ports": rec["ports"],
                  "pending_n": len(rec["pending_final"]),
                  "k2c_n": rec["recon"]["k2c_n"], "c2k_n": rec["recon"]["c2k_n"],
                  "files_all_present": all(rec["evidence_files"].values())},
                 ensure_ascii=False, indent=1))
