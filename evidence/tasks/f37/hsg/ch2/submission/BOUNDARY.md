# CH-HSG-2 · 与现有 `public/schema/**` 的边界对照

> 只读对照（`public/**` 未改动）。目标：让 Geass/人类在写入前能一眼看清「新增 / 冲突 / 耦合 / 命名风险」。

---

## 一、命名空间与同名冲突

现有 `public/schema/` 家族（只读盘点）：

| 家族 | 文件 | 与本次关系 |
|---|---|---|
| 根级 | `stage_seam_contract.schema.json`、`sanguo_demo.schema.json`、`sandbox_cosmology_test.schema.json`、`governance_event_log.schema.json`、`governance_selftest.schema.json` | **无交集** |
| `subagent/` | `subagent_tree / state / spec / signal / cluster_actions` | ⚠ **`subagent_signal.schema.json` 与本次 `signal/v1` 同名不同义** → 子目录落位可消歧 |
| `ide_panel/` | `types / ipc / host_protocol / frames` | **无字段/版本耦合**（见 §四） |
| `blackbox/` | `snapshot / probes / probes.registry / ipc / frames` | **无交集**（`blackbox/snapshot` 是黑盒观测面，非锚点快照） |
| `kernel/` | `kernel_sidecar.schema.json` | **无交集** |

- **同名文件冲突**：`anchor*.json` / `inconsistency*.json` / `signal*.json` 在 `public/schema/**` 下**均不存在**（已 glob 核对）。
- **命名空间冲突**：唯一风险是根级裸名 `signal.schema.json` 与 `subagent/subagent_signal.schema.json` 的**人类可读混淆**（机器不受影响，`$id` 不同）。
- **结论**：**新增 6 文件，零覆盖**；无 MAJOR 级兼容问题。

---

## 二、路径决策（须人类/Geass 确认；本包两案并存）

| 方案 | 路径 | 优点 | 缺点 |
|---|---|---|---|
| **A（推荐）家族子目录** | `public/schema/anchor/{anchor,anchor_evidence,anchor_scope,inconsistency,signal,anchor_adapter.interface}.json` | 与 `subagent/ ide_panel/ blackbox/ kernel/` 一致；消 `signal` 歧义；家族演进（后续加 `draft`/`migration` 契约）不污染根 | 与 `tasks.md §二` 原文的**扁平写法不一致**，需在四锚登记路径裁决 |
| **B（备选）扁平** | `public/schema/{anchor,anchor_evidence,anchor_scope,inconsistency,signal,anchor_adapter.interface}.json` | 与 `tasks.md §二` 逐字一致 | 根级出现泛名 `signal.json`；与既有家族惯例不一致 |

- **建议**：取 **A**，并在 `tasks.md §二` 追加一行路径裁决（"落位改为家族子目录，理由：与既有 4 家族一致 + `signal` 消歧"）。**若人类选 B，本包内容零改动，只改落位路径。**
- `anchor_adapter.interface.json` 的 `.interface.json` 后缀是 **新约定**（现有 `public/schema/**` 无 `.interface.*`）。理由：它是适配器**声明接口**而非实例数据 schema；若统一改名 `.schema.json` 亦可（内容不变），须一并裁定。

---

## 三、与 `host_protocol.schema.json` 的关系

| 维度 | `ide_panel/host_protocol` | `anchor/*` |
|---|---|---|
| 版本 | 1.1.0（冻结，s0601 MINOR 补口过） | 1.0.0（首发） |
| 用途 | watcher 主↔子进程 MessagePort 信封 `{version,type,id,payload}` | 文档级 anchor 块 + 校验器 + 信号 API |
| 耦合 | **无**：不 `$ref`、不共享字段、不共同版本号 | 同 |

- **硬约束**：CH-HSG-2 **不得修改** `host_protocol`；两族之间**不得**出现 `$ref`。
- 未来若 UI 快照需要锚点 id，**以字符串 id 链接**（`cluster_key` / claim id），不 import 对方 schema。

---

## 四、跨文件 `$ref` 策略（本批刻意不引入）

- `anchor.schema.json` 内的 `evidence` 定义**保持内联**（与 H-01 draft 一致），`anchor_evidence.schema.json` 是**独立契约**而非被 `$ref` 引用。
- 理由：① 保证 anchor.schema 自包含、H-01 等价性可机判；② 避免两契约版本漂移（改 evidence 强制改 anchor）；③ `additionalProperties:false` 下跨文件 `$ref` 会放大校验器差异。
- 代价：evidence 定义存在两份文本。**漂移防护**：`validate_submission.py` 可加一条「两处 evidence 定义深比较」——本批已由 fixture 双跑覆盖（`anchor` 的 invalid evidence 与 `anchor_evidence` 的 invalid 使用同形数据）；建议落入 CH 后补显式断言（见 `ACCEPTANCE.md` A-7）。

---

## 五、与既有观察面快照的边界

- `hsg-ui-snapshot/v1`（模块13 `ui/snapshots/live_snapshot.json`）与 `h14-practice-snapshot/v1`（H-14e）是**内部生产者形状**，**本批不提升**为公共契约。
- 若未来要提升，须另立 CH（含 `source` 枚举扩展、`counts`/`views` 稳定化、`archive` 去留），**不得**借 CH-HSG-2 夹带。

---

## 六、兼容性与回滚影响

- 6 文件均为**新增**，无既有消费者 → 无需迁移、无破坏性。
- 唯一「行为性」影响：H-01 draft 与公共契约**内容等价**，若下游把 `SCHEMA_REL` 指向公共路径，校验结果不变（已由等价性测试证明）。
- 回滚 = 删除 6 文件 + 撤销 CHANGELOG 条目；无数据迁移、无账本影响。

---

## 附：落位决定（2026-11-02，治理提交后登记，不改已提交内容）

- 治理提交：`ch-hsg2-anchor-v1-20261102`（`awaiting_human`）。
- 落位路径：**`public/schema/anchor/` 家族子目录**（与 `subagent/`、`ide_panel/`、`blackbox/`、`kernel/` 一致；消 `signal` 与 `subagent_signal` 的歧义）。
- 文件后缀：**保留 `anchor_adapter.interface.json`**（`.interface.json` 为「适配器声明接口」的新约定；现有 `public/schema/**` 无 `.interface.*` 先例，故在此显式登记为约定，而非沿用既有惯例）。
- 已提交的 6 个 schema 文件**内容不变**（本附注只登记落位口径；CHANGELOG 条目中的 `<PATH>` 落位时替换为 `schema/anchor`）。
