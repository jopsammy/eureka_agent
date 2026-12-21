"""生成 MDLT v2 回审机读矩阵与人读表。

只读既有证据；只写本目录下 retro_audit.json / retro_audit.md。
"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audit_rules import (  # noqa: E402
    VERDICT_BLOCKED,
    VERDICT_KEEP,
    VERDICT_NA,
    VERDICT_RERUN,
    VERDICT_UNDECIDABLE,
    classify,
)

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "mdlt_v2_20261104")

CASES = [
    # ---------------- f25 ----------------
    dict(
        branch="f25", case="K6B 条件加载（正/负各 3 例）",
        evidence="test_reports/f25/k6_channelB_20261103/summary_all.json",
        checks=dict(preflight="partial", long_poll=False, needle_only=False,
                    behavior_chain="full", selfcheck=True, redfirst=True,
                    watchdog=True, four_value=False),
        reason="真实 dev 注入→governance_submit→GN-004 链成立，红先证/自检/240s deadline 齐；但前置门缺 agent API、端口三源、provider 三项，且只有三值、无 BLOCKED/UNDECIDABLE 分离。",
    ),
    dict(
        branch="f25", case="H3 现状对齐（真实回合）",
        evidence="test_reports/f25/w1/h3_channelB_live.json",
        checks=dict(preflight="partial", long_poll=True, needle_only=False,
                    behavior_chain="full", selfcheck=True, redfirst=True,
                    watchdog=True, four_value=False),
        reason="真实注入→Homura 子会话→三件事成立；但单案从 started 20:37:59 到 final 20:45:40 约 461s，超过 §4.16 单次 ≤5min；状态档另记 20:52 与 live 不一致，且前置门不完整。",
    ),
    dict(
        branch="f25", case="K6 runtime 半 live（非 dev/renderer）",
        evidence="test_reports/f25/runtime_20261104/README.md",
        checks=dict(preflight="n/a", long_poll=False, needle_only=False,
                    behavior_chain="none", selfcheck=True, redfirst=True,
                    watchdog=True, four_value=False),
        reason="README 自认 dev 渲染层→桥环未覆盖、当前不可判定；半 live 只证明从生产同形状事件到 GN-004 的链路，不能作为完整 MDLT 绿证。",
    ),
    dict(
        branch="f25", case="2026-11-01 MDLT 计划（未执行）",
        evidence="test_reports/f25/w1/channelB_mdlt_status.json",
        checks=None, verdict=VERDICT_NA,
        reason="原文已判当前不可判定（无 dev 窗口/无 live 授权），无绿证可回审。",
    ),
    # ---------------- f26 ----------------
    dict(
        branch="f26", case="C3 狂奔档 GN-004 派发",
        evidence="test_reports/f26/w1/mdlt_20261103/c3_gn004_madness.json",
        checks=dict(preflight="partial", long_poll=False, needle_only=False,
                    behavior_chain="full", selfcheck=True, redfirst=True,
                    watchdog=False, four_value=False),
        reason="真实 dev 注入→governance_submit→GN-004 dispatch→execution_succeeded 成立；但无代码级 watchdog/子进程 timeout，前置门缺 agent API/端口三源/provider，且无四值分离。",
    ),
    dict(
        branch="f26", case="C2 chat 子句（负例）",
        evidence="test_reports/f26/w1/mdlt_20261103/c2_c5_chat.json",
        checks=dict(preflight="partial", long_poll=False, needle_only=False,
                    behavior_chain="full", selfcheck=True, redfirst=True,
                    watchdog=False, four_value=False),
        reason="真实 chatbox 注入负例（u1_delta=0 / kernel_delta=0）成立；但同 C3，缺 watchdog 与完整前置门/四值。",
    ),
    dict(
        branch="f26", case="C9 指挥档装配（2026-11-04）",
        evidence="test_reports/f26/w1/c9_prompt_wire_20261104/README.md",
        checks=dict(preflight="partial", long_poll=False, needle_only=False,
                    behavior_chain="full", selfcheck=True, redfirst=True,
                    watchdog=False, four_value=False),
        reason="真实 eureka 回合 + 核 prompt 三档读回 + GN-004 spotcheck 成立；但无全局 watchdog、前置门不完整、无四值分离。",
    ),
    dict(
        branch="f26", case="UI 活测（README 曾称通道 B/MDLT）",
        evidence="test_reports/f26/w1/ui_live_20261103/README.md",
        checks=dict(preflight="partial", long_poll=False, needle_only=False,
                    behavior_chain="ui_only", selfcheck=True, redfirst=False,
                    watchdog=False, four_value=False),
        reason="README 标题称“通道 B（MDLT）”，实际为档位/两态 UI 点选 + 开关采样，无提示词注入→agent 行为逐环链；MDLT 结论不成立（其 UI 形态证据可另作 UI 级）。",
    ),
    dict(
        branch="f26", case="C5 入口门 UI 探针",
        evidence="test_reports/f26/w1/c5_f25_entry_gate_20261104/c5_gate_mdlt.json",
        checks=None, verdict=VERDICT_NA,
        reason="纯 UI 入口显隐/刷新验证，非提示词驱动行为链；不作为 MDLT 绿证。",
    ),
    dict(
        branch="f26", case="C2 六组合矩阵（wp8）",
        evidence="test_reports/f26/wp8_matrix/channel_b_wp5_wp8_bridge_new.json",
        checks=None, verdict=VERDICT_NA,
        reason="UI↔桥六组合矩阵，非 agent 行为链 MDLT；UI 级证据可维持其 UI 结论。",
    ),
    dict(
        branch="f26", case="clean 收口（C5/C9 未闭合）",
        evidence="test_reports/f26/w1/clean_20261103/README.md",
        checks=None, verdict=VERDICT_NA,
        reason="无新增 MDLT 绿证；C5/C9 原文未闭合/闸门包，C2 以 UI 矩阵复核。",
    ),
    # ---------------- f27 ----------------
    dict(
        branch="f27", case="R5 F1 真机复验（集群树/子代理）",
        evidence="test_reports/f27/r5/live/after_fix/live_verify_f1.json",
        checks=dict(preflight="partial", long_poll=False, needle_only=False,
                    behavior_chain="full", selfcheck=True, redfirst=True,
                    watchdog=False, four_value=False),
        reason="真实 dev 注入→general 子代理→树 19 节点/根 running 成立，修复前红与修复后绿有对照；但无完整前置门/全局 watchdog，且为 2026-10-24 旧装置。",
    ),
    dict(
        branch="f27", case="reload 假 working 修复复测",
        evidence="test_reports/f27/w1/reload_fix_20261103/README.md",
        checks=dict(preflight="partial", long_poll=False, needle_only=False,
                    behavior_chain="full", selfcheck=True, redfirst=True,
                    watchdog=False, four_value=False),
        reason="reload 类器械自检（timeOrigin/nav_type）与跨版本红先证成立，无假 working；但前置门仅 ENV_GATE（无 agent API/端口三源/provider），且无全局 watchdog。",
    ),
    dict(
        branch="f27", case="终端冻结 UI 实机",
        evidence="test_reports/f27/r5/terminal_freeze_real_live_final.json",
        checks=dict(preflight="none", long_poll=False, needle_only=False,
                    behavior_chain="ui_only", selfcheck=False, redfirst=False,
                    watchdog=False, four_value=False),
        reason="UI 点击终止后的显示采样，无提示词注入、无器械自检/红先证；只能作 UI 观感旁证，不能作 MDLT 绿证。",
    ),
    dict(
        branch="f27", case="B6/技术收尾（通道 A）",
        evidence="test_reports/f27/final_tech/REPORT.md",
        checks=None, verdict=VERDICT_NA,
        reason="纯代码与单测交付，未启动 dev，不构成通道 B。",
    ),
    # ---------------- f28 ----------------
    dict(
        branch="f28", case="clean2 fork/revert MDLT",
        evidence="test_reports/f28/w1/clean2_20261103/mdlt_dev26.json",
        checks=dict(preflight="partial", long_poll=False, needle_only=False,
                    behavior_chain="full", selfcheck=True, redfirst=True,
                    watchdog=False, four_value=False),
        reason="真实 dev 注入→UI fork/revert→桥/核/账本逐环机判，旧桥红先证成立；但前置门未含 agent API/端口三源/provider，无全局 watchdog，且 C8 回退判据未达成。",
    ),
    dict(
        branch="f28", case="clean compact 200 + 真实回合",
        evidence="test_reports/f28/w1/clean_20261103/channel_b_live.json",
        checks=dict(preflight="partial", long_poll=False, needle_only=False,
                    behavior_chain="full", selfcheck=True, redfirst=True,
                    watchdog=False, four_value=False),
        reason="真实注入→compact 200/true + fork 同 key 同 child，旧桥/旧核红先证成立；但前置门不完整、无全局 watchdog/四值，渲染层头仅私有桥代偿。",
    ),
    dict(
        branch="f28", case="C8 回退演练（旧假绿已修正）",
        evidence="test_reports/f28/w1/clean2_20261103/rollback_drill.json",
        checks=None, verdict=VERDICT_NA,
        reason="非 MDLT；旧 routes_removed 自指假绿已在 clean2 修正为严格判定，且 c8_rollback_criterion_met=false，已自降级为“回退判据未达成”。",
    ),
    dict(
        branch="f28", case="WP3 chatbox 菜单（无通道 B）",
        evidence="test_reports/f28/wp3_chatbox/SUMMARY.md",
        checks=None, verdict=VERDICT_NA,
        reason="原文明确“通道 B（MDLT）未执行”；仅静态/单测与 UI 接线。",
    ),
    dict(
        branch="f28", case="WP4 topics / WP5-6 UI 矩阵",
        evidence="test_reports/f28/wp4_topics/channel_b_wp4.json",
        checks=None, verdict=VERDICT_NA,
        reason="UI 状态/菜单矩阵，非提示词驱动行为链；归 UI 级证据。",
    ),
    dict(
        branch="f28", case="C5 wire/agents UI 实机",
        evidence="test_reports/f28/w1/c5_wire_20261103/c5_live.json",
        checks=None, verdict=VERDICT_NA,
        reason="真实回合 + 菜单点击的 UI 级验证，未见独立器械自检/红先证文档；不按 MDLT 绿证采信。",
    ),
    # ---------------- f29 ----------------
    dict(
        branch="f29", case="WP1 八环 UI 探针（含环 7 不可判定）",
        evidence="test_reports/f29/w1/mdlt_summary.json",
        checks=dict(preflight="full", long_poll=False, needle_only=False,
                    behavior_chain="ui_only", selfcheck=True, redfirst=True,
                    watchdog=False, four_value=False),
        ui_form_only=True,
        reason="纯 UI 形态（设置页探测按钮/路由/六标物/init 落盘）验证，§4.13 允许 UI 手法单独收口；环 1 器械自检 + 环 8 红先证 18/18 齐，环 7 已显式当前不可判定。",
    ),
    dict(
        branch="f29", case="WP2/4/5/6 channelB（UI/配置直读）",
        evidence="test_reports/f29/w2/wp6_channelB.json",
        checks=None, verdict=VERDICT_NA,
        reason="UI/配置读回与迁移对话框验证，非提示词驱动 agent 行为链；不按 MDLT 绿证采信。",
    ),
    dict(
        branch="f29", case="WP1 首轮（未启动 dev）",
        evidence="test_reports/f29/w1/channel_B_status.md",
        checks=None, verdict=VERDICT_NA,
        reason="原文已判当前不可判定（挂点缺失、未启动 dev），无绿证。",
    ),
    # ---------------- f34 ----------------
    dict(
        branch="f34", case="T3-5 严格覆盖（guard subtree）",
        evidence="test_reports/f34/w1/clean_20261103/T3/t3_5_terminal_events_strict.json",
        checks=dict(preflight="full", long_poll=False, needle_only=False,
                    behavior_chain="full", selfcheck=True, redfirst=True,
                    watchdog=True, four_value=True),
        reason="真实模型/核/子代理注入 + guard 驱动四层链；preflight（端口/owner/lease/sidecar/资源）、300s case deadline + 600s watchdog、12/12 自检、红先证、四值分离齐。",
    ),
    dict(
        branch="f34", case="CASE0FG2 前台卡死解锁",
        evidence="test_reports/f34/w1/clean_20261103/CASE0FG2/case0fg2_unlock.json",
        checks=dict(preflight="full", long_poll=False, needle_only=False,
                    behavior_chain="full", selfcheck=True, redfirst=True,
                    watchdog=True, four_value=True),
        reason="真实前台 task→子 bash sleep 120→guard 仲裁→父 task settle→根恢复；preflight/止损/自检/红先证齐。",
    ),
    dict(
        branch="f34", case="ROOTGATE 严格门样本",
        evidence="test_reports/f34/w1/clean_20261103/ROOTGATE/root_gate.json",
        checks=dict(preflight="full", long_poll=False, needle_only=False,
                    behavior_chain="full", selfcheck=True, redfirst=True,
                    watchdog=True, four_value=True),
        reason="真实根 busy 样本只到严格门（root_strict_pending / 未终止），原文未把 root-auto 冒充绿；在“严格门样本”范围内维持绿。",
    ),
    dict(
        branch="f34", case="f34e fake harness（通道 A）",
        evidence="test_reports/f34/f34e/REPORT.md",
        checks=None, verdict=VERDICT_NA,
        reason="fake 核/桥 harness，原文自认真实 MDLT 未跑；2026-10-21 补跑为旧口径，不按 v2 绿证采信。",
    ),
    dict(
        branch="f34", case="2026-11-03 T3 layered/record（支撑证据）",
        evidence="test_reports/f34/w1/t3_live_layered_20261103/live_layered_strict.json",
        checks=None, verdict=VERDICT_NA,
        reason="作为 clean_20261103 T3-5 的前序支撑，不单独重复计数。",
    ),
    # ---------------- f37 ----------------
    dict(
        branch="f37", case="H-13d live 真实产品回合",
        evidence="test_reports/f37/hsg/mdlt_20261103/h13d_live.json",
        checks=dict(preflight="partial", long_poll=False, needle_only=False,
                    behavior_chain="full", selfcheck=True, redfirst=True,
                    watchdog=False, four_value=False),
        reason="真实 dev 注入→eureka 回合→read 工具→HSG archive 86/五视图，注入/核/受保护面自检与 10/10 红先证齐；但前置门缺 agent API/端口三源/provider，且无全局 watchdog/四值。",
    ),
    dict(
        branch="f37", case="H-13d local harness（标题称 MDLT）",
        evidence="test_reports/f37/hsg/h13/d/channel_b.json",
        checks=dict(preflight="none", long_poll=False, needle_only=False,
                    behavior_chain="ui_only", selfcheck=True, redfirst=True,
                    watchdog=False, four_value=False),
        reason="原文自标 local_harness_mdlt / not_product_dev=true，是本地 dist harness 的 UI 交互，不是产品 dev MDLT；标题中的“channel B（MDLT）”应降级为本地 harness。",
    ),
    dict(
        branch="f37", case="H-11 本地 harness / 入口速度",
        evidence="test_reports/f37/hsg/h11/mdlt_entry_speed.md",
        checks=None, verdict=VERDICT_NA,
        reason="原文明确 product-live 未执行、counted_as_green=False；仅静态 UI 速度对比，不是 MDLT。",
    ),
    dict(
        branch="f37", case="C-HSG-16 S1-S4 真实信号链",
        evidence="test_reports/f37/hsg/mdlt_20261103/chsg16_live.json",
        checks=dict(preflight="partial", long_poll=False, needle_only=False,
                    behavior_chain="full", selfcheck=True, redfirst=True,
                    watchdog=False, four_value=False),
        reason="真实注册/四边界 signal_api/零上下文 general 子代理成立；S5 产品自动接线已自判当前不可判定；缺完整前置门、全局 watchdog 与四值。",
    ),
    dict(
        branch="f37", case="B7 桥容量五项",
        evidence="test_reports/f37/b7/run_20261104/SUMMARY.json",
        checks=None, verdict=VERDICT_NA,
        reason="桥连接/容量探针，非 MDLT；共享窗口 B7-3/B7-4 已自判当前不可判定。",
    ),
    # ---------------- f38 ----------------
    dict(
        branch="f38", case="CUI MDLT v2 主跑（dev-31）",
        evidence="modules/模块14_崔判官系统/evidence/cui/live/summary.json",
        checks=dict(preflight="full", long_poll=False, needle_only=False,
                    behavior_chain="full", selfcheck=True, redfirst=True,
                    watchdog=True, four_value=True),
        reason="v2 范本：preflight 三源/agent API/eureka 真实 UI/路由/provider/输入口/资源全过；动作-读回、120s watchdog、四值、红先证、weak attempt 归档齐。注意 stability=FLAKY，attempt2 有 D_end 产品可见异常。",
    ),
    dict(
        branch="f38", case="dev-30 recon（BLOCKED 参考）",
        evidence="modules/模块14_崔判官系统/evidence/cui/live/recon.json",
        checks=dict(preflight="failed", long_poll=True, needle_only=False,
                    behavior_chain="none", selfcheck=False, redfirst=False,
                    watchdog=False, four_value=True),
        reason="事故现场：madokaEnabled=false、路由 #/、api 23363 vs 实际 23334、agent API Network Error；正确判 BLOCKED，不是产品红/绿。作为 v2 前置门必要性的参考样本，不计绿证。",
    ),
    dict(
        branch="f38", case="attempt1 needle>0 弱判据（已归档）",
        evidence="modules/模块14_崔判官系统/evidence/cui/live/run_attempt1_weak_criteria.json",
        checks=None, verdict=VERDICT_NA,
        reason="原文已归档为弱判据、不计严格通过；是“needle>0 假绿”的真实反例。",
    ),
]


def _evidence_info(rel):
    p = os.path.join(ROOT, rel)
    info = {"path": rel, "exists": os.path.exists(p)}
    if not info["exists"]:
        info["size"] = None
        info["kind"] = "missing"
    elif os.path.isdir(p):
        n = 0
        for _root, _dirs, files in os.walk(p):
            n += len(files)
        info["size"] = n
        info["kind"] = "dir"
    else:
        info["size"] = os.path.getsize(p)
        info["kind"] = "file"
    return info


def main():
    out_cases = []
    counts = {VERDICT_KEEP: 0, VERDICT_RERUN: 0, VERDICT_UNDECIDABLE: 0,
              VERDICT_BLOCKED: 0, VERDICT_NA: 0}
    per_branch = {}
    missing = []
    for c in CASES:
        item = dict(c)
        item["evidence_info"] = _evidence_info(c["evidence"])
        if not item["evidence_info"]["exists"]:
            missing.append(c["evidence"])
        if c.get("checks") is not None and not c.get("verdict"):
            item["verdict"] = classify(c["checks"], ui_form_only=c.get("ui_form_only", False))
        item.setdefault("verdict", VERDICT_NA)
        counts[item["verdict"]] = counts.get(item["verdict"], 0) + 1
        b = item["branch"]
        per_branch.setdefault(b, {VERDICT_KEEP: 0, VERDICT_RERUN: 0,
                                  VERDICT_UNDECIDABLE: 0, VERDICT_BLOCKED: 0,
                                  VERDICT_NA: 0})
        per_branch[b][item["verdict"]] += 1
        out_cases.append(item)

    payload = {
        "asOf": "2026-11-04",
        "rules": "AGENTS §4.13 MDLT v2 (preflight / 动作-读回 / 代码级止损 / 四值 / 既有绿证回审) + 10_机器活测与对账手册.md §B-增补15",
        "scope": "S5 活跃支线 f25/f26/f27/f28/f29/f34/f37/f38",
        "verdict_values": [VERDICT_KEEP, VERDICT_RERUN, VERDICT_UNDECIDABLE,
                           VERDICT_BLOCKED, VERDICT_NA],
        "summary": {
            "total": len(out_cases),
            "counts": counts,
            "per_branch": per_branch,
            "missing_evidence": missing,
        },
        "cases": out_cases,
    }

    json_path = os.path.join(OUT, "retro_audit.json")
    with open(json_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    # 人读表
    lines = []
    lines.append("# MDLT v2 既有绿证回审 · 逐支线逐案表")
    lines.append("")
    lines.append("> 机器可读矩阵 = `retro_audit.json`；判据 = `AGENTS.md §4.13` MDLT v2 + `10_机器活测与对账手册.md §B-增补15`。")
    lines.append("> 本表只读既有证据；`不适用` = 非 MDLT 或原文已自判不可判定，不计入四值统计。")
    lines.append("")
    lines.append("## 一、总统计")
    lines.append("")
    lines.append("| 结论 | 数量 |")
    lines.append("|---|---:|")
    for k in [VERDICT_KEEP, VERDICT_RERUN, VERDICT_UNDECIDABLE, VERDICT_BLOCKED, VERDICT_NA]:
        lines.append(f"| {k} | {counts[k]} |")
    lines.append(f"| **合计** | **{len(out_cases)}** |")
    lines.append("")
    lines.append("## 二、逐支线")
    lines.append("")
    for b in ["f25", "f26", "f27", "f28", "f29", "f34", "f37", "f38"]:
        c = per_branch.get(b, {})
        lines.append(f"- **{b}**：维持绿 {c.get(VERDICT_KEEP,0)} / 需重跑 {c.get(VERDICT_RERUN,0)} / 降级 UNDECIDABLE {c.get(VERDICT_UNDECIDABLE,0)} / 降级 BLOCKED {c.get(VERDICT_BLOCKED,0)} / 不适用 {c.get(VERDICT_NA,0)}")
    lines.append("")
    lines.append("## 三、逐案")
    lines.append("")
    lines.append("| 支线 | 案件 | 证据 | preflight | 长轮询 | needle-only | 行为链 | 自检 | 红先证 | watchdog | 四值 | 结论 | 理由 |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for c in out_cases:
        ch = c.get("checks") or {}
        def yn(v):
            if v is None:
                return "—"
            if isinstance(v, bool):
                return "是" if v else "否"
            return str(v)
        lines.append("| {b} | {case} | `{ev}` | {pre} | {lp} | {no} | {bc} | {sc} | {rf} | {wd} | {fv} | **{v}** | {r} |".format(
            b=c["branch"], case=c["case"], ev=c["evidence"],
            pre=yn(ch.get("preflight")), lp=yn(ch.get("long_poll")),
            no=yn(ch.get("needle_only")), bc=yn(ch.get("behavior_chain")),
            sc=yn(ch.get("selfcheck")), rf=yn(ch.get("redfirst")),
            wd=yn(ch.get("watchdog")), fv=yn(ch.get("four_value")),
            v=c["verdict"], r=c["reason"]))
    lines.append("")
    lines.append("## 四、缺证据检查")
    lines.append("")
    if missing:
        for m in missing:
            lines.append(f"- 缺失：`{m}`")
    else:
        lines.append("- 全部 `evidence` 路径存在（见 `retro_audit.json.cases[].evidence_info`）。")
    lines.append("")
    md_path = os.path.join(OUT, "retro_audit.md")
    with open(md_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))

    print("wrote", json_path)
    print("wrote", md_path)
    print(json.dumps({"counts": counts, "missing": missing}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
