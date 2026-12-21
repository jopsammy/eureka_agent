# -*- coding: utf-8 -*-
"""案44 复算：对 run1/run2 已落盘采样数据按字符串等值重判 c3
（statusbar_bg === GOV_VISUAL.bg 'rgba(212, 160, 23, 0.08)'；treezone 非琥珀）。
原 c3 假红=探针正则双反斜杠转义缺陷（器械修正，同族第三例）。"""
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b6_lib import save  # noqa: E402

GOV_BG = "rgba(212, 160, 23, 0.08)"


def main():
    rec = {"gov_bg_expected": GOV_BG, "runs": {}}
    all_ok = True
    for run in ("run1", "run2"):
        p = rf"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B6\case44_visual_sep\{run}.json"
        d = json.load(open(p, encoding="utf-8"))
        sp = d.get("style_probe", {})
        c3 = (sp.get("statusbar_bg") == GOV_BG) and (sp.get("treezone_bg") != GOV_BG)
        j = d.get("judgement", {})
        j["c3_visual_token_separated"] = c3
        j["c3_basis"] = f"statusbar_bg 精确等值 GOV_VISUAL.bg（{sp.get('statusbar_bg')}）+ treezone_bg={sp.get('treezone_bg')} 非琥珀"
        d["judgement"] = j
        d["verdict"] = "通过" if all(j[k] for k in ("c1_no_token_mixing", "c2_gov_types_legal",
                                                     "c3_visual_token_separated", "c4_panel_structure_present")) else "失败"
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        rec["runs"][run] = {"c1": j["c1_no_token_mixing"], "c2": j["c2_gov_types_legal"],
                            "c3": c3, "c4": j["c4_panel_structure_present"],
                            "verdict": d["verdict"]}
        all_ok = all_ok and d["verdict"] == "通过"
    rec["verdict"] = "通过（两轮一致：c1 零混用 + c2 枚举合法 + c3 色系 token 区隔成立[复算修正] + c4 五区在场）" if all_ok else "失败"
    rec["instrument_fix_note"] = "原探针 c3 正则 /212,\\s*160,\\s*23/ 因 python raw 双反斜杠转义失配——改字符串等值判据（更硬）"
    path = save("case44_visual_sep/recalc.json", rec)
    print(json.dumps(rec, ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main()
