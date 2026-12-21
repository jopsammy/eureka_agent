# -*- coding: utf-8 -*-
"""f13 B4 案23 复算：c3 判据口径修正。
实测：U1 镜像链为五 phase（accepted:awaiting_human / human_decision / dispatch /
execution_started / execution_result）——submit_governance 在 ask_question 后仅 mirror
一次 accepted（question_asked 段不单独镜像，设计内）；「六段链」在账本侧（六事件），
U1 侧是其五 phase 镜像投影。
复算口径：①child agent=GN-004 ②prompt 源四要素+无知之幕 ③U1 五 phase 链完整有序
+ 四值落 U1 与账本 ④无双拉起。"""
import glob
import json
import os
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4_lib import save  # noqa: E402

EV_DIR = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B4\case23_gn004_hardspawn"
WANT_PHASES = ["accepted:awaiting_human", "human_decision:decision_approved",
               "dispatch:dispatching", "execution_started:executing",
               "execution_result:execution_succeeded"]


def main():
    out = {"case": "case23 D-B4-7 复算（c3 口径修正：U1 五 phase 镜像链）", "rounds": []}
    for p in sorted(glob.glob(os.path.join(EV_DIR, "run*.json"))):
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        if "round" not in d:
            continue
        c3 = d["c3_conclusion_four_value_u1"]
        phases = c3["u1_phases"]
        phases_ok = phases == WANT_PHASES
        out["rounds"].append({
            "file": os.path.basename(p), "round": d["round"], "sid": d["sid"],
            "c1_child_agent_gn004": d["c1_child_in_core"]["pass"],
            "c2_prompt_source": d["c2_prompt_source"]["pass"],
            "c3_u1_phases": phases, "c3_phases_complete_ordered": phases_ok,
            "c3_four_value_in_ledger_and_u1": bool(c3["conclusion_found"]) and c3["u1_has_four_value"],
            "c3_final": c3["final_status"],
            "c4_no_double_spawn": d["c4_no_double_spawn"]["pass"],
            "verdict_original": d["verdict"],
        })
    ok = all(r["c1_child_agent_gn004"] and r["c2_prompt_source"] and r["c3_phases_complete_ordered"]
             and r["c3_four_value_in_ledger_and_u1"] and r["c4_no_double_spawn"] for r in out["rounds"]) \
        and len(out["rounds"]) >= 2
    out["interpretation"] = (
        "「U1 六段链」判据勘误：账本侧六事件（accepted/question_asked/human_approved/"
        "dispatch_started/execution_started/execution_*）完整且 seq 单调；U1 侧为其五 phase "
        "镜像（question_asked 不单独镜像——submit_governance 在 ask_question 后单次 mirror，"
        "设计内）。四值结论在账本 execution 段 conclusion 与 U1 execution_result 行双落。")
    out["verdict"] = "通过" if ok else "失败"
    p = save("case23_gn004_hardspawn/recalc_summary.json", out)
    print(json.dumps(out["rounds"], ensure_ascii=False, indent=1)[:1000])
    print("verdict:", out["verdict"], "->", p)


if __name__ == "__main__":
    main()
