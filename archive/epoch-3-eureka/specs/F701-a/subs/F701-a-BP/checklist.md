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

### 9.5.5 处置词表扩展 D-4（`additive` 第 8 值；2026-11-15 PL 裁决登记）

| id | 差异 | owner | 是否计失败 | 是否阻塞 CP5b | 处置 |
|---|---|---|---|---|---|
| **D-4** | 处置词表新增 **`additive`**（BP `spec §3.1` 七值 → **八值**） | **BP** | **否** | **否** | 定义=「**TX 新增、legacy 无对应字段**」；仅用于 bridge 侧 additive 透传（不替换旧字段）。落点：`test_reports/f701a/bp/mapping/mapping_table.json.disposition_vocabulary` + `mapping_table.md §〇`。**不改 public、不改 BP spec 正文**；措辞对齐留 V3 记录 |

- [x] `mapping_table.json.disposition_vocabulary` 含 8 值且 `additive` 有定义（PATCH 2026-11-15）。
- [x] `mapping_table.md §〇 处置词表` 由生成器输出（勿手改）。
- [x] 使用 `additive` 的行：`BR-03`（`session.status.version`）、`BR-05`（`session.idle.terminal`）——均为 additive 透传，不替换旧字段。
- [x] 未改 `public/**` / BP `spec` 正文（本登记只落在 BP 子锚 + 映射表）。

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

---

## 十四、BP prep 叶证据索引（append-only，2026-11-15）

> 本节只登记 **prep（只读审计）** 的产物与三值；**不改** §一..§十三 任何判据、**不构成** FC-BP 任何 PASS。

### 14.1 产物（主落点 `test_reports/f701a/bp/prep/**`）

| # | 产物 | 内容 | 状态 |
|---|---|---|---|
| 1 | `prep/mapping_inventory.md` | 桥/U0 映射现状（7 条事实 F-1..F-7 + 8 个证据块 + 3 条 `当前不可判定`） | 已落盘 |
| 2 | `prep/field_disposition_draft.md` | TX 三对象字段处置**草案**（27/22/18 全覆盖；message/part 10 项 `UNCLASSIFIED`；M-1..M-13 + R-1..R-9） | 已落盘（草案，未冻结） |
| 3 | `prep/v3_decision_materials.md` | V3-D1..D5 选择题材料 + D4.1 信封形状子项 + 9 条输入事实 | 已落盘（材料，不代裁） |
| 4 | `prep/legacy_consumers.md` | 旧消费者路径 19 条（L1 12 / L2 3 / L3 4）+ 未穷举层 | 已落盘（`U-06` 未消除） |
| 5 | `prep/bp_write_surface_proposal.md` | 逐文件/逐区段写面提案（u0_kernel_adapter / u0_http_bridge / 新投影模块 / 测试 / public s0601） | 已落盘（**未生效**） |
| 6 | `prep/recheck/independent_recheck.md` | 独立盲复核原始结论转录（C1–C22 + N1–N2，同一 `task_id`） | 已落盘 |

### 14.2 器械自检与独立复核

| 项 | 结果 |
|---|---|
| 器械自检（本叶） | 每条静态事实带 `file:line` + 原文摘录；**未做运行期观测**（共享核 4096 / 桥 8770 DOWN，按纪律未启动） |
| 独立盲复核 | `ses_e219c3044ffe3umMFSuM67CbZk`（general，只读）：C1–C22 **21/22 SUPPORTED**、1 条措辞需修正（已修）、0 UNDETERMINED；补核 N1–N2 **2/2 SUPPORTED**（并纠正 children 5000 上限适用范围）；原始结论 `prep/recheck/independent_recheck.md` |
| 红先证 | **不适用**：本叶未新增可判绿/红的测试判据（只做静态事实清单）；若后续把"字段不丢"写成判据，须补 RED/GREEN 两跑 |
| 复核不覆盖 | "处置选择是否正确"、"兼容是否真不破"、"运行期是否丢字段"——属 BP-1..8 实现 + 双通道证据 |

### 14.3 三值（严格区分）

| 对象 | 三值 | 依据 |
|---|---|---|
| **BP prep（本叶交付）** | **`PASS`（范围限定）** | 5 件产物齐 + 逐条 file:line + 独立复核 21/22 SUPPORTED；**不含**运行期与实现 |
| BP-1..8 实现 | `未开始` | V3/CP1/TX 未过 |
| **BP 子支线** | **`未闭合`** | 主 FC3 未承载；V3/CP1/V2 未过 |
| 运行期行为类主张（桥是否真丢字段/是否真无 replay） | `当前不可判定` | 共享面 DOWN；需 MB-3 桥探针 + F40 |

### 14.4 阻塞门与下一入口

| 门 | 状态 | 需要谁 |
|---|---|---|
| **V3** | 材料已备（`prep/v3_decision_materials.md`），裁决 `未开始` | 主线程 `[V]`（子代理不 `question`） |
| **TX V2（I-01 前置）** | `BLOCKED(V2)` | 人类裁决（TX 包已备） |
| **CP1 写面** | `未登记` | PL（V3 后逐文件登记；本 prep 已给提案） |
| `EUREKA_BRIDGE_SEMANTICS` 开关 | **不存在**（G-5 未满足） | BP-1 落点设计 + PL 登记 |
| message/part 契约 | **无契约源**（10 项 `UNCLASSIFIED`） | PL/V2 三选一（见 `field_disposition_draft §四`） |

> **边界句（必须保留）**：**BP prep = PASS（只读范围）；BP 未实现、未闭合；F701-a 未闭合；R14 未跑。** 不得把"字段清单齐"写成"字段不丢已证明"，不得把"映射草案"写成"兼容已不破"。

---

## 十五、BP-1 证据索引（append-only，2026-11-15；V3 落账后）

> 本节只登记 **BP-1（映射/草案）**；不改 §一..§十四 的判据。**BP 未实现**；`FC-BP-2..8` 仍 `未闭合`。

### 15.1 FC-BP-1 子判据（严格三值）

| 子判据 | 状态 | 证据 |
|---|---|---|
| **1a 映射表冻结** | **`未闭合`（条件性）** | `mapping/mapping_table.json` v1.0.0（draft-v1，对 **V2 已批草案** 冻结）；**public 未落盘** ⇒ 落盘后须 revalidate；不写"已冻结" |
| **1b 无 UNCLASSIFIED** | **`已满足`** | `counts.unclassified = 0`（141 行全覆盖；10 项 message/part 记 `unsupported`+reason，不记 UNCLASSIFIED） |
| **1c 处置/空值/版本/错误语义齐** | **`已满足`** | 七值词表全覆盖；`compat_target=null` 必带 `compat_null_reason`（14 项）；`version=1.0.0`；错误码不新增（BR 行与 §3.5） |
| **1d V3 记录在案** | **`已满足`** | `v3/decision_record.md`（D1/D2/D3/D4/D4.1/V2 逐条 + 回滚） |
| **FC-BP-1 总体** | **`未闭合`** | 1a 未满足 ⇒ 不得 PASS；其余三项不替代 1a |

### 15.2 证据清单（可复算）

| 产物 | 路径 | 复算命令 |
|---|---|---|
| 映射表生成 | `mapping/build_mapping_table.py` | `python test_reports/f701a/bp/mapping/build_mapping_table.py` |
| golden 校验（F40） | `mapping/evidence/BP1-GOLDEN/**` | 见 `summary.json` / `cmd.json` |
| 红先证（F40） | `redfirst/evidence/BP1-REDFIRST/**` | 同上 |
| 消费者计划 | `consumers/update_plan.md` | 静态（20 路径对应） |
| 写面提案 v2 | `write_surface_proposal_v2.md` | 静态（逐文件+区段+令牌） |

### 15.3 红先证实际值（**必须按实际报**）

| 项 | 实际值 |
|---|---|
| `BP1-GOLDEN` | adapter `PASS`（rc=0，0.551s）；内部 20/20 checks |
| `BP1-REDFIRST` | adapter `PASS`（rc=0，0.562s）；内部 13/13（**GREEN 6 + RED 7**） |
| **RED(product)** | **实际红**：`RF-5_PRODUCT_TERMINAL_LOSS` —— 当前 U0 `_map_v1_event` 不把 `session.terminal` 映射为 `session.idle`/`terminal`（`u0_kernel_adapter.py:2389`） |
| **GREEN 范围** | **仅参考投影器**（表驱动 oracle），**不代表产品已修复**；产品 GREEN 须 BP-3 实现后另跑 |
| 非恒真 | RF-1/2/3/4/7/8 各有一条 RED 反事实断言实际抛 `AssertionError` |

### 15.4 器械自检

- 两次 F40 执行均九件套齐（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`），`orphans` 无残留。
- golden native 由 **TX 独立校验器**（`tx/contract/validate_contract.py`）验证，不用自写镜像。
- 映射表计数由生成器计算并写入 JSON（不手抄）；本清单中的数字均来自 `mapping_table.json`。
- 未启动共享核/桥（ops 正在恢复），无运行期观测。

### 15.5 未闭合项与阻塞（显式）

| id | 项 | 类型 | 需要什么 |
|---|---|---|---|
| B-1 | `public/schema/terminal/**` 未落盘 | 依赖未到 | Geass + s0601 |
| B-2 | 非 terminal 事件 `seq` 来源未证 | 未观测 | MB-3/TX-2 |
| B-3 | message/part 无 V2 契约（10 项 unsupported） | 判据未冻结 | PL/V2 三选一 |
| B-4 | readmodel 缺 `fencing_token`/`executor_*`/`active_message_id` | 环境/上游 | F701 A0-ARCH |
| B-5 | `status=none` 仍要求 `scope.targets>=1`（M-14） | 判据待澄清 | TX/V2 |
| B-6 | 核 `children` 端点有无未证 | 未观测 | MB-3/核 |
| B-7 | `EUREKA_BRIDGE_SEMANTICS` 不存在 | 实现前置 | BP-1 落点 + PL |
| U-06 | 旧消费者全路径未穷举 | 未观测 | BP-7 / PL 授权口径 |

> **边界句（必须保留）**：**BP 未实现、未闭合；public 零写入；F701-a 未闭合；R14 未跑。** 映射表 draft-v1 可复算 ≠ 字段不丢已证明。

---

## 十六、BP-1 收口 + BP-2 prep 证据（append-only，2026-11-15 第二批）

> 本节不重复 §十五；只登记第二批产物、状态变化与**未闭合**事项。

### 16.1 产物索引

| # | 产物 | 用途 | 状态 |
|---|---|---|---|
| 1 | `bp/v3_record.md` | V3 八项 + V2 落账（决策→落点→影响→回滚）+ I-1..I-5 差异 | 已落盘 |
| 2 | `bp/mapping/assertions.md` | A-1..A-9 字段级断言 + 复算命令 + 14 项 `null+reason` 清单 | 已落盘 |
| 3 | `bp/consumers/update_plan.md §五` | 三分类 v2（必须改 0 / 保持 17 / 待定 3） | 已追加 |
| 4 | `bp/bp2_plan/**` | BP-2 补丁/测试/红先证/回退计划 | 已落盘（**未生效**） |
| 5 | `bp/prep/field_disposition_draft.md §十` | 风险重判（消除 2 / 缓解 1 / 仍在 6 / 新增 1） | 已追加 |

### 16.2 FC-BP-1 子判据（第二批更新）

| 子判据 | 状态 | 变化 |
|---|---|---|
| 1a 映射表冻结 | **`未闭合`** | 不变：`public` 未落盘；且 `mapping_table.status` 的 V2 表述待 PATCH（I-1） |
| 1b 无 UNCLASSIFIED | `已满足` | 不变（0） |
| 1c 处置/空值/版本/错误语义 | `已满足` | 新增 `assertions.md` 可复算命令 |
| 1d V3 记录在案 | `已满足` | 升级为 `v3_record.md`（八项 + V2 + 差异） |
| **FC-BP-1 总体** | **`未闭合`** | 1a 未满足；独立复核未回 ⇒ **BP-1 最高 `未证明`** |

### 16.3 BP-2 prep（计划，不是证据）

| 项 | 状态 |
|---|---|
| 补丁计划（逐文件/区段/令牌 T-A..T-G） | `已证明（计划完备）` |
| 测试计划（A-01..A-16 + B-01..B-04） | `已证明（双通道齐）` |
| 红先证计划（RF-9..RF-16） | `已证明（设计齐）`；**执行 `未证明`** |
| 回退计划 | `已证明（分组件 + 禁止项）` |
| **实现** | **`未开始`**（`BLOCKED(gate)`，G-A..G-E） |

### 16.4 关键数字（按实际）

| 项 | 值 |
|---|---|
| consumer 字段行 | 103（preserve 65 / alias 7 / derive 13 / rename 2 / additive 2 / drop+reason 1 / unsupported 13 / reject 0） |
| internal 行 | 38（全 drop+reason；不投影） |
| `UNCLASSIFIED` | 0 |
| compat `null+reason` | 14（TE-27 payload + SS-U1..U3 + MS-01..MS-10） |
| TX 覆盖 | TE 27 / TV 22 / SS 18，`missing=[]` |
| `BP1-GOLDEN` | F40 `PASS` 20/20（0.54s） |
| `BP1-REDFIRST` | F40 `PASS` 13/13（GREEN 6 + RED 7；**产品 RED 实存**） |
| 消费者三分类 | 必须改 **0** / 保持 **17** / 待定 **3** |

### 16.5 未闭合 / 待办（与 §15.5 合并看）

| id | 项 | 归属 |
|---|---|---|
| I-1..I-5 | 映射表/早副本与现行口径的差异（V2 状态、blockers 缺 B-5..B-7、flag 未存在等） | 下一批生成器 PATCH + 复核（**本轮不静默改**） |
| I-6 | 类型占位（internal 38×`any`）+ TE `payload` 类型窄于 schema | 同上 |
| I-7 | TE nullable 3 项与 schema 不符（`executor_shard_id`/`causation_id`/`correlation_id`） | 同上 |
| I-8 | 处置词表多用 `additive`（BP spec §3.1 七值无此值） | **PL 裁**（纳表 or 改 `preserve/derive`） |
| I-9 | PL 分派独立复核 **case `BLOCKED`**（`whole=300>120` 未带 `--approved-overrun`） | PL 复跑（加审批或降 whole≤120） |
| B-1..B-7 / U-06 | 同 §15.5 | 见上 |
| 独立复核 | BP-1 外部复核**未完成**（I-9） | PL |
| BP-2 门 | G-A..G-E | PL/V2/Geass |

> **边界句（必须保留）**：**BP 未实现、未闭合；public 零写入；F701-a 未闭合；R14 未跑。** 断言清单可复算 ≠ 字段不丢已证明；计划完备 ≠ 可执行。

---

## 十七、BP-1 PATCH + 重跑证据（append-only，2026-11-15 第三批）

> 本节只登记 PL 裁决后的 PATCH 与重跑；不改 §一..§十六 判据。

### 17.1 PATCH（7 项，全部落地）

| 项 | before → after | 证据 |
|---|---|---|
| I-1 | `V2 人类已批准` → `V2=awaiting_human` | `mapping_table.json.status` |
| I-2 | blockers 4 → **7**（B-5/B-6/B-7） | `mapping_table.json.blockers` |
| I-4 | 无 → `native_opt_in_flag_present=false` + note | `mapping_table.json.flags` |
| I-6 | internal `any` 无说明 → 行内占位说明 + `type_placeholders{count:38}` | JSON 行 notes + table block |
| I-7 | `executor_shard_id` F→T；`causation_id`/`correlation_id` T→F（`conflict=E-9 待 V2 裁`） | JSON 行 + `nullable 49→48` |
| K4 | compat 三态补 **22 键**；null+reason（1/10/7） | `golden/compat/*.json` |
| I-8/D-4 | 词表 **8 值**；`additive` 定义 | `mapping_table.md §〇` + §9.5.5 |

### 17.2 重跑（F40 唯一入口；120/120/30/30）

| case | 六值 | wall | 内部 checks | 九件套 |
|---|---|---|---|---|
| `BP1-GOLDEN-R3` | **PASS**（其余 5 值 0） | 0.551s | 20/20 | `mapping/evidence/BP1-GOLDEN-R3/**` |
| `BP1-REDFIRST-R3` | **PASS**（其余 5 值 0） | 0.551s | 13/13（GREEN 6+RED 7） | `redfirst/evidence/BP1-REDFIRST-R3/**` |

资源/审批：adapter RSS ≤27.5MB、child ≤9.8MB、avail ≥14.3GB、`orphans` 空；`approved_overrun=false`、`human_approved=false`。
证据追加：R2 保留，**R3 取代 R2 为现行有效**（因 R2 后改 golden）。

### 17.3 FC-BP-1 子判据（PATCH 后）

| 子判据 | 状态 | 变化 |
|---|---|---|
| 1a 映射表冻结 | **`未闭合`** | status 已纠正为 `awaiting_human`，但 `public` 仍未落盘 ⇒ 不冻结 |
| 1b 无 UNCLASSIFIED | `已满足` | 0（不变） |
| 1c 处置/空值/版本/错误语义 | `已满足` | 词表 8 值 + null+reason 完整（K4 修） |
| 1d V3 记录在案 | `已满足` | `v3_record.md` |
| **FC-BP-1 总体** | **`未闭合`** | 1a 未满足 + 独立复核未回 PASS ⇒ **BP-1 最高 `未证明`** |

### 17.4 残余

| id | 残余 | 去向 |
|---|---|---|
| I-5 | 早副本旧 V2 表述（历史保留） | 以 `v3_record.md` 为准 |
| I-9 | 独立复核 2 未回 PASS | PL |
| E-9 | `causation_id`/`correlation_id` required 与核可能不恒提供的张力 | V2 |
| B-1..B-7 / U-06 | 同 §15.5 | 见上 |

> **边界句（必须保留）**：**BP 未实现、未闭合；public 零写入；F701-a 未闭合；R14 未跑。** 本次双绿 = 表级/参考投影器；**产品 GREEN 不存在**（RF-5 产品 RED 仍在）。

---

## 十八、BP-2 离线 harness + 门证据（append-only，2026-11-15 第四批）

> 本节只登记 **离线 harness/审计**（不写产品）。**harness 绿 ≠ 兼容不破**；运行期结论仍 `当前不可判定`。

### 18.1 产物与 F40 证据

| case | 六值 | wall | 证据目录 |
|---|---|---|---|
| `BP2-HARNESS-NATIVE` | **PASS** | 0.530s | `test_reports/f701a/bp/bp2_harness/evidence/BP2-HARNESS-NATIVE/**` |
| `BP2-HARNESS-PARITY` | **PASS** | 0.526s | `.../BP2-HARNESS-PARITY/**` |
| `BP2-HARNESS-SSE` | **PASS** | 0.536s | `.../BP2-HARNESS-SSE/**`（被 R2 取代） |
| `BP2-HARNESS-SSE-R2` | **PASS** | 0.551s | `.../BP2-HARNESS-SSE-R2/**`（含真空洞 RED） |
| `BP2-AUDIT-RED` | **PASS** | 0.531s | `.../BP2-AUDIT-RED/**` |
| `BP2-AUDIT-SCAN` | **PASS** | 0.539s | `.../BP2-AUDIT-SCAN/**` |

每案九件套齐（+adapter.log/summary.json）；RSS ≤27.5MB、avail ≥14.3GB、orphans 空；`approved_overrun=false`。

### 18.2 红先证实际值

| 脚本 | GREEN | RED（实际抛错） |
|---|---|---|
| `check_native_state.py` | 4 类样本 0 错 | **6** 条（`E_STATE_MISSING_TERMINAL` / `E_ACTIVE_SOURCE` / `E_EVENT_NOT_DURABLE` / `E_MSG_SEQ_MISSING` 等） |
| `check_compat_parity.py` | 2 组 0 错 | **2**（`E_PARITY_SEQ` / `E_FENCING_NULL_NO_REASON`） |
| `check_sse_replay.py` | 1 组 0 错 | **3**（缺 id / 重复回退 41,41 / 真空洞 41→43） |
| `audit_second_truth.py --red` | — | 合成注入命中 H1/H3/H6/H7，`missing=[]` |

### 18.3 AD-3 静态审计（当前）

- 扫描：`u0_kernel_adapter.py`（2402 行）+ `u0_http_bridge.py`（6060 行）。
- **hard = 0**、soft = 75（6 条白名单）、**unclassified = 0**。
- **范围限定**：本结论只覆盖 BP 写面两文件；全库扩面见 `bp2_harness/GATES.md §四`。

### 18.4 门（G-A..G-E）

| 门 | 状态 |
|---|---|
| G-A public 契约落盘 | **未过** |
| G-B pyi 2.1.0 落盘 | **未过** |
| G-C CP1 写面二次登记 | **未过**（note §14.5 BP 行「未生效」） |
| G-D TX-2 可用于 U0 消费 | **部分**（TX-2 草案有证据；契约未冻 + TX-3 未开始） |
| G-E 开关单点存在 | **未过**（0 命中） |

### 18.5 外置独立复核

| 项 | 值 |
|---|---|
| 复核叶 | `general`（只读） |
| `task_id`（逐字） | **`ses_e20f6f48fffeWZgn75kY422upB`** |
| 结论 | H1–H10 **全 SUPPORTED → 可采信**；报告 `bp/verify_harness/independent_review.md` |
| 采纳修正 | SSE 补真空洞 RED（R2）；GATES 明写扫描范围 |

### 18.6 三值

| 对象 | 值 |
|---|---|
| **BP-1** | **`已证明（形状层，限定）`**——映射表/golden/断言 + 独立复核 2 PASS（形状层）；**不**包含"字段不丢/兼容不破/运行期正确" |
| **BP-2** | **`未开始（harness 就绪）`** |
| harness/审计（本次） | `已证明（给定样本 / 静态扫描范围内）` |
| 运行期（真无 replay / 真不丢字段） | **`当前不可判定`** |
| **BP 子支线** | **`未闭合`** |

> **边界句（必须保留）**：**BP 未实现、未闭合；public 零写入；F701-a 未闭合；R14 未跑。** harness 绿只证明"给定样本形状合规"，不证明运行期正确，也不证明兼容不破。
