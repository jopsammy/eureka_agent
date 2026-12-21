# 契约版本记录 · session 族 CHANGELOG

> 契约版本化规则见 `.opencode/rules/rules-3.md` §六：语义版本号（MAJOR.MINOR.PATCH），变更须在 `public/schema/CHANGELOG.md` 或各契约文件头部 `@version` 标注。冻结后的契约变更必须走 s0601 正式流程（经 GN-004 审查与人类批准）。本族为**新增族**，当前版本 = **`session_lifecycle` 2.0.0 / `rm_session_columns` 1.2.0 / `rm_terminal_columns` 2.0.0 / `rm_terminal_quarantine_columns` 1.0.0（2026-12-15）**；此前 = **`session_lifecycle` 2.0.0 / `rm_session_columns` 1.1.0 / `rm_terminal_columns` 1.0.0（2026-12-13 裁决 V3/V4）**；首轮冻结 = **1.0.0（2026-12-13）**。

## 2026-12-15（续）—— 模块17 全面接线契约对齐：`rm_session_columns` 1.1.0 → **1.2.0（MINOR）** / `rm_terminal_columns` 1.0.0 → **2.0.0（MAJOR）** / `rm_terminal_quarantine_columns` **1.0.0 NEW**（s0601/Geass）

> **状态：LANDED**。授权链：人类 2026-12-15 本会话直接授权（原话「直接批准，直接授权拉起Geass执行」；绑定本次单次使用，不泛化）；依据 = `test_reports/anyaforger_full_wiring/P0/contract_proposal.md` + `P0/drafts/`。执行 = **Geass** 单写 `public/**`。**拉起路径（如实登记）**：本批经人类显式授权直拉 Geass（非 `governance_submit` contract 型通道），仅本批、不泛化。本批只改 `public/schema/session/**` 三文件（另登记 `module17/state_envelope` + `interface_stub/anyaforger_api.pyi` + `prokaryon/event_envelope` 1.4.0），未改其它契约语义；`session_lifecycle.schema.json` **保持 2.0.0 no-change**（已支持 `terminal_resumable` 三态/null 分工：新事件/投影 interrupted 显式 true\|false；持久化/legacy 允许 NULL=未回填/不可判定）。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `rm_session_columns.schema.json` | 1.1.0 → **1.2.0（MINOR）** | `$id`/version/$comment/description 1.2.0；新增 optional `run_start_seq`（`integer ≥0`，不入 required）；`x-columns.new.run_start_seq`（sql INTEGER NOT NULL DEFAULT 0 + evidence）；新增 `x-run-start-seq` 同源说明 | 12-14 L1 契约漂移补齐（projector DDL 有列 schema 未列） | 旧 1.1.0 行载荷仍合法（省略按 0 解释）；迁移/写库必须写入；下游 K1b 契约测试版本注释同步。改前 sha256 `4431314deaef05d5bb0abeb8e7e1c8e05423f5836712e11bdc596a6075577dde` → 改后 `a1571af5b09907ac1aef787c8cafc284e5d28a185fd4bb9ae8c400fe6ae4a133` |
| `rm_terminal_columns.schema.json` | 1.0.0 → **2.0.0（MAJOR）** | 按草案完整替换：对齐 `projector.py` 实际 DDL/INSERT 7 列（`session_id/run_id/reason/terminal_seq/terminal_event_id/interrupt_id/final_message_id`）；移除 required `resumable/error_code/fencing_token`，补 required `terminal_event_id/interrupt_id`；新增 `x-columns` / `x-derived-not-persisted` / `x-drift-resolution` / `x-readmodel-quarantine` | 契约与实际表列字面漂移（1.0.0 含不存在的列、缺实际存在的列） | **MAJOR（必填字段删除/新增）**：旧 1.0.0 伪列载荷（带 resumable/error_code/fencing_token）被拒；读面/迁移按 7 列；下游 K1b 新增 7 列契约测试。改前 `4e05b2ad6d3301bc701dc6c359b4797d826ecbbbc92300cf15f2dc383989c104` → 改后 `d4eb3226e59843d3ef8c1dab2654d3b7068a025090e164b505516f6d13909826` |
| `rm_terminal_quarantine_columns.schema.json` | **1.0.0 NEW** | Draft-07；6 列 `session_id/terminal_event_id/reason/run_id_raw/observed_at_ms/detail`，PK `(session_id, terminal_event_id)`，`additionalProperties:false`；`x-primary-key` / `x-write-policy`（ON CONFLICT DO NOTHING；不改 rm_session/rm_terminal、水位照常推进） | 12-14 L1-3 漂移补齐（此前仅代码 DDL，无公共 schema） | 新增契约，零存量破坏；sha256 `3fe9b8bdd27cdac1c501337c33729e2ff5470dd8ac94e7a68a548e9f0b235968` |

**决策依据与排除的替代方案**：① `rm_terminal_columns` 改 schema 对齐实际 7 列（2.0.0）而非补 DB 列——`resumable/error_code/fencing_token` 事实已在事件载荷 / `rm_session` / 信封落位，补列会形成第二真相与双写漂移，且无消费者需求（12-13 文档明确 rm_terminal 未加 resumable 列）；② `rm_session_columns.run_start_seq` 采用 optional 而非 required——保持 1.1.0 行载荷兼容（若 required 需同批改 modules 夹具，列为下游 K1b）；③ `session_lifecycle` no-change——已覆盖三态/null 分工。

**契约测试（本批 Geass 落盘自检，55/55 PASS；`_validate_drafts.py` 全 PASS）**：3 个新增/替换文件与草案逐字节一致；`rm_terminal` 2.0.0 真实 7 列行 ACCEPT、缺 `terminal_event_id` REJECT、旧带 `resumable/error_code/fencing_token` 行 REJECT、`run_id<0` REJECT；`rm_terminal_quarantine` 6 列行 ACCEPT、缺列/多余列 REJECT；`rm_session` 1.1.0 行（无 `run_start_seq`）ACCEPT、1.2.0 行（`run_start_seq=0`）ACCEPT、负值 REJECT；Draft-07 meta PASS。证据 = 本批落盘自检（未另落 `test_reports/`）。

**影响面 / 下游提示（登记，不扩展分析）**：`rm_session_columns` 下游 K1b 契约测试版本注释 1.2.0 同步；`rm_terminal_columns` 无生产 pin（注释/契约测试按 7 列新增）；`rm_terminal_quarantine_columns` 无既有引用（下游 K1b 新增 DDL/INSERT 对齐测试）；`module17/state_envelope` + `anyaforger_api.pyi` 为新增（M1 实现对齐、K1a/K2/G1 消费）。

**回滚**：恢复 `rm_session_columns` 1.1.0（sha256 `4431314d…577dde`）、`rm_terminal_columns` 1.0.0（sha256 `4e05b2ad…89c104`）；删除 `rm_terminal_quarantine_columns.schema.json`；撤销本条与根 `public/schema/CHANGELOG.md` 对应条目；不删历史条目。改前本文件 sha256 = `2fe4ff6fdc4f2cd41c9e5c8b8679502dd3c243d33bec7202378fca2cad3285cb`。

## 2026-12-13（续 3）—— 裁决 V3/V4 落地：终态引入 run 维（`session_lifecycle` 1.0.2 → **2.0.0 MAJOR** / `rm_session_columns` 1.0.2 → **1.1.0 MINOR** / `rm_terminal_columns` **1.0.0 NEW**；人类本会话裁决）

> **状态：LANDED**。执行 = **Geass** 单写 `public/**`。本批改 `public/schema/session/**` 三文件，并单独 MINOR `public/schema/prokaryon/event_envelope.schema.json`（1.3.0，run_id 字段）；**未改其它契约文件语义**。

### 一、直调登记（本次续接，仍单独成文）

| 项 | 值 |
|---|---|
| 拉起路径 | 人类在本会话**续接**直拉 Geass（非 `governance_submit` contract 型通道） |
| 裁决原话 | 「红队 6 漏洞全修；其中 V3/V4（`rm_terminal` 无 run 维导致 resume 后旧 run 迟到 terminal 误锁新 run / 读面分叉）走 s0601/Geass 契约。」 |
| 本批 Geass 会话（task_id，逐字，同上批） | `ses_d94ec8f77ffeZSyck3gKnVCNve` |
| task_id 来源（如实登记） | 同一 Geass 会话续接（运行时 opencode.db `session` 表：agent=Geass、title=「Geass 会话状态机契约 (@Geass subagent)」、parent_id=`ses_da1f25f46ffelXF5j9Fy0qIzK3`）。**拉起方应以 `task` 工具返回值复核**。 |
| 授权范围 | **仅本批、不泛化** |

### 二、决策依据（RT-V3 / RT-V4）

1. **RT-V3（高）**：`terminal(interrupted,resumable=true,run0)` → `message.user`（resume，run1 未锁存）→ 旧 run 的迟到 `session.terminal(completed, data.run_id=0)` → 新 run 被误判 `lifecycle=completed`、`terminal_locked=1`；`rm_terminal` 仍保留 run0 `interrupted`（PK=session_id + DO NOTHING）→ 两表矛盾。根因 = 设计 §六-2 要求按 `(session_id, run_id, terminal_seq)` 幂等，实现仅按 `session_id` 并忽略事件 `run_id`。
2. **RT-V4（中）**：`terminal(interrupted)` → resume → `status(busy)` → `terminal(completed)`；`rm_session=completed/run1`，`rm_terminal` 仍是 run0 `interrupted`（`terminal_seq=2`）；`rm_terminal` PK 无 run 维，新 run 终态 DO NOTHING，读面/归档看到陈旧 interrupted。
3. **修复方向**：终态载荷、`rm_terminal` 唯一键、`terminal_locked` 守卫全部引入 run 维；旧 run 迟到 terminal 只落 `rm_terminal(run_id=旧 run)` 历史行，**不得改写/锁存当前 run**；`rm_session.run_id` 与 `rm_terminal.run_id` 按当前 run 对齐。

### 三、版本语义（MINOR vs MAJOR）

| 文件 | 版本 | 判定 | 依据 |
|---|---|---|---|
| `session_lifecycle.schema.json` | 1.0.2 → **2.0.0** | **MAJOR** | `session.terminal_payload` 新增**必填** `run_id`，终态键由 session 级改为 `(session_id, run_id)`；必填性/键变 = 破坏面。 |
| `rm_session_columns.schema.json` | 1.0.2 → **1.1.0** | **MINOR** | 行形状不变；新增 `x-terminal-run-isolation` / `x-rm-terminal-consistency` 语义说明；`$ref` 升至 2.0.0。 |
| `rm_terminal_columns.schema.json` | — → **1.0.0 NEW** | **NEW（键变 MAJOR 记录）** | 首次为 `rm_terminal` 落公共契约；唯一键 `(session_id, run_id)`，旧键 `session_id` 记入 `x-previous-key`（对既有实现属 MAJOR 键变）。 |
| `prokaryon/event_envelope.schema.json` | 1.2.0 → **1.3.0** | **MINOR** | `session_terminal_data` 新增**可选** `run_id`；新写者必须提供，legacy 缺失按 `run=0`；既有字段/必填性零变更。 |

### 四、文件与版本

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `public/schema/session/session_lifecycle.schema.json` | 1.0.2 → **2.0.0（MAJOR）** | `session_terminal_payload` 新增必填 `run_id`（integer ≥0）；新增顶层 `x-terminal-run-dedup`（run_key / idempotency_key / rm_terminal 唯一键 / rm_session 对齐 / legacy 兼容）；`x-transitions` 增加 `session.terminal(run_id=当前 run)` 与旧 run 丢弃；`x-invariants` 增加 run 维终态恰一次/run 隔离；`$id`/version/schema_version 2.0.0。 | RT-V3/V4；设计 §六-2。 | 终态载荷必填字段/键变；四轴/status/迁移其余语义不变。 |
| `public/schema/session/rm_session_columns.schema.json` | 1.0.2 → **1.1.0（MINOR）** | `$ref` 升至 `session-lifecycle:2.0.0`；`terminal_locked`/`terminal_resumable` 描述限定「仅当前 run_id」；新增 `x-terminal-run-isolation` 与 `x-rm-terminal-consistency`；`$id`/version 1.1.0。 | 把 run 隔离写入 rm_session 读面规则。 | 行形状不变；旧行仍可读；新写者按 run 守卫。 |
| `public/schema/session/rm_terminal_columns.schema.json` | **1.0.0（NEW）** | 新增 `rm_terminal` 列契约：唯一键 `(session_id, run_id)`；幂等键 `(session_id, run_id, terminal_seq)`；`x-previous-key` 记旧 `session_id` 键；`x-run-isolation` / `x-migration-rules`；终态语义 allOf。 | RT-V4；为 rm_terminal 落 run 维公共契约。 | 新契约；迁移脚本/读面按 run_id。 |
| `public/schema/prokaryon/event_envelope.schema.json` | 1.2.0 → **1.3.0（MINOR）** | `session_terminal_data` 新增可选 `run_id`（integer ≥0）；终态唯一性描述改为 per-`(session_id, run_id)`；新增 `x-run-id-compat`；`$id`/version/$comment 1.3.0。 | 事件层承载 run 维；legacy 兼容。 | 旧事件缺 run_id 仍合法（按 run=0）；新写者必须提供。单独登记于 `prokaryon/CHANGELOG.md`。 |

**落盘指纹（本批后）**：
- `session_lifecycle.schema.json`：`78BBCC7DAB2BB522248DEFBDD4B4FB7597AB28F799B05C2E0D6338F24250E9DC`
- `rm_session_columns.schema.json`：`4431314DEAEF05D5BB0ABEB8E7E1C8E05423F5836712E11BDC596A6075577DDE`
- `rm_terminal_columns.schema.json`：`4E05B2AD6D3301BC701DC6C359B4797D826ECBBBC92300CF15F2DC383989C104`
- `prokaryon/event_envelope.schema.json`：`DC2990EB8BF5F90FF2D1B861C6614C5099923E227EEB3E70E489FF32EC11D0E0`

### 五、契约测试（红先证两跑制）

- JSON parse + Draft-07 meta PASS（4 文件）。
- 跨文件 `$ref`：`rm_session_columns` → `session-lifecycle:2.0.0` 经 `referencing.Registry` 解析 PASS。
- **123 cases / 0 failed**。
  - GREEN：`session.terminal` 带 `run_id=0/1`；`rm_terminal` run0 interrupted + run1 completed 两行均合法且键不同；`rm_session` starting/running/terminal 各轴一致；`event_envelope` 带 `run_id` 与 legacy 无 `run_id` 均 ACCEPT。
  - RED：`session.terminal` 缺 `run_id` / `run_id<0` 被拒；`rm_terminal` 缺 `run_id` / `run_id<0` / `terminal_seq<0` / failed 无 error_code / interrupted 无 resumable 被拒；**session-id-only 唯一键被约定检查拒绝**；**旧 run 迟到 terminal 不得锁新 run**（行为规则断言）；**session-only 规则会误锁新 run（bug 可检出）**；`event_envelope` 的 `run_id<0` / 字符串被拒。
- 证据：本批落盘自检输出（123/123 PASS）；测试脚本按边界未落 public/。

### 六、影响面与未闭合项

- **实现（必须同步）**：reducer 读取并校验事件 `run_id`；`run_id != 当前 run` 的迟到 terminal 只落 `rm_terminal` 历史行，不改 `rm_session.lifecycle/terminal_locked/terminal_resumable`；`rm_terminal` PK 迁移为 `(session_id, run_id)`；读面按 `run_id` 对齐 `rm_session` 与 `rm_terminal`。
- **契约（已做/待做）**：本批完成 `session/**` 与 `prokaryon/event_envelope` 1.3.0；其它消费 `session_terminal_data` 的读模型需容忍/利用可选 `run_id`。
- **未闭合**：legacy `rm_terminal` 行的 `run_id` 回填（单 run 默认 0 或取 `rm_session.run_id`；多 run 历史不可自动判定，需人类裁决）；设计档/锚点由主线程同步；RT-V1/V2、RT-GF1/GF2 属 reducer/迁移实现修复（若需改 `session.created`/`session.status` 载荷，另行 s0601）。
- **边界**：本批只改 `public/schema/session/**` + `public/schema/prokaryon/event_envelope.schema.json`（run_id 字段，单独登记）+ CHANGELOG；未动 `.trae/`、`modules/`。

### 七、回滚

- 恢复 `session_lifecycle` 1.0.2（SHA-256 `D64D7E912C999F422FB65B6BA462BD544FB9CDE3845409EA9518EC09A2C6A920`）、`rm_session_columns` 1.0.2（SHA-256 `123F8A73DAD4AEA1B6CFB140FE45F73538F8A8AD08D90E42ED2C518C4DE792A2`）；删除 `rm_terminal_columns.schema.json`；恢复 `event_envelope` 1.2.0（移除 `run_id` 属性、`x-run-id-compat`，恢复 1.2.0 的 `$id`/version/$comment/description；本批前未记录 1.2.0 SHA-256，按版本库/备份恢复）；撤销本条目与 prokaryon/全局 CHANGELOG 对应条目。
- 1.0.2 基线指纹见上；1.0.0 首轮冻结指纹见下一条目。

## 2026-12-13（续 2）—— 裁决 A 落地：`session.status(status=idle)` ⇒ `lifecycle=starting`（`session_lifecycle` 1.0.1 → **1.0.2 PATCH** / `rm_session_columns` 1.0.1 → **1.0.2 PATCH**；人类本会话裁决）

> **状态：LANDED**。执行 = **Geass** 单写 `public/**`。本批只改 `public/schema/session/**` 两个 schema 的转移/派生说明与版本引用，**未改其它契约文件语义**。

### 一、直调登记（本次续接，仍单独成文）

| 项 | 值 |
|---|---|
| 拉起路径 | 人类在本会话**续接**直拉 Geass（非 `governance_submit` contract 型通道） |
| 裁决原话 | 「`session.status(status=idle)`（turn 结束/等下一句）⇒ `lifecycle=starting`（idle=没在跑，回待命），`state` 派生 `idle` 自洽，消除 `running + state=idle` 缝隙。」 |
| 本批 Geass 会话（task_id，逐字，同上批） | `ses_d94ec8f77ffeZSyck3gKnVCNve` |
| task_id 来源（如实登记） | 同一 Geass 会话续接（运行时 opencode.db `session` 表：agent=Geass、title=「Geass 会话状态机契约 (@Geass subagent)」、parent_id=`ses_da1f25f46ffelXF5j9Fy0qIzK3`）。**拉起方应以 `task` 工具返回值复核**。 |
| 授权范围 | **仅本批、不泛化** |

### 二、决策依据

1. `idle` 语义 = turn 结束/等下一句（没在跑），应回待命 `starting`；`busy` 语义 = 执行中，映射 `running`。
2. 这样 `state` 派生 `starting→idle`、`running→busy` 自洽，消除旧口径下 `running + state=idle` 的缝隙（若 reducer 把 idle 错误映射为 running，row schema 会直接拒绝）。
3. 本批只加显式映射/转移注解与不变式，不改 status 枚举（仍 `busy|idle`）、不改其它轴/终态/迁移规则。

### 三、版本语义

- 1.0.1 → **1.0.2（PATCH）**：新增/澄清 `status→lifecycle` 映射与转移注解、`$ref` 跟随；不改 payload 形状/必填性/枚举。无下游破坏。
- 若下游 reducer 已按旧口径把 `idle` 映射为 `running`，需同步改为 `starting`——属实现适配，不是契约 MAJOR。

### 四、文件与版本

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `public/schema/session/session_lifecycle.schema.json` | 1.0.1 → **1.0.2（PATCH）** | `$id`/`version`/`schema_version` 1.0.2；新增 `x-status-lifecycle-map`（`busy→running` / `idle→starting`）+ note；`x-transitions` 增加 `starting --status=idle--> starting`、`running|suspended|stalled --status=idle--> starting`；`x-invariants` 增加 status↔lifecycle 不变式；`lifecycle.meaning` 与 status 描述同步。 | 人类裁决 A：idle=turn 结束/等下一句，回待命；消除 running+state=idle 缝隙。 | 仅转移/派生注解与不变式；status 枚举/四轴/终态不变。 |
| `public/schema/session/rm_session_columns.schema.json` | 1.0.1 → **1.0.2（PATCH）** | `$id`/`version` 1.0.2；全部 `$ref` 升至 `urn:eureka:session:session-lifecycle:1.0.2`；`x-event-status-mapping.idle` 改为 `lifecycle=starting`；新增 `x-state-derivation-note`（`starting→idle` / `running→busy` 自洽，禁止 `running+state=idle`）。 | 跟随主 schema 版本；把派生自洽写清。 | `x-state-derivation` 不变；迁移列/规则不变。 |

### 五、契约测试（红先证两跑制）

- JSON parse + Draft-07 meta PASS（两文件）。
- 跨文件 `$ref`：`rm_session_columns` → `session_lifecycle` **1.0.2** 经 `referencing.Registry` 解析 PASS。
- **79 cases / 0 failed**（1.0.1 的 74 例 + 1 row RED + 4 annotation checks）。
  - GREEN：`x-status-lifecycle-map == {busy:"running", idle:"starting"}`；`row.x-event-status-mapping.idle` 以 `lifecycle=starting` 开头；`x-transitions` 含 `status=idle)--> starting`；row `starting + state=idle` ACCEPT。
  - RED：row **`lifecycle=running + state=idle`** 被拒（即 idle 若被错误映射为 running，row schema 直接拒绝）；row **`lifecycle=starting + state=busy`** 被拒；变异映射 `{busy:"running", idle:"running"}` 被 mapping 断言拒绝。
- 证据：本批落盘自检输出（79/79 PASS）；测试脚本按边界未落 public/。

### 六、影响面与未闭合项

- **影响面**：projector reducer 必须把 `session.status(status=idle)` 投影为 `lifecycle=starting`；migration 的 `state=idle→starting` 已自洽；UI/读模型无新字段。
- **未闭合项**：继承 1.0.1 条目的全部未闭合项（`event_envelope` MINOR；legacy `terminal_resumable`/`liveness`/`run_id` 回填；TX-1 `terminal_event` 合并边界；旧写面退役；设计档 §四 由主线程同步）。**新增**：无（`idle→starting` 已闭合）。

### 七、回滚

- 将两 schema 恢复到 1.0.1 内容（`$id`/`version`/`schema_version`、`x-status-lifecycle-map`/note、`x-transitions`、`x-invariants`、`$ref`、描述），撤销本条。
- 1.0.1 落盘指纹：`session_lifecycle.schema.json` SHA-256 = `D64D7E912C999F422FB65B6BA462BD544FB9CDE3845409EA9518EC09A2C6A920`；`rm_session_columns.schema.json` SHA-256 = `123F8A73DAD4AEA1B6CFB140FE45F73538F8A8AD08D90E42ED2C518C4DE792A2`。
- 1.0.2 落盘指纹：`session_lifecycle.schema.json` SHA-256 = `0F2D7F90B39CD320EDBE99D4FFDB8F7E45F6F8E377E5F05C767BD70AEDFF6DA8`；`rm_session_columns.schema.json` SHA-256 = `3366F1755812C953A953B254C280D21D3694899FA075D4785EB792C8C81E0C16`。

## 2026-12-13（续）—— 裁决落地：`session.status.status` 枚举 `running|idle` → `busy|idle`（`session_lifecycle` 1.0.0 → **1.0.1 PATCH** / `rm_session_columns` 1.0.0 → **1.0.1 PATCH**；人类本会话裁决）

> **状态：LANDED**。执行 = **Geass** 单写 `public/**`。本批只纠正 `public/schema/session/**` 两个 schema 的 status 枚举与派生说明，**未改其它契约文件语义**。

### 一、直调登记（本次续接，仍单独成文）

| 项 | 值 |
|---|---|
| 拉起路径 | 人类在本会话**续接**直拉 Geass（非 `governance_submit` contract 型通道） |
| 裁决原话 | 「`session.status` 原始 `status` 字段**沿用 `busy|idle`**；`lifecycle` 轴由 `busy→running` 派生。不强制运行期改发 `running`。」 |
| 本批 Geass 会话（task_id，逐字，同上批） | `ses_d94ec8f77ffeZSyck3gKnVCNve` |
| task_id 来源（如实登记） | 同一 Geass 会话续接（运行时 opencode.db `session` 表：agent=Geass、title=「Geass 会话状态机契约 (@Geass subagent)」、parent_id=`ses_da1f25f46ffelXF5j9Fy0qIzK3`）。**拉起方应以 `task` 工具返回值复核**。 |
| 授权范围 | **仅本批、不泛化** |

### 二、决策依据

1. 人类裁决：`session.status` 的原始字段就是 `busy|idle`（内核既有 `session.status(busy)` 语义）；1.0.0 把 status 枚举写成 `running|idle` 是**契约超前于运行时**的标注错误。`lifecycle` 轴应由 `busy` 派生为 `running`，运行期**不强制**改发 `running`。
2. 因此把 canonical `status` 枚举纠正为 `busy|idle`，并在载荷描述/`x-status-aliases` 中注明：`busy` 派生 `lifecycle=running`；`running` 仅只读别名（消费者可归一化，写者不得发射）。
3. `rm_session` 侧的 `state` 派生 `running→busy` 原本已正确（`x-state-derivation`），本批仅同步 `$ref` 至 1.0.1 并补 `x-event-status-mapping` 说明，不改迁移语义。

### 三、版本语义（PATCH 依据与重判条件）

- 1.0.0 → **1.0.1（PATCH）**：本次为**首轮冻结后、任何下游实现/消费落地前**的裁决纠正（1.0.0 于同日刚落盘，尚无 projector/execution/migration/UI 消费者）；语义上把 status 恢复到原始运行时字段 `busy|idle`，与既有 `session.status(busy)` 对齐。
- **重判条件**：若在落地前发现已有按 1.0.0 `running` 实现的消费者，则本次应改判 **MAJOR 2.0.0** 并重新走 s0601 裁决；当前确认无下游实现。

### 四、文件与版本

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `public/schema/session/session_lifecycle.schema.json` | 1.0.0 → **1.0.1（PATCH）** | `$id`/`version`/`schema_version` 1.0.1；`session.status.status.enum` `["running","idle"]` → `["busy","idle"]`；`liveness=suspended` 条件 `status` const `running` → `busy`；描述与 `x-transitions` 改为 `status=busy`（注明 `busy ⇒ lifecycle=running`）；新增 `x-status-aliases.running`（只读别名→busy，不可写）。 | 人类裁决：原始 status 字段沿用 busy\|idle；不强制运行期改发 running。 | 仅 `session.status` 载荷；四轴/终态/迁移语义不变。 |
| `public/schema/session/rm_session_columns.schema.json` | 1.0.0 → **1.0.1（PATCH）** | `$id`/`version` 1.0.1；全部 `$ref` 升至 `urn:eureka:session:session-lifecycle:1.0.1`；新增 `x-event-status-mapping`（busy→lifecycle=running / idle→非 running / running 只读别名→busy）；`terminal_locked` 描述补 `session.status(status=busy\|idle)` 用词。 | 跟随主 schema 版本；把 status 派生规则写清。 | `state` 派生 `running→busy` 不变；迁移列/规则不变。 |

### 五、契约测试（红先证两跑制）

- JSON parse + Draft-07 meta PASS（两文件）。
- 跨文件 `$ref`：`rm_session_columns` → `session_lifecycle` **1.0.1** 经 `referencing.Registry` 解析 PASS。
- **74 cases / 0 failed**（在 1.0.0 的 73 例基础上新增 1 例 RED）。
  - GREEN：`{status:"busy"}`、`{status:"busy",liveness:"active"}`、`{status:"busy",liveness:"stalled"}`、`{status:"busy",liveness:"suspended",suspend_kind:"task"}`、`{status:"idle"}`、`{status:"idle",lease_expired:true}`。
  - RED：**`{status:"running"}`**（`running` 非 canonical enum，仅只读别名）；`{status:"idle",liveness:"active"}`；`{status:"busy",liveness:"suspended"}`（缺 `suspend_kind`）；`{status:"busy",suspend_kind:"task"}`（缺 `liveness=suspended`）；`{status:"stopping"}`；`{status:"busy",liveness:"busy"}`。
- 证据：本批落盘自检输出（74/74 PASS）；测试脚本按边界未落 public/。

### 六、影响面与未闭合项

- **影响面**：与 1.0.0 条目一致；本批把 status 枚举纠正为 `busy|idle`，**降低**运行期改动（内核原本就发 `busy`）。下游 `prokaryon/event_envelope` 仍需单独 MINOR 新增 `session.status` 类型 + `session_terminal_data.resumable`（本批未执行）；其 `session.status` data 的 `status` 应按 `busy|idle` 定义。
- **未闭合项**：继承 1.0.0 条目的全部未闭合项（legacy `terminal_resumable` / `liveness` / `run_id` 回填；`event_envelope` MINOR；TX-1 `terminal_event` 合并边界；旧写面退役）。**新增**：`running` 只读别名的消费侧归一化策略（接受并转 busy / 直接拒绝）由下游实现自行裁决，本契约只声明其非 canonical、不可写。
- **设计档同步（`.trae/`，非 Geass 写面）**：`.trae/documents/20261213_模块17_会话状态机四轴reducer设计.md` §四 的 `status=running|idle` 表述已被本裁决覆盖为 `busy|idle`；由主线程更新设计档/锚点（Geass 按边界不写 `.trae/`）。

### 七、回滚

- 将两 schema 恢复到 1.0.0 内容（`$id`/`version`/`schema_version`、status enum、条件、`$ref`、描述、`x-status-aliases`/`x-event-status-mapping`），撤销本条。
- 1.0.0 落盘指纹：`session_lifecycle.schema.json` SHA-256 = `B985ED55E34BD73E9291C6147F20B452254019CC0232894180C3C60639BE578C`；`rm_session_columns.schema.json` SHA-256 = `42B4CF8E76AE427E18A1EECBA96E7289B7CFD7D967E96C98070F6FF35CB92E48`。
- 1.0.1 落盘指纹：`session_lifecycle.schema.json` SHA-256 = `D64D7E912C999F422FB65B6BA462BD544FB9CDE3845409EA9518EC09A2C6A920`；`rm_session_columns.schema.json` SHA-256 = `123F8A73DAD4AEA1B6CFB140FE45F73538F8A8AD08D90E42ED2C518C4DE792A2`。

## 2026-12-13 —— 模块17 会话状态机四正交轴首轮冻结（`session_lifecycle` 1.0.0 NEW / `rm_session_columns` 1.0.0 NEW；人类本会话显式授权直拉 Geass）

> **状态：LANDED**。执行 = **Geass** 单写 `public/**`。本批只新增文件，**未修改任何既有契约文件的语义**。

### 一、直调登记（本次单独成文）

| 项 | 值 |
|---|---|
| 拉起路径 | **人类在本会话显式授权直拉 Geass**（非 `governance_submit` contract 型通道） |
| 授权原话 | 「正式契约、全面授权、直接 Geass 落盘」 |
| 设计依据 | `.trae/documents/20261213_模块17_会话状态机四轴reducer设计.md`（重点 §三 / §四 / §九 / §十） |
| 本批 Geass 会话（task_id，逐字） | `ses_d94ec8f77ffeZSyck3gKnVCNve` |
| task_id 来源（如实登记） | 运行时 `~/.local/share/opencode/opencode.db` 的 `session` 表：`agent=Geass`、`title=「Geass 会话状态机契约 (@Geass subagent)」`、`directory=D:/eureka_agent`、`parent_id=ses_da1f25f46ffelXF5j9Fy0qIzK3`、`time_created=1797092765832`。**拉起方应以 `task` 工具返回值为最终权威复核**（`rules-7-a` §二：task_id 由拉起方捕获；本值列为运行时可观测候选，非子代理自述）。 |
| 授权范围 | **仅本批、不泛化**；不构成后续长期通行证 |

### 二、决策依据（为什么变更）

1. 旧模型把「会话 run 生命周期 / 进度 / 等待种类 / 链路」四个正交语义压进 `state` + `terminal_reason` 两个字段，导致：终态被后续 `session.status(busy)` 覆盖（`state=busy + terminal_reason=interrupted` 自相矛盾）、provider 瞬态被误判 `failed`、`task` 同步等待被误判「卡死」、`reasoning-only` stop 被误判 `completed`（设计档 §一根因）。
2. 同一「会话状态」被 5 个互不同步的写面（`rm_session.state` / 内存 `sess.state` / `pool.mark_state` / `liveness_state` / `phase`）分别写入，无单一真相源；恢复路径（reconcile/reclaim/安全阀）直接写状态，与正常收口竞写、处处不幂等（设计档 §一-2/4）。
3. 因此需要把语义拆成**四正交轴**并以**事件账本为唯一真相 + 单一 reducer 为唯一写者 + 终态单调锁存**，把轴取值与事件载荷冻结为公共契约，供 projector / migration / UI 同源消费。

### 三、排除的替代方案（否决理由）

| 替代方案 | 否决理由 |
|---|---|
| 继续扩展单一 `state` 枚举（把 `suspended`/`stalled`/`transport` 都塞进一根轴） | **轴不正交**：`transport` 与 `lifecycle` 混写会重现「链路异常改生命周期」根因；`suspended`/`stalled`/`terminal` 语义混杂，无法区分「合法等待」与「僵死」。 |
| 只改代码、不落公共契约（私有状态机） | 跨模块（projector / migration / UI）无单一真相源，契约漂移不可审计；会重复旧「5 个互不同步写面」的问题。 |
| 修改既有 `terminal/terminal_event.schema.json` 承载四轴 | TX-1 终态真相已冻结（交易/确认字段），本批边界要求「只新增、不改既有语义」；模块17 语义载荷作为**新契约面并存**，并在头部标注边界。 |
| 将 `transport` 持久化进 `rm_session` | 设计 §九 的迁移列清单不含 `transport`；链路属运行期轴，落库会把瞬态写成持久状态，违背「`transport` 永不产生/改变 `lifecycle`」。 |
| 在 `rm_session` row schema 中强制 legacy `interrupted` 的 `terminal_resumable` 非空 | 存量无法区分「传输断（可续）」与「用户显式 stop（不可续）」；臆测 `true` 会让 P3 误续跑。本批保持 `NULL = 迁移未回填/不可判定` 并登记 open item，待人类裁决回填策略。 |

### 四、文件与版本

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `public/schema/session/session_lifecycle.schema.json` | **1.0.0（NEW / 首轮冻结）** | 冻结四正交轴取值：`lifecycle` = `starting/running/completed/failed/interrupted`；`liveness` = `active/suspended/stalled`；`suspend_kind` = `task/question/io/phase`；`transport` = `normal/reconnecting/abnormal/disconnected_confirmed`。定义 `session.status` 载荷（`status` / `liveness?` / `suspend_kind?`）与 `session.terminal` 载荷（`reason` / `resumable`[仅 interrupted 必带 true\|false] / `error_code`[failed 必带非空] / `final_message_id`）。固化轴适用域、状态转移与硬不变量（`x-*` 注释）。 | 四轴语义与事件载荷需唯一真相源；防止各写面各自解释。 | 新增契约，既有消费者零破坏；下游 projector / execution / UI / migration 需按此实现。 |
| `public/schema/session/rm_session_columns.schema.json` | **1.0.0（NEW / 首轮冻结）** | 冻结 `rm_session` 迁移列：new = `run_id` / `lifecycle` / `liveness` / `suspend_kind` / `terminal_locked` / `terminal_resumable`；legacy 只读兼容 = `state`（由 `lifecycle` 派生）/ `terminal_reason`（终态与 `lifecycle` 同值）。含 `x-columns`（SQL 类型/约束/writable）、`x-migration-rules`（旧→新映射、幂等、guard、post-conditions）。 | 迁移脚本需要可消费的列契约与映射规则；同时钉死 `state`/`terminal_reason` 只读降级，防止新写者续写旧字段。 | 迁移脚本 / DB 读模型；旧列保留兼容，不删除。 |
| `public/schema/session/CHANGELOG.md` | — | 本文件（族版本记录）。 | rules-3 §六版本化要求。 | 文档。 |

> **版本语义**：本批为**新增契约族首轮冻结**，两侧文件均为 `1.0.0`；不存在既有契约版本推进，故无 MAJOR/MINOR 递进。**下游** `prokaryon/event_envelope.schema.json` 若要承载 `session.status` 事件，需**单独**做 MINOR（本批按边界未执行，见 §六）。

### 五、契约测试（红先证两跑制）

**结构校验**：两文件均为合法 JSON；均通过 Draft-07 meta-schema（`Draft7Validator.check_schema`）。跨文件 `$ref`（`rm_session_columns` → `session_lifecycle` 的 `urn:...#/definitions/*`）用 `referencing.Registry` 解析通过。

**全量结果：73 cases / 0 failed**（GREEN = 合法载荷必须 ACCEPT；RED = 反事实载荷必须 REJECT，判据非恒真）。

代表性判据：

| 类型 | GREEN（ACCEPT） | RED（REJECT） |
|---|---|---|
| 四轴投影 | `running + suspended + task`；`completed + locked`；`interrupted + resumable=true/false`；`transport=disconnected_confirmed` 与 `completed` 正交共存 | `lifecycle=suspended`（错轴）；`running + liveness=null`；`completed + liveness=active`；`suspended + suspend_kind=null`；`active + suspend_kind=task`；`completed + terminal_locked=false`；`running + terminal_locked=true`；`interrupted + terminal_resumable=null`；`completed + terminal_resumable=true` |
| `session.status` 载荷 | `{status:"running"}`；`{status:"running",liveness:"suspended",suspend_kind:"task"}`；`{status:"idle"}`；`idle` 可带 `lease_expired` 扩展 | `{status:"idle",liveness:"active"}`；`{status:"running",liveness:"suspended"}`（缺 `suspend_kind`）；`{status:"running",suspend_kind:"task"}`（缺 `liveness=suspended`）；`{status:"stopping"}` |
| `session.terminal` 载荷 | `completed`（`final_message_id` 合法）；`interrupted + resumable=true/false`；`failed + error_code="resource"`；带信封扩展字段（`session_id`/`terminal_seq`/`fencing_token`） | `failed` 缺 `error_code`；`failed + error_code=""`；`interrupted` 缺 `resumable`；`interrupted + resumable=null`；`completed + resumable=true`；`completed + error_code`；`interrupted + error_code`；`reason=bogus`；`final_message_id="msg_short"` |
| `rm_session` 行 | `starting→state=idle`；`running→busy`；`completed/failed/interrupted→terminal` 且 `terminal_locked=1`；`interrupted + terminal_resumable=NULL`（legacy 未回填） | `running + state=idle`；`completed + state=busy`；`running + terminal_locked=1`；`completed + terminal_reason=failed`；`starting + terminal_reason=interrupted`；`completed + terminal_resumable=1`；`terminal_locked=2`；额外 `transport` 列 |

**证据**：本批落盘自检输出（73/73 PASS）。按「本批只写 `public/schema/session/`」边界，测试脚本未落 public/（脚本位于系统临时目录，可复算命令 = `python <temp>/test_session_contracts.py`；测试矩阵已在上表完整登记）。

### 六、影响面登记（按信封 `impact` 口径；三级分级）

**受影响资产类型**：契约（本批新增）+ 实现分支（projector / execution / migration）+ 测试入口（实现侧四轴单测）+ 读模型（`/state` / UI）。替身 = 无；规则模板 = 无；模块拆分 = 无。

| 分级 | 项 | 说明 |
|---|---|---|
| **必须立即阻断** | 无 | 本批只新增契约，未改既有契约语义；既有 schema 校验与消费者零破坏。 |
| **必须同步更新** | ① 实现分支：`modules/模块i_EurekaProkaryon` projector reducer + execution writers | 事件账本为唯一真相；任何非投影器进程不得直接写 `state`/`lifecycle`/`terminal`；恢复路径（reconcile/reclaim/安全阀/watchdog）改为**只 append 事件**（设计 §七）。 |
| | ② 实现分支：`rm_session` migration 脚本 | 按 `rm_session_columns.schema.json` 的 `x-migration-rules` 执行；**幂等**、只改本契约列、可重跑；legacy `interrupted` 的 `terminal_resumable` 保持 `NULL`。 |
| | ③ 契约：`public/schema/prokaryon/event_envelope.schema.json` | 当前 `type.enum` **不含 `session.status`**，且 `session_terminal_data` 不含 `resumable`；若要经 durable 信封落账，需**单独 s0601 MINOR**（新增 `session.status` 类型 + data 定义；`session_terminal_data` 增可选 `resumable`）。**本批按边界未修改**。 |
| | ④ 读模型：`public/schema/terminal/session_state_view.schema.json` / `/state` API | 旧 `state` 作为兼容投影；四轴需在读模型/API 透出（本批未改）。 |
| **可延后复核** | UI 双轴呈现（模块12 / 模块8）、blackbox 投影、文档同步 | 不阻断后端闭合；按实现顺序 §十二 后续波次复核。 |

### 七、未闭合项（显式登记）

1. **legacy `interrupted` 行的 `terminal_resumable` 回填默认值未裁决**：本批保持 `NULL = 迁移未回填/不可判定`，**不得解释为 `true`**；新事件/新投影必须显式 `true|false`。回填策略（默认 true / false / 维持 null）待人类裁决。
2. **`event_envelope` 下游 MINOR 未执行**：`session.status` 类型与 `session_terminal_data.resumable` 需单独 s0601（本批边界外）。
3. **模块17 `session.terminal` 语义载荷与 TX-1 `terminal_event` 的边界**：本契约不重定义 TX-1 的交易/确认字段（`terminal_id` / `transaction_id` / `confirmed_at` 等）；若两者要合并为同一 durable 事件，需下游契约变更裁决（本批未决）。
4. **旧写面退役**：`sess.state` / `pool.mark_state` / `rm_session.state` 的直写需在实现侧停止；本批仅提供契约与只读降级口径，不代实现侧改动。
5. **legacy `state='busy'` 行的 `liveness` 回填默认值未裁决**：`x-migration-rules` 示例映射用 `active`（避免迁移瞬间误杀），但可能掩盖真实 `stalled`；迁移脚本落地前须由人类裁决。
6. **legacy `run_id` 回填默认 0**：若存量存在多 run 历史，需事件侧回算；本批未定。

### 八、回滚

- 删除本批新增的 `public/schema/session/`（2 个 schema + 本 CHANGELOG），撤销 `public/schema/CHANGELOG.md` 顶部对应条目。
- **本批未修改任何既有契约文件**，无需恢复既有 schema。
- 改前基线：`public/schema/session/` 不存在；`public/schema/CHANGELOG.md` SHA-256 = `C9A4F4C01F989371F3455D8215BCA9D0879F83E99B1368B4478E06A4F8192BE0`（366 行）。
- 落盘后文件指纹：`session_lifecycle.schema.json` SHA-256 = `B985ED55E34BD73E9291C6147F20B452254019CC0232894180C3C60639BE578C`；`rm_session_columns.schema.json` SHA-256 = `42B4CF8E76AE427E18A1EECBA96E7289B7CFD7D967E96C98070F6FF35CB92E48`。
