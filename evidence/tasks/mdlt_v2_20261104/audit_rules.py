"""MDLT v2 回审判据（只读审计用，不构成产品合规判据）。

四值：维持绿 / 降级 UNDECIDABLE / 降级 BLOCKED / 需重跑；另设“不适用”用于
非 MDLT 或已自判不可判定的记录（不计入四值统计）。
"""

VERDICT_KEEP = "维持绿"
VERDICT_UNDECIDABLE = "降级 UNDECIDABLE"
VERDICT_BLOCKED = "降级 BLOCKED"
VERDICT_RERUN = "需重跑"
VERDICT_NA = "不适用"


def classify(checks, ui_form_only=False):
    """按 AGENTS §4.13 MDLT v2 七项检查给出回审结论。

    checks 键：
      preflight: full | partial | none | failed | n/a
      long_poll: bool（>5min 或 360s+60s 类固定长轮询）
      needle_only: bool（判据仅为 DOM needle>0）
      behavior_chain: full | ui_only | none
      selfcheck: bool（观测动作发生性自检）
      redfirst: bool（反事实/两跑红先证）
      watchdog: bool（代码级 watchdog / hard deadline / 子进程 timeout）
      four_value: bool（PASS/FAIL/BLOCKED/UNDECIDABLE 分离）
    """
    pre = checks.get("preflight")

    # 1. 前置门明确失败：BLOCKED，不得判产品红/绿。
    if pre == "failed":
        return VERDICT_BLOCKED

    # 2. 判据本身不足以区分用户 prompt 与助手输出：弱判据，不能维持绿。
    if checks.get("needle_only"):
        return VERDICT_UNDECIDABLE

    # 3. 行为链未发生，或仅 UI 点选而声称行为结论：不可判定。
    behavior = checks.get("behavior_chain")
    if behavior == "none":
        return VERDICT_UNDECIDABLE
    if behavior == "ui_only" and not ui_form_only:
        return VERDICT_UNDECIDABLE

    # 4. 固定长轮询违反 §4.16：必须重跑。
    if checks.get("long_poll"):
        return VERDICT_RERUN

    # 5. 纯 UI 形态验证（§4.13 允许 UI 手法单独收口）：
    #    只要求前置门 + 器械自检 + 红先证；不要求 agent 行为链/四值。
    if ui_form_only:
        if pre == "full" and checks.get("selfcheck") and checks.get("redfirst"):
            return VERDICT_KEEP
        return VERDICT_RERUN

    # 6. 前置门不完整/缺失：v2 下不可直接维持绿，需重跑。
    if pre in ("partial", "none", "n/a"):
        return VERDICT_RERUN

    # 7. 器械自检/红先证缺失：无法证明观测动作发生且判据非恒真。
    if not checks.get("selfcheck") or not checks.get("redfirst"):
        return VERDICT_UNDECIDABLE

    # 8. 无代码级止损：协议违规，需重跑。
    if not checks.get("watchdog"):
        return VERDICT_RERUN

    # 9. 无四值分离：前置失败无法与产品失败分离，需重跑。
    if not checks.get("four_value"):
        return VERDICT_RERUN

    return VERDICT_KEEP
