# Eureka Prokaryon schema CHANGELOG

> **状态：PROPOSAL ONLY**（未获 V2 批准前不得作为下游编码依据）。
> **已取代（2026-11-25，F702-E1）**：本目录 `event_envelope.schema.json`（1.0.0 提案）已由 `public/schema/prokaryon/event_envelope.schema.json` **1.1.0** 取代；本目录 1.0.0 提案仅作历史留档，不得作为下游编码依据。
> **落位提案**：`public/schema/prokaryon/`（目录归属已定为 `prokaryon/`；写入须经 `governance_submit(submission_type=contract)` → Geass → 人类 V2 批准）。
> **权威实现依据**：`modules/模块i_EurekaProkaryon/`（`contracts/*.json` + `session/` + `event/` + `aep/`）。

## 1.0.0（首版，提案）

首版四条（对应 4 个 schema 文件）：

1. **`event_envelope.schema.json`（1.0.0）** — durable 事件信封 11 字段（`event_id` / `aggregate_id` / `seq` / `type` / `data` / `durable` / `causation_id` / `correlation_id` / `fencing_token` / `schema_version` / `appended_at_ms`）；`type` 枚举 7 个生产事件类型 + `part.text.delta`（legacy/synthetic）；按 type 的 `data` 条件约束（含 `session.terminal` 的 `error_code` / `error_details` MINOR 扩展）。
2. **`session_state.schema.json`（1.0.0）** — `GET /session/{id}/state` 帧：`state ∈ {idle,busy,terminal}`、`version`、`seq`、`fencing_token`、`terminal_reason`、`terminal_event_id`、`executor_shard_id`、`executor_pid`、`active_message_id`、`updated_at_ms`；含 terminal 不变量与 `creation_frame` / `list_row` 定义。
3. **`http_api.schema.json`（1.0.0）** — 8 个公共端点（E1–E8）的 method/path/request/response/status 目录 + 11 个 `EUREKA_*` 错误码闭集 + `/healthz` 必含 `counters.{events_appended_total,queue_depth,queue_depth_max,rejected_total,terminal_total}`、`pool.shards[]`、`instance.*`。
4. **`config_keys.schema.json`（1.0.0）** — AEP 模式 `adaptive|manual|fixed`、min/max/target、水位与冷却、执行面/模型/存储/写通道键 + 全部默认值 + `EUREKA_*` env 映射（`AEP_*` 历史别名并列登记）。

**未纳入 1.0.0（deferred）**：`public/interface_stub/U0_kernel_adapter.pyi` 的 interrupt/state 签名承载（G-6，条件项 `1.x → 2.0.0`，需单独 V2 裁决，不与本版 5 项捆绑）。

## 版本规则

- **语义版本**：`MAJOR.MINOR.PATCH`；schema 内 `version` 字段与文件名同级登记，`$id` 携带版本号（`urn:eureka:prokaryon:<name>:<version>`）。
- **MAJOR**：字段删除 / 类型变更 / 必填性反转 / `enum` 收缩 / `additionalProperties` 由 true 改 false。
- **MINOR**：新增可选字段 / 新增 enum 值 / 新增端点或响应字段（additive，向后兼容）。
- **PATCH**：描述修正 / 默认值调整 / 约束注释澄清（不改变可接受载荷集合）。
- **变更路径**：任何变更必须走 s0601（适配契约变更）→ `governance_submit(submission_type=contract)` → Geass 写入 → 人类 V2 批准；`public/` 零直写。
- **兼容窗口**（提案，需 V2 确认）：`id → event_id` 属 MAJOR，窗口 ≥ 1 个 MINOR，旧名在窗口内仍是可运行口径；配置文件名 / env 前缀 / 数据目录 / DB 文件名属 MAJOR，窗口 ≥ 1 个 MINOR（建议 2 个）；窗口关闭判据见 `compat/s0601_materials.md` §三。
- **单一真相源**：`public/schema/prokaryon/` 为权威；仓内 TS/Python 类型仅作编译期/运行期投影，须以契约测试锁定一致（样例双通过 + 非法载荷双拒绝）。
