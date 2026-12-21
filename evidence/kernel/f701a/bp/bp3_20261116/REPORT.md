# F701-a BP-3 · 桥 terminal 字段投影 / 兼容 additive（叶交付报告）

> 叶：BP-3（F701-a W8 / M2 组级契约）。日期：2026-11-16。
> 角色：叶；**未自闭合**（BP 子支线仍 `未闭合`；F701-a 未闭合；R14 未跑）。
> 组级契约：`.trae/documents/20261116_模块0_F701a_W8组级接口与写面清单.md`。
> 上游（只读）：TX-3 `fetch_session_state` / `fetch_terminal` / `replay_session_events`；
> BP-2 `_BP2_NATIVE_ROUTES` / `_bp2_*` helpers。

## 〇、写面合规

| 项 | 值 |
|---|---|
| 修改（仅追加） | `modules/模块0_核适配层/u0_http_bridge.py` |
| 新增 | `modules/模块0_核适配层/test_u0_bridge_terminal_projection.py` |
| 证据 | `test_reports/f701a/bp/bp3_20261116/**` |
| **未写** | `u0_kernel_adapter.py`、`public/**`、`u0_bridge_standalone.py`、模块i、dev/live、共享核/桥 |
| 是否触碰禁止写面 | **否** |

- 未改 `_ROUTES` / `_BP2_NATIVE_ROUTES` / `_dispatch`：本叶**未新增任何路由**，只加投影/校验/追踪 helper 与三处调用点。
  （静态复算：`_ROUTES` 42 条、`_BP2_NATIVE_ROUTES` 2 条，与 BP-2 一致；无 `_BP3_NATIVE_ROUTES`。）
- **并发观察（非本叶写入）**：会话开始时 `u0_kernel_adapter.py` 为 `177888 bytes / 16:57:10`，收尾时
  观察到 `178201 bytes / 18:51:37`（TX 侧并发修改，非 BP-3 工具调用）。本叶对其只读；
  下列测试结果基于该更新后的 adapter。

## 一、实现（file:line）

文件：`modules/模块0_核适配层/u0_http_bridge.py`

| 符号 | 行 | 作用 |
|---|---|---|
| `_BP3_TERMINAL_REASONS` / `_BP3_POST_TERMINAL_TYPE` / `_BP3_PROJECTION_UNAVAILABLE_TYPE` | `:3393` | 终止原因闭集 + 两种诊断帧类型 |
| `_bp3_field` | `:3399` | data 优先 / 顶层回退（与 adapter `_tx_event_field` 同口径） |
| `_bp3_iso_from_ms` / `_bp3_iso_to_ms` | `:3409` / `:3418` | `appended_at_ms` 派生 confirmed_at；时间顺序校验 |
| `_bp3_compat_terminal` | `:3435` | **复用 adapter 单一 TX 投影** `_tx_terminal_view_from_event` → compat terminal 对象；缺字段 fail-closed |
| `_bp3_compat_idle_frame` | `:3507` | `session.idle` + additive `terminal`；事件身份沿用核（`id`/`event_id`/`seq` 不重编号） |
| `_bp3_native_terminal_problem` | `:3541` | 原生 envelope 最小契约（`terminal_seq == seq`、durable、confirmed 时刻） |
| `_bp3_state_terminal_problem` | `:3564` | `/state` confirmed 字段逐项 + accepted≠confirmed |
| `_Bp3TerminalTracker` | `:3611` | per-stream exactly-once / 无 post-terminal / 有界（10000 会话） |
| `/state` 调用点 | `:4832` | `_handle_native_session_state` 在 BP-2 契约校验后追加 BP-3 终止字段校验 |
| 原生 replay 校验 | `:5577`–`:5593` | 写头前校验 `terminal_seq == seq`，违反 → 502 |
| 原生 replay tracker | `:5604` | replay + live 同 tracker；terminal 后事件不转发 |
| 兼容流 tracker | `:5872` | `_stream_events` per-connection tracker |
| 兼容流投影点 | `:6000` | `session.terminal` → 追加 `session.idle`+terminal；post-terminal 抑制 + 诊断 |

### 1.1 兼容视图字段映射（`session.terminal` → `session.idle` + additive `terminal`）

| 核字段（envelope / data） | compat 输出 | 处置 |
|---|---|---|
| `event_id` | `id` / `event_id` / `terminal.terminal_event_id` | alias（同值，不另生成） |
| `aggregate_id` | `sessionID` / `aggregate_id` | alias |
| `seq` | `seq`（帧与 terminal） / `terminal.seq` / `terminal.terminal_seq` | preserve + alias |
| `data.terminal_seq` | 校验 `== seq`（原生）；compat `terminal_seq` | preserve / reject |
| `data.reason` | `terminal.reason` / `terminal_reason` / 帧级 | preserve + alias |
| `confirmed_at`（事件显式） | `terminal.confirmed_at` / 帧级 | preserve（`confirmed_at_source=event.confirmed_at`） |
| `appended_at_ms`（无显式 confirmed_at 时） | `terminal.confirmed_at` | derive（`envelope.appended_at_ms`） |
| `accepted_at` | `terminal.accepted_at` / `terminal.accepted_at_ms` | preserve；**永不充当 confirmed** |
| `fencing_token` | `terminal.fencing_token` | preserve |
| `data.interrupt_id` / `final_message_id` / `failed_shard_id` | 同名（缺失 = null，键保留） | preserve |
| `data.error_code` / `error_details` | 同名 | preserve |
| `data.actor` / `state` / `cause` | 同名 + `attribution_unavailable` | preserve / 缺失标记 |
| `scope` / `cascade`（TX 投影） | `terminal.scope` / `terminal.cascade` + `scope_unavailable` | preserve（TX 唯一生产者） |
| `terminal_id` / `transaction_id` / `status` / `integrity` / `confirmed` | 同名（TX 投影原值） | preserve |

- **不压成 idle 布尔**：`data.terminal` 与帧级 `terminal` 均存在（J-BP-4a）。
- **只发一次**：同会话只发一个 `session.idle`（不双收口）；原始 `session.terminal` 仍 additive 保留。
- **fail-closed**：TX 投影失败（缺 transaction_id/terminal_id/idempotency_key/cause/scope_digest/四时间等）
  → 不发 idle、`confirmed:false`，只发 `bridge.terminal_projection_unavailable`（旧消费者忽略未知 type）。

## 二、F40 正式执行（唯一入口）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script modules/模块0_核适配层/test_u0_bridge_terminal_projection.py `
  --script-arg --out --script-arg test_reports/f701a/bp/bp3_20261116/run_bp3_02/BP3-PROJECTION-02 `
  --case-id BP3-PROJECTION-02 `
  --script modules/模块0_核适配层/test_u0_bridge_terminal_routes.py `
  --script-arg --out --script-arg test_reports/f701a/bp/bp3_20261116/run_bp3_02/BP3-BP2-ROUTES-REG-02 `
  --case-id BP3-BP2-ROUTES-REG-02 `
  --script modules/模块0_核适配层/test_u0_http_bridge.py `
  --case-id BP3-BRIDGE-REGRESSION-02 `
  --evidence-dir test_reports/f701a/bp/bp3_20261116/run_bp3_02 `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 `
  --approved-overrun --approval-ref BP3-W8-20261116-whole300
```

| 项 | 值 |
|---|---|
| `run_id` | **`20261116T105821Z_17496`** |
| counts | `PASS=3 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0` |
| exit_code | `0` |
| total wall | 55.057s |
| `BP3-PROJECTION-02` | PASS；5.236s；**17 tests（11 GREEN + 6 RED）** |
| `BP3-BP2-ROUTES-REG-02` | PASS；5.783s；BP-2 套件 **31 tests OK（21 GREEN + 10 RED）** |
| `BP3-BRIDGE-REGRESSION-02` | PASS；43.990s；`test_u0_http_bridge.py` **79 tests OK** |
| 资源 | adapter RSS ≤27.7MB；child ≤110.4MB；avail ≥7522.1MB；`orphans=[]` |
| 审批 | `approved_overrun=true` / `approval_ref=BP3-W8-20261116-whole300` / case=allowed |
| 九件套 | 三 case 齐（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`） |

> 运行沿革：`run_bp3_01`（`20261116T105418Z_31276`，首轮全绿）→ **`run_bp3_02`
> （`20261116T105821Z_17496`，末轮 append-only 修正后现行有效）**；`run_bp3_01` 保留为过程证据，
> 现行结论以 `run_bp3_02` 为准（取代而非改判）。
>
> **红先证（修复前真红）**：`run_id=20261116T105141Z_27092`（`test_reports/f701a/bp/bp3_20261116/red_before/**`）
> 对**未修改**桥执行同套件：`FAIL`（11 failures + 3 errors）——compat idle 缺失、无 terminal 对象、
> post-terminal 未被抑制、`/state` accepted/confirmed 混淆、replay terminal 未校验。修复后 `run_bp3_02` 全绿。

### 2.1 红先证 / 器械自检（`BP3-PROJECTION-02/bp3_assertions.json`）

- **GREEN 11**：`compat_idle_carries_terminal_fields`、`confirmed_at_not_accepted_at`、
  `missing_v2_fields_fail_closed`、`post_terminal_not_projected`、`duplicate_terminal_exactly_once`、
  `state_confirmed_terminal_consistent`、`state_unconfirmed_carrying_confirmed_at_502`、
  `state_confirmed_without_confirmed_at_502`、`native_replay_terminal_envelope`、
  `native_replay_terminal_seq_mismatch_502`、`native_replay_post_terminal_suppressed`。
- **RED 6**：`compat_idle_missing`、`terminal_pressed_to_idle_boolean`、`confirmed_at_from_accepted_at`、
  `post_terminal_forwarded`、`duplicate_terminal_double_idle`、`state_accepted_as_confirmed`；
  `red_results[]` 逐条 `raised_assertion_error=true`，`red_non_tautological=true`。
- **器械自检**：`live_event_request_seen=true` / `replay_request_seen=true` / `state_request_seen=true`
  （fake 核实际收到 `/event`、`/api/event`、`/session/{id}/state`；不镜像桥实现）。

## 三、BP-4 / BP-5 / BP-6 剩余缺口处理

> BP-2 已交付 state/active/message/SSE。本叶只补 BP-3 所需的桥侧 additive；**不重复造第二终端/第二集合**。

| 缺口（BP-2 报告 §四） | 本叶处置 | 理由 |
|---|---|---|
| terminal 事件未映射为 compat idle（BP-3 本体） | **已补**（兼容流 `session.idle` + terminal；原生 envelope 保留） | 桥侧 additive，无需 adapter |
| replay 中 `terminal_seq != seq` 未校验 | **已补**（写头前 502 `BRIDGE_PROTOCOL_MISMATCH`） | 桥侧消费方契约 |
| replay/live 出现 post-terminal 事件 | **已补**（不转发 + `bridge.post_terminal_event`） | exactly-once |
| #1 旧数组 `seq/role` 仅新核单页；>200/多页回落 | **不做** | 需 adapter 公开带游标投影 → M2 串行 |
| #2 无 `POST /terminate` 桥路由；`TX_ACCEPTED` 不可达 | **不做** | 依赖核 durable V2 终止路由（TX/M2） |
| #4 replay `baseline+1` 起点未 live 观测 | **不做** | 需通道 B / INT；本叶禁 live |
| #8 `active.stale` 恒 false（未测缓存年龄） | **不做** | 需读取 coalescer 时间戳或 live；保持 `UNDECIDABLE` |
| #11 真实核 terminal→idle 行为未观测 | **桥侧已补投影；运行期仍 `UNDECIDABLE`** | 无 live；交 INT/通道 B |
| #12 新核无 legacy 第二消息源 → 无参空 502 | **不做** | 诚实 fail-closed；待核第二源 |
| 预存在 `test_u0_blackbox` 38/42 漂移 | **不做** | `_ROUTES` 净零（本叶未改路由）；属表 owner/M2 |

## 四、残余 / 未证明（如实）

| # | 残余 | 类型 | 去向 |
|---|---|---|---|
| 1 | adapter `_map_v1_event` **仍未**把 `session.terminal` 映射为 idle（BP-1 RF-5 产品红仍在 adapter 侧） | 依赖/写面 | 需 adapter 变更 → **M2 串行**；本叶桥侧投影已补，但 adapter 层产品红不因此消失 |
| 2 | 若 M2 后续在 adapter 同时产出 `session.terminal` 与 `session.idle`：**必须 terminal 先于 idle**（否则本层会在 terminal 上再发一次 idle） | 协同 | M2/adapter 变更时对齐顺序；或届时关闭桥侧投影（开关归 V3-D5） |
| 3 | 原生 replay 对 legacy 形状 terminal（缺 `terminal_seq`/`confirmed_at`）现在 **502 fail-closed**（此前会原样转发） | 行为变更 | 有理据（不得静默修正）；若 IS/INT 需宽松，M2 裁决 |
| 4 | compat 仅在**可完整投影**时发 idle；缺字段时旧消费者不会收口（此前也不收口，非回归） | 设计取舍 | 待 TX durable 路由/核字段齐 |
| 5 | `attribution_unavailable`/`scope_unavailable` 仅按字段缺失置位；`scope` 由 adapter TX 投影（node 合成） | 依赖 TX | INT 对账 |
| 6 | 真实核运行期（terminal→idle、SSE 断流、seq 起点、active stale） | 未观测 | **无 live**（叶边界）；交 INT/通道 B |
| 7 | 无通道 B（MDLT） | 范围外 | 交 INT/通道 B |
| 8 | 子支线不写 `../../note.md` / `current-note` | 角色 | PL 汇总 |
| 9 | **rules-6 正式变更档未落 `.trae/documents/`**（该路径不在本叶写面；本报告 §五 为同构替代） | 流程 | **M2/PL 归档**；如需正式档，请授权后再写 |
| 10 | 并发观察到 `u0_kernel_adapter.py` 被 TX 侧更新（非本叶） | 观察 | 记录；不归因本叶 |

## 五、变更记录（rules-6 同构；待 M2 归档到 `.trae/documents/`）

```yaml
timestamp: "2026-11-16 18:55:00"
issue_id: "模块0-20261116-07"
status: "已完成（未自闭合；待 M2 归档正式变更档）"
related_files:
  - "d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_u0_bridge_terminal_projection.py"
affected_modules: ["模块0"]
```

- **问题现象**：桥兼容流把核 `session.terminal` 原样透传，旧消费者只认 `session.idle`；
  adapter `_map_v1_event:2389` 未映射 terminal → 旧消费者收不到回合终态，或（若仅发 idle）
  丢失 reason/event_id/seq/confirmed_at。
- **根因**：U0/adapter 层缺 terminal→compat 投影；桥兼容流无 additive `terminal` 对象。
- **修复**：桥侧复用 TX 单一投影生成 compat `terminal` + `session.idle`；`confirmed_at`
  只取确认时刻；缺字段 fail-closed；exactly-once + post-terminal 抑制 + 诊断帧；
  `/state` 与原生 replay 增加终止字段一致性校验。
- **验证**：见 §二（F40 `20261116T105821Z_17496`；红先证 `20261116T105141Z_27092`）。
- **回滚**：删除 `_bp3_*` / `_Bp3TerminalTracker` 与三处调用点即回到 BP-2 行为；旧消费者行为回到基线（不收口）。

**边界句**：**BP-3 完成 ≠ BP 子支线闭合；F701-a 未闭合；R14 未跑。** 本报告只证明
「契约级 + 现有桥回归 + 红先证 + 静态器械自检」；不证明真实核运行期不丢字段/不断流。

---

## 六、post-TX-4A adapter 复跑（2026-11-16；只复跑，不改产品）

> **触发**：独立复核指出：§一~§五 的 BP-3 证据基于旧 adapter（178201 bytes / 18:51:37）；
> TX-4A 于 18:59:29 将 adapter 更新为当前版本。本段只做**测试复跑**，未改任何产品代码。

### 6.1 复跑时点文件指纹（sha256）

| 文件 | size | mtime | sha256 |
|---|---|---|---|
| `modules/模块0_核适配层/u0_kernel_adapter.py` | 178333 | 2026-11-16 18:59:29 | `af351b5aa1faae4e0c12f4c4034936fe976a253c099a983284aa446d502a31a9` |
| `modules/模块0_核适配层/u0_http_bridge.py` | 345769 | 2026-11-16 18:58:14 | `15ea17b38c9e8361caf149bc281a22b72e3470f520a96ca5257fd3ed4f16d0cc` |
| `modules/模块0_核适配层/test_u0_bridge_terminal_projection.py` | 27792 | 2026-11-16 18:54:11 | `8b2b437f48e7a0e82f2db857d03663ceda5f1673d3cc4fded6195f53e80ade09` |

- adapter 与复核给出的 `af351b5a…a31a9` **一致**；**bridge 未改**（sha 与 §五 末轮一致）。
- 本段复跑**无产品修复**（桥侧无需修改，adapter/module i/public 零写）。

### 6.2 F40 复跑（唯一入口；120/300/30/30）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script modules/模块0_核适配层/test_u0_bridge_terminal_projection.py `
  --script-arg --out --script-arg test_reports/f701a/bp/bp3_20261116/run_bp3_03_adapter_af351b/BP3-PROJECTION `
  --case-id BP3-PROJECTION `
  --script modules/模块0_核适配层/test_u0_bridge_terminal_routes.py `
  --script-arg --out --script-arg test_reports/f701a/bp/bp3_20261116/run_bp3_03_adapter_af351b/BP3-BP2-ROUTES-REG `
  --case-id BP3-BP2-ROUTES-REG `
  --script modules/模块0_核适配层/test_u0_http_bridge.py `
  --case-id BP3-BRIDGE-REGRESSION `
  --evidence-dir test_reports/f701a/bp/bp3_20261116/run_bp3_03_adapter_af351b `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 `
  --approved-overrun --approval-ref BP3-W8-20261116-whole300
```

| 项 | 值 |
|---|---|
| `run_id` | **`20261116T112233Z_25260`** |
| counts | `PASS=3 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0` |
| exit_code | `0` |
| total wall | 58.524s |
| `BP3-PROJECTION` | **PASS**；5.873s；**17 tests（11 GREEN + 6 RED）** |
| `BP3-BP2-ROUTES-REG` | **PASS**；6.451s；BP-2 套件 **31 tests OK（21 GREEN + 10 RED）** |
| `BP3-BRIDGE-REGRESSION` | **PASS**；46.142s；`test_u0_http_bridge.py` **79 tests OK** |
| 资源 | adapter RSS ≤27.6MB；child ≤110.6MB；avail ≥7409.5MB；`orphans=[]` |
| 审批 | `approved_overrun=true` / `approval_ref=BP3-W8-20261116-whole300` |
| 九件套 | 三 case 齐（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`） |
| 器械自检 | `live_event_request_seen / replay_request_seen / state_request_seen` 全 true |
| 红先证 | `red_non_tautological=true`（BP3 6/6、BP2 10/10 均实际抛 `AssertionError`） |

### 6.3 结论 / 残余

- **无回归、无修复、无失败/超时**；BP-3 三案在当前 adapter `af351b5a…` 下全绿，结果与 `run_bp3_02` 一致。
- 残余不变（见 §四）：adapter `_map_v1_event` 仍未映射 `session.terminal`（需 M2 串行）；真实核运行期 /
  active stale / replay seq 起点 / 通道 B 仍 `UNDECIDABLE`；rules-6 正式变更档仍待 M2/PL 归档。

**边界句**：**本复跑只证明「当前 adapter 下三案全绿」；BP-3 完成 ≠ BP 子支线闭合；F701-a 未闭合；R14 未跑。**

---

## 七、TX-MAP compat 适配（2026-11-16；M2 选项 A）

> **背景**：TX-MAP 完成 adapter `session.terminal` 映射，采用**单一 compat 输出**
> （`session.terminal` → `session.idle` + `source_type` + `terminal`，不再同时发原始 terminal）。
> 其证据 `20261116T114458Z_14924`（`test_reports/f701a/tx/tx_map_20261116/bp3_conflict/**`）
> 显示 BP-3 桥侧投影测试 **FAIL**（17 tests，5 failures + 3 errors：桥只认 `type=session.terminal`）。
> **M2 裁决 = 选项 A**：保留 TX-MAP 单发契约，由 BP 写面适配桥侧消费。
> **本段只改 BP 写面**（桥投影段 + 测试）；adapter/public/模块i/standalone/dev/live 零写。

### 7.1 桥侧改动（file:line；仅 BP-3 投影段）

| 符号 | 行 | 作用 |
|---|---|---|
| `_BP3_COMPAT_TERMINAL_REQUIRED` | `:3564` | compat terminal 的 V2 必需字段集 |
| `_bp3_is_terminal_bearing` | `:3577` | 识别两条输入路径：原始 `session.terminal` **或** terminal-bearing `session.idle`（`source_type=="session.terminal"` / 帧级 `terminal` / `data.terminal`） |
| `_bp3_compat_frame_terminal` | `:3599` | 取 compat idle 的 `terminal` 对象（帧级优先、`data.terminal` 回退） |
| `_bp3_compat_frame_problem` | `:3612` | V2 字段/不变量校验（字段逐项、`confirmed` 三元、`terminal_seq==seq`、accepted≠confirmed、帧/terminal confirmed_at 一致） |
| `_Bp3TerminalTracker.observe` | `:3760`/`:3776` | 原始 terminal → 投影 idle；compat idle → **采用（不二次投影）**；两路径共用 session 终止登记（**不双发 idle**）；invalid → 不转发 + `bridge.terminal_projection_unavailable` |
| `_Bp3TerminalTracker.observe_native` | `:3788`/`:3798` | 原生流：两路径均登记终止，terminal 后事件不转发 |

- **未改** `_ROUTES` / `_BP2_NATIVE_ROUTES` / `_dispatch` / `/state` / replay 校验（冻结表与既有语义不动）。
- **exactly-once**：`_terminated[session_id]` 为唯一判据；先到者生效，后到者按 post-terminal 抑制 + 诊断。
- **legacy 不破**：原始 `session.terminal` 路径仍走 `_bp3_compat_terminal`（TX 单一投影）→ 生成 idle。
- **fail-closed**：compat idle 的 `terminal` 缺任一 V2 必需字段（transaction_id/terminal_id/terminal_event_id/
  reason/confirmed_at/seq/fencing_token/scope/cascade）→ 不转发、`confirmed:false`。

### 7.2 测试更新

`modules/模块0_核适配层/test_u0_bridge_terminal_projection.py`（24 tests）：

- **E2E（adapter compat 路径）**：`adapter_compat_idle_carries_terminal_fields`（**0 原始 terminal + 1 idle**）、
  `confirmed_at_not_accepted_at`、`missing_v2_fields_fail_closed`、`post_terminal_not_projected`、
  `duplicate_terminal_exactly_once`。
- **tracker 单元（双路径）**：`tracker_legacy_raw_terminal_projection`、`tracker_adopts_compat_idle_without_double`、
  `tracker_two_paths_no_double_idle`（compat→raw / raw→compat 均只 1 idle）、`tracker_post_terminal_diagnostic`、
  `tracker_invalid_compat_idle_fail_closed`。
- **`/state` / 原生 replay**：既有 6 项不变（confirmed 字段一致性、accepted≠confirmed、terminal_seq==seq、post-terminal 抑制）。
- **用例卫生**：`setUp` 调 `kernel._terminal_compat_reset()`（TX-MAP 模块级有界登记；防跨用例污染，不改产品语义）。
- **红先证**：`red_non_tautological=true`（8 RED 逐条抛 `AssertionError`：
  `tracker_compat_idle_dropped` / `tracker_compat_idle_double_emitted` / `tracker_post_terminal_forwarded` /
  `confirmed_at_from_accepted_at` / `terminal_pressed_to_idle_boolean` / `duplicate_terminal_double_idle` /
  `post_terminal_forwarded` / `state_accepted_as_confirmed`）。
- **pre-fix 红基线（保留）**：`20261116T114458Z_14924`（BP-3 桥侧未适配前 8/17 非 PASS），未重写。

### 7.3 F40 正式执行（唯一入口；120/300/30/30）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script modules/模块0_核适配层/test_u0_bridge_terminal_projection.py `
  --script-arg --out --script-arg test_reports/f701a/bp/bp3_20261116/run_bp3_04_txmap_compat/BP3-PROJECTION `
  --case-id BP3-PROJECTION `
  --script modules/模块0_核适配层/test_u0_bridge_terminal_routes.py `
  --script-arg --out --script-arg test_reports/f701a/bp/bp3_20261116/run_bp3_04_txmap_compat/BP3-BP2-ROUTES-REG `
  --case-id BP3-BP2-ROUTES-REG `
  --script modules/模块0_核适配层/test_u0_http_bridge.py `
  --case-id BP3-BRIDGE-REGRESSION `
  --evidence-dir test_reports/f701a/bp/bp3_20261116/run_bp3_04_txmap_compat `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 `
  --approved-overrun --approval-ref BP3-W8-20261116-whole300
```

| 项 | 值 |
|---|---|
| `run_id` | **`20261116T115320Z_33648`** |
| counts | `PASS=3 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0` |
| exit_code | `0`；total wall 64.013s |
| `BP3-PROJECTION` | **PASS**；5.243s；**24 tests（16 GREEN + 8 RED）** |
| `BP3-BP2-ROUTES-REG` | **PASS**；5.781s；**31 tests OK（21 GREEN + 10 RED）** |
| `BP3-BRIDGE-REGRESSION` | **PASS**；52.917s；`test_u0_http_bridge.py` **79 tests OK** |
| 资源 | adapter RSS ≤27.4MB；child ≤112.0MB；avail ≥9116.6MB；`orphans=[]` |
| 器械自检 | `live_event_request_seen / replay_request_seen / state_request_seen` 全 true |

### 7.4 指纹与写面

| 文件 | size | mtime | sha256 |
|---|---|---|---|
| `u0_kernel_adapter.py`（只读） | 188615 | 2026-11-16 19:41:09 | `6157904b48f4274f206cff7edf28e9921666c851a1e4a69fee7bca2e59093708` |
| `u0_http_bridge.py`（改） | 350946 | 2026-11-16 19:51:33 | `b132b17553c1f2d746a4a4111a5e4ce45e72092666791cf90769685a354e6fb4` |
| `test_u0_bridge_terminal_projection.py`（改） | 33510 | 2026-11-16 19:52:53 | `f98d750ccfe1d82f0d77735ceecad523751be25eaedc4ac4f7589a239a56d2d6` |

- **未写**：`u0_kernel_adapter.py`、`public/**`、`u0_bridge_standalone.py`、模块i、dev/live、共享核/桥 → **否**。

### 7.5 FC-BP-3 3e 与残余

- **FC-BP-3 3e（U0 `session.idle` 映射保留 additive）**：**PASS（契约级，端到端）**——
  adapter 单一 compat idle 携带 `source_type`/`terminal`/`confirmed_at` 等，桥采用且不双发；
  legacy 原始 terminal 路径仍可投影。**3f（TerminalView 仅 TX 投影）**：桥复用 adapter/TX 单一投影，不自造。
- **残余**：
  1. 选项 A 下**原生 live 流**收到的是 compat `session.idle`（不再有原始 `session.terminal`）；
     原生 envelope 仍可从 replay/backlog 获得。桥**不重建** native envelope（缺 idempotency_key/lease_id/
     causation/correlation 等，重建即伪造）→ 交 M2/INT 裁决消费面。
  2. 真实模块i compat `session.idle` 仍缺 V2 字段 → fail-closed（不发 idle，回退旧行为），待 TX durable/模块i 补字段。
  3. `_terminal_compat_terminated` 为 adapter 模块级有界登记；测试用 `_terminal_compat_reset()` 清空。
  4. 未跑 live / 通道 B；真实核行为 `UNDECIDABLE`。
  5. rules-6 正式变更档仍待 M2/PL 归档（本报告 §七 为同构替代）。
  6. 若模块i/TX 未来再改双发（terminal+idle），桥 tracker 仍按 session 去重（不会双 idle），但需保持 terminal 先到/或 idle 携带 terminal 载荷。

**边界句**：**TX-MAP compat 适配完成 ≠ BP 子支线闭合；F701-a 未闭合；R14 未跑。**


