# -*- coding: utf-8 -*-
"""T9-J/J.1 桥日志只读探针：自指帧实证 + 活测窗口事件流 + GES 断连窗口。"""
import json
import re
from collections import Counter

P = r"modules\模块0_核适配层\data\logs\bridge.log"
lines = open(P, encoding="utf-8", errors="replace").read().splitlines()
out = {"total_lines": len(lines)}

# 1) 自指帧：同一行内 parentSessionId 的值 == childSessionId 或 == sessionID
pat_child = re.compile(r"childSessionId[\"':= ]+([A-Za-z0-9_-]+)")
pat_parent = re.compile(r"parentSessionId[\"':= ]+([A-Za-z0-9_-]+)")
pat_sid = re.compile(r"sessionID[\"':= ]+([A-Za-z0-9_-]+)")
selfref = []
for i, l in enumerate(lines):
    m_c = pat_child.search(l) or pat_sid.search(l)
    m_p = pat_parent.search(l)
    if m_c and m_p and m_c.group(1) == m_p.group(1):
        selfref.append({"line": i + 1, "text": l[:260]})
out["selfref_frame_count"] = len(selfref)
out["selfref_frames_sample"] = selfref[:10]

# 2) parentSessionId 出现统计
parent_hits = [l for l in lines if pat_parent.search(l)]
out["parent_sessionid_lines"] = len(parent_hits)

# 3) 活测窗口（本地 18:40~18:45 = 日志时间戳形态待定，先按 18:4x 抓行）
win = [l for l in lines if re.search(r"18:4[0-5]:", l)]
out["window_1840_1845_lines"] = len(win)
out["window_tail"] = win[-15:]

# 4) subagent 相关帧统计
sub_lines = [l for l in lines if "subagent" in l.lower()]
out["subagent_lines"] = len(sub_lines)
out["subagent_sample_tail"] = sub_lines[-10:]

# 5) 末 25 行（桥死窗口形态）
out["log_tail_25"] = lines[-25:]

with open(r"test_reports\f13_t9j_bridge_probe.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("written; selfref=", len(selfref), "parent_lines=", len(parent_hits), "win=", len(win), "sub=", len(sub_lines))
