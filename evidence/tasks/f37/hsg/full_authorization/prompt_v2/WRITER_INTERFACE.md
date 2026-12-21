# D2 pending → Homura 正式化写者接口（WRITER_INTERFACE）

> **性质**：接口 / 回执 / 事务边界**设计**，不含实现代码。本文件不新增通道、不改 ACL、不改 schema、不写 `.anchors`、不调用 Homura。属 G-WRITER 设计输入。
>
> **日期**：2026-11-19
> **依据**：`01` §6/§7.2；`04` §6.3/§7；f37-anchor-discovery §13.1/§13.2.4/§13.8（Q4/Q5）；`u0_anchor_d2.py:506-625`；f37 spec §6.4。
> **现状（事实）**：D2 `PendingStore` append-only、`closure_relevant=null`、**明确不写 `.anchors`、不正式化**；未发现 pending→Homura 的调度器或回执；Prokaryon ACL 仅覆盖 `.anchors/**`、`.eureka/.anchors/**`，Homura **无 Markdown 写权**（K13）。

## 1. 设计目标与不做什么

- 目标：把「D2 候选」安全交给「唯一正式化者 Homura」，写入文档 `anchor-header` 并**同事务**留痕，失败可回滚、重放幂等。
- **不做**：不让发现层直写 `.anchors`/header；不让 D2 正式化；不把 pending 当闭合依据；不自动推断 relations；不改 `public/**`。

## 2. 方案对比（G-WRITER）

| 方案 | 内容 | 优点 | 风险 | 建议 |
|---|---|---|---|---|
| A 专用授权写者工具 | 新增 Homura 专用写者端点/工具，精确校验路径 + preimage + validator 后原子提交 | 权限最小、可审计、事务可控、错误可行动 | 需新增受审通道与 ACL 条目 | **优先** |
| B ACL 精确扩列 | 给 Homura 增加精确 Markdown 路径写权（staging/publication） | 改动小 | 粒度过粗、难做 preimage/事务/回执 | 备选 |

> 两方案都必须满足：D2 只入 pending；Homura 唯一正式化；写入前 preimage 校验；写后 validator；U1 同事务。

## 3. 接口形态

### 3.1 输入（请求信封）

| 字段 | 必填 | 说明 |
|---|---|---|
| `submission_id` / `request_id` | 是 | 事务/审计标识（不等于 agent 身份） |
| `candidate_id` + `idempotency_key` | 是 | 来自 D2 `PendingCandidate`；键不含 `path`（rename 不变） |
| `anchor_id` | 是 | claim 身份（与 path 解耦） |
| `path` | 是 | 目标文档（staging 或已批准发布路径） |
| `scope` | 是 | 须已在 `core/scopes.yaml` 注册 |
| `body` / `header_block` | 是 | 正文 + 顶部唯一 `anchor-header` 块（14 字段） |
| `body_hash` | 是 | 剔除块后实算（`sha256:<hex>`） |
| `generation` + `supersedes` | 是 | 首代 `null`；修正=新代 + 旧 claim id；**禁止 self** |
| `authority` | 是 | `{kind,actor,decided_at}`；闭合类须 `human`/`gn004` |
| `relations[]`（可选） | 否 | **仅原样接收上游提案**；逐条 `{type,target,target_generation?,unresolved?}` |
| `expected_preimage_hash` | 是 | 目标文档写入前字节 SHA-256（防并发覆盖） |
| `mode` | 是 | `staging`（批内）或 `publish`（已批准发布） |
| `approver` / `approval_ref` | 发布必填 | 人类/治理批准引用（按批 seat） |

### 3.2 输出（回执）

| 字段 | 说明 |
|---|---|
| `status` | `accepted` / `rejected` / `quarantined` / `replay` |
| `written_path` / `new_sha256` / `new_body_hash` | 实际落盘与重算值 |
| `validator` | `{verdict, rule, pointer, severity}`（`block` 即不提交） |
| `u1_event_id` | 同事务事实事件 id（可三方对账） |
| `claim_digest` / `content_oid` | 供索引/投影消费（不代替 header） |
| `rollback_token` | 回滚到 preimage 的凭据 |
| `reason` + `next_action` | 拒绝/隔离时必须可行动（带修复方向） |

## 4. 幂等与重放

- 幂等键：`sha256(candidate_id | idempotency_key | anchor_id | target_path | generation | expected_preimage_hash)`。
- 同一键重放 → 返回首次回执（`status=replay`），**不得二次写入**；`rename` 不改 `idempotency_key`，不得产生第二份正式化。
- 冲突（同 `anchor_id+generation` 已存在不同内容）→ `rejected(EUREKA_GENERATION_CONFLICT)`，需新代 + supersedes。

## 5. 事务边界

```text
[校验] preimage 匹配 + scope 注册 + 14 字段 + relations 合法 + authority 足够
   ↓
[准备] 写入临时文件（staging 或同目录 tmp）
   ↓
[机械校验] anchor_validate → block? 拒绝并清理 tmp（不提交）
   ↓
[同事务提交] 原子替换目标 + 追加 U1 事实事件（anchor.formalized）
   ↓ 成功 → 回执 accepted（含 new_sha256 + u1_event_id + rollback_token）
   ↓ 任一失败 → 回滚/隔离，回执 rejected/quarantined，不进入活跃集
```

- 写锚点与证据事件**同事务**；失败即拒绝，不得 `log-and-continue`（spec §6.4 规则 8）。
- `block` 级 validator 错误 → 回滚/隔离；`warn`（`legacy_carrier`）→ 显式标注，不得静默当 OK。

## 6. U1 事件（append-only）

| 事件 | 时机 | 关键字段 |
|---|---|---|
| `anchor.formalize.requested` | 请求入队 | request_id, candidate_id, anchor_id, path, requested_at |
| `anchor.formalize.approved` | 批准 | request_id, approver, approval_ref |
| `anchor.formalized` | 写入成功（同事务） | request_id, new_sha256, body_hash, u1_event_id, claim_digest |
| `anchor.formalize.rejected` | 拒绝 | request_id, reason, validator{rule,pointer} |
| `anchor.formalize.rolled_back` | 回滚 | request_id, rollback_token, restored_sha256 |

- U1 只存事实事件与审计引用；**不存 relations、不存人类叙事、不进 push**。

## 7. 何时允许写 header（前置条件全满足）

1. 候选来自 D2 pending 或作者显式提案，且**有 owner/上游可追溯依据**。
2. `scope` 已注册；14 字段齐全；`body_hash` 重算一致。
3. `authority` 满足 L-04（闭合类 `human`/`gn004`）；`system_auto` 永不确认闭合。
4. `expected_preimage_hash` 与当前目标一致（防并发覆盖 / rename 误写）。
5. relations 全部来自显式提案；`unresolved` 仅用于目标暂缺，不得猜测 target。
6. `anchor_validate` 无 `block` 级错误。
7. 处于已批准批次窗口；**prompt 运行时 hash 已验证生效**（迁移停点前禁止写入）。

不满足任一 → `escalate` / `rejected`，**不得自行降级或部分写入**。

## 8. 明确禁止：不能自动推断 relations

- `target` 必须是上游给出的稳定 **claim id**；写者**不得**按文档路径、subject id、标题、时间顺序或相似度推断 target 或关系类型。
- 无 target 依据 → 该条不写；若提案方声明目标暂缺 → `unresolved=true` 原样记录，不替换。
- 不写派生边（`part_of / at_time / owned_by / cluster membership / shares_source`）；派生边由投影生成。
- `supersedes` 只来自明确的世代修正语义；不得从 `generation` 差值或文件名猜前代。
- 任何自动补全 relations 的行为视为契约缺陷，回执 `rejected(EUREKA_RELATION_INFERRED)`。

## 9. 失败模式与错误码（可行动）

| 错误码 | 触发 | 下一步 |
|---|---|---|
| `EUREKA_WRITER_UNAUTHORIZED` | 调用方非 Homura / 路径未授权 | 改经授权写者接口或申请 ACL |
| `EUREKA_PREIMAGE_DRIFT` | `expected_preimage_hash` 不符 | 重新读取目标、重算、重新提案 |
| `EUREKA_BODY_HASH_MISMATCH` | body_hash 与实算不符 | 按规则重算 body_hash（剔除块） |
| `EUREKA_VALIDATOR_BLOCK` | `anchor_validate` block 级 | 按 `rule+pointer` 修正后重提 |
| `EUREKA_SCOPE_UNREGISTERED` | scope 未注册 | 注册或迁移到合法 scope |
| `EUREKA_AUTHORITY_INSUFFICIENT` | 闭合类 authority 不足 | 走人类/GN-004 裁决 |
| `EUREKA_RELATION_INFERRED` | 检测到推断关系 | 改为显式提案或删除该条 |
| `EUREKA_GENERATION_CONFLICT` | 同身份同代冲突 | 新 generation + supersedes |

## 10. 最大风险（本接口的诚实边界）

- **最大实现缺口**：pending→Homura 的**调度与回执**、以及 **header 写入 + U1 事实事件的事务闭环**当前**均不存在**（`01` §6 末；`04` K13/M9）。不能用现有「观察治理提交并 push」替代——`hsg_signal.pushed` 是信号事件，不是锚点写入事实。
- **次风险**：Homura 当前无 Markdown 写权；方案 A 需新增受审写者通道与 ACL，方案 B 粒度过粗，均需人类授权后才能落地。
- **再次风险**：若在 v2 schema 未落地前先写 `relations`，会被现有 `additionalProperties:false` 拒绝或漂移；本接口只能在 v2 契约批准后启用 relations 提交。
- 本文件为设计输入，**未实现、未测试、未闭合**。
