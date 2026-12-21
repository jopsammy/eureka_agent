# R11 输入包（R10.1 十四项 · WP6 串行收口）

> **身份**：R10.1 研究拓扑 **WP6 叶执行者**（general）——串行收口节点。Group lead = 上游 S5 权威代表；本文件只做 WP6 正文，不向下委派。
> **唯一依据**：`.trae/specs/f34-subagent-hang-guard/ledger/R10_1_RESEARCH_PLAN.md`（§5 Q8/Q9/Q10、§9 十四项、§10 A1–A10、§8、§13、§14）。
> **上游输入（已全部读原文，不重做、不改写其结论）**：`wp1/{report,evidence_index}.md`、`wp2/{report,evidence_index}.md`、`wp3/{report,evidence_index}.md`、`wp4/{report,evidence_index}.md`、`wp5/{report,evidence_index,bill_matrix.json}`、`evidence/*.json`。
> **性质**：只读汇总 + 决策包。**未新增测量、未起实例、未执行测试/复算脚本、未改产品 / 核 / `public/` / 根 AGENTS**；只写 `test_reports/f34/r10_1/wp6/**`。
> **日期**：2026-11-10。
> **状态**：WP6 切片 = 已交付；**全局未闭合**（跨支线代表确认未完成；R11 未启动；D3/U5/U6/U8 待裁）。

---

## 0. 使用须知（口径先钉，否则数字会互相打架）

### 0.1 三种 `N` 不可混用

| 符号 | 含义 | 出处 | 用在哪 |
|---|---|---|---|
| **N_node** | 集群树**节点数** | WP1 §2 明确「N = 集群树节点数，与 f27 bench 同口径，**不是** subagent 进程数」 | §3 Amdahl 表 |
| **N_session** | **热会话 / 子代理会话数**（in-process session） | WP4 §1/§3、WP2 C6 | §2 基线表的 N=1/10/50/100；§7 100 subagent |
| **N_instance** | **dev/UI 实例数**（多开） | WP3 §2/§6 | §6 多实例 |

> **本包凡写 `N=10/50/100` 而无限定，一律指 `N_session`**；Amdahl 表显式写 `N_node`。上游 WP1 的 Amdahl 不是 subagent 扩展预测。

### 0.2 标注约定（承上游）

- `[实测]` = 上游证据 JSON / 真实进程可复算；
- `[代码事实]` = 源码/配置可复核；
- `[推断]` = 上游由实测/代码外推，**必须 R11 A/B 验证**；
- `[UNMEASURED]` = 未测；**不得**写成实测或绿/红；
- `[判断]` = 上游归一/分类判断（WP5）。

### 0.3 WP6 的保真纪律

1. 只搬运上游**已成立**的结论/数字；不改写、不升级标注。
2. 上游冲突**显式并列并标「待裁」**，不合并成单一结论（见 §14.4 冲突登记）。
3. 未测项在 §2 基线表一律标 `[UNMEASURED]`，并给 R11 测量方案；不得用 Amdahl/投影值冒充实测。
4. 永久账单完整保留（§9，17 候选 × 九维）；不做清单完整（§12）。

---

## 1. 执行摘要（1 页）

### 1.1 结论（五条）

1. **瓶颈已从「帧送不到」搬到「renderer 主线程提交 + 排队 + 无车道」**。`frame→renderer` p50 已降到 **4.8ms**（P4 KEEP），但 `store→commit` **170.4ms**、`B_render` **231.4ms**、`commit→DOM` **48.4ms**；`store→commit` 占投影面 **47.8%**。`[实测]`（WP1 §1.1 / WP2 §1.1）
2. **300ms 必须一分为二**：
   - **投影（p50）**：全部杠杆叠加后 p50 带 **[229.4, 328.4]ms**；WP2 组合路径 **C1+C2=300–330 / +C3=280–315 / +C4=250–300**。⇒ **p50<300「可能但不保证」**，残余 **0–30ms**（组合路径），乐观下界有 70.6ms 余量、悲观上界仍差 28.4ms。`[推断]`
   - **结构缺陷残余（p95）**：**所有候选下 p95<300 都不成立**——单次 `commit→DOM` 已 48.4ms `[实测]`，p95 排队项不可能归零；最好组合仍 **380–520ms** `[推断]`。⇒ **300ms 应是人感目标 + 双口径验收，不是硬门禁**（推荐，待 D3 裁）。
3. **Worker/offload 不是 300ms 的解法**：N_node=100 时纯计算可搬上界仅 **10.643ms（2.93%，1.030×）**，中档 3.051ms、下界 1.026ms，且未扣 clone/roundtrip；净收益转正门槛约 **N_node≳500–1000**。`[推断]`（WP1 §2）
4. **100 subagent 的唯一可行形态 = 单共享核 in-process session + 薄投影/LOD + hot/warm/cold + 机器级准入 + rAF 合并帧**；**禁 process-per-agent**（100×1.3–2.6GB = 128.1–254.8GB `[推断]`）；**本轮不做核分片**。`0.9GB/subagent` 是**独立 agent 进程脚印**，不是 in-process 会话边际（核 private 971.6MB / 7634 sessions = 0.1273MB 全局平均上限；0.9GB×100 = 核 private 的 **94.9×**）。`[实测/推断]`（WP4 §1/§7）
5. **纯收益优先序**：U17a 公式修正 → U15 观测 → U4 跨会话合拍 → U11 确定性端口 → U9 共享 vite（dev）→ U8 单上游（纯收益部分）→ U1+U2（合价）。**准入/背压/扇出/薄宿主是永久税，必须人类拍板**（WP5 §3/§4）。

### 1.2 推荐架构（详见 §5/§11）

> **推荐 B（均衡）= A（观测+纯收益）+ I2 调度内核（lane + 帧预算 + 跨会话合拍）+ I4 薄投影/LOD + 最小准入（hot 集合 K）**；分阶段 A→B，**不做 C（本轮）**，**Canvas 留 >500**。

**为什么是 B**：
- A 只拿纯收益，**不修结构缺陷**：p50 仍 ~328–353ms、p95 仍可无界（风暴期），100 resident 无路径。
- B 是唯一同时覆盖「p50 投影 + p95 有界 + 100 resident」且账单可控的组合：p50 **250–315ms**、p95 **380–560ms**（WP2 §3.9 `[推断]`）。
- C 的额外项（完整准入 + 背压 ack + 完整扇出 + 薄宿主）对 p50 几乎无增量（WP2：+C5+C6 p50 同上），却引入跨进程 ack 协议、stateful hub、tenant 隔离等**永久税**；应在 B 拿到 U15 数据后逐项拍板。
- 与 WP5 的排序一致：**先观测/口径 → 再调度内核 → 最后准入/扇出**；也符合人类支付边界（§8：队列/准入/多实例薄化可付；Canvas/GPU/1000 暂不）。

### 1.3 三个关键数字（本包最重要的三个）

| # | 数字 | 标注 | 含义 |
|---|---|---|---|
| 1 | **363.4ms / 757.1ms**（p50 / p95） | `[实测]` | R10 single 基线；300ms 缺口 = **63.4ms**（p50），p95 缺口 = 457.1ms |
| 2 | **170.4ms**（store→commit；占投影面 **47.8%**） | `[实测]` | 主战场是 React 提交管线/排队，不是 store、不是纯计算（store 写 0.0ms、纯计算 ≤0.3ms） |
| 3 | **p50 250–300 / p95 380–520ms**（C1+C2+C3+C4 组合） | `[推断]` | 结构修好后的投影带；**p95<300 不成立**，300ms 只能作人感目标 |

### 1.4 三个待人类裁决项（本包最紧要，详见 `decision_gates.md`）

1. **D3 — 300ms 的验收口径**：硬门禁 / 双目标 / 人感软目标？推荐「p50 目标 + p95 有界 + 长任务预算」双口径。
2. **U6 — 准入语义**：产品里「不 hot」到底意味着什么（不可见 / 灰显+终态 / 只显聚合计数）？这是不可逆的产品语义债。
3. **U5/U8 — 跨进程永久税**：是否为「风暴期有界」付一个全新 ack 协议，以及桥是否转 stateful fan-out hub？推荐「先只做 U15 观测 + U8 单上游去重」。

> 另有 2 项**口径澄清**（不属架构裁决，但阻塞数字解释）：4G/实例 = RSS 还是 commit；人类愿付的「核热池」指会话热池还是核进程/连接池（WP5 §4.2）。

---

## 2. 实测基线表（N=1/10/50/100；未测字段显式标 `[UNMEASURED]`）

> **先声明**：R10.1 **没有做 N_session 扫描**。只有 `N_session=1`（single 终止场景）是实测；**N=10/50/100 的 p50/p95、事件率、队列深度、GC、CPU/GPU 利用率全部未测**。不得把 Amdahl（N_node）或场景 tier（multi-session 等）当作 N_session=10/50/100 的基线。

### 2.1 主基线表（N_session）

| N_session | p50 | p95 | 分段（p50） | CPU | GPU | 内存 | 事件率 | 队列深度 | GC |
|---:|---:|---:|---|---|---|---|---|---|---|
| **1**（single tier；2 DOM 节点） | **363.4** `[实测]` | **757.1** `[实测]` | A_main 119.0 / B_render 231.4 / frame→stream 4.8 / stream→store 2.4 / store→commit 170.4 / commit→DOM 48.4（另 D_abort 52.7、click+pre 17.8）`[实测]` | **利用率 `[UNMEASURED]`**；仅有进程累计 CPU 秒（核 9624.7s / 桥 1115.9s / agent 20141.7s·56.4s·3137.8s）`[实测快照]` | `[UNMEASURED]`（无 GPU 数据） | 机器级快照：核 WS 321.9 / priv 971.6；桥 5.4 / 76.5；Cherry 树 367.3 / 1107.3；avail 14020 / total 28357MB `[实测]`（**非 per-N 增量**） | `[UNMEASURED]`（mutation 685/1111 是 DOM 变更，不是事件率） | `[UNMEASURED]`（主进程/渲染段无指标） | `[UNMEASURED]`（无 GC trace） |
| **10** | `[UNMEASURED]` | `[UNMEASURED]` | `[UNMEASURED]` | `[UNMEASURED]` | `[UNMEASURED]` | `[UNMEASURED]`（仅模型：H_hot×20MB `[推断]`） | `[UNMEASURED]`（模型 20–100/s `[推断]`） | `[UNMEASURED]` | `[UNMEASURED]` |
| **50** | `[UNMEASURED]` | `[UNMEASURED]` | `[UNMEASURED]` | `[UNMEASURED]` | `[UNMEASURED]` | `[UNMEASURED]`（H×20MB `[推断]`） | `[UNMEASURED]`（模型 100–500/s `[推断]`） | `[UNMEASURED]` | `[UNMEASURED]` |
| **100** | `[UNMEASURED]` | `[UNMEASURED]` | `[UNMEASURED]` | `[UNMEASURED]` | `[UNMEASURED]` | `[UNMEASURED]`（模型 2000MB hot @20MB `[推断]`） | `[UNMEASURED]`（模型 200–1000/s `[推断]`） | `[UNMEASURED]`（设计 2 帧 `[推断]`） | `[UNMEASURED]` |

**N=1 的加性口径**：逐样本恒等式 `frame→stream + stream→store_pre + store_apply + store→commit + commit→DOM = B_render` 误差 **0.0ms（n=21）** `[实测]`；但**跨样本中位数不可相加**（WP1 §1.1）。

### 2.2 可用替代证据（**场景 tier，不是 N 扫描**）

| tier | n | p50 | p95 | p95−p50 | mutation p50/p95 | DOM p50 | 标注 |
|---|---:|---:|---:|---:|---|---:|---|
| single | 21 | 363.4 | 757.1 | 393.7 | 685 / 1111 | 2 | `[实测]` |
| tool-in-flight | 21 | 361.7 | 783.4 | 421.7 | 757 / 1271 | 2 | `[实测]` |
| multi-session | 20 | 378.6 | 864.1 | 485.5 | 1091.5 / 2192.2 | 0 | `[实测]` |
| long-tail | 22 | 456.6 | 831.5 | 374.9 | 1028.5 / 1647.6 | 4.5 | `[实测]` |
| parent | 24 | 440.0 | 839.4 | 399.4 | 902.5 / 1430.8 | 3.5 | `[实测]` |
| deep | 24 | 472.8 | 816.8 | 344.0 | 959.5 / 1488 | 4 | `[实测]` |
| chain | 21 | 353.2 | 794.4 | 441.2 | 811 / 1301 | 2 | `[实测]` |

> 读法（WP2 §1.2）：single 只有 2 个 DOM 节点却 685–1111 次 mutation ⇒ **同一语义被反复提交**；p95−p50 稳定 **344–486ms** 且与 mutation 同向 ⇒ 尾部是**排队等别人**，不是本职工作量。**这些 tier 不能当 N=10/50/100 的 p50/p95。**

### 2.3 R11 基线测量方案（未测项的补法）

| 字段 | R11 测法 | 判据 / 器械自检 |
|---|---|---|
| N_session=10/50/100 的 p50/p95/分段 | synthetic/replay 100 路会话事件流（不先跑真 live）；或小规模 live 递进（10→50→100，需人类批准 + 资源计划） | 事件计数>0；核/桥 PID 与端口 owner 一致；DOM 锚点命中>0 |
| CPU/GPU | 逐进程 CPU 采样（核/桥/renderer/main）+ GPU 帧时间；按 N 分层 | 采样窗口内进程 CPU 非零且与负载同向 |
| 事件率 | 桥 `/healthz bridgeCounters` + 核 `/event` 计数 + 主进程 pendingCount 采样 | 计数增量>0；与注入速率对账 |
| 队列深度 | 主进程 `pendingCount(sessionId)`（已有方法 `sessionStreamDelivery.ts:220`）+ renderer 每 flush ack | depth 采样可复算；指标不改变行为 |
| GC | Chrome trace `v8.gc` / `disabled-by-default-v8.gc` + `performance.memory` | GC 事件数>0 或明确「窗口内无 GC」 |
| 170ms 内部四段 | `PerformanceObserver('longtask')` + `performance.mark/measure`（render start/commit start/layout-effect/paint）+ React Profiler | `render+reconcile+commitdom+layout ≈ store→commit`（误差 ≤5%） |
| 441ms 忙碌块 | 有/无流式两臂的 longtask + GC trace 对照 | 忙碌块中「流式/GC/布局/其他」占比可复算 |

> 以上全部属 **R11**，需人类授权与 dev 实例；WP6 **未执行**。

---

## 3. 工作成分 + Amdahl（Q1/Q2）

### 3.1 `store→commit 170.4ms` 的成分（实测边界）

| 成分 | 值 | 标注 | 依据 |
|---|---:|---|---|
| store 写入本身 | **0.0ms** | `[实测]` | `store_apply` p50=0.0（max 0.1） |
| 帧到达→事件解析 | 1.5ms | `[实测]` | `stream→store_pre`，与 170ms 无关 |
| 纯派生计算（VM build + layout + 20 份历史 + iso/label） | **≤0.3ms（上界）** | `[推断, 高置信]` | f27 bench 内插：N_node=2 → 0.213ms；N_node=5 → ≤0.532ms |
| 其余（React render / reconcile / commit-DOM / layout-effect / 排队） | **~170ms** | `[实测总量]` / **内部比例 `[UNMEASURED]`** | 只有首个 `useLayoutEffect` 打点；前面整段合成一个数 |

**已证明可减 / 未分类**（WP1 §1.2）：

| 分类 | 数值 | 标注 |
|---|---:|---|
| 已证明可减（P2+P3 实测） | ≤10.6ms（≤6.2%） | `[实测]` |
| 假设可减（L1/L3 杠杆带，未证） | 10–60ms（6%–35%） | `[推断, low–medium]` |
| 剩余未分类（React 管线/排队） | **110–160ms（65%–94%）** | `[UNMEASURED]` |

**关键旁证**（不是推断）：
- P1 共享 store 单订阅：`store→commit −17.2ms`，但 `commit→DOM +158.9ms`，总延迟 **+121.4ms（t=5.02，0/7 wins）** ⇒ 这段对「同步提交次数」极敏感，是 **React 提交机制**，不是数据搬运。`[实测]`
- P2 跳过终态子树重探：**−10.6ms（t=−0.80，不显著）**；P3 结构/状态分段：**−0.2ms（t≈0）** ⇒ 组件级/节点级优化在 single（2 节点）上移不动 170ms。`[实测]`
- 节点数不解释 170ms：`r(store→commit, mutation)` = **−0.76**；七 tier 的 `store→commit` p50 = 165.6–183.8ms、`B_render` 228.3–248.8ms ⇒ **≈固定开销**。`[实测]`

**441ms 忙碌窗口**：慢样本 5/21，`frame→stream` 或 `commit→DOM` 出现 ~400–440ms 独立占用块；慢样本 `store→commit` 反而**更小**（148.1 vs 174.7）。成分（流式/GC/布局/其他会话）**`[UNMEASURED]`**；`[推断, medium]` 最可能是非终态工作，不是终态提交、不是 GC 证据。`dom_to_paint` p50 238ms 受 rAF 节流污染，**不得**用于归因。`[实测/推断]`

### 3.2 Amdahl（**N_node**，不是 N_session）

| N_node | build ms | layout ms | 纯计算上界（20 回合） | 占 363ms | 无限 Worker 上限 | 中档（5 回合） | 下界（1 回合） |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.005 | 0.0001 | 0.106 | **0.03%** | 1.000× | 0.031ms / 0.008% | 0.010ms / 0.003% |
| 10 | 0.051 | 0.0014 | 1.064 | **0.29%** | 1.003× | 0.305 / 0.084% | 0.103 / 0.028% |
| 50 | 0.253 | 0.0071 | 5.321 | **1.46%** | 1.015× | 1.525 / 0.42% | 0.513 / 0.14% |
| **100** | **0.506** | **0.014** | **10.643** | **2.93%** | **1.030×** | **3.051 / 0.84%** | **1.026 / 0.28%** |
| 500 | 2.531 | 0.071 | 53.213 | 14.6% | 1.172× | 15.254 / 4.2% | 5.132 / 1.4% |
| 1000 | 4.713 | 0.165 | 99.132 | 27.3% | 1.375× | 28.441 / 7.8% | 9.590 / 2.6% |
| 2000 | 9.077 | 0.353 | 190.970 | 52.6% | 2.108× | 54.815 / 15.1% | 18.507 / 5.1% |
| 5000 | 23.080 | 1.094 | 485.780 | 99.9% | —（夹具失效） | 139.575 / 38.4% | 47.254 / 13.0% |

> **上界 = 20 回合、每回合重建一个 N 节点全量 VM**（最坏假设）；中档 = 5 回合；下界 = 历史总量≈当前一棵树。N≥500 是「共享同一 363ms 分母」的示意值，大树下 React/DOM/布局同样增长且**不可搬**；N=5000 分母失效。`[推断]`（N=500/2000/5000 锚点为 f27 bench `[实测]`）

### 3.3 可搬 / 不可搬（宁可不做，也别做错）

**可搬（纯计算，输入/输出普通对象）**：VM build、布局、iso 投影、label 求解、回合计划、工时/派生、20 份历史快照重建。
**不可搬（主线程刚性）**：
1. React render / reconcile / commit；
2. DOM mutation / style / layout / paint；
3. `useSyncExternalStore` / `setState` 派发；
4. 流式文本/Markdown 渲染（解析已 1.5ms，无收益）；
5. GC（不可下游化）；
6. 多会话「并行渲染」不成立（共用一个 renderer 主线程）。

**Worker 阈值**：净收益 >0 需 `node-proportional pure compute > clone + roundtrip + 二次提交风险`；乐观 overhead 1–3ms（未测）⇒ 门槛约 **N_node≳500–1000**；N≤100 必然负/近零。且 Worker 结果回来需再 `setState`→再 commit（P1 教训：多一次同步提交 +121ms 级反噬）。`[推断]`（WP1 §2.3/§2.4）

---

## 4. 现状排队图 + 缺口清单（Q3）

### 4.1 三层五跳（含每跳队列/车道/背压实况）

```
跳 0  核 opencode（单 loop）：逐事件 SSE；无 per-session 合批；每 token 一帧
       证据：桥侧 DELTA_EVENT_TYPES = {session.next.text.delta, .reasoning.delta} [代码事实]
  │ ① SSE（HTTP 长连接，全量事件、不按会话过滤）
跳 1  桥 u0_http_bridge.py（多线程 HTTP server + 全局 asyncio loop）
       SSE 客户端 token 池=8；写合并 20ms/≤256KB/4MB 硬上限；
       有界 dropping 队列 256（delta 可丢 / terminal 直通保序）；只读微合流 500ms
       ⇒ 当前唯一「有车道+有背压+有观测」的一跳 [代码事实]
  │ ② 内存分发（主进程内）
跳 2  SessionStreamBus.publish（per-session EventEmitter 同步扇出）
       无 per-session 队列/合批/优先级；listenerCount=0 即丢帧+告警
       SessionStreamDelivery：text-delta 16ms 合帧；maxPendingChunks=2000（满即提前 flush，不下压）；
       terminal 优先 sendTerminal（专用 IPC 通道），但 renderer 侧默认 OFF [代码事实]
  │ ③ IPC：单通道 AgentSessionStream_Chunk（所有会话+所有语义共用）
跳 3  renderer preload → useSessionStream.onChunk（逐 chunk，只按 sessionId 过滤）
  │ ④ 逐 chunk → store dispatch（无跨会话合拍）
跳 4  store（messageThunk）——局部有帧预算：块更新 150ms throttle + rAF 合并（latest-wins）；
       F2 每 5 次节流强制一次可见提交。只覆盖「单个消息块」[代码事实]
  │ ⑤ useSyncExternalStore → React 同步提交
跳 5  React commit（本链路唯一无调度、无预算、无背压的一跳）
       ClusterTreeTrigger 直接订阅 messages + messageBlocks；
       每个 delegatedSessions 变化 ⇒ vm 重建 + layout + 20 份历史快照重算；
       1.5s×N 并发子树活动查询；委派区 60ms 去抖 + 全量 BFS（≤64）[代码事实]
```

### 4.2 缺口清单 S1–S12（WP2 §2，逐条保留）

| # | 缺口 | 一句判据 |
|---|---|---|
| **S1** | 渲染层无优先级 | 跨 IPC 后 terminal/control/turn-boundary/delta 不分，`onChunk` 只按 sessionId 过滤 |
| **S2** | 无跨层统一优先级契约 | 桥 2 类型、主进程只看 `subagent-terminal`、renderer 无 ⇒ 同一事件每层重算且口径不同 |
| **S3** | 无帧内预算 | 块级有 rAF/150ms，但集群树/终态/归档的 `useSyncExternalStore` 同步提交无预算门 |
| **S4** | 事件风暴放大器 | 1 个 `delegatedSessions` 变化 ⇒ 20+1 次 VM 构建 + 1 次 layout |
| **S5** | 轮询放大器 | 1.5s × N 节点并发主进程查询（N=100 ⇒ 每 1.5s 100 次） |
| **S6** | 无背压 | `maxPendingChunks=2000` 只提前 flush；压力后移到 renderer，主进程无 queueDepth 暴露 |
| **S7** | 无跨会话合拍 | 每会话一个 16ms 定时器（`pendingBySession` + `timerBySession`），无全局 flush 节拍 |
| **S8** | 饥饿/不公平 | 单 IPC 通道 + React 单线程；无 per-session 配额/aging；terminal 专用通道实测无收益即为反证 |
| **S9** | 跨实例无公平 | 桥 SSE token 池 8 先到先得，无 per-instance 配额/权重 |
| **S10** | 长任务无切片 | `buildHostClusterTree` / `memoizedLayout` / BFS 全同步不可中断；`commit→DOM 48.4ms` ≈3 帧 |
| **S11** | 终态只有传输级快车道 | 传输级已做且判死（默认 OFF）；渲染级 terminal-only patch 不存在 |
| **S12** | 队列不可观测 | 桥有完整 counters；主进程/renderer 段零队列指标 |

**因果（不是并列清单）**：S2 → S1/S7/S8；S3+S4+S10 → 单次提交窗口变长 → p95−p50 变大；S6 → 压力后移 + S12；S9 → 一实例耗尽桥池 → 他实例 A_main 变长。`[推断]`

---

## 5. 候选架构 A/B/C（保守 / 均衡 / 激进）

> 所有 p50/p95 改善均 `[推断]`，必须 R11 A/B；**区间不可相加**（候选高度重叠）。组合投影来自 WP2 §3.9；单体杠杆来自 `derived_models.projection_300ms` 与 WP2 §3。
> 命名说明：本节 A/B/C 是 **R11 架构候选**；§6 的 MI-A…MI-G 是 WP3 的**多实例机制候选**，两者不是同一层。

### 5.1 候选 A（保守）— 观测 + 纯收益，不动渲染范式

**组成**：U17a 公式修正 + U15 观测 + U4 跨会话合拍 + U11 确定性端口 + U9 共享 vite（dev）+ U8 单上游去重（纯收益部分）。
**不做**：lane、帧预算、薄投影、准入、背压、扇出。

| 项 | 内容 |
|---|---|
| 预期 p50 | **328–353ms** `[推断]`（U4=C3：−10~−35ms；其余不直接改 p50） |
| 预期 p95 | **597–697ms** `[推断]`（C3：−60~−160ms；风暴期无上界） |
| 收益 | 纯收益/低风险；证据可对账；静态结构不变；100 resident **无路径** |
| 永久账单 | 小额：probe 维护+阈值标定（U15）、全局 flush watchdog（U4）、allocator/lease GC（U11）、dev server 版本耦合（U9） |
| 阶段 | **Stage 0**（可立即启动；U15 先行） |
| 阈值/触发 | 不承诺 300ms；验收 = 指标可复算 + 纯收益 A/B 显著（U4/U8 单上游） |
| 结论 | **只能作为 Stage 0，不是 R11 全部**；不修 S1/S3/S10，p95 仍由排队决定 |

### 5.2 候选 B（均衡）— 调度内核 + 薄投影 + 最小准入【推荐】

**组成**：A + **I2 调度内核**（U1 lane + U2 帧预算 + U4 合拍；U3 终态快车道**并入 U2 的空闲额度**，不独立双路径）+ **I4 薄投影/LOD**（U14，DOM≤160）+ **U6 最小形态**（hot 集合 K，先测试/多实例档）。

| 项 | 内容 |
|---|---|
| 预期 p50 | **250–315ms** `[推断]`（C1+C2=300–330；+C3=280–315；+C4 并入 U2 后 250–300） |
| 预期 p95 | **380–560ms** `[推断]`（C1+C2=480–600；+C3=430–560；+C4=380–520） |
| 收益 | 结构性修复（车道/预算/合拍）；100 resident 可行（in-process + 薄投影 + hot/warm/cold）；p95 从「无上界」变为「有界」 |
| 永久账单 | lane 契约跨 4 层单点定义（s0601 MINOR + §4.11）；提交优先级分类表长期维护；薄投影 4 层视图/hydrate 一致性；准入语义债（cold 实时承诺作废） |
| 阶段 | **Stage 0→1→2**（U15 先落地 → lane/预算 → 薄投影+最小准入） |
| 阈值/触发 | U15 指标可用 + lane 契约批准 + `m_session` 实测；验收 p50 ≤300 目标 / p95 ≤600 目标（D3） |
| 结论 | **推荐**：唯一同时覆盖 p50 投影、p95 有界、100 resident 且账单可控的组合 |

### 5.3 候选 C（激进）— B + 完整准入 + 背压 + 完整扇出 + 薄宿主

**组成**：B + U6 完整（实例预算/租约/配额/公平）+ U5 背压 ack + U8 完整扇出（含 resume）+ U13 薄宿主多租户（后期）。

| 项 | 内容 |
|---|---|
| 预期 p50 | **250–300ms** `[推断]`（与 B 基本同带；WP2：+C5+C6 p50 同上） |
| 预期 p95 | 有界（lane/准入上界；不再是 757 无界）`[推断]` |
| 收益 | 多实例公平、风暴期有界、密度终局；**p50 增益边际** |
| 永久账单 | 跨进程 ack 协议 + 降级状态机；桥 stateful hub（慢客户端/断线 resume/顺序）；tenant 隔离/权限/一崩全崩；Electron 强锁定；测试矩阵最大 |
| 阶段 | **Stage 3**（B 稳定后） |
| 阈值/触发 | U15 风暴数据证明 U5 必要 + U8 代表确认 + 人类逐项；否则不启动 |
| 结论 | **本轮不做**；待 B 的 U15 数据 + 人类逐项拍板后再启动 |

### 5.4 三套对比（一句话）

| | A 保守 | **B 均衡（推荐）** | C 激进 |
|---|---|---|---|
| 结构修复 | ❌ | ✅ lane+预算+合拍 | ✅ 全部 |
| p50 投影 | 328–353 | **250–315** | 250–300 |
| p95 | 597–697（风暴无界） | **380–560（有界）** | 有界 |
| 100 resident | ❌ | ✅（薄投影+hot/cold+准入） | ✅ |
| 永久账单 | 小 | 中（契约+分类表+语义债） | 大（协议+hub+tenant） |
| 本轮建议 | Stage 0 | **推荐主体** | 不做 |

---

## 6. 多实例隐问题表 + 候选架构 + 8G/16G 可行性（Q4）

> 本节的 `MI-*` = WP3 候选 A–G 的重命名（避免与 §5 架构候选混淆）。WP3 全部为只读分析，**N 实例 live 未测**。

### 6.1 隐问题 H1–H13（WP3 §3）

| ID | 隐问题 | 关键证据 | 严重度 |
|---|---|---|---|
| **H1** | SSE 客户端硬预算 8（每实例 1 条 GES；N=7/8 无探针余量；第 9 条快速 503，不建核订阅） | `BRIDGE_SSE_CLIENT_MAX=8`；`BoundedSemaphore(8)` | High |
| **H2** | 每实例一条核上游订阅（桥对每条 SSE 客户端 `connect_event_stream()`，非桥内单上游） | `u0_http_bridge.py:4538-4582`、`:4686` | Critical |
| **H3** | 全量事件（核事件不按 session 过滤；`session_id` 只用于治理定向注入） | `u0_http_bridge.py:4517-4523` | Critical |
| **H4** | 单核单 loop（1 个 `opencode serve` + 1 个 Python 桥 + 1 个常驻 asyncio loop）；opencode 明确 local Session drains process-local until clustering | `env_snapshot` 单核 pid 20004；`u0_http_bridge.py:261-283` | Critical |
| **H5** | `~0.9GB/subagent` 口径错误（把独立 agent 宿主进程当核内 session 边际） | **923.2–1456.4MB WS** 进程脚印；核 private 971.6MB/7634 sessions | Medium |
| **H6** | 故障不对称（共享核/桥故障 = 全部实例同时失联；单实例 UI 崩溃只影响自己） | `OFFSET_REGISTRY.md:90-95,48,58-59` 实测事件 | Critical |
| **H7** | 端口漂移（API 动态 +1；核 4096..4115 回退；CDP 可能落保留段/被占） | `STARTUP.md:9-10,14,72,100,243`；`OFFSET_REGISTRY.md:42,88,81` | Medium |
| **H8** | 共享配置/模型绑定不隔离（per-instance key 写可能不生效；共享 DB 绑定影响所有实例） | `OFFSET_REGISTRY.md:50,97` | High |
| **H9** | 治理键互覆（模式审计/状态单文件；锚点单命名空间；后写覆盖先写） | `u0_mode_control.py:66-68`；`.eureka/config/mode_switch.jsonl` 单文件 | High |
| **H10** | 资源门只看 avail（不建 commit/private 预算、不预留核/DB/磁盘、无 per-instance 配额） | `AGENTS.md:455,467,491,510,515`；实测 agent priv 5999.8MB vs avail 14020MB | Critical |
| **H11** | 无公平性（worker 24/SSE 8/HTTP 32 全局共享；无 per-tenant 配额/权重；单 loop） | `u0_capacity_params.py:84,93,97,105,141` | Critical |
| **H12** | SSE 无 replay（桥断流/核重启后不重放；靠重连+历史重拉） | `u0_http_bridge.py:4655-4698`；`GlobalEventStream.ts:47-64` | High |
| **H13** | 共享 DB 单文件 1.2GB / 7634 sessions；`max_children_per_parent=72` | `env_snapshot.kernel_db` 1235.9MB | High |

**耦合**：H2/H3/H4/H11 是同一根因四面——**没有多路复用层，也没有租户调度层**；只加 SSE slot 或只改资源门都不能消除 O(N) 重复与饥饿。`[推断]`

### 6.2 多实例候选 MI-A…MI-G（WP3 §5）

| ID | 机制 | 主要收益 | 分类 |
|---|---|---|---|
| **MI-A** | 桥单上游 + N 路多路复用/扇出（每 sink 有界队列；可选会话过滤） | 核订阅 N→1、解析 N→1、上游网络 N→1；公平性有落点 | **单上游=纯收益（组件级）；扇出=永久税（可控）⇒ 条件收益** |
| **MI-B** | 共享 vite（1 个 dev server 服务 N 个 renderer） | 少 N−1 个 vite 进程；启动快；HMR 一份 | **dev/test 纯收益**；永久税=版本耦合/共享故障 |
| **MI-C** | headless 测试档（无窗口/离屏） | 去窗口/GPU/合成；测试密度上升 | 条件收益（离屏仍占 renderer，不是纯收益） |
| **MI-D** | 确定性端口（allocator + lease + 双绑预检 + 失败 fail-closed） | 消除计划/事实分叉；启动可复现；证据可对账 | **纯收益 + 小额永久税** |
| **MI-E** | 全局准入（预算/租约/配额/公平；lease TTL + 崩溃回收） | avail-only → commit/配额；防共享核 OOM；N 可预测 | **条件收益 + 永久税** |
| **MI-F** | 核分片（多核/多 DB/路由） | CPU/loop 隔离；故障隔离；真并行 | **永久税 ≫ 收益（≤100 不做）**；破坏单核单真相 / clustering 未实现 |
| **MI-G** | 薄宿主多租户（1 main/API/vite 服务 N renderer） | 去 N−1 套 main/API/vite；密度最高 | 条件收益 + 永久税（隔离/安全/一崩全崩）→ 后期 |

**WP3 推荐组合**：P1 = **MI-A + MI-D + MI-E**；P2 = **MI-B + MI-C**（dev/test）；P3 = **MI-G**；**MI-F 本轮不做**。

### 6.3 8G / 16G：两套模型并列（**口径冲突，待裁**）

> **关键冲突**：WP3 用 **WS 下界 + 共享核/桥** 模型；WP4 用 **commit 基座 + 4G/实例 cap** 模型。两者不是同一把尺（实测 Cherry private/WS≈3.0×、核≈3.0×），**结论不能直接互相覆盖**。D4 的「4G = RSS 还是 commit」未钉前，下表并列，**不得择一冒充唯一真相**。

**模型 1：WP3（WS 下界；`M_shared=(321.9+5.4)+N_instance×(367.3+H×m)`）**

| 机型 | 模式 | N_instance | WS 估算 | private 下界 | 判定 |
|---|---|---:|---:|---:|---|
| 8G | full SI（独立核/桥/UI） | 1 | ~2.8–2.9GB（2.6GB 为 2026-10-08 历史值，未复测） | 未测；WS×1.7 粗估 ~4.4–4.9GB（WP4 实测 private/WS≈3.0×） | 可行但紧；4G commit 口径未定 |
| 8G | 浅隔离 H=8,m=20 | 2 | 1381.9MB | 3262.7MB | **可行**（+1 agent ≈4.6GB） |
| 8G | 浅隔离 H=8,m=20 | 3 | 1909.2MB | 4370.0MB | 上限；+agent 易越 8G |
| 8G | 浅隔离 H=8,m=20 | 4 | 2436.5MB | 5477.3MB | **不推荐** |
| 8G | 100 concurrent（单实例） | 1 | 2694.6MB（H=100,m=20） | >4GB 风险高 | **不可行**（违反 4G/实例） |
| 16G | full SI | 2 | ~5.2GB | 粗估 ~8–9GB | 可行 |
| 16G | 浅隔离 H=8,m=20 | 4 | 2436.5MB | 5477.3MB | **可行** |
| 16G | 浅隔离 H=16,m=20 | 4 | 3076.5MB | 5477.3MB | 可行；更紧 |
| 16G | 浅隔离 H=8,m=20 | 6 | 3491.1MB | 7691.9MB | 可行但贴线；SSE 8 内；需限 agent |
| 16G | 100 resident（8–16 hot + cold） | 2 | ~2.4–3.4GB | 未测；需冷热分层 | 目标形态；非 concurrent |
| 16G | 100 concurrent | 1–2 | 5.4GB+ | 未测；>8GB 风险 | **不可行**（WP3 判定；与 WP4 冲突，待裁） |

**模型 2：WP4（commit 基座；`C_need=ΣPI_i+(971.6+76.5)×1.2+1024`；`PI_i=(1107.3+H×20)×1.2`）**

| 机器 | n_ui | H_hot/实例 | m=20MB | m=50MB |
|---|---|---:|---|---|
| 8G | 1 | 32 | **4378 / FITS** | 5530 / TIGHT |
| 8G | 1 | 64 | **5146 / FITS** | 7450 / NO |
| 8G | 1 | 100 | 6010 / TIGHT | 9610 / NO |
| 8G | 2 | 8 | 5323 / TIGHT | 5899 / TIGHT |
| 8G | 2 | 16 | 5707 / TIGHT | 6859 / NO |
| 16G | 2 | 32 | **6475 / FITS** | 8779 / FITS |
| 16G | 2 | 64 | 8011 / FITS | 12619 / TIGHT |
| 16G | 2 | 100 | **9739 / FITS** | 16939 / NO |
| 16G | 3 | 32 | 8572 / FITS | 12028 / FITS |
| 16G | 4 | 32 | 10669 / FITS | 15277 / NO |
| 16G | 4 | 64 | 13741 / TIGHT | 22957 / NO |

**WP4 结论**：8G = 1 UI + 32–64 hot（m≤20MB）；2 UI 仅 8 hot 也 TIGHT，不适合 100-subagent。16G = 2 UI×32–64 hot，或 3–4 个薄实例；100 hot@20MB=9739MB FITS（内存），但 **CPU/事件面未测**。**100 concurrent 在 8G/16G 都不应承诺**（WP3/WP4 一致的部分）；16G 单实例 100 concurrent 的**内存**判定 WP4 与 WP3 冲突（待裁）。

### 6.4 8G/16G 公平性

- 8G：没有余量再起第二个核；公平性只能在**桥/准入层**（每 sink 有界队列、per-tenant 配额、urgent lane）；核 loop 仍共享，「一个租户 100 子代理拖慢所有租户」无法靠分片消除，只能靠准入限并发/事件率。`[推断]`
- 16G：可负担 2 个 full SI，用进程隔离换公平/故障隔离；代价是核/桥/DB 两份，治理单写者与对账要重定义。`[推断]`
- **结论**：8G/16G 的公平性不是「内存够就自然有」，它是**准入 + 队列 + 优先级**的函数；内存只决定能起几个。`[判断]`

---

## 7. 内存公式 + H_hot + OOM 护栏 + 100 subagent 架构（Q5）

### 7.1 0.9GB 纠偏（先钉口径）

- `0.9GB` **不是** in-process 核会话的边际常驻，而是**一个独立 OS 进程（agent runtime）**的量级：实测 3 个 `opencode` 进程 WS **923.2–1456.4MB** / Private **1312.0–2609.2MB**。`[实测]`
- 核 Private **971.6MB** 承载 **7634 sessions** ⇒ 全局平均上限 **0.1273MB/session**；`0.9GB×8=7.37GB` 是核 Private 的 **7.6×**，`0.9GB×100=90GB` 是 **94.9×**。⇒ 「in-process 每会话 0.9GB」量级矛盾成立。`[实测÷推导]`
- 100 个 process-per-agent 需 **128.1–254.8GB** `[推断]` ⇒ **100 目标必须 in-process**。`[推断, INFERRED-STRONG]`

### 7.2 修正公式（WP4 §2.1；commit 基座）

```
C_usable = C_total − OS_FLOOR(2048MB)                     [推断]
C_fixed  = C_kernel + C_bridge   （共享一次计）            [实测]
PI_i     = (C_ui + H_hot,i × m_session) × 1.20            （单实例 4G 上限作用在 PI_i）
C_need   = Σ PI_i + C_fixed × 1.20 + HEADROOM(1024MB)
准入:  H_hot,i ≤ min( 4G/1.20 − C_ui,
                      (0.85·C_usable − HEADROOM − C_fixed·1.20)/(n_ui·1.20) − C_ui ) / m_session
```

实测基座：`C_ui=1107.3`、`C_kernel=971.6`、`C_bridge=76.5`（MB, commit）；固定开销 `(971.6+76.5)×1.2+1024 = 2281.7MB`。WS 版形状相同，但**只用于可用内存判断，不用于 OOM**。`[实测/推断]`

**原式问题**（不得直接沿用）：`N_self×2.6G` 只在 dev 成立（实测 UI commit 1107.3、WS 367.3；2.6G 是 2.35×/7.1×）；`1.0G核/0.06G桥` 是 Private 口径；`per_subagent` 必须是 `m_session`；`+1.0G余量 +20%` 重复计；缺 `W_agent×m_agent`（100 目标必须不用进程模型）。`[实测/推断]`

### 7.3 `m_session`：`[UNMEASURED]` + 区间

- **状态**：`m_session = UNMEASURED`（未创建会话、未起隔离核；不伪造）。`[UNMEASURED]`
- **区间 `[推断]`**：DB 只读载荷统计（已结束会话的冷数据）：有载荷 7063/7634；总量 126.95MB；均值 18.4KB；p50 3.1 / p90 24.2 / p95 65.5 / p99 314.9KB；max 4656.9KB。取 **3–8× 内存膨胀系数** ⇒ **典型热会话 0.071–2.46MB**；**重尾 ≈36.38MB**；规划值 **20MB/热会话**。
- 不确定度：DB 是冷数据、膨胀系数未标定；区间可能偏 2–4×；但即使 4× 上界，仍与 0.9GB 相差 90 倍以上，纠偏结论不受影响。`[推断]`

### 7.4 H_hot 建议（规划值，非实测极限）

| 机器 | 默认 H_hot | 突发 | 4G 上限天花板 | 整机 FITS 天花板 |
|---|---|---|---|---|
| 8G（1 UI） | **32** | **64**（仅当 m≤20MB） | 115 @20MB；63 @36.4MB | **67** @20MB；**36** @重尾 |
| 16G（2 UI） | **64 总（32/实例）** | **128 总** | 115/实例 @20MB；63/实例 @重尾 | 2×100 @20MB=9739MB（FITS） |

> 默认值不是内存极限，而是给**事件面/CPU（未测）**、重尾会话、UI 交互留余量。`[推断]`（WP4 §4）

### 7.5 OOM 护栏（WP4 §6）

| 水位（commit） | 动作 |
|---|---|
| **70%** | 记录 + EC-6 L2 通知；统计 top 会话 |
| **85%** | **暂停准入**（不 spawn/激活）；hot→warm 降级（LRU）；丢 cold 缓存；暂停后台投影 |
| **92%** | **硬停**：拒绝新 spawn、停非必要流式投影、EC-7 L3 上报；**保持当前视图存活，不杀会话** |

- 基座 = 「单实例 4G cap」与「机器 usable（total−2G）」**先到者**；两者分别监控。
- 采样：5s 单次采样（短周期、无长循环），同时读进程 commit/WS 与 OS avail；不得只看 avail。
- 降级优先序：cold 快照 → warm 事件缓存 → hot 订阅 → 新 spawn；**反序不可**。
- DB 1.24GB：WAL checkpoint + 有界 page cache，**不得整库常驻**。
- 故障域：单共享核 OOM = 全部实例受影响 ⇒ 准入上限/配额必须由**机器级控制器**执行，不能各实例自算。

### 7.6 100 subagent 可行架构（100 resident；1000 不做）

| 面 | 设计 |
|---|---|
| **数据面** | **单共享核**，subagent = in-process session；**禁止 process-per-agent**（100×1.3–2.6GB=128–255GB） |
| **控制面** | 机器级准入：全局 `H_max`、每父配额 `ceil(H_max/4)`、队列深度 `≤2×H_max`、排队超时、公平轮转（跨父/跨实例） |
| **事件面** | 桥单上游；服务端按 hot 集合过滤；renderer 只收 **rAF 合并帧（≤60/s）**，不按事件渲染 |
| **视图面** | 薄投影 L0 聚合（1–8 块）→ L1 分组（折叠默认）→ L2 节点（**DOM 上限 160**）→ L3 详情（单选 hydrate） |
| **热层** | hot（流式中/最近活跃；`H_hot×m_session`）/ warm（元数据+N=20 事件，~0.5–2MB/个 `[推断]`）/ cold（仅 DB 行，按需 hydrate） |

**规模模型 `[推断]`**：每活跃 subagent 2–10 事件/s ⇒ 100 active = **200–1000 事件/s**；renderer 合并后仍 **≤60 次视图更新/s**；队列有界 2 帧，溢出降级为「聚合失效」（只更新计数）。热内存 @20MB：8→160MB、32→640MB、64→1280MB、100→2000MB。

**验证计划（R11）**：synthetic/replay 100 路；红先证（101 路超准入必须拒绝且不泄漏内存）；真 100 live 仅在人类批准 + 资源计划（16G+、avail≥8G）下执行，否则 `BLOCKED`。

**诚实边界**：**100 resident 可行；100 同时流式在 16G + m_session≤20MB 下「内存」可行（9739MB，68% usable），但 CPU/事件面未测，不能据此宣称稳定**；8G 建议 resident 100 + hot 32–64；1000 不在本轮。`[推断]`

---

## 8. 跨支线复用地图（Q6）

> WP5 判定口径：**G1 消费者已存在 + G2 语义域无关 + G3 不引入第二真相**，三条全满足才算通用基础设施。**全部跨支线结论 = 未触达 / 待对应代表确认**（WP5 §1.5）。

### 8.1 通用基础设施 I1–I5（归一自 17 候选）

| # | 通用基础设施 | 归一自 | 暴露给谁（消费什么） | 状态 |
|---|---|---|---|---|
| **I1 队列/提交可观测** | U15 | blackbox（模块10）`snapshot`/`ipc` add-only + 新 probe；f39 终态等待；f34/f37 A/B；模块12 帧预算命中率 | **未触达** |
| **I2 调度内核（lane + 帧预算 + 跨会话合拍）** | U1+U2+U4 | 模块12/模块8/blackbox 前端（均经 renderer 主线程）；f39 terminal 车道对齐 terminalFacts | **未触达** |
| **I3 准入控制面（实例预算 + hot K + hot/warm/cold）** | U6 | 所有实例（启动/激活前门禁）；f27/模块12 hot 集合；f37 signal API 留痕（不写 `.anchors`） | **未触达** |
| **I4 薄投影/LOD（L0–L3，DOM≤160）** | U14 | 模块12（归属方/主战场）；f27 bench 判据；f39 节点活动投影 | **未触达** |
| **I5 单上游 + 多路复用（桥扇出）** | U8 | 所有实例（客户端 API 不变）；blackbox `/healthz bridgeCounters` add-only；f37 全量事件成本下降 | **未触达** |

**明确不入 I1–I5**：U9 共享 vite（dev/test）、U11 确定性端口（启动器）、U17 内存公式（口径文本）、U5 背压、U3 终态快车道（并入 I2 才成立）、U13 薄宿主（后期）、U7/U12/U16（不做）。

### 8.2 契约/暴露形态

| 项 | 形态 | 落点 | 契约变更 |
|---|---|---|---|
| **lane 字段**（I2） | cherry IPC chunk **add-only 可选字段**（现 `ChildSessionStreamChunk={childSessionId, chunk}`） | 现状权威在 TS `channels/ChildSessionCoordinator.ts`；按 §4.12 应升 `public/schema/` 权威 | **是** — s0601 **MINOR** + §4.11 呈裁 |
| 队列/提交指标（I1） | blackbox `snapshot`/`ipc` schema **add-only** + `probes.registry` 追加 probe | `public/schema/blackbox/`（已 1.8.0，有 `eventTail.droppedCount`/`pendingCount` 先例） | **是** — s0601 **MINOR** |
| 主进程 `pendingCount` | 已是公开方法（`sessionStreamDelivery.ts:220`），**只需暴露** | 桥/主进程 → `/healthz` 或 blackbox | **否** |
| 准入预算/水位 | 运行期参数（全局 H_max、每父配额、水位阈值） | `u0_capacity_params.py`（单点定义）+ `.eureka/config/**` | **否**（AGENTS §4.15/§4.16 文本改动需人类授权） |
| hot/warm/cold | **不落持久权威面**；hot 集合是运行期投影 | 内存 + 既有 `subagent_state` 投影 | **否**（刻意不建第二账本） |
| 薄投影/LOD（I4） | 模块12 内部实现，导出面不变 | `modules/模块12_集群树可视化/src` | **否**（消费既有 `subagent_tree` schema） |
| 桥扇出（I5） | 客户端视角不变（`GET /api/event`）；服务端新增 sink 队列 | `u0_http_bridge.py` | **否**（HTTP 向后兼容） |
| 共享 vite / 确定性端口 | 启动器脚本 + `STARTUP.md` + `OFFSET_REGISTRY.md` | dev/test 面 | **否** |

### 8.3 F02 专用（不应泛化）X1–X8

| # | F02 专用物 | 为什么不应泛化 | 泛化的后果 |
|---|---|---|---|
| **X1** | terminal 专用 IPC 通道（默认 OFF） | 实测无收益（瓶颈是 renderer 主线程可用性） | 每语义一条通道 + 顺序对账 + 零收益 |
| **X2** | 块级 150ms 节流 + `F2_FORCE_COMMIT_DELTAS=5` | 文本块可见性下限补偿；终态/治理需即时 | 人为终态延迟；破坏三值时效 |
| **X3** | `MAX_CLUSTER_TURN_HISTORY=20` + `buildTurnSnapshot` | 集群树专用历史；S4 放大器源头 | 1 事件→20 重算复制到更多域（N_node=500 达 53.2ms） |
| **X4** | 1.5s×N 子树活动轮询 | 放大器（S5），不是基础设施 | 放大器复制 N 份；正确处置是降频/事件化 |
| **X5** | `f02OptimizationSwitches`（P1/P2/P3） | 实验脚手架；P1–P3 已 ROLLBACK | 共享面被实验开关污染；不可复现 |
| **X6** | `f02Probe` 打点 / F02 侧 mirror 唤醒 | 测量脚手架；P4 是桥内时序细节 | 第二观测真相（与 I1 冲突） |
| **X7** | `D_abort` / stop 确证 / 根终态记录 | 属 f39 统一终止域 | 终态判定双源；违反「终态不得 renderer 合成」 |
| **X8** | `MAX_SUBTREE_NODES=64`（抬上限） | 抬上限是 §14-3 反模式；正确路径是 I4 LOD | 同一同步 BFS 放大 2.5×（S10 更长） |

> **P4 纠偏**：R10 P4（mirror 唤醒）**有效**（`D_total −64.7ms`，`frame→renderer −378.1ms`），但其原因是「少等一次事件」的**桥内部时序**，不是可复用的语义层能力；不得据此把所有语义都「加一条唤醒」。`[推断]`

---

## 9. 永久账单矩阵（Q7；17 候选 × 九维，完整）

> 九维次序固定：**架构债 / 维护复杂度 / 运行时开销 / 正确性语义 / 平台锁定 / 测试矩阵 / 故障域 / 治理 / 可观测性**。单元格为「引入后必须长期承担什么」，均转引 WP5（无新测量）。机器可读完整版 = `wp5/bill_matrix.json`（逐候选九维原文）；下表是其完整摘要，**未省略任何候选**。
> 分类：**纯** = 纯收益；**条** = 条件收益；**税** = 永久税。`推荐` 列：✅ 做 / ⏸ 条件 / ❌ 不做。

| ID | 归一候选 | 源 | 分 | 架构债 | 维护/复杂度 | 运行时开销 | 正确性/语义 | 平台锁定 | 测试矩阵 | 故障域 | 治理 | 可观测性 | 推荐 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **U1** | 渲染级多车道 lane | WP2 C1 | 条 | 跨 4 层单点定义（现 4 份） | lane 状态机 + 顺序不变式 | 4 有界队列 KB | **重排序（T-13/三值/归档）最大风险** | 无 | dual A/B + 顺序 + 丢帧 | 不扩大 | delta 可延/丢，丢须可对账 | per-lane depth/age | ✅（与 U2 合价） |
| **U2** | 帧内提交预算 + 分类表 | WP2 C2 | 条 | 提交优先级分类表随语义增长 | 预算器 + 分类表 + 降级 | rAF μs；可能增总帧数 | 非关键可见性延后（三值/幂等兜底） | rAF/Chromium | 帧序 + 可见性时序 | 不扩大 | 历史/归档须幂等重算（已满足） | 提交数/帧、超预算帧 | ✅（与 U1 合价） |
| **U3** | 终态渲染级快车道（独立双路径） | WP2 C4 | 税 | 双路径（fast patch + 全量重算） | 双路径一致性 | +1 patch | 分叉闪回；终态不得 renderer 合成 | 无 | fast/slow 收敛 + 重放 | 不扩大 | 与 f39 terminalFacts 冲突风险 | 命中率/收敛延迟 | ❌ 独立；并入 U2 |
| **U4** | 跨会话合拍（全局 flush + dirty-set） | WP2 C3 | **纯** | 全局 flush 单点（也是单写者） | timer 域 per-session→全局 | **更低（O(1)）** | 每会话 FIFO 保留；同帧序失时间戳 | 无 | 多会话交错 + 顺序 | 全局 flush 挂=全停（需 watchdog） | 单写者，优于现状 | flush 周期/批大小 | ✅ |
| **U5** | 背压（ack/credit + 有界丢弃） | WP2 C5 | 税（轻） | 新跨 IPC ack 协议 | ack + 降级状态机 | 每帧 ack（小） | 丢 delta 改可见性（须对齐 ≥0.2） | 无 | 风暴注入 + 快照收敛 | ack 丢失需超时降级（否则死锁） | 丢帧可对账 | depth/ack 延迟/丢弃率 | ⏸ 人类 |
| **U6** | 准入控制面（预算/租约 + hot K + hot/warm/cold） | WP2 C6 + WP3 E + WP4 §7.2 | 条+税 | **产品语义债最重**：定义「不 hot」 | 准入服务 + 策略 + override | 降低（少订阅/重算）+ 启动预算查询 | cold 实时承诺作废；拒绝≠故障 | 无 | N×K + 转换 + 可见性 + lease 回收 | 缩小；准入新单点 | 与单核单真相兼容；**lease 不写 `.anchors`** | hot 数/切换/cold 延迟/拒绝原因 | ⏸ 人类 |
| **U7** | 长任务切片 | WP2 C7 | 税（重） | 每个长函数变生成器/状态机 | **高**（多处 + 中断恢复） | 切片边界开销 | 中途半成品可见（须不渲染） | scheduler.postTask | 分片恢复 + 中间态不可见 | 不扩大 | 无 | 切片数/耗时 | ❌ |
| **U8** | 桥单上游 + 扇出（含过滤旋钮） | WP3 A + §7 | 条 | 桥 stateful hub（订阅/队列/慢客户端/resume/顺序） | sink 状态机 + 背压 + 过滤 + 重连 | 解析 N→1（省）；队列略增 | 全 sink 顺序一致；过滤不改语义；断线可能丢 | 无 | N sink/慢 sink/断线/过滤/顺序/重连 | 桥单点；fan-out bug 波及全部（核侧 blast 降） | 不改单写者；只读 tenant/session 映射 | sink depth/丢弃/重连/过滤 | ⏸ 单上游✅；扇出人类 |
| **U9** | 共享 vite（dev/test） | WP3 B | **纯**（dev） | 1 dev server 服务多实例 | 版本/分支隔离消失；HMR 联动 | 少 N−1 vite（历史 ~1.4GB/进程，需复测） | dev-only；「非同一构建」风险 | Node/vite | 多客户端 HMR/缓存失效 | vite 崩=全部 dev 白屏 | 无 | HMR 数/构建耗时/缓存 | ✅（dev） |
| **U10** | headless 测试档 | WP3 C | 条 | 第二启动路径 + parity | 两套启动/调试/截图 | 去窗口/GPU；离屏仍占 renderer | 覆盖偏离；CDP 时序不同 | Electron/Chromium | 双路径 + headed 复核 | 装置自身故障 | 无 | 就绪/CDP/帧率/内存 | ⏸ |
| **U11** | 确定性端口 | WP3 D | **纯**+小 | allocator + lease + 预检 + 回收 | 脚本 + 保留段 + GC | bind 预检 ms | 端口块耗尽需排队/拒绝 | OS 网络栈 | 冲突/保留段/崩溃回收/并发 | allocator 故障=起不来（可诊断） | 无 | 占用/lease 年龄/预检 | ✅ |
| **U12** | 核分片 | WP3 F | 税≫收益 | 多核/多 DB/路由/迁移/跨片 | **最高** | N 核（~1GB private）+N DB，内存先爆 | **破单核单真相**；跨片对账 | 依赖未实现 clustering | 路由/跨片/迁移/一致性（巨大） | 单核故障隔离（好）；路由新故障 | **与单写者直接冲突** | 每片健康/路由/跨片延迟 | ❌ |
| **U13** | 薄宿主多租户 | WP3 G | 条+税 | 1 main/API/vite 服务 N renderer | IPC 路由/窗口/tenant 目录/权限 | 去 N−1 套；renderer 仍占 | store/IPC tenant 隔离；一崩不能拖垮 | **Electron 强锁** | 多窗口/IPC/隔离/崩溃/权限 | 一 main 崩=全 tenant | 单 main 单写者；治理需 tenant 维 | 每 tenant 窗口/IPC/内存/崩溃 | ⏸ 后期 |
| **U14** | 薄投影 + LOD（L0–L3，DOM≤160） | WP4 §7.3 + WP2 C6 cold + WP3 cold | 条 | 只维护聚合 VM + 按需 hydrate | 4 层视图 + 一致性 + 折叠/选中 | **降低**（DOM≤160） | 聚合口径偏差；cold 可陈旧 | 无 | 100 节点 replay + LOD + 计数一致 | **缩小** | 投影只读；真相在核/DB | LOD 命中/hydrate/偏差 | ✅ |
| **U15** | 队列/提交可观测 | WP2 S12/C5 + WP3 §7 + WP4 §6 | **纯**+小 | 指标契约（blackbox add-only）+ 口径单点 | 采样 + probe + 阈值标定 | 每 flush 一次计数 μs | 指标不得改行为（只读） | 无 | 指标 vs 真实队列一致（器械自检） | 不扩大（只读 fail-open） | blackbox 单通道，不建第二真相 | 自身即观测面（需标定） | ✅ |
| **U16** | Worker 池 | WP1 §2 | 税（本轮负） | Worker 生命周期 + 消息契约 + 二次提交 | 双实现 + 回退 | clone/roundtrip + 二次提交；N≤100 净负 | 回主线程再 commit（P1 +121ms 教训） | Worker/Chromium | 净收益 A/B + 一致性 | Worker 崩需同步回退 | 无 | clone/roundtrip/二次提交 | ❌（N≥500 再看） |
| **U17** | 内存公式修正 + OOM 水位 | WP4 §2.1/§6 | 公式纯 / 水位条 | 门公式成单点口径（AGENTS 文本） | 公式/参数/水位 + 标定 | 5s 采样小；降级可见性损失 | 拒绝≠故障；**4G 口径先钉** | OS 内存计量 | 预算边界/水位/降级/回收 | **缩小**（防 OOM） | 机器级单写者，需审计 | 水位/top 会话/拒绝原因 | ✅ 公式；水位条件 |

**归一说明（防重复计数）**：U1/U2/U4 分别答「谁先走 / 每帧做多少 / 每帧 flush 几次」，可组合不可替代；U3 不是独立机制（并入 U2 则税消失）；U6 是 hot-set K / 全局准入 / hot-warm-cold 三个执法点的**同一控制面**；U8 的会话过滤是旋钮不是候选；U14 与 U6 的 cold 不重复建设；U15 是 U5 的前提。

**支付意愿映射（plan §8 已给定）**：✅ 愿付 = 队列/准入/多实例薄化/核热池/Worker 契约/短期昂贵工程；⏸ 暂不 = >500 空间视图（Canvas/WebGL/GPU）、>1000 常驻；❌ 不接受 = 永久税但无收益、破坏治理单写者而无替代、伪造绿/假停。
**两个张力点（必须上呈）**：① Worker「愿付」≠「现在该做」（N≤100 净负）；② **「核热池」在本轮四线无对应候选**——WP4 的 hot/warm/cold 是**会话**热池，若指预热核进程/连接池则需另立新项。

---

## 10. 300ms 投影 + 残余（Q8）

### 10.1 基线缺口

- 基线 p50 **363.4ms**；300ms 缺口 = **63.4ms**；p95 **757.1ms**，p95 缺口 = **457.1ms**。`[实测]`

### 10.2 杠杆表（`derived_models.projection_300ms.levers`）

| 杠杆 | 内容 | Δp50 (ms) | 置信度 | 依据 |
|---|---|---:|---|---|
| L1 | rAF 合并整树状态提交 + 终态单次 patch | **−10 ～ −45** | medium | 685 mutation / 2 DOM 节点 + 每事件 vm 重建 |
| L2 | 停止每事件重算 20 份历史快照 | 0 ～ −1 | high（当前规模） | 20×0.025ms @≤5 节点 |
| L3 | 选择性订阅/最小终态 patch（缩小 commit 组件树） | **−20 ～ −60** | low–medium | React Profiler 未测 |
| L4 | commit→DOM 去布局抖动 / containment / transform | −5 ～ −20 | medium | 实测 commit→DOM 48.4ms |
| L5 | A_main 轮询 50→20ms | 0 ～ −8 | high（仅尾部） | P4 KEEP；轮询只影响尾部 |

**全杠杆叠加 p50 带 = [328.4, 229.4]ms**；`p50_300_possible_but_unproven = true`。**投影不解决 p95 757ms 忙碌窗口碰撞**——需要 lane/priority/backpressure（`residual_note`）。`[推断]`

### 10.3 组合投影（WP2 §3.9，不可相加，取重叠上界）

| 组合 | p50 | p95 |
|---|---|---|
| 现状 | 363.4 `[实测]` | 757.1 `[实测]` |
| C1+C2（车道 + 帧预算） | **300–330** `[推断]` | **480–600** `[推断]` |
| C1+C2+C3（+合拍） | **280–315** `[推断]` | **430–560** `[推断]` |
| C1+C2+C3+C4（+终态快车道并入 U2） | **250–300** `[推断]` | **380–520** `[推断]` |
| +C5+C6（背压+准入） | p50 同上 | **p95 变为有界**（上界≈single p95 量级） |

### 10.4 一分为二结论

**A. 投影（p50）**
- 修结构后 p50 **能到 300 附近，但不保证 <300**：最好组合 **250–300**，跨 300 线。
- 残余（相对 300ms）：组合路径 **0 ～ +30ms**（300–330 上端）；全杠杆带 **−70.6 ～ +28.4ms**（乐观下界有 70.6ms 余量，悲观上界仍差 28.4ms）。
- **不能以 p50 单指标宣告 300ms 达成**。

**B. 结构缺陷残余（p95 / 长任务）**
- **p95 <300 在所有候选下都不成立**：单次 `commit→DOM` 已 48.4ms `[实测]`，p95 的排队项无法压到 0；最好组合 **380–520ms**。
- 残余本质 = **S1/S3/S6/S7/S8/S10 的排队与饥饿**，不是「投影不够」。
- 长任务（>50ms）计数/阈值 **`[UNMEASURED]`**；R11 先用 Profiler + longtask 标定，**不得把未标定阈值当门禁**。

### 10.5 若残余必须换范式（Canvas），本轮是否值得？

- **不值得，也不必要**：300ms 残余是「排队/提交」问题，不是「DOM 画不动」；single 只有 2 个 DOM 节点却 685–1111 mutation，换 Canvas 不改变提交频率。
- C2 约束 + D2：**>500 节点空间视图本轮不做**；100–160 DOM 在薄投影/LOD 下够用（U14）。
- **Canvas/WebGL/GPU 留 >500 阶段**；若 R11 实测在 160 DOM 内仍撞墙，再以数据立项，不得以 300ms 为名提前换范式。

### 10.6 300ms 是硬门禁还是人感目标？R11 验收怎么定义（推荐，待 D3）

> **推荐：人感目标 + 双口径验收，不是硬门禁。** 理由：p95<300 结构性不成立；p50<300 是「可能但不保证」；硬门禁会把「结构已修但 p50 落 305ms」误判为失败，诱导伪造绿/放宽判据（§14 反模式 8）。

**建议的 R11 验收三轨**（阈值均为 `[推断]`，需首轮 A/B 校准；最终由 D3 拍板）：

1. **投影轨（p50）**：目标 **p50 ≤300ms**；未达则必须报「实际带 + 残余 + 归因」，**不得只报达标/不达标**。
2. **结构轨（p95）**：目标 **p95 ≤600ms**（C1+C2 组合上界；更严可设 ≤520 或 ≤single p95 757 的有界化），并附**排队深度/丢弃率**证据；不得用 p50 达标替代 p95。
3. **长任务轨**：每次终止的 **>50ms 长任务数**与**最长任务**必须落证据；阈值首轮标定后冻结；未标定前只报数、不设门。

**可选项（供 D3）**：
- **A（推荐）**：p50 ≤300 目标 + p95 ≤600 目标 + 长任务只报数（首轮标定）。
- **B（严）**：p50 ≤300 且 p95 ≤600 双硬门；未达即 FAIL（风险：把结构正确但慢 5ms 判死）。
- **C（宽）**：p50 ≤330 + p95 有界（≤757 baseline 或 ≤600）+ 长任务为主；以「无饥饿」为核心。

---

## 11. R11 推荐架构 + 分阶段路线 + 验收判据 + 决策门（Q9）

### 11.1 推荐：B（均衡），分阶段 A → B →（条件）C

| 阶段 | 内容 | 退出判据 | 依赖/门 |
|---|---|---|---|
| **Stage 0 — 证据与纯收益** | U17a 公式修正；U15 观测（blackbox add-only + 主进程 pendingCount 暴露）；U4 跨会话合拍；U11 确定性端口；U9 共享 vite（dev）；U8 单上游去重 | U15 指标可复算（depth/age/提交数/丢弃）；U4 A/B 报告；公式文本获人类授权；端口零漂移证据 | 无；U17a 需 AGENTS 文本授权；U15 需 blackbox add-only s0601 |
| **Stage 1 — 调度内核** | U1 lane + U2 帧预算（U3 并入 U2 空闲额度）；I2 单点契约 | lane 契约 s0601 MINOR + §4.11 通过；dual-path A/B（≥14 对）报 t/wins；顺序不变式通过；p50/p95 实测 vs 300–330/480–600 投影 | **U15 先落地**（否则无法验证）；f39/模块12/模块8 代表确认 |
| **Stage 2 — 薄投影 + 最小准入** | U14 L0–L3（DOM≤160）+ U6 最小（hot 集合 K，先测试/多实例档） | 100 路 replay：DOM≤160、聚合计数一致、hydrate 正确；hot/warm/cold 降级可复算；m_session 实测回填 H_hot | **m_session 实测**（隔离核+synthetic，F40）；U6 语义人类拍板（D3/U6） |
| **Stage 3 — 有界多实例（条件）** | U5 背压（仅当 U15 显示风暴频发）；U8 完整扇出；U13 薄宿主（后期） | 风暴注入下有界/无死锁；断线 resume 正确；多租户隔离矩阵 | 人类逐项拍板（U5/U8/U13）；跨支线共识 |

### 11.2 为什么是 B（再述，给 R11 构筑者的判据）

1. **证据**：WP1 证明 offload 不是解法；WP2 证明 p50 250–300 只在 C1+C2+C3+C4 下出现、p95 结构性不可能 <300；WP3 证明核分片税≫收益；WP4 证明 100 resident 必须 in-process + 薄投影 + hot/cold + 准入；WP5 排序 = 观测→内核→准入/扇出。
2. **账单**：B 的税（lane 契约、分类表、4 层视图、最小准入语义）是**长期正确**的；C 的税（ack 协议、stateful hub、tenant 隔离）在无风暴数据前是「为 `[UNMEASURED]` 收益付永久税」。
3. **支付边界**：B 落在人类「愿付」的队列/准入/多实例薄化内；Canvas/GPU/1000 明确不碰。
4. **可回退**：B 每阶段独立可验收；Stage 0/1 失败可回到现状（无产品契约破坏），Stage 2 依赖 U6 语义裁决，可停在 Stage 1。

### 11.3 R11 验收判据（汇总，最终以 D3 为准）

| 轨 | 判据 | 证据 |
|---|---|---|
| 投影 | p50 ≤300ms（目标）；未达报实际带+残余 | 同实例交错 A/B ≥14 对；p50/p95；Profiler |
| 结构 | p95 ≤600ms（目标）；排队深度/丢弃率有界 | lane/预算/合拍开关；U15 depth/age |
| 长任务 | >50ms 计数与最长任务落证据；阈值首轮标定 | longtask observer |
| 正确性 | 顺序不变式（T-13/三值/归档）；终态不得 renderer 合成；历史/归档幂等 | 顺序测试 + 重放；f39 对齐 |
| 规模 | 100 resident：DOM≤160、聚合计数一致、hot/warm/cold 可复算 | 100 路 replay；红先证（101 拒绝） |
| 多实例 | 单租户风暴下他租户 p95 劣化 ≤X%（X 由 R11 标定）；端口零漂移 | 双 offset 实例；bridgeCounters |
| 诚实 | 未测项标 `[UNMEASURED]`；BLOCKED/UNDECIDABLE 不写成红/绿 | 证据契约 |

### 11.4 决策门 D1–D7（详见 `decision_gates.md`）

| 门 | 状态（本包判定） |
|---|---|
| D1 >100 是、>1000 后置 | **已由人类给定**（plan §3 C1 / §16） |
| D2 >500 空间视图本轮不做 | **已由人类给定**（C2 / §16） |
| D3 300ms 硬门禁 vs 人感目标 | **待人类裁决**（本包推荐 §10.6） |
| D4 内存公式 + 热池；8G/16G、4G/实例 | **方向已给定；子口径待裁**（4G=RSS/commit；核热池所指；H_hot 需 m_session） |
| D5 永久账单支付边界 | **边界已给定**（§16）；U5/U6/U8 逐项待拍板 |
| D6 R10.1 只读、不改产品/核 | **已给定硬约束**；WP6 遵守 |
| D7 跨支线全集 | **集合已给定**（§16）；**代表确认未完成**（WP5 全未触达） |

---

## 12. 不做清单（避免重蹈）

### 12.1 §14 反模式（R10.1/R11 均禁止）

1. 把「研究」当「实现」——改产品代码/核/`public/`。
2. 没画像就给「Worker/内存/Canvas 能省 X」。
3. 先抬 64/160 上限再谈虚拟化。
4. 用 naive `useSyncExternalStore` / React concurrent。
5. 承诺 1000 常驻；把「内存打开」当万能。
6. 重启共享核/桥不协同；按名杀进程。
7. >5min 测试不授权；无代码级时间墙。
8. 把推断写成实测；把 `BLOCKED/UNDECIDABLE` 写成红/绿。
9. 父中层包揽/空壳代表/口头召回 TSL/任务安排未逐方确认。
10. 只谈收益不谈永久账单。

### 12.2 具体不做项（本轮/本阶段）

| 项 | 理由 |
|---|---|
| **U7 长任务切片** | 永久税重、收益不确定（WP2 C7 置信中低）；§14-4 naive 方案族 |
| **U12 核分片** | 永久税≫收益；破坏单核单真相；opencode clustering 未实现 |
| **U16 Worker 池** | N≤100 净负（上界 10.6ms，扣 clone 后近零/负）；N≥500–1000 再看 |
| **U3 独立终态双路径** | 双路径永久税；并入 U2 空闲额度才消失 |
| **U5 背压（现在）** | 风暴频率 `[UNMEASURED]`；先 U15 观测；人类拍板后再上 |
| **U8 完整扇出（现在）** | 桥 stateful hub/断线 resume/顺序账单；先单上游去重 |
| **X1 terminal 专用通道再开** | 实测无收益（R9 A/B）；瓶颈是 renderer 主线程可用性 |
| **X8 抬 `MAX_SUBTREE_NODES=64` / 160 上限** | §14-3 反模式；正确路径是 I4 LOD |
| **Canvas/WebGL/GPU 主方案** | D2：>500 空间视图不做；300ms 不是换范式理由 |
| **1000 常驻** | 人类后置；R10.1 不承诺；100 resident 是目标 |
| **naive `useSyncExternalStore` / React concurrent** | P1 已证伪（+121.4ms，0/7 wins）；先预算后订阅 |
| **把 8G/16G 的 100 concurrent 写成可行** | WP3 判不可行；WP4 仅「内存可行/CPU 未测」，且与 WP3 冲突待裁 |
| **把 Amdahl N_node 当 N_session 扩展** | 口径不同；N≤100 Worker 收益 ≤10.6ms |

---

## 13. 证据索引（本包的完整映射在 `wp6/evidence_index.md`）

- 输入包每节 → 上游文件/字段/复算命令 → 见 `test_reports/f34/r10_1/wp6/evidence_index.md`。
- 上游原始证据：`test_reports/f34/r10_1/evidence/{tier_metrics.json,derived_models.json,env_snapshot.json,...}`。
- 上游报告/索引：`wp1`–`wp5` 的 `report.md` + `evidence_index.md`；WP5 账单机器可读版 `wp5/bill_matrix.json`。
- 本包自检的回链抽查（5 处）见 §15.2。

**5 个最常用复算入口**（只读；WP6 未执行）：

```powershell
python test_reports/f34/r10_1/scripts/recompute_tiers.py
python test_reports/f34/r10_1/scripts/derive_models.py
python -c "import json;d=json.load(open(r'test_reports/f34/r10_1/evidence/tier_metrics.json',encoding='utf-8'));print(d['tiers']['single']['D_total_click'], d['ab_paired']['mirror']['frame_to_stream'])"
python -c "import json;d=json.load(open(r'test_reports/f34/r10_1/evidence/derived_models.json',encoding='utf-8'));print(d['base_single']['segments'], d['amdahl']['100'], d['projection_300ms']['p50_band_after_all_levers_ms'])"
python test_reports/f34/r10_1/wp4/scripts/wp4_memory_analysis.py   # 会写 wp4 证据；复核时请在副本/只读模式使用
```

---

## 14. 诚实边界（Q10）

### 14.1 哪些是实测 / 哪些是推断（总表）

| 类别 | 内容 | 标注 |
|---|---|---|
| **实测** | 363.4/757.1；A_main 119.0；B_render 231.4；frame→stream 4.8；stream→store 2.4；store→commit 170.4；commit→DOM 48.4；D_abort 52.7；click+pre 17.8；加性误差 0.0ms；P1/P2/P3/P4 A/B；七 tier；mutation 685/1111；DOM 2；r=−0.76；进程 WS/private；DB 7634/29282/81369/72；0.9GB 纠偏的进程量级；核 private 971.6/7634=0.1273；CPU 累计秒 | `[实测]` |
| **推断** | Amdahl N<500 内插；N=1000 内插；Worker 净收益/阈值；C1–C7 收益区间；组合投影 250–300/380–520；`m_session` 0.071–2.46MB / 36.38MB / 20MB 规划值；8G/16G 判定表；100 架构/事件率/队列 2 帧；H_hot 默认 32/64；OOM 水位效果；Canvas 不需要 | `[推断]` |
| **未测** | N_session=10/50/100 的 p50/p95/分段；CPU/GPU 利用率；事件率；队列深度；GC；170ms 内部四段；441ms 忙碌块成分；N 实例 live；第 9 条 SSE 503 live；公平性 p95；100 live；4G 上限执行效力；生产 UI 基座；Worker clone/roundtrip；长任务阈值 | `[UNMEASURED]` |

### 14.2 R10.1 不能决定（需 R11 实测 / 人类裁决）

**需 R11 实测**：
1. 170ms `store→commit` 的 render/reconcile/commit/layout 占比；
2. 441ms 忙碌块的流式/GC/布局/其他会话占比；
3. C1/C2/C3 的真实毫秒收益（现全为 `[推断]`）；
4. 队列深度/风暴频率/丢弃率；
5. N_session=10/50/100 的真实 p50/p95/事件率/CPU/GC；
6. `m_session` 精确值（隔离核 + synthetic）；
7. 4G 上限执行效力、100 concurrent 的真实稳定性；
8. 跨实例公平性（单租户风暴对他租户 p95）；
9. Worker clone/roundtrip 与二次提交成本；
10. 长任务阈值（>50ms 计数基线）。

**需人类裁决**：
- D3（300ms 验收口径）；
- U6（不 hot 的产品语义）；
- U5（是否为风暴期有界付 ack 协议）；
- U8（桥是否转 stateful fan-out hub）；
- 口径澄清：4G=RSS vs commit；「核热池」所指。

### 14.3 不得越界的表述

- 不得说「修结构后 p50 一定 <300」；只能说「250–300 可能，跨线」。
- 不得说「p95 能到 300」；所有候选下都不成立。
- 不得说「Worker 能省 63.4ms」；N_node=100 上界 10.643ms，且未扣 clone。
- 不得说「0.9GB/subagent」；那是进程脚印，不是 in-process 会话边际。
- 不得说「8G 能跑 100 concurrent」；WP3 判不可行，WP4 内存模型也不支持 8G。
- 不得说「16G 100 concurrent 已证明」；WP4 仅内存模型可行、CPU 未测，且 WP3 判不可行（待裁）。
- 不得说「跨支线已共识」；WP5 全部 **未触达**。

### 14.4 冲突登记（显式并列，不合并）

| # | 冲突 | 上游 A | 上游 B | 处置 |
|---|---|---|---|---|
| **K1** | `N` 口径 | WP1：Amdahl 的 N = **节点数**（明确不是 subagent） | §9/计划：基线表 N=1/10/50/100 指**会话/子代理规模** | 本包 §0.1 分列 N_node/N_session/N_instance；Amdahl 不用于 N_session 外推 |
| **K2** | U2（帧预算）分类 | WP2：**纯收益为主** | WP5：**条件收益**（分类表长期维护 + 前置 U1） | 并列；R11 采用哪口径由 group lead/人类定；**收益判断不变** |
| **K3** | 8G/16G 结论 | WP3（WS 下界 + 共享核桥）：8G 可 2 浅隔离；16G 可 4 浅隔离 | WP4（commit + 4G cap）：8G 2 UI 仅 8 hot 也 TIGHT；16G 2 UI×32–64 FITS | 基座不同（WS vs commit）；**待 D4 钉口径**；不得择一冒充唯一真相 |
| **K4** | 16G 100 concurrent | WP3：**不可行**（需分片/降并发） | WP4：**内存可行**（9739MB/68% usable），但 CPU/事件面未测 | 假设/口径不同；**待 R11 实测**；本包不判红绿 |
| **K5** | `m_session` | 规划值 20MB（WP4 §3/§4） | 区间 0.071–2.46MB（central）/36.38MB（重尾） | 20MB 是**规划值**，不是实测；H_hot 默认随实测回填 |
| **K6** | 「核热池」 | plan §8：人类愿付项 | 四线无对应候选；WP4 hot/warm/cold 是**会话**热池 | **术语澄清**（decision_gates 第 5 项） |
| **K7** | 4G/实例 | 约束只写「4G」 | WP3/WP4 均指出 RSS vs commit 未定 | **待裁**；WP4 建议 commit |
| **K8** | 今日 dev 内存 | AGENTS §4.16：单 dev ≈2.6GB（2026-10-08 历史） | 今日 5173/9333 为空；UI 树 367.3/1107.3MB | 2.6GB **未复测**；8G/16G 表用 WS 下界，勿混用 |
| **K9** | private 估算系数 | WP3 对 8G full SI 用 **WS×1.7** 粗估 private | WP4 实测 Cherry **private/WS≈3.0×**（1107.3/367.3）、核≈3.0× | WP3 的 full SI private 下界可能**偏乐观**；8G/16G 判定以 D4 口径 + 实测 private 为准，不得用 ×1.7 当结论 |

---

## 15. 自检（A1–A10 + 器械自检）

### 15.1 A1–A10

| # | 判据 | 结果 | 依据 |
|---|---|---|---|
| **A1** | Q1–Q10 全部回答或标「不可决定 + 理由」 | **PASS** | Q1/Q2=WP1+§3；Q3=WP2+§4；Q4=WP3+§6；Q5=WP4+§7；Q6/Q7=WP5+§8/§9；Q8=§10；Q9=§5/§11；Q10=§14；未测项均标 `[UNMEASURED]` + 方案 |
| **A2** | 每个数字有证据/命令；实测与推断分离 | **PASS** | §2/§3/§10/§14.1 + `wp6/evidence_index.md`（逐数字映射 + 复算命令） |
| **A3** | 输入包齐全（§9 十四项） | **PASS** | 本文 §1–§14 一一对应；§2 的 N=10/50/100 显式「不可决定 + 理由 + 测量方案」 |
| **A4** | 未改产品/`public/`/核 | **PASS** | 仅写 `test_reports/f34/r10_1/wp6/**`；仓库无初始提交（git status 全 untracked），本 WP 未触碰任何产品/核/public/AGENTS 路径 |
| **A5** | 红先证 + 器械自检 + 时间/资源墙合规 | **PASS（上游）/ 本 WP 不适用新增判据** | 上游红先证：wp1 `f40_red/.../stderr.log`（AssertionError）+ `f40_green/.../result.json` PASS；wp4 `evidence/red_first.txt` + F40 PASS。WP6 无新增测量/判据，无新增红先证义务；§15.2 回链自检 5 处 |
| **A6** | 多实例/跨支线协同留痕 | **PASS（留痕）/ 未闭合（代表确认）** | plan §0/§16 TSL 记录 + WP5 §1.5 未触达矩阵；WP6 不代代表确认，不宣称共识 |
| **A7** | 永久账单逐项列出，无「只谈收益」 | **PASS** | §9 17 候选 × 九维完整 + 支付边界 + 张力点；机器版 `wp5/bill_matrix.json` |
| **A8** | 给出 100 subagent 可行架构；不承诺 1000 | **PASS** | §7.6：in-process + 薄投影/LOD + hot/warm/cold + 准入 + rAF；100 resident；1000 明确不做 |
| **A9** | 8G/16G 民用机可运行（4G/实例方案） | **PASS（有口径待裁）** | §6.3/§7.4/§7.5：8G 1 UI+32–64 hot；16G 2 UI×32–64；4G cap 作用在 PI_i；**4G=RSS/commit 待 D4** |
| **A10** | 300ms 一分为二：投影 + 结构缺陷残余 | **PASS** | §10.4：p50 250–300（残余 0–30ms）/ p95 380–520（不可能 <300）；Canvas 不做 |

### 15.2 器械自检（WP6 的「观测」= 引用转录；抽查 5 处能否回链原文）

> WP6 未新增测量；其器械 = **引用链**。以下 5 处在本会话逐字回读上游原文/JSON，并核对数值一致。

| # | 输入包位置 | 数值/结论 | 回链上游（逐字） | 核对 |
|---|---|---|---|---|
| 1 | §2.1 / §10.1 | `363.4 / 757.1` | `evidence/tier_metrics.json → tiers.single.D_total_click.p50/p95`（本会话直读 = 363.4/757.1）；WP1 §1.1 | ✅ 一致 |
| 2 | §3.1 / §10.2 | `store→commit 170.4`、`commit→DOM 48.4`、`B_render 231.4` | `evidence/derived_models.json → base_single.segments`（本会话直读 = 170.4/48.4/231.4）；WP1 §1.1 | ✅ 一致 |
| 3 | §3.3 / §10.2 | `N_node=100 上界 10.643ms / 2.93% / 1.030×`；中档 3.051、下界 1.026 | `derived_models.json → amdahl.100`（10.643/0.0293/1.03）；WP1 §2.1 表（中/下档） | ✅ 一致 |
| 4 | §6.1 / §7.1 | `0.9GB×100 = 核 private 94.9×`；`971.6/7634=0.1273MB` | WP4 §1.2 + `wp4/evidence_index.md §5`（94.9× / 0.1273）；`derived_models.memory.correction_0_9gb` | ✅ 一致 |
| 5 | §6.1 / §8.1 | `SSE 客户端 8`；`每客户端一条上游（connect_event_stream 2 处）` | WP3 H1/§3 代码事实 + `u0_capacity_params.py:138-141`；WP5 §5 自检（4582/4686 均在 `_sse_flow`） | ✅ 一致 |

**器械结论**：5/5 回链成立；本包未把任何 `[UNMEASURED]` 写成实测；未把上游 `[推断]` 升级。**边界**：只抽查 5 处，不等于逐行审计全部上游引用；上游结论本身的正确性仍以 R11 A/B 与独立复核为准。

---

## 16. 三段交接（rules-5）

- **(1) 工程过程**：读 plan（§5 Q8/Q9/Q10、§9、§10、§13、§14）→ 读 WP1–WP5 五份 report + 五份 evidence_index + `bill_matrix.json` → 读 `tier_metrics.json` / `derived_models.json` / `env_snapshot.json` → 逐项对齐十四项 → 构建 A/B/C 与推荐 B → 写 300ms 双口径、决策门、不做清单、账单矩阵 → 做 5 处回链自检。
- **(2) 交接状态**：**WP6 切片 = 已交付**；**全局未闭合**（跨支线代表确认未完成；D3/U5/U6/U8 待裁；R11 未启动）。三值 = **未闭合（全局）/ 已交付（WP6 切片）**。
- **(3) 最终结果**：`wp6/R11_INPUT_PACKAGE.md`（本文）+ `wp6/decision_gates.md` + `wp6/evidence_index.md`；无产品/核/public/AGENTS 变更；未起实例、未新增测量、未执行测试。核心交付 = 推荐 B + 300ms 双口径 + 17 候选九维账单 + 5 项人类裁决。
