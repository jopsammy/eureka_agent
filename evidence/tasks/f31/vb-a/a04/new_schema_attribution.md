# A-04 并发新增 2 项归因（2026-10-21）

> **背景**：`assert_a04.py` 重钉复跑时 `public/schema` 实计 **23**（A-04 审计基线的 21 + 2）。本文件只读确认新增项身份，**不改 `public/`**。
> **归因结论**：2 项均为**他支线并发新增**，与 f31 审计写面无关；f31 不主张其归属，仅按“并发新增允许项”登记。

| # | 文件 | 来源支线 | mtime | 大小 | SHA256（前 16） | 与 f31 的关系 |
|---|---|---|---|---|---|---|
| 1 | `public/schema/kernel/kernel_sidecar.schema.json` | **f36（kernel independence）** | 2026-10-20 19:32:45 | 2,759 B | `145c0c9b391675c1…` | 无：f36 共享核独立看护的 lease 契约（文件 `description` 明示「f36」）；f31 只读 |
| 2 | `public/schema/subagent/subagent_cluster_actions.schema.json` | **f27（agent cluster tree）** | 2026-10-20 01:38:57 | 9,152 B | `f8a05b70da9313ba…` | 无：f27 集群动作 IPC 契约（`$comment` 明示 f27 WP-D / 2026-10-17 s0601 冻结）；f31 只读 |

## 一、身份证据（只读）

- `kernel_sidecar.schema.json`：`title = "Eureka Kernel Lease Sidecar"`；`description` 首句「共享核独立看护（**f36**）的租约契约 1.0.0」。
- `subagent_cluster_actions.schema.json`：`title` 含「f27 集群树」；`$comment` 记「@version 1.0.0（2026-10-17，经 s0601，人类显式裁决 = b 正式契约化）」。
- 交叉引用（只读检索）：`.trae/specs/f36-kernel-independence/**`、`.trae/specs/f27-agent-cluster-tree/**`、`.trae/documents/20261020_模块0_f36_*` 均引用对应 schema；**f31 的 spec/ledger 未生成/未写这两项**。

## 二、为何不构成 f31 偏差

1. A-04 的审计对象是「审计时点的 public 契约面」；两项在 **A-04 执行之后**由他支线新增（mtime > A-04 基线 T0）。
2. 两者均**非 f31 写面**（f31 不改 `public/`，I3）；f31 无权限、也未执行其创建/修改。
3. 按 f31 重开条件（基准变更）应由 owner 支线对其契约负责；f31 只登记“并发新增允许项”，**不静默放宽**：任一项缺失 → A-04 计数断言必红（RED 夹具见 `red_concurrent_removed.txt`）。

## 三、器械自检

- 观测发生性：`os.walk(public/schema)` 实计 23 文件（21 既有 + 2 新增）；两新增项大小/mtime 与 `Get-Item` 回显一致。
- 反证：临时副本删除 `kernel_sidecar.schema.json` → 计数 22 ≠ 23 → `AssertionError`（见 RED 输出）。
