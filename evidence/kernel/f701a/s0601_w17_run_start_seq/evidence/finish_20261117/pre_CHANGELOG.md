# `schema/terminal/` 族内 CHANGELOG（**1.1.0，已落盘（2026-11-17）**）

> 本文件为族内权威 CHANGELOG，已于 2026-11-16 经 s0601 item 10 落盘至 `public/schema/terminal/CHANGELOG.md`（人类 V2 批准）；回滚步骤见 `test_reports/f701a/tx/V2_LANDING_PACKAGE/MANIFEST.json` 的 `rollback` 段。
> 追加式：不删除历史条目。

## 2026-11-17 —— F701-a V2 read model 增加可选 `run_start_seq`（1.0.0 → 1.1.0 MINOR；s0601；**人类 W17 I-1=1C 批准**）

> 授权链：人类 W17 裁决 **I-1=1C `run_start_seq`**；I-0 描述校正并入本包。执行 = **Geass**（唯一 public 写者）。材料包 = `test_reports/f701a/s0601_w17_run_start_seq/`。
> 性质：**optional additive**；旧 1.0.0 载荷（含缺失字段）仍合法；`additionalProperties:false` 不变。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/terminal/terminal_view.schema.json` | 1.0.0 → **1.1.0（MINOR）** | `$id` 1.1.0；`description` 校正为“1.0.0 已落盘（2026-11-16）”；`properties` 新增 optional `run_start_seq`（`integer\|null`，`minimum 0`） | 1C：为 V2 confirmed fact 提供与 `terminal_view.seq` 同域全序的 run 起点，消除跨时钟/重叠 run 归属缺陷 | 读模型消费者（INT 模块12/cherry hook）；缺失字段零破坏；`run_start_seq=null` 必须落 unknown，不得当 0 |
| `schema/terminal/session_state_view.schema.json` | 1.0.0 → **1.1.0（MINOR）** | `$id` 1.1.0；`description` 校正；`properties` 新增 optional `run_start_seq`；`definitions.terminal_view.$ref` → `urn:eureka:terminal:terminal-view:1.1.0` | 同上；`/state` 顶层向消费侧提供当前 run 起点 | 生产端（桥/核适配）需填充；旧 1.0.0 载荷仍合法；缺失 = null/unknown |

**语义**：`run_start_seq` = 当前 run 开始时该 session 的事件 seq（与 `terminal_view.seq` 同一全序域）；`null` = 无 prompt 历史/当前 run 起点不可判定，**不得当 0**。消费侧：`F.seq < R.run_start_seq` → stale；`>=` 且无更新 run 正证据 → active；`R=null` → unknown。

**契约测试**：`validate_run_start_seq.py` 红先证（patch 前 valid-with-field 被拒）→ 绿（0/5/null 合法；-1/“5”/1.5 拒；缺失仍合法；`$ref` 1.1.0 可解析）；JSON parse + Draft-07 meta；旧 1.0.0 样例通过。

**回滚**：按 `pre_snapshot.json` 恢复两份 schema 与两份 CHANGELOG；撤销本条；不删历史条目。

## 2026-11-16 —— 1.0.0 首发（含 E-9 修正；经 s0601，**人类 V2 批准**）

> 授权链：人类 V2 裁决（`Q1=A` + `D1..D7` + `Q3=B`）→ E-9 修正（`-02`，`submission_id=f701a-v2-terminal-20261115-02`，`content_hash 75469517…06c26`）→ 落盘由 **Geass** 执行。
> 材料包：`test_reports/f701a/tx/V2_LANDING_PACKAGE/`（MANIFEST / S0601 清单 / 落盘步骤 / 验证命令）。

### 1.0.0（新增契约族）

| 文件 | 版本 | 说明 |
|---|---|---|
| `termination_request.schema.json` | 1.0.0 | 终止命令；scope(node/subtree/set) 互斥、cascade 四字段必填；`set.ids ≤ 256`（D1）；`deadline_ms ≤ 600000`（D3）；`on_missing` 仅 `fail_closed`（D2，`best_effort` 保留为 `x-reserved-values`） |
| `terminal_transaction.schema.json` | 1.0.0 | 五态控制记录；全字段 required + 可空显式 null（D5）；`scope_snapshot` oneOf；`fast_path ⇒ confirmed ∧ pending_at`；cause 按状态收窄 |
| `terminal_event.schema.json` | 1.0.0 | `session.terminal` 真相；`payload.propertyNames` 禁保留名（任意深度）；**E-9**：`causation_id`/`correlation_id` 允许 `null`（required 保留、空串仍拒） |
| `terminal_view.schema.json` | 1.0.0 | 读模型；`scope.targets[]` required + `uniqueItems`（D6）；`confirmed ⇔ status=confirmed ∧ integrity=verified`；compat 不得 confirmed |
| `session_state_view.schema.json` | 1.0.0 | `/state`；`terminal` 以 `$ref` 指向 `urn:eureka:terminal:terminal-view:1.0.0`（单一源）；`state=terminal ⇒ confirmed` |
| `terminal_error.schema.json` | 1.0.0 | 错误/受理信封；20 码（D7 不新增成功码）；`TX_ACCEPTED ⇒ state=accepted ∧ terminal_ref=null`；retryable 与目录绑定 |
| `terminal_error_codes.schema.json` + `terminal_error_codes.json` | 1.0.0 | 错误码目录（20 条，data contract） |
| `validate_contract.py` | 1.0.0 | **规范性语义校验器**（schema + 四时间顺序 + 计数/集合不变量）；**G-5**：支持扁平布局（`--schema-dir` > `EUREKA_TERMINAL_SCHEMA_DIR` > 同目录 > `./schema`） |

### 语义要点

- 四时间：`accepted_at ≤ terminal_at ≤ committed_at ≤ confirmed_at`。
- `scope.targets[]` 为逐目标状态源；四计数为派生投影（一致性由 `validate_contract.py` 强制）。
- C-1（Q3=B）：`idle_confirm` 永不构成 native confirmed 依据。

### 测试 / 证据

- 契约套件：RED 17/17 + GREEN 22/22；合法示例 11；非法 fixture 33（全拒）。
- 证据：`test_reports/f701a/tx/contract/evidence/TX1-E9-01/**`、`TX1-E9-02/**`；落盘前校验：`test_reports/f701a/tx/v2_landing_precheck_20261116/REPORT.md`；G-5 修复后复跑见 `test_reports/f701a/tx/V2_LANDING_PACKAGE/G5_RECHECK.json`。

### 回滚（族内）

删除本目录 10 个文件（7 schema + `terminal_error_codes.json` + `validate_contract.py` + 本 CHANGELOG）+ 由根 CHANGELOG 撤销对应条目；`event` 真相面与既有 `schema/subagent/**` 不受影响（未改）。

---

## 2026-11-16 后置校正（doc-only，无 schema 语义变更）

- 校正项：头部状态由「草案，未落盘」改为「1.0.0，已落盘」；头部落位说明由「当前 `public/` 零写入」改为落盘事实（S0601 item 10，2026-11-16 落盘；回滚见 `test_reports/f701a/tx/V2_LANDING_PACKAGE/MANIFEST.json`）。
- 性质：**仅文档措辞校正**。`*.schema.json` / `terminal_error_codes.json` / `validate_contract.py` / `public/interface_stub/U0_kernel_adapter.pyi` / `public/schema/CHANGELOG.md` 均未改动；契约语义与版本不变（族版本仍 **1.0.0**，不推 MINOR/PATCH 以外的语义变更）。
- 证据：`test_reports/f701a/tx/v2_residual_20261116/{PRE_POST.json,REPORT.md}`、`test_reports/f701a/tx/V2_LANDING_PACKAGE/POST_LANDING_CORRECTION.json`。
- 已知偏差：本文件 sha256 因此与 `V2_LANDING_PACKAGE/MANIFEST.json` 记录值（`6bd732872f72752803db7406f2dfda1fbf27b283768c752c2ac6b1caf33f757f`）不再一致 ⇒ `verify_package.py --landed` 的 `landed:public/schema/terminal/CHANGELOG.md` 一行预期 FAIL，其余 11 行不受影响（判绿口径见 `POST_LANDING_CORRECTION.json`）。
