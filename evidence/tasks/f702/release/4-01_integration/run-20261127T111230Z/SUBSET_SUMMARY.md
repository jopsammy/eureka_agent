# 4-01 集成回归 · 可先跑子集 · 收口（run-20261127T111230Z）

> **owner**：面-E 4-01 集成回归叶 · **消费者**：面-E leader / 主线程 G2 / 人类
> **性质**：通道 A（过饱和机械化）**离线**单元/契约/集成子集的跨面回归结果。**未跑 live/MDLT**；**full 4-01 = `DEFERRED(gate)`**。
> **唯一入口**：`test_reports/_harness/test_entry_adapter.py`（每案单独 invocation；`--mdlt-gate off`，通道 A 合法用途）。wrapper（pytest/vitest/cargo）只作被驱动件、不作 oracle。
> **审批引用**：`F702-E-4-01-subset-20261127`（`--approved-overrun` 因 whole=300s ∈ (120,300]；renderer-browser 2048MB 例外）。
> **证据根**：本目录 `run-20261127T111230Z/`（run-scoped 唯一；`SUBSET_RESULT.json` 机器 + 本文件人读 + 逐案目录）。
> **强制召回**：执行前已加载 `G0-zero-mask-meta-discipline-ritual` + `mdlt-machinery`。

---

## 一、结论速览

| 四值 | 计数 | 案 |
|---|---|---|
| **PASS** | **7** | A-contract / B-core-u2 / B-core-u0bridge / C-signal-u6 / C-tier-u7 / D-render-green / E-tui-golden |
| **FAIL** | **3** | B-core-u1 / C-capability-u3 / D-render-red |
| **BLOCKED** | 0 | — |
| **UNDECIDABLE** | 0 | — |
| STALL / TIMEOUT | 0 | — |

- **跨面通道 A 离线子集：7 绿 / 3 红**。红为**真实发现**（非凑绿、未压扁），按「回到未绿面」登记归因（§四），**不据此宣称 full 4-01 绿**。
- 全部 10 案经唯一入口执行；无 verdict conflict；资源门全满足（avail min ≥ 12503.8MB；RSS 见 §二）。

---

## 二、逐案结果（四值 + 计数 + 资源 + 证据）

| case | 面 | 四值 | 计数 | 用时 | child RSS / limit (MB) | avail min (MB) | 证据目录 |
|---|---|---|---|---|---|---|---|
| `A-contract` | A 门/预检 | **PASS** | 114 passed | 3.9s | 100.7 / 1024 | 13177.7 | `A-contract/` |
| `B-core-u1` | B 核心·U1 | **FAIL** | 45 passed / **1 failed** | 5.4s | 131.0 / 1024 | 13216.0 | `B-core-u1/` |
| `B-core-u2` | B 核心·U2 | **PASS** | 227 passed | 4.9s | 127.3 / 1024 | 13244.3 | `B-core-u2/` |
| `B-core-u0bridge` | B 核心·U0 桥 | **PASS** | 97 passed / 1 skipped | 28.4s | 197.5 / 1024 | 13170.1 | `B-core-u0bridge/` |
| `C-capability-u3` | C 能力·U3 | **FAIL** | 599 passed / **10 failed** / 20 skipped | 9.6s | 157.8 / 1024 | 13283.5 | `C-capability-u3/` |
| `C-signal-u6` | C 能力·U6 | **PASS** | 62 passed | 5.4s | 115.8 / 1024 | 13188.7 | `C-signal-u6/` |
| `C-tier-u7` | C 能力·U7 | **PASS** | 34 passed / 1 skipped | 3.4s | 95.1 / 1024 | 13247.0 | `C-tier-u7/` |
| `D-render-green` | D 渲染 | **PASS** | 2 files / 21 tests passed | 4.9s | 925.3 / **2048** | 12503.8 | `D-render-green/` |
| `D-render-red` | D 渲染 | **FAIL** | 1 file / **2 failed** / 24 passed | 3.9s | 700.6 / **2048** | 12641.9 | `D-render-red/` |
| `E-tui-golden` | E 黄金·TUI | **PASS** | 318 passed / 1 ignored | 3.9s | 77.8 / 1024 | 13174.1 | `E-tui-golden/` |

> RSS：renderer-browser 按 §4.16 **2048 例外**执行并记录实际 child RSS（925.3 / 700.6，均 < 2048）；其余案按 1024 门，实际最高 197.5。`avail_min` 全程 ≫ 6144 门。
> 逐案资源原始读数：`RESOURCE_READINGS.json`；适配器资源采样：`<case>/<case>/resources.json`。

---

## 三、器械自检（观测动作确实发生）

- **pytest 案**：wrapper 解析到 pytest 汇总行（`N passed / N failed`），stdout/stderr 落 `<case>/suite/*.stdout.log`、`.stderr.log`；`case_result.json` 与适配器 `result.json` 一致（`verdict_source=script_result_json`，无 conflict）。
- **vitest 案**：解析到 `Test Files` / `Tests` 汇总行；renderer-browser 实际启动 chromium（日志含 `renderer-browser (chromium)` 与逐文件 test 计数），非“0 test 假绿”。
- **cargo 案**：解析到 `test result: ok. 318 passed; ...; 1 ignored`（main bin unittests）。
- **适配器**：每案含 `preflight` / `time_wall` / `phases`（P0–P3，`phase_count=4`）/ `resources`；`counts_adapter_status` 与语义 verdict 一致；`verdict_conflicts=0`。
- 未出现 `TIMEOUT/STALL`；`BLOCKED/UNDECIDABLE` 计数为 0。

---

## 四、红发现与归因（回到未绿面；不在本骨架就地修绿）

> 以下为**通道 A 离线子集**暴露的红。**不宣称由 F702 引入**；归因供对应面 owner 三值 triage（既可能是产品缺陷，也可能是测试漂移/环境态）。

### R-1 · `B-core-u1`（面-B 核心 / U1 事件日志）

- 红项：`test_u1_ch1.py::test_support_mask_9bit_semantics_and_w2_parity`（`AssertionError: assert None == ((2*3)+0)`，`_support_bit_index` 返回 None）。
- 现象：`_support_bit_index(event)` 对样本 permission 事件未解析出 bit index；测试期望 9-bit support mask 语义。
- 归因面：**面-B 核心（U1 support-mask 语义）**。处置：U1 owner 判定是产品语义回退还是测试随规则版本漂移；不得在本骨架改动。

### R-2 · `C-capability-u3`（面-C 能力 / 治理 prompt + submission）

- 红项（10）：
  - `test_geass_agent_config.py::TestGovernancePromptSemantics::test_homura_prompt_governance_keywords`
  - `...::test_homura_prompt_has_state_write_supreme_power_clause`
  - `...::test_homura_prompt_has_structural_sections`
  - `...::test_homura_prompt_has_v2_anchor_schema_fields`
  - `...::test_homura_prompt_has_write_before_decision`
  - `test_s3a_e2e_gates.py::TestGate7PromptDepth::test_homura_state_write_supreme_power`
  - `...::test_homura_structural_sections`
  - `...::test_homura_v2_anchor_fields`
  - `...::test_not_connectivity_stub`
  - `test_submission_store_robustness.py::RealLedgerCrossCheckTest::test_copy_fold_equals_manual_delete_of_duplicate`
- 归因面：**面-C / 治理（Homura prompt 结构断言漂移，9 项）** + **submission ledger 稳健性（1 项，可能顺序/数据态相关）**。Homura prompt 语义断言红提示 prompt 文本与断言口径不一致（规则版本演进后未同步测试或 prompt）；需面-C / 治理 owner triage。
- 备注：探索轮同一套件曾 9 红、正式轮 10 红（多出 submission ledger 一项）⇒ 该项**疑似顺序/数据态敏感**，登记为不稳定候选，需独立复核（不在本骨架下结论）。

### R-3 · `D-render-red`（面-D 渲染 / 终态帧时序）

- 红项：`subagentTerminal.test.ts` > `P5 B_render 帧路径提交时序（deferred）` 与 `P5-H store-before-VM（deferred）`（2 failed）。
- 现象：`dispatch` 调用次数/事件 flush 时序断言在 **renderer-browser（chromium）** 下不满足（deferred 组）。
- 归因面：**面-D 渲染**。**诚实边界**：该文件不在 renderer-browser 的 include 之外的其他 project 断言口径可能不同；本次为 **browser-mode** 观测，是否浏览器模式特有需面-D owner 以 jsdom `renderer` 项目对照复核；本骨架不下「产品回归」结论。

---

## 五、full 4-01 门槛（DEFERRED）

`full 4-01 = DEFERRED(gate)`。本轮只跑离线子集；full 双通道需：

1. 上游面-A/B/C/D 面级闭合或显式 accepted residual；面-E 测量（F1–F5）与残差可回归（无未归因红）。
2. 通道 A 全量 + 通道 B（MDLT 跨面黄金路径）双通道全绿。
3. 残差 live 绿：R18 child p95 尾部 / B_bridge 残差 / MDLT 8 项 / G20·H1·H2 归因闭合。
4. 四值冻结；SI 腿避 DEV-SI 独占窗；DEV-CLEAN 独立。

详见 `../PLAN.md` §四。

---

## 六、产品变更自检（应否：否）

- **未改任何产品源码 / 契约 / 渲染源 / public/**。wrapper 仅驱动既有测试；pytest 用 `PYTHONDONTWRITEBYTECODE + PYTHONPYCACHEPREFIX + -p no:cacheprovider` 重定向缓存；cargo 仅写 `target/`；vitest 仅写 `node_modules/.vite` 缓存。
- **失败截图清理**：`D-render-red` 的 vitest browser 失败截图（路径 `cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/__screenshots__/subagentTerminal.test.ts/*.png`）由本次任务运行生成，已**删除并恢复**；记录见 `RESTORE_screenshots_removed.json`（含两文件 creation/lastwrite/size）。
- **测试运行时数据（诚实披露）**：U1/U3 测试自身会向各自 `modules/*/data/*.jsonl` 追加/轮转运行时日志（`events.jsonl` / `submission_events.jsonl` 等）；这是**测试套件固有副作用（运行期数据，非源码）**。建议 4-01 正式轮以隔离 data 目录执行（登记为后续改进，不在本骨架改产品）。
- **共享面**：未启动/连接共享核、桥、他人实例；未连端口；未起 electron dev。

---

## 七、三段交接（强制）

- **(1) 工程过程**：读面-E 四锚 + A–D 审计 + 4-01 设计（release_calendar）→ 建 `PLAN.md` 枚举 → 建 wrapper/driver → 经唯一入口跑 10 案离线子集 → 清理截图 → 收口本文件。
- **(2) 交接状态**：骨架 **已产出**（`../PLAN.md`）；可先跑子集 **已执行**（7 PASS / 3 FAIL / 0 BLOCKED / 0 UNDECIDABLE）；**full 4-01 = DEFERRED(gate)**；红 R-1/R-2/R-3 已归因待对应面 triage。
- **(3) 最终结果**：`SUBSET_RESULT.json`（机器逐案）+ 本文件（人读）+ 逐案适配器证据；未改产品；`run-20261127T110553Z` 为**被取代**的首跑（wrapper 解析 bug 致绿案误判 UNDECIDABLE，见其 `SUPERSEDED.md`），**本 run 为权威**。
