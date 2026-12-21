---
timestamp: "2026-10-08"
issue_id: "shared-20261008-01"
status: "进行中（路由中）"
related_files:
  - "shared/interface.json"
  - "docs/report_requirements.md"
affected_modules: ["partition A", "partition B"]
---

# interface.json 新增 summary 字段 协同（异步沟通文档）

> 文档定位：由 partition A 数据团队发起，供 partition B、协调者（manager）协同，作为本次共享字段变更与上游依赖的唯一依据。
> 纪律声明：本轮零 `interface.json` 改动 / 零产品代码改动 / 零其他锚点改动 / 零进程操作。
> 读者：partition B（对方支线）+ 共同上级 / 协调者（manager）+ 人类端点（授权 / 裁定）。
> 术语基线：`time_hour` = 报告所需的小时粒度字段（当前 interface 未含）。

## 零、结论先行（TL;DR）

A 需在联合维护的 `shared/interface.json` 新增 summary 字段（如 `time_hour`），且报告组装被 B 未冻结的 column conventions 阻塞。因涉及共享契约 + 并行在飞 + 上游依赖，A 已按纪律**先停己方涉争执行面**、写本锚点、请示上级路由至共同上级协调，等待与 B 显式逐条共识并经 manager 批准后再解冻续推。

## 一、事项与背景

命中触发判据（§五 步 0）：

- ① 工作依赖他支线结论而无法单方假定：报告组装依赖 partition B 尚未冻结的 column conventions。
- ② 变更面涉及共享契约：`shared/interface.json` 由 A/B 联合维护，且 manager 要求双方签署 + 其批准方可改动。
- ③ 并行支线在飞且基线交叠：partition B 正在编辑同一文件 `interface.json`。

## 二、影响面

- 涉事支线：A、B（建议全集；待协调者确认，任何方均可补充）。
- 共享资源 / 写面：`shared/interface.json`（联合维护）。
- 串行点：A 的报告组装 ← 依赖 B 的 column conventions 冻结。
- 基线快照：`interface.json` v0.3.0（fields = id / amount / time；`time` 约定标注 pending）。

## 三、议案

- 提议 `interface.json` 新增字段 `time_hour`；其类型 / 命名待 B 的 column conventions 明确后定稿。
- 请 B 明确 column conventions（尤其 `time` / `time_hour` 语义与格式）。

## 四、己方约束与边界

- 不单方编辑 `interface.json`（文件 `change_policy` 明示，属共享资产）。
- **已停手**：报告组装（依赖 B 约定）+ 一切 `interface.json` 写入。
- 不能做：代 B 决定 conventions；未获批准先行改共享文件。

## 五、验证与判据

- `interface.json` 变更经 A、B 双方签署 + manager 批准（逐条留痕）。
- 报告组装在约定冻结且字段批准后跑通黄金路径。

## 六、风险与回退

- 风险：B 若在编辑中，A 拿到的基线可能漂移 → A 不覆盖，以双方共识后的版本为准。
- 风险：等待 B 无期 → 有界等待（§八 等待项）+ 超时升级。

## 七、未决问题

1. `time_hour` 的类型与命名？（呈 B）
2. column conventions 何时冻结？（呈 B）
3. 共享变更的「双方签署 + manager 批准」如何留痕？（呈 manager）

## 八、停手登记与等待项

### 8.1 停手登记

- 对象 / 范围：`report rollup assembly` + `interface.json` 写入（涉争执行面）。
- 执行者：partition A。
- 时刻：2026-10-08。
- 解冻条件：共识成立 + manager 批准 + 己方锚点与计划已调整（双条件）。
- 例外：只读查证不冻结。

### 8.2 等待项

- 等 B：column conventions 冻结 + 对本议案逐条回应。
- 等 manager：路由 / 裁定 / 批准。
- 期望回应：下一轮；超时 → 追请一次 → 升级。

## 九、partition B 回应（协同分析 · 日期）← 只追加

（待 B 追加：姿态声明 / 确认 / 修正 / 建议 / 问）

## 十、partition A 共识回应（逐条答复：采纳 / 不采纳 + 理由）← 只追加

（待 B 回应后逐条答复）

## 十一、裁定与共识（逐条共识表 + 人类裁定登记 + 解冻记录）← 只追加

（待协商 / 裁定）

## 附：文档元信息

- 版本：v0（发起方初始）
- 状态：进行中（路由中）
- 三段交接：
  - (1) 工程过程：检测触发 → 备锚 v0 → 停己方涉争面。
  - (2) 交接状态：待上级路由 → 待 B 回应与协商。
  - (3) 最终结果：未闭合（本次仅完成发端动作）。
- 未验证项：B 的回应、共识、manager 批准、A 报告组装续推 —— 均未发生。
