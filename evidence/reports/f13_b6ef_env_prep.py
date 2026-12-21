# -*- coding: utf-8 -*-
"""案45 v2 环境预备：重启后面板重建（开面板 → 快照 → 树展开到 sandbox）。"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b6_lib import expand_tree, open_panel, panel_snap, save

TARGET = "d:/eureka_agent/sandbox/b6_case45_target.txt"


def main():
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    rec["open"] = open_panel(settle_s=6)
    rec["snap1"] = panel_snap()
    # 树展开（懒加载目录逐层）：目标是 sandbox/ 下第 2 层
    for i in range(4):
        n = expand_tree(rounds=2, gap=1.0)
        s = panel_snap()
        rec.setdefault("expand", []).append({"round": i, "nodes": s.get("treeNodes")})
        if s.get("treeNodes", 0) > 60:
            break
    rec["snap2"] = panel_snap()
    # 树中目标文件是否可见（tree_open_file 探测不点击——直接 DOM 查询）
    from test_reports.f13_b5_lib import cdp_eval_sync
    probe = r"""
    ((path) => JSON.stringify({found: [...document.querySelectorAll(
      '[data-testid="ide-panel-tree"] [data-path]')]
      .filter(e => String(e.getAttribute('data-path')).replace(/\\/g,'/') === path).length}))"""
    try:
        rec["target_in_tree"] = json.loads(cdp_eval_sync(f"({probe})({json.dumps(TARGET)})"))
    except Exception as e:  # noqa: BLE001
        rec["target_in_tree"] = {"err": str(e)[:100]}
    path = save("d_b6ef_fix/env_prep.json", rec)
    print(json.dumps({k: rec.get(k) for k in ("open", "target_in_tree")}, ensure_ascii=False))
    s2 = rec["snap2"]
    print("snap2:", json.dumps({k: s2.get(k) for k in
          ("panelOpen", "treeRoots", "treeNodes", "gateRoot", "gateLocked", "monacoReady")}, ensure_ascii=False))
    print("saved:", path)


if __name__ == "__main__":
    main()
