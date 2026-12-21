# -*- coding: utf-8 -*-
"""e6b · 主批结果细节 + 窗口余量。"""
import json
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")

print(open(r"D:\eureka_agent\test_reports\f17_r1\STATUS.md", encoding="utf-8").read()[-420:])
r = subprocess.run(["powershell", "-NoProfile", "-Command",
                    "(Get-NetTCPConnection -State Listen -LocalPort 9333 -ErrorAction SilentlyContinue | "
                    "Select-Object -ExpandProperty OwningProcess -Unique) -join ','"],
                   capture_output=True, timeout=15)
print("9333 owner now:", (r.stdout or b"").decode("gbk", "replace").strip())
d = json.load(open("e6b_b5_live_rounds.json", encoding="utf-8"))
for r2 in d["rounds"]:
    print("R", r2.get("n"), "| child=", (r2.get("child_kernel") or "")[:20], "| title=", r2.get("child_title"),
          "| t_term=", bool(r2.get("t_kernel_terminal")), "| t_block=", bool(r2.get("t_block_terminal")),
          "| status=", r2.get("block_status"), "| seq=", r2.get("status_seq"), "| err=", r2.get("err"),
          "| needle=", r2.get("needle_check"), "| trusted=", r2.get("trusted_input"))
print("parent_kernel:", d.get("parent_kernel"))
print("case4_before:", d.get("case4_before"))
print("session:", d.get("session_create", {}).get("to"))
print("frames:", d.get("frames"))
print("dom_after:", [(r2.get("n"), r2.get("dom_after_converge")) for r2 in d["rounds"]])
