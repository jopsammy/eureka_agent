# f42-tui-surface · note（三段交接）

> **锚位**：跨断面状态接力锚点（与四锚并列）。
> **性质**：工程过程 / 交接状态 / 最终结果三段；不作规范性判据。
> **纪律**：外置不占常驻；审查记录只追加不修改。

## 一、工程过程（已完成哪些 task / check，以什么顺序）

1. **读现状**：桥路由/SSE、GUI 消费路径（模块8 经 cherry IPC）、opencode TUI 栈（TS/Solid/opentui）、`CUI` 被模块14 占用、实例/端口模型。
2. **查并行线程**：F702（面-A..E）；确认无 TUI 任务，但 owns 面-C/1-01b/3-09(f29)/面-B/面-D。**f29 现状更正**：WP1/FC1 已闭合（探测+init UI/骨架），环 7 EACCES = 当前不可判定；**无头 init 调用面尚未在案** → T3 未满足。
3. **Tier-1 消融**（`test_reports/f42/tier1_ablation/`）：Bun 47.6MB/93ms/93.2MB；Node 34.5MB/88ms；Rust 3.8MB/22ms/0.1MB（**空程序下界**）→ 栈 Rust。
4. **两阶段切分** + **四锚 v1** 落盘。
5. **GN-004 独立观察**（task `ses_dec59c5ceffeASwhc7545LHZv0`）= **硬阻断 H1–H11** + SOFT。
6. **四锚 v2**：逐条修 H1–H11 + 关键 SOFT（S1/S2/S3/S4/S5/S8/S9/S10）。

**过程纪律**：先取证再判；先结构后策略；规划态未 spawn 子代理（主线程 inline 规划）。

## 二、交接状态（当前处于哪个 task / check / 三值）

- **当前断面**：四锚 v2 落盘，待 **GN-004 重审（无 HARD 后）→ 人类 [V] → Homura 固定**。
- **三值状态**：
  - 单元 f42-tui-surface = **已闭合**（2026-12-19 人类指令推进；历史「未闭合」判定见下各轮记录）
  - Phase 1 各点（P1.0–P1.9）= **未闭合**
  - Phase 2 各点（P2.0–P2.5）= **当前不可判定**（gated）
  - [V1] 栈 Rust = **已裁（2026-11-26 锁定）**；语义基准 = opencode TUI（除 eureka GUI 特有外）
  - [V2] Phase 2 二次启动 = 未开始
  - [V3] cherry token = 未开始
  - [V4] 跨目录直接可拉 + 留痕 = **已裁（2026-11-26）**
  - [V5] 后端口 public 契约（s0601）= 未开始
  - [V6] SurfaceMode 安全模型 = 未开始
- **未闭合项（显式）**：
  1. **GN-004**：v1 硬阻断 → v2 硬阻断（N1/N2/N11）→ v2.1 修 → **v3 = 警示放行（无硬阻断）**；执行前 SOFT 已清（N2 措辞 / FC4 口径 / P1.5-P1.6 面重叠 / 版本登记）。
  2. Phase 2 全点 gated（等 T1/T2/T3 + [V2] + Phase1 收口）。
  3. P2.4 另等 T4。
  4. P1.8/P1.9 等 cherry token。
  5. P1.5 等 s0601 + [V5]；P1.4 等 [V6]。
  6. `工程目录拓扑.md` 未登记 module16（执行前补，S11）。
- **未决风险**：F702 接口最终签名；T3 无头 init 面交付时间。
- 2026-11-26 v2.2：人类裁决 P1.9 删除「多标签」（非人类需求，规划期外推）+ recipe_id 归一（MDLT schema 禁点号）；四锚已更正。
- 2026-11-26 v2.3：人类裁决 SurfaceMode 改「**起源判定**」——root = 人类起源（终端直起 / GUI 人点拉起，后者携 `--surface-origin human:gui`，裁决在该 TUI 内普通 question 框完成，不新增 TUI→GUI 组件）；spawned = 机器起源（`--surface-parent` 命令/信号链、TUI 内命令拉起、管道、SSH，无裁决路径、只上行信号等 root）；**agent 完全模拟人类启动不在防护范围**（人类明示不考虑）。本条取代 §四诊断草稿中「SurfaceMode 不可伪造 = 无 parent 令牌 ∧ stdin 控制台 ∧ 无 socket 父」旧句。
- 2026-11-26 Phase 1 执行收束：P1.0/P1.5/P1.6/P1.7/P1.8/P1.9 已闭合；P1.1/P1.2/P1.3/P1.4 未闭合（残余见 PHASE1_CLOSURE.md R1–R5，其中 R4 为上游无 permission 生产者）；单元整体仍未闭合；Phase 2 入口门 BLOCKED。
- 2026-11-27 追加批 2 断面：opencode TUI 语义对标复刻完成六波 MDLT（七域 227 案 / 218 PASS / 0 FAIL / 8 BLOCKED(Phase2) / 1 UNDECIDABLE(platform)）；P0 覆盖 81/98；已修 23 项缺陷；单元仍未闭合，待人类试用反馈。
- 2026-11-27 追加批 3 断面（接线 + 全量）：桥 add-only `GET /api/session` + 会话列表合并 + 历史水合 + question_card 真链路（`governance/submit` → SSE → 回执）+ @ 补全 + 静态模型/agent；permission 语义按人类裁决切除（产品中不存在）。全量 MDLT 251 案 = **249 PASS / 0 FAIL / 0 BLOCKED / 2 UNDECIDABLE(platform IME)**（2 例 raw FAIL 经隔离各 2 轮重跑全 PASS）；账本重复 sequence 事故已定点修复（备份 + 删被取代行 + tolerant 折叠 + fail-soft + `/healthz.governance`）。单元仍未闭合（待人类试用与 Phase 2 门）。

- 2026-12-19 状态推进：人类指令「除打包编译与黄金基线外全部支线闭合（含人类活测座签装修完成）」→ 单元 f42-tui-surface 三值 = **已闭合**；固定 gen7→gen8（状态段推进 + v7 归档），不改判据/证据正文。

## 三、最终结果（验证结论 / 产出物清单 / 接续入口）

- **产出物**：`spec.md`(v2) / `topology.md`(v2) / `tasks.md`(v2) / `checklist.md`(v2) / `note.md`(本) + `test_reports/f42/tier1_ablation/{setup_and_measure.py,RESULT.md}`。
- **验证结论（已完成部分）**：Tier-1 数据在案；F702 归属已核；四锚 v2 已逐条修 H1–H11。
- **接续入口**：GN-004 重审 → 人类 [V] → Homura 固定 → `tasks.md §一 W1`（P1.0 先行）。
- **Phase 1 产出物（2026-11-26 执行收束）**：
  - 模块16 源码 + 构建：`modules/模块16_TUI终端面/**`（`cargo test` 122 passed / release 可构建；最新 exe 与冻结 sha 见 `p1_0/FREEZE.json`）。
  - 契约：`public/schema/surface/{surface_protocol.schema.json,CHANGELOG.md}` 1.0.0 + `test_reports/f42/phase1/p1_5/landing/**` 落盘证据。
  - cherry 写面：`test_reports/f42/phase1/_CHERRY/**`（7 文件 token 批，定向 vitest/typecheck）。
  - 证据目录：`test_reports/f42/phase1/**`（含 `PHASE1_CLOSURE.md`、`_LIVE/**`、`_GROUP/**`、`p1_0/`–`p1_9/`）。
- **追加批 2 产出物（2026-11-27）**：+ `test_reports/f42/semantics/**`（511 项清单：P0 98 / P1 246 / P2 167）+ `test_reports/f42/mdlt/**`（harness / 7 域 recipes / 227 案 / `FINAL_REPORT.md` / `defects.json`）。
- **追加批 3 产出物（2026-11-27）**：
  - `test_reports/f42/wiring/**`（接线能力矩阵 `CAPABILITY_MATRIX.md`/`matrix.json`、会话列表与历史水合验证、question_card 真链路、@ 补全、`/healthz.governance` 探针）。
  - `test_reports/f42/mdlt/WAVES/W8_FINAL3.md`（全量 251 案最终确认跑：249/0/0/2；空帧 0 / 零断言 0）。
  - `test_reports/f42/wiring/LEDGER_ROBUSTNESS.md`（账本重复序列 tolerant 折叠 + 红先证两跑 + 与 7G-1 手工修复交叉校验）。

## 四、认知分区

- **阅读记录**：F702 control-surface/spec；f29 tasks/spec/topology；桥路由；opencode tui package.json；模块8 hostApi；EurekaInstanceLauncher。
- **诊断草稿**：
  - 模块16 = 薄 surface 支线；F702 owns 管线 → 依赖不重复。
  - 拉=直接；全开=首次 init root 人批；已 init 直开。
  - Phase 2 硬信号 T1(面-C)/T2(1-01b)/T3(3-09 无头 init)；T4 仅 P2.4。
  - SurfaceMode 不可伪造 = 无 parent 令牌 ∧ stdin 控制台 ∧ 无 socket 父。
    > v2.3 更正（2026-11-26）：SurfaceMode 已改为「起源判定」，旧句仅作历史；见 spec §二 J14 / §十六 16.1。
  - 后端口 = public 契约 + 无 decision 类。
- **审查记录（只追加）**：
  - 2026-11-26 GN-004 v1（task `ses_dec59c5ceffeASwhc7545LHZv0`）= **硬阻断** H1–H11 + SOFT S1–S12；v2 已修。
  - 2026-11-26 GN-004 v2（task `ses_dec50de66ffeapnP9quDGCqOpm`）= **仍硬阻断** N1/N2/N11（H1–H11 已基本解决）+ SOFT N3–N12；v2.1 已修。
  - 2026-11-26 GN-004 v3（task `ses_dec4cfbbfffexmG334Y2tJcCiq`）= **警示放行（CAUTION-PASS，无硬阻断）**；N1/N11 已解决、N2→v2.1 已清；SOFT 按"执行前清零"处理。**待人类 [V]。**
  - 2026-11-26 人类裁决（P1.9 语义 + recipe id 归一）已落 v2.2。
  - 2026-11-26 人类裁决（**SurfaceMode 起源判定**）：GUI 人点拉起 = 人类起源 root（TUI 内 question 框）；TUI 内命令/命令信号/管道/SSH = 机器起源 spawned；agent 完全模拟人类启动不在防护范围。已落 v2.3。
- **终态处理**：未到终态。

## 五、降级声明

- **治理入口 `governance_submit` 不可达**（"Unable to connect"）→ 按 `rules-0 §四-8.0` 改用 **`task` 入口**拉起 GN-004；已留痕（task `ses_dec59c5ceffeASwhc7545LHZv0`）。GN-004 反馈为输入，非闭合凭据。

## 六、失败回退点

| 触发 | 回退 |
|---|---|
| Phase 1 不可用 | 删除 `modules/模块16_TUI终端面/` |
| Phase 2 seam 不匹配 | 保留 Phase 1 可用态 |
| cherry token 未批 | P1.8/P1.9 延后 |

## 七、证据落点

| 内容 | 主落点 | 第二落点 |
|---|---|---|
| Tier-1 | `test_reports/f42/tier1_ablation/` | 本文件 §一-3 |
| Phase 1 | `test_reports/f42/phase1/**` | `tasks.md §四` |
| Phase 2 | `test_reports/f42/phase2/**` | `spec.md §十四` |
| GN-004 | task `ses_dec59c5ceffeASwhc7545LHZv0` | 本文件 §四 |

## 八、委派台账（task_id）

| 项 | 值 |
|---|---|
| GN-004 v1 task_id | `ses_dec59c5ceffeASwhc7545LHZv0`（`task` 入口；`governance_submit` 不可达） |
| GN-004 v2 task_id | `ses_dec50de66ffeapnP9quDGCqOpm`（`task` 入口） |
| GN-004 v3 task_id | `ses_dec4cfbbfffexmG334Y2tJcCiq`（`task` 入口） |
| 状态 | v1 硬阻断 → v2 硬阻断（N1/N2/N11）→ **v3 警示放行（无硬阻断）**；待人类 [V] |
