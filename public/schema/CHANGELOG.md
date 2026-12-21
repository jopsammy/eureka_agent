# 契约版本记录 CHANGELOG

> 契约版本化规则见 rules-3 §六：语义版本号（MAJOR.MINOR.PATCH），变更须在 `public/schema/CHANGELOG.md` 或各契约文件头部 `@version` 标注。冻结后的契约变更必须走 s0601 正式流程（经 GN-004 审查与人类批准）。

## 2026-12-22 —— 资源边界声明 defaults 与 Python 实现 27 条对齐（`config_template/resource_boundary_declaration.schema` 1.1.0 → **1.2.0（MINOR）**；s0601/Geass）

> **状态：LANDED**。授权链：人类 2026-12-22 本会话显式授权（对齐选择题选定「声明层 A：同源+legacy 限定」，明确含 public schema 走 Geass/s0601 契约流程；绑定本次单次使用，不泛化）；依据 = `modules/模块3_控制面闸门/a3_declaration.py` `DEFAULT_DECLARATIONS`。执行 = **Geass** 单写 `public/**`。**拉起路径（如实登记）**：本批经人类本会话显式授权直拉 Geass（非 `governance_submit` contract 型通道），仅本批、不泛化。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `config_template/resource_boundary_declaration.schema.json` | 1.1.0 → **1.2.0（MINOR）** | `@version` 1.2.0；顶层 `description`、`defaults.description`、`defaults.declarations.description` 改为 27 条准确描述（移除「14 条一致」与已删旧条目）；`defaults.declarations.default` 由 14 条替换为与 `a3_declaration.py` `DEFAULT_DECLARATIONS` 逐条、逐字段、按顺序一致的 27 条（补 run 属主例外/红线与 delete 红线/属主例外、GN-004 `write sandbox/public/**` deny；移除已删的 GN-004 `write *` deny 与 `* run sandbox/**` deny）；`$id`/definitions/required/枚举零改动 | 契约文档性 defaults（14 条）与实现（27 条）长期漂移，恢复同源 | **MINOR（仅 defaults 值与描述变更，schema 校验结构不变）**：默认 Prokaryon 运行行为不变（实现本就用 `DEFAULT_DECLARATIONS`）；legacy/声明调用方以新 defaults 为准（新增 run 属主例外/delete 红线/GN-004 sandbox/public 写红线；移除两条宽 deny 使非红线路径不再默认 deny）。改前 sha256 `00de3f42…39cdbd` → 改后 `63f60f5b…cb4f0f` |

**决策依据与排除的替代方案**：① 版本取 MINOR 1.2.0 而非 MAJOR——结构/字段/必填性/枚举零变更，延续 1.1.0「defaults 与实现对齐记 MINOR」先例；② 不改 `$id`/definitions/required——避免无谓引用破坏；③ defaults 仍内联于单文件不改为 `$ref`/外置文件——最小改动、保持自包含。**影响面登记**：必须立即阻断 = 无；必须同步更新 = 依赖 schema defaults 的 legacy/声明加载调用方（如 `load_declarations`）按新 27 条语义判定；可延后复核 = 文档/注释。**契约校验**：JSON 可解析 + Draft-07 meta PASS；Python 只读解析比对 `defaults.declarations` 与 `a3_declaration.py` `DEFAULT_DECLARATIONS` 逐条相等（27==27，`equal=True`），27 条逐项 schema 校验 0 错误。**回滚**：按改前 sha256 恢复 schema 1.1.0 + 撤销本条；不删历史条目。

## 2026-12-15（续 3）—— 事件信封补齐 `session.status` + `session_terminal_data.resumable`/`run_opener_seq`（`schema/prokaryon/event_envelope` 1.3.0 → **1.4.0（MINOR）**；s0601/Geass）

> **状态：LANDED**。授权链：人类 2026-12-15 本会话直接授权（原话「直接批准，直接授权拉起Geass执行」；绑定本次单次使用，不泛化）；依据 = `test_reports/anyaforger_full_wiring/P0/contract_proposal.md` + `P0/drafts/event_envelope.1.4.0.delta.json`。执行 = **Geass** 单写 `public/**`。**拉起路径（如实登记）**：本批经人类显式授权直拉 Geass（非 `governance_submit` contract 型通道），仅本批、不泛化。逐文件内容/测试/回滚详见 [`schema/prokaryon/CHANGELOG.md`](prokaryon/CHANGELOG.md)。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/prokaryon/event_envelope.schema.json` | 1.3.0 → **1.4.0（MINOR）** | `$id`/version/$comment/description 1.4.0；`type.enum` 新增 `session.status` + `allOf` 条件指向 `definitions.session_status_data`（status busy/idle/running 只读别名 + liveness/suspend_kind 及不变量 + add-only 字段）；`session_terminal_data` 新增可选 `resumable`（boolean\|null）与 `run_opener_seq`（integer ≥0）；新增 `x-run-start-seq-mapping` / `x-quarantine-note`；不新增 `run_start_seq`/quarantine 信封字段 | 运行期 `session.status` 已 durable 落账但 1.3.0 enum 不含；`resumable`/`run_opener_seq` 实际发射但 schema 未列（字面漂移） | **MINOR（新增枚举值 + 新增可选属性）→ 旧 1.3.0 载荷仍合法**；消费者需识别 `session.status` 与新增终态字段。改前 sha256 `dc2990eb…11d0e0` → 改后 `0c923e54…b58d36` |

## 2026-12-15（续 2）—— 模块17 canonical 信封与 anyaforger 公开接口首发 + session 列契约漂移对齐（`schema/module17/state_envelope` **1.0.0 NEW**；`interface_stub/anyaforger_api.pyi` **1.0.0 NEW**；`schema/session/rm_session_columns` 1.1.0 → **1.2.0 MINOR**；`rm_terminal_columns` 1.0.0 → **2.0.0 MAJOR**；`rm_terminal_quarantine_columns` **1.0.0 NEW**；s0601/Geass）

> **状态：LANDED**。授权链：人类 2026-12-15 本会话直接授权（原话「直接批准，直接授权拉起Geass执行」；绑定本次单次使用，不泛化）；依据 = `test_reports/anyaforger_full_wiring/P0/contract_proposal.md` + `P0/drafts/`。执行 = **Geass** 单写 `public/**`。**拉起路径（如实登记）**：本批经人类显式授权直拉 Geass（非 `governance_submit` contract 型通道），仅本批、不泛化。逐文件内容/测试/回滚详见 [`schema/session/CHANGELOG.md`](session/CHANGELOG.md)。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/module17/state_envelope.schema.json` | **1.0.0 NEW** | Draft-07；`$id=urn:eureka:module17:state-envelope:1.0.0`；canonical 四轴 + terminal_resumable 三态 + transport_health + observer/coverage/progress/isolation/generation/last_action/reason_code/terminal/closed_cause/detail_ref；definitions state_delta/child_outcome；不变量 allOf | 模块17 从旁路桩接为生产 canonical 状态/策略层；公共契约单一真相（AGENTS §4.12） | 新增契约，零存量破坏；M1 实现按此 schema；K1a/K2/G1 消费；sha256 `e4e9125d…30da95` |
| `interface_stub/anyaforger_api.pyi` | **1.0.0 NEW** | 公开 `AnyAForgerProvider` 协议、`create_provider(config)` 工厂、canonical envelope/decision/exemption/threshold/transport 函数与类型 | 核/模块0 经公开契约 + provider 注入消费，禁止 import 私有实现 | 新增接口；下游按 stub 注入 provider；sha256 `21dcc3e8…334143` |
| `schema/session/rm_session_columns.schema.json` | 1.1.0 → **1.2.0（MINOR）** | `$id`/version/$comment/description 1.2.0；新增 optional `run_start_seq`（integer ≥0，不入 required）；`x-columns.new.run_start_seq`；新增 `x-run-start-seq` | 12-14 L1 契约漂移补齐（DDL 有列 schema 未列） | 旧 1.1.0 行载荷仍合法（省略按 0 解释）；迁移/写库必须写入；改前 `4431314d…577dde` → 改后 `a1571af5…e4a133` |
| `schema/session/rm_terminal_columns.schema.json` | 1.0.0 → **2.0.0（MAJOR）** | 按草案完整替换：对齐实际 7 列（删 required `resumable/error_code/fencing_token`；补 required `terminal_event_id/interrupt_id`）；新增 `x-columns`/`x-derived-not-persisted`/`x-drift-resolution`/`x-readmodel-quarantine` 等 | 契约与 projector.py DDL/INSERT 字面漂移（列不对齐） | **MAJOR（必填字段删除/新增）**：旧 1.0.0 伪列载荷被拒；读面/迁移按实际 7 列；改前 `4e05b2ad…89c104` → 改后 `d4eb3226…909826` |
| `schema/session/rm_terminal_quarantine_columns.schema.json` | **1.0.0 NEW** | Draft-07；6 列 `session_id/terminal_event_id/reason/run_id_raw/observed_at_ms/detail`，PK `(session_id, terminal_event_id)`；`x-primary-key` / `x-write-policy` | 补齐 12-14 L1 读模型隔离表列契约 | 新增契约，零存量破坏；sha256 `3fe9b8bd…235968` |

**决策依据与排除的替代方案**：① `rm_terminal_columns` 选择「改 schema 对齐实际 7 列」（2.0.0）而非补齐 DB 列——否决补列方案：`resumable/error_code/fencing_token` 事实源已在事件载荷 / `rm_session` / 信封，复制会形成第二真相与双写漂移，且无消费者需求；② `rm_session_columns.run_start_seq` 选择 optional 而非 required——否决立即 required：会破坏 1.1.0 行载荷兼容并需同批改 modules 夹具（列为下游 K1b）；③ `event_envelope` 不新增 `run_start_seq`/quarantine 字段（实际发射键名为 `run_opener_seq`；quarantine 属读模型表，另立列契约）；④ `session_lifecycle.schema.json` 保持 2.0.0 no-change（已支持 `terminal_resumable` 三态/null）。**影响面登记**：必须立即阻断 = 无（本批仅契约落盘）；必须同步更新 = ① `modules/模块0_核适配层/u0_http_bridge.py:4668` 与 `modules/模块i_EurekaProkaryon/session/activation.py:31` 的 `session_state_view` pin 1.3.0→1.4.0；② `u0_kernel_adapter.py` optional 白名单/校验增 `axes`；③ 既有版本断言/B04 xfail 测试（`test_state_idempotency_redteam.py`、`test_activation_handshake*.py`）升级；可延后复核 = 注释/文档、module17 新契约消费方（M1/K1a/K2/G1）。可延后复核项不得当既成事实。

## 2026-12-15（续）—— `/state` 读模型新增 optional canonical `axes` + `run_id` pattern 收紧（`schema/terminal/session_state_view` 1.3.0 → **1.4.0（MINOR）**；s0601/Geass）

> **状态：LANDED**。授权链：人类 2026-12-15 本会话直接授权（原话「直接批准，直接授权拉起Geass执行」；绑定本次单次使用，不泛化）；依据 = `test_reports/anyaforger_full_wiring/P0/contract_proposal.md` + `P0/drafts/session_state_view.1.4.0.delta.json`。执行 = **Geass** 单写 `public/**`。**拉起路径（如实登记）**：本批经人类显式授权直拉 Geass（非 `governance_submit` contract 型通道），仅本批、不泛化。逐文件内容/测试/回滚详见 [`schema/terminal/CHANGELOG.md`](terminal/CHANGELOG.md)。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/terminal/session_state_view.schema.json` | 1.3.0 → **1.4.0（MINOR）** | `$id` 1.4.0；`description` 登记 1.4.0；新增 optional `axes`（canonical 四轴 lifecycle/liveness/suspend_kind/transport + terminal_resumable 三态 + A 轴 transport_health + observer/coverage/progress/isolation/generation/last_action/reason_code/terminal `$ref` terminal-view 1.2.0；内嵌不变量 allOf）；`run_id.pattern` `^rs[0-9]+$` → `^rs[0-9]+$(?!\n)`（拒绝尾随换行，B04）；顶层 6 个 optional 轴键与 required 不变 | 模块17 全面接线需 canonical 结构化轴契约（与 session_lifecycle 2.0.0 / module17 state_envelope 1.0.0 一致）；B04 schema 侧残余（adapter 已 fullmatch，schema 仍放行） | **MINOR（新增 optional 字段）→ 旧 1.3.0/1.2.0 载荷仍合法**；`required`/`additionalProperties:false` 语义不变；pattern 收紧只拒绝非法尾随换行。消费侧：U0 pin/白名单/校验、桥 compat 映射、G1 契约测试同步（pin 清单见 `schema/terminal/CHANGELOG.md`）。改前 sha256 `0aae9ddf…7ed138` → 改后 `21447f41…c30e64` |

## 2026-12-15 —— `/state` 读模型增补 6 个 optional 状态轴键（`schema/terminal/session_state_view` 1.2.0 → **1.3.0（MINOR，add-only）**；人类本会话 chat 裁决批准）

> **状态：LANDED**。授权链：人类 2026-12-15 本会话明确批准（chat 裁决，绑定单次）「对 `public/schema/terminal/session_state_view.schema.json` 发起 s0601 MINOR 1.2.0 → 1.3.0，增补桥新增的 6 个 optional 状态轴键（仅 add-only，不破坏既有字段/校验）」；变更档 = `.trae/documents/20261215_模块8_委派运行条运行态与UX增强.md`（只读）。执行 = **Geass** 单写 `public/**`。**拉起路径（如实登记）**：本批经人类本会话显式授权直拉 Geass（非 `governance_submit` contract 型通道），仅本批、不泛化。逐文件内容/测试/回滚详见 [`schema/terminal/CHANGELOG.md`](terminal/CHANGELOG.md)。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/terminal/session_state_view.schema.json` | 1.2.0 → **1.3.0（MINOR）** | `$id` 1.3.0；`description` 登记；`properties` 新增 6 个 optional 键：`lifecycle`（string\|null，enum starting/running/completed/failed/interrupted）、`liveness`（string\|null，enum active/suspended/stalled）、`suspend_kind`（string\|null，enum task/question/io/phase）、`terminal_resumable`（boolean\|null）、`run_id`（string\|null，pattern `^rs[0-9]+$`）、`resumable`（boolean\|null） | 桥 `u0_kernel_adapter._tx_state_from_compat` 已透传这 6 个键，1.2.0 `additionalProperties:false` 拒绝；契约测试 `G-schema_projection_consistent` 报差集 6 键 | **MINOR（只增可选键）→ 旧 1.2.0 载荷仍合法**；`required`/原有校验语义不变；消费侧容忍新键 |

**版本语义**：1.2.0 → 1.3.0 **MINOR**（新增 optional 字段，无删除/类型变更/必填性反转）。**契约测试（红先证两跑制）**：RED = patch 前含 6 键的 compat `/state` view 被 schema 以 `Additional properties are not allowed` 拒绝（去掉 6 键则通过，判据非恒真）；GREEN = patch 后含/不含 6 键与全 null 均 ACCEPT，非法类型/枚举/`run_id` 形态/未知键全 REJECT，Draft-07 meta PASS；`test_u0_terminal_consumer_contract.py::G-schema_projection_consistent` FAIL→PASS（残余失败为存量 adapter 校验问题，与本变更无关）。证据 = 本批 Geass 落盘自检输出（受「只写 public/」约束未落 `test_reports/`）。**影响面**：`u0_http_bridge.py:4517` 与 `session/activation.py:31` 的 `session_state_view:1.2.0` pin 待升 1.3.0；`_tx_validate_state_view` 6 键类型校验待下一叶补。**回滚**：恢复 schema 1.2.0（改前 SHA-256 `90BCD6A8C7F611F1E6BDAB8208A3F5CAAAE82A88E9E3D4D7753BAD6C1A7D47F0`）+ 撤销本条与族内条目；不删历史条目。

## 2026-12-13（续 3）—— 裁决 V3/V4 落地：终态引入 run 维（`schema/session/`：`session_lifecycle` 1.0.2 → **2.0.0 MAJOR** / `rm_session_columns` 1.0.2 → **1.1.0 MINOR** / `rm_terminal_columns` **1.0.0 NEW**；`schema/prokaryon/event_envelope` 1.2.0 → **1.3.0 MINOR**；人类本会话裁决）

> **状态：LANDED**。授权链：人类 2026-12-13 本会话裁决「红队 6 漏洞全修；其中 V3/V4（`rm_terminal` 无 run 维导致 resume 后旧 run 迟到 terminal 误锁新 run / 读面分叉）走 s0601/Geass 契约」；执行 = **Geass** 单写 `public/**`。**拉起路径（如实登记）**：人类显式授权**续接直拉 Geass**（非 `governance_submit` contract 型通道），仅本批、不泛化。**本批 Geass 会话（task_id，逐字，同上批）= `ses_d94ec8f77ffeZSyck3gKnVCNve`**（同一会话续接；拉起方应以 `task` 工具返回值复核）。逐文件/测试/回滚详见 [`schema/session/CHANGELOG.md`](session/CHANGELOG.md) 与 [`schema/prokaryon/CHANGELOG.md`](prokaryon/CHANGELOG.md)。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/session/session_lifecycle.schema.json` | 1.0.2 → **2.0.0（MAJOR）** | `session.terminal_payload` 新增必填 `run_id`；新增 `x-terminal-run-dedup`（run_key / idempotency_key / rm_terminal 唯一键 / rm_session 对齐 / legacy 兼容）；`x-transitions` / `x-invariants` 增加 run 维终态与旧 run 丢弃。 | RT-V3/V4；设计 §六-2。 | 终态载荷必填字段/键变；其余语义不变。 |
| `schema/session/rm_session_columns.schema.json` | 1.0.2 → **1.1.0（MINOR）** | `$ref` 升 2.0.0；`terminal_locked`/`terminal_resumable` 限定当前 `run_id`；新增 `x-terminal-run-isolation` / `x-rm-terminal-consistency`。 | 把 run 隔离写入 rm_session 读面。 | 行形状不变；旧行可读。 |
| `schema/session/rm_terminal_columns.schema.json` | — → **1.0.0（NEW）** | 新增 `rm_terminal` 列契约：唯一键 `(session_id, run_id)`；幂等键 `(session_id, run_id, terminal_seq)`；`x-previous-key` 记旧 `session_id` 键；`x-run-isolation` / `x-migration-rules`。 | RT-V4；为 rm_terminal 落 run 维公共契约。 | 新契约；迁移/读面按 run_id。 |
| `schema/prokaryon/event_envelope.schema.json` | 1.2.0 → **1.3.0（MINOR）** | `session_terminal_data` 新增可选 `run_id`；终态唯一性改 per-`(session_id, run_id)`；`x-run-id-compat`。 | 事件层承载 run 维；legacy 兼容。 | 旧事件缺 run_id 仍合法（run=0）；新写者必须提供。单独登记于 prokaryon CHANGELOG。 |

**版本语义**：`session_lifecycle` **MAJOR**（必填字段/终态键变）；`rm_session_columns` **MINOR**（行形状不变，新增 x-* 语义）；`rm_terminal_columns` **NEW**（首次契约；键变 MAJOR 记入 `x-previous-key`）；`event_envelope` **MINOR**（新增可选字段，legacy 兼容）。**契约测试**：4 文件 JSON parse + Draft-07 meta PASS；跨文件 `$ref` 2.0.0 解析 PASS；**123 cases / 0 failed**（含 RED：term 缺 run_id / run_id<0、rm_terminal 缺 run_id、session-id-only 键被拒、旧 run 迟到锁新 run 可检出、envelope run_id<0/字符串被拒）。**影响面**：reducer 必须按事件 `run_id` 去重并丢弃旧 run 迟到 terminal；`rm_terminal` PK 迁移 `(session_id, run_id)`；读面按 `run_id` 对齐 rm_session/rm_terminal。**未闭合**：legacy rm_terminal 的 run_id 回填（多 run 需人工裁决）。**回滚**：session 两文件恢复 1.0.2（`D64D7E...` / `123F8A...`）、删除 rm_terminal 文件、event_envelope 恢复 1.2.0（移除 run_id/x-run-id-compat）。

## 2026-12-13（续 2）—— 裁决 A 落地：`session.status(status=idle)` ⇒ `lifecycle=starting`（`schema/session/` 1.0.1 → **1.0.2 PATCH**；人类本会话裁决）

> **状态：LANDED**。授权链：人类 2026-12-13 本会话续接裁决 A「`session.status(status=idle)`（turn 结束/等下一句）⇒ `lifecycle=starting`（idle=没在跑，回待命），`state` 派生 `idle` 自洽，消除 `running + state=idle` 缝隙」；执行 = **Geass** 单写 `public/**`。**拉起路径（如实登记）**：人类显式授权**续接直拉 Geass**（非 `governance_submit` contract 型通道），仅本批、不泛化。**本批 Geass 会话（task_id，逐字，同上批）= `ses_d94ec8f77ffeZSyck3gKnVCNve`**（同一会话续接；拉起方应以 `task` 工具返回值复核）。逐文件内容/测试/回滚详见 [`schema/session/CHANGELOG.md`](session/CHANGELOG.md)。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/session/session_lifecycle.schema.json` | 1.0.1 → **1.0.2（PATCH）** | 新增 `x-status-lifecycle-map`（busy→running / idle→starting）+ note；`x-transitions` 增加 idle→starting；`x-invariants` 增加 status↔lifecycle 不变式；描述/`lifecycle.meaning` 同步；`$id`/version/schema_version 1.0.2。 | 人类裁决 A：idle=turn 结束/等下一句，回待命；消除 running+state=idle 缝隙。 | 仅转移/派生注解与不变式；status 枚举/四轴/终态不变。 |
| `schema/session/rm_session_columns.schema.json` | 1.0.1 → **1.0.2（PATCH）** | `$ref` 升至 `session-lifecycle:1.0.2`；`x-event-status-mapping.idle` 改为 `lifecycle=starting`；新增 `x-state-derivation-note`（starting→idle / running→busy 自洽，禁止 running+state=idle）；`$id`/version 1.0.2。 | 跟随主 schema 版本；写清派生自洽。 | `x-state-derivation` 不变；迁移列/规则不变。 |

**版本语义**：1.0.1 → 1.0.2 **PATCH**（新增/澄清转移与派生注解，不改 payload 形状/必填性/枚举）；无下游破坏。**契约测试**：JSON parse + Draft-07 meta PASS；跨文件 `$ref` 1.0.2 解析 PASS；**79 cases / 0 failed**（新增 RED：row `lifecycle=running + state=idle` 被拒、`lifecycle=starting + state=busy` 被拒、变异映射 idle→running 被 mapping 断言拒绝）。**影响面**：projector reducer 必须把 `session.status(idle)` 投影为 `lifecycle=starting`；migration `state=idle→starting` 已自洽。**回滚**：按 [`schema/session/CHANGELOG.md`](session/CHANGELOG.md) §七 恢复 1.0.1 指纹（`session_lifecycle` `D64D7E...` / `rm_session_columns` `123F8A...`）。

## 2026-12-13（续）—— session.status 裁决落地：`status` 枚举 `running|idle` → `busy|idle`（`schema/session/` 1.0.0 → **1.0.1 PATCH**；人类本会话裁决）

> **状态：LANDED**。授权链：人类 2026-12-13 本会话续接裁决「`session.status` 原始 `status` 字段**沿用 `busy|idle`**；`lifecycle` 轴由 `busy→running` 派生；不强制运行期改发 `running`」；执行 = **Geass** 单写 `public/**`。**拉起路径（如实登记）**：人类显式授权**续接直拉 Geass**（非 `governance_submit` contract 型通道），仅本批、不泛化。**本批 Geass 会话（task_id，逐字，同上批）= `ses_d94ec8f77ffeZSyck3gKnVCNve`**（同一会话续接；拉起方应以 `task` 工具返回值复核）。逐文件内容/测试/回滚详见 [`schema/session/CHANGELOG.md`](session/CHANGELOG.md)。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/session/session_lifecycle.schema.json` | 1.0.0 → **1.0.1（PATCH）** | `session.status.status.enum` `["running","idle"]` → `["busy","idle"]`；`liveness=suspended` 条件 `status` const `running` → `busy`；新增 `x-status-aliases.running`（只读别名→busy，不可写）；描述/`x-transitions` 同步。 | 人类裁决：原始 status 字段沿用 `busy|idle`；`busy` 派生 `lifecycle=running`；不强制运行期改发 `running`。 | 仅 `session.status` 载荷；四轴/终态/迁移语义不变。 |
| `schema/session/rm_session_columns.schema.json` | 1.0.0 → **1.0.1（PATCH）** | `$ref` 升至 `session-lifecycle:1.0.1`；新增 `x-event-status-mapping`（busy→lifecycle=running / idle→非 running / running 只读别名→busy）；描述同步。 | 跟随主 schema 版本；写清 status 派生。 | `state` 派生 `running→busy` 不变；迁移列/规则不变。 |

**版本语义**：1.0.0 → 1.0.1 **PATCH**（首轮冻结后、无下游实现/消费落地前的裁决纠正）；若发现已有按 1.0.0 `running` 实现的消费者，须改判 MAJOR 2.0.0 并重新走 s0601。**契约测试**：JSON parse + Draft-07 meta PASS；跨文件 `$ref` 1.0.1 解析 PASS；**74 cases / 0 failed**（新增 RED：`{status:"running"}` 被拒；`{status:"busy"}` 等 GREEN）。**影响面**：与 1.0.0 条目一致；`prokaryon/event_envelope` 的 `session.status` data 应按 `busy|idle` 定义，仍需单独 MINOR；设计档 §四 的 `status=running|idle` 表述由主线程同步（Geass 不写 `.trae/`）。**回滚**：按 [`schema/session/CHANGELOG.md`](session/CHANGELOG.md) §七 恢复 1.0.0 指纹（`session_lifecycle` `B985ED...` / `rm_session_columns` `42B4CF...`）。

## 2026-12-13 —— 模块17 会话状态机四正交轴首轮冻结（`schema/session/` 新增族：`session_lifecycle` 1.0.0 NEW / `rm_session_columns` 1.0.0 NEW；人类本会话显式授权直拉 Geass）

> **状态：LANDED**。授权链：人类 2026-12-13 本会话显式授权「正式契约、全面授权、直接 Geass 落盘」；设计依据 = `.trae/documents/20261213_模块17_会话状态机四轴reducer设计.md`（§三/§四/§九/§十）；执行 = **Geass** 单写 `public/**`。**拉起路径（如实登记）**：本批经人类显式授权**直拉 Geass**（非 `governance_submit` contract 型通道），仅本批、不泛化。**本批 Geass 会话（task_id）= `ses_d94ec8f77ffeZSyck3gKnVCNve`**（来源：运行时 opencode.db `session` 表，agent=Geass / title=「Geass 会话状态机契约 (@Geass subagent)」/ parent_id=`ses_da1f25f46ffelXF5j9Fy0qIzK3`；拉起方应以 `task` 工具返回值复核）。逐文件内容/测试/回滚/未闭合项详见 [`schema/session/CHANGELOG.md`](session/CHANGELOG.md)。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/session/session_lifecycle.schema.json` | **1.0.0（NEW / 首轮冻结）** | 冻结四正交轴取值：`lifecycle`=`starting/running/completed/failed/interrupted`；`liveness`=`active/suspended/stalled`；`suspend_kind`=`task/question/io/phase`；`transport`=`normal/reconnecting/abnormal/disconnected_confirmed`。定义 `session.status` 载荷（`status`/`liveness?`/`suspend_kind?`）与 `session.terminal` 载荷（`reason`/`resumable`[仅 interrupted 必带 true\|false]/`error_code`[failed 必带非空]/`final_message_id`）。 | 旧 `state`+`terminal_reason` 单根状态无法表达四正交轴，导致终态被覆盖、瞬态误判 failed、合法等待误判卡死、恢复路径竞写不幂等。 | **新增契约，既有消费者零破坏**；下游 projector/execution/UI/migration 需按此实现。 |
| `schema/session/rm_session_columns.schema.json` | **1.0.0（NEW / 首轮冻结）** | 冻结迁移列：new=`run_id`/`lifecycle`/`liveness`/`suspend_kind`/`terminal_locked`/`terminal_resumable`；legacy 只读兼容=`state`（由 `lifecycle` 派生）/`terminal_reason`（终态与 `lifecycle` 同值）；含 `x-columns` / `x-migration-rules`（幂等映射 + guard + post-conditions）。 | 迁移脚本需可消费列契约；同时钉死旧列只读降级，防新写者续写旧字段。 | 迁移脚本 / DB 读模型；旧列保留兼容，不删除；`transport` 不落库。 |

**版本语义**：新增契约族首轮冻结，均 `1.0.0`；无既有契约版本推进（无 MAJOR/MINOR 递进）。**契约测试（红先证两跑制）**：JSON parse + Draft-07 meta PASS；跨文件 `$ref`（`rm_session_columns` → `session_lifecycle`）用 `referencing.Registry` 解析通过；**73 cases / 0 failed**（GREEN 合法载荷 ACCEPT；RED 反事实载荷 REJECT，判据非恒真）。**影响面（三级）**：必须立即阻断 = 无；必须同步更新 = ① projector reducer + execution writers（只 append 事件，不直写状态）② migration 脚本（按 `x-migration-rules`，幂等）③ `prokaryon/event_envelope` 需**单独 MINOR** 新增 `session.status` 类型 + `session_terminal_data.resumable`（本批按边界未改）④ `/state` 读模型四轴透出；可延后复核 = UI 双轴呈现 / blackbox / 文档。

**未闭合项**：legacy `interrupted` 的 `terminal_resumable` 回填默认值待裁决（本批保持 `NULL=未回填/不可判定`，不得解释为 true）；legacy `busy` 的 `liveness` 回填默认值待裁决；legacy `run_id` 回算未定；`event_envelope` 下游 MINOR 未执行；模块17 语义载荷与 TX-1 `terminal_event` 交易/确认字段的合并边界待裁决。

**回滚**：删除 `public/schema/session/`（2 schema + 族 CHANGELOG）+ 撤销本条；本批未改任何既有契约文件。改前 `public/schema/CHANGELOG.md` SHA-256 = `C9A4F4C01F989371F3455D8215BCA9D0879F83E99B1368B4478E06A4F8192BE0`（366 行）。

## 2026-12-10 —— 核侧 `model_*` 终态错误码命名空间（`schema/terminal/` terminal_event 1.0.0→1.1.0 / terminal_view 1.1.0→1.2.0 / session_state_view 1.1.0→1.2.0，MINOR；人类直接授权 Geass）

> **状态：LANDED**。授权链：人类 2026-12-10 本会话「直接授权，拉起Geass直接落盘，推进任务」（**仅绑定本次 s0601，不复用为长期通行证**）。执行 = **Geass** 单写 `public/**`。逐文件内容/测试/回滚详见 [`schema/terminal/CHANGELOG.md`](terminal/CHANGELOG.md)。
> **拉起路径（如实登记）**：本批经人类显式授权**直拉 Geass**（非 `governance_submit` contract 型通道），仅本批、不泛化。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/terminal/terminal_event.schema.json` | 1.0.0 → **1.1.0（MINOR）** | `error_code.pattern` `^TX_[A-Z_]+$` → `^(TX_[A-Z_]+|model_[a-z0-9_]+)$`；`$id` 1.1.0 | 核侧 failed 终态写 `model_*`（如 `model_credential_missing`），旧 pattern 判非法致适配器坍缩为 `TX_UNAVAILABLE`、主进程 model 文案分支不可达 | MINOR（新增允许值）→ 旧载荷零破坏；下游需容忍 `model_*` |
| `schema/terminal/terminal_view.schema.json` | 1.1.0 → **1.2.0（MINOR）** | `error_code.pattern` 同步扩展；`$id` 1.2.0 | 同上（读模型同源透出核侧终态码） | 旧载荷零破坏；`status=failed` 仍要求非空 |
| `schema/terminal/session_state_view.schema.json` | 1.1.0 → **1.2.0（MINOR）** | `definitions.terminal_view.$ref` → `urn:eureka:terminal:terminal-view:1.2.0`；`$id` 1.2.0 | 内嵌引用单一源升级 | 随引用升级；旧载荷仍合法 |
| `schema/terminal/terminal_error_codes.schema.json` | 1.0.0（doc-only 不变） | `description` 加命名空间说明（桥侧仅 `TX_*`；`model_*` 非目录项） | 澄清边界，防误把 `model_*` 当桥错误码 | 结构/版本不变；codes 数组未改 |

**契约测试**：JSON parse + Draft-07 meta PASS；RED = 旧 pattern 拒绝 `model_credential_missing`（event/view，判据非恒真）；GREEN = 新 pattern 接受（event/view/state），旧 `TX_UNAVAILABLE` 仍接受，`model-`/空串/`foo_bar`/`MODEL_X` 全拒；`session_state_view` 的 `$ref` 1.2.0 可解析（`validate_contract.py` 全量加载通过）。证据 = 落盘自检输出（本批只写 public/）。

**回滚**：按改前 sha256 恢复 3 schema（`$id`/`pattern`/`$ref`/`description`）+ `terminal_error_codes.schema.json` 描述 + 撤销本条与族内条目；不删历史条目。

## 2026-12-08 —— 第四治理档「指挥·议会档」扩展（MINOR，经 s0601，人类批准；Geass 落盘）

> **状态：LANDED**。授权链：人类 2026-12-08 裁决新增第四档 `指挥·议会档`（wire id `council`，UI 名 `指挥·议会`），规则面等同 `指挥档`，另注入议会行为纪律段。变更档 = `.trae/documents/20261208_模块7_指挥议会档与议会提示词.md`；执行 = **Geass** 单写 `public/**`。**拉起路径（如实登记）**：本批经人类 2026-12-08 在本会话显式授权**直拉 Geass 落盘**（非 `governance_submit` contract 型通道），仅本批、不泛化。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `config_template/governance_mode_preset.presets.json` | 1.1.0 → **1.2.0（MINOR）** | `modes` 新增第四档 `指挥·议会档`（字段值与 `指挥档` 等同：`ec7_enabled=true` / `permission_default=allow` / `auto_continue=true` / `review_court_active=true` / `self_compaction_exposed=true` / `decision_source=human_approved` / `human_approval_required=true`）；顶层描述「三档」→「四档」并同步 schema 版本引用至 1.3.0。`defaults.active_mode` 不变。 | 议会协商能力需作为可选档位挂入档位体系。 | 四档真值源；U7 装载 / U3 编译 / 桥档位应用 / TUI / cherry 消费；`defaults.active_mode` 语义不变。 |
| `config_template/governance_mode_preset.schema.json` | 1.2.0 → **1.3.0（MINOR）** | `modes.properties` 增 `指挥·议会档`；`modes.required` 由 3 项扩为 4 项；`defaults.active_mode.enum` 增项；`modes.description` 与各字段描述补议会（`review_court_active` 的「三档」→「四档」为保真补正）；`@version` 1.3.0。 | 契约需承载第四档（`required` 扩张为破坏面，同批 land presets）。 | **MINOR（新增档位实例）**：唯一破坏面 = `modes.required` 扩项；须 presets.json 同批。工作负载：U7/U3/桥/TUI/cherry 同步识别 `council`。 |
| `interface_stub/U7_mode_configurator.pyi` | 1.2.0 → **1.3.0（MINOR）** | 仅 docstring 档位枚举补 `指挥·议会档`、头部 changelog 补 1.3.0 条目；**无新增字段/方法**。 | 契约存根与 schema 档位枚举对齐。 | 通知依赖模块，不阻断；旧调用零影响。 |

**契约测试（红先证两跑制）**：JSON parse + Draft-07 meta PASS；RED = 从 `modes` 删除 `指挥·议会档` 后 schema REJECT；GREEN = landed 四档 ACCEPT、`active_mode="指挥·议会档"` ACCEPT、`指挥·议会档` 字段值与 `指挥档` 逐字段等值（除 `mode_name`/`description`）。证据 = 本批 Geass 落盘自检输出（受「本批只写 public/」约束未额外落 test_reports，输出见落盘回传）。

**回滚**：按改前 sha256 恢复 presets（1.1.0）/ schema（1.2.0）/ pyi（1.2.0）+ 撤销本条；不删历史条目。

## 2026-12-07 —— W3 question 运行时 v2 控制事件入契约：`schema/prokaryon/event_envelope` 1.1.0 → **1.2.0（MINOR）**（经 s0601，**人类直接授权 Geass**）

> **状态：LANDED**。授权链：人类 2026-12-07 原话「现在走 s0601；直接授权拉起 Geass 执行。」；登记档 = `.trae/documents/20261207_模块0_Geass直调_event_envelope_question.md`；执行 = **Geass** 单写 `public/**`。逐文件内容/测试/回滚详见 [`schema/prokaryon/CHANGELOG.md`](prokaryon/CHANGELOG.md)。
> **拉起路径（如实登记）**：本批经人类显式授权**直拉 Geass**（非 `governance_submit` contract 型通道），仅本批、不泛化。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/prokaryon/event_envelope.schema.json` | 1.1.0 → **1.2.0（MINOR）** | `$id` 1.2.0；`type.enum` 新增 `question.v2.asked` / `question.v2.replied` / `question.v2.rejected`；`allOf` 新增三条条件；`definitions` 新增 `question_asked_data` / `question_replied_data` / `question_rejected_data`；`tool_call_data.description` 清理旧工具白名单文案；顶部 `description` / `$comment` 登记 | W3 question 运行时（`session/question_runtime.py`）已实际发射三类 `question.v2.*` durable 事件，但 1.1.0 `type.enum` 不含 → 契约滞后于运行时（字面漂移）；f701 工具面文案退役 | **MINOR（新增枚举值 + 新增 data 定义）→ 向后兼容**：旧 1.1.0 载荷（含既有 10 类事件）仍合法；新增事件类型需桥/主进程/读模型/blackbox 同步识别，未识别按未知类型降级（不得崩溃）。字段与 `session/question_runtime.py` 发射逐字一致 |

**契约测试（红先证两跑制）**：JSON parse + Draft-07 meta PASS；RED = 1.1.0 对 `question.v2.asked` REJECT（判据非恒真）；GREEN = 1.2.0 对 asked/replied/rejected（含无 reason）ACCEPT；非法（asked 缺 `questions` / replied 缺 `answers` / 未知 type）全 REJECT；既有 `message.user` 仍 ACCEPT；`type.enum` 与 `question_runtime.py` 实际发射集合一致；`tool_call_data.description` 不含 `f701_echo`。证据 = `test_reports/geass_event_envelope_1_2_0/run-20261207T222840Z/`。

**回滚**：按该 run `pre/` 快照恢复 `schema/prokaryon/event_envelope.schema.json` + 撤销本条与族内条目；不删历史条目。

## 2026-12-02 —— F34 WP-D 时间墙特批 exemption（`config_template/governance_submission.schema.json` 2.1.0 → **2.2.0（MINOR）**，经 s0601，**人类 2026-12-02 批准并落盘**）

> **状态：LANDED**。授权链：人类 2026-12-02 对话明确「批准并落盘」治理事务 `f34-time-wall-exemption-20261202`（治理事务工具层仍显 `awaiting_human`，以人类授权 + 提案为准）；提案 = `test_reports/f34_product_wiring/proposals/20261202_WP-D_exemption_s0601_proposal.md`；执行 = **Geass** 单写 `public/**`。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `config_template/governance_submission.schema.json` | 2.1.0 → **2.2.0（MINOR）** | **新增**：`submission_type` 枚举追加第五值 `exemption`（时间墙特批）；新增可选属性 `exemption`（`$ref` `exemption_payload`）；`allOf` 新增两条——exemption 型必带 `exemption` payload、exemption 型携带 `skip_human_review=true` → `then:false` 信封层硬拒；`definitions` 新增 `exemption_payload`（`wall` enum [bash/shell/hang] + `timeout_s` 必填；`command`/`command_digest`/`ttl_ms`/`note` 可选；bash/shell 型 `command` 条件必填 `minLength:1`）；@version 描述同步 | F34 WP-D 审批式时间墙破墙：申请值与裁决值分离，执行器只认 grant（单次 + 命令指纹 + TTL） | **MINOR（新增枚举值 + 新增可选字段）→ 通知依赖模块，不阻断**：既有 contract/anchor/GN-004/advisory 信封（不带新字段）校验行为不变（add-only）。**下游同步**：产品侧 `builtin_tools.py`（exemption 枚举/payload 透传，G3 写面）、`u0_governance_consumer.py`（exemption 受理/裁决/发 grant）、`madoka_orchestrator.py`（grant 分流）、`submission_store.py`（grant_issued 终态事件）、`time_wall_grant.py`；开发侧 `.opencode/tool/governance_submit.ts`（zod enum/payload，非 G4 写面）。**可延后**：仓外旧工具 zod enum 未同步会拒 exemption（主进程端点/直调不受影响）。业务级不变量（`command`↔`command_digest` 的 sha256 一致、`target`↔`exemption.wall` 一致）由 consumer `_validate_exemption_payload` 承接，JSON Schema 不重复表达。改前 SHA-256 = `4E0386B8779E1EA434A525743BCC316660C93F6A318CD46BCA5C121B207521BA`（10882 B）。 |

**契约校验（红先证口径）**：JSON parse + Draft-07 meta-schema PASS；GREEN = 合法 exemption 信封（含 `exemption.wall=shell`+`command`+`timeout_s`）ACCEPT、hang 型缺 `command` ACCEPT；RED = 缺 `exemption` payload / `skip_human_review=true` / 非法 `wall` / bash-shell 缺 `command` 全 REJECT；旧 2.1.0 四类信封（contract/anchor/GN-004/advisory，不带新字段）仍 PASS（add-only 向后兼容）。

**回滚**：按改前 SHA-256 恢复 `public/config_template/governance_submission.schema.json` + 撤销本条；不删历史条目。

## 2026-11-26 —— F702-A6 SSE 传输层错误帧首发：`schema/prokaryon/sse_error_frame` **1.0.0（NEW）**（人类裁决 B + 直接授权 Geass）

> **状态：LANDED**。授权链：人类 2026-11-26 裁决 B（A6 新落地的 SSE `event: error` 帧纳入 public 契约）+ 直接授权（原话「批准，直接授权 Geass 写入」）；治理链上交 `f702-b-a6-sse-error-frame-contract-20261126-r2`（version 2，content_hash `d61c961f…`，状态 `awaiting_human`）→ 执行 = **Geass** 单写 `public/**`。**拉起路径（如实登记）**：本批经人类显式授权**直拉 Geass**，仅本批、不泛化。逐文件内容/测试/回滚详见 [`schema/prokaryon/CHANGELOG.md`](prokaryon/CHANGELOG.md)。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/prokaryon/sse_error_frame.schema.json` | **1.0.0（新增，0.0.0 -> 1.0.0）** | Draft-07；`$id = urn:eureka:prokaryon:sse_error_frame:1.0.0`；6 字段全必填 `{type, code, message, session_id, details, retryable}`，`additionalProperties:false`；`type` 常量 `"error"`；`code` 闭集 enum = `errors.py ERROR_CODES`（13 项，不新增码）；`session_id` / `details` 允许 null；`x-frame-semantics` / `x-code-source` / `x-implementation` | A6 SSE `event: error` 帧（易失、跨进程可观察）需公共权威防漂移（`AGENTS.md §4.12` 单一真相源）；与 `event_envelope` 1.1.0 解耦（不入账本、无 seq、不可重放） | **新增目录内文件，零存量消费者、既有 `event_envelope` 1.1.0 逐字节未变**。消费者 = cherry 主进程 SSE 读取路径（现状）+ 未来直连桥的外部消费者；契约与实现 `_sse_error_payload` 字段名逐字一致、**不新增错误码** |

**契约测试（红先证两跑制）**：JSON parse + Draft-07 meta PASS；RED = 非法载荷（缺 `code` / `type!="error"` / 多未知字段 / `retryable` 非 bool / `code` 非闭集）全 REJECT；GREEN = 实现真实产出 6 字段载荷 ACCEPT；6 字段 ↔ `_sse_error_payload` 逐字段比对无语义漂移。证据见 `test_reports/f702/a/a6contract/run-20261126T084221Z/**`。

**回滚**：删除 `public/schema/prokaryon/sse_error_frame.schema.json` + 撤销本条与族内条目；`event_envelope` 1.1.0 无需还原（逐字节未变）；不删历史条目。

## 2026-11-26 —— f42 P1.5 后端口契约首发：`schema/surface/surface_protocol` **1.0.0（NEW）**（人类直接治理授权 + Geass 落盘）

> **状态：LANDED**。授权链：人类 2026-11-26「批准。直接治理授权。GN-004观察，直接Geass写入」→ P1.5 契约草案经 GN-004 独立观察 = **CAUTION-PASS（无硬阻断）**，要求落盘前闭合 H-a/H-b/H-c（已闭合，见族内 CHANGELOG）→ 执行 = **Geass**。逐文件内容/测试/回滚详见 [`schema/surface/CHANGELOG.md`](surface/CHANGELOG.md)。
> **拉起路径偏差（如实登记）**：本批经人类显式授权**直拉 Geass**（非 `governance_submit` contract 型通道）；仅本批，不泛化。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/surface/surface_protocol.schema.json` | **1.0.0（新增）** | 模块16 TUI 后端口帧契约（newline-delimited JSON，一行一帧，UTF-8）。draft-07；8 类闭合 allowlist（spawn/attach/navigate/resize/observe/close 父→子、state 子→父、human_notice 仅通知）；`x-forbidden-class-namespaces=["decision","decision.*"]`；`payload.propertyNames.not.enum` 封禁决策保留名（H-a）；`$id=https://eureka.local/schema/surface/surface_protocol.schema.json` | f42 spec §二 J2/J14/J15 + §十六.2：后端口为跨进程公开契约，权威须落 `public/schema/`（AGENTS §4.12 单一真相源）；前此仅有模块内实现与证据面草案 | **新增目录内文件，零存量消费者**。必须同步：模块16 `src/surface/{protocol,server,client}.rs`（H-b 锁 `ALLOWED_CLASSES`==`type.enum`）；未来 GUI / 另一 TUI / agent 拉起方（父端发 `surface.*` 六类、收 `surface.state`）；Phase 2 接线只读消费。**无** decision 类、无第二裁决通道；与桥（8770）/核（4096）无交叠 |

**契约测试（红先证两跑制）**：Draft-07 meta PASS；GREEN = 8 类合法帧全 accepted、7 非法帧（decision.permission / decision / decision.ec7_option / bogus.class / 缺 type / payload 夹带 decision / payload 夹带 permission）全 rejected（rc=0）；RED（`F42_P15V_RED=1`）= 反事实「payload 夹带 decision 应 valid」真实 `AssertionError`（rc=1）。H-b 双源一致性锁 `consistency_lock.py` 对 **public 路径** GREEN PASS（`ALLOWED_CLASSES`==`type.enum` 逐字，8==8）、RED 反事实真实失败（rc=1）。证据见 `test_reports/f42/phase1/p1_5/landing/**`。

**诚实边界**：通道 B（真实双实例注入 navigate/observe + 发送 decision→拒绝）**当前不可判定**（无第二 TUI 实例装置 + `f42.p15.surface` manifest 未登记），未以 stub 冒充；`x-class-direction` 为元数据、解码层不强制（端点按角色校验属后续增强）。**FC4 整点闭合仍待通道 B**；本批仅完成「契约落盘」。

**回滚**：删除 `public/schema/surface/` 整目录（2 文件）+ 将本条撤销（恢复 `public/schema/CHANGELOG.md` 至 `test_reports/f42/phase1/p1_5/landing/pre_snapshot.json` 记录的 sha256=`38ab0231…877111`，88654 bytes）；既有契约族零改动、无需还原；不删历史条目。

## 2026-11-25 —— F702-E1（G07）公共事件契约解钉：`schema/prokaryon/event_envelope` 1.0.0 → **1.1.0（MINOR）**（经 s0601，**人类 V2 批准 2026-11-24**）

> **状态：LANDED**。授权链：F702 `spec.md §2.1 V2` = 已裁/批准（2026-11-24）「G07 公共事件契约 MINOR——允许流式 delta（started/delta/ended）+ 修契约字面漂移，MINOR 版本；E1 可落，实际落盘走 s0601 + Geass」→ 执行 = **Geass** 单写 `public/**`。逐文件内容/测试/回滚详见 [`schema/prokaryon/CHANGELOG.md`](prokaryon/CHANGELOG.md)。
> **现状缺口（如实登记）**：1.0.0 基线此前仅有 A0-COMPAT s0601 提案（`f701-a0-compat-v2-001`），**从未物理落盘**（`public/schema/prokaryon/` 目录不存在）；本批同批落盘基线内容并叠加 1.1.0 MINOR，避免版本号悬空。同提案族其余文件（`session_state` / `http_api` / `config_keys`）不在 E1 范围，仍未落盘、不冒充。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/prokaryon/event_envelope.schema.json` | 1.0.0（基线，同批落盘）→ **1.1.0（MINOR）** | `$id` 1.1.0；`type` 枚举新增 `part.text.started` / `part.text.ended`，`part.text.delta` 由「仅合成」升为生产事件集成员（旧 `{message_id, step, text}` 形态经 `anyOf` 保留合法）；新增对应 `data` 定义与 `x-lifecycle-invariants`（显式双形互斥 / delta 合并 / 幂等键 / terminal 末条）；信封 11 必填字段与单条 `part.text` 形态**零变更** | V2：解除「一条 `part.text`、无 delta」钉死 + 消除「delta 仅合成、不属生产事件集」字面漂移 | **MINOR（新增枚举值 + 新增可选分支）→ 向后兼容**：旧 1.0.0 载荷仍合法；新事件类型需桥/主进程/读模型/blackbox 同步识别，未识别按未知类型降级。下游同步清单见 `.trae/documents/20261125_模块0_F702E1契约delta解钉.md` §三 |

**契约测试（红先证两跑制）**：Draft-07 meta PASS；RED = 1.0.0 基线对 `started` / `ended` / 流式 `delta` 三例全 REJECT（判据非恒真）；GREEN = 1.1.0 landed 对单条 `part.text`、`started`、流式 `delta`、legacy `delta{step}`、`ended`、`terminal`、`message.assistant` 全 PASS，非法四例全 REJECT。复算命令与证据见变更档 §四。

**回滚**：删除 `public/schema/prokaryon/`（本批仅 2 文件）+ 撤销本条与族内条目；模块侧若已同步按各自快照回滚；不删历史条目。

## 2026-11-19 —— f37 HSG 全授权：`anchor-header/v2` + `anchor-relation/v2` 首发、`ChangeRecord` 1.0.0 → 1.1.0（`source` +`prokaryon_tool`；经 s0601，**人类直接授权**）

> **状态：LANDED**。授权链：用户 2026-11-19 直接授权「直接授权，直接拉起 Geass 落盘契约」→ s0601 包 `test_reports/f37/hsg/full_authorization/contract_v2/` → Geass 落位。**拉起路径偏差（如实登记）**：本批经用户显式授权直拉 Geass（非 `governance_submit` contract 型通道），仅本批、不泛化。逐文件内容/影响/测试/回滚详见 [`schema/anchor/CHANGELOG.md`](anchor/CHANGELOG.md)。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/anchor/anchor_header_v2.schema.json` | **1.0.0（新增并行格式）** | `anchor-header/v2` 载体；14 必填 claim 与 v1 逐字段同构；唯一新增 = 可选 `relations[]`（max8）；`$id = urn:eureka:anchor-header:v2` | v1 `additionalProperties:false` 不可就地放宽；采用并行 v2 + 双读 | 新增、零存量消费者；模块13/0 双读、producer 投影链、Homura prompt、UI demo/real 分列须同步；v1 文档投影 `relations=[]` |
| `schema/anchor/anchor_relations.schema.json` | **1.0.0（新增）** | relation item 子 schema：六类、方向固定、target claim id（禁路径）、可选 `target_generation`/`unresolved`、`additionalProperties:false` | claim→claim 结构关系需受限可校验载体 | 与 header 内联 definition 结构相等；self/duplicate supersedes 由 validator 承担 |
| `schema/anchor/change_record.schema.json` | 1.0.0 → **1.1.0（MINOR，原地）** | `source` 枚举新增 `prokaryon_tool`；旧五值保留；其余字段/required/`additionalProperties` 不变；`$id` 不变 | Prokaryon durable tool 事件是 D2 真实来源 | MINOR 向后兼容；exhaustive source 消费者需同步；W1 映射器须补 `source/version/ts` |

**契约测试**：落位后经 F40 唯一入口用 landed 文件重跑：green **60/60 PASS**、red-first **60/60 `AssertionError`**、adapter PASS 2/2（`exit_code=0`，`total_wall≈1.09s`，run_id `20261119T035752Z_29084`）；含 v1↔v2 双读/双向拒绝、change_record 差异仅限声明面、pre 1.0.0 拒绝新源。证据 = `test_reports/f37/hsg/full_authorization/geass_landing/evidence/**`。
**回滚**：删除两新增文件 + 按快照（`aef80fae…d881986e0`）恢复 `change_record.schema.json` 1.0.0 + 撤销本条与族内条目；v1 文件零改动、无需回滚；不删历史条目。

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

## 2026-11-16 —— F701-a TX 终止事务契约族首发（`schema/terminal/` 1.0.0 + `U0_kernel_adapter.pyi` 2.0.0 → 2.1.0 MINOR，经 s0601，**人类 V2 批准**；含 E-9 修正）

> 授权链：人类 V2 裁决（`Q1=A`；`D1=256` / `D2=best_effort 关闭` / `D3=600000` / `D4=conflict_scope 可选` / `D5=全字段 required+显式 null` / `D6=scope.targets[] required` / `D7=不加新成功码`；`Q3=B` 锁 C-1）；E-9 修正提交 `f701a-v2-terminal-20261115-02`（`content_hash 75469517…06c26`）；落盘 = Geass。材料包 = `test_reports/f701a/tx/V2_LANDING_PACKAGE/`；草案/证据 = `test_reports/f701a/tx/contract/**`；落盘前校验 = `test_reports/f701a/tx/v2_landing_precheck_20261116/REPORT.md`（G-5 已修复并复跑）。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/terminal/`（10 文件） | **1.0.0（全新增）** | 7 份 JSON Schema（Draft-07，`additionalProperties:false`，全字段 required + 可空显式 `null`）+ `terminal_error_codes.json` + 规范性校验器 `validate_contract.py` + 族内 `CHANGELOG.md`。五态事务机、四时间语义、scope/cascade 边界、逐目标 `scope.targets[]`、20 错误码、fencing/lease 前置与写权；`session_state_view.terminal` 以 `$ref` 引用 `terminal_view`（单一源）。**E-9**：`terminal_event.causation_id/correlation_id` 允许 `null`（required 保留，空串仍拒）。 | F701 新核已有 durable terminal/`/state`/active set，但无公共契约权威（`AGENTS.md §4.12` + rules-3）。 | 新增目录，零存量消费者；既有 `schema/subagent/**`（f39 2.0.0）等逐字节未变。必须同步：U0 适配层、BP 投影（须调 `validate_contract`）、IS 最小终态、INT 对账、f39 记录 `confirmedAt` 来源（V3）。 |
| `interface_stub/U0_kernel_adapter.pyi` | 2.0.0 → **2.1.0（MINOR）** | 新增 `TerminationScope/Cascade/Request/Result`、`TerminalRef`、`SessionStateView`、`SessionTerminalEvent`、`TerminalView`、`TerminationError` 与 4 个函数（`request_termination` / `fetch_session_state` / `fetch_terminal` / `replay_session_events`）；`interrupt_session` 签名不变（仅 docstring 补「受理 ≠ 终止」）。`on_missing` 仅 `fail_closed`（D2）；两因果字段 `Required[Optional[str]]`（E-9）。 | 契约需可被 U0 实现强制匹配（rules-3 §二）。 | MINOR（新增类型 + 新增函数）→ 通知依赖模块，不阻断；旧调用零影响。 |

**契约测试**：schema meta 7/7；合法示例 **11/11**；非法 fixture **33/33** 精确拒绝；语义层反例（时间顺序/计数一致/集合对账）全拒；错误码目录 ↔ 信封 20/20 + retryable 绑定；状态机 ↔ 人工 oracle 25 对一致（合法 6）；**RED 17/17 + GREEN 22/22（= 17/22）**；器械自检 3/3；`validate_contract.py` 一致性（G19）。F40 证据：`test_reports/f701a/tx/contract/evidence/TX1-E9-01/**`、`TX1-E9-02/**`。

**落盘校验（G-5 后）**：10 个新文件 sha256 与 `V2_LANDING_PACKAGE/MANIFEST.json` 逐一致；`validate_contract.py` 在扁平布局可直接运行（null 合法 / 空串拒）；pyi 头 `# @version 2.1.0` 且 diff 仅新增。

**回滚**：删除 `public/schema/terminal/` 10 文件 + 还原 `U0_kernel_adapter.pyi` 至 2.0.0（按 `pre_snapshot.json`）+ 撤销本条；既有契约无需还原。详见 `V2_LANDING_PACKAGE/LANDING_STEPS.md §回滚`。

## 2026-11-16 —— GN-004 语义切薄：删除 `审查_结论` 与 `gn004_review_conclusion`（MAJOR，**人类 2026-11-16 显式授权删除**）

> **状态：LANDED**。授权链：人类 2026-11-16 明确“批准。授权删除”。按 s0601 影响面执行；本批直接修改 `public/schema/` + `public/interface_stub/`，留痕于本 CHANGELOG 与 `.trae/documents/20261116_模块0_GN004语义切薄与UI族判定_逐条呈裁.md`。**历史 104 条 `审查_结论` 标 legacy：不重写、不读、不作支撑证据。**

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/governance_event_log/governance_event_log.schema.json` | 1.1.0 → **2.0.0（MAJOR）** | `event_type` 枚举删除 `审查_结论`（五类→四类）；`$id`/`title`/`$comment` 同步 2.0.0 | GN-004 不再产出该事件；避免旧语义继续被写入 | U1 写入、事件回放、契约测试；历史含 `审查_结论` 的日志不再通过本 schema（legacy 只读） |
| `schema/stage_seam_contract.schema.json` | 2.0.0 → **3.0.0（MAJOR）** | 删除 `definitions.gn004_review_conclusion` 与 `anyOf` 引用；描述 五种→四种 | GN-004 无“审查结论”对象，不再作为阶段缝接载荷 | U5、U0、U2、B7、审计/测试；引用该 definition 的消费者必须移除 |
| `interface_stub/U5_review_scheduler.pyi` | 1.1.0 → **2.0.0（MAJOR）** | 删除 `Gn004Conclusion`、`ConclusionRoutingError`、`route_conclusion` | 保留 trigger/context 组装；结论路由不再属于公共契约 | 实现可保留内部 deprecated `route_conclusion`，但公共消费者不得依赖 |

**契约测试**：JSON parse 通过（两 schema）；Draft-07 meta 待 F40 适配器复跑；`event_type` 负例（`审查_结论`）应拒绝；`stage_seam_contract` 不再接受 `gn004_review_conclusion` 形状。证据落点：`test_reports/f40_test_adapter/runs/gn004_cut_*`。

**回滚**：恢复两 schema 至 1.1.0 / 2.0.0、pyi 至 1.1.0，并撤销本条；历史日志不重写。

## 2026-11-13 —— f37 WP-01 anchor 族新增五类发现层契约（1.0.0，经 s0601，**人类批准**）

> **状态：LANDED（五文件已写入 `public/schema/anchor/`）。** 授权链：人类 2026-11-13 裁决 WP-01 四决策 **1B / 2A / 3A / 4A** + 追加裁决（`Readiness.not_ready.shard_id` 可选）（`.trae/specs/f37-anchor-discovery/wp01-decision-forks.md §10`）；s0601 草案 = `wp01/S0601_DRAFT.md`；执行 = Geass（唯一 `public/` 写者）。
> **拉起路径偏差（如实登记）**：本批因 governance 通道不可达，经人类 2026-11-13 显式授权**直拉 Geass**（非 `governance_submit` contract 型通道）；仅本批，不泛化。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/anchor/`（新增 5 文件） | **1.0.0（全新增）** | 新增 `change_record.schema.json` / `anchor_record.schema.json` / `injection_segment.schema.json` / `pending_candidate.schema.json` / `shard_manifest.schema.json` 五份 JSON Schema（Draft-07，`additionalProperties:false`），并入现有 `anchor/` 族但语义独立；`$id` 前缀 `urn:eureka:anchor-<kebab>:v1`；既有 `anchor/*.schema.json` 结构零改动。2A：`pending_reason`/`state`/`Readiness.reason` 按草案冻结；3A：`AnchorRecord`/`PendingCandidate` 的 `content_oid` 可空；4A：`ShardManifest.error_code`、`coverage.complete_shard_count`、`k_total`、`k_included` 全纳入 1.0.0；追加：`Readiness.not_ready.shard_id` 可选 | f37 落地前置批 WP-01：五类发现层契约缺公共结构权威，下游无法合法引用（`AGENTS.md §4.12` 单一真相源）；人类裁决 1B 并入 anchor 族；追加裁决 `shard_id` 可选 | **新增目录内文件，零存量消费者、既有契约逐字节未变**。必须同步：模块0 桥侧映射器 / 模块13（CUI）/ 模块14（HTM1）/ Homura 降级路径 / WP-03 分片索引 / WP-06 reader / WP-08 preflight。逐文件内容/影响/测试/回滚详见 [`schema/anchor/CHANGELOG.md`](anchor/CHANGELOG.md)。 |

**契约测试**：经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py` 用 landed 五文件重跑：JSON parse + Draft-07 meta 5/5；52 案（23 合法通过 / 29 非法拒绝）；双喂 3 对差异 0；族内共存（五类 `$id` 与既有 `anchor/*` 七项无冲突）；Readiness 五值不同形；`not_ready.shard_id` 可选；红先证两跑制。run_id / 六值 / 资源 / 孤儿以 `test_reports/f37/drift/anchor-discovery/wp01/landing/evidence/**/summary.json` 为准。

**回滚**：删除 `schema/anchor/` 下五个新增文件 + 撤销本条 + 撤销族 CHANGELOG 条目；既有 `schema/anchor/**` 无需还原（结构未改）。

## 2026-11-08 —— f26-Q1 决策来源语义分离（U7 schema/pyi MINOR + presets MINOR，经 s0601，**人类批准**）

> 授权链：人类 2026-11-08 裁决 f26-Q1（D）「指挥=人类批准 / 疯狂=预授权」；材料包 = `.trae/specs/f26-mode-switch-system/ledger/s0601_q1_semantic_separation.md`；patch = `ledger/patches/public_u7_semantic_separation.patch.md`；执行 = Geass。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `config_template/governance_mode_preset.schema.json` | 1.1.0 → **1.2.0（MINOR）** | `definitions.mode_preset.properties` 新增可选 `decision_source`（enum human_approved/preauthorized，default human_approved）与 `human_approval_required`（boolean，default true）；`required` 不变（仍 6 字段）、`additionalProperties:false` 不变；`@version` 1.2.0。`review_court_active` 语义不变（三档恒 true） | 治理在岗（review_court_active）与决策来源（decision_source）正交化，使「预授权 ≠ 人类批准」可被机械校验 | f26 WP1/WP2/WP9、f28 WP1（读 U3Strategy）、U3 编排；缺失字段归一 human_approved/true（= 现行常规/指挥语义），向后兼容 |
| `interface_stub/U7_mode_configurator.pyi` | 1.1.0 → **1.2.0（MINOR）** | `RulesetPreset` / `U3Strategy` 各新增 `decision_source` / `human_approval_required`；新增 `is_human_approval_required(mode_name) -> bool`（含 docstring/异常）；`load_preset` 归一义务补注 | 契约层承载决策来源，供 WP1/WP2/WP9 与 f28 消费；替代硬编码档名 | MINOR（新增字段 + 新增方法）→ 通知依赖模块，不阻断；旧调用不受影响 |
| `config_template/governance_mode_preset.presets.json` | 1.0.0 → **1.1.0（MINOR）** | 三档显式补值：常规/指挥 `human_approved`+`true`，狂奔 `preauthorized`+`false`；`review_court_active` 均 true 不变 | 三档期望值成为独立可取的冻结真值源（可与实现同源比对，EC-3 独立性） | 无既有消费方破坏；`defaults.active_mode` 不变 |

**契约测试**：JSON parse + Draft-07 meta；`presets.json ⊂ schema 1.2.0` 三档校验通过；缺失 `decision_source`/`human_approval_required` 归一 `human_approved`/`true`；反例（非法 enum / 非 boolean）精确拒绝。证据 = `test_reports/f26/…`（由 Geass 落盘后补）。

**回滚**：恢复 schema 1.1.0 / pyi 1.1.0 / presets 1.0.0 并撤销本条（保留历史，不删）。

## 2026-11-06 —— f39 统一终止语义 V1 契约冻结（cluster/root MAJOR 2.0.0 + state MINOR 1.2.0 + tree 1.0.0 不变；经 s0601，**人类 2026-11-05 chat 显式批准**）

> 授权链：人类 2026-11-05 最终裁决（终止 = 目标 + 所有仍在运行的下级 run；run 级统一；会话可续接/同 task_id 新 run 重激活；父 `waiting_children` 不阻塞 background；活动范围终止；root 统一记录）；s0601 上交 `f39-v1-cluster-actions-2.0.0-20261105`；W0 草案与验证 = `.trae/specs/f39-unified-termination/w0/**` + `test_reports/f39/w0/**`；执行 = Geass（落位证据 = `test_reports/f39/geass_landing_20261105/**`）。逐文件内容/影响/测试/回滚详见 [`schema/subagent/CHANGELOG.md`](subagent/CHANGELOG.md)。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/subagent/subagent_cluster_actions.schema.json` | 1.2.0 → **2.0.0（MAJOR）** | `TerminalRecord` 增 run 级字段：`targetRunId?`、`targetTurnId`、`targetTurnSource`、`affectedRuns[]`、`kernelOnlySessionIds[]`、`cascade[]`；新增 `RunAffectState`/`RunAffectCause`/`AffectedRun`/`CascadeEntry`/`TargetTurnSource`/`KernelAbortResponse`；`affected[]` 降为 session 投影；`scope=node` 产品退役（legacy 兼容保留）；共享 `TerminalCause` 不增 `cascade`/`hung` | f39 统一终止：一次调用一条聚合 run 级 record；连带终止可辨；核 `K_target` 权威；活动范围终止（target 空闲不 no-op 后代） | cherry main/preload/renderer、f27 集群树、f34 guard/root、U0 桥、`useClusterTreeActions`、`ReceiptDrawer`、契约测试 fixture、global stop、terminalFacts 7 点、Tabs/Topics usage |
| `schema/subagent/root_terminal_record.schema.json` | 1.0.0 → **2.0.0（MAJOR）** | `actor` 扩为 `guard\|human`；`state` 扩为 `cancelled\|failed`；`cause` 扩为 `RootTerminalCause={arbitrated,hung,timeout,human_terminated}`（不含 `cascade`）；新增 `targetRunId?`/`targetTurnId`/`targetTurnSource`/`affectedRuns[]`/`kernelOnlySessionIds[]`/`cascade[]`；`allOf` 钉死 actor→state/cause；root run 例外（根 run 只由 `targetRunId` 承载，不进入 `affectedRuns[]`） | 人类补裁 A（root 统一 `guard\|human`）+ human 全局停止纳入记录；旧 `human FORBIDDEN` 被推翻 | f34 根路径、global stop、f27 UI `TerminalRecordLike`、cherry main、`EurekaAgentService.rootTerminal.test.ts`、`clusterActionsContract.test.ts`、module12 `types.ts`/`NodeActionPanel`/`ReceiptDrawer` |
| `schema/subagent/subagent_state.schema.json` | 1.1.0 → **1.2.0（MINOR，additive）** | 新增 definitions `NodeActivity`（`running\|waiting_children\|completed\|terminal\|idle\|unknown`）与 `RunIncarnation`；新增可选只读顶层投影 `nodeActivity` / `runIncarnation`；`states` 仍 9、`baseStates` 5、`terminalStates` 4、`transitions` 12 条不变；`isRunning` 仍 `{spawning,running,settling}`；`waiting_children` 不进 run 状态机 | run 级可续接 + 父等待后代（activity-scoped，v12-v14 人类终裁）；ERRATA：终态不可逆仅对该 run，新 run = 新 incarnation | f27 `subagentState.ts`、module12 `state.ts`/`clusterTree.ts`/`rootPhase.ts`、M13、f34 guard、测试；消费者审计见 f39 spec §5.3.1 |
| `schema/subagent/subagent_tree.schema.json` | **1.0.0（不变）** | 仅文档/投影口径补注：节点 id = `sessionId`（全局唯一）；跨回合存在复用 `usageInstances` reuse 实例（`reuse:<origin>:<child>`）；不引入 occurrence 节点；`turnArchive` 0 交集不变量保留。**结构零改动** | 跨回合存在性用既有 usage 机制承载，不破坏 tree id 唯一性（v10 P0-1） | f27 树/归档、module12 tree/archive、测试；无结构变更 |

**契约测试**：JSON parse + Draft-07 meta 4/4；W0 fixtures 正例/反例（cluster 10 / root 10 / state 4 / tree 2）按落位 schema 复验通过；root 2.0.0 复验 38/38、`oneOf` 4/4、不漂移不变量 4/4 已由 W0 留证；落位后逐文件 SHA256 + 与 W0 draft 的“仅文档/`$ref` 文件名”差异对照通过。证据 = `test_reports/f39/geass_landing_20261105/validation.json`。

**回滚**：按 `test_reports/f39/geass_landing_20261105/pre_snapshot.json` 还原 4 个 subagent 契约到基线（cluster 1.2.0 / root 1.0.0 / state 1.1.0 / tree 1.0.0 无结构变化）并撤销本条；不得删除历史 CHANGELOG。详见落位证据 `ROLLBACK.md`。

## 2026-11-05 —— f34 G-5 `subagent_limits` 增补 `graceMs`/`confirmMs`（MINOR，additive，经 s0601，**人类 2026-11-05 chat 显式批准**）

> 授权链：人类 2026-11-05 对 f34 `C-f34-2` 的 G-5 选择 **B（走 s0601 补契约，而非登记可接受偏差）**；设计依据 = `.trae/specs/f34-subagent-hang-guard/ledger/B0_design.md` §1.2（`graceMs=30s`、`confirmMs=5s`）；s0601 上交 `f34-g5-subagent-limits-grace-confirm-20261105`；执行 = Geass。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `config_template/subagent_limits.schema.json` | 1.0.0 → **1.1.0（MINOR）** | `timeouts` 新增可选 `graceMs`（integer ≥0，default/annotation 30000；仲裁过渡窗）与 `confirmMs`（integer ≥0，default 5000；终止确认窗）；`defaults.timeouts` 同步新增 `graceMs`（const/default 30000）与 `confirmMs`（const/default 5000）。**不改**现有 `required`、枚举与既有字段 | f34 B0 设计要求 `graceMs/confirmMs` 可配置；G-5 选择 B 走 s0601 补契约，使 guard 按契约读取而非仅依赖内部常量 | config_template 消费者可读 `graceMs/confirmMs`；缺省由 `defaults` 补齐；旧配置不带这两个字段仍合法；f34 guard 适配 |

**契约测试**：JSON parse + Draft-07 meta；旧 1.0.0 载荷仍通过；新字段合法值通过、负值/非整数拒绝；`defaults.timeouts` 与 `timeouts` 默认值一致。证据 = `test_reports/f39/geass_landing_20261105/validation.json`。

**回滚**：还原 `public/config_template/subagent_limits.schema.json` 到 1.0.0（写前 SHA256 见 `test_reports/f39/geass_landing_20261105/pre_snapshot.json`）并撤销本条。

## 2026-11-05 —— URSL 撤销语义契约族首发（MINOR，经 s0601，**人类 2026-11-05 显式批准全部 10 个**）

> 授权链：人类 2026-11-05 裁「V-URSL-2 **A**：全部 10 个 schema 落 `public/schema/undo/**`；s0601 新契约族 1.0.0」；执行 = Geass。逐文件内容/影响/测试/回滚详见 [`schema/undo/CHANGELOG.md`](undo/CHANGELOG.md)。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/undo/`（新契约族，10 文件） | **1.0.0（全新增）** | 新增 `undo_intent` / `undo_plan` / `undo_receipt` / `blocked_outcome` / `recovery_intent` / `recovery_receipt` / `residual` / `restore_intent` / `restore_receipt` / `retention` 共 10 份 JSON Schema（Draft-07，`additionalProperties:false`）。结构真相源 = `.trae/specs/ursl-undo-semantics/contract/*.schema.json`（P4.1 模板）。相对源仅改：`$id` 前缀 → `https://eureka.agent/public/schema/undo/`（10/10）、`residual` 跨文件 `$ref`（3 处）、落位状态注记（`description`/`$comment`）；**结构与语义零变更** | URSL 撤销/灾难恢复/还原语义此前只有 spec 文档与 DTO，缺公共结构权威，下游无法合法引用（`AGENTS.md §4.12` 单一真相源）；`rules-3` 三层契约的可验证性与版本化要求 | **新增目录，零存量消费者、既有契约逐字节未变**。必须同步：URSL 编译器读取路径切换（模块3）/ F38 `cui.control` 结构投影 / F28 能力面 DTO / UI 收据（`out_of_scope` 单列）/ L0 契约测试纳入。可延后复核：TS 类型投影、模块级 AGENTS.md、`retention` 消费方（当前仅模块14 `retention.py` 投影）。**不改变** `cui.control/1.1.0`、F28 能力键、`subagent/**`（M13/f34） |

**契约测试**：JSON parse + Draft-07 meta 10/10；正例 fixtures 25/25 PASS；反例 fixtures 45/45 精确拒绝；红先证（harness 自造破损 schema 拒绝好载荷 + 落位前缀检查两跑制）PASS；restore/undo 分离、`OUT_OF_SCOPE`/`IN_SCOPE_UNRESOLVED` 双列、`priority`/`retention` 枚举均通过；既有 30 个契约文件 SHA256 写前/写后逐一致（本 `CHANGELOG.md` 为本批登记文件，仅追加本条）。

**回滚**：删除新增目录 `public/schema/undo/`（10 schema + 族 CHANGELOG）+ 撤销本条；既有文件无需还原；源模板与 fixtures 留在证据域供再次落位。

## 2026-11-04 —— f28 I4 能力语义投影契约首发（MINOR，经 s0601，**人类批准 + GN-004**）

> 授权链：人类 2026-11-04 裁「B 改 public 契约 + s0601」——模块0 不再直接 import 模块3 内部实现，改为只依赖 public 契约；2026-11-05 人类逐项批准 5 项契约要点（A 全按推荐）；送审包 = `test_reports/f28/i4_contract_20261104/**`（manifest / validation / red_first / BOUNDARY / ROLLBACK / ACCEPTANCE / ADAPTER / GN004_PACKAGE）；s0601 上交 `f28-i4-capability-semantics-20261104-r2`；执行 = Geass。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/capability/capability_semantics.schema.json` | **1.0.0（新增）** | 能力语义投影公共数据契约（draft-07，`additionalProperties:false`）：root `schemaVersion`（const 1.0.0）/ `semanticVersion`（semver）/ `keySource`（非空 opaque 指针）/ `count`（须 = 数组长度）/ `capabilities`（`minItems=maxItems=12`、`uniqueItems`）；item `capability`（小写点分 pattern）/ `idempotency`（6 值 enum：natural/convergent/replay/creative/terminal/local）/ `requiresTarget`（boolean）/ `eurekaSemantic`（非空）。**不枚举 12 个 capability id、不 const keySource/semanticVersion**（防与模块3 双源） | f28 I4 / 红线 5：模块0 直接 import 模块3 `capability_semantics`（C2 生产消费）属跨模块实现依赖；WP0 G-C1-1 条件闸门选择「改 public 契约」；`GET /api/capability/semantics` 需从内部形状提升为公共契约 | **新增（无既有公共消费者）**：模块3 新增生产者 `capability_semantics_projection.py` + 派生 artifact；模块0 新增消费者 `u0_capability_semantics_consumer.py`，桥删除 `_cap_semantics` import 并委托消费者；端点载荷 **additive** 新增 `schemaVersion`（旧消费者忽略未知字段兼容）；`semanticVersion` 仍 1.1.0；cherry 不消费该端点、零改动。**本契约只闭合能力语义路径**，`u0_capability_ledger → capability_keys` 等残余另批 |

**契约测试**：schema 自校验 1/1；fixture 16/16（2 正例 + 12 schema 反例精确 pointer + 2 消费者守卫反例）；生产者写 → schema → 消费者读回一致（12 项 / semanticVersion 1.1.0 / keySource 透传）；红先证 4/4；器械自检通过。证据 = `test_reports/f28/i4_contract_20261104/{validation.json,red_first.json,manifest.json,producer_projection.json,consumer_roundtrip.json}`。

**未做**：未改 `ide_panel/**` / `blackbox/**` / `subagent/**` / `kernel/**` / `anchor/**` / `governance_event_log/**`；未改 `public/interface_stub/**`；未引入跨文件 `$ref`；未改模块3 语义值 / `capability_keys`；未改 cherry。

**回滚**：删除新 schema + 家族 CHANGELOG + 生产者/artifact/消费者，恢复桥的模块3 import 与 C2 测试，撤销本条；详见送审包 `ROLLBACK.md`。

## 2026-11-04 —— f34 根会话语义 RootTerminalRecord（MINOR，经 s0601，**人类 2026-11-04 显式批准**）

> 授权链：人类 2026-11-04 chat「批准」+ 契约变更包 `.trae/documents/20261104_模块0_f34根会话语义特殊处理.md` §附；s0601 上交 `f34-root-terminal-record-1.2.0-20261104`；执行 = Geass。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/subagent/root_terminal_record.schema.json` | **1.0.0（新增）** | 新增 `RootTerminalRecord`（`scope=root` / `parentSessionId=null` / `actor=guard` / `state=failed` / `cause=arbitrated|hung|timeout`），复用 `TerminalEvidence` / `TerminalReasonCode`。 | eureka 根会话为一等会话（`parentSessionId=null` 合法）；M13 `TerminalRecord` 的 `parentSessionId` 必填非空、`scope∈{node,subtree}` 无法诚实表达根终止。 | 新增；guard / cherry 根仲裁路径消费；f27 人类 root 树终止仍 FORBIDDEN。 |
| `schema/subagent/subagent_cluster_actions.schema.json` | 1.1.0 → **1.2.0** | `ClusterTerminateResult.record` 扩为 `oneOf [TerminalRecord, RootTerminalRecord]`；**M13 `TerminalRecord` 逐字不变**。 | 同上；纯新增向后兼容。 | 旧 1.1.0 载荷仍合法；UI 消费 `record` 需容忍 `scope=root` / `parentSessionId=null`。 |

**契约测试**：JSON parse + Draft-07 meta 自校验；`oneOf` 判别（root vs node|subtree）；M13 子记录回归与定义逐字比对；证据 = `test_reports/f34/w1/root_semantics_20261104/geass_landing_20261104/validation.json`。

**回滚**：删除新增文件 + 还原 `ClusterTerminateResult.record`；快照 = `test_reports/f34/w1/root_semantics_20261104/geass_landing_20261104/pre/`。

## 2026-11-03 —— 移除旧扁平 governance_event_log 1.0.0（统一到家族子目录 1.1.0；人类授权 + Geass 执行）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/governance_event_log.schema.json`（根级扁平，旧） | 1.0.0 → **删除** | **删除**根级扁平旧契约 `public/schema/governance_event_log.schema.json`（sha256 `8492736f…`，2851 B）。唯一权威保留为 `schema/governance_event_log/governance_event_log.schema.json` 1.1.0（sha256 `1b9dfcdf…`，4962 B） | 双源隐患：同一契约两份文件。U1/U2/U3/U4/U5/U5'/U6 与 `tools/ledger_audit.py` 运行时已于 2026-11-03 切到家族子目录 1.1.0；`events.manifest.json` generation=232、`schema_sha=sha256:1b9dfcdf…`、`validate_manifest.ok=true`。人类 2026-11-03 显式授权删除根级扁平 1.0.0 | **删除旧扁平文件**；权威路径不变（家族子目录 1.1.0）；无运行时消费者受影响；证据 = `test_reports/f37/hsg/landing/flat_removal_20261103/` |

## 2026-11-03 —— f37 CH-HSG-1 checkpoint_ref/per_* 写入收敛 + id 严格化（MINOR + 同批迁移，经 s0601，人类批准 + GN-004）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/governance_event_log/governance_event_log.schema.json` | 1.0.0 -> **1.1.0** | ① 新增可选 `ref_kind ∈ {checkpoint, annotation, none}`（**不声明 default**；缺省 = 1.0.0 字面语义）+ 三条条件约束；② **`id` 新增 `format: uuid`（收紧）**；③ `$id` 改 URN `urn:eureka:governance-event-log:1.1.0`。**不改** event_type/source/closure_status 枚举与必填集 | ① U3 把 `per_*` 当 checkpoint_ref（205/940）；② 空 ref 语义不明（1,032 = 995 + 37）；③ 生产 id 存在 32hex（915）/`evt_*`（13），人类裁「严格 uuid + 迁移」 | **MINOR（新增可选字段）+ 同批数据迁移**：928 行 id 迁移（uuid5，sidecar 映射）；**manifest 同窗口重建**；U1/U3/U2 写侧/投影适配；旧行在 `ref_kind` 维度保持合法 |

**数据迁移（同批，已完成）**：`events.jsonl` 10,311 行；928 行 id 改写（32hex 915 + `evt_*` 13）；其余 9,383 行逐字节不变；迁移后严格 uuid 校验 10,311/10,311 通过；`events.manifest.json` generation 203→**204**，`validate_manifest.ok=true`，B7 `_integrity_gate=ok`。证据 = `test_reports/f37/hsg/ch1/{migration/EXECUTION.json,migration/POSTCHECK_EXECUTION.json}`。

**契约测试**：schema 自校验；fixture 4 合法 + 7 非法（精确 pointer）；真账本 10,311/10,311；红先证 2/2（契约）+ 3/3（迁移）+ 2/2（post-check 自检）。证据 = `test_reports/f37/hsg/ch1/submission/{validation.json,red_first.json}`。

**回滚**：schema 回 1.0.0；账本按备份还原或反向映射；**manifest 同步还原/重建**；映射表归档。

## 2026-11-02 —— f37 CH-HSG-2 anchor/v1 + signal + adapter 首发（MINOR，经 s0601，**人类批准 + GN-004**）

> 授权链：人类 2026-11-02 批（CH-HSG-2 落位批准）+ GN-004 审查结论；送审包 = `test_reports/f37/hsg/ch2/submission/**`（manifest / validation / red_first / BOUNDARY / ROLLBACK / ACCEPTANCE）。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/anchor/anchor.schema.json` | **1.0.0（新增）** | 文档级 `anchor` 块契约：顶层 `schema/scope/claims`；claim 14 必填字段；6 类 claim_type、9 种生命周期、4 种 provenance、5 种 authority.kind、5 种 subject.kind；`additionalProperties:false`；显式拒绝 notary 派生字段（`basis_key/content_hash/created_at/updated_at/closed_at/anchor_root`）。**结构上与 H-01 draft 等价**（仅 `$id/title/$comment` 不同） | L1 声明层缺公共契约；H-01 只在 `test_reports/**` 草案区，下游无法合法引用（§4.12 单一真相源） | **新增（无存量消费者）**：模块13 `adapters/anchor_v1.py:SCHEMA_REL` 切公共路径（一行）；H-01/H-02 行为不变；H-14 44 篇文档零改动 |
| `schema/anchor/anchor_evidence.schema.json` | **1.0.0（新增）** | 单条证据引用 `{kind, ref, hash}`：6 类 kind、ref ≤1000、hash `^sha256:[0-9a-f]{64}$`；`witness` 为求值期派生、不入盘；空证据只能 unbacked | 证据引用需独立可复用契约（提取器/UI/notary 输入） | 新增；无存量消费者 |
| `schema/anchor/anchor_scope.schema.json` | **1.0.0（新增）** | scope 注册表结构：`scope_string_form`（grammar/canonical_forms/rules/normalization/match_semantics）+ `scopes[]` 12 字段 + H-04 元数据块核心键；**不枚举 scope**（L-02 读注册表，数据仍在 `modules/模块13/core/scopes.yaml`） | L-02 真相源需结构契约；契约层不得复制 14 个 scope 枚举 | 新增；`scopes.yaml` 回放通过（14 scope / 30 可接受名）；H-02/H-08 读 YAML 不变 |
| `schema/anchor/inconsistency.schema.json` | **1.0.0（新增）** | 冲突记录：`claims[] ≥2`、kind 4 值、severity 3 值、status 3 值、resolution 4 值；`resolved ⇒ resolution` 必填、`open/muted ⇒ resolution` 禁止 | 「冲突是一等状态、不静默选边」（spec §4.5）此前无可持久化契约 | 新增；无存量消费者 |
| `schema/anchor/signal.schema.json` | **1.0.0（新增）** | push/pull 双模信封：push 必填 `boundary/at/ok/status/cards/remaining/root`；pull 必填 `view/depth/graph`；**每张 card 无条件必填 `meaning+action`**（I9）；`root` 强制 sha256；`graph` 计数钉死、节点/边允许附加 | H-09 push/pull 已成事实接口，但只有样本 JSON 无契约 | 新增；h09 push/pull 样本回放通过；模块6/UI 可直引 |
| `schema/anchor/anchor_adapter.interface.json` | **1.0.0（新增）** | 适配器声明：`layer ∈ L0..L3`、`determinism`、`claim_type_allowed[]`、`can_affect_closure`、`predicate_checks[]`；**L2/L3 & heuristic/llm ⇒ can_affect_closure=false** | spec §5.3「L2/L3 只提案」此前仅文档/代码分支，无契约约束 | 新增；无存量消费者 |

**契约测试**：6 schema 自校验 6/6；fixture 合法 12/12 通过、非法 12/12 精确 pointer 拒绝；真实产物回放 3/3（h09 push、h09 pull、live scopes.yaml）；H-01 草案结构等价；反事实红先证 3/3。证据 = `test_reports/f37/hsg/ch2/submission/{validation.json,red_first.json,manifest.json}`。

**未做**：未改 `host_protocol` / `ide_panel/**` / `subagent/**`；未提升 `hsg-ui-snapshot/v1`；未引入跨文件 `$ref`。

**回滚**：删除 6 文件并撤销本条即可（全新增、零消费者）；详见送审包 `ROLLBACK.md`。

## 2026-11-01 —— f26 三档档位扩展（MINOR，经 s0601，**人类批#2 直接授权、批准**）

> 授权链：人类 2026-11-01 批#2 裁决「V3 契约签发 = **直接授权、批准**，由 Geass 按 `20261101_模块0_W0_CONTRACT_V3V4V2决策包.md §2.1.1` 落地 A/B/C/D 四文件」（留痕 = `.trae/documents/20261101_模块0_S5W1启动与批2裁决.md §二 #1`）；决策包 §2.1.7 `V3-1 ~ V3-10` 全部 A 批准。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `config_template/governance_mode_preset.schema.json` | 1.0.0 → **1.1.0** | **逐项具名变更**：① `modes.properties` 新增 `"指挥档": {"$ref": "#/definitions/mode_preset"}`；② `defaults.active_mode.enum` `["常规档","狂奔档"]` → **`["常规档","指挥档","狂奔档"]`**（`default` 保持 `"常规档"` 不变）；③ `mode_preset.properties` 新增可选属性 **`self_compaction_exposed`**（boolean，`default: false`，描述写明「缺失按 false，`load_preset` 须归一」——JSON Schema 的 `default` 仅注解、validate 不填值）；④ **`modes.required = ["常规档","指挥档","狂奔档"]`（收紧校验）**；⑤ 头部 `@version` 1.0.0 → **1.1.0** + 三档说明一句（贤者=常规档 / 指挥=指挥档 / 疯狂=狂奔档）。**不动**：`mode_preset.required`（仍 6 字段）、`mode_preset.additionalProperties: false`、`permission_default` 枚举（allow/ask/deny）、`review_court_active` 语义（三档恒 true） | 人类 D4=A「指挥档」裁决；f26 三档体系（贤者/指挥/疯狂）须由契约承载——否则 `active_mode="指挥档"` 被 enum 拒绝、WP3 自压缩门控无契约承载、f26-C1/C4/C9 不可机判（决策包 §2.1.1 A1–A7 / §2.1.2 G1–G11） | **MINOR（新增可选字段 + 新增接口方法）→ 通知依赖模块，不阻断**：U7 零实现 / 零消费者 / 零 Mock / 零测试（决策包 B6 取证），本批无存量适配。**含一处收紧**：④ `modes.required` 使旧两档配置不再合法——**版本裁量理由**：`modes.required` 属收紧校验（rules-3 §六 语义偏 MAJOR），因**零存量消费者**且模板与真值源同批更新，按 **MINOR** 处理并在此显式声明。**迁移指引**：配置实例须补齐 `指挥档` 块（值见 `config_template/governance_mode_preset.presets.json`）。改前 SHA-256 = `F5FDDB6DCBDB33D472A7BAAF1A96128640A06E11BEFA76DE3826EE4F938932C7`（3389 B） |
| `interface_stub/U7_mode_configurator.pyi` | 1.0.0 → **1.1.0** | **逐项具名变更**：① 新增 `def self_compaction_gate(mode_name: str) -> bool:`（docstring：常规档 False / 指挥档 True / 狂奔档 True；未定义档抛 `PresetNotFoundError`）；② `U3Strategy` 新增 `auto_continue: bool` 与 `review_court_active: bool`；③ `RulesetPreset` 新增第 7 字段 `self_compaction_exposed: bool`（docstring 写明配置缺失该键时 `load_preset` 归一为 `False`；与 schema `mode_preset.properties` 7 键对齐）；④ `load_preset` 示例档名补 `"指挥档"`。**不动**：`load_preset` / `compile_to_u3_strategy` 签名、`PresetNotFoundError` / `PresetCompileError`、`RulesetPreset` 原 6 字段 | 同上（D4=A）；`.pyi` 头部已声明与 schema `mode_preset` 对齐，schema 增属性而类型不增会形成契约内自相矛盾（决策包 G6），且 WP3 门控与 C9 编译产物断言需要接口承载（G2/G3） | **MINOR（新增接口方法 + 新增字段）→ 通知依赖模块，不阻断**：U7 零消费者（B6）。**注**：`auto_continue` / `review_court_active` 当前在 U3/核侧**无消费方**（取证 0 命中），仅契约声明；若 WP2 刺探确认无对位实现 → 属 S3 缺口、S5 不补，C3/C9 相应项记 `未闭合`。改前 SHA-256 = `60BE4EF4E331924E886F7EDB7BF01B23F688661109EBCCE39C360F6378B186FC`（1608 B） |
| `config_template/governance_mode_preset.presets.json` | **1.0.0（新增）** | 三档内置实例真值源（`{version:"1.0.0", modes:{常规档,指挥档,狂奔档}, defaults:{active_mode:"常规档"}}`），字段值严格取决策包 §2.1.3 冻结表：常规档 `{ec7_enabled:true, permission_default:"ask", auto_continue:false, review_court_active:true, self_compaction_exposed:false}` / 指挥档 `{true, "allow", true, true, true}` / 狂奔档 `{false, "allow", true, true, true}`。由同目录 schema 1.1.0 自校验（`presets.json ⊂ schema`，jsonschema.validate 通过） | 现状 `public/config_template/` 只有 schema、无任何 preset 实例（决策包 B12）→「三档字段值正确」（f26-C1 / 验收 T7）只能与实现同源比对，EC-3 独立性不足；本文件使期望值成为独立可取用的冻结件（V3-8=A） | **新增孤立文件（无既有消费方）**：f26-C1 由此可机判（与 §2.1.3 表逐字段比对）；回滚 = 删除本文件即回到「无真值源」现状，A/B/C 不受影响 |

**变更适配登记（C-2 五类影响面 / C-3 三级分级，供下游同步使用）**

- **必须立即阻断**：V3 未签发时 f28 顺延 f26 冻结（`s5-finalization/topology.md §15.3`）——本批签发即解除。
- **必须同步更新**：`modules/模块7_档位配置器`（WP1，消费 `self_compaction_gate` / `RulesetPreset` 第 7 字段 / `U3Strategy` 两字段）；`modules/模块3` 档位策略应用点（WP2）；cherry 三档 UI（WP5：`pages/home/Inputbar/tools/permissionModeTool.tsx`、`components/Popups/agent/AgentModal.tsx`、`config/agent.ts`、i18n）；提示词段（WP3 / WP9）。
- **可延后复核**：ruleset preset 其它消费者（**当前 0 个**）；Mock 重生成（**当前 0 份**）；f24 基线是否纳入 U7 契约测试；`auto_continue` / `review_court_active` 的 U3/核消费方（**当前 0 命中**）。
- **映射落点**（V3-10=A）：`契约键 ↔ UI 语义名` 唯一映射表落 `modules/模块7_档位配置器`（`DISPLAY_TO_PRESET`）；i18n 只存显示文案；渲染层不得第二套。

**历史缺陷补记（C2）**：`interface_stub/U7_mode_configurator.pyi` 的 **2026-08-05 GN-004 T3 字段对齐**（本文件下方 `## 2026-08-05 —— GN-004 T3 审查修正（PATCH）` 段）**实际未升版**——该文件因此存在**两条均为 1.0.0** 的记录（字段对齐段 + 初始版本段）。本次三档扩展顺带升版至 **1.1.0** 并在此注明；**不追改旧条目**（原文保真）。

**配套落盘**：改前快照（三份现存文件 sha256 + 字节数，`presets.json` 记「不存在→创建」）= `test_reports/f26/wp0_contract/presnap_sha256.json`；改后快照 = `test_reports/f26/wp0_contract/post_sha256.json`；自校验输出与逐文件 hash/回滚步骤/偏差清单 = `test_reports/f26/wp0_contract/WRITE_REPORT.md`。改前 `CHANGELOG.md` SHA-256 = `3C9555A02111DBCB8C235769A07266DFE619DEF29DB3EDEF3E440F83BD6229AF`（43689 B）。

## 2026-10-06 —— F21 B1 多终端 invocation_id 补口（MINOR，经 s0601，**人类已显式授权**「契约授权」）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/ide_panel/types.schema.json` | 1.0.0 → **1.1.0** | **新增可选属性 `invocation_id`（string, minLength 1，纯新增向后兼容）**：`TerminalStreamEventStart` / `TerminalStreamEventDelta` / `TerminalStreamEventEnd` 三态帧各带——语义 = bash 工具调用标识（=桥接 callID，一次 tool call 唯一；缺省=旧帧/异常路径）；`$comment` @version 同步；TerminalStreamEvent 顶层 description 补 1.1.0 注记。**frames.schema.json / ipc.schema.json 零变更**（前者经 $ref 承接 TerminalStreamEvent 三态定义，无副本字段） | F21 B1 多终端「标签页」方案实施（人类 2026-10-06 终裁：契约授权 ✓ / B1 会话分组+调用级 tab ✓ / 否决分屏）。既有聚合粒度 (session_id, command) 下同会话重跑同命令（反复 `npm test` 是常态）两次调用折叠为一块——不满足「每次 bash 调用一个独立终端实例」硬要求；callID 已于 cherry 聚合器 `traceAggregator.ts:166` 提取（bashCommands 记忆用）但 `emitTerminal` 最后一跳丢弃 | **MINOR（新增可选字段）→ 通知依赖模块，不阻断**：本轮同步 = 模块8 `src/types.ts` 投影 + `dist/` 重建（cherry 主进程/preload 经 `@ide-panel/governance` 消费）+ cherry `traceAggregator.ts` emitTerminal 三态透传 + 契约测试 `idePanelContract.test.ts` 正例 +3/负例 +2（61→66 项）+ 聚合器测试透传用例。**向后兼容确认**：旧 1.0.0 帧（无该键）依旧合法（optional）；旧端点不产该键零影响；附加约束 `additionalProperties:false` 下新字段为显式白名单项。改前 SHA256：`types.schema.json=50DE2198F1D2D4862440E1A56C1CE53A798405B3D51412CE5BC1D784F4B856C7`（全量改前快照 = `test_reports/f21/b1/presnap_sha256.json`）。留痕 = `.trae/documents/20261006_模块8_多终端标签页与invocation契约.md` |

## 2026-09-29 —— f13 T9-K/E22 裁决路由字段 advisory（MINOR，经 s0601，**人类 D12 卡面 + T9 预授权**）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `config_template/governance_submission.schema.json` | 2.0.0 → **2.1.0** | **新增**：`submission_type` 枚举追加第四值 `advisory`（咨询型）；新增可选属性 `advisory`（advisory_payload：`bind_agent` enum [Geass/Homura/GN-004] 单值——缺省=悬空仅裁决留痕并回传主线程；提供=绑定，人类批准后直拉该治理族）；新增可选属性 `skip_human_review`（boolean 缺省 false，免裁决通路标志：统一经 Madoka 校验/留痕/路由但跳过人类裁决）；`allOf` 新增硬约束（contract 型携带 skip_human_review=true → `then:false` 信封层拒绝——Geass 必经裁决）；@version 描述同步 | 人类 D12 设计决策卡（2026-09-28 四轮裁决逐项定案，卡面全文 = `ledger/33` §九.2）：裁决载体被契约强制二分（contract/anchor/GN-004 全部「批准→直调」），缺「非治理族通用裁决态」载体——核心是人机协同与意图对齐：裁决为准确率、直拉为效率、不处处设绊；授权链 = D12 卡面 + 人类 2026-09-28 预授权「T9已批准…直至T9完全闭合…无需额外请示」+ 2026-09-29 E22 启动呈递被跳过按预授权继续 | **MINOR（新增枚举值+可选字段）→ 通知依赖模块，不阻断**：既有 contract/anchor/GN-004 信封（不带新字段）校验行为不变（add-only）；本批同步 = 模块3 `madoka_orchestrator.py`（advisory 路由 record/dispatch 分支 + `is_human_review_required` + bind_agent 超集透传）+ `submission_store.py`（record_finalized 终态事件，仅 advisory 合法）+ 模块0 `u0_governance_consumer.py`（record 留痕回传 + 免裁决通路入口）；渲染层裁决中心三类呈现（advisory 悬空/绑定/普通）。**零影响确认**：模块6 U6 网关（advisory 仍经 source=governance_submission 分形，接口面零变化）/ 模块5 U5（detect_trigger 只认 GN-004）/ pre_generated_mock、global_mock、AGENTS.md（零引用）。**可延后（MINOR 通知）**：仓外工具层 `~/.config/opencode/tool/governance_submit.ts` zod enum 适配（旧工具提交 advisory 会被工具侧拒，主进程端点/直调不受影响）。改前 MD5：`schema=15B6E094524707AB57FF365C8887F6C2` / `pyi=D3F6027626C32E52F0BFF8C9583AD061`（快照 = `.trae/documents/f13-infra-sweep/evidence/T9K/public_snapshot/`）。留痕 = `.trae/documents/20260929_模块0_E22裁决路由字段.md` |
| `interface_stub/U6_human_signal_gateway.pyi` | 2.0.0 → **2.1.0** | 头部注释登记（接口面零变化）：advisory 上交仍经 question_card source=governance_submission 分形投递（submission_id 非空）；SubmissionQuestion 超集字段（submission_type/bind_agent）按 2.0.0 超集语义透传 | 同上（D12 E22）：submission_type 权威载体在 governance_submission.schema.json，pyi 仅登记路由侧语义，防止下游误读「U6 source 需第三分形」 | **MINOR（注释登记，签名/类型/异常零变更）→ 记录即可**：模块6 `u6_human_signal_gateway.py` 零改动（`_validate_question` 宽容超集字段）；渲染层 u6Signal/u6Decision 零改动 |

## 2026-09-21 —— f9 黑盒支线 snapshot 新增活动直方图节（MINOR，经 s0601，**人类已显式授权**）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/blackbox/snapshot.schema.json` | 1.1.0 → **1.2.0** | **新增可选节 `activityHistogram`（纯新增向后兼容）**：`bucketMs`（桶宽，面板刻度 10s）+ `buckets`（≤30 桶，每桶 `{startMs, total, bySource}`；bySource 键词表 = kernel/watcher/governance/gate/session）；`meta.schemaVersion` const 1.1.0→1.2.0；`$comment` @version 同步。**其余各区零变更；activityHistogram 不入 required（旧帧缺失合法，渲染层如实回落）** | blackbox 修正调优轮实测问题③（人类 2026-09-21 首轮裁决批准「独立直方图+契约 MINOR」）：TIMELINE 原从 eventTail 末 200 行反推直方图——事件 >20/s 时 200 行全落 ~5s → **恒一根柱**；稀疏时多数在 5min 窗外 → 全空。结构性错配 = 拿被驱逐的行缓冲当时间直方图输入。根治 = orchestrator 维护独立滚动直方图（按底层发生数计数：每 delta/每 watcher 帧/每行事件各 +1），与缓冲驱逐彻底解耦 | **MINOR（新增可选字段）→ 通知依赖模块，不阻断**：模块10 collector/types.ts 投影 + orchestrator 直方图累积与快照携带 + panelModel projectTimeline 改读直方图（旧帧回落保留）+ BlackboxPanel tooltip 分源（本轮同步）；契约测试版本钉与 activityHistogram 正负例跟随。改前 SHA256：`snapshot.schema.json=B414D7C16B8E8DC3B70107C330A3E251FA40607DB3B7AD838AA33FFB7A4DDDC0`。留痕 = `.trae/documents/20260921_模块10_事件流与面板四区归因分析.md` |

## 2026-09-20 —— f9 黑盒支线 snapshot sessionRing 活跃分层有界化（MINOR，经 s0601，**人类已显式授权**）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/blackbox/snapshot.schema.json` | 1.0.0 → **1.1.0** | `sessionRing` **新增三个可选整数字段（纯新增向后兼容）**：`totalCount`（全量会话总数）/ `activeCount`（A 层在跑全量计数，面板「N 运行」改由它承载）/ `omittedCount`（窗口截断未入帧数，>0 时面板须显式「显示 X/共 Y」）；`sessions` 字段描述修订：全量 → **活跃分层有界视图**（A 在跑全带上界 64+溢出计数 / B 余温 ≤16（5min 窗）/ C 沉睡按最近活动倒序补足总窗 30）；`meta.schemaVersion` const 1.0.0→1.1.0；`$comment` @version 同步。**其余区（processBus/chainLine/moduleMatrix/governance/eventTail/selfState）与 sessions 条目结构零变更** | T8 实机窗口发现设计跑偏信号「持续超 8KB 帧预算」：取证（一次性分区插桩，同 frameBytes 口径）实锤 = **sessionRing 无界增长**——176 条历史会话吃 23,245B 占帧 90.5%（total 25,693B ≈ 预算 3.1 倍，事件窗裁空仍超）。根因 = 实现语义（全量罗列）偏离设计原意（「正在活跃的会话处于什么状态」）；随使用增长任何固定预算必被击穿。人类 2026-09-20 裁决：8KB 哨兵不动，修内容无界——活跃过滤+有界+少量 idle，计数=全量真相、行=窗口视图（面向未来大规模多 agent 并行） | **MINOR（新增可选字段）→ 通知依赖模块，不阻断**：模块10 shared 投影类型 + orchestrator buildSessionRing 分层有界实现 + panelModel/BlackboxPanel 计数改源与「X/共 Y」呈现（本轮同步）；cherry `services/blackbox/` listGateSessions 投影补 `updated_at`（add-only）+ 预算裁剪序列扩至 sessionRing（结构性保险）；契约测试 `tests/contract/blackbox/test_blackbox_contract.py` 版本钉与 R2 用例跟随（钉死强度不变）。改前 SHA256：`snapshot.schema.json=7DEFD940…67B452` / `CHANGELOG.md=01D82D32…B8FADF`。留痕 = `.trae/documents/20260920_模块10_黑盒快照帧超预算归因.md` |

## 2026-09-18 —— f9 黑盒支线 ipc 追加面板可见性通道（MINOR，经 s0601，**人类已显式授权**）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/blackbox/ipc.schema.json` | 1.0.0 → **1.1.0** | **新增 invoke handler `blackbox:panelVisibility`**（纯新增向后兼容）：channel 枚举 2→3；request 新增 `open`（boolean，面板开/关上报）；response 新增 `applied`（boolean）；$comment @version 同步。**既有 2 handler（getSnapshot/exportDiagnostics）+ 4 推送通道 + 4 错误码零变更** | P0 冻结漏项（T4 设计核查发现）：融合稿 §九 节拍层级③要求「面板收起→面板专属探针停采」，这要求主进程知晓面板开/关；而渲染层订阅推送是渲染层本地动作，主进程不可见，P0 契约未留上报通道。人类 2026-09-18 裁决批准 MINOR 修订（选项 A） | **MINOR（新增接口方法）→ 通知依赖模块，不阻断**：T4 cherry 运行时（services/blackbox/）落地 handler 与 tier③ 采样闸门；T6 面板挂载/卸载时调用；契约测试 R4 通道枚举钉断言跟随（钉死强度不变）。留痕 = `.trae/documents/20260918_模块10_cherry主进程探针层.md` |

## 2026-09-18 —— f9 黑盒支线 probes N6 取数 API 等效替代（PATCH，经 s0601，**人类已显式授权**）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/blackbox/probes.schema.json` | 1.0.0 → **1.0.1** | `version` const 1.0.0→1.0.1；`$comment` @version 标注 PATCH 事由与授权留痕。**结构/判定规则/阈值/枚举零变更** | 融合稿 §十二 #11 核实落地（T4 第一件事，Electron 41.2.1 实测）：N6 原定取数 API `getProcessMemoryInfo`（app/webContents 两级）已被 Electron 移除（实测均 `undefined`）；人类 2026-09-18 裁决「等效替代 + 契约 PATCH」（选项 A） | **PATCH（字段描述修正）→ 记录即可**：模块10 `src/shared/probesRegistry.ts` 投影同步（REGISTRY_VERSION 1.0.1 + N6 target 文本）；契约测试钉层两处版本断言跟随（钉死强度不变）；T4 cherry 探针层按新口径实现 |
| `schema/blackbox/probes.registry.json` | 1.0.0 → **1.0.1** | N6 `target` 描述文本：`webContents + getProcessMemoryInfo + render-process-gone` → `webContents.isDestroyed/isLoading + render-process-gone + getOSProcessId→app.getAppMetrics pid 对账内存读数`（替代链已实测：getAppMetrics 出 Tab 进程内存三键、getOSProcessId 对账成功 workingSetSize=70020KB）；`version` → 1.0.1。**其余 8 探针条目/链段/阈值/判定映射/呈现契约零变更** | 同上（#11） | 同上 |

配套落盘：变更文档 `.trae/documents/20260918_模块10_cherry主进程探针层.md`（含 #11 实测证据表与改前 SHA256 基线）；契约测试 `tests/contract/blackbox/test_blackbox_contract.py` 版本钉断言随 PATCH 跟随（1.0.0→1.0.1，钉死强度不变）。

## 2026-09-18 —— f9 黑盒支线 P0 契约首冻（新增 4 份，经 s0201，人类 P0 [V] 四项裁决前置）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/blackbox/probes.schema.json` | **1.0.0（新增）** | 探针清单契约：9 探针 id 枚举（N1–N7 补口/新增 + KRL-HEALTH/WCH-HEARTBEAT 既有真相源显式声明）；Probe 九必填字段（id/target/kind/timeoutMs/enabledWhen/phase/chainSegment/verdictRules/cadenceTier）；chainSegments 钉死生命链 5 段成员/次序/探针来源/入链判据（J1/J3）；三阈值冻结（T_min=1200ms / T_idle=10000ms / T_path_ok=1500ms）+ calibration 标定依据三键；verdictRuleSet 冻结六条判定映射（tcp_refused→FAILED 等）且映射对由 rules 数组级 allOf/contains 机械化钉死（GN-004 O-3 补强）；**实例层钉死（O2-B，人类裁决 P0 补强）**：probes 九条端点/超时/phase/链位/节拍层级逐字段 const + chainSegments positional items 按位钉死空间序；structuralWhitelist 三类白名单 + 约束；presentation（compress 值域 + absent 呈现 + chainLine 两态）；multiInstance 一句话定义 | f9 黑盒支线 P0 契约冻结（spec `.trae/specs/f9-blackbox/` 人类 2026-09-18 批准启动）；人类 P0 [V] 裁决：#4 ABSENT 呈现（实心点+「不适用」，融合稿 §2.1 已修订）/ #5 判定规则契约化采纳 / #9 隐私口径（路径留末段、提示词不出、导出脱敏进度反馈）/ #17 多实例语义（主窗口为准、多实例取最近活跃+tooltip 标注）；#15 白名单收紧落盘；O2-B 实例层钉死（人类裁决，否决"由 T3 承接"默认路径）。留痕 = spec §八之一 | **新增契约目录（无既有消费方破坏）**：首批消费方 = P1 桥接补口（N1–N4 端点契约字段）/ P2 模块10 shared/ 投影 / P3 cherry 主进程探针层；任何新增探针须先在本契约声明判定口径 |
| `schema/blackbox/probes.registry.json` | **1.0.0（新增）** | 探针注册表权威实例：9 探针完整条目（N1↔`/healthz`↔300ms↔链位3 等逐探针绑定）+ 链段次序实例（APP→KRL→BRG→RND→WCH 按位钉死）+ 三阈值与标定依据 + 六条判定映射 + presentation/白名单/多实例定义——T3 模块10 shared/ 投影的唯一数据源 | 同上（O2-B 裁决的实体承载：空间序与逐探针绑定在契约层机械化，不再仅文档层冻结） | 同上 |
| `schema/blackbox/snapshot.schema.json` | **1.0.0（新增）** | 真相快照契约：meta（含 dist md5 指纹对）/ processBus 固定 6 行（五态 + asOf + enabledWhen）/ chainLine（PULSE AGE + 两态 + 阈值快照）/ sessionRing（7 态 + 归属）/ moduleMatrix（11 格五态 + 自报制时间戳 + null+reason 降级）/ governance（待裁决计数 + 摘要隐私口径）/ eventTail（seq 游标 + channelAlive + 2000 行有界）/ selfState（OFFLINE 徽记依据） | 同上（面板五区与导出的数据真相源；每值带 asOf 时刻自证） | 同上 |
| `schema/blackbox/frames.schema.json` | **1.0.0（新增）** | main→renderer 三推送帧：snapshot（电平，变化才推，面板专属）/ pulse（不可见节拍，恒 500ms，不驱动画）/ chain（链层帧，5 节点态 + 链线形态，订阅常驻）；SnapshotFrame 跨文件 $ref 投影 snapshot.schema.json | 同上（节拍三层级 §九 的契约承载） | 同上 |
| `schema/blackbox/ipc.schema.json` | **1.0.0（新增）** | blackbox: 命名空间：invoke handler 2（getSnapshot / exportDiagnostics，含 redaction 脱敏声明双 const）+ 推送通道 4（snapshot/pulse/chain + export-progress 导出脱敏进度 sanitizing→sanitized→exported，一次性事件驱动）+ 错误码全集 4（BLACKBOX_INVALID_PAYLOAD/PROBE_UNREACHABLE/EXPORT_FAILED/UNKNOWN_CHANNEL）；沿用 ide_panel 先例无 .pyi | 同上（#9/#19 裁决的 IPC 承载） | 同上 |

配套落盘：契约测试 `tests/contract/blackbox/test_blackbox_contract.py`（pytest + jsonschema，**49 用例** = R1 probes 结构 8 + R1 映射钉死 9 + R1 实例钉死 11 + R2 snapshot 正负例 9 + R3 frames 5 + R4 ipc 4 + R5 跨契约一致 3，2026-09-18 实跑 **49/49** 全绿；rubric 五条 R1–R5 见测试文件头注释；先红 11 例（$id 带子目录前缀致 $ref 错位）→ 修正后转绿；GN-004 P0 第 1 轮阻断项 B-2/O-3 修正新增 9 用例、人类 O2-B 裁决实例层钉死新增 9 用例、GN-004 第 3 轮 O3-C 补齐 N2–N4 enabledWhen 与 N3/N4 T_idle 钉死新增 2 用例——计数三次更正 29→38→47→49）；变更文档 `.trae/documents/20260918_模块10_f9黑盒契约冻结.md`；`工程目录拓扑.md` v4 + 治理区隔第三域登记同步。

## 2026-09-11 —— F7 支线 协议补口（MINOR，经 s0601，**人类已授权** + GN-004 审查前置）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/ide_panel/host_protocol.schema.json` | 1.0.0 → **1.1.0** | **新增 2 条主→子消息 + 3 个定义（纯新增向后兼容）**：`seed-fingerprint`（载荷 `{path}`，面板打开文件 readFile 首载 → 宿主建指纹基线并纳入复验兴趣集）、`expect-write`（载荷 `{path}`，面板自身写盘 saveFile 前登记预期写 → 窗口内该路径首个 fs-event 被吸收，防自身重建回环）；新增定义 `FilePath` / `SeedFingerprintPayload` / `ExpectWritePayload`；方向约定 14 型 → **16 型**（主→子 6 → 8，子→主 8 不变）；`$comment` @version 与冻结态描述对齐（1.0.0 V0.5 冻结 2026-09-11）；错误码枚举（3）/既有 14 型/字段/既有三 schema **零变更**。两条新消息的 `ack(ok=true)` 语义 = 登记已受理（best-effort，非「已生效」） | F7 支线 Q2 裁决（协议升格 `public/schema`）时 V0.5 冻结的 14 型**遗漏**了 v1 设计原本列入的 `seed`/`expectWrite` 两条内部协议消息（v1 §81/§99）；缺口导致跨进程形态下 `FileViewGuard.seedFingerprint`（readFile 建基线唯一入口）与 `InterestRevalidator` 兴趣集（= 面板打开文件路径集）无通道可达 → 面板打开文件被外部改动不出帧、α 复验地板空转，违反 spec「watcher 四职责零收窄 R1-R4」。人类 2026-09-11 授权「补契约再开工」 | **MINOR（新增消息类型 + 新增定义）→ 通知依赖方，不阻断**：模块9 `src/shared/protocol.ts` 投影 + `src/host/hostRuntime.ts` 承接（本轮同步）；cherry 侧发送方（`seed-fingerprint`/`expect-write` 发送）与 `pipelineOps` 真实实现（guard + InterestRevalidator 装配）= **G-5**；旧 1.0.0 对端收新消息 → `IDE_PANEL_HOST_UNKNOWN_TYPE` 显式拒绝 + 降级 InProcessHost（无静默漂移） |

配套落盘：契约测试 `tests/contract/ide_panel/test_host_protocol_contract.py`（rubric R1/R5 扩面至 16 型 + 版本 1.1.0）+ 模块9 `src/shared/__tests__/protocol.contract.test.ts`（16 型逐字对账 + 编解码回环 + 非法双拒绝）；变更文档 `.trae/documents/20260911_模块0_F7协议补口.md`。

## 2026-09-11 —— F7 支线 G-0 host_protocol 契约草案登记（新增，走 s0601 流程，**草案态——待 GN-004 审查 + 人类 V0.5 批准后方冻结**）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/ide_panel/host_protocol.schema.json` | **1.0.0（新增，草案态）** | ide_panel 族新增 host_protocol.schema.json（**MINOR，纯新增向后兼容，自 1.0.0 起冻结**——冻结生效以 V0.5 双重闸门通过为准）；**既有 schema 零变更**。内容：F7 主↔监视宿主进程（模块9 host，utilityProcess）MessagePort 协议 14 消息双向面——主→子 6（watch-roots/unwatch-roots/config/heartbeat-ack/recover-request/shutdown）+ 子→主 8（frame-batch/heartbeat/seq-gap/fingerprint-mirror/fault-report/engine-self-check/recover-report/ack）；统一信封 {version,type,id,payload}；frame-batch 内帧 $ref 投影既有 frames.schema.json FsEventFrame（零复制零改形）；错误码全集 3（IDE_PANEL_HOST_INVALID_PAYLOAD/UNKNOWN_TYPE/VERSION_INCOMPATIBLE，ide_panel 族命名风格）；崩溃签名 3221226505 字段（fault-report.exitCode，crash-signature 条件必填）；config 7 字段全带契约默认值（backend 钉死 parcel-windows / ignoreMode cpp-glob / 8 条 ignoreGlobs / 窗口常量默认值与 clocks.ts 标定对齐） | F7 支线（watcher 极致优化）Q2 人类裁决（2026-09-06，融合定稿 v3 §〇-3）：主↔子进程协议走 s0601 入 public/schema（修订 v1/v2「公共契约零变更」承诺为「新增一份 MINOR 契约，既有零变更维持」）；模块9 protocol.ts 将为本契约的 zod+TS 投影 | **新增契约（无既有消费方破坏）**：既有 FsEventFrame/ide_panel 三 schema 零变更维持；模块9 shared/protocol.ts（G-0 后续）+ cherry watcher/client/（G-2 起）为首批消费方，双端对账契约测试钉死一致性 |

配套落盘：契约测试 `tests/contract/ide_panel/test_host_protocol_contract.py`（pytest + jsonschema 4.25.1，51 用例 = 正例 24 + 负例 23 + 默认值填充 2 + 签名面 2，2026-09-11 实跑 51/51 全绿；rubric 六条 R1-R6 见测试文件头注释）。

## 2026-09-02 —— S4.5 T14 ide_panel IPC 契约首冻（新增，经 s0601，GN-004 冻结前置审查 CAUTION-PASS + 人类批准）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/ide_panel/ipc.schema.json` | **1.0.0（新增）** | 初始版本：ide-panel: 命名空间全部 9 个 invoke handler 载荷契约（readFile/listTree/saveFile/search/reveal/getGateState/sessionDiff/watchRoots/unwatchRoots——请求/响应/错误码信封 oneOf）；错误码全集 6 个（IDE_PANEL_INVALID_PAYLOAD/FILE_TOO_LARGE/NOT_FOUND/IO_ERROR 沿用 T13 错误码族 + GATE_LOCKED/HASH_MISMATCH 新增）；saveFile 拒绝形态 GATE_LOCKED（E17 锁定零写盘）+ HASH_MISMATCH（可选 baseHash 写前校验不符零写盘——E7 面板侧承载）+ 校验顺序 GATE_LOCKED→HASH_MISMATCH→写盘、readFile >2MB FILE_TOO_LARGE 钉死；sessionDiff 基线寻址 `<userData>/ide_panel/baselines/`（勘误 R-04：设计书原文 workspace/ 字样弃用） | schema 落位裁决（2026-09-02 人类 B 方案）：eurekaagent 独有 IPC 契约入 public/schema/ 单一真相源；设计书 v2/v2.1 冻结稿 E1.2/E5/E17/E18/E19 接口全集 schema 化；E7 write-if-unchanged 经 T14 实施勘察结论③由面板侧 baseHash 闸门承载（核侧 edit=oldString 内容匹配+乐观模糊替换、write=纯覆盖，无 hash 语义且 opencode 基线零改动边界禁改）；watchRoots/unwatchRoots 为显式化新增端点（T13 隐式生命周期 → 面板多 root 挂载/卸载显式驱动，[V] 呈报披露项） | **新增契约（无既有消费方破坏）**：T13 已落 3 handler（readFile/listTree/saveFile）载荷逐字段一致零适配（baseHash 可选缺省兼容）；T14 增量 6 handler 按本契约实现（Batch 2 主进程落地）；packages/shared IdePanel* 6 类型降级投影（权威=本 schema，漂移由契约测试拦截） |
| `schema/ide_panel/frames.schema.json` | **1.0.0（新增）** | 初始版本：main→renderer 四推送帧（fs-event/gate-change/trace-event/terminal-event）oneOf 契约；fs-event unlink 无内容 + content/hash 同现两约束钉死（T13 实现行为）；TerminalStreamEvent 三态互斥约束钉死（无 chunk=开始帧/带 chunk=增量帧/带 exit_code=结束帧，chunk 与 exit_code 不得同帧） | 同上；E6.2 三态帧语义 schema 层固化（销 T12.5 v2.1 O-4 尾帧同帧语义疑点） | 同上；T13 fs-event 帧字段逐一致；gate-change/trace-event/terminal-event 三帧 T14 新增（Batch 2 聚合器） |
| `schema/ide_panel/types.schema.json` | **1.0.0（新增）** | 初始版本：九公共类型（FileStat/TreeNode/LockReason/SearchHit/PanelTraceEvent/TerminalStreamEvent/DroppedRef/LineRefResolution 四态分形/ChatRefJump）；LockReason 双判别形（sessions 清单/source_unavailable fail-closed）；LineRefResolution 四态（stable/reanchored/reanchored_ambiguous/invalid——v1 分形原样） | 同上；E3.2/E4.2/E5.2/E6.2/E17 公共类型权威落位 | 同上；T13 六投影类型降级（权威=本 schema，漂移由契约测试拦截）；T14 新类型投影随 Batch 2 迁入 packages/shared |

配套落盘：契约测试 `cherry-studio-v1.9/src/main/services/idepanel/__tests__/idePanelContract.test.ts`（ajv v8 双向断言 61 = 正例 26 + 负例 35，2026-09-02 实跑全绿；staging 草案证据保留于 `.trae/documents/ide_panel_schema_draft/`）；devDependencies 新增 ajv ^8.20.0。

## 2026-09-01 —— S4.5 T1 U6 人机信号网关升级（MAJOR，经 s0601，GN-004 初审阻断→修正→复审 CAUTION-PASS + 人类批准冻结）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `interface_stub/U6_human_signal_gateway.pyi` | 1.0.0 → **2.0.0** | **新增**：SignalType 四类枚举（question_card/awaiting_human/notification/governance_status）、UiSignal 结构化信号单元（signal_id 幂等键 + session_id 寻址键 + payload 按 signal_type 分形）、publish/resolve/set_delivery 三接口、SSE 投递信封帧类型 `u6_signal.v2.published`；**扩展**：Ec7Question 新增寻址字段（question_id/session_id 必填，submission_id 条件必填——governance_submission 场景非空/permission_ask 场景 None）、三键映射回传路由（question_id 唯一主键 ↔ submission_id ↔ per_ request_id）；**语义升级**：ask_user 真阻塞（resolve 唤醒，300s 超时退化 deferred 对齐 SUBMISSION_PENDING_TIMEOUT）；**兼容扩展**：notify 新增可选参数 session_id=None（缺省行为=1.0.0） | S4.5「统一闭合」人类裁决（2026-08-31 八条 + 2026-09-01 五裁决点）：U6 为唯一人机信号网关、双轨制终结——governance_question 工具卡通道与 permission ask 姊妹通道均迁入 U6；notify/ask_user 从「仅落账」升级为真呈现/真阻塞。设计定稿与迁移面见 `.trae/documents/20260901_模块6_U6契约升级设计与迁移面勘察.md` | **MAJOR → 依赖方适配（S4.5 T6-T8 按冻结顺序）**：U3 类型副本对齐（u3_control_plane_gate.py Ec7Option/Ec7Question 副本）；u0_http_bridge P2a-d 调用点结构化迁移 + run_bridge set_delivery/B8 set_gateway 补接线；u2_upgrade_reconcile B8 出口；consumer governance_question 改道；TS 侧 B1-B9/C1-C7（EurekaAgentService/ipc.ts/AskUserQuestionCard/preload/env.d.ts）；test_u6.py 重构 + 7 处测试断言更新。存量 notify(level, content) 调用点（5 处）零破坏 |

## 2026-08-27 —— 三族标准名全局统一（MAJOR + MINOR，经 s0601 批准，人类 2026-08-27 批准）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `config_template/governance_submission.schema.json` | 1.2.0 → **2.0.0** | `submission_type` 枚举第三值 `"gn004"` → `"GN-004"`；`evidence_refs`/`probe_instructions` 等描述串中 gn004 表述同步为标准形；@version 描述同步 | 人类裁决（2026-08-27）：「三族 agent 的表面标准名必须为 GN-004、Homura、Geass……必须作为一个独立项，全局修。系统内、对外显示同一标准写法」——统一为唯一真相源声明层（a3_declaration.py）口径 | **MAJOR（枚举值变更）→ 依赖方适配**：工具层 `~/.config/opencode/tool/governance_submit.ts` zod enum 同步（L60）；模块3 `madoka_orchestrator.py` dispatch map/标签/分支同步；账本历史事件不回填（保留痕语义），消费方读时归一 |
| `config_template/resource_boundary_declaration.schema.json` | 1.0.2 → **1.1.0** | `defaults.declarations` 11 条 → **14 条**（对齐 `a3_declaration.py` DEFAULT_DECLARATIONS 实现）：补 `{"agent":"GN-004","action":"write","resource":"sandbox/**","effect":"allow"}` + `{"agent":"GN-004","action":"run","resource":"*","effect":"allow"}` + `{"agent":"*","action":"run","resource":"sandbox/public/**","effect":"deny"}` 三条；全部 agent 字段统一标准形（GN-004/Homura/Geass） | 三族标准名统一 + GN-004 T1 F-7 发现的既有漂移（schema 自述 11 条 vs 实现 14 条差 3 条）一并消解；schema 作为配置契约文档性真相源恢复与声明层一致 | **MINOR（新增默认声明）→ 通知不阻断**：U3 声明层/Madoka 编译以 a3_declaration.py 为准不受影响；声明粒度收紧（GN-004 核验产物写权显式化）与实现既有行为一致 |

## 2026-08-25 —— S3b 步骤④探针指令通道（MINOR，经 s0601 批准，人类 2026-08-25 批准）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `config_template/governance_submission.schema.json` | 1.1.0 → **1.2.0** | **新增**：顶层可选字段 `probe_instructions`（array[string]，仅 submission_type=gn004 时使用）——给验证者的执行指令清单，与 what（核验对象声明）/why（申请动机）职责分离；@version 描述同步更新 | S3b 步骤④权限探针两轮活体实测（r2/r3）发现：gn004 指令组装器只取 target/what/evidence_refs，why 字段被丢弃，探针指令无法触达 gn004；需要一条结构化通道传「给验证者的执行指令」 | **MINOR（新增可选字段）**：既有 contract/anchor/gn004 三类上交不带 probe_instructions 时行为不变；模块0 指令组装器（`_gn004_verification_prompt`）紧邻落地透传 |

## 2026-08-21 —— S3b Task 2 契约适配（MINOR，经 s0601 批准，GN-004 T2 警示放行 + 人类批准）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `config_template/governance_submission.schema.json` | 1.0.0 → **1.1.0** | **新增**：`submission_type` 枚举追加第三值 `gn004`（中性命名）；顶层新增可选字段 `evidence_refs`（信封级证据引用）；`allOf` 由单一 if/else 改为两条独立 if/then（contract/anchor 各一条），`gn004` 不再落入 anchor_payload 强制分支 | S3b「审得出」第三类上交（独立验证）复用治理上交管道；人类 2026-08-21 批准 s0601 提案一 | **MINOR（新增枚举值+可选字段）**：既有 contract/anchor 两值约束语义等价不变；模块3 orchestrator 第三分支扩展于 S3b Task 4 紧邻落地 |
| `interface_stub/U5_review_scheduler.pyi` | 1.0.0 → **1.1.0** | **语义重释**：三处 docstring——`Event` 类注释（opencode 核事件观测 → Madoka submission 事件消费）、`detect_trigger`（检测 checkpoint 触发信号 → 检测第三类上交 gn004）、`route_conclusion`（三态结论阻断/请示/放行 → 四值结论全部信息回传+落 U1 无机械行为）；签名/类型/3 异常类不变；`Trigger.boundary_type` 两值契约保留不实现 | S3b v2/v3 人类裁决：结论=信息回传（无机械行为）、拉起路径 S3a 同构（governance_submit 申请）、命名中性化 | **MINOR（行为语义重释）**：U5 薄实现（S3b Task 3）按重释后语义实现；无既有消费方 |

## 2026-08-21 —— U0 契约注释补登（PATCH，GN-004 O-8 补登记，人类 2026-08-21 授权）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `interface_stub/U0_kernel_adapter.pyi` | 1.1.0（不变） | 端点核实注释更新（2026-08-15 22:37 修改，Task 12 U0 bridge 迁移新 API 配套：端点注释对齐新 `/session/...` API 实际路径）；签名与语义零变更 | GN-004 T3 交付前审查观察项 O-8：pyi 08-15 修改未补登 CHANGELOG；人类 2026-08-21 显式授权补登（「批准。更新文档，确保锚点与现状对齐」覆盖观察项修正清单） | **PATCH（注释/文档性修正）→ 记录即可**：实现侧（u0_kernel_adapter.py / u0_http_bridge.py）已于 Task 12 完成迁移并验证；无消费方受影响 |

## 2026-08-14 —— S3a 治理上交信封 DSL 新增（MINOR，人类 2026-08-14 设计定案）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `config_template/governance_submission.schema.json` | **1.0.0（新增）** | 新增治理上交统一信封 schema：envelope（submission_type/submission_id/initiator/target/what/why/excluded_alternatives 等）+ 分类 payload（contract: semver/impact/changelog；anchor: handover_status/三值/闭合判据/证据链）。三态模型（draft→submitted→frozen）+ 双拒绝语义（硬拒绝=边界 deny / 软拒绝=人类带理由） | 人类裁决（2026-08-14 多轮）：从「被动高频拦截」重构为「agent 主动上交 → Madoka 编排 → 双拒绝 → Geass/Homura 直调」的统一治理提交流程，覆盖契约与锚点两类 | **MINOR（新增配置契约）**：Madoka 编排层（`madoka_orchestrator.py`）以本 schema 为唯一信封真相源；桥接新增 `POST /api/governance/submit` + `/api/governance/submission/:sid/reply` 端点；无既有消费方受影响 |

## 2026-08-14 —— S3a 沙箱治理声明补齐（PATCH，人类 2026-08-14 现场指令）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `config_template/resource_boundary_declaration.schema.json` | 1.0.1 → **1.0.2** | `defaults.declarations` 补齐 3 条（与 `a3_declaration.py` DEFAULT_DECLARATIONS 十一条一致）：`{"agent":"*","action":"run","resource":"sandbox/**","effect":"deny"}`（sandbox bash 词法拦截）+ `{"agent":"Geass","action":"write","resource":"sandbox/public/**","effect":"allow"}` + `{"agent":"*","action":"write","resource":"sandbox/public/**","effect":"deny"}`（sandbox 契约草稿工作区与 public 同构受治理，写权独占 Geass） | 2026-08-14 绝对路径缺口修复配套：沙箱（`sandbox/**`）若不纳入治理链路，成为绕过 EC-7/Geass 的自由写入点（实测透传 allow + bash 直写），Case 1/4 拦截无法在沙箱内复现 | **PATCH（默认值调整）→ 记录即可**：U3 声明层/Madoka 编译以 a3_declaration.py 为准不受影响；schema 作为配置契约文档性真相源与声明层保持一致 |

## 2026-08-14 —— S3a 配置契约 defaults 补齐（PATCH，经 s0601 批准标识 S3A-V-RBD-01）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `config_template/resource_boundary_declaration.schema.json` | 1.0.0 → **1.0.1** | `defaults.declarations` 补齐 3 条（与 `a3_declaration.py` DEFAULT_DECLARATIONS 八条一致）：`{"agent":"*","action":"write","resource":".anchors/**","effect":"deny"}`（锚点写权兜底）+ `{"agent":"*","action":"run","resource":"public/**","effect":"deny"}` + `{"agent":"*","action":"run","resource":".anchors/**","effect":"deny"}`（bash run 词法拦截两条） | s0601 提案三（S3A-V-RBD-01，2026-08-14 GN-004 CAUTION-PASS + 人类批准）：声明层 8 条 vs schema defaults 5 条的文档性真相源漂移；GN-004 T3 复核确认缺口后补齐落地 | **PATCH（默认值调整）→ 记录即可**：U3 声明层/Madoka 编译以 a3_declaration.py 为准不受影响；schema 作为配置契约文档性真相源恢复与声明层一致 |

## 2026-08-14 —— S3a Task 8 锚点格式完善（MAJOR）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `stage_seam_contract.schema.json` | 1.0.0 → **2.0.0** | `definitions.handover_sections` 深化：3 字段（process/handover_status/final_result 全 string）→ 16 字段完整锚点——三段交接深化（final_result 类型 string→object，扩展为 verification_conclusion + artifact_list + content_fingerprint(MD5)）+ 语义标注七字段（progress/rationale/closed_items/open_items/undecided_items/next_steps/fallback_points）+ 软回滚可追溯性（decision_basis/excluded_alternatives）+ contract_version + closure_criteria（B4：file_exists/tests_passed/review_records）+ evidence_refs + dependency_notes（O-ANCHOR-05 轻量化，string\|array） | s0601 提案二（S3A-V-ANCHOR-01，2026-08-14 GN-004 CAUTION-PASS + 人类批准）：锚点 3 字段雏形缺决策依据/闭合判据/证据链/依赖/契约版本，锚点格式完善未生效（spec.md 门槛⑧红线） | **MAJOR（必填性反转 + final_result 类型变更）→ 依赖模块 TODO 适配提示**：模块2 B1 投影推导（u2_state_projection._build_handover）+ B5 校验器（u2_closure_validation）已适配；模块4 B5 校验器（u4_contract_validator）已适配；模块0 锚点写入（u0_governance_consumer）已适配；S2 雏形锚点（`.anchors/S2_步1/2/3.json`）已迁移 v2 并经新 schema 校验（人类 2026-08-14 裁决授权） |

## 2026-08-14 —— S3a Task 7 U0 契约扩展（MINOR，经 s0601 批准标识 S3A-V-U0-01）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `interface_stub/U0_kernel_adapter.pyi` | 1.0.0 → 1.1.0 | 新增接口 `interrupt_session(session_id)`（POST /api/session/:sid/interrupt，返回 None）与 `fetch_session_messages(session_id)`（GET /api/session/:sid/message，返回 `list[KernelMessage]`，新增 KernelMessage TypedDict）；端点核实注释补 interrupt（session.ts:345）/ message（message.ts:26） | S3a「拦得住」阶段 U0 契约扩展：interrupt/message 入桥接，收敛 TS 直连核双通道（RAW_KERNEL_BASE_URL），使唯一碰核约束完整落地 | S3a Task 7 模块0 实现 + TS 迁移（EurekaAgentService.ts / sessionStreamIpc.ts）；S2 既有消费方（getSubagentSessionMessages）语义不变随迁；无其他 S1-S4 模块消费新接口，MINOR 不阻断 |

## 2026-08-05 —— GN-004 T3 审查修正（PATCH）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `interface_stub/U7_mode_configurator.pyi` | 1.0.0 | `RulesetPreset` 字段对齐 `config_template/governance_mode_preset.schema.json` 的 `mode_preset` 定义：`preset_name`/`mode`/`default_permission`/`rules` → `mode_name`/`permission_default`/`auto_continue`/`review_court_active`/`description`（`ec7_enabled` 保留）；`load_preset(preset_name)` 参数语义标注为档位标识（对应 `mode_name`） | GN-004 T3 审查警示项 4：U7 接口字段与档位配置 schema 命名不一致，S5 实现会产生歧义 | S5 U7 实现；S1-S4 不消费该接口，无连带影响 |

## 2026-08-05 —— 初始版本（S0 契约冻结）

全部 14 份契约首次冻结，均标注 `@version 1.0.0`。

### 数据契约（`public/schema/`，2 份）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `governance_event_log.schema.json` | 1.0.0 | 初始版本：治理事件日志单条条目数据契约（五类 `event_type`、`source` 四类、`closure_status` 三值、必含 8 字段） | S0 数据契约冻结（六稿 §7.1 M1 步） | U1 写入；U2/U3/U4/U5/U5'/U6 全程消费 |
| `stage_seam_contract.schema.json` | 1.0.0 | 初始版本：阶段缝接契约（checkpoint 信号 / 状态断面查询结果 / GN-004 审查结论 / EC-7 请示结构化选项 / 三段交接结构 五种格式） | S0 数据契约冻结（跨阶段共享数据格式） | U2/U3/U5/U6 跨阶段共享 |

### 接口契约（`public/interface_stub/`，9 份）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `U0_kernel_adapter.pyi` | 1.0.0 | 初始版本：核适配层接口（订阅事件/发 prompt/reply 裁决/拉 subagent），签名面向 `opencode serve` HTTP API 源码真实路径 | S0 接口契约冻结（六稿 §4.2 U0） | S1 起唯一碰核边界 |
| `U1_governance_ledger.pyi` | 1.0.0 | 初始版本：治理日志 append/回放接口 | S0 接口契约冻结（U1） | 全系统留痕脊梁 |
| `U2_state_projection.pyi` | 1.0.0 | 初始版本：投影器注册/断面查询/历史重建接口 | S0 接口契约冻结（U2） | S1 骨架→S2 填肉 |
| `U3_control_plane_gate.pyi` | 1.0.0 | 初始版本：决策规则注册位 + reply 策略评估接口 | S0 接口契约冻结（U3） | 唯一执行干预口 |
| `U4_contract_validator.pyi` | 1.0.0 | 初始版本：契约冻结/遵从校验/校验器注册接口 | S0 接口契约冻结（U4） | S3a 启用 |
| `U5_review_scheduler.pyi` | 1.0.0 | 初始版本：触发检测/审查上下文组装/结论路由接口 | S0 接口契约冻结（U5） | S3b 启用 |
| `U5p_subagent_governance.pyi` | 1.0.0 | 初始版本：产出提交/验证接受/责任追溯接口 | S0 接口契约冻结（U5'） | S3b 启用 |
| `U6_human_signal_gateway.pyi` | 1.0.0 | 初始版本：NotifyUser(L2)/AskUserQuestion(L3) + 结构化视图接口 | S0 接口契约冻结（U6） | S2 信号→S4 真 IDE |
| `U7_mode_configurator.pyi` | 1.0.0 | 初始版本：ruleset preset 装载/编译为 U3 策略接口 | S0 接口契约冻结（U7） | S5 启用 |

### 配置契约（`public/config_template/`，3 份）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `resource_boundary_declaration.schema.json` | 1.0.0 | 初始版本：资源治理边界声明 DSL（`{agent,action,resource,effect}`、wildcard、deny>ask>allow、内置三条、用户扩展位） | S0 配置契约冻结（六稿 §5.2） | U3 声明层→Madoka 编译→核 permission |
| `provider_mapping.schema.json` | 1.0.0 | 初始版本：provider 字段映射契约（源格式→目标格式；endpointType 枚举对齐 1.9.13：`anthropic`/`openai-response` 单数/`openai-compatible`） | S0 配置契约冻结（六稿 §5.3） | S1 provider 一键映射器 |
| `governance_mode_preset.schema.json` | 1.0.0 | 初始版本：治理档位 preset（常规档/狂奔档，狂奔=治理权委托非关闭） | S0 配置契约冻结（六稿 §7.6） | U7 档位配置器（S5） |

## 变更规则提醒

- MAJOR（字段删除、类型变更、必填性反转）→ 所有依赖模块 TODO 自动生成适配提示
- MINOR（新增可选字段、新增接口方法）→ 通知依赖模块，不阻断
- PATCH（字段描述修正、默认值调整）→ 记录即可
- 任何对冻结契约的修改必须走 s0601 正式流程，不得直接编辑 `public/` 文件
