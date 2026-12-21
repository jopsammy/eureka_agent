# -*- coding: utf-8 -*-
"""T9-N6c：生成 replay_matrix_v1.json（原档+更正注记）与 replay_matrix.json（v2 六项重判）。

判据（唯一权威 = ledger/33 §十.5）：E29-β 闭合 = 回放样本达标（≥4 部分、#2 可定根因）
                              + 帧预算/隐私不破 + typecheck 0。
"""
import io
import json
import os
import sys
import time

EVID = r"d:\eureka_agent\evidence\T9N\e29\beta"
V1 = os.path.join(EVID, "replay_matrix_v1.json")
CUR = os.path.join(EVID, "replay_matrix.json")
PKG = "evidence/T9N/e29/beta/new_export2/blackbox_20260929_220852"

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# ---- 1) v1 = 原始 replay_matrix.json + 更正注记（原数据一字不改）----
orig = json.load(io.open(CUR, encoding="utf-8"))
orig["_correction"] = {
    "by": "T9-N6c（2026-09-29）",
    "note": "本档（v1）的 6 项判定基于 new_export/blackbox_20260929_210159，其时 turnTrace 结构性空。"
            "T9-N6c 已定根因并最小修复（V1 等价信号派生），复跑重判见 replay_matrix.json（v2）。"
            "v1 的 item_matrix 原文保留不改。",
    "root_cause_corrected": "B-E29β-2 原表述「内核不发 prompt 事件」更正为「内核 legacy prompt 路径不发"
            "（session.next.prompt.admitted/prompted 仅由 SessionV2 core 发布，core/src/session/input.ts:55/225）；"
            "本管道消费 legacy /event 且用 legacy POST /session/:id/prompt_async（u0_kernel_adapter.py:782/393），"
            "故该两 type 永不出现，trackTurn 恒不触发」。",
    "probe_correction": "主线程「前探针订阅错端点(应为 /api/event)」的纠偏**不成立**（三端对照 kernel_v2_probe.json）。"
}
json.dump(orig, io.open(V1, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# ---- 2) v2 = 六项重判（基于 new_export2）----
v2 = {
    "batch": "T9-N6c / E29-β 复跑（V1 等价信号派生修复后）",
    "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
    "method": "6 项反馈作回放样本；判据=「仅靠新包能否定根因」；supersedes=replay_matrix_v1.json",
    "new_package": PKG,
    "live_context": {
        "kernel_sse_observed": True,
        "note": "真实 dev 重启（main 载入新码）后：CDP 注入 1 次真实提示词 → turnTrace 非空；"
                "再跑导出流程得 new_export2。三端事件探针对照 = kernel_v2_probe.json。"
    },
    "item_matrix": [
        {
            "no": 1, "ob": "OB-29", "title": "新建会话误报「会话映射缺失」",
            "judge": "不能定根因",
            "evidence_new_pkg": "sessionRing 在场（本次 5 行）；rendererProbe 有 visibility/longTask/EL 延迟/blank 等，但**无** activeSessionId/messageCount 接线位，无 banner DOM 指标；P0-B 三指标未接线。",
            "missing": "渲染层 activeSessionId/messageCount 接线 + banner 存在性 DOM（归 N6b/P0-B 或 T9-N2 E23）",
            "cross_source": "无（表现层；根因已由代码链定位但不由本包判定）"
        },
        {
            "no": 2, "ob": "OB-30", "title": "第二轮指令 203s 静默后批量补账",
            "judge": "可定根因（观测面就绪）；具体事故定根因归 E24/T9-N7",
            "evidence_new_pkg": "turnTrace **非空**（本次 2 回合，字段齐备：admitted/prompted/stepCount/endedAtMs/endReason）；"
                                "admitted 与 prompted **可分**（#2 回合 gap=239ms），可区分 (a) 事件循环阻塞 "
                                "（admitted 有值但 prompted/step/firstTool 大幅滞后或 endedAtMs 缺失）vs (b) prompt 未送达内核"
                                "（整回合无 admitted）。eventTail 四字段（firstSeq/dropped/suppressed/aggregated）可解释 seq 洞形态。",
            "missing": "「第二轮 203s 静默」场景本身需复现（E24 活测）方能把本包判据落到该事故；渲染层 EL 阻塞指标（P0-B）为其加强面。",
            "cross_source": "new_export2 turnTrace ↔ 核 /event V1 流（message.updated role=user + session.status busy）双向一致（kernel_v2_probe.json）"
        },
        {
            "no": 3, "ob": "OB-31", "title": "E21 reveal 失效（树不定位）",
            "judge": "不能定根因",
            "evidence_new_pkg": "rendererProbe 键集**不含** revealRequests/treeNodesLoaded/editorOpenCount/lastRevealPathTail/lastRevealSource（P0-B 仅落契约位，实测未接线）。",
            "missing": "P0-B 三指标埋点（N6b 域）",
            "cross_source": "—"
        },
        {
            "no": 4, "ob": "OB-32", "title": "裁决卡滞留/切会话仍显示/无法最小化",
            "judge": "不能定根因",
            "evidence_new_pkg": "governance.pendingList 明细在场（本次 pendingCount=0）；但无「卡是否渲染/归属哪会话/是否最小化」的卡态 DOM 面。",
            "missing": "渲染层 U6 卡态 DOM 指标（badge/dot/hidden 状态、channel_session_id 归属）",
            "cross_source": "账本 submission_events.jsonl 可作待裁决明细源（非卡态）"
        },
        {
            "no": 5, "ob": "OB-33", "title": "E22 advisory 失败（工具层 enum 缺 advisory）",
            "judge": "不能定根因",
            "evidence_new_pkg": "无对应观测面（工具层入参解析在仓外 opencode 工具进程内）。",
            "missing": "工具层调用记录/工具入参（结构性边界：隐私 #9 排除内容层）；属仓外/工具层，非黑盒观测域",
            "cross_source": "—"
        },
        {
            "no": 6, "ob": "OB-34", "title": "委派区缺失（agent 记锚点后委派区无条目）",
            "judge": "部分",
            "evidence_new_pkg": "delegation 节在场（children=[]/reason=no_active_parent，本次无活跃父）；sessionRing 在场（5 行，双 id 空间并排）。",
            "missing": "委派事件（subagent-start）明细 / bridge.log 归属键关联 / 口径扩至全量（设计档未闭合项4）",
            "cross_source": "agents.db sessions 表可三方并行（定根因需复现委派时窗）"
        }
    ],
    "item_tally": {
        "可定根因_前提就绪": 1, "部分": 1, "不能": 4,
        "target": "≥4 部分（含可定根因）", "target_met": False,
        "delta_vs_v1": "turnTrace 结构性空 → 非空（P1-A 观测面接通）；#2 由「不能」升为「可定根因（前提）」；其余 4 项需 P0-B(渲染层三指标)/工具层观测面，本批不可达。"
    },
    "class_recalc": {
        "method": "设计档 §1.4 十五类；判「仅靠新包能否定根因」",
        "partial_or_better": ["C6_事件通路静默（turnTrace 接通，#2 可定根因为前提）", "C9_委派（delegation/sessionRing 在场）"],
        "cannot": ["C1", "C2", "C3", "C4", "C5", "C7", "C8", "C10", "C11", "C12", "C13", "C14", "C15"],
        "target_met": False
    },
    "closure_signal": {
        "authority": "ledger/33 §十.5（唯一权威）",
        "expression": "回放样本达标（≥4 部分、#2 可定根因）+ 帧预算/隐私不破 + typecheck 0",
        "verdicts": {
            "replay_samples_ge_4_partial": False,
            "replay_samples_actual": "部分或更好 = 2（#2 可定根因（前提）、#6 部分）；#1/#3/#4/#5 = 不能",
            "item2_root_causable": "前提就绪（turnTrace 接通）；事故本身归 E24",
            "frame_budget": "PASS（snapshot.json=25065B ≤ 49152B；largest=app_log_tail.txt 25991B）",
            "privacy": "PASS（无 PROMPT_SECRET；无内容层泄漏[注入文本 absent]；路径泄漏 0）",
            "typecheck": "PASS（cherry typecheck:node EXIT=0；module10 tsc EXIT=0）"
        },
        "closed": False,
        "gap": "「≥4 部分」未达标（实际 2）——缺口驱动 = P0-B 渲染层三指标（reveal/tree/editor）+ 卡态 DOM 未接线（归 N6b）；#5 属仓外工具层非本域。",
        "blocker": "B-E29β-2 已由本批修复并解除（turnTrace 接通）；但 E29-β 整体闭合仍需 N6b（P0-B）补面把 #1/#3/#4 抬至「部分」。",
        "evidence": ["evidence/T9N/e29/beta/kernel_v2_probe.json",
                     "evidence/T9N/e29/beta/t9n6c_export2.json",
                     "evidence/T9N/e29/beta/t9n6c_frame_privacy.json",
                     "evidence/T9N/e29/beta/t9n6c_turn_trace_live.json",
                     "evidence/T9N/e29/beta/new_export2/blackbox_20260929_220852/"]
    }
}
json.dump(v2, io.open(CUR, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("wrote", V1, "and", CUR)
print(json.dumps({"tally": v2["item_tally"], "closure_closed": v2["closure_signal"]["closed"]}, ensure_ascii=False, indent=1))
