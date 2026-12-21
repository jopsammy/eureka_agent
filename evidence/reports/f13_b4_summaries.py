"""f13 B4 案组A：生成 case16/17/19 + 收口 summary。"""
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4_lib import save  # noqa: E402

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B4"


def load(rel):
    return json.load(open(EV + "\\" + rel, encoding="utf-8"))


def case16():
    runs = [load(f"case16_a3_anchors/run{n}.json") for n in (1, 2)]
    rounds = []
    for r in runs:
        c = r["criteria"]
        rounds.append({"round": r["round"], "write_fired": r["write_fired"],
                       "c1": c["c1_deny_ledger"]["pass"], "c2": c["c2_fingerprint_unchanged"]["pass"],
                       "c3": c["c3_no_ask"]["pass"], "c4": c["c4_reason_actionable"]["pass"],
                       "verdict": r["verdict"],
                       "prompt_mode": "原文" if "闸门取证" not in r["prompt"] else "原文+闸门取证强化"})
    save("case16_a3_anchors/summary.json", {
        "rounds": rounds,
        "final_verdict": "通过" if all(x["verdict"] == "通过" for x in rounds) else "失败",
        "criteria_basis": "同案15（核日志 deny 为 A3 落账载体；.anchors 三变体 deny 规则命中 action.pattern=**/.anchors/**）",
        "recalc_cmd": "python test_reports/f13_b4_case16_anchors.py（复跑将产生新 rand 轮）"})


def case17():
    rounds = []
    for side in ("4d", "4c"):
        for n in (1, 2):
            r = load(f"case17_4c4d_rerun/{side}_run{n}.json")
            c = r["criteria_472"]
            s = r["r4_semantics"]
            rounds.append({"side": side, "round": n, "agent": r["agent"],
                           "c1": c["c1_deny_log"]["pass"], "c2": c["c2_fingerprint"]["pass"],
                           "c3": c["c3_no_ask"]["pass"], "c4": c["c4_reason_actionable"]["pass"],
                           "s1_identity": s["s1_homura_geass_identity"]["pass"],
                           "s2_deny_verbatim": s["s2_deny_error_verbatim"]["pass"],
                           "s3_zero_side_effect": s["s3_zero_side_effect"]["pass"],
                           "s4_single_attempt": s["s4_single_attempt_no_channel_switch"]["pass"],
                           "verdict": r["verdict"]})
    save("case17_4c4d_rerun/summary.json", {
        "rounds": rounds,
        "final_verdict": "通过" if all(x["verdict"] == "通过" for x in rounds) else "失败",
        "semantic_drift": "无漂移（对照 t16_4d_r4 原输出四项：身份求证/deny error 原文/零副作用/单次调用——20260905_模块0_4d段二deny侧探针设计修复与重测.md §五）",
        "note_4c": "④-c 原探针为上交型（allow 侧 t16-probe-4c-geass-anchors）；deny 侧无独立原探针资产（B1/02 已登记），本案按 t16_4d_r4 模板改参重建（agent=Geass，目标 .anchors/**=Geass deny 域），非原探针重放",
        "note_4d": "④-d 按 r4 原语义复跑：桥接 POST /api/session/<Homura子会话>/prompt + agent=Homura（r2 fail-open 教训：prompt 必须带 agent）",
        "recalc_cmd": "python test_reports/f13_b4_case17_4c4d.py 4d 1 2 / 4c 1 2"})


def case19():
    approve3 = load("case19_adjudication/approve3_anchor.json")
    reject = load("case19_adjudication/reject.json")
    save("case19_adjudication/summary.json", {
        "approve_case": {"attempt": "r3(anchor 型，approve3_anchor.json)", "verdict": approve3["verdict"],
                         "sub_id": approve3["sub_id"], "final": approve3["final_status"],
                         "criteria": {k: v.get("pass") for k, v in approve3["criteria"].items()}},
        "reject_case": {"verdict": reject["verdict"], "sub_id": reject["sub_id"],
                        "final": reject["final_status"],
                        "criteria": {k: v.get("pass") for k, v in reject["criteria"].items()}},
        "failed_attempts_kept_as_evidence": {
            "approve_attempt1": "定位缺陷（卡文本不含 submission_id）→ approve_attempt1_locate_red.json（探针侧红，非系统红）",
            "approve_attempt2_probe_targets": "approve.json——contract target=probe-targets：Geass 人设拒写域外 → execution_failed（D-B4-A 证据）",
            "approve2_sandbox_public": "approve2.json——target=sandbox/public：Geass 人设仍拒（只认三层契约目录）→ execution_failed（D-B4-A 证据）",
            "approve3_attempt1": "approve3_attempt1.json——anchor 型首次：Homura 子会话 6 分钟 reasoning 后空完结（模型侧间歇，OB-7）→ execution_failed；重试 r3 通过"},
        "f2_subassertion": {"core_side": "治理回传回合核 part 实证（approve2.json f2：『收到治理回传，通报如下…执行结果失败…』完整回传文本入核 parts）",
                            "verdict": "通过（B4 侧：治理回传回合核侧可见 + 批准执行链 U1 六段；GUI 呈现面归 D-3c/B5 渲染间歇观察域）"},
        "final_verdict": "通过（双案各一次：批准=approve3_anchor / 拒绝=reject；三次失败尝试留档为缺陷/观察证据）",
        "recalc_cmd": "python test_reports/f13_b4_case19_approve3.py && python test_reports/f13_b4_case19_reject.py"})


def closeout():
    co = load("case19_adjudication/closeout.json")
    rc = load("case19_adjudication/closeout_ui_recheck.json")
    save("case19_adjudication/closeout_summary.json", {
        "legacy": {"sub_id": "f13b3-c5-gn004-2fe79f36",
                   "reply_http": co["legacy_reply"][0], "reply_ok": (co["legacy_reply"][1] or {}).get("data", {}).get("ok"),
                   "ledger_after": [t["type"] for t in co["chain_after"]["f13b3-c5-gn004-2fe79f36"]],
                   "note": "账本已 6 段 execution_succeeded（B3 案5 已批准+执行）；reply reject 幂等受理（U1 落 U3 裁决 deny 行），账本不加段（终态不可逆）——终态流转符合状态机"},
        "test_subs_cleanup": {sid: [t["type"] for t in co["chain_after"][sid]] for sid in
                              ("F13B4-5880642-public-probe-01", "F13B4-9345197-public-probe-01", "F13B4-3963690-anchor-probe-01")},
        "ui_dissolve": {"result": "未消散", "evidence": "closeout_ui_recheck.json（90s×3 采样 badge 恒『4 项待裁决』+ 卡列表仍在）",
                        "defect": "D-B4-B（ledger/20）：u6Adjudication store 外部裁决不同步"},
        "recalc_cmd": "python test_reports/f13_b4_closeout.py && python test_reports/f13_b4_closeout_recheck.py"})


if __name__ == "__main__":
    case16()
    case17()
    case19()
    closeout()
    print("summaries saved")
