# F701-a INT-W11 · 收口输入清单（给 M2）

> 叶：INT-W11（W11 第 3 项）。日期：2026-11-16。
> **本文件不宣称 INT / FC5 / F701-a 闭合；R14 未跑。** 只交付「哪些静态可判 / 哪些必须人类或通道 B / live」的清单。

## 一、给 M2 的三行结论

1. **静态/契约级已覆盖**：terminal 生产与桥侧 exactly-once、冲突升级；`/state`、`/active` 生产端与错误映射；
   SSE replay 契约；message 契约；旧消费者事件链/门控/message 静态接线；无第二真相（桥无持久表、adapter 单投影）。
2. **静态缺口（3 条，需 M2 决策/排期）**：F701 `TerminalView` 无产品消费者；`/api/session/{id}/state` 无产品消费者；
   `/api/session/active` 无产品消费者。三者均**不是**测试问题，是链路缺件。
3. **运行期缺口（8 条）**：全部 `UNDECIDABLE`，必须通道 B/live；**当前 INT 不可收口**，CP3 不得判过。

## 二、可直接作为 INT 静态输入的子项（14 条 PASS）

| ID | 内容 | 可采信范围 |
|---|---|---|
| INT-FC5-01 | adapter 单一 compat 投影（terminal→idle+additive terminal，缺字段 fail-closed） | 契约级 |
| INT-FC5-02 | 桥侧 exactly-once / post-terminal 抑制 / 同事件冲突升级 | 契约级 |
| INT-FC5-04 | compat idle → 旧 `session.status(idle)` / `isTurnComplete` 接线 | 静态接线 |
| INT-FC5-05 | `/state` 路由 + `SessionStateView` 消费方契约校验 | 契约级 |
| INT-FC5-08 | `/active` = 核 busy 集、与旧 `/status` 同函数同键、不自建集合 | 契约级 + 静态 |
| INT-FC5-12 | SSE replay 排他/gap/重复/`drained` 503/全局 501 | 契约级 |
| INT-FC5-13 | SSE 常驻订阅者存在（`GlobalEventStream` → `/api/event`） | 静态接线 |
| INT-FC5-15 | message `after_seq`/`limit`/`confirmed_empty`/fail-closed 502 | 契约级 |
| INT-FC5-16 | message 旧消费者存在（`EurekaAgentService`） | 静态接线 |
| INT-FC5-18 | 旧消费者事件链契约级回归（BP-7 GREEN 14 / RED 10 + 消融） | 契约级 |
| INT-FC5-19 | 旧门控 `/api/session/status` 消费者存在且与 `/active` 同源 | 静态接线 |
| INT-FC5-21 | 桥无第二真相（无持久表/无自建集合/无 confirmed 赋值） | 静态 |
| INT-FC5-22 | adapter confirmed 只源自 V2 terminal event；compat 不声称 confirmed | 静态 + schema |
| INT-FC5-24 | compat/native 同 `event_id`/`seq` 冲突显式升级 | 契约级 |

> 采信纪律：以上 **不等于** 运行期正确性；不得据此写 VC-INT PASS，也不得替代通道 B。

## 三、必须由 M2（或人类 `[V]`）决策的链路缺口（3 条 BLOCKED）

| ID | 缺口（静态可证） | 证据 | 需 M2 决定什么 |
|---|---|---|---|
| INT-FC5-03 | F701 `TerminalView` 无产品消费者：IS 侧 `applyTerminalView` 仅测试调用；Canvas `IsTerminalFact` 仅测试注入；cherry `terminalFacts` 为 f39 谱系 | `modules/模块12_集群树可视化/src/domain/isObjectModel.ts:458/479`；`src/view/ClusterTreeCanvas.tsx:557/621`；`cherry-studio-v1.9/src/renderer/src/services/subagent/terminalFacts.ts` | ① 本波次是否要求「terminal→UI」真接线？② 若要求，谁接线（IS/模块12 host 或 cherry）？③ 若本波次只到桥、IS-5 纯函数视为交付，须人类 `[V]` 明确范围并在 VC-INT 记残余 |
| INT-FC5-06 | `/api/session/{id}/state` 无产品调用点 | 全仓静态扫描（排除 tests/dist）零命中；桥侧仅 `u0_http_bridge.py:5023` | 同上：要求消费者接线，或以 `[V]` 记录「端点就绪、消费面待后续波次」 |
| INT-FC5-09 | `/api/session/active` 无产品调用点；旧门控仍走 `/api/session/status` | `gateState.ts:50`、`idePanelWiring.ts:61`、`EurekaAgentService.ts:4240` | 是否把门控/活动面板迁到 `/active`（与 `/status` 同源，迁移风险低）；或明确 `/active` 为「备用/后续」 |

> 这三条是**架构/范围**问题，不是本叶可自行裁决；本叶不写产品码、不改契约。

## 四、必须通道 B / live 的项（8 条 UNDECIDABLE）

> 计划纪律（AGENTS §4.13）：仅列设计输入，**本叶未执行**。执行须经 F40 唯一入口适配器，单案 ≤120s，代码级墙 + 前置门。

| ID | 待证命题 | 建议触发路径（复用现有资产） | 建议机判判据（需先红先证） | 已知陷阱 |
|---|---|---|---|---|
| INT-FC5-07 | 原生 V2 `/state` 端到端（真实核） | 提示词注入起回合 → 桥 `/api/session/{id}/state` 轮询 | 五值 + `terminal_confirmed==terminal.confirmed` + `source/stale/observed_at` 结构稳定；终态 `status=confirmed` 字段齐 | 当前核可能无原生 V2（先判 `source`/字段集，缺则记 `BLOCKED`，不得当红） |
| INT-FC5-10 (S3) | `active.observed_at_ms`/`stale` 缓存年龄与 TTL | 可控 `BRIDGE_READ_COALESCE_TTL_MS` + 核 busy→idle 变更；两次读 `/active` 比时间 | 第二次读的 `stale`/年龄必须如实反映缓存（当前恒 false，若无 `cached_at` 则为**契约缺口**）；用可控 TTL 制造确定窗口 | 不得用固定 sleep 撞 TTL；缺 `cached_at_ms` 时应判 `UNDECIDABLE/契约缺口` 而非绿 |
| INT-FC5-11 (S4) | 真实核 terminal 在 `/session/status` 的 `type`；terminal→idle | 注入提示词完成/终止 → 读核 `/session/status` + 桥 `/active` | 终止后该会话 `type` 取值被记录；`/active` 是否包含它 = 核谓词忠实；含 terminal 即谓词缺口 | 不要用 fake 核替代；须记录原始 `type` 原文 |
| INT-FC5-14 | SSE 断流/重连/边界不丢、seq 起点 | 真实 dev + 桥 SSE；受控断连（客户端 abort）→ `Last-Event-ID` 续接 | 续接后帧 seq 严格递增且无洞/无重；边界事件不丢；`bridge.upstream_eof` 出现后可续 | 不得把「静默 0 帧」当绿；缺帧须按 503/显式失败口径判 |
| INT-FC5-17 | message 旧核数组/多页/`>200` 回落 | 真实核多页会话；带 `after_seq`/`limit` 与无参两路对比 | 无参旧数组形状不变；原生对象 `next_cursor` 语义正确；多页不静默截断 | 旧核无 `seq` 时 additive 只对新核单页生效（BP-2 §四-1），不得当回归 |
| INT-FC5-20 | 旧消费者 live 整链（事件/文本/tool/step/门控） | 提示词注入 → 旧 Cherry 渲染层观测 DOM + 事件流 | 文本增量不重复、tool `call_id` 齐、`session.status/idle` 各一次、门控 busy→idle 正确 | 注入必须真实 textarea setter + Enter；禁用直改 store |
| INT-FC5-23 | 三方对账（核/桥/UI） | 终止一回合 → 核 DB/事件、桥 `/state`+SSE、UI DOM 同 `terminal_event_id`/`seq`/`confirmed_at` | 三层同值；K2C=0 且逐条归因；UI 侧须有 `terminal` 事实锚点（当前 `terminalFacts` 为 f39 谱系，先判是否可承载 F701） | 无 UI 消费锚点时不得报红，应 `BLOCKED`（消费面缺件） |
| INT-FC5-25 | I-05 四支线证据齐备 | 读 `test_reports/f701a/{mb,tx,bp,is}/**` 收口报告 + manifest | 四支线各 CP 三值齐、证据可复算 | 本叶未读 IS/MB 原文，不得代判 |

## 五、给 `evidence_manifest.json` 的建议（CP5b 前置，本叶不生成）

- `claims` 建议至少含：`INT.FC5.STATIC_MATRIX`（本目录三件，`kind=report`）、
  `INT.FC5.TERMINAL_TO_UI`（当前 `BLOCKED`，附缺口证据）、`INT.FC5.S3`/`INT.FC5.S4`（`UNDECIDABLE`）、
  `INT.FC5.E2E`（`UNDECIDABLE`，待通道 B）。
- 纪律：`status=PASS` 的 claim 必须有 `recompute.cmd` 且 `produced_by.task_id` ≠ 报告作者；
  本叶 `task_id` 由拉起方捕获回填（本会话未见自身 `task_id` → `当前不可判定`）。
- `coverage.uncovered` 非空 → CP5b 不得 PASS；本矩阵的 `BLOCKED`/`UNDECIDABLE` 必须进 `unresolved_refs`。

## 六、不能写 / 不能宣称

- 不得写：`public/**`、`modules/**`、`.eureka/**`、`.trae/**`、`current-note.md`、产品码、契约。
- 不得宣称：INT 闭合、FC5 全过、CP3 过、F701-a 闭合、R14 完成。
- 不得把 `BLOCKED` / `UNDECIDABLE` 改写为产品红/绿；S3/S4 已明确 `UNDECIDABLE`。

## 七、复算（只读）

```powershell
Get-FileHash "modules\模块0_核适配层\u0_kernel_adapter.py","modules\模块0_核适配层\u0_http_bridge.py" -Algorithm SHA256
Select-String -Path "modules\模块0_核适配层\u0_http_bridge.py" -Pattern 'sqlite3|CREATE\s+TABLE|INSERT\s+INTO|busy_sessions'
python -c "import json;d=json.load(open(r'test_reports/f701a/integration/int_w11_20261116/int_matrix.json',encoding='utf-8'));print(d['summary'])"
```

> 本叶实际执行的是只读哈希/检索与 JSON 解析（≤30s/条）；未跑测试运行器与任何探针。
