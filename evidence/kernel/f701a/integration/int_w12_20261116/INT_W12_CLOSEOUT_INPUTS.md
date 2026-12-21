# F701-a INT-W12 · 收口输入清单（Demand-First 专项，给 M2）

> 叶：INT-W12（W12，demand-first 只读审计）。日期：2026-11-16。
> **本文件不宣称 INT / FC5 / F701-a 闭合；R14 未跑；未跑 live / 通道 B。**
> 结论性质：三条静态缺口的**消费者存在性**已可静态判定；**功能链路仍未闭合**。

## 一、给 M2 的三行结论

1. **`TerminalView` / `applyTerminalView`**：`applyTerminalView` 仅测试调用（8 次；非测试 0），且未从模块12 公开 barrel 导出；`ClusterTreeCanvas.terminalFacts`（`IsTerminalFact`）是唯一成形 UI sink，但生产 `Panel→Iso→Canvas` 链与 cherry 宿主**均未传该 prop**（非测试传参 0；测试 1）→ **UNCLOSED(demand_first_no_consumer)**。
2. **`GET /api/session/{id}/state`**：桥侧生产端在（route `u0_http_bridge.py:4042` / handler `:5023`），产品侧调用点 **0** → **UNCLOSED(demand_first_no_consumer)**。
3. **`GET /api/session/active`**：桥侧生产端在（route `:4043` / handler `:5061`），产品侧调用点 **0**；旧门控仍走 `/api/session/status`（`EurekaAgentService.ts:4240`、`turnConvergenceSentinel.ts:114`）→ **UNCLOSED(demand_first_no_consumer)**。

> 另：cherry `terminalFacts` 为 **f39 谱系**（`cancelled/failed`，无 `confirmed/integrity/source/terminal_id`），**不等价** V2 `TerminalView`，**不得计作消费者**。

## 二、可静态关闭的项（判定已闭合，非功能闭合）

| 项 | 静态判定 | 证据 | 说明 |
|---|---|---|---|
| INT-FC5-03 消费者存在性 | **无消费者**（已闭合的静态命题） | `isObjectModel.ts:458/479`；`isObjectModel.test.ts:262-278`；`ClusterTreeCanvas.tsx:557/561`；`ClusterTreeIso.tsx:626-647`；`ClusterTreePanel.tsx:326`；`ClusterTreeTrigger.tsx:1705-1728` | “是否存在真实消费者”= 否定；**链路缺件本身未闭合** |
| INT-FC5-06 消费者存在性 | **无消费者** | 桥生产端 `:4042/:5023`；cherry/modules 1..15 非测试扫描 0 | 同上 |
| INT-FC5-09 消费者存在性 | **无消费者** | 桥生产端 `:4043/:5061`；旧门控仍 `/status` | 同上 |
| f39→V2 等价性 | **不等价（已闭合的静态命题）** | `terminalFacts.ts:17/19-34`；`subagentTerminal.ts:93`；`types.ts:31/78-94` | 防止后续把 f39 facts 冒充 V2 |
| 指纹一致性 | adapter `6157904b…` / bridge `5a30ce85…` **与 W11 一致** | 本叶 `Get-FileHash` | 只读复核 |

> 采信纪律：“可静态关闭”仅指上述**否定式判定**；不得反推为 FC5 行 PASS。

## 三、需 owner 决策 / 实施的项（本叶不写产品码）

| 项 | 需要谁 | 要决定/做什么 | 本叶建议（不实施） |
|---|---|---|---|
| Terminal → UI 接线 | **模块12 host owner + cherry host owner** | ①是否本波次要求真接线；②数据源与映射责任归属 | 模块12 为 `ClusterTreePanelProps`/`ClusterTreeIsoProps` 增加 `terminalFacts` 透传；cherry 宿主从 `/state` 的 `terminal` 字段构造 `Record<id, IsTerminalFact>`，显式映射 `TerminalViewLike`；`applyTerminalView` 仅作宿主状态机。**不得**复用 f39 facts |
| `/state` 消费 | **cherry main owner**（或模块12 host） | 是否接消费者；落在 `EurekaAgentService` 轮询路径还是新 hook | 主进程轮询路径旁（`EurekaAgentService.ts:4226-4240` 附近）消费 `/state`；或 renderer hook |
| `/active` 消费 | **cherry main owner** | 是否把门控/活动探测迁移到 `/active`；或明确为“备用/后续” | 与 `/status` 同源，迁移风险低：`EurekaAgentService.ts:4240`、`turnConvergenceSentinel.ts:114`、`gateState.ts:50`、`idePanelWiring.ts:61` |
| 范围裁决 | **人类 `[V]`** | 若本波次只到桥/纯函数交付，需 `[V]` 明确范围并在 VC-INT 记残余 | 不得由本叶自行裁决 |

## 四、必须通道 B / live 的项（维持 W11 `UNDECIDABLE`）

| ID | 命题 | 为何仍需通道 B |
|---|---|---|
| INT-FC5-07 | 原生 V2 `/state` 端到端（真实核→桥→消费者） | 需真实核 + 消费者存在；当前消费者缺件 |
| INT-FC5-10 (S3) | `active.observed_at_ms`/`stale` 缓存年龄与真实 TTL | 需可控 TTL + 核状态变更时间序采样 |
| INT-FC5-11 (S4) | 真实核 terminal 在 `/session/status` 的 `type`；terminal→idle | 需真实核观测原文 `type` |
| INT-FC5-14 | SSE 断流/重连/边界 seq | 需真实 dev + 受控断连 |
| INT-FC5-17 | message 旧核数组/多页/`>200` 回落 | 需真实核多页会话 |
| INT-FC5-20 | 旧消费者 live 整链（事件/文本/tool/step/门控） | 需真实 Cherry 渲染层 DOM |
| INT-FC5-23 | 三方对账（核/桥/UI 同 `terminal_event_id`/`seq`/`confirmed_at`） | 无 UI 消费锚点时只能 `BLOCKED`；接线后仍需 DOM |
| INT-FC5-25 | I-05 四支线证据齐备 | 本叶未读 IS/MB 原文，不得代判 |

> 执行须经 F40 唯一入口适配器（`test_reports/_harness/test_entry_adapter.py`），单案 ≤120s，代码级墙 + 前置门；**本叶未执行**。

## 四·补：S3/S4 的“人话”解释（W13；不要求本轮人类裁决）

**通道 B（MDLT）是什么**：机器代替人类驱动**真实 dev 实例**（真实核/桥/UI），通过受控提示词注入或可控装置触发真实行为链，再逐环机判结果。它不是单测/契约测试，也不能用 fake/静态扫描替代——因为它要回答的是“真实运行路径上到底发生什么”。

**为什么 S3/S4 不能静态补**：
- **S3（`active.observed_at_ms`/`stale`）**：当前桥把 `observed_at_ms` 取为“响应时刻”、`stale` 恒 false；真实值取决于 coalescer 缓存年龄与核读模型滞后。静态代码只能证明“字段存在”，不能证明“缓存年龄/TTL 语义正确”；必须用真实 TTL 变更与时间序采样（通道 B）。
- **S4（真实核 terminal→idle / terminal 的 `type`）**：当前只有 fake/契约级对 `type != idle` 的投影；真实核在 `/session/status` 对 terminal 会话返回什么 `type` 未观测。若核把 terminal 报非 idle，`/active` 会残留 terminal；这只能由真实核观测证伪/证实（通道 B）。

**前置**：真实 dev 实例 + 共享核/桥可用 + 受控 TTL/状态变更注入 + F40 唯一入口 + 代码级墙/前置门；本轮不要求人类裁决，S3/S4 维持 **UNDECIDABLE**，不得写 PASS。

## 四·补二：W13 host 接线后的状态变化

- 已新增产品 host 调用：`EurekaAgentService.getKernelSessionState()` / `getKernelActiveSessions()`（`/state`、`/active`）；`useClusterTerminalFacts` 轮询并调用 module12 `applyTerminalViewToFact`；`applyTerminalView` 已从 module12 barrel 导出。三链不再是“0 消费者”。
- **仍不可宣称闭合**：`/active` 返回核 `ses_*`，f39 facts 键为 cherry childSessionId → 真实“同 id 覆盖”当前 `UNDECIDABLE`（需映射腿）；`completed` 不产 fact；terminal 从 active 消失的时序待通道 B；未跑 live。
- 证据：`test_reports/f701a/integration/int_w13_20261116/host/INT_W13_HOST.md`。

## 四·补三：W14 id 映射后的状态变化

- `EurekaAgentService.ts:3328 resolveParentRelay` = `sessions ∪ childRelays ∪ kernelToCherry`，`/state` `:4483` 附加 `cherry_session_id`；hook `pickV2FactKey` 只认 cherry id，未映射不合并。
- SOFT-1 修复：`useClusterTerminalFacts.ts:139 mergeV2Facts` 持久合并，duplicate/离开 active/无 terminal 不再丢 fact。
- 结果：id 空间错配从 **UNDECIDABLE** → **静态已接**；仍不是闭环：未映射会话、V2 fact 无 run 维度、`/active` terminal 时序、live/通道 B。
- `completed` 仍 fail-closed（`fact_withheld:reason:completed`），UI 完成映射 = owner 决策。
- 证据：`test_reports/f701a/integration/int_w14_20261116/{id_map/INT_W14_ID_MAP.md,int_matrix_w14.json}`。

## 五、不能宣称 / 不能写

- 不得宣称：INT 闭合、FC5 全过、CP3 过、F701-a 闭合、R14 完成。
- 不得把 `UNCLOSED(demand_first_no_consumer)` 写成产品红/绿；S3/S4 仍 `UNDECIDABLE`。
- 不得把测试、`wire/u0_client.py`、f39 `terminalFacts` 当作 F701 产品消费者。
- 不得写：`public/**`、`modules/**`、cherry 产品码、`.eureka/**`、`.trae/**`、`current-note.md`。
- 本叶自身 `task_id` 未见 → 由拉起方捕获；**当前不可判定**（不伪造）。

## 六、复算（只读）

```powershell
# 矩阵 JSON 合法性 + 摘要
python -c "import json;d=json.load(open(r'test_reports/f701a/integration/int_w12_20261116/int_matrix_w12.json',encoding='utf-8'));print(d['summary'])"

# 三端点/符号消费者（期望 0 非测试）
Get-ChildItem modules,cherry-studio-v1.9\src -Recurse -Include *.ts,*.tsx,*.py -File |
  Where-Object { $_.FullName -notmatch 'node_modules|\\dist\\|__tests__|\.test\.|\.spec\.|__pycache__' } |
  Select-String '/api/session/active|api/session/.*/state|applyTerminalView\('
```
