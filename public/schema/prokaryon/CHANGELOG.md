# `schema/prokaryon/` 族内 CHANGELOG

> 本文件为 prokaryon 契约族内权威 CHANGELOG。依据 rules-3 §六：每条变更登记四要素 = 版本号 / 变更内容 / 变更原因 / 影响范围。
> 追加式：不删除历史条目。
> 语义版本：MAJOR（字段删除、类型变更、必填性反转）/ MINOR（新增可选字段、新增枚举值/事件类型、新增接口）/ PATCH（描述修正、默认值调整）。
> 冻结契约的任何修改必须走 s0601 正式流程；执行写者 = Geass（唯一 `public/**` 写者）。

---

## 2026-12-15 —— 补齐 `session.status` 与 `session_terminal_data.resumable`/`run_opener_seq`：`event_envelope` 1.3.0 → **1.4.0（MINOR）**（s0601/Geass）

> **状态：LANDED**。授权链：人类 2026-12-15 本会话直接授权（原话「直接批准，直接授权拉起Geass执行」；绑定本次单次使用，不泛化）；依据 = `test_reports/anyaforger_full_wiring/P0/contract_proposal.md` + `P0/drafts/event_envelope.1.4.0.delta.json`。执行 = **Geass** 单写 `public/**`。**拉起路径（如实登记）**：本批经人类显式授权直拉 Geass（非 `governance_submit` contract 型通道），仅本批、不泛化。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/prokaryon/event_envelope.schema.json` | 1.3.0 → **1.4.0（MINOR）** | `$id`/version/$comment/description 1.4.0；`type.enum` 追加 `session.status` + `allOf` 条件 `session.status` → `session_status_data`；新增 `definitions.session_status_data`（status busy\|idle\|running 只读别名 + liveness/suspend_kind 可选与 3 条不变量 + reason/lease_expired/phase/tools/message_id/phase_started_at_ms add-only，additionalProperties:true）；`session_terminal_data` 新增可选 `resumable`（boolean\|null）与 `run_opener_seq`（integer ≥0）；新增 `x-run-start-seq-mapping` 与 `x-quarantine-note`；不新增 `run_start_seq`/quarantine 信封字段 | 运行期 `session.status` 已 durable 落账但 1.3.0 enum 不含；`resumable`/`run_opener_seq` 实际发射但 schema 未列（字面漂移） | **MINOR（新增枚举值 + 新增可选属性）→ 旧 1.3.0 载荷仍合法**；既有 required 不变；消费者需识别 `session.status` 与新增终态字段。改前 sha256 `dc2990eb8bf5f90ff2d1b861c6614c5099923e227eeb3e70e489ff32ec11d0e0` → 改后 `0c923e5428bfa29a523e701a6ae0c16c9ef76203b1a3988103592b7b89b58d36` |

**决策依据与排除的替代方案**：按实际载荷读实结果补齐，**不发明事件信封字段**：① 实际事件载荷键名为 `run_opener_seq`（非 `run_start_seq`）；`run_start_seq` 属账本/读模型/核帧口径，以 `x-run-start-seq-mapping` 说明三处同源映射，不新增 `run_start_seq` 字段；② `rm_terminal_quarantine` 属读模型隔离表，另以 `public/schema/session/rm_terminal_quarantine_columns.schema.json` 1.0.0 承接，不往信封塞 quarantine 字段；③ `session.status.status` 沿用 `busy|idle`，`running` 仅只读别名。

**契约测试（本批 Geass 落盘自检，55/55 PASS）**：JSON parse + Draft-07 meta PASS；`session.status` busy/idle 合法信封 ACCEPT、busy+suspended+task ACCEPT；非法 status（bogus）/idle+liveness/suspended 缺 suspend_kind/active+suspend_kind 全 REJECT；`session.terminal` 带 `resumable`/`run_opener_seq` ACCEPT 且旧 1.3.0 载荷仍 ACCEPT；`resumable` 非布尔、`run_opener_seq<0` 全 REJECT；`type.enum` 含 `session.status`、`allOf` 条件与两个 x 说明在场。证据 = 本批落盘自检（未另落 `test_reports/`）。

**回滚**：恢复 `event_envelope` 1.3.0（移除 `session.status` 枚举/allOf/`session_status_data`、移除 `resumable`/`run_opener_seq`、移除 `x-run-start-seq-mapping`/`x-quarantine-note`，恢复 `$id`/version/description/$comment；改前 sha256 `dc2990eb…11d0e0`）+ 撤销本条与根 `public/schema/CHANGELOG.md` 对应条目；不删历史条目。改前本文件 sha256 = `4059fa88d554ceb0a8ca3dc03e3cc8957220453be7acc2c2c0124ae8cce1ae8c`。

## 2026-12-13 —— `session.terminal_data` 新增可选 `run_id`：`event_envelope` 1.2.0 → **1.3.0（MINOR）**（人类本会话裁决 V3/V4，Geass 落盘）

> **状态：LANDED**。授权链：人类 2026-12-13 本会话裁决「红队 6 漏洞全修；其中 V3/V4 走 s0601/Geass 契约」。执行 = **Geass** 单写 `public/**`。**拉起路径（如实登记）**：人类显式授权**续接直拉 Geass**（非 `governance_submit` contract 型通道），仅本批、不泛化。**本批 Geass 会话（task_id，逐字）= `ses_d94ec8f77ffeZSyck3gKnVCNve`**（同一会话续接；拉起方应以 `task` 工具返回值复核）。逐文件/回滚详见 [`schema/session/CHANGELOG.md`](../session/CHANGELOG.md) 的 V3/V4 条目。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/prokaryon/event_envelope.schema.json` | 1.2.0 → **1.3.0（MINOR）** | `$id`/version/$comment 1.3.0；`definitions.session_terminal_data` 新增可选 `run_id`（integer ≥0）；description 由 per-session 改为 per-`(session_id, run_id)`；新增 `x-run-id-compat`（新写者必须提供；legacy 缺失按 run=0）；既有字段/required 零变更。 | RT-V3/V4：终态需 run 维去重/旧 run 隔离；事件层承载 run_id。 | **MINOR（新增可选字段）→ 向后兼容**：旧 1.2.0 载荷（无 run_id）仍合法，按 run=0 解释；新写者必须提供；消费方需按 `(session_id, run_id)` 解释终态唯一性。 |

**契约测试**：JSON parse + Draft-07 meta PASS；GREEN = 带 `run_id` 的 `session.terminal` 信封 ACCEPT、legacy 无 `run_id` 信封 ACCEPT；RED = `run_id<0` / `run_id` 字符串 REJECT；`session_terminal_data.properties.run_id` 存在、`run_id` 不在 required（legacy 兼容）、`x-run-id-compat` 存在。证据 = 本批 Geass 落盘自检（总表 123/123，含 envelope 用例）。

**回滚**：恢复 `event_envelope` 1.2.0（移除 `run_id` 属性 / `x-run-id-compat`，恢复 description / `$comment` / version）；撤销本条与全局 CHANGELOG 对应条目；不删历史条目。

## 2026-12-07 —— W3 question 运行时 v2 控制事件入契约：`event_envelope` 1.1.0 → **1.2.0（MINOR）**（经 s0601，**人类直接授权 Geass**）

> **状态：LANDED**。授权链：人类 2026-12-07 原话「现在走 s0601；直接授权拉起 Geass 执行。」；登记档 = `.trae/documents/20261207_模块0_Geass直调_event_envelope_question.md`。执行 = **Geass** 单写 `public/**`。**拉起路径（如实登记）**：本批经人类显式授权**直拉 Geass**（非 `governance_submit` contract 型通道），仅本批、不泛化。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/prokaryon/event_envelope.schema.json` | 1.1.0 → **1.2.0（MINOR）** | `$id` → `urn:eureka:prokaryon:event_envelope:1.2.0`；`type.enum` 新增 `question.v2.asked` / `question.v2.replied` / `question.v2.rejected`；`allOf` 新增三条 `if type == question.v2.* then data $ref`；`definitions` 新增 `question_asked_data`（required `id`/`sessionID`/`questions`；`questions[].question` 必填、`header`/`options[{label,description?}]`/`multiple` 可选；`tool{callID,messageID?}` 可选）、`question_replied_data`（required `sessionID`/`requestID`/`answers`，`answers=array<array<string>>`）、`question_rejected_data`（required `sessionID`/`requestID`，`reason` 可选）；`tool_call_data.description` 移除旧工具白名单文案（f701 工具已移出生产工具面，改为通用工具调用事实）；顶部 `description` / `$comment` 登记 1.2.0 | W3 question 运行时（`session/question_runtime.py`）已实际发射 `question.v2.asked/replied/rejected` durable 事件，但公共 `event_envelope` 1.1.0 的 `type.enum` 不含它们 → 事件无法通过权威契约校验（契约滞后于运行时，字面漂移）；并将已退役的 f701 工具白名单文案清理为通用工具调用事实 | **MINOR（新增枚举值 + 新增 data 定义与 allOf 分支）→ 向后兼容**：旧 1.1.0 载荷（含既有 10 类事件）仍合法；新增事件类型需消费者（U0 桥事件映射 / 读模型投影 / cherry 主进程 SSE 处理器 / blackbox）识别，未识别方按未知类型降级（不得崩溃）。**数据契约字段与 `session/question_runtime.py` 发射逐字一致**（id=`que_` / sessionID=`ses_` / questions / tool{callID,messageID?} / answers=`list[list[str]]` / reason add-only） |

**语义**：`question.v2.asked` = EC-7 选择题发起（`{id, sessionID, questions, tool?}`）；`question.v2.replied` = 人类答复（`{sessionID, requestID, answers}`，answers 为按题序的标签二维数组）；`question.v2.rejected` = 拒绝/超时/取消（`{sessionID, requestID, reason?}`，reason 为 add-only 如 rejected/timeout/cancelled）。三者与既有 durable 信封 11 必填字段同构，仅是新增 `type` 取值与其 data 形状。

**契约测试（本批，Geass 落盘自检；红先证两跑制）**：JSON parse PASS + Draft-07 meta PASS（`Draft7Validator.check_schema`）；RED = 1.1.0 旧 schema 对 `question.v2.asked` 合法载荷 **REJECT**（判据非恒真）；GREEN = 1.2.0 对 asked/replied/rejected（含 reason 与无 reason）合法载荷 **ACCEPT**；非法例（asked 缺 `questions` / replied 缺 `answers` / 未知 type `question.v2.unknown`）全 **REJECT**；既有 `message.user` 仍 ACCEPT（未破坏）；`type.enum` 的 `question.v2.*` 与 `question_runtime.py` 实际发射集合逐一致；`tool_call_data.description` 不含 `f701_echo`。证据 + 复算命令 = `test_reports/geass_event_envelope_1_2_0/run-20261207T222840Z/`（`results.json` + `test_envelope.py`）。

**回滚**：按 `test_reports/geass_event_envelope_1_2_0/run-20261207T222840Z/pre/` 快照恢复 `event_envelope.schema.json`（改前 SHA-256 `E8E99B88…0F9EE2`）+ 撤销本族内条目与根 `public/schema/CHANGELOG.md` 对应条目；不删历史条目。

---

## 2026-11-26 —— F702-A6 SSE 传输层错误帧首发：`sse_error_frame` **1.0.0（NEW）**（人类裁决 B + 直接授权 Geass）

> 授权链：人类 2026-11-26 裁决 B（A6 新落地的 SSE `event: error` 帧纳入 public 契约）+ 直接授权（原话「批准，直接授权 Geass 写入」）；治理链上交 `f702-b-a6-sse-error-frame-contract-20261126-r2`（version 2，content_hash `d61c961f…`，状态 `awaiting_human`）。执行 = **Geass** 单写 `public/**`。**拉起路径（如实登记）**：本批经人类显式授权**直拉 Geass**，仅本批、不泛化。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/prokaryon/sse_error_frame.schema.json` | **1.0.0（新增，0.0.0 -> 1.0.0）** | Draft-07；`$id = urn:eureka:prokaryon:sse_error_frame:1.0.0`；6 字段全必填 `{type, code, message, session_id, details, retryable}`，`additionalProperties:false`；`type` 常量 `"error"`；`code` 闭集 enum = `errors.py ERROR_CODES`（13 项，不新增码）；`session_id` / `details` 允许 null；`x-frame-semantics`（200 后显式下发一帧随后正常关闭 / 易失不落库 / 无 seq / 不可重放 / 非 durable event_envelope）+ `x-code-source`（enum 选择理由与扩展规则）+ `x-implementation`（指向 `_sse_error_payload` / `_emit_sse_error_frame`） | A6 已落地 SSE `event: error` 帧（`m1–m5 机制 PASS`，live 子证 PASS）；虽为易失帧、当前唯一消费者为 cherry 主进程 SSE 读取路径，但它是跨进程可观察接口，需权威定义防漂移（`AGENTS.md §4.12` 单一真相源） | **新增目录内文件，零存量消费者、既有 `event_envelope` 1.1.0 逐字节未变**。消费者 = cherry 主进程 SSE 读取路径（现状）+ 未来直连桥的外部消费者；契约与实现字段名逐字一致、**不新增错误码**；不改 durable `event_envelope` |

**语义**：SSE 响应头已发 200（流已建立）之后、上游读面 / 执行异常终止之前，显式下发 `event: error` + `data: <本载荷>` **一帧**，随后正常关闭连接；不得把错误伪装成正常 durable 事件、不得在同一 200 流内再写第二个 HTTP 状态行。本帧为**易失帧**：不落库、无 seq、不可重放、不属于 durable `event_envelope`（与 `event_envelope` 1.1.0 语义正交）。`code` 恒为 `ERROR_CODES` 闭集成员（实现侧未知错误 fail-closed 归一为 `EUREKA_NOT_READY`）；`retryable = (code=="EUREKA_NOT_READY" or status==503)`。

**`code` 取值方式与理由**：选 **enum**（列出 `ERROR_CODES` 全 13 项），非 pattern。理由：闭集规模小（13），且实现硬约束 `code ∈ STATUS_BY_CODE`（非闭集码在 `ExecutionError.__init__` 抛 ValueError），enum 是与实现「逐字一致、零语义漂移」的最紧校验；pattern（`^EUREKA_[A-Z0-9_]+$`）会接受实现永不产出的漂移码。扩展规则 = 未来新增码时追加 enum 值 + 本 schema MINOR（向后兼容）；本次不新增码。

**契约测试（本批，Geass 落盘自检；红先证两跑制）**：JSON parse PASS + Draft-07 meta PASS（`Draft7Validator.check_schema`）；RED（非法载荷必拒）= 缺 `code` / `type!="error"` / 多未知字段 / `retryable` 非 bool / `code` 非闭集 全 **REJECT**；GREEN（实现真实产出 6 字段载荷）**ACCEPT**；6 字段 ↔ `_sse_error_payload` 逐字段比对无语义漂移。证据 + 复算命令 = `test_reports/f702/a/a6contract/run-20261126T084221Z/`。

**回滚**：删除 `public/schema/prokaryon/sse_error_frame.schema.json` + 撤销本族内条目与根 `public/schema/CHANGELOG.md` 对应条目；既有 `event_envelope` 1.1.0 无需还原（逐字节未变）；不删历史条目。

---

## 2026-11-25 —— F702-E1（G07）公共事件契约解钉：`event_envelope` 1.0.0 → **1.1.0（MINOR）**（s0601；人类 V2 批准 2026-11-24）

> 授权链：F702 `spec.md §2.1 V2` = **已裁/批准（2026-11-24）**「G07 公共事件契约 MINOR——允许流式 delta（started/delta/ended）+ 修契约字面漂移，MINOR 版本；E1 可落，实际落盘走 s0601 + Geass」；执行 = **Geass** 单写 `public/**`。
> 现状缺口（如实登记）：本族 1.0.0 基线此前只有 s0601 提案（`submission_id=f701-a0-compat-v2-001`，提案件 `modules/模块i_EurekaProkaryon/compat/proposed_schemas/prokaryon/event_envelope.schema.json`，sha256 `c2ebd741…5f4009`），**从未物理落盘**（`public/schema/prokaryon/` 目录不存在）。本批同批落盘 1.0.0 基线内容并叠加 1.1.0 MINOR，避免版本号悬空；其余同提案族文件（`session_state` / `http_api` / `config_keys`）不在 E1 范围，仍为提案，未落盘、不冒充。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/prokaryon/event_envelope.schema.json` | 1.0.0（基线，同批落盘）→ **1.1.0（MINOR）** | `$id` → `urn:eureka:prokaryon:event_envelope:1.1.0`；`type` 枚举新增 `part.text.started` / `part.text.ended`；`part.text.delta` 由「仅 runner=None 合成路径」升为**生产事件集成员**（保留旧 `{message_id, step, text}` 形态为 `anyOf` 第二支）；新增 `part_text_started_data` / `part_text_ended_data` 定义；新增 `x-lifecycle-invariants`（显式双形互斥 / delta 合并 / 幂等键 / terminal 末条）；`part.text` 单条最终态形态与信封 11 必填字段 / 类型 / 必填性**零变更** | V2 裁决：契约须允许流式 delta 生命周期（started/delta/ended），以解除「一条 `part.text`、无 delta」的钉死；同时消除「delta 仅合成、不属生产事件集」的字面漂移（`architecture_contract@1.json:53-55` 同源表述） | **MINOR = 新增枚举值 + 新增可选分支，向后兼容**：旧 1.0.0 载荷（含单条 `part.text`、legacy `part.text.delta`）仍合法；新增事件类型需消费者（桥 `u0_http_bridge` / 主进程 TYPE_MAPPERS / 读模型投影 / blackbox）同步识别，未识别方按未知类型降级（不得崩溃）。下游同步清单见变更档 |

**语义（显式双形）**：

- 形态 A（legacy/默认）：单条 `part.text`（`{message_id, part_id, type:"text", text}`）——最终态，不逐 token churn。
- 形态 B（1.1.0 生产可用）：`part.text.started` → `part.text.delta`（≥0 条，允许执行面按窗口合并后落账）→ `part.text.ended`；`ended.text` 为可选全文快照，`ended.chunks` 为可选增量计数。
- 同一 `(message_id, part_id)` 二选一，不得混用；`ended` 之后不得再追加该 part 的 delta；`session.terminal` 仍必须是该 run 最后一条（seq 最大）。
- `part.text.delta` 的旧合成形态 `{message_id, step, text}` 保持合法（`anyOf` 两支），不破坏 `runner=None` 生命周期测试。

**契约测试（本批，Geass 落盘自检；红先证两跑制）**：

- Draft-07 meta：PASS（`Draft7Validator.check_schema`）。
- RED（1.0.0 基线必须拒绝新能力）：`part.text.started` / `part.text.ended` / 流式形态 `part.text.delta{message_id,part_id,text}` 三例均 **REJECT**——证明本次 MINOR 非恒真、确为必要。
- GREEN（1.1.0 landed）：单条 `part.text`、`started`、流式 `delta`、legacy `delta{step}`、`ended`、`session.terminal`、`message.assistant` 全 PASS；非法例（`started` 缺 `part_id`、`delta` 缺 `text`、未知 type `part.text.chunk`、缺信封字段）全 REJECT。
- 证据与复算命令：`.trae/documents/20261125_模块0_F702E1契约delta解钉.md` §四。

**回滚**：删除 `public/schema/prokaryon/`（本批仅 `event_envelope.schema.json` + 本 CHANGELOG）+ 撤销根 `public/schema/CHANGELOG.md` 对应条目；模块侧契约/测试若已同步，按各自快照回滚（见变更档 §四 回滚方案）；不删历史条目。

---

## 2026-11-25 —— 1.0.0 基线说明（同批落盘，无独立历史条目）

- 1.0.0 内容 = A0-COMPAT s0601 提案（`f701-a0-compat-v2-001`）逐字段内容：11 字段 canonical 信封（`event_id` / `aggregate_id` / `seq` / `type` / `data` / `durable` / `causation_id` / `correlation_id` / `fencing_token` / `schema_version` / `appended_at_ms`）+ 按 type 的 data 条件约束 + `session.terminal` 的 `error_code`/`error_details` MINOR 扩展。
- 本族 1.0.0 **未曾在历史上物理落盘**；本批以「基线同批落盘 + 1.1.0 MINOR」方式落地，`$id` 直接指向 1.1.0。此登记用于审计可追溯，不构成对「1.0.0 曾经存在」的虚假声明。
