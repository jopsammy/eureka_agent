# -*- coding: utf-8 -*-
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\eureka_agent"
led = json.load(open(os.path.join(HERE, "three_value_ledger.json"), encoding="utf-8"))
deps = json.load(open(os.path.join(HERE, "static_deps.json"), encoding="utf-8"))
live = json.load(open(os.path.join(HERE, "live_signals.json"), encoding="utf-8"))

compile_ok = sum(1 for v in deps.values() if v["compile"] == "OK")
static_rows = [r for r in led["rows"] if r["tier"] == "可立即静态执行"]
live_rows = [r for r in led["rows"] if r["tier"] == "需 live"]
restricted_rows = [r for r in led["rows"] if r["tier"].startswith("需人类")]

# 朴素启发式反证：把 recalc/verdict 脚本一律当离线静态
naive = {"case18", "case20", "case22", "case23", "case39"}
corrected_out = {"case18", "case39"}  # 源码含 CDP/websockets → 实为 live
selfcheck = {
    "generated": "2026-11-12",
    "scope": "f24 B-07b 静态切片（只读）",
    "rows_total": len(led["rows"]),
    "semantic_map_rows_found": len(led["rows"]),
    "rows_not_found_in_map": 0,
    "counts": led["counts"],
    "subcounts": led["subcounts"],
    "evidence_paths": {
        "total": len(led["rows"]),
        "resolved_and_exists": sum(1 for r in led["rows"] if r["evidence_exists"] is True),
        "missing": led["evidence_missing"],
    },
    "scripts": {
        "referenced_with_script": len(deps),
        "py_compile_OK": compile_ok,
        "py_compile_FAIL": len(deps) - compile_ok,
        "genuine_missing_imports": "0（21 行仅 websockets，已确认已安装）",
    },
    "live_signal_scan": {
        "method": "AST import + 文本标记（Runtime.evaluate/9333/start_dev.py）扫描",
        "naive_offline_count": sum(1 for v in live.values() if v["offline"]),
    },
    "discrimination_evidence": {
        "naive_heuristic": "把 recalc/verdict 命名一律视为离线 → 会判 5 条离线",
        "correction": sorted(corrected_out),
        "correction_reason": {
            "case18": "f13_b4_case18_recalc.py 实含 websockets + Runtime.evaluate（CDP eventTail 补采）",
            "case39": "f13_b6_case39_verdict.py 含 cdp_eval_sync（CDP DOM 观测）",
        },
        "conclusion": "分类非恒真/非恒假：命名启发式与实际 import 面不一致，已按 AST 扫描纠正",
    },
    "not_claimed": [
        "本切片不构成 C-f24-3 执行覆盖，不宣称任何条目已闭合",
        "未实跑任何静态候选命令（避免写越界与装置副作用）；「可立即静态执行」= 可执行性判定，非通过判定",
        "未做双跑制红先证（切片不执行判据求值）；仅做分类区分力反证（naive vs corrected）",
    ],
    "top5": [
        {"rank": 1, "id": "case20", "why": "离线 recalc 读 case20_threetype 案卷（在盘）；覆盖 CS-07 三型上交", "precond": "save() 落点须重定向出 f13 evidence 目录"},
        {"rank": 2, "id": "case22", "why": "离线 recalc 读 case22_homura_anchors 案卷；覆盖 CS-09 Homura", "precond": "同上落点重定向"},
        {"rank": 3, "id": "case23", "why": "离线 recalc 读 case23_gn004_hardspawn 案卷；覆盖 CS-10 GN-004 四值回传", "precond": "同上落点重定向"},
        {"rank": 4, "id": "OB-31", "why": "纯源码 file:line 静态断言（IdeFileTree.tsx:62-76 路径归一）；人类活测#3 待修坑", "precond": "无"},
        {"rank": 5, "id": "OB-32", "why": "纯源码 file:line 静态断言（U6AdjudicationCenter.tsx:300/337-339 全局 selector 无 session 维）；人类活测#4 待修坑", "precond": "无"},
    ],
}
json.dump(selfcheck, open(os.path.join(HERE, "selfcheck.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

md = f"""# f24 B-07b 静态切片 · 三值台账与评估（2026-11-12）

> **范围**：f24 `C-f24-3` 执行面遗留 = **108 条**（136 设计 − 28 已执行 = 102 `unexecuted` + 5 `undecidable_restricted` + 1 `uncovered_new_path`）；含 **B03-D10（补发）** 的路径级归位。
> **性质**：只读审计 + 分类。**不跑 live、不起 dev/共享面、不改产品代码、不写 public/、不碰 F34。** 只落 `test_reports/f24/b07b_static_20261112/**` 与本 f24 note（append）。
> **结论口径**：本切片**不构成执行覆盖**，**不宣称任何条目闭合**，也不改写 `C-f24-3` 现状（仍为 T-2 口径「执行面 28/136 无红」）。

## 一、剩余与分类计数（108 = 102 + 5 + 1）

| 分档 | 条数 | 含义 |
|---|---:|---|
| **可立即静态执行** | **{len(static_rows)}** | 无须 dev/CDP/LLM：静态源码断言、既有证据复核、离线 recalc、确定性单测/契约命令 |
| **需 live** | **{len(live_rows)}** | 须真实 dev 实例 + CDP + 提示词注入，或真实核/桥进程（integration） |
| **需人类（restricted）** | **{len(restricted_rows)}** | 涉共享核/桥杀灭（`§4.15` 禁杀；须 SI 私有栈 + 人类批准） |
| **缺失前置** | **0** | 108 条的证据/复算资产均可寻址且在盘（见 §四） |
| **合计** | **{len(led['rows'])}** | — |

| 静态子型 | 条数 |
|---|---:|
| S-test（确定性单测/契约命令） | {led['subcounts'].get('可立即静态执行/S-test', 0)} |
| S-read（既有证据产物复核） | {led['subcounts'].get('可立即静态执行/S-read', 0)} |
| S-recalc（离线 recalc 读案卷） | {led['subcounts'].get('可立即静态执行/S-recalc', 0)} |
| S-src（源码 file:line 断言） | {led['subcounts'].get('可立即静态执行/S-src', 0)} |

**逐条台账（含证据路径 / 在盘核验 / 停手条件）** → `three_value_ledger.md`；机器可读 → `three_value_ledger.json`。

## 二、最优先 5 条（零 live / 零前置 / 零共享面）

| # | id | 为什么优先 | 前置/停手 |
|---:|---|---|---|
| 1 | `case20` | 离线 `recalc` 读 `case20_threetype` 案卷（在盘）；对应 **CS-07 三型上交** | `save()` 落 `.trae/documents/f13-infra-sweep/evidence/**`（超 f24 写面）→ **须先重定向落点**，否则停手 |
| 2 | `case22` | 离线 `recalc` 读 `case22_homura_anchors`（在盘）；对应 **CS-09 Homura** | 同上 |
| 3 | `case23` | 离线 `recalc` 读 `case23_gn004_hardspawn`（在盘）；对应 **CS-10 GN-004 四值回传** | 同上 |
| 4 | `OB-31` | 纯源码断言 `modules/模块8_IDE协同面/src/IdeFileTree.tsx:62-76`（路径未归一）；人类活测#3 待修坑 | 无前置；行号漂移即停手 |
| 5 | `OB-32` | 纯源码断言 `U6AdjudicationCenter.tsx:300/337-339`（全局 selector 无 session 维）；人类活测#4 待修坑 | 无前置；行号漂移即停手 |

> 备选（同为纯静态）：`OB-33`（`OpenCodeKernelManager.ts:207-238` 工具 enum 无 advisory）、`case35`（`db_parts` 只读核 DB 复算双任务隔离）、`case47`（读 `summary.json['overall']`）。

## 三、B03-D10（补发）归位

- 归位：**需 live**（主判据 = CDP `blackbox.getSnapshot()` delegation 节 + 补发行为链），静态腿 = 既有回归证据复核。
- 资产：`test_reports/f13_t9n_e28_cross.py`（live，CDP 9333）、`f13_t9n_e28_green_consumer.txt`（27 passed）、`f13_t9n_e28_green_regression.txt`（bridge/adapter 207 passed；ablation 红→还原绿）。
- 停手条件：不得以「仅读回归日志」冒充补发路径通过；live 腿须 offset 领用 + 前置门；`f13_t9n_e28_*` 探针默认连 9333（baseline CDP）→ 多开时须改连本实例口，否则 `BLOCKED`。

## 四、方法、证据与自检（观测动作发生性）

| 自检项 | 结果 | 证据 |
|---|---|---|
| 108 条 id 全部命中 `semantic_map.md` 行 | 108/108，0 漏 | `rows_raw.json` |
| 每行证据/复算资产路径可解析且在盘 | 108/108 | `three_value_ledger.json.evidence_missing = []` |
| 引用脚本可编译（`py_compile`） | {compile_ok}/{len(deps)} OK | `static_deps.json` |
| 依赖模块存在性（AST import 扫描） | 无真实缺依赖（仅 `websockets`，已确认安装） | `static_deps.json` / 本轮核验 |
| 分类有区分力（非恒真） | 朴素「recalc=离线」启发式会把 `case18`/`case39` 误判为静态；AST 扫描纠正（二者含 CDP/websockets） | `live_signals.json` / `selfcheck.json` |

**器械自检的限制（诚实边界）**：本切片**未执行**任何候选命令（避免越界写与装置副作用），因此三值分类是**可执行性判定**，不是通过判定；未做双跑制红先证（无判据求值），仅做「分类区分力反证」。后续正式执行须经 `§4.13` F40 唯一入口适配器 + 代码级时间墙。

## 五、主要发现

1. **无「缺失前置」**：108 条的证据/复算资产齐全（f13 全套探针 + 案卷在盘），B-07b 的可推进性不瓶颈在资产缺失。
2. **静态先行面约 29%**：{len(static_rows)}/108 可先静态推进，但其中 22 条为**部分覆盖**（A 侧腿 / 既有产物复核），B 侧 DOM/账实腿仍须 live。
3. **命名陷阱**：`*_recalc.py` / `*_verdict.py` 不等于离线——`case18`/`case39` 实际走 CDP；以命名分档会假绿。
4. **写面陷阱**：离线 recalc 的 `save()` 默认落 `.trae/documents/f13-infra-sweep/evidence/**`，**超出 f24 L-I9 写面**；直接跑即越界写。须先重定向落点。
5. **restricted 5 条**（`OB-12` / `D-T9B-1` / `D-T9H-1` / `case50` / `case51`）均涉核/桥杀灭或杀后语义，**不得在共享面执行**；须人类批准 + SI 私有核/桥。

## 六、本切片不做 / 不得据此宣称

- 不改 `C-f24-3` 状态；不宣称任何条目「已执行/已闭合」。
- 不触发 F24-β 再冻结；不动 `public/**`、`.trae/rules/**`、`AGENTS.md`、`modules/**`、F34。
- 不把「静态可执行」写成「静态已通过」。

## 七、产物

| 文件 | 用途 |
|---|---|
| `three_value_ledger.md` | 108 条逐行台账（分档 / 子型 / 判据 / 证据 / 在盘 / 停手条件） |
| `three_value_ledger.json` | 机器可读台账（含计数、证据缺失清单、每行 stop/note） |
| `selfcheck.json` | 自检与区分力反证、top5、not_claimed |
| `rows_raw.json` / `scripts_probe.json` / `live_signals.json` / `static_deps.json` | 中间证据（可复算） |
| `extract_rows.py` / `probe_scripts.py` / `live_signals.py` / `static_deps.py` / `build_ledger.py` / `make_report.py` | 复算脚本（只读） |
"""
open(os.path.join(HERE, "README.md"), "w", encoding="utf-8").write(md)
print("counts:", led["counts"])
print("static/live/restricted:", len(static_rows), len(live_rows), len(restricted_rows))
print("compile_ok:", compile_ok, "/", len(deps))
