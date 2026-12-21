# 跨支线共享面事故登记（非本叶写面）

## 事件

- 时刻：2026-11-26 ~17:25–17:30（本地）
- 对象：`modules/模块3_控制面闸门/data/submission_events.jsonl`（**共享**治理上交账本）
- 现象：submission `gn004-f702-faceE-20261126-02` 出现**两条 sequence=6**：
  - `2026-11-26T17:25:47.690458+08:00` `recovery_required`（madoka, expected_version=5）
  - `2026-11-26T17:27:00.616787+08:00` `execution_succeeded`（governance_agent, expected_version=5）
- 后果：`SubmissionStore._load → _apply` 抛
  `SubmissionStoreError: 事件序列不合法: gn004-f702-faceE-20261126-02`；
  桥 `run_bridge → governance_settle_recovery()` 启动即崩（`bridge_stderr.log` traceback），
  导致 **任何** bridge 无法启动（不只是本叶）。

## 归因与处置

- 归因：并发支线 **面-E（faceE）** 的 GN-004 提交流程在 recovery 与 execution 之间产生 sequence 冲突/重复写；非本叶写面，非本叶写入。
- 本叶处置：
  - **不改写他方共享账本**（不删/不改 `submission_events.jsonl`）。
  - R-9 短回复写放大段改用 **kernel-only** 探针（写放大以核 truth DB 为准，与桥无关）完成取证：
    `arm-legacy-short-s1`（10 短回合，6 行/回合，single part.text，~1804B）。
  - 留证：`evidence/r9-legacy-short-s1d`（bridge BLOCKED, rc 转述）、`arm-legacy-short-s1_BRIDGE_BLOCKED/bridge_logs/bridge_stderr.log`。
- 建议：面-E / 治理面 owner 修复该 submission 的序列冲突（或对坏行做受控隔离），并检查 recovery_required→execution_succeeded 的并发写竞态。

## 影响声明

- R-4 A/B 与 R-9 long 两臂（发生在 17:18–17:27 之前）不受影响；R-9 短段以 kernel-only 口径补全。
- 该事故可能是**跨支线全局阻断**（bridge 不可启），建议上游/人类尽快路由到面-E owner。
