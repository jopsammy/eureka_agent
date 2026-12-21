# F701-a-BP · 证据面（checklist.md）

> **共用** `../../note.md` / `../../topology.md`。本文件只承载 BP 的证据判据；子支线不直接写 `../../note.md`（由 PL 汇总）。
> **纪律**：判据无独立证据 = 未定义；勾选至多表示动作完成，闭合须证据。BP 完成 ≠ F701-a 全局闭合；`R14` 尾巴未跑不得写全局闭合。

## 一、FC-BP-1..8 → 工作包 → 独立证据（保留主 FC 编号）

| 主判据 | 工作包 | 子判据（增补，不改主 FC） | 独立证据（可复算） | 复算方式 |
|---|---|---|---|---|
| **FC-BP-1** | BP-1 | 1a 映射表冻结；1b 无 UNCLASSIFIED；1c 字段处置/空值/版本/错误语义齐；1d V3 记录在案 | 机器可读映射表 + golden samples + V3 记录 | 静态断言：每个 native 字段有处置；旧/新样例双通过 |
| **FC-BP-2** | BP-2 | 2a `/state` 字段齐；2b **state 五值对齐 TX**（idle/running/stopping/terminal/unavailable）；2c **`terminal` TerminalView + `terminal_confirmed` 存在**；2d 404/503/502/504；2e 读一致性 ≤1 event / ≤1000ms | `bp/state/**` 契约测试 + 样例 | 请求/响应逐字段断言 + 错误注入 |
| **FC-BP-3** | BP-3 | 3a terminal 字段全；3b 不再压成 idle 布尔；3c accepted≠confirmed；3d 无 post-terminal；3e U0 `session.idle` 映射保留 additive；3f **TerminalView 仅由 TX 投影，不得桥自造** | `bp/terminal/**` 终止 A/B + 核/DB 对账 | 终止注入 + 字段逐项 + DB/event 对账 |
| **FC-BP-4** | BP-4 | 4a `id:`/`event:`/`data:` 帧；4b 单会话 Last-Event-ID/after_seq；4c 断流重连无漏/无重；4d 全局流边界显式 | `bp/sse/**` 断流重连 + 全局流边界 | 切断连接 + 重连 + seq/event_id 对账 |
| **FC-BP-5** | BP-5 | 5a `after_seq&limit` 严格大于；5b 无重复/漏；5c 空=confirmed-empty；5d 超时≠空；5e 兼容数组保留 seq/role | `bp/message/**` 契约测试 | 边界 -1/0/N/limit 1/50/200 + 超时注入 |
| **FC-BP-6** | BP-6 | 6a active={busy}；6b terminal 立即消失；6c 快照带 observed_at_ms/stale；6d 无第二集合 | `bp/active_set/**` 多会话注入 | 三态会话 + 轮询 + 与核 list 对账 |
| **FC-BP-7** | BP-7 | 7a 旧事件序列；7b 文本不重复；7c tool 帧齐；7d 旧消息形状；7e 旧门控不破 | `bp/compat/**` 旧消费者回归 | 旧路径端到端 + 事件序列快照 |
| **FC-BP-8** | BP-8 | 8a K2C=0；8b 无第二表/双写；8c 缓存可失效；8d 冲突升级；8e AEP/侧门未越界 | `bp/truth_audit/**` 对账表 + 静态扫描 | 核/桥/旧消费者三方对账 + 源码扫描 |

**双向覆盖**：FC-BP-1→BP-1 … FC-BP-8→BP-8；BP-1..8 无余无漏；主 FC3 由本表整体承载。  
**父 FC rollup**：本表全过 = 主 `FC3` 通过；但主 `FC5/FC6` 仍需 INT/R14，不得越级。

## 二、字段处置审计（FC-BP-1 硬门）

- [ ] 映射表含**每个**核字段（envelope / state / terminal / message / part / tool），每行有 `preserve|rename|alias|derive|drop-with-null+reason|reject|unsupported`。
- [ ] `UNCLASSIFIED` 计数 = 0；若 >0 → FC-BP-1 `FAIL`（不得用“后续补”放行）。
- [ ] 兼容视图丢字段必须 `null` + `compat_dropped_fields[]` + reason；原生视图必须保留原值。
- [ ] `null`（已知为空）与“缺失/未知”分开记录；不得用 0/`false`/空串冒充。
- [ ] 事件 `type.vN` 版本后缀剥离后分发，原 type 保留 `source_type`。
- [ ] 核 11 错误码原样透传；桥扩展错误码不混入核公共闭集。
- [ ] golden samples 至少覆盖：text-only、tool success、tool failed、multi-tool、terminal(interrupted/completed/failed)、空消息、未知 part、缺失可选字段。

证据：`test_reports/f701a/bp/mapping/**`（映射表 JSON/MD + 样例 + 断言日志）。

## 三、terminal 字段清单（FC-BP-3 硬门）

终止后逐项断言（兼容 + 原生两面）：

- [ ] `event_id` / `terminal_event_id` 存在且同值。
- [ ] `seq` / `terminal_seq` 存在且相等。
- [ ] `reason` ∈ `interrupted|completed|failed`。
- [ ] `confirmed_at` = terminal event `appended_at_ms`；不等于 `accepted_at_ms`。
- [ ] `accepted_at_ms`（若提供）来自 interrupt 响应，且 `confirmed_at >= accepted_at_ms`。
- [ ] `fencing_token` 保留。
- [ ] `interrupt_id` / `final_message_id` / `failed_shard_id` 保留（可 null，不得丢键语义）。
- [ ] `error_code` / `error_details` 保留（失败时）。
- [ ] `actor/state/cause` 若 TX 提供则保留；缺失 = null + `attribution_unavailable:true`，不得猜。
- [ ] `scope/cascade` 若 TX 提供则保留；缺失 = null + `scope_unavailable:true`，不得猜。
- [ ] 兼容 `session.idle` 携带 `terminal` additive 对象；**不再只是 idle 布尔**。
- [ ] terminal 后无新事件；重复 terminal 被拒（409）。
- [ ] `GET /state` 的 `terminal_reason/terminal_event_id/seq/confirmed_at` 与 terminal event 一致。

证据：`test_reports/f701a/bp/terminal/**`（终止注入 + 字段表 + 核/DB 对账 + 反例）。

## 四、SSE replay / after_seq（FC-BP-4/5 硬门）

- [ ] 单会话流帧含 `id: <event_id>`、`event: <type>`、`data: <envelope>`。
- [ ] `after_seq` 严格大于；`Last-Event-ID` 从该 event_id 之后开始。
- [ ] 断流重连：无漏帧、无重复、seq 单调；同一 event_id 幂等。
- [ ] `Last-Event-ID` 不存在 → 显式错误（400/502），不得从 0 静默重放。
- [ ] 全局流（无 `session_id`）：显式 `replay_scope:"global_unsupported"` 或逐会话替代；不得声称等价。
- [ ] heartbeat 15s；首帧 10s；重连 1/2/4s 最多 3 次；无无限循环。
- [ ] message `after_seq` 边界：`-1`（全部）、`0`、`N`、`limit=1/50/200`；无重复/漏。
- [ ] 空结果 = `confirmed-empty`；超时/断流 = `BRIDGE_UPSTREAM_TIMEOUT`/`当前不可判定`，不得空数组冒充。

证据：`test_reports/f701a/bp/sse/**`、`bp/message/**`（断流脚本 + seq/event_id 对账 + 超时注入）。

## 五、active set（FC-BP-6 硬门）

- [ ] 三会话：idle / busy / terminal；active set 只含 busy。
- [ ] terminal 会话立即从 active set 消失（以核 state 为准）。
- [ ] 返回 `observed_at_ms`；过期标 `stale:true`；不得当实时。
- [ ] `/api/session/status`（旧）与 `/api/session/active`（新）同源；两处不一致 → 冲突升级。
- [ ] 桥无 `busy_sessions` 持久/自增真值表；允许 TTL 缓存且 `source=kernel`。
- [ ] 多会话注入后与核 `GET /session?state=busy` 对账 = 0 差异。

证据：`test_reports/f701a/bp/active_set/**`（注入脚本 + 快照 + 对账）。

## 六、无双真相对账（FC-BP-8 硬门）

- [ ] 核 ledger/state/readmodel vs 桥 vs 旧消费者：K2C（核有桥无）= 0；非 0 逐条归因。
- [ ] 桥无 session/terminal/active 持久真值表；无第二 sqlite/jsonl。
- [ ] 桥无写核 ledger/readmodel/lease 的代码路径（静态扫描）。
- [ ] 缓存均带 `source=kernel` / `cached_at_ms` / TTL；可失效；不用于真值判断。
- [ ] 同 event_id/seq 的 compat/native 冲突 → `BRIDGE_COMPAT_NATIVE_CONFLICT`；保留双方原文；native/kernel 胜。
- [ ] 冲突未决时会话标 `current_undecidable`，不报绿。
- [ ] AEP 内部面未暴露给产品桥/UI；`/healthz` 只读。

证据：`test_reports/f701a/bp/truth_audit/**`（三方对账 + 静态扫描 + 冲突样例）。

## 七、旧消费者兼容回归（FC-BP-7 硬门）

- [ ] 旧事件序列完整：text started/delta/ended、tool called/success/failed、step ended、status、terminal→idle。
- [ ] 文本不重复：`part.text` 最终全文只发一次 delta；ended 不再带全文。
- [ ] tool：`tool`/`input`/`callID`/`messageID`/`result`/`error` 齐；TraceAggregator 不丢帧。
- [ ] 旧消息数组形状：`[{id,type,content,time,model}]`；最新在前；`seq/role` additive。
- [ ] 旧门控：`/api/session/status` busy 集正确；terminal 后不再 busy。
- [ ] 旧 `session.idle` 仍触发回合完成；无双重完成。
- [ ] 旧 permission/question 路径行为不变；新核 501 fail-closed，不假成功。

证据：`test_reports/f701a/bp/compat/**`（旧路径端到端 + 事件序列快照 + 回归日志）。

## 八、V3 / CP1 / 写面门

### 8.1 V3（BP-1 前/内）

- [ ] V3-D1 list/children：A（直连核只读）/B（bridge thin proxy）/C（禁止）；默认 A；记录理由与证据。
- [ ] V3-D2 AEP/fencing：默认不暴露；`/healthz` 只读；记录调用方与安全边界。
- [ ] V3-D3 permission/question：默认旧面 + 新核 501；不得假成功。
- [ ] V3-D4 原生路由命名：`/api/session/{id}/state`、`/api/session/active`、`/api/event`；与核对齐。
- [ ] V3-D5 兼容窗口/开关：默认 `compat`；`native` opt-in；回退演练。
- [ ] V3 未过 → BP 只能做映射草案/测试桩；实现 `BLOCKED(v3)`。

证据：`test_reports/f701a/bp/v3/**` + PL/人类裁决记录。

### 8.2 CP1 写面白名单

- [ ] CP1 已登记 U0/桥实现文件、测试文件、证据目录；逐文件列名，禁止“同类文件”外推。
- [ ] `public/` 仅 s0601 + 人类 `[V]`；未批准不得写。
- [ ] 不得写 `.eureka/.anchors/**`、rules、`AGENTS.md`、`current-note.md`、其他子支线。
- [ ] 未登记文件不得开工；越界即停手。

## 九、红先证 / F40 / 器械自检

- [ ] 每个新增/修改判据先做 RED（反事实断言，期望 `AssertionError`）再做 GREEN（正向通过）。
- [ ] 正式执行/复跑/取证经 `test_reports/_harness/test_entry_adapter.py`；不直跑 pytest/探针。
- [ ] 每 case 证据九件套：`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`。
- [ ] 代码级时间墙：单步 ≤30s、单案 ≤120s、整轮 ≤300s、stall ≤30s；超时=当前不可判定，不得空/False。
- [ ] 器械自检：注入内容核侧可检索；DOM 锚点命中>0；PID/端口 owner 一致；reload `timeOrigin` 变。
- [ ] MDLT 通道 B：提示词注入驱动终止/断流 → 旧 UI + 原生 state/terminal 逐环机判；不得只点 UI。

## 九·五、跨线一致性与反局部最优（对齐主 checklist §14/§十五）

### 9.5.1 接口三表 diff（BP 侧列）

| 字段 | BP 兼容 | BP 原生 | nullable | reason |
|---|---|---|---|---|
| `state` | 归一化 busy/idle | 五值 | 否 | 原生同 TX |
| `terminal` | additive/null | TerminalView | 否（status=none） | 唯一生产者 TX |
| `terminal_confirmed` | additive | 同 terminal.confirmed | 否 | 桥不得自推 |
| `terminal_event_id` | 必填 | 必填 | 否 | — |
| `seq` | 必填 | 必填 | 否 | — |
| `confirmed_at` | 可 null | 必填 | 是（兼容） | 旧消费者不读确认时刻 |
| `reason` | 可 null | 必填 | 是（兼容） | 旧消费者只读 idle |
| `scope` | 可 null | 必填 | 是（兼容） | UI 只用最小终态 |

- [ ] 字段名/类型/必填性与 TX/IS 一致；不一致必须登记 `reason`，否则 INT 判 `interface_drift`。
- [ ] `D-1`（兼容可缺 `fencing_token`）已登记；原生必须齐。

### 9.5.2 局部最优红旗（出现即处置）

- [ ] 桥自建缓存/补偿掩盖核缺失字段（第二真相前兆）。
- [ ] 两套映射表 / 两份 schema / 两个真相读模型。
- [ ] 指标改善但语义退化（终止乐观、idle 当 completed）。
- [ ] 单支线自造字段名，未入接口表。
- [ ] 报告只引用本支线证据，不引用跨线对账。
- [ ] 红旗未处置 ≥1 → BP-CP3 不得 PASS。

### 9.5.3 未证明项登记（交 VERIFY）

- [ ] 每个未证明/不可判定项含：`id`、命题、类型（未观测/判据未冻结/器械不足/环境缺失/依赖未到/范围外）、影响主张、需要什么才能证明、裁决人、当前状态。
- [ ] 交 VERIFY 汇总到 `test_reports/f701a/final/unresolved_register.md`；BP 不自行生成最终报告。

### 9.5.4 非生产者核验

- [ ] BP 至少一项关键证据由非 BP 生产者产生/复算（INT / VERIFY / 独立脚本）；否则 `VC-BP-*` 最高 `UNDECIDABLE`。
- [ ] 报告数值只来自 manifest key；手写数字不得冒充。

## 十、检查点（保留 BP-CP1..BP-CP4）

| 检查点 | 判据 | 状态 |
|---|---|---|
| **BP-CP1** | BP-1/2/3 完成；V3 已过；CP1 写面已登记 | `未闭合` |
| **BP-CP2** | BP-4/5/6 完成；replay/after_seq/active set 证据齐 | `未闭合` |
| **BP-CP3** | BP-7/8 完成；兼容回归 + 无双真相对账 | `未闭合` |
| **BP-CP4** | IS 可消费原生投影；INT 可对账 | `未闭合` |

> 三值：`已闭合 / 未闭合 / 当前不可判定`；任一点证据缺失或器械自检不成立 → `当前不可判定`，不得降级为“默认完成”。

## 十一、停手条件（任一命中即停）

- V3 未过 / CP1 未登记 / `public/` 未 s0601 → `BLOCKED(gate)`。
- 发现桥持久化第二真相 / 双写 / 第二表 → 立即停手，保留现场，PL/V3。
- compat/native 冲突无法归因 → `BRIDGE_COMPAT_NATIVE_CONFLICT`，`current_undecidable`。
- 资源门：avail <6144MB / 本进程 RSS >1GB / 超时墙 → 停手，清理，不报红绿。
- 旧消费者回归失败 → 回退 compat，不删旧路径。
- 任何“为了通过而放宽断言/删字段” → 测试缺陷，停手重做红先证。

## 十二、人类汇报清单（BP 完成后）

- [ ] FC-BP-1..8 逐条三值 + 证据路径 + 复算命令。
- [ ] 映射表：字段数/处置分布/UNCLASSIFIED=0/已知 drop 清单。
- [ ] A/B、断流重连、字段不丢、active set、after_seq、无双真相、旧消费者回归结果。
- [ ] V3 决策引用与未决项。
- [ ] 未证明 / 当前不可判定 / BLOCKED 列表（不得省略）。
- [ ] 明确写：**BP 完成 ≠ F701-a 全局闭合；下一步 INT + F34 R14**。
- [ ] 不写“已闭合”；不代替 PL 更新 `current-note`。
- [ ] 按主 `spec.md §17` R1–R6 提供切片；至少回答 Q3/Q4/Q5/Q9/Q10。
- [ ] 未证明项按主 `checklist §十五` 字段登记并交 VERIFY 汇总。
- [ ] 不自行生成 `test_reports/f701a/final/**` 最终报告；只提供 `bp/**` 与切片。

## 十三、交接（三段，强制）

- **(1) 工程过程**：已建立 FC-BP-1..8 与子判据、字段处置审计、terminal/replay/active set/对账/兼容回归/V3/CP1/红先证清单。
- **(2) 交接状态**：BP 证据面 v2 · 三值 = `未闭合`；V3/CP1 未过；BP-1 未启动；`../../note.md` 为共享交接。
- **(3) 最终结果**：证据判据成立；未闭合项 = V3、CP1、BP-1..8 证据、INT、R14；不得宣称闭合。
