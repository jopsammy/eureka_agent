---
timestamp: "2026-11-03 01:00:00"
issue_id: "模块0-20261103-02"
status: "已完成"
related_files:
  - "d:/eureka_agent/test_reports/f37/hsg/ch1/submission_draft/schema/governance_event_log.schema.json"
  - "d:/eureka_agent/test_reports/f37/hsg/ch1/migration/"
  - "d:/eureka_agent/modules/模块1_治理事件日志/data/events.jsonl"
affected_modules: ["模块0", "模块1", "模块2", "模块3"]
---

# CH-HSG-1 严格 uuid 化 + 迁移 dry-run（副本）

> 人类裁决（本轮输入）：**CH-HSG-1 采用「严格 uuid + 迁移」**——1.1.0 保持 `id: format=uuid`，不引入 anyOf；928 条非 uuid 历史行**迁移**。
> **纪律**：只读真账本，全部动作在 `test_reports/f37/hsg/ch1/migration/dry_run/**` 副本上；**不写** `modules/模块1/data/events.jsonl`、`public/`、`.anchors/**`、cherry。

## 一、问题分析

- 10,218 行事件中，**928 行** `id` 非标准 uuid：915 行为 32 位十六进制（无连字符）、13 行为 `evt_<epoch>_<suffix>`。
- 1.0.0 契约声明 `format: uuid`；严格校验器下这 928 行非法（历史兼容缺口）。
- 人类已裁「严格 uuid + 迁移」，因此必须给出**可复核、可回滚、可证明只改这 928 行**的迁移方案。

## 二、方案

1. **schema 回严格**：`id` = `{type:string, format:uuid}`（删除上轮 anyOf 三形态）；`ref_kind` 与三条条件约束保留（写侧收敛不变）。
2. **全量盘点 + 引用图**：逐行列出 928 行（行号 / 原 id / 形态 / 是否被其它事件字段引用）。
3. **确定性映射**：`uuid5(NAMESPACE_URL, "eureka/event/" + old_id)`，与现有 9,290 uuid 去重校验；映射表 sidecar（`MAPPING.json`），**不改行结构**（`additionalProperties:false`，不加 `legacy_id` 字段）。
4. **改写策略**：只替换这 928 行的 `id` 值；其余 9,290 行**逐字节不变**（逐行 sha256 对比证明）。
5. **写前备份 / 写后校验**：备份原文件（副本内），迁移后 10,218/10,218 对严格 uuid 契约通过；引用图证明无悬空。
6. **红先证**：非法 id → 拒绝；迁移后同一行 → 通过；把迁移行 id 还原 → 再次拒绝（严格性可感知）。

## 三、风险

- 引用断裂：若 928 个 id 被 `checkpoint_ref` 等字段引用，迁移必须同步改写引用。**本 dry-run 先出引用图**，有引用才在方案中加「同步改写」；无引用则只改 id 列。
- 映射碰撞：uuid5 理论稳定；仍需与 9,290 现有 uuid 做集合去重。
- `id` 是事件主键（回放/追溯）：sidecar 映射必须随迁移一起归档，供回滚与 lineage。

## 四、步骤

- [ ] 改 schema（严格 uuid）+ 更新草案文档口径。
- [ ] `migration/tools/plan_migration.py`：盘点 / 引用图 / 映射 / 副本改写 / 校验 / 红先证。
- [ ] 产出 `PLAN.md` / `MAPPING.json` / `DRY_RUN.json` / `ROLLBACK.md` / `RED_FIRST.json`。
- [ ] 更新 `validation.json`（pre-migration 928 expected-fail + post 0 fail）。
- [ ] CP as-of 刷新（不 append 四锚）。

## 五、预期

- dry-run：928 改 / 9,290 不变 / 迁移后 10,218 全通过 / 引用图无悬空 / 红先证 3 项成立。
- 真账本零改动（sha256 前后相同）。

## 六、实际结果（2026-11-03 01:20）

### 6.1 schema 回严格

- `governance_event_log` 1.1.0-draft：`id = {type: string, format: uuid}`（**删除 anyOf**）；`ref_kind` + 三条条件约束保留。
- fixture：合法 **4/4**；非法 **7/7 精确 pointer**（新增 hex32 id、`evt_*` id 两条 → `/id`）。

### 6.2 迁移 dry-run（副本）

| 项 | 结果 |
|---|---|
| 真账本（as-of 01:0x） | **10,246 行**；uuid 9,318 / hex32 **915** / evt **13** / other 0 |
| 待迁移 | **928** |
| 引用完整性 | 928 个坏 id 在其它事件字段中被引用 **0 次** → 无需同步改写；迁移后悬空 **0** |
| 映射 | `uuid5(NAMESPACE_URL, "eureka/event/"+old)`（确定性，碰撞检查通过）；sidecar `MAPPING.json` |
| 改写面 | **928 改 / 9,318 逐字节不变 / 928 行仅 id 变化**（逐行深比较） |
| 迁移前校验 | **928 非法（全部 `/id`）** |
| 迁移后校验 | **10,246 / 10,246 通过** |
| 红先证 | 非法 id 拒 / 还原旧 id 拒 / 迁移后通过 = **3/3** |
| 真账本 | **零改动**（sha256 前后一致） |

> **注意**：账本在增长（00:43 的 10,218 → 01:0x 的 10,246）。真实迁移必须**冻结窗口 + 重新快照**（`PLAN.md §六`）。

### 6.3 CH-HSG-2

- 复查：`awaiting_human`、version 2、content_hash `0217612e…3ae84`（**未变**）；未写 `public/`。

### 6.4 CP as-of

- 复算 `2026-11-03T02:06:54+08:00`：检出 **2 条外部漂移**（f34 checklist/note）→ 刷新后 0；44/44、H-01 0、H-02 0、coverage 44/44、fold A/B true、计数 30/13/1 不变。
- H-14e 快照/差分/镜像已按同批文档重生成（diff 0 / mirror PASS）。

## 七、经验与记录

- 迁移前必须先做**引用图**：本次 0 引用使方案极简（只改 id 列）；若当初直接迁移，可能漏改引用。
- **账本是活的**：两次盘点 10,218 → 10,246，行号会漂；方案必须内建「冻结 + 重新快照 + 行数断言」。
- 严格 uuid 化把「历史兼容」从契约侧转到**数据侧**：契约不放宽、迁移补数据；红先证要覆盖「迁移前拒 / 迁移后过 / 还原再拒」三段。
