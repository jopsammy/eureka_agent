# MDLT v2 既有绿证回审（S5 活跃支线）

> **性质**：只读回审叶。人类 2026-11-04 裁「MDLT 全量强化」；本叶按 `AGENTS.md §4.13` 新增的 MDLT v2 语义（前置配置门 / 动作-读回 / 代码级止损 / 四值 / 既有绿证回审）与 `10_机器活测与对账手册.md §B-增补15`，逐案回审 f25/f26/f27/f28/f29/f34/f37/f38 的 MDLT / 通道 B 绿证。
> **边界**：未起 dev、未碰共享核 4096 / 桥 8770；未改 `public/`、`.trae/rules/`、`.eureka/rules/`、`current-note.md`、`s5-finalization` 四锚；未改任何既有证据原文；未 git 提交。
> **证据源**：只采信 `test_reports/` 与 `modules/**/evidence/` 中的原始证据（JSON / 脚本 / 日志），不采信支线 README 自述；README 自述与原始证据不一致处已在逐案理由中标注。

---

## 一、结论摘要

**37 个回审条目：维持绿 5 / 需重跑 11 / 降级 UNDECIDABLE 4 / 降级 BLOCKED 1 / 不适用 16。**

| 结论 | 数量 | 含义 |
|---|---:|---|
| 维持绿 | 5 | 满足 v2 七项（或纯 UI 形态按 §4.13 允许 UI 手法单独收口） |
| 需重跑 | 11 | 观测真实发生，但缺完整 preflight / watchdog / 四值 / 超 5min；按 v2 必须重跑后才能作绿证 |
| 降级 UNDECIDABLE | 4 | 判据弱（needle-only）、仅 UI 点选冒充行为链、或非产品 MDLT（本地 harness） |
| 降级 BLOCKED | 1 | f38/dev-30 事故现场：前置门失败，正确判 BLOCKED（参考样本，不是产品绿） |
| 不适用 | 16 | 非 MDLT（纯 UI/配置/单测/桥容量）或原文已自判当前不可判定 |

**一句话**：S5 既有绿证中，只有 **f34 清洁批（T3-5 / CASE0FG2 / ROOTGATE）**、**f29 WP1 纯 UI 八环** 与 **f38 CUI MDLT v2 主跑** 可直接维持绿；其余行为链绿证大多观测真实，但普遍缺完整前置门/代码级止损/四值，按 v2 需重跑；另有 4 项应从 MDLT 绿证中降级（其中 2 项是标题/标签误称 MDLT）。

---

## 二、逐支线计数

| 支线 | 维持绿 | 需重跑 | 降级 UNDECIDABLE | 降级 BLOCKED | 不适用 |
|---|---:|---:|---:|---:|---:|
| f25 | 0 | 2 | 1 | 0 | 1 |
| f26 | 0 | 3 | 1 | 0 | 3 |
| f27 | 0 | 2 | 1 | 0 | 1 |
| f28 | 0 | 2 | 0 | 0 | 4 |
| f29 | 1 | 0 | 0 | 0 | 2 |
| f34 | 3 | 0 | 0 | 0 | 2 |
| f37 | 0 | 2 | 1 | 0 | 2 |
| f38 | 1 | 0 | 0 | 1 | 1 |
| **合计** | **5** | **11** | **4** | **1** | **16** |

---

## 三、维持绿清单（附范围限定）

| 支线 | 案件 | 范围限定 |
|---|---|---|
| f29 | WP1 八环 UI 探针 | 纯 UI 形态（设置页探测按钮/路由/六标物/init 落盘）；§4.13 允许 UI 手法单独收口；环 7 原文已判当前不可判定 |
| f34 | T3-5 严格覆盖 | 仅 guard 驱动 subtree 样本；node-scope 变体仍待裁 |
| f34 | CASE0FG2 前台卡死解锁 | 仅该前台样本；`CASE0FG` 子代理拒绝执行仍不可判定 |
| f34 | ROOTGATE 严格门样本 | 仅“严格门有真实样本”；root-auto 严格级终止+起搏仍当前不可判定 |
| f38 | CUI MDLT v2 主跑（dev-31） | PASS 仅指主严格跑；`stability=FLAKY`，attempt2 有 `D_end` 产品可见异常，不得写成“稳定全绿” |

---

## 四、需重跑清单（按优先级）

### P0（直接支撑 S5 闭合声明）

1. **f25 K6B GN-004 条件加载** — `test_reports/f25/k6_channelB_20261103/`。链真实（6/6），但前置门缺 agent API / 端口三源 / provider，且无四值分离。
2. **f25 H3 现状对齐真实回合** — `test_reports/f25/w1/h3_channelB_live.json`。单案总墙钟约 461s（started 20:37:59 → final 20:45:40），超 §4.16 单次 ≤5min；状态档另记 20:52，时间线不一致。
3. **f26 C3 狂奔档 GN-004 派发** — `test_reports/f26/w1/mdlt_20261103/c3_gn004_madness.json`。无代码级 watchdog/子进程 timeout，前置门不完整。
4. **f28 clean2 fork/revert MDLT** — `test_reports/f28/w1/clean2_20261103/mdlt_dev26.json`。C6 链真实，但无全局 watchdog、前置门不完整；C8 回退判据仍未达成。
5. **f37 H-13d live 真实产品回合** — `test_reports/f37/hsg/mdlt_20261103/h13d_live.json`。真实注入/read/HSG 成立，但前置门与 watchdog/四值不足。

### P1（支撑支线闭合或关键能力）

6. **f28 clean compact 200 + 真实回合** — `test_reports/f28/w1/clean_20261103/channel_b_live.json`。渲染层头仅私有桥代偿，前置门/watchdog/四值不足。
7. **f37 C-HSG-16 S1-S4** — `test_reports/f37/hsg/mdlt_20261103/chsg16_live.json`。S5 产品自动接线已自判不可判定；缺完整前置门/全局 watchdog/四值。
8. **f27 R5 F1 真机复验** — `test_reports/f27/r5/live/after_fix/live_verify_f1.json`。真实注入+子代理树成立，但装置为 2026-10-24 旧口径，前置门/watchdog/四值不足。
9. **f26 C9 指挥档装配** — `test_reports/f26/w1/c9_prompt_wire_20261104/README.md`。真实回合+核 prompt 读回成立，缺全局 watchdog/前置门/四值。
10. **f27 reload 假 working 修复复测** — `test_reports/f27/w1/reload_fix_20261103/README.md`。自检/跨版本红先证成立，但前置门仅 ENV_GATE，无全局 watchdog。
11. **f26 C2 chat 子句** — `test_reports/f26/w1/mdlt_20261103/c2_c5_chat.json`。负例成立，同 C3 缺 watchdog/前置门/四值。

---

## 五、降级清单

| 支线 | 案件 | 降级到 | 理由 |
|---|---|---|---|
| f25 | K6 runtime 半 live | UNDECIDABLE | 原文自认 dev 渲染层→桥环未覆盖；不是完整 MDLT |
| f26 | UI 活测（README 曾称通道 B/MDLT） | UNDECIDABLE | 实为档位/两态 UI 点选，无提示词注入→agent 行为链；MDLT 标签不成立 |
| f27 | 终端冻结 UI 实机 | UNDECIDABLE | UI 点击后的显示采样，无注入/自检/红先证 |
| f37 | H-13d local harness（标题称 MDLT） | UNDECIDABLE | 原文自标 `local_harness_mdlt` / `not_product_dev=true`；不是产品 dev MDLT |
| f38 | dev-30 recon | BLOCKED | 前置门失败（eureka off / 路由 #/ / api 23363 vs 23334 / agent API Network Error）；正确 BLOCKED，不是产品红/绿 |

---

## 六、Top 风险

1. **前置门缺失是系统性问题**：11 个需重跑条目中，绝大多数都有“真实回合 + 器械自检 + 红先证”，但缺 agent API / 端口三源 / provider 前置门。它们不能直接维持绿，但也不应被误判为产品红——正确口径是“需按 v2 重跑”。
2. **f25 H3 存在 5min 超标**：脚本内 `DEADLINE_S=250`，但单案从开始到 final 约 461s；说明“脚本内 deadline”之外仍有等待/复核窗口未被硬截止。这是 §4.16 的真实风险点。
3. **MDLT 标签误称会抬高绿证数量**：f26 `ui_live_20261103` 与 f37 `hsg/h13/d/channel_b.json` 都出现“通道 B（MDLT）”字样，但前者是 UI 点选、后者是本地 harness。若下游锚点直接引用标题，会把 UI 证据当行为链绿证。
4. **f28 C8 旧假绿已修正但未达成**：`routes_removed` 自指假绿已在 clean2 修正；`c8_rollback_criterion_met=false`、渲染层全量回退未演示。不得再引用旧 `rollback_drill.json` 的 `verdict=true` 作为 C8 达成。
5. **f38 v2 PASS ≠ 稳定绿**：`stability=FLAKY`，attempt2 出现 `D_end`（核 DB 完整、CUI DOM 截断）是产品可见异常；应作为产品发现保留，不得降级为 harness 失败。
6. **f34 维持绿范围必须限定**：只维持 T3-5 / CASE0FG2 / ROOTGATE；root-auto 严格级终止+起搏仍未取得真实样本，不得外推。

---

## 七、闸门包（无法由本叶单方回审的项）

| # | 项 | 需要谁 | 说明 |
|---|---|---|---|
| G-1 | f25 H3 时间线不一致 | f25 归属方 | `h3_channelB_live.json` 的 `generated_at=20:38:04` / `final.judged_at=20:45:40`，`h3_channelB_status.json` 写 `turn_finished_at=20:52:00`。本叶按最保守口径判 >5min；请归属方确认实际墙钟与是否重跑。 |
| G-2 | f27 / f37 证据树枚举完整性 | f27 / f37 归属方 | 两支持久证据树文件量大（f27 约 4,170、f37 约 2,995），本叶按 `MDLT/channelB/live` 文件名与 README 索引抽取代表性案件；请归属方确认无遗漏的行为链绿证。 |
| G-3 | f26 / f37 MDLT 标签更正 | f26 / f37 归属方 | f26 `ui_live_20261103/README.md` 与 f37 `hsg/h13/d/channel_b.json` 的 “MDLT / 通道 B” 标签应改为 UI / 本地 harness；证据原文不改，仅加注。 |
| G-4 | f28 旧回退绿引用面 | f28 / 主线程 | 确认 `rollback_drill.json`（旧假绿）不再被任何锚点/交付物引用；clean2 的 `rollback_drill.json` 已改为严格判定但 `c8_rollback_criterion_met=false`。 |
| G-5 | f38 stability FLAKY 的闭合口径 | f38 / 主线程 | v2 主跑 PASS，但 attempt2 `D_end` 是产品可见异常；是否以“PASS + 已知 FLAKY 缺陷”进人类活测，需人类裁决。 |

---

## 八、红先证与器械自检

- 判据函数：`audit_rules.classify()`（`test_reports/mdlt_v2_20261104/audit_rules.py`）。
- 红先证：`redfirst_v2_audit.py` → `redfirst_v2_audit.json`；**7/7 RED 抛 `AssertionError` + 7/7 GREEN 通过**，`detector_non_tautological=true`。
  - 覆盖：`needle_only` → 降级 UNDECIDABLE；`no_preflight` → 需重跑；`v2_full` → 维持绿；`preflight_blocked` → 降级 BLOCKED；`long_poll` → 需重跑；`ui_form_exception` → 维持绿；`ui_only_no_exception` → 降级 UNDECIDABLE。
- 器械自检：`instrument_selfcheck.ok=true`（读取 `retro_audit.json` 37 案 + 9 份原始证据文件均存在且非空）。
- 复算：
  ```powershell
  python "D:\eureka_agent\test_reports\mdlt_v2_20261104\build_audit.py"
  python "D:\eureka_agent\test_reports\mdlt_v2_20261104\redfirst_v2_audit.py"
  ```

---

## 九、证据索引

| 文件 | 内容 |
|---|---|
| `retro_audit.json` | 机读矩阵：branch / case / evidence / checks{} / verdict / reason（37 案） |
| `retro_audit.md` | 逐支线逐案表（人读） |
| `redfirst_v2_audit.json` | 红先证两跑 + 器械自检 |
| `audit_rules.py` | 四值判据函数（只读审计用，非产品合规判据） |
| `build_audit.py` / `redfirst_v2_audit.py` | 可复算脚本 |
| 原始证据 | 见 `retro_audit.json.cases[].evidence`（仅引用，未修改） |

> 本报告不修改任何既有证据/锚点原文；f25/f26/f27/f28/f29/f34/f37/f38 的最终三值与闭合结论仍由主线程/GN-004/人类裁决。
