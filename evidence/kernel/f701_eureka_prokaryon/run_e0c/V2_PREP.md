# V2 提交准备包（E0C-V2-PREP）

> **状态：PREPARED / NOT SUBMITTED / 零 `public/` 直写。**
> 任务：产出 `public/schema/prokaryon/` 五目标的**完整候选内容** + `governance_submit` payload；提交与落盘由主线程 / Geass 执行。
> 生成时间：2026-11-11 01:07（CST，本机墙钟）。起点 00:59:24，总 wall ≈ **8 分钟**。
> 写面（唯一）：`modules/模块i_EurekaProkaryon/compat/proposed_schemas/prokaryon/**`、`test_reports/f701_eureka_prokaryon/run_e0c/V2_SUBMIT_PAYLOAD.json`、本文件。

---

## 一、文件清单（含字节）

| 文件 | 字节 | 性质 |
|---|---:|---|
| `compat/proposed_schemas/prokaryon/event_envelope.schema.json` | 15783 | JSON Schema draft-07（候选，未落 public） |
| `compat/proposed_schemas/prokaryon/session_state.schema.json` | 7689 | 同上 |
| `compat/proposed_schemas/prokaryon/http_api.schema.json` | 25663 | 同上 |
| `compat/proposed_schemas/prokaryon/config_keys.schema.json` | 12202 | 同上 |
| `compat/proposed_schemas/prokaryon/CHANGELOG.md` | 3273 | 版本登记（1.0.0 首版四条 + 版本规则） |
| `test_reports/f701_eureka_prokaryon/run_e0c/V2_SUBMIT_PAYLOAD.json` | 9291 | 5 条 contract payload + G-6 deferred + open_questions |
| `test_reports/f701_eureka_prokaryon/run_e0c/V2_PREP.md` | 本文件 | 依据 / 差异 / 闸门 / 自检 |

**目录内文件数 = 5**（4 JSON schema + CHANGELOG.md），与断言一致。

---

## 二、每个 schema 的实现依据（文件:行）

> 原则：契约文本与实现冲突时**以实现为准**，差异登记于 §三。行号基于本包读取时的 HEAD 工作区。

### 1. `event_envelope.schema.json`

| 约束 | 实现依据 |
|---|---|
| 11 字段集合（字段即列名） | `event/store.py:70-82` `ENVELOPE_FIELDS` |
| `event_id` 形如 `^evt_[a-z0-9]{20,32}$` | `event/store.py:65` `EVENT_ID_RE`；`session/ids.py:25-26` |
| `aggregate_id` 形如 `^ses_[a-z0-9]{20,32}$` | `event/store.py:66` `AGGREGATE_ID_RE` |
| 必填最小集 + 未知字段拒绝 | `event/store.py:85` `_REQUIRED_FIELDS`；`:165-171` |
| `type` 点分小写 | `event/store.py:67` `TYPE_RE` |
| `durable` 恒 true | `event/store.py:196-202` |
| `schema_version >= 1` | `event/store.py:204-206` |
| `seq >= 0`（可省略，由写者分配） | `event/store.py:208-210, 414-426` |
| `appended_at_ms` 同 aggregate 严格递增 | `event/store.py:729-748` |
| `causation_id` 必须是已存在 event_id、不得自指 | `event/store.py:219-227, 429-441` |
| `correlation_id` 非空串或 null | `event/store.py:229-235` |
| `fencing_token >= 1` 且须匹配 active lease | `event/store.py:192-194, 698-715` |
| `session.created` data | `session/execution.py:227-238` |
| `message.user` data | `session/execution.py:374-382` |
| `message.assistant` data（含 usage/http_status/tool_calls） | `session/execution.py:552-575` |
| `part.text` data | `session/execution.py:588-595` |
| `part.text.delta`（legacy） | `session/execution.py:456-459` |
| `tool.call` / `tool.result` data | `session/execution.py:615-640` |
| `session.terminal` data（含 error_code/error_details） | `event/store.py:510-567`；`architecture_contract@1.json:105-109` |
| 终态恰好一次 / 终态后拒绝 | `contracts/truth_hot_contract@0.json:84-98`；`event/store.py:405-412` |

### 2. `session_state.schema.json`

| 约束 | 实现依据 |
|---|---|
| 帧 11 字段 | `session/execution.py:87-100` `SessionState.frame()` |
| `state ∈ {idle,busy,terminal}` | `session/execution.py:64`；`contracts/execution_contract@0.json:15, 223-231` |
| `version` 初始 0、prompt/terminal 各 +1 | `session/execution.py:65, 393-394, 716-717` |
| `seq` 无事件 = -1 | `session/execution.py:66`；`event/store.py:717-721` |
| `fencing_token >= 1` | `session/execution.py:67, 368` |
| `executor_shard_id` / `executor_pid` | `session/execution.py:71-72, 396-397` |
| `active_message_id`（终态清空） | `session/execution.py:73, 395, 722` |
| `terminal_reason` / `terminal_event_id` | `session/execution.py:74-75, 719-720` |
| `creation_frame` / `list_row` | `session/execution.py:102-125` |
| 真实状态帧样例 | `test_reports/.../run_e0c/aep_adaptive/AEP.adaptive.json`（AEP-2 evidence.after） |

### 3. `http_api.schema.json`

| 约束 | 实现依据 |
|---|---|
| 8 端点目录（E1–E8） | `contracts/execution_contract@0.json:43-211`；路由分派 `session/http_api.py:118-197` |
| `POST /session` 请求/响应 | `session/execution.py:178-219`；`102-112` |
| `POST /session/{id}/prompt` | `session/execution.py:294-414` |
| `POST /session/{id}/interrupt`（202/200） | `session/execution.py:728-781` |
| `GET /session/{id}/state` | `session/execution.py:789-792` |
| `GET /api/event`（SSE 帧/心跳） | `session/http_api.py:266-321` |
| `GET /session` / `GET /session/{id}/message` | `session/execution.py:794-833` |
| `GET /healthz` | `session/execution.py:839-873`；Router 变体 `session/router.py:391-421` |
| `pool` 快照（mode/n_current/n_target/min/max/target_sessions_per_shard/shards） | `aep/pool.py:602-614` |
| `pool.shards[]`（shard_id/pid/sessions_active/sessions_total/rss_bytes/draining/started_at_ms，另有 port/dead） | `aep/pool.py:227-238` |
| `counters` 必含五项 | `session/execution.py:854-866`；`session/router.py:398-405` |
| 11 个 `EUREKA_*` 错误码闭集 + 状态映射 | `session/errors.py:8-34` |
| 内部写通道 401 `EUREKA_WRITE_TOKEN_INVALID`（非公共面） | `event/gateway.py:87-94` |
| 额外端点 `POST /session/adopt` | `session/http_api.py:138-143`；`session/execution.py:892-952` |

### 4. `config_keys.schema.json`

| 约束 | 实现依据 |
|---|---|
| AEP `mode/min_shards/max_shards/target_shards/target_sessions_per_shard` | `aep/pool.py:97-107, 114-122` |
| 水位 `mem_watermark_mb/avail_floor_mb/watermark_pct` | `aep/pool.py:102-103, 106, 124-129, 137-139` |
| 冷却/死区 `scale_cooldown_ms/scale_deadband_pct` | `aep/pool.py:104-105, 130-136` |
| `fixed` 模式钉死 min=max=target | `aep/pool.py:155-160` |
| 执行面键与默认值（host/port/instance/turn/sse/aep_control/lease/drain/prefix） | `session/config.py:39-96` |
| 模型键（base_url/model/timeout/enabled，`EUREKA_MODEL_RUNNER`） | `session/model_runner.py:25-32, 136-152`；`aep/shard_worker.py:40-44` |
| 存储键（db_file/WAL/busy_timeout/foreign_keys） | `contracts/truth_hot_contract@0.json:13-21`；`event/store.py:97-99, 275-306` |
| 写通道 env 名 | `event/gateway.py:79-80` |
| env 映射（`EUREKA_*` + `AEP_*` 历史别名） | `session/config.py:64-93`；`aep/pool.py:114-142` |

---

## 三、与契约文本的差异清单（逐条，以实现为准）

> 下列差异均已反映在候选 schema：schema 记录**实现真相**，并在描述/本表中标注契约文本口径。凡影响下游的，需在 V2 裁决时知情。

| # | 面 | 契约文本口径 | 实现口径（依据） | schema 处置 |
|---|---|---|---|---|
| D-1 | `/healthz.instance` | `{offset, ports:{http,cdp,kernel}}`（execution_contract@0 E8） | `{offset, http_port, pid}`（execution.py:868-872；router.py:416-420） | `instance` 要求 `offset`，`anyOf` 允许 `http_port` 或 `ports` |
| D-2 | `/healthz.counters` | 12 项（含 `events_appended_since_start/interrupts_total/lease_acquired_total/lease_conflicts_total/migrations_total/scale_events_total/sse_dropped_total/event_append_lag_ms`） | execution 输出 9 项；router 另加 `scale_events_total`。缺 6 项：`events_appended_since_start` / `interrupts_total` / `lease_acquired_total` / `lease_conflicts_total` / `migrations_total` / `event_append_lag_ms`；新增 `terminal_total` / `model_*`（execution.py:854-866；router.py:398-405） | required = 任务指定 5 项；其余（含 6 个缺失项）列为可选，待后续 MINOR 补齐 |
| D-3 | `/healthz` 额外字段 | 契约仅列 9 顶层键 | 实现另输出 `model{...}`（architecture_contract@1 extension）；`pool.shards[]` 另含 `port`/`dead` | 以 `additionalProperties: true` 容许，`model` 单列定义 |
| D-4 | 端点集合 | 8 个公共端点 | 实现另有 `POST /session/adopt`（http_api.py:138-143） | **不纳入 1.0.0**；登记为 additive 内部能力 |
| D-5 | 错误码闭集 | 公共 11 码 | execution/errors 11 码完全一致；event/gateway 另有内部 401 `EUREKA_WRITE_TOKEN_INVALID` | 公共 `error_codes` 严格 11 码；内部码写入 `x-implementation-notes`，不对外 |
| D-6 | 事件信封别名 `id` | rename_map S2-01 提案：窗口期 `id` 与 `event_id` 同值双发（MAJOR） | 实现信封只有 11 字段，`_validate_envelope` 拒绝未知字段（store.py:165-167），无 `id` | 1.0.0 **不含 `id`**；别名属 SSE 投影层，另立 s0601（open_questions Q-ALIAS） |
| D-7 | `part.text.delta` | architecture_contract@1 列为 `forbidden_in_ledger`（非生产事件集） | runner=None 的合成生命周期路径仍会写该类型（execution.py:456-459；test_execution.py:165） | `type` enum 收录并标注 legacy/synthetic；生产路径不产生 |
| D-8 | `type` 版本后缀 | truth_hot 描述允许 `<type>.<version>` 形式 | 实现只产生固定 8 类；无版本后缀 | enum 收紧为闭集（1.0.0 有意收紧）；若未来引入版本后缀须走 MINOR/MAJOR |
| D-9 | `POST /session` 201 的 `seq` | execution_contract@0 E1 写 `seq: -1` | architecture_contract@1 改为「首次 create 帧 seq = 0（session.created）」；实现 `seq=0`（execution.py:243-254） | schema `seq >= -1`，兼容两口径；实现为准 = 0 |
| D-10 | 默认模型 ID | architecture_contract@1 文本写 `deepseek-v4-pro` | 实现 `DEFAULT_MODEL = "deepseek-flash"`（model_runner.py:26，对齐 AGENTS v47） | config schema 默认 = `deepseek-flash` |
| D-11 | env 前缀改名 | compat 提案 `OPENCODE_* → PROKARYON_*`（MAJOR） | 实现前缀 = `EUREKA_*`（`AEP_*` 历史别名），无 `PROKARYON_*` | config schema 记录 `EUREKA_*` 真相；`PROKARYON_*` 改名仍属未批准提案（需独立 s0601） |
| D-12 | 配置未知键 | rules-3 契约通常闭合 | `ExecConfig` / `PoolConfig` 仅取已知键、静默忽略未知键（config.py:60-63；pool.py:112-113） | `additionalProperties: true` + 描述注明 |
| D-13 | `/healthz.ready` | 契约 `ready: bool` | 实现 ready = `pool.alive_shards()`；无活分片时 HTTP 503（router.py:397；http_api.py:223-227） | 200 响应要求 `ready` 存在；503 形状单列 `healthz_unready` |
| D-14 | `pool.mode` | 配置值 `adaptive|manual|fixed` | 实现返回 `effective_mode`：manual 被钉死为 min=max=target 时返回 `fixed`（pool.py:167-174） | enum 三值不变；语义按 effective_mode |
| D-15 | `session.terminal.error_code` | truth_hot 原始 data_schema 无该字段 | architecture_contract@1 MINOR 新增；实现落库（store.py:542-552） | schema 收录为可选字段 |
| D-16 | `interrupt` 202 响应 | `state_at_accept: busy` + `fencing_token` + `terminal_pending: true` | 实现完全一致（execution.py:772-779） | 无差异（登记以证一致） |
| D-17 | 读侧滞后 | E4：>1000ms 视为契约违规 | 未在实现中强制断言（读热面为主） | schema 无法表达时序；本项留给运行时契约测试（通道 A/B） |

---

## 四、落盘前需人类 / Geass 的动作清单

> 本包**不提交、不写 `public/`**。以下为执行前置。

| # | 动作 | Owner | 判据 |
|---|---|---|---|
| A-1 | 人类 V2 批准 5 个 schema（V2-5 / V2-6，兼 V2-1 / V2-2 边界） | 人类 | 显式批准记录；`[V]` 双闸门 |
| A-2 | 主线程执行 5 次 `governance_submit(submission_type=contract)` | 主线程 / group lead | 使用 `V2_SUBMIT_PAYLOAD.json.payloads` 逐条；`submission_id` 已固定 |
| A-3 | Geass 写入 5 个目标路径 | Geass | 写前 `ec7_action_gate` + s0401 判定（人类显式授权）；逐文件、不批量 |
| A-4 | 目录归属最终确认（`prokaryon/`；备选 `kernel/` 已存在于 `public/schema/kernel/`） | 人类（V2-6） | 本包按 `prokaryon/` 准备；若改判 `kernel/`，target 需整体替换 |
| A-5 | 决定是否在 `public/schema/CHANGELOG.md` 登记新契约集 | 人类 / Geass | 既有 public 文件不得由本包改动；如需登记须单独授权 |
| A-6 | G-6 `U0_kernel_adapter.pyi` 单独裁决 | 人类（V2-7） | 不并入本批；前置 = A0-EXEC 签名落点 + 面 10 调用方清单 |
| A-7 | 面 10 已固化客户端清单 | group lead | **当前缺失 = BLOCKED**；缺失前 `id` 别名 / 配置改名不得进入实现 |
| A-8 | `PROKARYON_*` env 前缀改名 | 人类（V2-2） | 本 schema 不承载；需独立 s0601 + 双读窗口 |

**降级/例外**：若 V2 只批准部分目标，须按目标逐条提交，不得整包放行；未批准项保持 `proposal`。

---

## 五、自检记录（真实执行）

### 5.1 器械

- Python 3.13.5；`jsonschema 4.25.1`（draft-07 validator）。
- 校验脚本：`C:\Users\jopsa\AppData\Local\Temp\opencode\v2prep_clean\check.py`（临时工作区，非项目资产）。
- 器械自检：首轮发现 `healthz` 子 schema 单独校验时 `$ref` 指向根 `definitions` 导致 `PointerToNowhere` → 判定为**器械缺陷 D-T2**，已改为 `$ref + definitions` 包裹后复跑（未修改产品 schema）。

### 5.2 结果（末轮退出码 0）

```
PASS json.load:event_envelope 15783 bytes
PASS json.load:session_state 7689 bytes
PASS json.load:http_api 25663 bytes
PASS json.load:config_keys 12202 bytes
PASS json.load:V2_SUBMIT_PAYLOAD 9291 bytes
PASS proposed_dir_file_count==5 ['CHANGELOG.md','config_keys.schema.json','event_envelope.schema.json','http_api.schema.json','session_state.schema.json']
PASS db.session_created.found sem_real_fixed/treatment.db
PASS validate:event_envelope/session.created(real_db)
PASS validate:session_state/real_evidence
PASS healthz.produced
PASS validate:http_api/healthz(impl_path)
PASS healthz.counters.{events_appended_total,queue_depth,queue_depth_max,rejected_total,terminal_total}
PASS healthz.pool.shards[] / healthz.instance.offset
PASS payload target occurrence == 5 (actual=5)
PASS payload.count == 5 / targets unique / deferred G-6
PASS error_code count == 11 (root min/max = 11)
PASS endpoints minItems == 8
PASS red_first:event_envelope/missing_fencing_token
PASS red_first:session_state/illegal_state
PASS red_first:http_api/healthz_missing_terminal_total
FAILURES: []
EXITCODE=0
```

**真实样例来源**（非手写）：
- `session.created`：`run_e0c/sem_real_fixed/treatment.db` 的 `event` 表首行，11 字段全量读出后校验通过（样本 `evt_43146914101949a09a49af5d` / `ses_5ea623c3eede7c00cc3b747b` / seq 0）。
- `state`：`run_e0c/aep_adaptive/AEP.adaptive.json` 的 AEP-2 evidence `after` 帧（真实实现输出，11 字段）校验通过。
- `/healthz`：由**真实实现路径** `RouterService.healthz()`（Pool 快照 + FakeEventPort counters，无子进程）产出后校验通过；样本含 `pool.shards[]`、counters 五键、`instance.offset`。

### 5.3 红先证（判据非恒真）

| 反事实输入 | 期望 | 结果 |
|---|---|---|
| 信封删除 `fencing_token` | 校验失败 | PASS（红） |
| 状态帧 `state="paused"` | 校验失败 | PASS（红） |
| healthz 删除 `counters.terminal_total` | 校验失败 | PASS（红） |

**过度断言**：断言数 27 项（含 3 项红先证），全部 PASS；无反事实假绿（`id` 别名 / `paused` / 缺 fencing 均被拒绝）。

### 5.4 `public/` 未写证据

- **mtime 证据**：`Get-Item -LiteralPath "D:\eureka_agent\public"` → `LastWriteTime = 2026/10/6 2:16:15`（远早于本任务 2026-11-11 00:59~01:07），即本任务期间 `public/` 顶层未被修改。
- **结构证据**：`public/schema/` 目录清单 13 项，**无 `prokaryon/`**（现有 `kernel/`、`ide_panel/` 等）；`public/` 顶层仅 `config_template/`、`interface_stub/`、`schema/`。
- **工具级证据**：运行期 permission 明确 deny 任何 `public/**` 与 `**/public/**` 的 bash 操作（含 `**/sandbox/public/**`）；本包全部写入均落在 `modules/.../compat/proposed_schemas/` 与 `test_reports/.../run_e0c/`。
- 本包**未执行**任何 `governance_submit`；`V2_SUBMIT_PAYLOAD.json.status = PREPARED_NOT_SUBMITTED`。

---

## 六、残余与交接

- 5 条 payload 已可直接提交（`submission_id = f701-a0-compat-v2-001 … 005`）。
- 唯一未决：`/healthz.counters` 缺 6 项是否允许以「5 必含 + 其余可选」进入 1.0.0（open_questions Q-COUNT，待 V2）；以及目录归属的最终批准（A-4）。
- G-6 保持 `deferred`，不得与前 5 项捆绑。
- 本文件与 payload 均为**证据域产物**，不构成契约生效；契约生效以 Geass 写入 + 人类 V2 批准为准。
