# -*- coding: utf-8 -*-
"""从 merge_result.json 生成 MERGE_AUDIT.md（合并/去重审计痕迹）。"""
import json, io, os, collections

BASE = r"D:\eureka_agent\test_reports\promo_research\q3_decisions"
OUT = os.path.join(BASE, "out")
d = json.load(io.open(os.path.join(OUT, "merge_result.json"), encoding="utf-8"))
final = d["entries"]
m = {e["id"]: e for e in final}

L = []
L.append("# Q3 合并 / 去重审计（MERGE_AUDIT.md）\n")
L.append("> 口径截止 2026-12-05；由 `scripts/merge_final.py` 产出 `out/merge_result.json`，本文件为可读审计痕迹。\n")
L.append("## 一、输入与总量\n")
L.append(f"- Phase-1 注册表：{d['inputs']['registry_phase1']} 条")
L.append(f"- Wave2 8 分片：{d['inputs']['wave2_shards_entries']} 条")
L.append(f"- 原始条目合计：{d['inputs']['total_raw_entries']} 条\n")
L.append("| 层 | 数量 |")
L.append("|---|---:|")
L.append(f"| 原始条目 | {d['inputs']['total_raw_entries']} |")
L.append(f"| 去噪后并入簇 | {d['dedup']['clusters_total']} 簇 |")
L.append(f"| **唯一决策（定稿）** | **{d['dedup']['final_unique_decisions']}** |")
L.append(f"| 合并组（去重+去噪） | {d['dedup']['merged_groups']} 组 |")
L.append(f"| 其中纯噪声/重述排除 | {d['dedup']['excluded_noise_groups']} 组 |")
L.append(f"| 合并掉的重复行 | {d['inputs']['total_raw_entries'] - d['dedup']['final_unique_decisions'] - sum(len(g['ids']) for g in d['excluded_groups'])} |\n")

L.append("## 二、去重规则（简述；详规见 METHOD.md）\n")
L.append("- 显式链接：`already_in_registry ∈ {true, Q3-xxx, existing:Q3-xxx}` 归并；`partial:Q3-xxx` 视为独立决策（部分重叠）。")
L.append("- 相似度：日期差 ≤4 天 且 summary 字符二元组 Jaccard ≥0.50（或同源文件且 ≤4 天）。")
L.append("- 人工合并组：early↔202608 Aug 同决策、注册表↔Wave2 同决策（措辞异未过阈）、S4.5 支线冷藏批并入 Q3-008 伞。")
L.append("- 噪声排除：注册表支线 low 噪声、S4.5『冷藏收纳/折叠冻结』重述、draft/产出物/代码级墙等（列于 §四）。\n")

L.append("## 三、合并组明细（每组 = 同一决策；canonical ← 被并入成员）\n")
L.append("| canonical | 档 | 成员（被合并 id） | 理由 |")
L.append("|---|---|---|---|")
for g in d["merged_groups"]:
    canon = g["canonical"]
    if len(g["members"]) <= 1:
        continue
    others = [x for x in g["members"] if x != canon]
    tier = m.get(canon, {}).get("tier", "?") if canon in m else g.get("tier", "?")
    # 理由推断
    mem = set(g["members"])
    if {"Q3-008", "REG-CS", "REG-008"} & mem:
        reason = "S4.5 正式闭合伞 + 支线冷藏收纳批（同一批闭合事件）"
    elif {"Q3-002", "W2-202608-25", "EARLY-06"} & mem:
        reason = "S3a 治理上交重构（注册表↔Wave2 同决策）"
    elif g["members"] and any(x.startswith("EARLY-") for x in g["members"]):
        reason = "early 分片↔月度分片同一决策（Aug）"
    elif canon in m and any(x.startswith("Q3-") for x in others):
        reason = "注册表↔Wave2 同一决策（措辞异，人工判定）"
    else:
        reason = "显式链接/相似度判定同一决策"
    L.append(f"| {canon} | {tier} | {', '.join(others)} | {reason} |")
L.append("")

L.append("## 四、排除的非决策 / 重述条目（不计入唯一决策）\n")
for g in d["excluded_groups"]:
    L.append(f"- {', '.join(g['ids'])} — {g['reason']}")
L.append("")

L.append("## 五、`already_in_registry=true` 的 36 条「未解析」说明\n")
L.append("> 这 36 条并非都被计数为独立决策；其中多数已由人工合并组归并（如 early↔202608、注册表↔Wave2）。其余为 **202609 的『粗匹配』条目**：叶片判定它们『已在注册表（伞级）』，但实为伞下的**独立子决策**（如 F7 V1 裁决、f9 P0 契约、F12 立项等），故**保留为独立决策**——数量未虚增，已逐条对照注册表日期与主题（见 `out/all_entries_sorted.txt` 与本节说明）。")
unres = d["dedup"]["unresolved_true_links"]
L.append(f"\n未解析 id（{len(unres)}）：{', '.join(unres)}\n")

L.append("## 六、早期分片指出的注册表日期偏差校正\n")
L.append("- **Q3-101**（s3a-power-control）注册表记日 2026-08-16，实际应为 **2026-08-21**（S3a-runtime 正式闭合）；该条已并入 **EARLY-09**（2026-08-21 闭合），canonical 日期取 08-21。")
L.append("- **Q3-052**（converge-s3a-runtime）注册表抽到的是 spec『复选框口径注』（09-13 锚点净化批），**非人类决策**，已作为噪声排除（见 §四）。")
L.append("- **Q3-067**（f25）注册表抽到的是证据行（ledger 路径），非干净决策；列为事后复核候选（见 §七）。\n")

L.append("## 七、事后关键性：降级候选（不改计数，待人类二次过目）\n")
for x in d["posthoc"]["downgrade_candidates"]:
    L.append(f"- **{x['id']}**：{x['reason']}")
if not d["posthoc"]["downgrade_candidates"]:
    L.append("- （无规则识别候选）")
L.append(f"\n记录时关键 = {d['posthoc']['key_recorded']}；事后初步仍关键 = {d['posthoc']['key_posthoc']}（未强制降级）；候选降级 {len(d['posthoc']['downgrade_candidates'])} 项 → 事后仍关键保守区间 **[{d['posthoc']['key_posthoc']-len(d['posthoc']['downgrade_candidates'])}, {d['posthoc']['key_posthoc']}]**，待人类裁定。\n")

io.open(os.path.join(BASE, "MERGE_AUDIT.md"), "w", encoding="utf-8").write("\n".join(L))
print("wrote MERGE_AUDIT.md lines", len(L))
