# F701-a INT-W11 · FC5 静态/契约矩阵（第 3 项；不跑 live）

> 叶：INT-W11（F701-a / W11 第 3 项）。日期：2026-11-16。
> 角色：叶；**未自闭合**（INT 未闭合；FC5 未闭合；F701-a 未闭合；R14 未跑）。
> 边界：**只读产品代码**；只写 `test_reports/f701a/integration/int_w11_20261116/**`；
> **未跑 live / MDLT / 通道 B**；**未 spawn dev**；**未重启共享核/桥**；
> **未写** `public/**`、模块0/模块i 产品码、`u0_http_bridge.py`、`u0_kernel_adapter.py`、bridge/adapter。
> 本文件只做**静态与契约级**判定；凡需真实运行期的命题一律 `UNDECIDABLE`（交通道 B）。

## 〇、输入与指纹（只读确认）

| 项 | 值 | 证据 |
|---|---|---|
| adapter `u0_kernel_adapter.py` | 188615 bytes / 2026-11-16 19:41:09 / sha256 `6157904b48f4274f206cff7edf28e9921666c851a1e4a69fee7bca2e59093708` | 本叶 `Get-FileHash`（只读） |
| bridge `u0_http_bridge.py` | 355911 bytes / 2026-11-16 20:09:05 / sha256 `5a30ce852e29e78c390bb7ee0950dd426a93167db45aea8647877b621924bd2b` | 同上 |
| `public/interface_stub/U0_kernel_adapter.pyi` | 22368 bytes / 2026-11-16 15:37:05 / `# @version 2.1.0` | `read`（只读） |
| `public/schema/terminal/*` | 9 个契约文件（terminal_event / terminal_view / terminal_transaction / termination_request / session_state_view / terminal_error / terminal_error_codes / CHANGELOG / validate_contract.py） | `glob` + 只读解析 |

已读锚点（原文）：`.eureka/specs/F701-a/spec.md` §三/§十九、`checklist.md` FC5/CP3/CP5b/§十 VC-INT/§十二 manifest、
`topology.md` §十五 接口表；报告：`tx/tx3_20261116`、`tx/tx4a_20261116`、`tx/tx567_20261116`、`bp/bp2_20261116`、
`bp/bp3_20261116`、`bp/bp78_20261116`。

> 三值口径（本文件）：`PASS` = **静态命题**可机判且证据齐；`BLOCKED` = 静态可判定但链路缺件（无消费者/无实现）；
> `UNDECIDABLE` = 需真实运行期/通道 B，当前不可判定。**未跑的内容一律不得写 PASS。**

## 一、FC5 接口登记（topology §十五 I-01..I-06）

| 接口 | 生产者 → 消费者 | 本叶静态核对结论 |
|---|---|---|
| I-01 | TX → BP：`TerminalEvent`/`confirmedAt`/state | 桥侧消费同一 TX 投影（`_bp3_compat_terminal` 复用 adapter `_tx_terminal_view_from_event`）；**静态 PASS** |
| I-02 | BP → IS：`TerminalView` 最小终态 | IS 侧存在纯函数/类型（`TerminalViewLike` / `applyTerminalView`）但**无产品调用点**；**BLOCKED** |
| I-03 | BP → IS-P1：原生 terminal/replay/after_seq/active set | 桥侧原生面就绪（契约级）；**消费面缺失**（`/state`、`/active` 无产品消费者）→ **BLOCKED** |
| I-04 | MB → 全员：基线/SLO | 本叶不消费（存在 `test_reports/f701a/mb/**`）；**未判定** |
| I-05 | MB/TX/BP/IS → INT：各自闭合证据 | TX/BP 报告在案；IS/MB 目录在案但本叶未读原文；**UNDECIDABLE**（见 INT-FC5-25） |
| I-06 | INT → TAIL：合流结论 + R14 诉求 | 本叶**不产出**合流结论（未闭合）；R14 未跑，**UNDECIDABLE** |

## 二、FC5 静态/契约矩阵

> 每条 = 一个可证伪命题；`scope` 标注该命题的可判层（static / contract / runtime）。

| ID | 链路 / 命题 | scope | 三值 | 证据（路径:行 / 报告） |
|---|---|---|---|---|
| INT-FC5-01 | **terminal 生产**：核 `session.terminal` 经 adapter 映射为**单一** compat `session.idle` + additive `terminal`；缺 V2 字段 fail-closed（不伪造 confirmed、不双发） | contract | **PASS** | `modules/模块0_核适配层/u0_kernel_adapter.py:2570`（`_map_v1_event`）、`:2595-2597`（terminal 分支）、`:2520`（`_map_terminal_compat`）、`:2484`（`_terminal_compat_frame`）；`test_u0_terminal_mapping.py`；`test_reports/f701a/bp/bp3_20261116/REPORT.md` §七 |
| INT-FC5-02 | **桥侧 exactly-once**：terminal-bearing 双输入路径只发 1 个 idle；post-terminal 抑制；同 event_id/seq 事实冲突显式升级 `bridge.compat_native_conflict` | contract | **PASS** | `u0_http_bridge.py:3777`（`_Bp3TerminalTracker`）、`:3716`（`_BP8_CONFLICT_TYPE`）、`:3757`（`_bp8_terminal_conflict_problem`）、`:6217`（compat 流 `observe`）、`:5832/:5881`（原生 `observe_native`）；`bp3_20261116/REPORT.md` §七、`bp78_20261116/REPORT.md` §5.3-5.4 |
| INT-FC5-03 | **terminal → UI 消费**：F701 `TerminalView` 被产品代码消费 | static | **BLOCKED** | IS 侧只有类型/纯函数：`modules/模块12_集群树可视化/src/domain/isObjectModel.ts:458`（`TerminalViewLike`）、`:479`（`applyTerminalView`，调用点仅 `__tests__`）；Canvas `IsTerminalFact` 仅由测试注入（`view/ClusterTreeCanvas.tsx:557/621`）；cherry 的 `terminalFacts` 属 f39 `TerminalFact`（`cancelled/failed`）**另一谱系**（`src/renderer/src/services/subagent/terminalFacts.ts`），非 F701 `confirmed/integrity/source` |
| INT-FC5-04 | **compat terminal → 旧 UI 回合终态**：单一 compat `session.idle` 仍驱动旧 `session.status(idle)` / `isTurnComplete` 路径 | static | **PASS** | `u0_kernel_adapter.py:2602-2615`（非 terminal 载荷 idle → `session.status idle`）；cherry 消费：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:2352`、`:3100`（`session.status==='idle'`） |
| INT-FC5-05 | **/state 生产**：`GET /api/session/{id}/state` 路由 + V2 `SessionStateView` 消费方契约校验（五值/terminal/terminal_confirmed 双向、`terminal_confirmed==terminal.confirmed`） | contract | **PASS** | `u0_http_bridge.py:4041`（`_BP2_NATIVE_ROUTES`）、`:5023`（handler）、`:3169-3183`/`:3671-3685`（契约校验）；`u0_kernel_adapter.py:4015`（`fetch_session_state`）；`bp2_20261116/REPORT.md` §2.1 |
| INT-FC5-06 | **/state 消费**：存在产品消费者 | static | **BLOCKED** | 全仓（modules + cherry src，排除 tests/dist/node_modules）无 `/api/session/{id}/state` 调用点（本叶静态扫描，见 §五） |
| INT-FC5-07 | **原生 V2 `/state` 端到端**：真实核返回原生 `SessionStateView` 并经桥到消费者 | runtime | **UNDECIDABLE** | TX-3 §七-2（当前核无原生 V2 `/state`，adapter 走 compat 投影）；TX-4A §六-4；无 live |
| INT-FC5-08 | **/active 生产**：`GET /api/session/active` = 核 busy 集（与旧 `/api/session/status` 同函数同 read-coalescer 键），桥不自建第二集合 | contract | **PASS** | `u0_http_bridge.py:5061`（handler，`:5073` 同键 `session-status`、`:5090-5095` 响应）；`u0_kernel_adapter.py:1782`（`fetch_busy_session_ids`，`:1803` 谓词）；`bp78_20261116/REPORT.md` §5.5 |
| INT-FC5-09 | **/active 消费**：存在产品消费者 | static | **BLOCKED** | 全仓无 `/api/session/active` 产品调用点；旧门控仍用 `/api/session/status`（`cherry-studio-v1.9/src/main/services/idepanel/gateState.ts:50` 注释、`idePanelWiring.ts:61`；`EurekaAgentService.ts:4240`） |
| INT-FC5-10 | **S3**：`active.observed_at_ms` / `stale` 的缓存年龄与真实 TTL 语义 | runtime | **UNDECIDABLE** | 见 §三-S3 |
| INT-FC5-11 | **S4**：真实核 `terminal→idle` 与 terminal 在 `/session/status` 的 `type` 表示；adapter `type != idle` 谓词依赖 | runtime | **UNDECIDABLE** | 见 §三-S4 |
| INT-FC5-12 | **SSE replay 契约**：`after_seq`/`Last-Event-ID` 排他、gap/重复显式 409、`drained=False` 且无帧 → 503（不 200-empty）、全局游标 501 | contract | **PASS** | `u0_http_bridge.py:5681`（`_handle_native_sse_replay`）、`:5712`（`_native_sse_session_flow`）；`tx/tx567_20261116/REPORT.md` §二（RED 7/7、GREEN 8/8）、`bp2_20261116/REPORT.md` §2.3/§〇·二-H1/S2 |
| INT-FC5-13 | **SSE 消费**：存在常驻订阅者 | static | **PASS** | `cherry-studio-v1.9/src/main/services/agents/services/channels/GlobalEventStream.ts:235`（`fetch(bridgeBaseUrl + '/api/event')`）；`EurekaAgentService.ts:68/1740`（`globalEventStream.subscribe`） |
| INT-FC5-14 | **SSE 运行期**：真实核断流/重连/边界不丢、seq 起点 | runtime | **UNDECIDABLE** | BP-2 §四-5、BP-3 §四-6、BP-78 §5.6-4；无 live |
| INT-FC5-15 | **message 契约**：`after_seq`/`limit` 严格、原生对象不变量、空结果 `confirmed_empty`、不 200-empty（S1 fail-closed 502） | contract | **PASS** | `u0_http_bridge.py:4967`（`_handle_fetch_session_messages` 追加分支）、`:5097`（原生 handler）；`bp2_20261116/REPORT.md` §2.4 + S1 修复 |
| INT-FC5-16 | **message 消费**：旧消费者仍在用 `/api/session/{id}/message` | static | **PASS** | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:2427/2439`（`GET /api/session/:sid/message`） |
| INT-FC5-17 | **message 运行期**：旧核数组/多页/`>200` 回落路径行为 | runtime | **UNDECIDABLE** | BP-2 §四-1、§四-12；无 live |
| INT-FC5-18 | **旧消费者事件链**（`session.next.*` / `session.status` / `session.idle` / 文本 / tool / step）契约级回归 | contract | **PASS** | `bp78_20261116/REPORT.md` §5.3-5.6（GREEN 14 / RED 10 + 消融）；`bp3_20261116/REPORT.md` §七；`tx/tx567_20261116/REPORT.md` §四 |
| INT-FC5-19 | **旧门控 `/api/session/status`**：消费者存在且与 `/active` 同源 | static | **PASS** | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:4240`；`gateState.ts:50`；`idePanelWiring.ts:61`；桥侧同源见 INT-FC5-08 |
| INT-FC5-20 | **旧消费者 live 回归**（真实核 + 真实 Cherry） | runtime | **UNDECIDABLE** | TX-7 §4.3、BP-2 §四-9、BP-78 §5.6-4/5；叶边界禁 live |
| INT-FC5-21 | **无第二真相（桥）**：桥内无 session/terminal 持久表、无自建 busy 集合、无 `terminal_confirmed` 赋值 | static | **PASS** | `u0_http_bridge.py` 全文件检索：无 `sqlite3` / `CREATE TABLE` / `INSERT INTO` / `busy_sessions` / `terminal_confirmed[...]=True`（仅错误字符串）；软设施 `_message_cache`/`_ReadCoalescer` 为 TTL 只读缓存（`bp2_harness/audit_second_truth.py` 白名单 S1/S2）；`bp78_20261116/REPORT.md` §5.5 |
| INT-FC5-22 | **无第二真相（adapter 单投影）**：confirmed 只由 V2 terminal event 派生；compat 视图不声称 confirmed | static | **PASS** | `u0_kernel_adapter.py:3368`（`_tx_terminal_view_from_event`：`:3397-3399` integrity/confirmed/source=persist）、`:3788-3838`（compat state → 仅从 `session.terminal` 派生后置 confirmed，并经 `_tx_validate_state_view:3662` 双向校验）、`:3769-3770`（`bridge_compat` 不得声称 confirmed）；`public/schema/terminal/terminal_view.schema.json`（`source=bridge_compat ⇒ confirmed=false`） |
| INT-FC5-23 | **三方对账**（核 DB/事件、桥 `/state`+SSE、UI store/DOM 同 `terminal_event_id`/`seq`/`confirmed_at`） | runtime | **UNDECIDABLE** | VC-INT 要求端到端 trace + DOM；BP-8 仅离线桥层 K2C=0（`bp78_20261116/REPORT.md` §5.4/§5.5）；无 live/无 DOM |
| INT-FC5-24 | **compat/native 同事件冲突升级**：同 `event_id`/`seq` 事实不一致 → 显式 `bridge.compat_native_conflict` + 双方原文 + `current_undecidable` | contract | **PASS** | `u0_http_bridge.py:3716/3721/3757/3830`；`bp78_20261116/REPORT.md` §5.2/§5.4（含消融 `ablation_conflict_helper_is_load_bearing`） |
| INT-FC5-25 | **I-05 四子支线证据齐备**（MB/TX/BP/IS 可复算收口） | static | **UNDECIDABLE** | TX/BP 报告在案；`test_reports/f701a/is/**`、`mb/**` 目录存在但本叶未读原文；INT 收口需四支线闭合证据（checklist FC5/CP3） |

**统计**：`PASS=14` / `BLOCKED=3` / `UNDECIDABLE=8` / 合计 25 行。

## 三、S3 / S4 专项（明确 `UNDECIDABLE`）

### S3 · `active.observed_at_ms` / `stale` 的缓存年龄与真实 TTL 语义

- **状态**：`UNDECIDABLE`。
- **静态事实**：`observed_at_ms = int(time.time()*1000)`（**桥响应时刻**，非核观测时刻）；
  `stale` 恒 `False`（`u0_http_bridge.py:5090-5095`）；数据经 `_coalesced_read("session-status", ...)`（`:5073`）微合流，
  TTL 由 `BRIDGE_READ_COALESCE_TTL_MS` 控制；**响应不携带 `cached_at_ms`/缓存年龄**。
- **为何不可判定**：`stale=false` 只表示「本次读取落在 coalescer TTL 内」，**未独立采样缓存年龄/真实 TTL 边界**，
  无法区分「刚读核」与「TTL 内旧值」；需 live/通道 B 以可控 TTL + 核状态变更做时间序采样。
- **交通道 B**；**不得**写成已证明或产品红/绿。

### S4 · 真实核 `terminal → idle` 与 terminal 在 `/session/status` 的 `type` 表示

- **状态**：`UNDECIDABLE`。
- **静态事实**：adapter `fetch_busy_session_ids` 谓词为 `info.get("type") != "idle"`（`u0_kernel_adapter.py:1803`）；
  `/api/session/active` 忠实投影该集合（`:5070`）。
- **依赖后果（必须显式指出）**：若真实核把已终止会话报为 `type="terminal"`（或任何非 `idle` 值），
  **active set 会包含 terminal 会话**；桥侧测试只证明「等于核谓词」，**不证明真实核 terminal 的 `type` 口径**。
- **为何不可判定**：真实核 `session/status` 的 terminal 取值、terminal 是否曾短暂 busy，均需 live 观测；
  当前只有契约级/fake 核证据（`bp2_20261116` §2.2、BP-78 §5.6-1）。
- **交通道 B**；adapter 谓词修改属 adapter owner（M2/TX），本叶禁写。

## 四、静态覆盖 / 缺口（结论）

**已静态覆盖（PASS）**：terminal 生产与桥侧 exactly-once/冲突升级；`/state`、`/active` 生产端契约与错误映射；
SSE replay 契约；message 契约；旧消费者事件链/门控/message 的静态接线；无第二真相（桥无持久表、adapter 单投影）。

**静态缺口（BLOCKED）**：

1. **F701 `TerminalView` 无产品消费者**（INT-FC5-03）——IS 侧仅纯函数 `applyTerminalView` + 测试；
   cherry `terminalFacts` 为 f39 谱系，不消费 F701 `confirmed/integrity/source`。
2. **`/api/session/{id}/state` 无产品消费者**（INT-FC5-06）。
3. **`/api/session/active` 无产品消费者**（INT-FC5-09）——旧门控仍走 `/api/session/status`。

**运行期缺口（UNDECIDABLE，均需通道 B/live）**：原生 V2 `/state` 端到端、SSE 断流重连、message 旧核/多页、
旧消费者整链 live、三方对账（含 DOM）、S3、S4、I-05 四支线证据齐备。

## 五、只读复算命令（本叶实际执行；均 ≤30s/条）

```powershell
# 1) 指纹（只读）
Get-FileHash "modules\模块0_核适配层\u0_kernel_adapter.py","modules\模块0_核适配层\u0_http_bridge.py" -Algorithm SHA256

# 2) 桥侧无第二真相（只读全文检索；期望：无 sqlite/CREATE TABLE/INSERT/busy_sessions/terminal_confirmed= True）
Select-String -Path "modules\模块0_核适配层\u0_http_bridge.py" `
  -Pattern 'sqlite3|CREATE\s+TABLE|INSERT\s+INTO|busy_sessions|terminal_confirmed.*=\s*True'

# 3) 消费者存在性（只读；期望：/state 与 /active 均无产品命中）
Get-ChildItem -Recurse modules,cherry-studio-v1.9\src -Include *.ts,*.tsx -File |
  Where-Object { $_.FullName -notmatch 'node_modules|\\dist\\|__tests__|\\.test\\.' } |
  Select-String -Pattern 'api/session/active|/session/\$\{[^}]*\}/state'

# 4) IS 侧消费点（只读；期望：仅 __tests__ 命中）
Select-String -Path "modules\模块12_集群树可视化\src\**\*.ts*" -Pattern 'applyTerminalView\('
```

> 说明：本叶**未执行任何**测试运行器/探针/脚本；以上均为只读检索与哈希。未跑 live、未 spawn、未重启共享面。

## 六、是否可收口

**INT 不可收口（未闭合）**。理由（全部静态可证）：

1. FC5 核心链路「terminal → UI」在产品代码中**无消费端**（INT-FC5-03），`/state`、`/active` 亦无产品消费者
   （INT-FC5-06/09）——静态即不满足「贯通」；
2. VC-INT 要求端到端 trace + 三方对账 + 旧消费者回归（checklist §十），其中**运行期部分 0 证据**（UNDECIDABLE 8 行）；
3. CP3 判据为「FC5 全过 + 旧消费者回归」，当前 `未闭合`；CP5b 更要求 manifest 自校验与 VC-INT 可复算。

**收口输入清单** → 见同目录 `INT_CLOSEOUT_INPUTS.md`。**本文件不宣称 INT/FC5/F701-a 闭合，R14 未跑。**

## 七、写面合规

- 写入：`test_reports/f701a/integration/int_w11_20261116/INT_MATRIX.md`、`int_matrix.json`、`INT_CLOSEOUT_INPUTS.md`。
- **未写**：`public/**`、`modules/**`（含 adapter/bridge/模块i）、`.eureka/**`、`.trae/**`、`current-note.md`、产品码。
- 是否触碰禁止写面：**否**。
