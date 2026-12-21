# -*- coding: utf-8 -*-
"""案45 v2 编辑器预开：等 Monaco 首挂载就绪（重启后首载 chunk + create 慢窗口）。"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5_lib import cdp_eval_sync
from test_reports.f13_b6_lib import panel_snap, tree_open_file

TARGET = "d:/eureka_agent/sandbox/b6_case45_target.txt"


def main():
    r = tree_open_file(TARGET)
    ready = False
    for i in range(30):  # ≤30s
        time.sleep(1)
        s = panel_snap()
        if (s.get("editorToolbarPath") == TARGET and s.get("monacoReady", 0) >= 1
                and s.get("viewLines", 0) >= 1):
            ready = True
            break
    s = panel_snap()
    print(json.dumps({"open": r, "ready": ready,
                      "snap": {k: s.get(k) for k in ("editorToolbarPath", "monacoReady",
                                                     "viewLines", "editorTextLen", "gateLocked")}},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
