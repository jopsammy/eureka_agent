# -*- coding: utf-8 -*-
"""f13 B6 案组 β · 预建目标文件 + 树重载（各案前置，一次 reload）。

预建：case38 引用文件 / case39 行引用文件 / case41 脚本与跟随文件。
reload 后重开面板 + 展开 sandbox 子树 → evidence/B6/t0_env/prebuild.json。
"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5c_lib import v3_reload  # noqa: E402
from test_reports.f13_b6_lib import (expand_tree, open_panel, panel_snap, save,  # noqa: E402
                                     sbx_path, uri_path)

REF_TXT = sbx_path("b6_case38_ref.txt")
LINEREF_TXT = sbx_path("b6_case39_lineref.txt")
TRACE_SH = sbx_path("b6_case41_trace.sh")
FOLLOW_TXT = sbx_path("b6_case41_follow.txt")

REF_LINES = ["B6C38-HEAD-MARK-f38a", "second line for case38", "B6C38-TAIL", ""]
LINEREF_LINES = ["B6C39-L1-head", "B6C39-L2-alpha", "B6C39-L3-beta", "B6C39-L4-gamma", "B6C39-L5-tail", "B6C39-L6-end"]

TRACE_SH_BODY = """#!/usr/bin/env bash
# f13 B6 case41 coding 实时追踪脚本（每秒一行 marker，同时追加 follow 文件）
F="d:/eureka_agent/sandbox/b6_case41_follow.txt"
for i in 1 2 3 4 5 6 7 8 9 10; do
  echo "B6C41-marker-$i"
  echo "B6C41-marker-$i" >> "$F"
  sleep 1
done
echo "B6C41-DONE"
"""


def prebuild():
    with open(REF_TXT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(REF_LINES))
    with open(LINEREF_TXT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(LINEREF_LINES))
    with open(TRACE_SH, "w", encoding="utf-8", newline="\n") as f:
        f.write(TRACE_SH_BODY)
    with open(FOLLOW_TXT, "w", encoding="utf-8", newline="\n") as f:
        f.write("B6C41-follow-head\n")
    return {uri_path(REF_TXT): len(REF_LINES), uri_path(LINEREF_TXT): len(LINEREF_LINES)}


# 树展开到 sandbox：expand_tree 全展开（sandbox 目录 switcher 点击）
def main():
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    rec["prebuilt"] = prebuild()
    rec["reload"] = v3_reload(settle_s=8)
    rec["open"] = open_panel(settle_s=6)
    rec["expand"] = expand_tree(rounds=4)
    rec["snap"] = panel_snap()

    # sandbox 文件节点可见性验证
    scan = None
    try:
        from test_reports.f13_b5_lib import cdp_eval_sync
        scan = json.loads(cdp_eval_sync(r"""
(() => {
  const nodes = [...document.querySelectorAll('[data-testid="ide-panel-tree"] [data-path]')]
    .map(e => String(e.getAttribute('data-path') || '').replace(/\\/g, '/'));
  const want = ['b6_case38_ref.txt', 'b6_case39_lineref.txt', 'b6_case41_trace.sh', 'b6_case41_follow.txt'];
  const found = {};
  for (const w of want) found[w] = nodes.some(p => p.includes(w));
  return JSON.stringify({total: nodes.length, found});
})()"""))
    except Exception as e:
        scan = {"err": str(e)[:150]}
    rec["sandbox_visible"] = scan
    path = save("t0_env/prebuild.json", rec)
    print(json.dumps({"reload_effective": rec["reload"].get("effective"),
                      "panelOpen": rec["snap"].get("panelOpen"),
                      "treeNodes": rec["snap"].get("treeNodes"),
                      "sandbox_visible": scan}, ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main()
