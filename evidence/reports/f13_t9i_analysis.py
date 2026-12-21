# -*- coding: utf-8 -*-
"""T9-I.1 证据勘察分析器：基于 v2 采样 JSON 汇总 E18 命题三值判定。
只读分析，产出 test_reports/f13_t9i_analysis.json
"""
import json
import re
import sys
from pathlib import Path

SRC = Path(r"d:\eureka_agent\test_reports\f13_t9i_duplicate_sample_v2.json")
V1 = Path(r"d:\eureka_agent\test_reports\f13_t9i_duplicate_sample.json")
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9i_analysis.json")

UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def main():
    d = json.loads(SRC.read_text(encoding="utf-8"))
    v1_kmm = []
    if V1.exists():
        v1 = json.loads(V1.read_text(encoding="utf-8"))
        v1_kmm = ((v1.get("cherry_raw") or {}).get("dexie") or {}).get("__kernel_message_map__") or []

    kmm = d.get("cherry_read_ok") and None
    # kmm 在原始输出里：重新从 v2 json 拿（保存于 pairwise 之外的结构不存在——v2 存了 map_analysis 但原始 kmm 数组在分析时已丢）
    # 因此用 map_analysis + v1 kmm（46 行，v1 有全量原始行）合并分析
    rows = v1_kmm
    # v2 48 行 vs v1 46 行：dup 分析以 v1 全量行为基础（可核对 topicId），v2 dup 计数做交叉验证
    by_kernel = {}
    for r in rows:
        by_kernel.setdefault(r.get("kernelMessageId"), []).append(r)
    dup = {k: v for k, v in by_kernel.items() if len(v) > 1}
    dup_same_topic = {}
    dup_cross_topic = {}
    for k, v in dup.items():
        topics = {x.get("topicId") for x in v}
        (dup_same_topic if len(topics) == 1 else dup_cross_topic)[k] = [
            {"cherryMessageId": x.get("cherryMessageId"), "roundMessageId": x.get("roundMessageId"), "topicId": x.get("topicId")}
            for x in v
        ]

    # roundMessageId 一致性：同 kernel 的两行 roundMessageId 是否一致（若一致=两 uuid 都 rekey 到同一 round_，读侧对账可去重）
    dup_round_consistent = sum(
        1 for v in dup.values() if len({x.get("roundMessageId") for x in v}) == 1
    )

    # user 域 map 覆盖：kmm 是否存在 user 域行（kernelMessageId 对应核 user record）——无法直接判 role；
    # 但可由 v1 pairwise（role 修复后）的核 user id 与 kmm kernelMessageId 集合求交
    kernel_user_ids = set()
    kernel_asst_ids = set()
    for e in d.get("pairwise") or []:
        fd = e.get("findings") or {}
        # kernel truth records 在 d['kernel_truth']
    for sid, t in (d.get("kernel_truth") or {}).items():
        for r in t.get("records") or []:
            if r.get("role") == "user":
                kernel_user_ids.add(r["id"])
            elif r.get("role") == "assistant":
                kernel_asst_ids.add(r["id"])
    kmm_kernel_ids = set(by_kernel.keys())
    user_rows_in_kmm = kernel_user_ids & kmm_kernel_ids
    asst_rows_in_kmm = kernel_asst_ids & kmm_kernel_ids

    # message_blocks 表统计（agent-session 域块残留 / SUBAGENT 例外）
    blocks_stats = "not-captured-in-json"
    v1_topics_msgs = ((v1.get("cherry_raw") or {}).get("dexie") or {}).get("__agent_topics__")
    result = {
        "probe": "f13_t9i_analysis",
        "kmm_rows_basis": "v1 全量原始行(46) + v2 map_analysis 交叉",
        "v2_kmm_total": (d.get("map_analysis") or {}).get("kmm_total"),
        "v1_kmm_total": len(rows),
        "dup_kernel_groups": len(dup),
        "dup_same_topic_groups": len(dup_same_topic),
        "dup_cross_topic_groups": len(dup_cross_topic),
        "dup_same_topic_detail": dup_same_topic,
        "dup_cross_topic_detail": dup_cross_topic,
        "dup_round_consistent_groups": dup_round_consistent,
        "kernel_user_ids_sampled": len(kernel_user_ids),
        "kernel_asst_ids_sampled": len(kernel_asst_ids),
        "user_ids_covered_by_kmm": sorted(user_ids_in := user_rows_in_kmm)[:8],
        "user_rows_in_kmm_n": len(user_rows_in_kmm),
        "asst_rows_in_kmm_n": len(asst_rows_in_kmm),
        "v1_agent_topics_nonempty": len(v1_topics_msgs or []),
        "v2_anomalies": d.get("anomalies"),
        "v2_pairwise_verdicts": [
            {
                "kernel": e["kernel_session_id"][:22],
                "user": (e.get("findings") or {}).get("user_domain", {}).get("verdict"),
                "asst": (e.get("findings") or {}).get("assistant_domain", {}).get("verdict"),
                "counts": (e.get("findings") or {}).get("counts"),
            }
            for e in d.get("pairwise") or []
        ],
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print("[analysis] written:", OUT)
    for k in ("v2_kmm_total", "v1_kmm_total", "dup_kernel_groups", "dup_same_topic_groups",
              "dup_cross_topic_groups", "dup_round_consistent_groups",
              "user_rows_in_kmm_n", "asst_rows_in_kmm_n"):
        print(f"  {k}: {result[k]}")
    print("  cross_topic_detail:", json.dumps(dup_cross_topic, ensure_ascii=False)[:600])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
