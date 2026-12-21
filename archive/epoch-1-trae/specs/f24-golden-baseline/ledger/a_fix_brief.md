# f24/f39 · A 类修复叶（就地修）· brief

> **角色**：f24/f39 A 类修复叶（测试实现 / 契约快照 / barrel，不改产品语义）。
> **日期**：2026-11-07｜**授权**：人类跨支线就地修预授权（无需再请示）。
> **写面**：R7/R8 相关测试、`tests/contract/blackbox/test_blackbox_contract.py`（L0-a/L2-c-1 快照）、`modules/模块0_核适配层/test_u0_blackbox.py`（L1-a-1 路由冻结）、module12/f27 `clusterIso` barrel（如确需）、`test_reports/f24gb/channelA/static/a_fix/**`、本文件。
> **禁止**：写 f24 原证据目录 `test_reports/f24/**`；改 `public/**`、current-note、规则文件。**不宣称 A1 / GB1 闭合。**

---

## 1. 修复项与判据（原状态 → 目标）

| # | 项 | 原状态 | 根因 | 最小修法（不改产品语义） |
|---|---|---|---|---|
| 1 | R7 `EurekaAgentService.R9BusContract.test.ts:140` | L0-e-node **FAIL** `TS18046 'service.invoke' is of type 'unknown'` | 测试把实例 cast 为 `Record<string, unknown>`，`invoke` 变 `unknown` | 收窄服务对象类型（保留 `invoke` 精确签名），不改被测行为 |
| 2 | R8 `R2C1DetailSafe.r2c1.test.tsx:17` | L0-e-web **FAIL** `TS2305` 缺 `ISO_DEPTH_FACTOR`/`ISO_SLOT_FACTOR` | 两常量实际在 `clusterIsoGeometry`；`clusterIso` 是 R9 窄 barrel（仅 4 符号） | **优先修测试 import** → `clusterIsoGeometry`；barrel 不扩（窄 barrel 为有意设计） |
| 3 | L0-a / L2-c-1 `tests/contract` | **FAIL** 109P+5F，`'1.9.0' was expected` | D-T5：sample fixture 仍 `schemaVersion='1.8.0'`，契约 1.9.0（add-only，+cancelled 终态） | fixture → `1.9.0`；负例（1.1.0 拒绝）保持不变；保留原 red 证据 |
| 4 | L1-a-1 `test_u0_blackbox.py::TestRouteFreeze` | **FAIL** 281P+1F，`38 != 35` | D-T5：冻结后新增 3 条路由（HSG latest/log、capability/semantics）未入 `_NEW_ROUTES` | `_FROZEN_ROUTES`（17）不动；`_NEW_ROUTES` 追加 3 条 + 期望总数 35→38；保持逐字全等覆盖，不放宽 |
| 5 | 测试卫生 f24 `L0-a/L0-b.txt` | 被上游误覆盖 | D-T2/D-T3：首跑误用未打补丁 f24 runner 写入 | **不回写 f24**；见 §4 登记 + 建议恢复策略 |

---

## 2. 方案与风险

- 仅测试/快照字面量：不改 `public/**` 契约、不改被测产品逻辑、不放宽断言。
- 路由冻结：维持「17 条逐字冻结 + 其余逐字全等」结构；新增 3 条与 `u0_http_bridge._ROUTES` 实际顺序一致。
- `schemaVersion`：1.9.0 是既有契约 add-only MINOR（`public/schema/blackbox/CHANGELOG.md` 已登记），fixture 属测试漂移，不是契约变更，无需 s0601。

## 3. 预期验证（全部经 F40 适配器）

- R7：native `tsgo.exe --noEmit -p tsconfig.node.json --composite false --singleThreaded`（1024 门，实测峰值 ~975MB）
- R8：`node_modules\.bin\tsgo.CMD --noEmit -p tsconfig.web.json --composite false --singleThreaded`（1536 重载例外 + 审批引用）
- L0-a / L2-c-1：`python -m pytest tests/contract -q`
- L1-a-1：`run_l1_gb` 兼容入口（OUTDIR 重定向到 `a_fix/`，原 runner 逻辑不改）
- 六值：`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`

## 4. 测试卫生（D-T2 / D-T3）与 f24 误覆盖恢复建议

- **事实**：上游 A1 首跑误用未打补丁的 `test_reports/f24/channelA/L0/run_l0.py`，在本机写了 `test_reports/f24/channelA/L0/L0-a.txt`、`L0-b.txt`（mtime 2026-11-07 05:39）；`summary.md` / `numbers.json` / `results.json` / `redproof.*` 未受影响（写结果前被 RSS 门终止）。
- **D-T2（器械缺陷）**：runner 输出路径未隔离/未参数化，跨支线复用即污染他支线证据目录。
- **D-T3（fixture/环境缺陷）**：无「写面前置校验（目标路径 ∈ 本叶写面）」。
- **本轮处置**：未回写 f24；新证据全部落 `static/a_fix/**`；L1 重跑使用 OUTDIR 重定向的兼容入口。
- **建议恢复策略（供 owner 裁决，本叶不执行）**：
  1. 将 `f24/channelA/L0/{L0-a,L0-b}.txt` 标记为 **污染（D-T3）**，不得作未污染基线引用；
  2. 若需恢复：在隔离目录用 f24 原始 runner 重跑并以 `diff` 对齐（不原地覆盖基准，除非人类批准重建基线）；
  3. 长期：runner 增加 `--outdir` / 写面前置校验（拒绝写出自身证据域）。

---

## 5. 执行结果（2026-11-07，全部经 F40 适配器）

> 实跑目录：`test_reports/f24gb/channelA/static/a_fix/`（未写 `test_reports/f24/**`）。
> 每案证据 = run 级 `summary.json` + case 级 9 件（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans）+ `adapter.log`。

| # | 项 | 原状态 | 新状态 | 命令（要点） | 峰值 RSS | 证据 |
|---|---|---|---|---|---|---|
| 1 | R7 L0-e-node | FAIL `TS18046@140,26` | **PASS** (exit 0) | `tsgo.exe --noEmit -p tsconfig.node.json --composite false --singleThreaded`（1024 门） | 875.2MB | `a_fix/evidence/R7-typecheck-node/` |
| 2 | R8 L0-e-web | FAIL `TS2305@17` | **PASS** (exit 0) | `cmd /c node_modules\.bin\tsgo.CMD --noEmit -p tsconfig.web.json --composite false --singleThreaded`（1536 例外 `USER-20261107-RSS-1536`） | 1038.1MB | `a_fix/evidence/R8-typecheck-web/` |
| 3 | L0-a | FAIL 109P+5F | **PASS** 114P | `python -m pytest tests/contract -q` | 73.9MB | `a_fix/evidence/L0-a/` |
| 4 | L2-c-1 | FAIL 109P+5F | **PASS** 114P | 同上 | 74.1MB | `a_fix/evidence/L2-c-1/` |
| 5 | L1-a-1 | FAIL 281P+1F+14sub | **PASS** 282P+14sub | `a_fix/run_l1_a1_gb.py`（原 `run_l1_gb` 逻辑，OUTDIR 重定向） | 175.6MB | `a_fix/evidence/L1-a-1/` + `a_fix/L1_a1/` |

**六值**：`PASS 5 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0`（本叶 5 案）。
**红先证**：见 `a_fix/red_first.json`（4 对 RED→GREEN，均引用修改前真实失败证据）。
**器械自检**：见 `a_fix/selfcheck.json`（计数>0 / tsgo 实际解析目标）。
**缺陷登记**：见 `a_fix/defects.json`（D-T5 已修验证；D-T2/D-T3 测试卫生 OPEN + 恢复建议）。
**数字链**：`a_fix/numbers_a_fix.json`。

## 6. 边界与残余

- **是否改产品**：否。仅测试/快照字面量/测试 import；`public/**`、`current-note`、规则文件未动；`clusterIso` 窄 barrel 未扩。
- **未回写 f24**：新证据仅落 `static/a_fix/**`。
- **不宣称 A1 / GB1 / C-GB-1 闭合**：本叶只闭合这 5 个修复项；其余残余（L1-g 2 文件 BLOCKED、L1-e-1 f27ClusterActions 6 tests、R0/Fva known-red、R7/R8 失效条件=对应测试再次漂移）仍归原 owner / 主线程。
- **失效条件**：若契约 `schemaVersion` 再次推进、路由表再 add-only、或 R7/R8 测试被重写，上述 PASS 需按新锚点重跑。

