# GN-004 F701 新四锚 审查摘要（R1）

- **审查器 task_id**：`ses_e3c697143ffe9Tt5cS9I0i0xtJ`
- **结论**：**阻断**（3 HARD；14 SOFT；不可提呈）。
- **完整重审**：修正后全量重审（不得只审修正点）。

## HARD（3）

### HARD-1 预注册 ↔ 阈值时序循环
- `checklist.md:100-102` 强制 `prereg.thresholds.derived_from` 非空且 `baseline_run/` 前缀；`:114` 要求 `prereg.mtime < baseline.start_time`。
- E0 无前轮基线 ⇒ 预注册时阈值只能 `[UNMEASURED]`；为过门回填则违反时序（正是“先跑后补”）。
- `:101` 用 `baseline_run/`，`:149` 用 `run_<n>/baseline/metrics.json#...`，全文无 `baseline_run/` 定义。
- `tasks.md:182` 说“E0-BASE 后写 derived_from”与“基线指纹 E0-BASE 现场登记”互斥。
- **修**：拆 **prereg（procedure，阈值仅 `[UNMEASURED]`）** 与 **threshold_manifest（基线后派生，独立时序门）**；`derived_from` 检查移入 manifest；路径统一 `run_<n>/baseline/metrics.json#/metrics/{metric}`；E0 角色二选一并写死（E0 只测基线+manifest，不判“超越”；或预注册判定 procedure）。

### HARD-2 依赖链四处不一致
- 含边：`topology.md:118/119/39-41/44/186`；缺边：`topology.md:145/164-165`、`tasks.md:140`；第三种：`tasks.md:56`（TREAT 依赖 BASE 装置令牌，未提 EXEC/HOT/METER）。
- 后果：可在 A{n}-EXEC/HOT/METER 未就绪时开跑处理臂；MIS 输入不完整，“宽 5”结论对但推导链不成立；SP-03 自检假阳性（`checklist.md:198`）。
- **修**：唯一权威边表（`topology §四`）补 `A{n}-EXEC/HOT/METER→E{n}-TREAT`、`E{n}-TREAT→E{n}-SEM`；装置串行与依赖边分列；同步 `tasks.md:56/140`、`topology.md:145/164-165`；重算 MIS；更正 SP-03/D1。

### HARD-3 M2 验收三处冲突
- `spec.md:153` M2=方向性（必须超越）；`tasks.md:182` E0 go/no-go M2=不劣化；`checklist.md:164` “不劣化且显著提升”。
- **修**：二选一并写死——分阶段门（轮内 M1/M2 只要求不劣化；GN 要求超越）或统一（M1/M2 均超越）。推荐**分阶段门**（符合迭代环）。

## SOFT（14，摘要）
- S-1 `process-per-agent` 列红线但依据是 `[推断]`；建议移出红线，改“架构默认 + V4 门”或标“暂定约束，不作违规判据”。
- S-2 `A_main` 词表纪律与 `A_main_kernel` 冲突；豁免并给正则 `\bA_main\b(?!_kernel)`。
- S-3 `run_<n>/a_main/**` 易误判 F34；改名或加注。
- S-4 `groups/session.ts:309` 引用错（:309 是 history；interrupt 在 :345-355）。
- S-5 `event/sql.ts:22-23` 是 `(aggregate_id,seq)` 唯一索引；`event_id` 主键在 `:13`。
- S-6 裸写 `session.ts:630` / `run-state.ts:163-171` / `prompt.ts:1352` 路径歧义；写全路径。
- S-7 G-M 组长 = ANALYSIS 同一 owner；建议独立或注明 ANALYSIS 只产草稿。
- S-8 M4 崩溃注入未定义“隔离核实例 + 跨支线协同”；否则击杀共享核；E0 前置须写独立核实例 + 协同锚点。
- S-9 F34 out-of-scope 段带入依赖顺序；只留路径 + 一行说明。
- S-10 `checklist` 缺自身 append-only 变更区。
- S-11 无 `.trae/documents/` F701 变更档、`current-note` 未登记；规划期豁免须显式声明 + G2 待办。
- S-12 N 硬编码 `{1,10,50,100}` 与预注册自由度不一致。
- S-13 `A0-COLD N/A` 为推断；F0 须复核。
- S-14 `G-BASE` 只写 PASS，未列 `BLOCKED/UNDECIDABLE` 六值映射。

## 待人类裁（3）
1. **V1 / `模块i_EurekaProkaryon` 的人类裁决留痕**：新五件称“沿用 2026-11-10 人类裁决”，但无独立批准记录（`.anchors`/Homura/`.trae/documents/` 均无）。是否以本轮对话为准记录？若不记录，`spec.md:262` 禁区#15“不得重开 V1/落点”超前提。
2. **`process-per-agent` 是否升格为红线**：当前依据是 `[推断, INFERRED-STRONG]`。
3. **M2 是否分阶段门**：轮内不劣化 + GN 必须超越（推荐）或统一必须超越。

## 完整重审要求
修正 HARD-1/2/3 + SOFT 后，重跑全量 T1：五件 + note 原文、prereg/manifest 时序可满足性、唯一边表 + MIS 重算、M2 唯一判据、SP-03/D1 更正、诚实性核对、F34 隔离；无 HARD 才提呈。
