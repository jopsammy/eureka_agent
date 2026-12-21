# -*- coding: utf-8 -*-
"""F16 E5 汇总：读五案 e5_redgreen_*.json → e5_summary.json（五类 → 红/绿/承重 → 判定矩阵）。"""
import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = ["swallowed", "duplicate", "fracture", "dead_button", "empty_session"]


def main():
    matrix = {}
    for name in CASES:
        p = os.path.join(HERE, f"e5_redgreen_{name}.json")
        d = json.load(open(p, encoding="utf-8"))
        steps = d.get("i8_steps", {})
        ev = d.get("evidence", [])
        red_anchor = next((e.get("red_attribution_anchor") for e in ev if e.get("red_attribution_anchor")), None)
        matrix[name] = {
            "invariant": d.get("invariant"),
            "defect_injection": d.get("defect_injection"),
            "overall": d.get("overall"),
            "steps": steps,
            "red_attribution": red_anchor and red_anchor.get("attribution"),
            "blocked": d.get("blocked"),
            "env_preflight": d.get("env_preflight"),
            "evidence_file": f"e5_redgreen_{name}.json",
        }
    all_pass = all(m["overall"] is True for m in matrix.values())
    summary = {
        "task": "F16 E5 · 渲染层对抗用例集（CP5 → 跃迁 L5）",
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "J5": "五类用例在缺陷存在时为红、修复后（消融缺陷注入）为绿——每类过 I8 两跑 + 承重四步",
        "J5_verdict": "达成" if all_pass else "未达成",
        "matrix": matrix,
        "cases": CASES,
        "regression_targets": {
            "swallowed": "F19（吞显示/滞留族——判据在吞显示缺陷存在时红）",
            "duplicate": "F19（委派块渲染两次 keptLocal 未去重——修复后 ③ 应转绿）",
            "fracture": "F17/F19（流式渲染中途送显停止——断裂检出）",
            "dead_button": "F18（返回主会话死按钮 Sessions.tsx:334-336——修复后 ③ 应转绿）",
            "empty_session": "F19（空会话误渲染残留/双显族——修复后 ③ 应转绿）",
        },
        "notes": [
            "缺陷注入全部页内运行时桩（CDP evaluate 拦截器/补丁），零产品代码改动，reload 即消",
            "fracture 首跑器械假红实录：dev 窗口最小化 ⇒ rAF ~1fps ⇒ GREEN 假红 ⇒ 检出后固化 ensure_dev_window_visible() 前置门（e5_case_lib.py）",
            "dead_button 缺陷态为产品既有缺陷（非注入），GREEN=健康入口代理修复后对照，F18 修复后本案 ③ 应转绿",
        ],
    }
    out = os.path.join(HERE, "e5_summary.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(f"J5_verdict={summary['J5_verdict']} written {out}")
    return summary


if __name__ == "__main__":
    main()
