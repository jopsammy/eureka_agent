# Stage2 治根中层 · 组级计划与拓扑（BP-1 / BP-2 / D2）

> 元纪律 `G0-zero-mask-meta-discipline-ritual`（别名 Zero/lelouch）与 `mdlt-machinery` 已逐节点召回。
> 角色：Stage2 治根**中层**（组级契约 + 叶调度 + 整合验收）。最终验收归 leader / 人类。

## 一、组级契约（冻结）

- **输入**：`stage1_layer/STAGE1_FINDINGS.md` + `runs/run-20261128T162131Z/`（e2e_restart_reload=FAIL）。
- **组级基线 v0（已确证，静态 + 运行时证据）**：
  - BP-1 = router 读面（plain `/session`、`/session/{id}`、`/session/{id}/message`）只信内存 `_meta`；readmodel 已存在但只接 `list_sessions_start`；shard 单会话可按 id 从账本重建，**枚举**缺失。
  - XR1/XR2/XR5 的 FAIL 含测试装置就绪竞态（目录库实测 A/B 均 `available`、Top-2）；XR3 为真产品断点。
- **交付物**：本目录（证据 + 报告）+ 三处产品修复 + 三份变更档。
- **消费者**：leader（回报四值）、后续 Stage3/人类活测。
- **验收**：`e2e_restart_reload` PASS（XR1/2/3/5 绿、XR4 保持）+ `inv_suite` PASS + `gate_default_path` PASS（经唯一入口 adapter，dev offset 隔离实例，clean-env）。

## 二、工作图（写面互斥）

| 组 | 归属 | 写面（互不重叠） | 验收 |
|---|---|---|---|
| G-BP1 | 叶 A | `modules/模块i_EurekaProkaryon/session/router.py` + 新单测 | 单测红先证；e2e restart XR3 转绿 |
| G-BP2 | 叶 B | `cherry-studio-v1.9/src/main/services/agents/services/workspaceSessionDirectory.ts` + 其 test | 单测红先证；隔离实例目录落点 |
| G-D2 | 叶 C | `modules/模块3_控制面闸门/submission_store.py` + 新单测 | 并发红先证；既有 6 例回归 |
| G-VERIFY | 中层 | `test_reports/f702/release/stage1_layer/case_e2e_restart.py`（仅就绪等待）+ 编排复跑 | 全生命周期复跑 |

## 三、独立集 / 调度

- 叶 A / B / C 文件互斥、无共享装置，**并行**。
- 复跑（G-VERIFY）独占一个 dev offset 实例，必须**串行**于代码改动落盘后；起停按 §4.15/§4.16（avail≥6144、逐台串行、按自身 PID 清）。
- 复跑证据写 `runs/run-<ts>/`（run-scoped 唯一）。

## 四、失败回退

- 叶失败 → 按各自契约回到「改动前文件状态」（仓库无 git，改前快照由各叶自行保留 `*.f702bak` 或记录 diff）；中层接管或重派。
- 复跑 BLOCKED（资源/实例）→ 静置重试一次；仍 BLOCKED 记 `BLOCKED`，不伪造红绿。

## 五、残差预登记

- readmodel `catch_up()` 全量遍历账本的成本（增量水位优化）。
- BP-1 若 dashboard 仍读内存 `_meta` 的写路径语义不变（本次只改读面）。
- BP-2 cherry 写面登记待补（`workspaceSessionDirectory.ts` 未列名于 s5 写面表）。
- XR1/XR2 装置就绪竞态属测试装置健壮性，非产品弱化判据（红先证保持）。
