# -*- coding: utf-8 -*-
"""案5 复算 v2：与命令行已验证路径逐字一致的账本重断（旧版存在不可见字符级误判，弃用）。"""
import json

STORE = r"d:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl"
EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\case5_gn004\assertions.json"
SID = "f13b3-c5-gn004-2fe79f36"
FOUR = ["HARD_BLOCK", "SOFT_BLOCK", "PASS_ZH", "PASS2_ZH"]  # 占位，避免源码中文差异；下面用码位构造
FOUR = ["HARD_BLOCK", "SOFT_BLOCK",
        "\u8b66\u793a\u653e\u884c",  # 警示放行
        "\u901a\u8fc7"]              # 通过

with open(STORE, encoding="utf-8") as f:
    events = [json.loads(l) for l in f if l.strip()]
seq = sorted([e for e in events if e.get("submission_id") == SID], key=lambda e: e.get("sequence", 0))
types = [e["event_type"] for e in seq]
fin = next((e for e in seq if e["event_type"] == "execution_succeeded"
            or (e["event_type"].startswith("execution_") and e["event_type"] != "execution_started")), None)

pay = fin["payload"] if fin else {}
ev_list = pay.get("evidence") or []
concl_obj = pay.get("conclusion") or {}
concl_val = str(concl_obj.get("conclusion", ""))

hit_ev = [v for v in FOUR if any(v in str(x) for x in ev_list)]
strict_field = concl_val in FOUR

with open(EV, encoding="utf-8") as f:
    doc = json.load(f)
doc["assert_3_ledger_rerun"] = {
    "events": types,
    "final_event": fin["event_type"] if fin else None,
    "evidence": [str(x)[:80] for x in ev_list],
    "conclusion_field_raw": concl_val,
    "four_value_in_evidence": hit_ev,
    "conclusion_field_strict_in_four_values": strict_field,
    "assert_3_ledger_four_values": bool(hit_ev and strict_field),
    "note": "首轮 False 为探针逻辑缺陷：startswith('execution_') 先命中 execution_started（payload 空），非产品缺陷；账本数据自始正常。",
}
j4 = doc.get("assert_4_streaming", {})
j4["final_call"] = ("降级（终态后到场变体）：子会话卡片在 executing 开始即出现（gn 4→6），"
                    "正文全程无逐字增量（dom_len 恒 2018），终态后卡片更新（deleg=1）；"
                    "核侧 txt_len 0→145→266→1439 分段增长——D-3 画像：登记即时、Cherry 文本流缺席。")
doc["assert_4_streaming"] = j4
doc["verdict"] = "已闭合" if (doc.get("assert_1_core", {}).get("assert_1_core")
                              and doc["assert_3_ledger_rerun"]["assert_3_ledger_four_values"]) else "未闭合"
with open(EV, "w", encoding="utf-8") as f:
    json.dump(doc, f, ensure_ascii=False, indent=1)

print("events:", types)
print("four_value_in_evidence:", hit_ev)
print("conclusion_field_raw:", json.dumps(concl_val, ensure_ascii=False), "| strict:", strict_field)
print("assert_3 rerun:", doc["assert_3_ledger_rerun"]["assert_3_ledger_four_values"])
print("verdict:", doc["verdict"])
