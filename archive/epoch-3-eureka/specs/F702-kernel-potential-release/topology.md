# F702-kernel-potential-release · 结构面（topology.md）

> **锚位**：四锚点之「结构面」（定形 = `spec.md` / 结构 = 本文件 / 执行 = `tasks.md` / 证据 = `checklist.md`）。
> **定位**：工作图 / 点级矩阵 / 冲突图 / 最大独立集 / 委派树 / 调度与令牌 / 逐点 brief / 回退 / 假设。读者 = 调度者、独立审查方。
> **生命周期**：滚动（高频变）；变更走 append 区，不覆写已闭合结论。
> **拆点纪律**：点 = 最小可独立闭合交付单元；从交付物反推；矩阵六列填满；矩阵 → 冲突图 → 独立集 → 调度可复算。

## 〇、单元定位

F702 解决的是「新核能力已到位、旧核假设仍在压制」的执行化问题：把一个审计路线图（29 缺口 + 人类轴心验收）拆成**在 F701-a/R15 冻结后可串并行调度、每点可独立验收、写面冲突显形**的 36 个工作点。它不是若干散件，因为所有点共享同一组执行门、同一套三值/四值证据纪律与同一批共享写面令牌。

## 一、工作图总览

- **根**：F702-kernel-potential-release
- **分支（闭包单元）**：`G1 事件/文本交付` / `G2 能力与策略` / `G3 读面与消费` / `G4 人类轴心验收`
- **当前工作包层（单点工作包）**：**36 个**（A1–A6 / B1–B9 / C1–C3 + C4a/C4b + C5 / D1–D8 / E1–E2 / F1–F5）
- **可选叶层**：不预建更深层；叶内若出现新的独立闭包（如 G08 能力面分命令类型），由叶按 §4.17 自主再拆并登记 `task_id`。

```mermaid
flowchart TD
  ROOT["F702 核潜力释放"]
  G1["G1 事件/文本交付"]
  G2["G2 能力与策略"]
  G3["G3 读面与消费"]
  G4["G4 人类轴心验收"]
  ROOT --> G1
  ROOT --> G2
  ROOT --> G3
  ROOT --> G4
  GCLOSE["G2 closeout（W6，主线程）"]
  G1 --> GCLOSE
  G2 --> GCLOSE
  G3 --> GCLOSE
  G4 --> GCLOSE
  E1["E1 G07 契约解钉"] --> E2["E2 G06 增量投影"]
  A1["A1 G01 投递"] --> A2["A2 G03 终态"]
  A2 --> A3["A3 G20 桥映射"]
  A3 -.-> D5["D5 G20 主进程映射"]
  A3 --> A4["A4 G16 delta 分类"]
  A1 --> A5["A5 G04 去扇出"]
  A2 --> A6["A6 G15 错误帧"]
  B1["B1 G02 解除上限"] --> B2["B2 G08 shell"]
  B1 --> B3["B3 G09 lease"]
  B3 --> B4["B4 G11 孤儿"]
  B4 --> B5["B5 G17 深度"]
  B5 --> B6["B6 W4-10 异步"]
  B6 --> B7["B7 W4-08 身份"]
  E2 --> A4
  A2 -.-> D6["D6 W4-06 终态消费"]
  C2["C2 G14 readmodel"] --> C1["C1 G13 busy"]
  C1 -.-> D8["D8 G13 哨兵"]
  A1 --> C2
  C4a["C4a G05 容量参数"] --> C4b["C4b G05 SSE 入口护栏"]
  A1 --> C4b
  A3 --> F1["F1 S2 H1/H2"]
  D5 --> F1
  A1 --> F2["F2 H4 分解"]
  A2 --> F2
  F1 --> F4["F4 Baseline v1"]
  F2 --> F4
  C4b --> F4
```

**图例**：实线 = 严格依赖；虚线 = 接口/消费边。装置调度边不入图（见 §六）。

**G2 节点**：`GCLOSE` = W6 全局 closeout（**主线程**，非本中层），依赖 **FC1–FC8（FC9 即 G2 本身，不自含）**；F702 只交差异输入，不写 `current-note`；未过 G2 不得宣称全局闭合。

**拟委派树清单**：

```
F702（中层）
├─ G1 事件/文本交付（写面：session/event*/http_api + bridge + contracts）
│   ├─ L1-1 契约先行：E1
│   ├─ L1-2 事件/终态链：A1 → A2 → C4b → A3 → A5 → A6（A4 待 E2/A3；P0 A2/A3 前移）
│   └─ L1-3 增量投影：E2
├─ G2 能力与策略（写面：session/config, execution, builtin_tools, aep, governance）
│   ├─ L2-1 execution 车道：B1 → B3 → B9 → B8
│   └─ L2-2 builtin 车道：B2 → B4 → B5 → B6 → B7
├─ G3 读面与消费（写面：adapter/router/capacity ↔ cherry main+renderer）
│   ├─ L3-1 核/桥读面：C2 → C1，C3，C4a，C5
│   └─ L3-2 cherry 消费：D5 → D1 → D2 → D3 → D4，D6，D8，D7
└─ G4 人类轴心验收（写面：无产品码；装置 = self-iteration / 只读探针）
    ├─ L4-1 H1/H2：F1
    ├─ L4-2 H4 分解：F2
    ├─ L4-3 S0 对照：F3
    ├─ L4-4 Baseline v1：F4
    └─ L4-5 桥内排队：F5
```

## 二、从交付物反推拆点

**第 1 步 列交付物**：

| 交付物 | 候选点 |
|---|---|
| 可靠投递的 SSE/事件链（端口速率→0、21/21 投递） | A1 |
| 桥 `/state` 终态 200/≤5ms 且字段不丢 | A2 |
| 新核文本事件在桥被识别（`part.text`→`session.next.text.*`） | A3 |
| 主进程接受新核名称、idle 后 GetHistory | D5 |
| 桥可丢弃 delta 分类覆盖新核名 | A4 |
| 全局订阅 O(1) | A5 |
| 流内显式错误帧、错误码不误标 | A6 |
| 工具轮无产品硬上限 + 非计数安全阀 | B1 |
| 完整开放 shell + public/ OS 只读 | B2 |
| lease 终态释放 | B3 |
| 孤儿 child 被 interrupt | B4 |
| 嵌套深度/maxDepth 一致 | B5 |
| 每父并行度 >1（异步） | B6 |
| 子会话结构化身份 | B7 |
| tool_intent 策略落地 | B8 |
| `_sessions` 有界 | B9 |
| 定向 busy 读面 | C1 |
| catch_up 批事务 + readmodel 接入 | C2 |
| run_start_seq 采信 | C3 |
| 出站端口/流数容量参数（参数 + 入口护栏） | C4a + C4b |
| fresh 消费者显式 | C5 |
| 无 4096 暗路 | D1 |
| 热扫增量 | D2 |
| 看门狗证据源 | D3 |
| 1200ms 语义澄清 | D4 |
| canonical terminal 有生产消费者 | D6 |
| 集群树 BFS 可控 | D7 |
| 哨兵定向化 | D8 |
| delta 契约解钉 | E1 |
| delta 投影实施 | E2 |
| S2 H1/H2、H4 分解、S0、Baseline v1、桥内排队 | F1–F5 |

**第 2 步 闭合检验**：36 个候选点均能写出独立闭合判据（见 §三末列）；不能独立判定的（如「桥内排队」）被限定为测量设计 + 四值判据，而不是产品修复。

**第 3 步 粒度双界（E1）**：`L_min` = 可独立判定的最小语义单元（如「注入 canonical terminal → 状态机进 terminal 而非 settling」）；`S` = 单上下文可稳定完成量（单文件/单函数区段 + 其证据）。36 点均落在 `[L_min, S]`；G20/G03/G13 因跨写面被显式拆分（A3/D5、A2、C1/D8），不塞进单点。

**第 4 步 冲突面标注**：→ §三 六列矩阵。

**良构点五标准核对**：① 每点有独立闭合判据；② 产出可交付（文件/契约/证据）；③ 写面单一或显式声明（跨写面的点已拆）；④ 上下文可隔离（brief 可写）；⑤ 粒度在界内。

## 三、点级矩阵（六列）

> 装置缩写：`ISO-KB` = 隔离测试核 + 专用桥；`SI` = self-iteration 单实例；`RB` = renderer-browser；`RO-BR` = 只读桥探针；`STATIC` = 静态/单测。VB 见 `tasks.md §六`。

| 点 | 写面（文件 / 函数 / 区段） | 装置 | 依赖 | 验证批次 | 上下文 | **独立闭合判据** |
|---|---|---|---|---|---|---|
| **A1** G01 | `session/http_api.py:749-798`、`session/event_port.py:348-361`、`session/router.py:1052-1112` | ISO-KB | R15 E9/E10 冻结；F701-a W1 | VB-2 | 可隔离 | 当单条 SSE 流跑 ≥30s，端口新建速率应 ≈0 且无 10048；21/21 会话 terminal 投递，`ledger_but_not_live=0`；以便端口计数 + 投递对账复算 |
| **A2** G03 | `session/event_port.py:242-265`、`session/execution.py:1014-1042`、`u0_kernel_adapter.py:3026-3045,4371-4412`、`u0_http_bridge.py` state 出口 | ISO-KB | A1（投递稳定）；**V1 已裁=A（TX4 14 字段）**；s0601（若动 public）；R15 E1/E6 | VB-2 | 可隔离 | 当查询终态会话 `/state`，应 4/4 返回 **200 + ≤5ms + 14/14 字段**（TX4 事务终态，两条写路归一）；替代 503 + 566–628ms；以便契约测试 + 计时复算 |
| **A3** G20 桥 | `u0_http_bridge.py:2843-2848`（DELTA_EVENT_TYPES + 生命周期映射） | ISO-KB | R15 E6/E10；A2（同文件顺序） | VB-3 | 可隔离 | 当注入 `part.text`/`message.assistant`，应产出 `session.next.text.{started,delta,ended}` 等价帧且不重复；以便桥帧断言 |
| **A4** G16 | `u0_http_bridge.py:2007-2017` | ISO-KB | E2（delta 存在）；A3（命名基） | VB-3 | 可隔离 | 当新核 delta 事件进入桥，应可丢分类覆盖新核名或直通；G06 开启后无文本被丢弃；以便帧级断言 |
| **A5** G04 | `session/router.py:1073-1100` | ISO-KB | A1（同文件顺序） | VB-2 | 可隔离 | 当 S=50 全局订阅，应上游 O(1)（非 220.92 连接/s）且 1.49s 断连消失；以便连接计数 |
| **A6** G15 | `session/event_port.py:348-361`、`session/http_api.py:487-495`；错误帧契约（s0601 MINOR） | ISO-KB | A2（同文件顺序）；s0601 | VB-2 | 可隔离 | 当读路径失败，应映射明确错误码（非 SHARD_DOWN 误标），SSE 在 EOF 前发显式 error 帧；以便错误注入 + 帧断言 |
| **B1** G02 | `session/config.py:94-95,146-153`、`session/execution.py:41-43,746-772` | ISO-KB | 门；A2（T-exec 顺序） | VB-4 | 可隔离 | 当跑 5 步串行工具任务，应 5/5 完成（账本 0%→≈100%），无固定轮次上限；安全阀（无进展/墙钟/资源/interrupt）各有注入用例；以便账本 + 注入 |
| **B2** G08 | `session/builtin_tools.py:7,49,90-106,237,535-598`；`public/` OS ACL/只读挂载（环境侧）；治理三族配置（仅审计，不设审批门） | ISO-KB | B1（安全阀）；**V3 已裁=完整开放 shell + public/ OS 只读** | VB-4 | 可隔离 | 当执行任意命令（含 echo/文件类），应可执行且**无审批门**；当写 `public/`，应在 **OS 层被拒**（ACL/只读挂载/受限令牌），而非命令解析拦截；以便任意命令 + public 写拒绝双证据 |
| **B3** G09 | `session/execution.py:1014-1042,431,476-483,1162-1176`、`aep/**` | ISO-KB | B1（T-exec 顺序）；R15 E12 | VB-4 | 可隔离 | 当会话进入终态，lease 应从 active→released（231/231→0 active）；不触发 `EUREKA_FENCING_STALE`；以便 sql_lease 对账 |
| **B4** G11 | `session/builtin_tools.py:721-726`（`_safe_interrupt`） | ISO-KB | B2（T-builtin 顺序）；B3（组合修复） | VB-4 | 可隔离 | 当 task 等待循环异常，应 interrupt child；故障注入后孤儿数 = 0；以便注入 + 会话账本 |
| **B5** G17 | `session/builtin_tools.py:244-249,664-672,699-706,719-747`；`public` `subagent_limits`（若改，s0601） | ISO-KB | B4（B5 前置：G09/G11 已修） | VB-4 | 可隔离 | 当发起嵌套 task，应实际深度与契约 `maxDepth` 一致（public 默认 0 vs 核默认 2 漂移消除）；以便嵌套链 live + 契约测试 |
| **B6** W4-10 | `session/builtin_tools.py:244-249,664-747`、`u0_subagent_batch.py:164,188-201` | ISO-KB | B5（同文件顺序）；**V4 已裁=B（默认异步 + 同步开关）** | VB-4 | 可隔离 | **默认臂**：父 worker 立即释放、并行派 3 child 时 fan-out >1、无 ≤600s 轮询阻塞；**同步开关臂**：行为与现状一致；两臂 + 迁移/回滚证据齐 |
| **B7** W4-08 | `u0_task_subagent_synthesizer.py:56,229-238`、`session/builtin_tools.py:690-704`、`u0_capability_ledger.py:57-63` | ISO-KB | B6（T-builtin 顺序） | VB-4 | 可隔离 | 当创建子会话，应以 parentID 结构化判据识别（title 正则降为兜底）；fork/branch/compact/spawn 四类入账；以便合成器单测 + 账本 |
| **B8** G19 | `session/execution.py:743-745`、`session/tool_intent.py:19-73,76-80` | ISO-KB | E2（T-exec 顺序）；**V5 已裁=A** | VB-4 | 可隔离 | 当用户任务需要工具但文本未命中词表，应按 **V5 已裁=A（默认给工具，除非明显不需要）** 执行；5 步任务 `tools=None` 次数 = 0；以便策略测试 |
| **B9** G10 | `session/execution.py:288,453,1453,307-314,1268-1287` | ISO-KB | B3（T-exec 顺序） | VB-4 | 可隔离 | 当长跑产生终态/空闲会话，`_sessions` 应有界淘汰且读面回落账本；以便长跑曲线 + 内存 |
| **C1** G13 核 | `u0_kernel_adapter.py:1792-1818,1821-1843`、`session/router.py:1019-1044` | ISO-KB | C2（router 顺序）；A1/A5 释放 router | VB-5 | 可隔离 | 当 N=103 查 busy，应定向返回（1.739ms/374B 量级，非 8.429ms/4842B）；以便计时/字节对比 |
| **C2** G14 | `session/router.py:946-1016,1019-1044`、`contracts/readmodel_contract@0` | ISO-KB | A1（router 顺序） | VB-5 | 可隔离 | 当 catch_up 首投影，应 ≤350ms（非 3617.6ms）后才接 readmodel；热读 ≤1ms 量级；以便计时 + 读模型契约测试 |
| **C3** G12 | `u0_http_bridge.py:4738-4809,5289-5303,6055-6060` | ISO-KB | A 车道（bridge 顺序）；A2 | VB-5 | 可隔离 | 当核返回 `run_start_seq`，桥应采信而非预读 `/state`；终态会话白付 ≈610ms 消失、出口 12/12 非 null；以便 bridge trace |
| **C4a** G05 参数 | `u0_capacity_params.py` | ISO-KB | 无（唯一不占 R15 写面；**V9 已裁：保留+门前提早跑**） | VB-5 | 可隔离 | **容量哲学（§spec 十三-10，四优先级）**：① 有效利用（连接复用/多路利用、用足容量）；② 不机械约束 LLM/人类（不因容量限 agent/subagent 深度串并行、不限硬件内多实例）；③ 优雅回收（空闲回收/释放）；④ 优雅墙（真撞硬件上限才 503+Retry-After，墙贴近实测容量、不阻碍正常深度并行/多实例）。单独生产点饱和测试复算 |
| **C4b** G05 入口 | `session/http_api.py:749-798`（SSE 入口护栏） | ISO-KB | C4a（预算定义）；A1（同文件 T-http 顺序） | VB-2 | 可隔离 | 当流数达预算，入口应 503 + Retry-After 且不破坏 A1 的连接复用/游标；A1 后必须保留该护栏；以便饱和 + 回归 |
| **C5** W4-05 | `u0_http_bridge.py:5246-5265,7800-7820`、`EurekaAgentService.ts:4856` | ISO-KB | A4（bridge 顺序）；D5（T-cherry-main 顺序） | VB-5 | 可隔离 | 当停止链需要新鲜度，应显式 `fresh=1` 消费；500ms 缓存保留；非停止读者不被强制新鲜；以便缓存命中/新鲜计数 |
| **D1** W4-07 | `EurekaAgentService.ts:9596-9600,9789`、`OpenCodeKernelManager.ts:231-234,384-397` | STATIC + SI | R15 E2/E3/E11 冻结 | VB-6 | 可隔离 | 当 env 未设置，应不再回落 4096；空值 fail-closed 且有诊断；≥5 个直连点统一同源 resolve 或走桥；桥计数器可见；以便静态断言 + live |
| **D2** W4-01 | `EurekaAgentService.ts:9430,9443-9464,1773,9787-9794` | STATIC + SI | D1（同文件顺序） | VB-6 | 可隔离 | 当活跃回合，应无 1 req/s 固定热扫；首屏 200 行改为订阅/since 增量；以便请求计数 |
| **D3** W4-02 | `EurekaAgentService.ts:115-125,1704-1758,1862-1901` | STATIC + SI | D2（同文件顺序） | VB-6 | 可隔离 | 当 90s 零事件，应改读 `/state` 或 canonical 帧，不重放整条 `/message`；失败关闭保留；以便调用计数 + 误触发率 |
| **D4** W4-04 | `EurekaAgentService.ts:4256-4263,4558-4580,4690-4712` | STATIC | D3（同文件顺序） | VB-6 | 可隔离 | 当解释 1200ms，应明确为 mirror 有效期而非等待窗；不单独改值；最坏陈旧 ≈1820ms 文档化；以便注释/常量 diff |
| **D5** G20 主 | `EurekaAgentService.ts:785-813` + `session.idle` 后强制 GetHistory | STATIC + SI（live Cherry/CDP） | A3（映射）；V2 无关 | VB-3/6 | 可隔离 | 当收到 `part.text`/`message.assistant`，TYPE_MAPPERS 应识别；`.message-assistant>0`、store block ≠ unknown；S2 H1/H2 可采；以便 S2 证据 |
| **D6** W4-06 | `subagentState.ts:294-311,684-688` + 生产接线点（限 R15 Q-1 已列文件；否则闸门包） | RB + SI | A2/A3（canonical 形状） | VB-6 | 可隔离 | 当注入 canonical terminal，状态机应进 `terminal`（非 settling）；旧 run 不封新 run（runId 门）；生产 caller 存在；`fast_terminal>0`；以便 renderer 测试 + live |
| **D7** W4-11 | `useChildSessions.ts:39,42,142-149,175-230,301-334,342-386`、`api/agent.ts:256-266`、`routes/agents/index.ts:742` | RB | 无（渲染层）；子树契约 s0601 | VB-6 | 可隔离 | 当采集深树，应批量子树/增量行，目标深度不因 256 节点/2s 预算截断；事件→全量重扫消除；以便 BFS 调用计数 |
| **D8** G13 渲 | `turnConvergenceSentinel.ts:71-79` | RB | C1（定向 busy） | VB-6 | 可隔离 | 当活跃回合，哨兵应单会话或订阅，不再 5s 全表 busy；N=103 成本 ≤374B 量级；无假终态；以便请求/字节计数 |
| **E1** G07 | `contracts/architecture_contract@1.json:43-57,59-83`、`test_a1_model.py:242-244,262,629-633`、`public/schema/**`（s0601 MINOR） | STATIC | V2 + s0601；R15 E7b 冻结 | VB-7 | 可隔离 | 当契约落盘，应允许 delta 生命周期（或显式双形）且契约测试同步；字面漂移消除；版本/CHANGELOG 齐；以便契约测试 |
| **E2** G06 | `session/model_runner.py:592-791`、`session/execution.py:855-916` | ISO-KB | E1（严格）；B9（T-exec 顺序） | VB-7 | 可隔离 | 当工具轮/长回复，首可见文本应提前 p50 424.5ms（短回复≈0），无写放大/fencing；以便 A1 probe4 + 回归 |
| **F1** S2 H1/H2 | 无产品写面；测量脚本/证据 | SI（live Cherry/CDP） | A3+D5 修复；A1 稳定 | VB-8 | 可隔离 | 当 21 样本发送→首字/完成可见，应记录 H1/H2 p50/p95 且状态非 BLOCKED；与 S1 1914.4/2165.0 对照；以便 MDLT 证据包 |
| **F2** H4 分解 | 无产品写面；分段计时脚本 | SI（live Cherry/CDP） | A1/A2 稳定 | VB-9 | 可隔离 | 当点击停止→DOM settled，应给出 click→main→bridge→kernel→terminal→store→commit→DOM 八段，和≈D_total；并与 F34 ~0.35s 差异归因；以便分段表 |
| **F3** S0 | 无产品写面；测量脚本 | SI（live Cherry/CDP） | 无 | VB-10 | 可隔离 | 当 Madoka OFF 跑同一提示词集，应记录文本可见/时延基线；只作对照，不判缺陷；以便对照表 |
| **F4** Baseline v1 | 无产品写面；基线脚本 | SI（live Cherry/CDP） | A1/A2/A3/B1/C4a/C4b/D5；V6 知悉 | VB-11 | 可隔离 | 当 **n=31** 跑 4 核心格 BC1–BC4 + BC5 长任务/BC6 嵌套，应产出 p50/p95/valid 与污染检查；发布判据=显著性达标；以便基线报告 |
| **F5** W4-12 | 只读旁路/外部探针；不改产品 | RO-BR | R15 冻结（若需受控埋点） | VB-12 | 可隔离 | 当测桥 loop lag/executor/admission/governance drop，应按四值判据给出 PASS/FAIL/BLOCKED/UNDECIDABLE；无 profile 不报红；以便测量报告 |

> 六列无「待定」：D6 的接线点用「R15 Q-1 已列文件集合 + 闸门包」封闭；F5 用四值判据封闭。

## 四、冲突图（边型四分类）

### 4.1 边分类

| 关系 | 点对 | 边型 | 处理 |
|---|---|---|---|
| 同文件（`session/execution.py`） | A2 ↔ B1 ↔ B3 ↔ B9 ↔ E2 ↔ B8 | **串行边** | 固定顺序：A2→B1→B3→B9→E2→B8（T-exec） |
| 同文件（`session/builtin_tools.py`） | B2 ↔ B4 ↔ B5 ↔ B6 ↔ B7 | **串行边** | B2→B4→B5→B6→B7（T-builtin） |
| 同文件（`session/router.py`） | A1 ↔ A5 ↔ C2 ↔ C1 | **串行边** | A1→A5→C2→C1（T-router） |
| 同文件（`session/event_port.py`） | A1 ↔ A2 ↔ A6 | **串行边** | A1→A2→A6（T-event） |
| 同文件（`session/http_api.py`） | A1 ↔ C4b ↔ A6 | **串行边** | A1→C4b→A6（T-http） |
| 同文件（`u0_http_bridge.py`） | A2 ↔ A3 ↔ C3 ↔ A4 ↔ C5 | **串行边** | A2→A3→C3→A4→C5（T-bridge） |
| 同文件（`u0_kernel_adapter.py`） | A2 ↔ C1 | **串行边** | A2→C1（T-adapter） |
| 同文件（`EurekaAgentService.ts`） | **D5 ↔ D1 ↔ D2 ↔ D3 ↔ D4** ↔ C5 | **串行边** | **D5→D1→D2→D3→D4→C5**（T-cherry-main；P0 D5 前置） |
| 同文件（`OpenCodeKernelManager.ts`） | D1（独占） | — | T-cherry-ocm |
| 同目录不同文件（cherry renderer） | D6 ↔ D8 ↔ D7 | **调度边** | 文件级隔离；三者可并行 |
| 同目录不同文件（`session/**`） | A 组 ↔ B 组 | **调度边** | 文件级隔离 + 令牌；不按目录一刀切 |
| 严格依赖 | E1 → E2 | **串行边** | 契约先解钉 |
| 严格依赖 | A1 → A2 | **串行边** | 投递稳定是终态对账前提 |
| 严格依赖 | A2/A3 → D6 | **串行边** | canonical 形状先定 |
| 严格依赖 | A3 → D5 | **串行边** | 桥映射先于主进程消费（端到端联验） |
| 严格依赖 | E2/A3 → A4 | **串行边** | delta 存在后才谈分类 |
| 严格依赖 | C1 → D8 | **串行边** | 定向 busy 先于哨兵 |
| 严格依赖 | B1 → B2 | **串行边** | 无安全阀不放开 shell（资源风险） |
| 严格依赖 | B3/B4 → B5 | **串行边** | G09/G11 修后再放开深度 |
| 严格依赖 | B5 → B6 | **串行边** | 深度稳定后再改同步→异步 |
| 非严格依赖 | B4 ↔ B3；C2 ↔ C1；D5→D1..D4 | **并行边 + 风险** | 组合收益/同文件顺序标注（D5 先） |
| 共享装置 | F1 ↔ F2 ↔ F3 ↔ F4 | **调度边** | 同一 self-iteration 单实例，串行 |
| 共享装置 | F5 与 C3 的桥测试实例 | **调度边** | 只读探针错峰；不写产品 |
| 契约文件 | E1 / A6 / B5 / C3 / D7 的 public 变更 | **调度边（契约令牌）** | 逐文件 s0601；不并批同一文件 |
| 无关系 | 见 §五 MIS | **并行边** | 进入独立集 |

### 4.2 冲突图（文件族）

**W2 单车道调度序**：`A1 → A2 → C4b → A3 → A5 → A6`（P0 的 A2/A3 前移；T-http 只需 `C4b<A6`，T-event 只需 `A1<A2<A6`，与 A2 在 C4b 前不冲突——证据：C4b 依赖 C4a/A1，不依赖 A2；A3 依赖 A2）。

```
T-exec     : A2 ─ B1 ─ B3 ─ B9 ─ E2 ─ B8
T-builtin  : B2 ─ B4 ─ B5 ─ B6 ─ B7
T-router   : A1 ─ A5 ─ C2 ─ C1
T-event    : A1 ─ A2 ─ A6
T-http     : A1 ─ C4b ─ A6
T-bridge   : A2 ─ A3 ─ C3 ─ A4 ─ C5
T-adapter  : A2 ─ C1
T-cherry   : D5 ─ D1 ─ D2 ─ D3 ─ D4 ─ C5
T-contract : E1（event）/ A6（error）/ B5（limits）/ C3（additive）/ D7（subtree）
T-capacity : C4a
T-govern   : B2
T-config   : B1
T-toolintent: B8
T-contract-readmodel: C2
T-batch    : B6
T-synth    : B7
DEV-SI     : D1/D2/D3/D5/D6 + F1–F4（互斥，一栈；§4.2 仅示意，完整名单见 §5.1/§6.1）
```

> **O2 说明**：`§4.2` 的 `DEV-SI` 行是 MIS 复算入口（v1.2 增量复审重点）；完整互斥名单 = **D1/D2/D3/D5/D6/F1/F2/F3/F4**（见 §5.1/§6.1）。漏列 D1–D3 会重犯 v1.1 的 11 点误算。

## 五、最大独立集（MIS）+ 宽度声明

### 5.1 结构 MIS（仅写面/装置/契约冲突；**不含严格依赖**；不承诺同时启动）

**复算口径**：36 点按 `§三` 六列写面求并集；装置约束 = `DEV-SI` 互斥（D1/D2/D3/D5/D6/F1/F2/F3/F4）、`RB` ≤2（D7/D8）、`ISO-KB`/`STATIC`/`RO-BR` 可共存；公共契约同文件（E1/A6/C3 的 `event_envelope` additive）视为冲突。用分支限界对 36 点全局求最大独立集，**最大 = 12**。

```
S-MIS = { A3, A5, B1, B2, C4a, C4b, D4, D7, D8, E1, F2, F5 }   （12 点）
```

**逐对复算（文件族 + 装置）**：

| 点 | 文件族 | 装置 | 与其余 11 点的交集 |
|---|---|---|---|
| A3 | `u0_http_bridge.py` | ISO-KB | 无（A2/A4/C3/C5 不在集内） |
| A5 | `router.py` | ISO-KB | 无（A1/C1/C2 不在集内） |
| B1 | `config.py`+`execution.py` | ISO-KB | 无（A2/B3/B8/B9/E2 不在集内） |
| B2 | `builtin_tools.py`+治理配置 | ISO-KB | 无（B4–B7 不在集内） |
| C4a | `u0_capacity_params.py` | ISO-KB | 无 |
| C4b | `http_api.py` | ISO-KB | 无（A1/A6 不在集内） |
| D4 | `EurekaAgentService.ts` | STATIC | 无（D1/D2/D3/D5/C5 不在集内） |
| D7 | `useChildSessions.ts`/`api/agent.ts`/routes | RB（1/2） | 无（D6 不同文件；RB 余 1） |
| D8 | `turnConvergenceSentinel.ts` | RB（2/2） | 无（与 D7 文件不同；RB 满） |
| E1 | `contracts/**`+`test_a1_model.py`+public event | STATIC | 无（A6/C3 的同文件契约不在集内） |
| F2 | 无产品写面 | **DEV-SI（独占）** | 无（D1/D2/D3/D5/D6/F1/F3/F4 被 SI 排除） |
| F5 | 无产品写面 | RO-BR | 无（只读探针，与 ISO-KB 错峰） |

**全局最大性（B4 取最大）**：分支限界对 36 点全局求最大 = **12**；另有等价最大集（如把 **F2 换 D6**，仍 12；把 **B2 换 B4/B5/B6/B7** 之一，仍 12）。**13 不可达**：每一族的第二个点都与已选点同文件或同装置——

| 候选（第 13 点） | 冲突对象 |
|---|---|
| A1 / A2 / A4 / A6 / C1 / C2 / C3 / C5 | A5（router）或 A3（bridge）或 E1（public event）或 C4b（http） |
| B3 / B8 / B9 / E2 | B1（execution.py） |
| B4 / B5 / B6 / B7 | B2（builtin_tools.py） |
| D1 / D2 / D3 / D5 | D4（EurekaAgentService.ts）或 F2（DEV-SI） |
| D6 / F1 / F3 / F4 | F2（DEV-SI） |
| E1 已在集内；A6/C3 与 E1 同 public event | — |

> **对 GN-004 样例的核对**：`{A3,A5,B1,B2,C4a,D4,D7,D8,E1,F2,F5}`（11 点）是合法独立集；本集在其上增 **C4b**（`http_api` 不被任何已选点占用）得 12。**B4 与 B2 同 `builtin_tools.py`，不能同时加入**；若以 B4 替换 B2，仍为 12（不增至 13），故 B4 只是等价替换项。
>
> **依赖不进 MIS**：A3→A2、B1→A2、C4b→C4a、D4→D3、F2→A1/A2 等严格/顺序依赖不参与结构独立集；它们决定的是**就绪顺序**，见 `tasks.md` 波次。

### 5.2 执行门后首批可启动集（Ready-Frontier）

```
R-MIS = { E1, C4a, F3 }   （3 点；D7 结构上无依赖，但按 P2 优先级排入 W4）
```

**实际宽度**：**3**。
- 结构机会 = **12**；门后首批可启动 = **3**（D7 可扩至 4，但按优先级让位；F3 占 DEV-SI，D5 执行时须让出）。
- 实际宽度 = min(结构机会, 主线程注意力, 失效隔离, 资源护栏) = **3**（安全背景 N=3；若 `avail ≥8192MB` 且注意力允许，可临时到 4，不得常态 >4）。
- W3 的 [P] 组最大含 5 点（P-W3-5），但实际并发仍按 3 收窄；DEV-SI 同一时刻只允许一个测量点。

## 六、调度设计（共享装置 / 共享写面 / 令牌）

### 6.1 写面令牌表（执行期单写者）

| 令牌 | 覆盖文件 | 持有顺序（固定） | 备注 |
|---|---|---|---|
| `T-contract-event` | `contracts/architecture_contract@1.json`、`test_a1_model.py`、`event_envelope.schema.json`（public） | E1 → A6 | s0601 逐文件 |
| `T-contract-subtree` | public subtree / `routes/agents` 契约 | D7 | s0601 |
| `T-contract-limits` | public `subagent_limits`（若改） | B5 | s0601 |
| `T-capacity` | `u0_capacity_params.py` | C4a | 唯一不占 R15 的参数部分 |
| `T-http` | `session/http_api.py` | A1 → C4b → A6 | G05 入口护栏必须保留 |
| `T-event` | `session/event_port.py` | A1 → A2 → A6 |  |
| `T-router` | `session/router.py` | A1 → A5 → C2 → C1 |  |
| `T-exec` | `session/execution.py` | A2 → B1 → B3 → B9 → E2 → B8 | 关键长链 |
| `T-config` | `session/config.py` | B1 | 与 T-exec 同点持有 |
| `T-toolintent` | `session/tool_intent.py` | B8 |  |
| `T-contract-readmodel` | `contracts/readmodel_contract@0.md` | C2 | 模块内契约 |
| `T-contract-additive` | public `event_envelope`（`run_start_seq` additive） | C3 | 与 `T-contract-event` 同文件族；E1→A6→C3 |
| `T-batch` | `u0_subagent_batch.py` | B6 |  |
| `T-modelrunner` | `session/model_runner.py` | E2 |  |
| `T-builtin` | `session/builtin_tools.py` | B2 → B4 → B5 → B6 → B7 |  |
| `T-synth` | `u0_task_subagent_synthesizer.py`、`u0_capability_ledger.py` | B7 |  |
| `T-aep` | `aep/**` | B3 |  |
| `T-govern` | Geass/Homura/GN-004 配置 | B2 | 设计期只读 |
| `T-bridge` | `u0_http_bridge.py` | A2 → A3 → C3 → A4 → C5 | C3 先于 A4，避免逆序持锁 |
| `T-adapter` | `u0_kernel_adapter.py` | A2 → C1 |  |
| `T-cherry-main` | `EurekaAgentService.ts` | **D5 → D1 → D2 → D3 → D4** → C5 | P0 D5 前置；D1–D4 不得挡 D5 |
| `T-cherry-ocm` | `OpenCodeKernelManager.ts` | D1 |  |
| `T-render-sub` | `subagentState.ts` | D6 |  |
| `T-render-sentinel` | `turnConvergenceSentinel.ts` | D8 |  |
| `T-render-hooks` | `useChildSessions.ts`、`api/agent.ts`、`routes/agents/index.ts` | D7 |  |

**令牌规则**：
1. 一文件一写者；持有者在 `tasks.md §四` 台账登记 `token + 起止`，闭合即释放。
2. 获取顺序固定：`T-contract-* → T-contract-readmodel → T-contract-additive → T-capacity → T-http → T-event → T-router → T-exec → T-config → T-modelrunner → T-toolintent → T-builtin → T-batch → T-synth → T-aep → T-govern → T-bridge → T-adapter → T-cherry-main → T-cherry-ocm → T-render-*`；禁止逆序持锁。
3. **A/B 并行澄清**：`G08/G17`（`T-builtin`）与 A 组（`T-http/T-event/T-router`）文件级隔离，可在 A 组不占 `T-exec` 时并行；**`G02`（B1）因硬截断点在 `execution.py`，与 A2 同 `T-exec`，必须串行**——这修正了「G02 只在 config.py」的表面假设（`gaps.json` G02 code 明确含 `execution.py:41-43,746-772`）。**`G05` 拆 C4a/C4b**：C4a（参数）不占 R15；C4b（`http_api` 入口护栏）属 R15 E9，与 A1 同 `T-http` 串行，A1 后必须保留。
4. `W4-07/W4-06` 与 A 组不得同时改 cherry：`D5` 独占 `T-cherry-main`，`A3` 只写桥；`W4-06` 只写 renderer（`T-render-sub`）。冲突仅发生在 `D5` 与 `C5`（同 EAS）。**`DEV-SI` 互斥**：D1/D2/D3/D5/D6/F1/F2/F3/F4 不得同时占用同一 self-iteration 栈；**D5 是 P0，T-cherry-main 首位**，D1–D4 不得以其 P2 顺序把 D5 挡后。
5. 契约令牌与代码令牌正交：先拿契约令牌完成 s0601，再拿代码令牌改实现。
6. **令牌总数 25**（原 20 + T-config/T-toolintent/T-contract-readmodel/T-batch/T-contract-additive）；固定序为线性全序，无环；C3 在 A4 前获取 T-bridge；C3 的 public additive 与 E1/A6 同 `event_envelope`，按 E1→A6→C3 串行。

### 6.2 装置调度

| 共享面 / 装置 | 调度设计 |
|---|---|
| 共享核 / 桥 | **不重启**；测试用隔离核 + 专用桥（报告波 1 的 4098/23337/8773/8774 模式）；offset 领用 |
| self-iteration 单栈（`DEV-SI`） | **D1/D2/D3/D5/D6/F1–F4 互斥**（名单同 §5.1）；测量 F1→F2→F3→F4 串行；D1–D3/D5/D6 的 live 腿占 SI 时测量让出；每案 ≤120s、整轮 ≤5min；跑前 `avail ≥6144MB`；finally 清理自身 PID 树 |
| renderer-browser | 4 片 p2–p5 按 2048MB 永久例外（人类 2026-11-16）；仍 `avail ≥6144MB` |
| 只读桥探针（`RO-BR`） | F5 与 C3 测试错峰；不写产品、不按名杀进程 |
| 契约变更 | 逐文件 s0601；同一文件不并批；Geass 单写 |

## 七、委派结构与深度

**中层准入三问（每分支带证据）**：

| 分支 | ① 闭包证据 | ② 接口证据 | ③ 净收益 | 结论 |
|---|---|---|---|---|
| **G1 事件/文本交付** | FC1 + FC5 各有独立判据；A1–A6/E1/E2 逐点可判 | 事件 envelope / terminal 契约、bridge 映射、D5 联验全部入接口表 | 持有 s0601/V2 门（V1 已裁）与 G20 跨 A3/D5 的联合验收，省父层反复对齐 > 开销 | **建层** |
| **G2 能力与策略** | FC2 独立判据；B1–B9 逐点 | 安全阀基线、治理三族配置、`T-exec/T-builtin` 两车道入表 | 两条文件车道共享「安全阀 + 治理」基线；无中层则两叶各自解释风险 | **建层** |
| **G3 读面与消费** | FC3 + FC4 独立判据；C1–C3/C4a/C4b/C5/D1–D8 | canonical `state/runId`、readmodel 契约、directed busy 接口入表 | 桥/核读面与 cherry 消费共享同一 directed-state 合同；D6/D8 依赖 C1/A2 | **建层** |
| **G4 人类轴心验收** | FC6 独立判据；F1–F5 | 验收矩阵、四值判据、D_total 口径入表 | 唯一 `DEV-SI` 装置窗口 + 共享基线；不建层会出现多叶抢同一栈 | **建层** |

**深度自定**：叶内不再预建下级中层。理由（防空壳）：G1 的 A 链全在同一组文件串行，已由 L1-2 单叶持有；G2 两条车道各自文件族独立，叶内不再分；G3 两车道已是最小语义单元；G4 的测量点由 `DEV-SI` 串行，再分层只增加转发。若 G08 能力面按命令类型出现 ≥2 个独立闭包，B2 叶可按 §4.17 再拆并登记。

**角色转换留痕**：本中层为规划锻造中层；执行期是否由同一会话承担，由主线程决定（不自行宣称闭合）。

## 八、逐点委派就绪 brief

| 点 | 边界（只写） | 接口（引用/被引） | 判据 | 禁区 |
|---|---|---|---|---|
| A1 | `session/http_api.py`、`event_port.py`、`router.py` 的 SSE 循环 | R15 E9/E10；A2/A5/C3 依赖 | FC1/A1 判据 | 不改终态写路；不加大 sleep 兜底 |
| A2 | 终态写路 + `/state` 出口 | A1 投递；**V1=A 已裁**；s0601（若动 public）；D6 消费 | FC1/A2 | 不改 UI；不重启共享桥；不自造第二条终态 |
| A3 | `u0_http_bridge.py` 映射区段 | A2 顺序；D5 联验 | FC1/A3 + FC6 | 不改主进程；不私发未约定事件名 |
| A4 | bridge delta 分类 | E2/A3 | FC1/A4 | 不在 G06 未开前改 |
| A5 | `router.py` 全局订阅 | A1 | FC1/A5 | 不动单会话路径 |
| A6 | 错误码 + 流内错误帧 | A2；s0601 | FC1/A6 | 不把错误塞进 200 流 |
| B1 | config + execution 硬截断 | 安全阀；A2 顺序 | FC2/B1 | 不写「轮次上限」表述 |
| B2 | `builtin_tools.py` shell 区段 + OS ACL/只读挂载 + 治理配置（仅审计） | B1；**V3 已裁** | FC2/B2 | 不设审批门；不靠命令解析保护 public；`public/` 只读由 OS 层保证 |
| B3 | execution 终态 + aep lease | B1；R15 E12 | FC2/B3 | 不在最后事实前 release |
| B4 | `_safe_interrupt` | B2/B3 | FC2/B4 | 不改 task 语义 |
| B5 | 深度常量/契约 | B4；s0601（若 public） | FC2/B5 | 不把 public 默认 0 当核默认 |
| B6 | task 默认异步 + 同步兼容开关 | B5；**V4=B 已裁** | FC2/B6 | 默认臂不阻塞父 worker；开关臂保持现状；留迁移/回滚 |
| B7 | 身份判据 + 账本 | B6 | FC2/B7 | 不直接删兼容正则 |
| B8 | tool_intent | E2；**V5 已裁=A（默认给工具）** | FC2/B8 | 不自行扩词表当裁决；按「默认可见工具」落地 |
| B9 | `_sessions` 淘汰 | B3 | FC2/B9 | 不淘汰活跃 run |
| C1 | adapter/router busy | C2 | FC3/C1 | 不改状态语义 |
| C2 | router catch_up + readmodel | A1 | FC3/C2 | 不先接读路径再修 catch_up |
| C3 | bridge run_start_seq | A2 | FC3/C3 | 不预读 `/state` |
| C4a | capacity params（容量哲学 §spec 十三-10） | 无 | FC3/C4a | 不就地写常量；不改 http_api；不低墙阻断正常并行 |
| C4b | SSE 入口护栏 | C4a/A1 | FC3/C4b | 不破坏 A1 复用/游标；不加大 sleep |
| C5 | bridge 缓存 + main fresh | A4/D5 | FC3/C5 | 不砍 500ms 缓存 |
| D1 | EAS/OCM 端点解析 | R15 E2/E3/E11 | FC4/D1 | 不保留 4096 静默回落 |
| D2 | EAS 热扫 | D1 | FC4/D2 | 不新增固定节拍 |
| D3 | EAS 看门狗 | D2 | FC4/D3 | 不丢失败关闭 |
| D4 | EAS 1200ms 语义 | D3 | FC4/D4 | 不单独调小值 |
| D5 | EAS TYPE_MAPPERS + idle GetHistory | A3；D4 | FC1/FC4 | 不重复渲染 |
| D6 | subagentState + 生产接线 | A2/A3 | FC4/D6 | 不越 R15 Q-1 写面 |
| D7 | BFS + subtree 契约 | s0601 | FC4/D7 | 不改 DB 索引写面 |
| D8 | 哨兵 | C1 | FC4/D8 | 不用全表 busy |
| E1 | 契约 + 测试 | V2/s0601 | FC5/E1 | 不直接编辑 public |
| E2 | model_runner/execution delta | E1 | FC5/E2 | 不绕过契约私发 delta |
| F1 | 测量脚本/证据 | A3/D5 | FC6/F1 | 不把 BLOCKED 写 0 |
| F2 | 分段计时 | A1/A2 | FC6/F2 | 不用 B9 冒充 D_total |
| F3 | 对照测量 | 无 | FC6/F3 | 不判缺陷 |
| F4 | 基线 | P0+C4a+C4b+D5；V6 知悉 | FC6/F4 | 不跨窗比较 |
| F5 | 只读探针 | R15 冻结 | FC6/F5 | 无 profile 不报红 |

**证据落点（双落点）**：

| 点组 | 主落点 | 第二落点 | 台账行 |
|---|---|---|---|
| A1–A6 | `test_reports/f702/a/**` | `note.md` | `tasks.md §四` |
| B1–B9 | `test_reports/f702/b/**` | `note.md` | 同上 |
| C1–C3 / C4a / C4b / C5 | `test_reports/f702/c/**` | `note.md` | 同上 |
| D1–D8 | `test_reports/f702/d/**` | `note.md` | 同上 |
| E1–E2 | `test_reports/f702/e/**` | `note.md` | 同上 |
| F1–F5 | `test_reports/f702/f/**` | `note.md` | 同上 |

## 九、接口表（跨界边）

| 相邻单元 | 我产出 | 我依赖 | 共享面 |
|---|---|---|---|
| R15 | canonical `session.status` / terminal | W1 写面冻结 | `session/**`、bridge、cherry mirror |
| F701-a | 适配消费 | 终止/桥/集群树语义闭合 | 同上 + 模块12 |
| `public/schema` | s0601 契约 | 事件/终端/子树契约 | 契约文件 |
| cherry 主进程 | 映射/寻址/增量 | canonical 事件 | `EurekaAgentService.ts`、`OpenCodeKernelManager.ts` |
| cherry 渲染层 | terminal/busy/BFS | canonical 状态 | `subagentState.ts`、`turnConvergenceSentinel.ts`、`useChildSessions.ts` |
| 模块0 | 桥/容量/身份 | 核事件 | `u0_*.py` |
| F40 | 全部机测证据 | 唯一入口 | 装置 |

## 十、失败回退锚点

| 点 | 回退锚点 |
|---|---|
| A1 | 保留 50ms 轮询开关；A2 不启动 |
| A2 | 事故临时保留旧读路并标 compat（需人类确认）；不自造第二终态 |
| A3/D5 | 旧 mapper + `session.idle` 后 GetHistory 兜底 |
| A4/E2 | delta_sink 默认 None |
| B1 | 恢复原默认上限 |
| B2 | 事故暂停 shell（需人类确认）；public/ 只读仍由 OS 层保证 |
| B3 | 仅保留 R15 E12 过期回收 |
| B6 | 默认臂异常时切同步开关 |
| C1/D8 | 回退全表 busy（记录成本） |
| C2 | 回退账本读路径 |
| C4a/C4b | 放宽预算/移除入口护栏（记录） |
| D1 | 回退旧 resolve（仅紧急） |
| D6 | 保留 legacy 分支 |
| E1/E2 | 契约版本回滚 + delta_sink 关 |
| F4 | 回退 v0 方向性基线 |
| **单元级** | 门未过 → 停规划态；任一支线污染共享面 → 停手、保留 partial、按 §4.15 协同 |

## 十一、树级自检（A-E + F）

- **A 结构完整**：A1 双向覆盖（FC1–FC8 + G2(FC9) ↔ 36 点）✓；A2 六列无待定 ✓；A3 每条边有文件/装置依据 ✓。
- **B 并行合理性**：B1 每个 [P] 组逐对复算（见 `tasks.md §三`）✓；B2 串行边均回答「并行坏在哪」✓；B3 前置真需（A1→A2 证据门、B1→B2 风险门）✓；B4 独立集取最大并列出拒绝项 ✓。
- **C 调度**：C1 每共享面有令牌/串行 ✓；C2 验证批次合并（VB-1..12）✓。
- **D 可复算**：D1 矩阵→冲突图→MIS→调度重算一致 ✓；D2 假设清单分离已验证/推断 ✓。
- **E 风险**：E1 逐点回退 ✓；E2 重开条件在案 ✓。
- **F 树级**：F1 四层准入证据在案 ✓；F2 接口表完整 ✓；F3 叶 = 单点工作包（G1-2 为同文件串行链，显式声明）✓；F4 无空壳层 ✓；F5 每层净收益说明 ✓；F6 跨簇共享面有令牌/装置调度 ✓。

> **通过标准**：A–F 全过 + 无未归因项 → 可提交 GN-004（由主线程）。

## 十二、假设清单（推断项不得用于合并 / 拆分）

**已验证（事实 + 证据）**：
1. 29 条缺口与 P0/P1/P2 分布（`final/gaps.json` + `REPORT.md §3`）。
2. G20 根因：`DELTA_EVENT_TYPES` 只认旧核名、`TYPE_MAPPERS` 只映射 `session.next.text.*`（报告 §3.6 + S2 `binding_fix.md`）。
3. G02 硬截断点在 `execution.py:746-772`（gaps.json G02 code），故与 A2 同 `T-exec`。
4. G03 终态 6 字段 vs V2 14 字段、桥 `/state` 4/4=503、566–628ms（报告 §3.2）。
5. R15 未闭合（W1 未冻结、A-2/A-3 FAIL）（R15 `tasks.md`）。
6. F701-a 已由 Homura 固定（`.eureka/.anchors/specs/F701-a/FIXED.json`，17/17 sha）；**W1 已启动/在推；整体未闭合**。
7. `current-note` 的 `status_20261119` 已为 **29**（`status_20261118` 的 28 为历史）；G2 只**核实并保持 29**，不再做旧值到新值的同步。
8. G13 渲染哨兵在 `turnConvergenceSentinel.ts:71-79`（gaps.json W4-03/G13）。
9. G05 code 含 `session/http_api.py:749-798`（gaps.json G05 code），故 C4b 属 R15 E9 写面；报告 §8「唯一不重叠」仅对 C4a 成立。
10. `DEV-SI` 单栈互斥：D1/D2/D3/D5/D6/F1/F2/F3/F4 不得同时占用（实证：wave5b 单实例 self-iteration；D1–D3 的 live 腿亦占 SI）。

**推断（不得用于合并 / 拆分；需执行期验证）**：
1. G01 根因三选一（游标/订阅时序/写帧）未定（报告 §7.3）。
2. G06 端到端收益等于 `ttft` 上界（报告标「端到端未测」）。
3. G08 完整开放 shell 的 **OS 层 public 只读实现**（ACL/只读挂载/受限令牌）待落地；审批门/沙箱已由 V3 明确不做。
4. W4-10 实际并行量级无 profile（报告 UNDECIDABLE）。
5. D6 生产接线点具体位置（`ingestKernelEvent` 应由谁调用）未定；只允许 R15 Q-1 已列文件。
6. F5 桥内排队测量能否在不改产品的前提下取得 loop lag（可能只能 `UNDECIDABLE`）。
7. Baseline v1 的 4 核心格具体选取（V6 默认 + 人类知悉；可改）。

## 十三、重开条件

| 触发 | 动作 |
|---|---|
| F701-a / R15 提前/延后冻结 | 重排 W1–W3；门未过不改拓扑，只更新门状态 |
| G01 根因分支确定 | 重评 A1 修形与 A2 证据门；必要时拆 A1 |
| V1=A 实现受阻（TX4 不可用） | 回退方案②（U0 降级投影）须人类重裁；重评 A2 契约与 F2/H4 分段 |
| V2 s0601 被拒/改形 | 重评 E1/E2/A4/D5 |
| G08 能力面出现 ≥2 独立闭包 | B2 叶再拆（§4.17），登记 task_id |
| 共享面冲突 / 资源不足 | 按 §4.15 协同；不得私了或删点 |
| 29 条口径变更（新缺口/合并） | 更新 FOLLOWUP + 矩阵 + FC7；追加批不覆写 |

## 十四、变更区（append-only）

> v1（`2026-11-19`）：初版。35 点；A/B/C/D/E/F 六面；结构 MIS 11、首批 3、实际宽度 3；令牌 20 项；四分支委派树。
> v1.1（`2026-11-19`）：只读拓扑复算后修正——G05 拆 C4a/C4b（`http_api` 属 R15 E9）；36 点；结构 MIS 11→9（DEV-SI 互斥）；T-bridge 序 A2→A3→C3→A4→C5；令牌补 4 项（24）；F4 依赖补 D5；拒绝表补理由。
> v1.2（`2026-11-19`）：GN-004 CAUTION 10 条修正——T-bridge/event-http 链统一含 C4b；MIS 全局重算 **12**（含 C4b；B4 与 B2 同文件不可同集）；消除 C 族连写幻影；令牌 24→25（C3 additive）；F701-a 事实改固定/W1 在推；current-note 已 29；补 G2 节点；T-cherry-main 改 **D5→D1..D4**；DEV-SI 名单补 D1–D3。
> v1.3（`2026-11-19`）：GN-004 v1.2 增量复审 O1–O6 清零——O1 令牌 25；O2 §4.2 DEV-SI 补 D1–D3/D5/D6 并注明 MIS 入口；O3 C4a 装置统一 ISO-KB；O4 G2 依赖改 FC1–FC8(+G2)；O5 点级三值/批次动作分离；O6 W2 序改 A1→A2→C4b→A3→A5→A6。
> v1.4（`2026-11-19`）：人类 [V] 裁决——V1=A（interrupt→TX4 14 字段；A2 不等 V1）；V3=完整开放 shell + public/ OS 只读（无审批门/沙箱）；V4=B（默认异步 + 同步开关）；同步 A2/B2/B6 点与 brief；V2 仍待裁。
> v2.0（`2026-11-24`）：三轴增强（轴1 覆盖扩展 / 轴2 迭代阶段化 / 轴3 并行最大化）——新增 §十六：子支线分层 DAG（0/1/2/3/4/9）+ [P] 8→9（+P-EF-1）+ Ready-Frontier RF-pre 7 + 宽度/曲线 + 关键路径 + 12月五条件 + F34 爆炸判据 + device-window 重核 + 迭代阶段装置占用。**核心 36 点 / MIS 12 / 实际宽度 3 / 令牌 25 不变**（`已证实`）；扩展结构机会 12→≈17（`推断`）。详见 `note.md §二.5`。
> v2.1（`2026-11-24`）：折入人类 7 条裁决——§三 C4a 判据改容量哲学（§spec 十三-10，四优先级：有效利用/不机械约束 LLM·人类/优雅回收/优雅墙）；§16.1 L3 DAG 增 3-08 F39 / 3-09 F29（V8 纳入），m13 移除 V1；§16.2 P-W1 + §16.3 RF-pre/严谨边界改「C4a 门前=V9 已裁」；§16.7「12月可达性/最近可达」改「内部时间线估计（V12 取消，不作人类日期承诺）」。**核心 36（含 D7/D8）/ MIS 12 / 宽度 3 / 令牌 25 / 29-29 不变**；三口径 52/21/26→**54/23/28**。（`已证实` 裁决语义 / `推断` 计数）
## 十五、交接（三段，强制）

- **(1) 工程过程**：报告/缺口/指标/人类轴心/同窗对账/模板/F701-a/R15/current-note → 五问 → 35 点矩阵（后修正为 36 点）→ 只读叶复算（G05 拆 C4a/C4b）→ 冲突图 → MIS（结构 12/首批 3）→ 令牌与装置调度 → 四分支委派树 → 树级 A–F 自检。
- **(2) 交接状态**：规划拓扑 `未闭合`（待 V2/V5、Homura、GN-004 再观察）；执行门未过；36 点点级三值=`未闭合`（动作态 `未开始`）。
- **(3) 最终结果**：本文件 + `tasks.md`/`checklist.md`/`spec.md`/`note.md`/`FOLLOWUP.md`；未闭合项见 `note.md §二`；接续入口 = `tasks.md §一` 波次表。

## 十六、v2.0 增强拓扑（轴1 覆盖扩展 + 轴3 并行最大化）

> **定位**：v2.0 在 v1.4 内核（36 点 / MIS 12 / 令牌 25 / 宽度 3）**不变**的前提下，把「等门空转」的槽位用预置/残余/F3/（条件 C4a）填满，并把覆盖扩到「到座签+装修前」。三值：核心 36 点与 MIS 12 引 v1.4（`已证实`）；子支线/预置/扩展独立集 17 为 `推断`，须 GN-004 复算与执行期坐实。逐点细节见 `f702_enhance_20261119/03_topology.md`（提案叶只读产物）。

### 16.1 子支线分层 DAG（0 门 / 1 预置 / 2 核心 / 3 后置 / 4 发行 / 9 隔壁）

```mermaid
flowchart TD
  subgraph L0["0 门层 (链头)"]
    R15["0-01 R15"]
    F701a["0-02 F701-a (program-level closed)"]
  end
  subgraph L1["1 预置层 (不等门)"]
    PKG["1-01 PKG x8"]
    FIX["1-02 F-FIX"]
    RED["1-03 F-RED"]
    PRE["1-04 F-PRE"]
    HGATE["1-05 H-GATE"]
  end
  subgraph L2["2 核心层 (门后 / 36 点不变)"]
    E1["2-01 E1"]
    ACH["2-02 A-ch"]
    BCH["2-03 B-ch"]
    CCH["2-04 C-ch"]
    DCH["2-05 D-ch"]
    E2["2-06 E2"]
    FCH["2-07 F"]
  end
  subgraph L3["3 后置层 (V1残差纳入)"]
    F24["3-01 F24(+β)"]
    F37["3-03 F37"]
    F3A["3-05 F3-A"]
    F31["3-06 F31"]
    F39["3-08 F39 (V8)"]
    F29["3-09 F29 (V8)"]
  end
  subgraph L4["4 发行层"]
    INT["4-01 INT"]
    SEAL["4-02 SEAL"]
    SEAT["4-03 座签(2天)"]
  end
  R15 --> E1
  R15 --> ACH
  E1 --> E2
  ACH --> BCH
  ACH --> DCH
  ACH --> FCH
  BCH --> FCH
  DCH --> FCH
  E2 --> FCH
  PKG --> INT
  FCH --> INT
  F24 --> INT
  F37 --> INT
  F3A --> INT
  F31 --> INT
  F39 --> INT
  F29 --> INT
  INT --> SEAL --> SEAT
  FIX --> RED
```

> 2 层内部依赖保持 v1.4 §一（`A1→A2→C4b→A3→A5→A6`；`E1→E2`；`B1→B2`；`B3/B4→B5→B6`；`A3→D5→D1..D4`；`C2→C1→D8`；`A3+D5→F1`）。`0-02 F701-a` 按 current-note A1 **program-level 已闭合（仅形式校验）**，故**执行门 = R15 收口（+ F701-a program-level 形式校验）**（`已证实`；m5 措辞统一）。

### 16.2 [P] 组判定（写面族两两不相交；核心 8 不变 + 新增 P-EF-1 = 9）

**写面族**：`bridge`=`u0_http_bridge.py`；`adapter`=`u0_kernel_adapter.py`；`cherry-main`=`EurekaAgentService.ts`/`OpenCodeKernelManager.ts`；`cherry-renderer`=`subagentState.ts`/`turnConvergenceSentinel.ts`/`useChildSessions.ts`/`api/agent.ts`/routes；`public-schema`=`public/schema/**`+`contracts/**`；`session`=`session/*.py`；`module0-extras`；`module12`；`aep`；`governance`；装置 `DEV-SI`/`RB`/`ISO-KB`/`RO-BR`/`STATIC`/`DEV-CLEAN`（新）。

| 组 | 成员 | 写面互斥复算 | 装置 | 增强变化 |
|---|---|---|---|---|
| P-W1 | E1 / C4a / F3 | public-schema ≠ `u0_capacity_params.py` ≠ 无产品 | STATIC/ISO-KB/DEV-SI | **E1 的 V2 已批（v2.2）**，待 s0601；门前子集 `{C4a,F3}`（**C4a 门前 = V9 已裁：保留+门前提早跑**） |
| P-W3-1 | B1 / C3 / D5 | session ≠ bridge+public ≠ cherry-main | ISO-KB×2/DEV-SI | 不变（D5 P0 首位） |
| P-W3-2 | B2 / B3 / D1 | builtin+governance ≠ execution+aep ≠ cherry-main | ISO-KB×2/DEV-SI | 不变 |
| P-W3-3 | B4 / B9 / D2 | builtin ≠ execution ≠ cherry-main | ISO-KB×2/DEV-SI | 不变 |
| P-W3-4 | B5 / C2 / D3 / E2 | builtin+public ≠ router ≠ cherry-main ≠ model_runner+execution | ISO-KB×4 | 不变 |
| P-W3-5 | B6 / A4 / C1 / D4 / B8 | builtin ≠ bridge ≠ adapter+router ≠ cherry-main ≠ execution+tool_intent | ISO-KB×5 | 5 点结构合法，实际并发 ≤3 |
| P-W3-6 | B7 / D6 / D8 / C5 | synth+builtin ≠ renderer-sub ≠ renderer-sentinel ≠ bridge+cherry-main | ISO-KB/RB/RB | RB ≤2 占满 |
| P-W4 | D7 / F5 | renderer-hooks ≠ 无产品 | RB/RO-BR | 不变 |
| **P-EF-1（新）** | 1-01 / 1-02 / 1-03 / 1-04 / 1-05 | build ≠ harness+fixtures ≠ red ≠ findings ≠ docs，**门前均不触产品族**（**M4：1-01 门前仅非产品子点 {1-01a/1-01c/1-01e + 骨架}；1-01b launcher / 1-01d renderer onboarding 门后**），与核心 12 亦不相交 | STATIC | 1-03 run 腿依赖 1-02 |

### 16.3 Ready-Frontier（门前后台第一批可启动集）

| 集合 | 成员 | 性质 | 三值 |
|---|---|---|---|
| **RF-pre**（门前/不等门） | 1-01(骨架：**1-01a/1-01c/1-01e**)·1-02·1-03(authoring)·1-04·1-05 + C4a + F3 | 预置 5（无产品写面；**1-01b/1-01d 门后**）+ 唯一产品点 C4a + 测量 F3 | 预置/F3 `已证实` 可门前；**C4a 门前提早跑 = V9 已裁（2026-11-24，显式任务，只改单文件不碰 R15 写面）**；M4 限定 1-01 门前子点 |
| **RF-post**（门后首批，v1.4 R-MIS） | E1 · C4a · F3（+D7 按优先级） | v1.4 §5.2 | `已证实` |

> **严谨边界（v2.2 更新）**：F702 执行门 = R15 收口（+ F701-a program-level 形式校验），原文「门未过不执行产品改动」。**V9 已裁（2026-11-24）：C4a 保留 + 门前提早跑**——C4a 是显式任务、非隐藏，只改 `u0_capacity_params.py` 单文件、不碰 R15 写面；C4b（入口护栏）仍属 R15 E9 写面、门后随 A1 串行。C4a 判据按容量哲学（§spec 十三-10）。**M4 PKG 门前范围**：1-01 门前可做 = `{1-01a/1-01c/1-01e + 骨架}`（非产品）；`1-01b`（触 `OpenCodeKernelManager.ts`）/`1-01d`（触 renderer onboarding）门后。

### 16.4 宽度与曲线

- 结构机会：核心 **12**（`已证实`，引 §五）；扩展前置含预置 **≈17 = 12+5**（`推断`，须 GN-004 复算）。
- 实际宽度 = min(结构, 主线程注意力 3, 失效隔离 3, 资源≈3) = **3（不变）**；`avail≥8192` 且注意力允许可临时 4，不得常态 >4。
- 宽度→日期曲线（`推断`，引支线池 §6.2）：w=1→12-17/12-21；**w=3（现实际）→12-09~22 / 12-13~24（~90% 收益）**；w=6→≈同 3；w>6→0~负（资源反噬）。**增强不提有效宽度、不缩短关键路径**。

### 16.5 另两条关键调度

- **前置支线并行（不等门，`已证实` 无产品写面）**：1-01 PKG(骨架)/1-02 F-FIX/1-03 F-RED(authoring)/1-04 F-PRE/1-05 H-GATE 可即刻起；不占 DEV-SI/证据通道（F-RED run 腿除外）。
- **投机/跨波预付（仅非产品）**：证据脚本预建、只读测量准备（F3/F1/F2/F4 脚本）、契约草案准备、B2 OS ACL 方案、D1 静态清单、R18 只读归因、F5 采样设计——**落 public/产品码仍须门过 + s0601**。

### 16.6 装置互斥重核（增强后）

| 装置 | 互斥/容量 | 成员 | 增强后重核 |
|---|---|---|---|
| DEV-SI | 互斥（同一时刻一个测量/消费点） | D1/D2/D3/D5/D6 + F1/F2/F3/F4 | 不变；**阶段化拉长 DEV-SI 占用 = 排期风险**（非 MIS 变化，`推断`）；残留若含 F35/3-02 的 SI 腿须排窗 |
| RB | ≤2 | D7/D8 | 3-03 F37 module12 若占 RB 须核 ≤2 |
| ISO-KB | 可共存（offset 隔离） | A/B/C 组主装置 | 预置不占 |
| STATIC | 可共存 | E1/E2/D4/静态腿 | **P-EF-1 全落 STATIC 可全并行** |
| RO-BR | 与 C3 桥测试错峰 | F5 | 不变 |
| **DEV-CLEAN（新，`推断`）** | 独立干净安装机，不与 DEV-SI/RB/ISO-KB 冲突 | 1-01 尾 / 4-02 | 建议独立登记，勿并入 DEV-SI |

### 16.7 关键路径 + 内部时间线估计 + F34 爆炸判据（V12 已取消：日期仅供排期参考，不作人类日期承诺）

- **关键路径骨架**（`推断`，承支线池 §6.4）：`1-05 门(0.5) → 0-01 R15(4.5) → 2-01 E1(1.0) → 2-02 A-ch(1.8) → 2-03 B-ch(1.6) → 2-07 F(1.0) → 1-01 PKG尾(0.5) → 4-01 INT(1.0) → 4-03 座签(3.0)`（活日骨架 ≈16.9）。**bridge + execution 文件族长链仍是瓶颈**（`已证实`）。
- **内部时间线五条件（原「12 月可达性」，V12 已取消——仅供排期参考，不作人类日期承诺）**：① R15 早闭（**现零闭合记录 = 最脆弱单点**）；② 签名证书+干净机尽早启动；③ 夹具/红队/清扫尽早完成；④ 人类门打包 2–3 批；⑤ **F34 级爆炸 ≤1 次**。
- **F34 级爆炸 ≤1 次判据**（按 episode）：(a) 结构级停手重规划（迫使支线停手 + 拓扑/锚点集级重规划，非单点返工）**且** (b) 成本 ≥2 活跃日或 ≥2 轮全量重审。**0 次→12-12~13；1 次→12-21~28；≥2 次→2027-01**。
- **内部时间线估计（三值，`推断`，V12 已取消：仅供排期参考，不作人类日期承诺）**：`12-13`（乐观）/`12-24`（1 爆炸）/`01-19`（R15 未早收敛，最可能）。

### 16.8 交接（v2.0 追加三段）

- **(1) 工程过程**：读 v1.4 topology/tasks + 支线池 + current-note → 三层只读提案（`01_scope`/`02_iteration`/`03_topology`）→ 父层交叉核对整合 → 本 §十六。
- **(2) 交接状态**：`未闭合`（v2.2 草案；核心 MIS/宽度引 v1.4 `已证实`；扩展 17、F34 爆炸判据 `推断`；**V7/V8/V9/V10/V11 已裁、V12 取消；V2=批准、V5=A 已于 v2.2 裁；无待裁项**）。
- **(3) 最终结果**：核心 36/MIS 12/宽度 3/令牌 25 不变；[P] 8→9；RF-pre 7 / RF-post 3；关键路径不变；12 月可达 = 条件性 `推断`。
- **(v2.1 折裁决追加)**：V7/V8/V9/V10/V11 已裁、V12 取消；C4a 门前跑（V9）+ 容量哲学；L3 增 3-08 F39 / 3-09 F29；三口径 54/23/28；D7/D8 保留 36 核心；仅 V2/V5 待裁。核心 36（含 D7/D8）/MIS 12/宽度 3/令牌 25/29-29 不变。
- **(v2.2 折裁决追加，2026-11-24)**：折入人类 4 项裁决（V2=批准 MINOR / V5=A 默认给工具 / F39=A 全量纳入 / F35 accepted residual）+ GN-004 M1–M4/m5。落点：§16.1 m5 执行门措辞统一；§16.2 P-W1（V2 已批）/ P-EF-1（M4）; §16.3 RF-pre（M4 1-01 门前子点）；§八 B8（V5=A）。**核心 36（含 D7/D8）/MIS 12/宽度 3/令牌 25/29-29 不变**；三口径 v2.2 = **54/23/26**（标注 ID 由 v2.1 之 28 修正为 26，M2 复算）；**无待裁项**。详见 `spec §十四 v2.2` / `note §二.7`。


## 十七、（P7 回灌）点 → 面 → 支线 归属指针（append-only，2026-11-24，zhongda v2 = 5 面）

| 面 | 承载（上游层/点） |
|---|---|
| 面-A 门与预置 | 0 层(0-01/0-02) + 1 层(1-01..1-05) + C4a + F3 |
| 面-B 核心执行与事件链 | 2-01 E1 / 2-02 A-ch / 2-03 的 execution 段(B1/B3/B8/B9) / 2-04 C-ch / 2-05 D1–D5 / 2-06 E2 |
| 面-C 能力内建与子代理 | 2-03 的 builtin 段(B2/B4/B5/B6/B7) |
| 面-D 渲染消费与集群树 | 2-05 D6–D8（从原面-B 拆出） |
| 面-E 验收·残差·发行 | 2-07 F(F1–F5) + 3 层残差 + 4 层发行 |
| 主线程（非面） | FC9 / G2（current-note closeout，F702 只交差异输入） |

> zhongda 5 面产出见 `.eureka/specs/F702-kernel-potential-release/zhongda/`（INDEX.md + 5×5 面锚点包 + process/）。**面数=5、文件级写面两两不相交（V2 严格 PASS）**；execution.py 全段归面-B。本节为 append-only 回灌；如与 v2.2 正文 §十三-11（4 面旧表述）不一致，以本节 5 面为准（待人类终审 + Homura 重固时统一）。

## 十八、（P7 回灌·续）面-B 闭合登记（append-only，2026-11-26；人类签收）

- **事件**：人类 2026-11-26「签收。面B收口」→ **面-B = `已闭合`**（面级 = 原子全闭合 + 接口按版本交付）。
- **拓扑事实**：execution 全段面内 T-exec 串行；残差批六叶 `before == 前叶 after` 串行链成立；实际并发峰 3（含 live 回填）；[P] 仅 `{A4,C2}`/`{C3,C1}`。
- **接口 5/5**：`event_envelope` 1.1.0、`sse_error_frame` 1.0.0、canonical terminal 14 字段、readmodel 0.1.1、安全阀基线 `sv-baseline-v1`。
- **质量**：三轮 GN-004 全 CAUTION（HARD 0 / SOFT_BLOCK 0）；写面文件级与面-C/面-D/面-E 两两不相交仍成立。
- **权威进度源**：`zhongda/02-core-delivery/{face-topology §九, face-tasks §八 v3–v25}.md`；G2 由主线程执行。
- **不宣称**：F702 整体闭合；面-D/面-E 未闭合。
