# -*- coding: utf-8 -*-
"""尝试恢复 monaco：reload 页面 → vite 运行时依赖发现（可能触发 optimize+full-reload）。"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5_lib import cdp_eval_sync
from test_reports.f13_b6_lib import panel_snap

TARGET = "d:/eureka_agent/sandbox/b6_case45_target.txt"


def main():
    cdp_eval_sync("(() => { location.hash = '#/agents'; return 'nav'; })()")
    time.sleep(2)
    cdp_eval_sync("(() => { location.reload(); return 'reloading'; })()")
    time.sleep(20)  # reload + 重挂载
    # 重新开面板 + 开文件
    for attempt in range(3):
        try:
            from test_reports.f13_b6_lib import open_panel, tree_open_file
            open_panel(settle_s=5)
            tree_open_file(TARGET)
            break
        except Exception:
            time.sleep(5)
    ready = False
    for i in range(40):  # ≤40s（含可能的 vite full-reload 循环）
        time.sleep(1)
        try:
            s = panel_snap()
        except Exception:
            continue
        if (s.get("editorToolbarPath") == TARGET and s.get("monacoReady", 0) >= 1
                and s.get("viewLines", 0) >= 1):
            ready = True
            break
    s = panel_snap()
    print(json.dumps({"ready": ready, "snap": {k: s.get(k) for k in
          ("panelOpen", "editorToolbarPath", "monacoReady", "viewLines", "gateLocked")}},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
