# f28 I4 · 与既有 `public/schema/**` 的边界对照

> 只读盘点（`public/**` 未改动）。目标：让 Geass / 人类在写入前看清「新增 / 冲突 / 耦合 / 命名风险 / 单一真相源」。

---

## 一、命名空间与同名冲突

现有 `public/schema/` 家族（只读）：

| 家族 | 文件 | 与本次关系 |
|---|---|---|
| 根级 | `stage_seam_contract`、`sanguo_demo`、`sandbox_cosmology_test`、`governance_selftest` | 无交集 |
| `blackbox/` | `snapshot / probes / probes.registry / ipc / frames` | 无交集 |
| `ide_panel/` | `types / ipc / host_protocol / frames` | 无交集 |
| `subagent/` | `tree / state / spec / signal / cluster_actions` | 无交集（`signal` 是子代理信号，不是能力语义） |
| `kernel/` | `kernel_sidecar` | 无交集 |
| `anchor/` | `anchor / evidence / scope / inconsistency / signal / adapter` | 无交集 |
| `governance_event_log/` | `governance_event_log` | 无交集 |

- **同名文件**：`capability_semantics.schema.json` 在 `public/schema/**` 下**不存在**（已 glob 核对）。
- **同名家族**：`capability/` 目录**不存在**。
- **结论**：**新增 1 文件，零覆盖**；无 MAJOR 级兼容问题。

---

## 二、路径 / `$id` 决策（须人类确认）

| 方案 | 路径 | `$id` | 优点 | 缺点 |
|---|---|---|---|---|
| **A（推荐）家族子目录** | `public/schema/capability/capability_semantics.schema.json` | `urn:eureka:capability-semantics:1.0.0` | 与 `blackbox/ ide_panel/ subagent/ kernel/ anchor/` 一致；为后续 `capability_routes` / `capability_keys` 等留家族位；URN 与文件名解耦 | 新增一个顶层目录 |
| **B（备选）扁平** | `public/schema/capability_semantics.schema.json` | `capability_semantics.schema.json` | 文件少、路径短 | 根级泛名增长；与既有家族惯例不一致 |

- 内容**完全相同**；A/B 只差落位与 `$id`。
- 本包 `schema/capability_semantics.schema.json` 使用 A 的 URN；若人类选 B，只需改 `$id` 一行，其余零改动。
- **后缀**：`.schema.json` 沿用既有惯例；本契约是**实例数据 schema**，不是 `.interface.json`。

---

## 三、单一真相源的论证（防“第二套契约”误读）

| 层 | 权威内容 | 载体 | 变更路径 |
|---|---|---|---|
| **值权威** | 12 项 `eureka_semantic` / `idempotency` / `requiresTarget`；`SEMANTIC_VERSION`；`KEY_SOURCE` | `modules/模块3_控制面闸门/capability_semantics.py` + `capability_keys.py` | 模块3 内部；`semanticVersion` 升版 |
| **结构权威** | 投影的字段/类型/约束（root + item；12 项规模；`additionalProperties:false`） | `public/schema/capability/capability_semantics.schema.json` | s0601 |
| **派生投影** | 上述两者的 JSON 快照 | `modules/模块3_控制面闸门/data/capability_semantics.projection.json` | 生产者重生成 + `--check` 漂移门禁 |

**不构成双源的理由**：

1. schema **不复制** 12 个 `capability` id（只用 pattern + `minItems/maxItems=12`），也**不复制**语义文本；值仍只有模块3 一份。
2. module0 **不复制**能力清单；它只按 schema 校验 + 透传。集合等值由**契约测试**对 `capability_keys.CAPABILITIES` 机判，而不是在 module0 写死。
3. 派生投影是**生成物**，不是手写第二源；`check_projection()` / `snapshot_fresh` 保证它与模块3 当前值一致。
4. `semanticVersion` 与 `schemaVersion` **两轴分离**：内容演进不迫使契约结构变更，结构演进不冒充内容变更。

**残余（诚实登记）**：若有人绕过生产者手改 artifact，`--check` 会红；若运行期不跑 `--check`，桥会服务旧投影直到下次生成。缓解见 `ADAPTER.md §八`。

---

## 四、跨文件 `$ref` 策略

- **不引入**跨文件 `$ref`；schema 自包含（`definitions/CapabilitySemantic` 内联）。
- 理由：① 契约可独立校验/回滚；② 避免两契约版本漂移；③ `additionalProperties:false` 下跨文件 `$ref` 放大校验器差异。
- 未来若拆出 `capability_keys.schema.json`（键格式契约），用**字符串 id / 独立版本**链接，不 `$ref` 本文件。

---

## 五、与 I4 其余跨模块 import 的边界

本契约**只**覆盖 `模块0 → 模块3.capability_semantics`（能力语义投影）。明确**不在本品范围**：

| 残余 | 位置 | 为什么不纳入 |
|---|---|---|
| `u0_capability_ledger → capability_keys`（键派生函数） | `u0_capability_ledger.py:92` | 这是**函数/算法**契约（输入→键），不是数据投影；需要 `interface_stub` 或算法契约，属另一类 s0601 |
| `u0_governance_consumer → a3_declaration / u3_control_plane_gate / submission_store / madoka_orchestrator` | `u0_governance_consumer.py` 多处 | 治理编排接线，范围远大于能力语义；需单独架构裁决 |
| `u0_http_bridge → u7_mode_runtime` | `u0_http_bridge.py:3407` | 档位运行时；与 f28 能力语义无关 |
| `test_* → 模块3` | 测试文件 | 测试侧直接 import 不构成生产模块间依赖；不在 I4 生产路径 |

> 若人类裁「I4 要一次清完所有模块0→模块3 import」，本包需扩为多契约工程（数据 + 接口 + 算法），不建议塞进同一 s0601。见 `SUBMISSION.md §六` 待裁点 4。

---

## 六、兼容性与回滚影响

- 公共契约**新增**，无既有消费者 → 无迁移、无破坏性。
- 端点载荷**新增** `schemaVersion`（additive）；旧消费者忽略未知字段仍兼容。
- 唯一“行为性”影响：模块0 的投影来源从“直接读模块3 内存表”变为“读派生 artifact + public schema 校验”。校验失败时 fail-closed（桥拒绝启动），与 C2 现有行为同向。
- 回滚 = 删除 1 个 public schema + 生产者/artifact/消费者 + 恢复桥 import；详见 `ROLLBACK.md`。
- **不涉及**数据迁移、账本、核路由、cherry UI。

---

## 七、落位后建议登记（Geass / 主线程）

1. 在 `public/schema/CHANGELOG.md` 顶部写入 `CHANGELOG_ENTRY.md §一`。
2. 新建 `public/schema/capability/CHANGELOG.md`，写入 `CHANGELOG_ENTRY.md §二`。
3. 在 `tasks.md`（f28）追加一行落位裁决（A/B 路径、`$id`、能力集合是否钉 12）。
4. 在 f28 `checklist.md` 把 I4 的“能力语义路径”标为待实施批闭合，**不**顺手标“整体 I4 闭合”。
