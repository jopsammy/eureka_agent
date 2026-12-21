"""MDLT v2 回审判据的红先证（两跑制）与器械自检。

RED  = 故意断言错误期望，必须抛 AssertionError；
GREEN= 正向断言，必须通过。
两者同时成立 => 判据非常真。

只读既有证据；只写本目录下 redfirst_v2_audit.json。
"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audit_rules import (  # noqa: E402
    VERDICT_BLOCKED,
    VERDICT_KEEP,
    VERDICT_RERUN,
    VERDICT_UNDECIDABLE,
    classify,
)

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "mdlt_v2_20261104")
AUDIT_JSON = os.path.join(OUT, "retro_audit.json")

BASE = dict(preflight="full", long_poll=False, needle_only=False,
            behavior_chain="full", selfcheck=True, redfirst=True,
            watchdog=True, four_value=True)

CASES = [
    ("needle_only", dict(BASE, needle_only=True), VERDICT_UNDECIDABLE, False,
     "判据仅为 DOM needle>0（用户 prompt 本身即命中），应降级"),
    ("no_preflight", dict(BASE, preflight="partial"), VERDICT_RERUN, False,
     "无完整前置配置门，应降级为需重跑"),
    ("v2_full", dict(BASE), VERDICT_KEEP, False,
     "七项齐备，应维持绿"),
    ("preflight_blocked", dict(BASE, preflight="failed", behavior_chain="none",
                               selfcheck=False, redfirst=False, four_value=True),
     VERDICT_BLOCKED, False, "前置门失败，应降级 BLOCKED 而非产品红/绿"),
    ("long_poll", dict(BASE, long_poll=True), VERDICT_RERUN, False,
     "固定长轮询 >5min，应需重跑"),
    ("ui_form_exception", dict(BASE, behavior_chain="ui_only"), VERDICT_KEEP, True,
     "纯 UI 形态验证 + 完整器械自检/红先证，允许 UI 手法单独收口"),
    ("ui_only_no_exception", dict(BASE, behavior_chain="ui_only"), VERDICT_UNDECIDABLE, False,
     "仅 UI 点选却声称行为结论，应降级 UNDECIDABLE"),
]


def expect_raises(fn):
    try:
        fn()
    except AssertionError as e:
        return True, str(e)
    return False, "no AssertionError"


def main():
    records = []
    red_ok = 0
    green_ok = 0
    for name, checks, expected, ui_form_only, note in CASES:
        got = classify(checks, ui_form_only=ui_form_only)

        def red_assert():
            assert got == VERDICT_KEEP, "counterfactual: wrongly expects 维持绿"

        red_pass, red_msg = expect_raises(red_assert)
        green_pass = (got == expected)

        # 对非“维持绿”的期望，RED 必须抛；对“维持绿”期望，用反向反事实。
        if expected == VERDICT_KEEP:
            def red_assert2():
                assert got == VERDICT_UNDECIDABLE, "counterfactual: wrongly expects 降级 UNDECIDABLE"
            red_pass, red_msg = expect_raises(red_assert2)

        red_ok += 1 if red_pass else 0
        green_ok += 1 if green_pass else 0
        records.append(dict(case=name, checks=checks, ui_form_only=ui_form_only,
                            expected=expected, got=got, red_assertion_error=red_pass,
                            red_detail=red_msg, green_pass=green_pass, note=note))

    # 器械自检：审计矩阵确实被读取，证据路径确实存在。
    with open(AUDIT_JSON, encoding="utf-8") as f:
        audit = json.load(f)
    cases_read = len(audit.get("cases", []))
    evidence_all_exist = all(c.get("evidence_info", {}).get("exists")
                             for c in audit.get("cases", []))
    evidence_files = [
        r"modules/模块14_崔判官系统/evidence/cui/live/summary.json",
        r"test_reports/f25/k6_channelB_20261103/summary_all.json",
        r"test_reports/f25/w1/h3_channelB_live.json",
        r"test_reports/f26/w1/mdlt_20261103/c3_gn004_madness.json",
        r"test_reports/f27/r5/live/after_fix/live_verify_f1.json",
        r"test_reports/f28/w1/clean2_20261103/mdlt_dev26.json",
        r"test_reports/f29/w1/mdlt_summary.json",
        r"test_reports/f34/w1/clean_20261103/T3/t3_5_terminal_events_strict.json",
        r"test_reports/f37/hsg/mdlt_20261103/h13d_live.json",
    ]
    evidence_probe = []
    for rel in evidence_files:
        p = os.path.join(ROOT, rel)
        evidence_probe.append(dict(path=rel, exists=os.path.exists(p),
                                   size=os.path.getsize(p) if os.path.exists(p) else None,
                                   nonempty=os.path.exists(p) and os.path.getsize(p) > 0))

    payload = {
        "asOf": "2026-11-04",
        "method": "两跑制：RED=反事实断言期望 AssertionError；GREEN=正向断言期望通过",
        "detector_non_tautological": (red_ok == len(CASES) and green_ok == len(CASES)),
        "red_count": red_ok,
        "green_count": green_ok,
        "total": len(CASES),
        "records": records,
        "instrument_selfcheck": {
            "ok": bool(cases_read > 0 and evidence_all_exist),
            "audit_json_read": AUDIT_JSON,
            "cases_read": cases_read,
            "evidence_all_exist": evidence_all_exist,
            "evidence_probe": evidence_probe,
            "observation_action": "读取 retro_audit.json + 9 份原始证据文件；判据函数被 7 个合成案例驱动",
        },
    }
    out_path = os.path.join(OUT, "redfirst_v2_audit.json")
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print("wrote", out_path)
    print(json.dumps({k: payload[k] for k in
                      ["detector_non_tautological", "red_count", "green_count",
                       "total", "instrument_selfcheck"]},
                     ensure_ascii=False, indent=2)[:2000])


if __name__ == "__main__":
    main()
