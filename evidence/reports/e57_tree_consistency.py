# -*- coding: utf-8 -*-
"""E57 V 判据：导出 tree vs 运行时树（agents.db 重建）逐节点一致性对照。"""
import io
import json
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

RING = r"D:\eureka_agent\test_reports\e57_userdata\blackbox_ring"
import os
files = sorted(f for f in os.listdir(RING) if f.startswith("ring_") and f.endswith(".json"))
latest = os.path.join(RING, files[-1])
snap = json.load(open(latest, encoding="utf-8"))
rt = json.load(open(r"D:\eureka_agent\test_reports\e57_userdata\runtime_tree.json", encoding="utf-8"))

rt_by_id = {n["id"]: n for n in rt["nodes"]}
tree = snap["tree"]
print(f"ring tree: nodes={len(tree['nodes'])} totalCount={tree['totalCount']} truncated={tree['truncatedCount']}")
print(f"runtime  : nodes={len(rt['nodes'])} totalCount={rt['totalCount']}")

# 一致性判据：id/parentId/depth/rootId/origin 五字段逐节点（kernelSessionId 同源必同；
# status 是时刻相关态不比；agentName 经快照源同列不比——五字段是结构判据）
FIELDS = ["id", "parentId", "depth", "rootId", "origin"]
mismatch = []
missing = []
kernel_mismatch = []
for n in tree["nodes"]:
    r = rt_by_id.get(n["id"])
    if r is None:
        missing.append(n["id"])
        continue
    for f in FIELDS:
        if n.get(f) != r.get(f):
            mismatch.append((n["id"], f, n.get(f), r.get(f)))
    if (n.get("kernelSessionId") or None) != (r.get("kernelSessionId") or None):
        kernel_mismatch.append((n["id"], n.get("kernelSessionId"), r.get("kernelSessionId")))

print(f"checked={len(tree['nodes'])} missing_in_runtime={len(missing)} field_mismatch={len(mismatch)} kernelId_mismatch={len(kernel_mismatch)}")
if missing:
    print("  MISSING:", missing[:5])
if mismatch:
    print("  MISMATCH (first 8):", mismatch[:8])
if kernel_mismatch:
    print("  KERNEL-ID MISMATCH (first 5):", kernel_mismatch[:5])

# 总量对账
ok_total = tree["totalCount"] == rt["totalCount"]
print(f"totalCount match: {ok_total} ({tree['totalCount']} vs {rt['totalCount']})")
verdict = (len(missing) == 0 and len(mismatch) == 0 and len(kernel_mismatch) == 0 and ok_total)
print(f"VERDICT: {'PASS —— 导出包 tree 与运行时树逐节点一致（V 判据达成）' if verdict else 'FAIL'}")
sys.exit(0 if verdict else 1)
