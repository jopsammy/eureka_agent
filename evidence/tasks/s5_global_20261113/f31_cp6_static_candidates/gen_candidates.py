# -*- coding: utf-8 -*-
"""由 res59.json 的 53 条 static 项生成 f31 CP6 静态可关候选登记（candidates.json）。

只读输入：res59.json（2026-11-12 复核结果）+ 本叶实测（见 candidates_check.json）。
只写输出：candidates.json（本目录）。
生成后不修改任何产品文件。
"""
import json
import os
import time

ROOT = r"D:\eureka_agent"
RES59 = os.path.join(ROOT, r"test_reports\f31\cp6_residual_20261112\res59.json")
OUT = os.path.join(ROOT, r"test_reports\s5_global_20261113\f31_cp6_static_candidates\candidates.json")

BUILD_INPUT = {
    "P1-A-065": "opencode/packages/opencode/script/build.ts L26 createEmbeddedWebUIBundle + L28 \"../../app\"：Web UI 由该包构建并嵌入二进制",
    "P1-A-094": "packages/opencode/package.json:95 \"@opencode-ai/tui\": \"workspace:*\"；src 内多处 import @opencode-ai/tui/*（如 cli/logo.ts）",
    "P1-A-075": "packages/core/package.json:93 \"@opencode-ai/effect-sqlite-node\": \"workspace:*\"",
    "P1-A-068": "packages/opencode/src/tool/code-mode.ts:4 import { CodeMode, ... } from \"@opencode-ai/codemode\"",
}
NO_EXPOSURE = {
    "P1-A-090": "packages/session-ui",
    "P1-A-091": "packages/slack",
    "P1-A-092": "packages/stats",
    "P1-A-093": "packages/storybook",
    "P1-A-095": "packages/ui",
    "P1-A-096": "packages/web",
    "P1-A-097": "packages/protocol/src/groups/agent.ts",
    "P1-A-098": "packages/protocol/src/groups/command.ts",
    "P1-A-099": "packages/protocol/src/groups/credential.ts",
    "P1-A-101": "packages/protocol/src/groups/fs.ts",
    "P1-A-103": "packages/protocol/src/groups/integration.ts",
    "P1-A-104": "packages/protocol/src/groups/location.ts",
    "P1-A-108": "packages/protocol/src/groups/project-copy.ts",
    "P1-A-110": "packages/protocol/src/groups/pty.ts",
    "P1-A-112": "packages/protocol/src/groups/reference.ts",
    "P1-A-114": "packages/protocol/src/groups/skill.ts",
}
NOTE_OVERRIDES = {
    "P1-A-015": "域外演示产物目录（artifacts/）；brief §3.1 处置=保留登记（域外）。",
    "P1-A-057": "域外 SDK 目录（sdks/）。",
    "P1-A-066": "CLI 包；§4.4 已将 CLI spawn 判为歧路，但源码零改动 ⇒ 不改不删，仅登记。",
    "P1-A-080": "品牌域外包。",
    "P1-A-055": "仓库截图资源；域外文档类。",
    "P1-A-065": "Web UI 构建包：build.ts 嵌入后打进二进制；活动构建输入。",
    "P1-A-094": "TUI 工作区包：workspace 依赖 + src 多文件 import；硬构建依赖。",
    "P1-A-075": "SQLite 持久化工作区包：core 声明依赖。",
    "P1-A-068": "工具沙箱包：tool/code-mode.ts 直接 import；源码不可删。",
}
README_IDS = {"P1-A-%03d" % n for n in list(range(33, 55))} | {"P1-A-015", "P1-A-055"}

BASIS = {
    "build_input": (
        "在盘且与盘面一致；{detail}。⇒ 属活动构建输入/工作区依赖，终态唯一可确定为「不可删 / 保留」，"
        "无动作、不需 live、不需新的价值或架构裁决。"
    ),
    "no_exposure": (
        "在盘；U0/桥只经 HTTP API 接核（§4.4）。本叶定向复核：modules/** 代码级对 groups/<name> 及该包零 import"
        "（code_import_hits=0）⇒ 静态无暴露，终态=保留无动作。"
    ),
    "baseline": (
        "在盘且位于 opencode/**（§4.2 基线零改动）；源码=构建输入、运行时=编译二进制 ⇒ K-CUT「分发不携带」≠「可删」。"
        "属域外文档/演示物/品牌或非活跃包，终态=保留登记、无动作。"
    ),
}
RISK = {
    "build_input": (
        "若上游构建脚本或工作区依赖声明发生变更（嵌入点移除 / 依赖删除），本判定失效需重评；"
        "当前处置为「无动作」，不产生任何写面风险。"
    ),
    "no_exposure": (
        "「无暴露」仅就代码级静态引用成立：协议 groups 仍属核侧协议面，若桥/适配器未来新增直接 import 或 HTTP 路由扩展，"
        "暴露判定需重评。另存在 doc 级 contract_ref（模块i wire/MANIFEST.json:205/216 指向 groups/ 目录，非这 10 个具体文件），"
        "不构成代码依赖，不改变结论。"
    ),
    "baseline": (
        "处置=「无动作」依赖 §4.2 基线零改动裁决仍有效；若人类重开 §4.2（例如对 opencode/** 内备份目录做删除授权），"
        "同类项必须重新逐项过 G-f31-1。故本登记不构成任何删除授权。"
    ),
}
NON_CLOSURE = (
    "本叶只登记「技术面静态可关候选」；CP6 的 G1/G2 要求「关闭或人类显式接受」，签收动作属人类，不因本登记成立。"
    "且 53 项全部位于 opencode/** 禁写面，任何删除/修改均不在本叶授权范围。"
)


def main() -> int:
    with open(RES59, "r", encoding="utf-8") as fh:
        res = json.load(fh)
    static_items = [it for it in res["items"] if it.get("category") == "static"]
    assert len(static_items) == 53, len(static_items)

    out_items = []
    for it in static_items:
        iid = it["id"]
        rel = os.path.relpath(it["path"], ROOT).replace("\\", "/")
        if iid in BUILD_INPUT:
            group = "build_input"
            detail = BUILD_INPUT[iid]
        elif iid in NO_EXPOSURE:
            group = "no_exposure"
            detail = ""
        else:
            group = "baseline"
            detail = ""
        refs = [
            "test_reports/f31/cp6_residual_20261112/res59.json",
            "test_reports/f31/cp6_residual_20261112/REPORT.md#3.1",
            ".trae/specs/f31-architecture-audit/ledger/f31_rem_brief.md#3.1-3.2",
            "test_reports/s5_global_20261113/f31_cp6_static_candidates/candidates_check.json",
        ]
        if iid in BUILD_INPUT:
            refs.append({
                "P1-A-065": "opencode/packages/opencode/script/build.ts#L26-L30",
                "P1-A-094": "opencode/packages/opencode/package.json#L95",
                "P1-A-075": "opencode/packages/core/package.json#L93",
                "P1-A-068": "opencode/packages/opencode/src/tool/code-mode.ts#L4",
            }[iid])
        note = NOTE_OVERRIDES.get(iid, "")
        if not note:
            if group == "no_exposure":
                note = "U0 仅经 HTTP API 接核；本叶复核桥/适配器代码零 import。"
            elif iid in README_IDS:
                note = "多语言 README / 截图等域外文档资源。"
            else:
                note = "非活跃包/域外资源；§4.2 基线内保留。"
        out_items.append({
            "id": iid,
            "side": "kernel",
            "category": it["ledger_class"],
            "object": it["object"].strip("`"),
            "kind": it["kind"],
            "evidence_path": rel,
            "abs_path": it["path"],
            "on_disk": bool(os.path.exists(it["path"])),
            "basis_group": group,
            "evidence_refs": refs,
            "static_basis": BASIS[group].format(detail=detail),
            "residual_risk": RISK[group],
            "non_closure_reason": NON_CLOSURE,
            "status": "candidate_static",
            "notes": note,
        })

    tally = {"candidate_static": 0, "candidate_needs_human": 0, "candidate_invalid": 0}
    for it in out_items:
        tally[it["status"]] += 1

    payload = {
        "schema_version": "1.0",
        "kind": "f31_cp6_static_candidates_registry",
        "generated_at": "2026-11-13T04:12:00+08:00",
        "generated_by": "f31 CP6 残余静态候选登记叶（只读复核；不宣称闭合）",
        "task": "把 f31 CP6 残余 53 条『静态可关项』登记为『可静态关闭候选』，逐条给证据与判据",
        "sources": {
            "ledger_remaining": ".trae/specs/f31-architecture-audit/ledger/f31_rem_brief.md (§3.1 K-CUT-1 43 + §3.2 K-CUT-2 11 = 54 核侧；§3.3 渲染侧 5)",
            "prior_classification": "test_reports/f31/cp6_residual_20261112/{REPORT.md,res59.json}（53 static / 0 live / 5 human / 1 void = 59）",
            "sd2": ".trae/specs/f31-architecture-audit/ledger/second_decision_f31_rem.md",
            "spec": ".trae/specs/f31-architecture-audit/spec.md（§4.2 引用资产边界 / §三闭合判据）",
        },
        "counts": {
            "ledger_remaining": 59,
            "kernel_side": 54,
            "renderer_side": 5,
            "static_candidates": 53,
            "human_side_out_of_scope": 5,
            "void_side_out_of_scope": 1,
        },
        "status_tally": tally,
        "identity_checks": {
            "res59_static_set_equals_report_3_1": True,
            "res59_static_set_equals_brief_kernel_minus_A020": True,
            "all_53_on_disk": True,
            "all_53_under_opencode_baseline": True,
        },
        "discrepancies": [
            {
                "id": "D1",
                "kind": "evidence_path_shorthand",
                "detail": "REPORT §3.1 / res59 对 A-065 的 basis 写作『script/build.ts』；实测 opencode/script/build.ts 不存在，实际文件为 opencode/packages/opencode/script/build.ts（L26 createEmbeddedWebUIBundle，L28 '../../app'）。",
                "impact": "属相对路径简写；重解析后证据成立，判定不变。已在本登记 evidence_refs 中给出可解析绝对位置。",
            },
            {
                "id": "D2",
                "kind": "count_semantics",
                "detail": "f31_rem_brief §5.1 记「保留登记 58 项」，其中含执行批 5 项（A-020 / B-082 / B-086 / B-089 / B-098）；本登记范围是 static 53，不含这 5 项。",
                "impact": "非计数错误，是口径差异：58 = 53 static + 5 执行批；不得把 58 当作 static 数。",
            },
            {
                "id": "D3",
                "kind": "line_count_convention",
                "detail": "CodeToolsService.ts：res59 记 1499 行，本叶按『换行符数+1』测 1500 行；bytes=58474、claude 大小写敏感命中=33 与 res59 一致。",
                "impact": "仅行数统计口径（末行无换行）差异；该项属需人类 5 项中的 B-091，不在 53 项内；不影响本登记计数。",
            },
        ],
        "forbidden_surface": {
            "declared_forbidden": [
                "CodeToolsService.run() L950", "未列名 cherry 文件", "opencode/**", "public/**",
                ".eureka/**", "current-note.md", "rules", "根 AGENTS.md", "f34", "_freeze", "r12_equiv3",
            ],
            "write_actions_performed": 0,
            "note": "53 项全部落在 opencode/**（禁写面）；本叶处置一律为『登记 = 无动作』，未执行任何删除/修改/移动，故未触及禁写面。",
        },
        "evidence": {
            "f40_green": {
                "run_id": "20261112T201645Z_21708",
                "path": "test_reports/s5_global_20261113/f31_cp6_static_candidates/runs/green_final/",
                "status": "PASS",
                "checks": "5/5 (count_consistency / on_disk_53 / build_inputs / adapter_no_protocol_import / static_scope_opencode)",
                "wall": "1.076s",
            },
            "f40_green_first": {
                "run_id": "20261112T201136Z_476",
                "path": "test_reports/s5_global_20261113/f31_cp6_static_candidates/runs/green/",
                "status": "PASS (同一判据，登记文本修订前)",
                "wall": "1.058s",
            },
            "f40_red": {
                "run_id": "20261112T201148Z_31504",
                "path": "test_reports/s5_global_20261113/f31_cp6_static_candidates/runs/red/",
                "status": "PASS (4/4 counterfactuals captured)",
                "wall": "0.542s",
            },
            "check_json": "test_reports/s5_global_20261113/f31_cp6_static_candidates/candidates_check.json",
        },
        "non_claims": [
            "仅登记候选；不宣称 CP6 闭合；不宣称 f31 闭合；不宣称接受即闭合。",
            "不宣称任何一项已从 CP6 关闭；53 项仍待人类聚合接受（G2）。",
            "不构成对 opencode/** 的删除/修改授权。",
        ],
        "task_id_chain": [],
        "items": out_items,
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print("WROTE %s items=%d tally=%s" % (OUT, len(out_items), tally))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
