# `schema/terminal/` 族内 CHANGELOG（**1.4.0，已落盘（2026-12-15）**）

> 本文件为族内权威 CHANGELOG，已于 2026-11-16 经 s0601 item 10 落盘至 `public/schema/terminal/CHANGELOG.md`（人类 V2 批准）；回滚步骤见 `test_reports/f701a/tx/V2_LANDING_PACKAGE/MANIFEST.json` 的 `rollback` 段。
> 追加式：不删除历史条目。

## 2026-12-15（续）—— `/state` 读模型新增 optional canonical `axes` + `run_id` pattern 收紧（`session_state_view` 1.3.0 → **1.4.0（MINOR）**；s0601/Geass）

> 授权链：人类 2026-12-15 本会话直接授权（原话「直接批准，直接授权拉起Geass执行」；绑定本次单次使用，不泛化）；依据 = `test_reports/anyaforger_full_wiring/P0/contract_proposal.md` + `P0/drafts/session_state_view.1.4.0.delta.json`。执行 = **Geass**（唯一 public/ 写者）。**拉起路径（如实登记）**：本批经人类显式授权直拉 Geass（非 `governance_submit` contract 型通道），仅本批、不泛化。
> 性质：**MINOR（新增 optional `axes`）**；`required` 未变、`additionalProperties:false` 保持、`definitions.terminal_view.$ref` 仍 `terminal-view:1.2.0`；顶层 6 个 optional 轴键保持不变；旧 1.3.0/1.2.0 载荷仍合法；`run_id.pattern` 收紧为 `^rs[0-9]+$(?!\n)`（拒绝尾随换行，B04 残余；Python re.search 与 ECMA 非 multiline 双兼容）。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `session_state_view.schema.json` | 1.3.0 → **1.4.0（MINOR）** | `$id` → `urn:eureka:terminal:session-state-view:1.4.0`；`description` 登记 1.4.0；`properties.axes` 新增（optional，不入 required）：canonical 四轴 `lifecycle`/`liveness`/`suspend_kind`/`transport` + `terminal_resumable` 三态 + optional `transport_health` + `observer`/`coverage`/`progress`/`isolation`/`generation`/`last_action`/`reason_code`/`terminal`（`$ref` `terminal-view:1.2.0` 或 null）；axes 内嵌 3 条 `allOf` 不变量（running ⇔ liveness 非空；suspended ⇔ suspend_kind 非空；interrupted ⇒ terminal_resumable boolean\|null，其余 null）；`run_id.pattern` `^rs[0-9]+$` → `^rs[0-9]+$(?!\n)` | 模块17 全面接线需 canonical 结构化轴契约（与 `session_lifecycle` 2.0.0 / `module17/state_envelope` 1.0.0 一致）；B04 schema 侧残余（adapter 已 fullmatch，schema 仍放行尾随换行） | 旧 1.3.0/1.2.0 载荷仍合法（缺失 `axes` = 旧语义）；新增允许键面；`run_id="rs3\n"` 由接受转为拒绝（仅非法尾随换行被拒）。消费侧 pin：`u0_http_bridge.py:4668` / `session/activation.py:31` 的 `session_state_view` 1.3.0→1.4.0；`u0_kernel_adapter.py` optional 白名单/校验增 `axes`；版本断言/B04 xfail 测试同步（下游 G1/K1a） |

**契约测试（本批 Geass 落盘自检，55/55 PASS）**：
- JSON parse + Draft-07 meta PASS（7 个目标 schema；`anyaforger_api.pyi` ast.parse PASS）；`_validate_drafts.py` 全 PASS。
- `session_state_view` 1.4.0：旧 1.3.0 optional keys 载荷 ACCEPT；含 `axes` 合法载荷 ACCEPT；`axes` 非法（running+null liveness / suspended+null suspend_kind / completed+terminal_resumable=true / 未知键）REJECT；`run_id`：`rs0/rs01/rs3` ACCEPT、`rs3\n`/`r3` REJECT；B04 红先证：旧 pattern `^rs[0-9]+$` 对 `rs3\n` = True（接受），新 pattern = False（拒绝）；`validate_contract.validate_payload("state", …)` 对基础与含 axes 视图均 `[]`。
- 证据 = 本批落盘自检输出（未另落 `test_reports/`，受只写 `public/**` 约束）。

**回滚**：按改前 SHA-256 `0aae9ddfbff06e8a1e7b231149afa484aa8a48b17cf7a13c9117b9d0907ed138` 恢复 `session_state_view.schema.json` 1.3.0 + 撤销本条与根 CHANGELOG 对应条目；不删历史条目。改前本文件 SHA-256 = `b495d9dfff168f34285e4d2cd370565ebf9747327b41b3934490565cbfaa59f1`；改后目标 sha256 = `21447f41691d1d0a25a955a54c1d752fc157291a71ec44376f4c13a1bfc30e64`（19965 B）。

## 2026-12-15 —— `/state` 读模型增补 6 个 optional 状态轴键（`session_state_view` 1.2.0 → **1.3.0（MINOR，add-only）**；人类本会话 chat 裁决批准）

> 授权链：人类 2026-12-15 本会话明确批准（chat 裁决，绑定单次）「对 `public/schema/terminal/session_state_view.schema.json` 发起 s0601 MINOR 1.2.0 → 1.3.0，增补桥新增的 6 个 optional 状态轴键（仅 add-only，不破坏既有字段/校验）」；变更档 = `.trae/documents/20261215_模块8_委派运行条运行态与UX增强.md`（只读，本批未改）。执行 = **Geass**（唯一 public/ 写者）。**拉起路径（如实登记）**：本批经人类本会话显式授权直拉 Geass（非 `governance_submit` contract 型通道），仅本批、不泛化。
> 性质：**纯新增（additive）**；`required` 未变、`additionalProperties:false` 保持、`definitions.terminal_view.$ref` 仍为 `terminal-view:1.2.0`；旧 1.2.0 载荷（缺失这些键）仍合法；**未加跨字段 `allOf` 约束**（保留原有校验语义，不引入会拒既有测试载荷的新不变量）。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `session_state_view.schema.json` | 1.2.0 → **1.3.0（MINOR）** | `$id` → `urn:eureka:terminal:session-state-view:1.3.0`；`description` 登记 1.3.0；`properties` 新增 6 个 **optional** 键（均不入 `required`）：`lifecycle`（`string\|null`，enum `starting/running/completed/failed/interrupted/null`）、`liveness`（`string\|null`，enum `active/suspended/stalled/null`）、`suspend_kind`（`string\|null`，enum `task/question/io/phase/null`）、`terminal_resumable`（`boolean\|null`）、`run_id`（`string\|null`，pattern `^rs[0-9]+$`）、`resumable`（`boolean\|null`） | 桥 `modules/模块0_核适配层/u0_kernel_adapter.py` 的 `_tx_state_from_compat` 已按输入透传这 6 个键（`_TERMINAL_STATE_VIEW_OPTIONAL_KEYS` 已含），但 1.2.0 `additionalProperties:false` 拒绝之；契约测试 `test_u0_terminal_consumer_contract.py::G-schema_projection_consistent` 报差集 6 键 | 旧 1.2.0 载荷仍合法（缺失 = 旧语义）；新增允许键面。下游消费侧按新 optional 键识别（未识别可忽略，不得当必填）；无既有字段语义变化 |

**语义与核侧证据**：
- `lifecycle`：`modules/模块i_EurekaProkaryon/session/execution.py:1245-1257,1281-1288`（terminal→terminal_reason / busy→running / idle→starting；全为 None 时核侧可返 null）与 `router.py:378-384,419`；枚举值域与 `schema/session/session_lifecycle.schema.json` `definitions.lifecycle` 一致。
- `liveness`：`execution.py:1250`（`liveness_state`：active/suspended/stalled）；`router.py:3077`（rm 投影，可 null）。
- `suspend_kind`：`execution.py:1251,1299-1314`（`_mapped_suspend_kind`：SU-01→task / SU-04→io / 其它→phase / question 等待→question / 无→null）；`router.py:3078`。
- `terminal_resumable`：`execution.py:1253-1256,1289-1297`（仅 interrupted 为 true|false，其余 null）；`router.py:386-390,422`。
- `run_id`：`execution.py:1248,1252`（`f"rs{int(self.run_start_seq)}"`）；桥侧 R15 同源 `u0_kernel_adapter.py:3440-3456`、`u0_http_bridge.py:5928-5949`。注意：本键为**字符串身份标识**，不同于 `session_lifecycle` 契约中 **integer** 型 run 计数 `run_id`。
- `resumable`：`execution.py:1227`（`bool(self.interrupted_resumable)`，恒 boolean）；`router.py:420-421`（interrupted 时取 `_frame_terminal_resumable()`，否则 false）。schema 允许 null（不可判定/旧桥透传），缺失/null 不得臆造默认值。
- nullable 消费语义：`lifecycle=null` 不得当 `starting`；`liveness=null` 不得当 `active`；`terminal_resumable=null` 不得解释为 `true`。

**契约测试（红先证两跑制）**：
- RED（patch 前）：adapter `_tx_state_from_compat` 产出含 6 键的 idle view → `validate_contract.validate_payload("state", view)` 报 `$: Additional properties are not allowed ('lifecycle','liveness','resumable','run_id','suspend_kind','terminal_resumable' were unexpected)`；同 view 去掉 6 键 → `[]`（判据非恒真）。契约套件 `test_u0_terminal_consumer_contract.py` patch 前 `G-schema_projection_consistent` FAIL（差集 6 键），red 6/7、green 3/5。
- GREEN（patch 后）：同 view 含 6 键与不含 6 键均 `[]`；6 键全 null 仍 `[]`；负例 `lifecycle="bogus"` / `liveness=1` / `suspend_kind="SU-01"` / `terminal_resumable="true"` / `run_id="r3"` / `resumable=0` / 未知键 `unexpected_extra` 全 REJECT；Draft-07 meta PASS；`$ref` 至 `terminal-view:1.2.0` 可解析（`validate_contract.py` 全量加载通过）。契约套件 patch 后 `G-schema_projection_consistent` **PASS**（red 6/7、green 4/5；残余失败 `R-failed_without_code_accepted` + `G-is_dont_fabricate_confirmed` 属既有 adapter `_tx_validate_terminal_view` 未拒 failed 缺 error_code 的存量问题，与本次 schema 变更无关）。
- 回归：`test_u0_compat_state_axes_passthrough.py` 6/6 OK；`test_u0_bridge_run_start_seq.py` 6/6 OK；`test_u0_terminal_adapter.py` PASS（red 31/31、green 34/34）；`test_u0_bridge_terminal_routes.py` 33 tests 仅 1 存量失败 `test_green_no_bridge_aggregation_or_aep`（`/api/session` 期望 404 实得 200，改前改后一致，与本次变更无关）。
- 证据 = 本批落盘自检（命令输出见落盘回传）；受「本批只写 public/」约束未额外落 `test_reports/`。

**下游提示（登记，不扩展分析）**：
1. 版本 pin 同步（`modules/**`，本批不改）：`u0_http_bridge.py:4517` 的 `"session_state_view": "1.2.0"` 与 `session/activation.py:31` 的 `"session_state_view": "1.2.0"` 需升 `1.3.0`（若该 pin 用于契约握手/对账）。
2. adapter 校验同步：`u0_kernel_adapter.py::_tx_validate_state_view` 目前只对 `run_start_seq` 做类型校验，6 个 optional 键仅被允许为已知键、未做类型校验；下一叶可按本契约类型清单补校验：`lifecycle`/`liveness`/`suspend_kind` ∈ 对应 enum 或 null；`terminal_resumable`/`resumable` ∈ bool|null；`run_id` ∈ `^rs[0-9]+$` 或 null（同步时注意既有测试 `test_u0_compat_state_axes_passthrough.py` 的 idle+`liveness=active`+`suspend_kind=task` 载荷仅校验类型、不触发跨轴不变量）。
3. 契约测试 `test_u0_terminal_consumer_contract.py::_green_schema_projection_consistent` 已随 schema 转绿，无需改测试。

**回滚**：将 `session_state_view.schema.json` 恢复为 1.2.0 改前内容（改前 SHA-256 = `90BCD6A8C7F611F1E6BDAB8208A3F5CAAAE82A88E9E3D4D7753BAD6C1A7D47F0`，9399 B）并撤销本条与根 CHANGELOG 对应条目；不删历史条目。改前本文件 SHA-256 = `563F5958F7D0477D33C05E772269697935299ED58E86FADDB4B9FFECAF3367E9`。

## 2026-12-11 —— R1 收口：`terminal_error` 桥错误信封描述校正（doc-only，`$id` 1.0.0 不变；人类直接授权 Geass 落盘）

> 授权链：人类 2026-12-11 本会话授权「收口契约扩展残余 R1（doc/描述一致性）」，仅绑定本批、不泛化。执行 = **Geass**（唯一 public 写者）。本节点已显式召回 `G0-zero-mask-meta-discipline-ritual` + `popper-sword-coding`。
> 性质：**仅描述文字校正（doc-only）**；`terminal_error.schema.json` 的 `code` enum（20 个 `TX_*`）、`allOf` 约束、`terminal_error_codes.json` 目录与 `terminal_error_codes.schema.json` **均零改动**。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `terminal_error.schema.json` | `$id` **1.0.0（不变，doc-only）** | `description` 由「code 枚举必须与本目录逐项一致」改述为「code 的 `TX_*` 子集必须与统一错误码目录的 `TX_*` 子集逐项一致；`model_*` 为 provider/核侧终态码，由 terminal_event / terminal_view 的 error_code.pattern 授予，同属统一目录但不经本桥错误信封」 | 目录自 1.1.0 起为 `TX_*`+`model_*` 统一目录（24），旧句「逐项一致」指向全目录与本桥信封 enum（20 TX）不符，属残留描述漂移（2026-12-11 条目「下游提示 #4」登记） | 无行为/结构变更：桥信封仍仅 `TX_*`（20）；`model_*` 仍在 event/view 数据面合法；旧 `TX_*` 载荷零影响 |

**核对结论（先核对再改；红先证两跑制）**：`terminal_error.schema.json` 的 `code` 是 20 码 `TX_*` enum（非 pattern，行 19-40），且 `allOf` 的 retryable 绑定（`retryable=true` 仅 `TX_FENCED/TX_LEASE_EXPIRED/TX_COMMIT_FAILED/TX_UNAVAILABLE`，行 207-258）按 TX 码集合写。据此判定：enum 为**设计意图**（桥错误信封仅承载 `TX_*`，`model_*` 由 event/view 授予）——与 `terminal_error_codes.schema.json` description、本文件 2026-12-11「命名空间边界」及 2026-12-10 条目一致，非缺陷。故**不放宽 enum**（若放宽为统一 pattern，`model_http_429`(retryable=true) 仍被 `allOf` retryable 绑定拒绝，且属语义扩张、超 R1「只改描述」范围）。

- RED（改前）：判据 `set(enum) == set(目录全部 code)`（旧描述「逐项一致」字面 claim）= `False`（20≠24）；`validate_contract.py --kind error` 对 `model_http_429` 桥信封载荷 REJECT（枚举 + retryable 双拒，均属设计正确，但**旧描述错误宣称全目录一致**）。
- GREEN（改后）：判据 `set(enum) == set(目录 TX_* 子集)` = `True`（20==20）；`description` 已无「code 枚举必须与…目录逐项一致」旧句；`--kind error` 对 `TX_UNAVAILABLE` 仍 PASS、对 `model_*` 仍 REJECT（设计不变）；`--kind view` 对 `status=failed + error_code=model_http_429` 仍 PASS（数据面不变）。
- 证据 = 本批落盘自检（直接调用 `validate_contract.validate_payload`），受「本批只写 public/」约束未额外落 test_reports。

**下游提示（登记，不扩展分析）**：本改动纯描述，无代码适配需求；`terminal_error_codes` 版本 pin `1.0.0→1.1.0` 及 `_green_error_catalog_mapping` 按命名空间过滤等（见本日上一条「下游提示」#1/#2）仍待 `modules/**` 单独收口，本次不动。

**回滚**：将 `terminal_error.schema.json` 的 `description` 恢复为改前句「code 枚举必须与 terminal_error_codes.schema.json 目录逐项一致（跨文件一致性由 tests 断言）」并撤销本条 CHANGELOG 条目；不删历史条目。

## 2026-12-11 —— 新增 provider 失败错误码 4 个（`terminal_error_codes` 1.0.0→1.1.0，MINOR；人类直接授权 Geass 落盘）

> 授权链：人类 2026-12-11 本会话显式授权「契约直接授权落盘」——新增 provider 失败错误码到终端错误码契约（**本次授权仅绑定这一次 s0601，不复用为长期通行证**）。执行 = **Geass**（唯一 public 写者）。**拉起路径（如实登记）**：本批经人类显式授权**直拉 Geass**（非 `governance_submit` contract 型通道），仅本批、不泛化。
> 性质：**纯新增（additive）**；既有 20 条 `TX_*` 条目语义与字段零改动；`schema_version` 1.0.0→1.1.0。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `terminal_error_codes.json` | 1.0.0 → **1.1.0（MINOR）** | `schema_version` 1.1.0；`codes` 追加 4 条 provider 失败码（见下），20→24 | provider 不稳定下需统一失败分类与显式反馈；实现侧（并行）发射这些码 | 新增允许值，旧消费者读 20 条仍零破坏；遍历全目录的适配器需区分命名空间（见下「下游提示」） |
| `terminal_error_codes.schema.json` | 1.0.0 → **1.1.0（MINOR）** | `$id` 1.1.0；`code.pattern` 由 `^TX_[A-Z_]+$` 扩为 `^(TX_[A-Z_]+|model_[a-z0-9_]+)$`；`http.enum` 新增 `429`；`description` 改为「统一目录：TX_* + model_*」并登记本次扩展 | 不扩展则新增 4 码被自身 schema 拒绝（`model_*` 不符 pattern、429 不在 http 枚举） | 新增允许值，旧目录/旧载荷零破坏 |

**新增 4 码（逐字与实现对齐；均满足 `store.py` / `u0_kernel_adapter.py` 的 `^(TX_[A-Z_]+|model_[a-z0-9_]+)$`）**：

| code | http | retryable | is_success | meaning | consumer_action |
|---|---|---|---|---|---|
| `model_http_429` | 429 | true | false | provider 限流（HTTP 429 / MiniMax base_resp 1002），请求被限速 | 按退避重试；不得无间隔连打 |
| `model_content_filtered` | 200 | false | false | provider 安全策略拦截内容（finish_reason=content_filter / 敏感标记 / base_resp 1026,1027） | 修改 prompt/内容后重试；告警人类；不得当成功 |
| `model_generation_interrupted` | 200 | true | false | provider 生成被中断（finish_reason=insufficient_system_resource / aborted） | 可重试；持久失败则显式失败并告警 |
| `model_provider_error` | 200 | false | false | provider 业务错误（MiniMax HTTP200 + base_resp.status_code!=0，详见 error_details） | 按 error_details.base_resp 排查（认证/余额/参数等）；显式失败；不得静默成功 |

**命名空间边界**：本目录自 1.1.0 起为终态错误码**统一目录**——`TX_*`（桥侧事务码，其子集仍受 `terminal_error.schema.json` 桥错误信封 enum 约束）+ `model_*`（provider/核侧终态码，与 `terminal_event` / `terminal_view` 的 `error_code.pattern` 同源）。2026-12-10 条目「目录仅枚举 TX_*」的边界由本次人类裁决扩展，历史条目不删不改。

**契约测试（红先证两跑制，输出见落盘回传）**：RED = patch 前以含 `model_http_429` 的目录跑 `validate_contract.py --kind codes`，被拒（`code` 不符 `^TX_`、`http=429` 不在枚举）；GREEN = landed 后同命令 `ok:true`；负例 = 追加 `model-bad`（连字符）仍被 REJECT；Draft-07 meta 校验 PASS；24 条 code 唯一、无重复、全部满足 store regex。证据受「本批只写 public/」约束未额外落 test_reports。

**下游提示（登记，不扩展分析）**：
1. `modules/模块i_EurekaProkaryon/session/activation.py` 与 `modules/模块0_核适配层/u0_http_bridge.py` 的 `terminal_error_codes` 版本 pin 仍为 `1.0.0`，需同步 `1.1.0`（本次不改 `modules/**`）。
2. `modules/模块0_核适配层/test_u0_terminal_consumer_contract.py::_green_error_catalog_mapping` 遍历全目录并断言 `_tx_error_from_response` 原样映射；`model_*` 当前会被映射为 `TX_UNAVAILABLE` → 该测试需按命名空间过滤/扩展映射（本次不改 `modules/**`）。
3. `modules/模块i_EurekaProkaryon/session/execution.py` 的 `TERMINAL_ERROR_CODES` 直接读本目录；新增 `model_*` 后 interrupt/override 路径将接受这 4 码（与 provider 失败语义一致，登记为预期扩张）。
4. `terminal_error.schema.json` 的 description 仍写「code 枚举必须与本目录逐项一致」；本目录现为 `TX_*` 超集，该句应改述为「`TX_*` 子集逐项一致」（本次按范围约束**未改**该文件，登记为残余）。
5. `store.py:84` / `u0_kernel_adapter.py:3995` 的 `^(TX_[A-Z_]+|model_[a-z0-9_]+)$` 已覆盖 4 码，无需改动。

**回滚**：恢复 `terminal_error_codes.json` 为 1.0.0（删除末尾 4 码）、`terminal_error_codes.schema.json` 的 `$id` / `code.pattern` / `http.enum` / `description` 为改前值，并撤销本 CHANGELOG 条目；不删历史条目。改前 sha256：`terminal_error_codes.json=07FC639B9C2751900C9DAC6C2FF19E6C613B6B2340F205B31F03E0BC883F8F81`、`terminal_error_codes.schema.json=D749197BD0CB47683E0F52322E1757F56E3E910993119DE81001BEDDF7541B8D`、`CHANGELOG.md=868E3E9C6503648E76A2251083DE73F404263BC713A04B433DAD565C895DEB41`。

## 2026-12-10 —— 允许核侧 `model_*` 终态错误码命名空间（terminal_event 1.0.0→1.1.0 / terminal_view 1.1.0→1.2.0 / session_state_view 1.1.0→1.2.0，MINOR；人类直接授权 Geass 落盘）

> 授权链：人类 2026-12-10 本会话显式授权「直接授权，拉起Geass直接落盘，推进任务」（**本次授权仅绑定这一次 s0601，不复用为长期通行证**）。执行 = **Geass**（唯一 public 写者）。**拉起路径（如实登记）**：本批经人类显式授权**直拉 Geass**（非 `governance_submit` contract 型通道），仅本批、不泛化。
> 性质：**纯新增（additive）**；旧 1.0.0 / 1.1.0 载荷（`TX_*` 或 `null`）仍合法；`type:["string","null"]` 不变；`reason=failed`（event）/`status=failed`（view）仍要求非空 `error_code`；无 MAJOR。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `terminal_event.schema.json` | 1.0.0 → **1.1.0（MINOR）** | `$id` 1.1.0；`properties.error_code.pattern` 由 `^TX_[A-Z_]+$` 扩为 `^(TX_[A-Z_]+|model_[a-z0-9_]+)$`；`description` 登记 | 核侧 failed 终态会写 `model_credential_missing` / `model_*` 等具体码；旧 pattern 把它们判非法（适配器坍缩为 `TX_UNAVAILABLE`，主进程 model 文案分支不可达） | 新增允许值，旧载荷零破坏；下游消费 `terminal_event.error_code` 需容忍 `model_*`（见下「下游提示」） |
| `terminal_view.schema.json` | 1.1.0 → **1.2.0（MINOR）** | `$id` 1.2.0；`properties.error_code.pattern` 同步扩展；`description` 登记 | 同上（读模型同源透出核侧终态码） | 新增允许值，旧载荷零破坏；`status=failed` 仍要求非空 |
| `session_state_view.schema.json` | 1.1.0 → **1.2.0（MINOR）** | `$id` 1.2.0；`definitions.terminal_view.$ref` → `urn:eureka:terminal:terminal-view:1.2.0`；`description` 登记 | 内嵌 TerminalView 引用新版本（单一源，禁手抄漂移） | 随引用升级；旧 1.1.0 载荷仍合法（字段语义未变） |
| `terminal_error_codes.schema.json` | 1.0.0（**不变**，doc-only） | `description` 追加命名空间说明：目录仅枚举桥侧 `TX_*`；`model_*` 为核侧终态命名空间，非目录项 | 澄清边界，防误把 `model_*` 当桥错误码 | 结构/版本不变；`terminal_error_codes.json` codes 数组未改 |
| `terminal_error.schema.json` / `terminal_transaction.schema.json` | **不变** | 未改：前者为桥错误信封 20 码 enum；后者 `last_error.code` 仍 `^TX_[A-Z_]+$`（桥控制面错误，非核终态） | 本次变更仅限核侧终态命名空间 | 零改动 |

**语义**：核侧 failed 终态 `error_code` 允许两类命名空间——桥侧 `TX_*`（大写）与核侧 `model_*`（小写字母/数字/下划线，如 `model_credential_missing`）。`null` 仅当非 failed。非法示例仍拒：`model-`（连字符）、空串、未知命名空间（如 `foo_bar`、`TX_`、`MODEL_X`）。

**契约测试（红先证两跑制）**：JSON parse + Draft-07 meta PASS；RED（patch 前旧 pattern 对 `model_credential_missing` 在 event/view 均 REJECT，判据非恒真）；GREEN（landed 对 `model_credential_missing` 在 event/view/state 均 ACCEPT）；旧 `TX_UNAVAILABLE` 样例仍 ACCEPT；非法 `model-` / 空串 / `foo_bar` / `MODEL_X` 全 REJECT；`session_state_view` 的 `$ref` 1.2.0 可解析（`validate_contract.py` 全量加载通过）。证据 = 本批落盘自检输出（受「本批只写 public/」约束未额外落 test_reports）。

**下游提示（登记，不扩展分析）**：消费 `terminal_event.error_code` / `terminal_view.error_code` 的适配器/主进程/UI 现可能收到 `model_*`；若其逻辑按 `^TX_` 前缀分支，需补 `model_*` 分支（本次不改 `modules/**`）。

**回滚**：按本批改前 sha256 恢复三份 schema 的 `$id`/`pattern`/`$ref`/`description`、`terminal_error_codes.schema.json` 描述，并撤销本 CHANGELOG 条目与根 CHANGELOG 指针条；不删历史条目。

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
