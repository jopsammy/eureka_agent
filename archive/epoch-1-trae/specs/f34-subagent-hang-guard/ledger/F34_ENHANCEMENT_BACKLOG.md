# F34 增强 backlog（防策略蒸发）

> **归属**：F34 自有；F701 完成后消费。**不属于 F701 范围。**
> **目的**：把已讨论的 A_main / B_render / R-U1+R-U2+R-U4 / R11 策略固定下来，避免随 F701 重构而蒸发。

## 0. 依赖顺序

`F701 完成 + 全量接线` → `F34 解冻` → `A_main 增强` → `R-U1+R-U2+R-U4` → `R11` → `F34 收口`。

## 1. A_main（stop 确证）

- **现状**：`A_main=119.0ms` 是**主进程段**（stop 确证）；**不是 renderer 段**。renderer 段是 `B_render`；核侧另记 `A_main_kernel`。**不得把 119.0 当 renderer 或核侧基线。** 轮询/镜像双写。
- **F701 后**：stop 请求/终态事实走真相热面；主进程订阅 `terminal.confirmed`；去掉固定轮询与双写。
- **预期**：−20～40ms（推断；需 A/B）。
- **注意**：F34 侧接收 F701 事实，不在 F34 内重造真相。

## 2. B_render（170ms React 提交）

- **事实**：`store→commit 170.4ms` 是 React 提交；`B_render p50=231.4`；与节点数不相关（r=−0.76）。
- **不是核问题**：F701 不能砍这 170ms；不要把 B_render 写进 F701 的核实验。
- **F34 侧手段**：R-U1（多车道）+ R-U2（提交帧预算）+ R-U4（跨会话合拍）；必要时 >500 再谈 Canvas。
- **预期**：组合 p50 250–300，p95 结构性 >300（推断；需 A/B）。

## 3. R-U1 / R-U2 / R-U4

- **R-U1**：renderer 多车道优先级（终态/状态 > 结构化 > text-delta）。
- **R-U2**：帧内提交预算 + 分类表；终态快车道并入 U2 空闲额度（不独立双路径）。
- **R-U4**：跨会话合拍（全局 flush tick + dirty set）。
- **命名**：`R-U1/R-U2/R-U4` = R11 renderer 候选；`M1/M3` = Eukaryon 模块；不得混用 U1/U3。

## 4. R11

- R11 的 renderer/queue/multi-instance 计划（U15/U4/U1/U2/U14/U6/U17 等）在 F701 完成后再排；
- F34 的 A_main/B_render 修复是 R11 的前置输入；
- 不得把 R11 写进 F701。

## 5. 防蒸发纪律

- 本 backlog 是 F34 的**唯一策略落点**；F701 spec 只挂指针，不复制正文。
- 任何 A_main/B_render 的新结论追加到本文件，不回写 F701。
- F34 解冻前，本 backlog 必须与 F701 的“接线完成”证据对齐。

## 6. 口径更正（2026-11-10，F701 独立核对）

1. **`A_main=119.0` = 主进程段（stop 确证）**，不是 renderer；renderer 段是 `B_render`；核侧 `A_main_kernel` 是另一指标。不得混用。
2. **核侧四指标无已实测零基线**（`[UNMEASURED]`）；不得继承 119.0 当核侧基线。
3. **“禁止 process-per-agent”是 `[推断, INFERRED-STRONG]`**，不是已批准结论；F34 不得据此当硬门。
4. **durable event 并非天然不可变**：`remove()` 会硬删且被调用；**`owner_id` 不能默认当互斥栅栏**（默认静默跳过）。F34/F701 的真相面设计须显式处理删除与 fencing。
