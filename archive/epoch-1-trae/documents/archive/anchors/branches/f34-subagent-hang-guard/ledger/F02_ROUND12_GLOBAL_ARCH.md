# F02-ROUND12 全局架构研判（算力/排队/多实例/内存 四线综合）

> 性质：分析研判 + 全局架构建议；非代码变更档。基于 R10 + R11 战略 + 四份独立只读调研（2026-11-10）。
> 口径：绝对毫秒不可跨环境比较；只读结构与配对 A/B。不宣称 <300ms / f34 闭合。

## 0. 本轮调研台账（rules-7-a）

| WP | 主题 | subagent_type | actual_agent_id (task_id) | 状态 |
|---|---|---|---|---|
| R-D | 算力利用与显式并行化 | general | `ses_e3d7822fbffeiwOj5UpnvHpKc5` | 已完成 |
| R-E | 排队与调度策略空间 | general | `ses_e3d7815ceffe7UzckPn91jeev7` | 已完成 |
| R-F | 多实例架构与资源池化 | general | `ses_e3d780966ffe8b8v7PwXCvFnAB` | 已完成 |
| R-G | 内存墙打开与千级规模 | general | `ses_e3d77fd46ffeb0JV5CoG14twXD` | 已完成 |

## 1. 核心判断：两个规模是两套问题

- **N≤160（当前 F02，2–4 节点）**：170ms `store→commit` **不是树计算**（500 节点 build p50 2.53ms；R10 样本 `dom_nodes` 仅 2–4）。串行占比 ≈97–99%，加并行 Amdahl 上限 ≈1.01–1.02×。**此阶段"加并行"几乎无效，杠杆是"减少单线程工作量 + 修排队"。**
- **N≥100**：事件率 × 会话数、每事件 O(N) 全树重建 → 跨会话互相干扰；必须域隔离、虚拟化、LOD/Canvas、准入、核批处理。
- **N≥1000**：核侧 ~0.9GB/subagent ⇒ 100≈90GB、1000≈900GB；**内存墙打开也不可行**。只能"1000 累计 + 有界热池 + hot/warm/cold 快照恢复 + 核分片"。
- **结论**：不是"机器不够"，是"关键路径是串行 + 实现把太多工作放在单线程 + 无全局调度"。

## 2. 现状排队：三层五跳，各自为政

1. **核**：每 SessionID 一个 Runner 串行，不同会话并发无上限；逐 delta 发布无合并；SQLite 单写者（`run-state.ts:71-96`、`processor.ts:508-519`、`sqlite.node.ts:1`）。
2. **桥**：20ms 写合并、4MB 有界丢新、worker 24 / SSE 上游 48 / SSE 客户端 8（`u0_capacity_params.py:84-160`）。
3. **主进程**：按会话 16ms 合并 + terminal 同会话优先；单通道 FIFO（`sessionStreamDelivery.ts:129-202`、`sessionStreamIpc.ts:225-240`）。
4. **IPC**：单通道顺序投递，无优先级（H6 第二通道 Δ≈0）。
5. **renderer**：文本有 rAF 合批；**树是每事件一次全树重建**（`ClusterTreeTrigger.tsx:806/950/1115`）；React 默认车道。
- 全局缺失：**无预算、无准入、无公平、无渲染级优先、无背压回报**。

## 3. 全局架构建议（四层）

| 层 | 目标架构 | 关键动作 |
|---|---|---|
| **Renderer** | 薄投影 + 小 N DOM / 大 N LOD+Canvas + 终态渲染级快车道 + rAF 合并 + 域隔离 + 纯计算 Worker 池 | 先画像；rAF；去 filter；视口裁剪；懒历史；终态独立 root；Worker 搬 VM build/history |
| **Main** | 单上游 + N 路多路复用（租户过滤/QoS）+ 全局合拍 + 多车道优先级 + 背压/准入 | 跨会话合拍；终态快车道；队列深度可观测；utilityProcess 卸 SSE/映射 |
| **Kernel** | 有界活跃集 + hot/warm/cold 保留/恢复 + 100+ 分片 + DB 批写 | 先测 0.9GB 边际；准入；快照/恢复；分片（需人类裁决） |
| **多实例** | 薄实例：共享 vite/预构建、无头测试档、确定性端口、全局调度器；可选一宿主多租户 | 桥多路复用、共享 vite、headless、端口预留、全局准入 |
| **内存** | 公式化预算 + 全局热池 + OOM 护栏 | 先只读记账；H_hot 保守 8–16；再启驱逐 |
| **GPU** | 仅大 N 绘制（>500 Canvas2D/WebGL2，>10k WebGPU） | 不做 GPU compute；布局/命中/聚合永远 CPU |

## 4. 分阶段路线

| 阶段 | 触发 | 动作 | 不做什么 |
|---|---|---|---|
| **R11（现在）** | 无条件 | 画像（Profiler+long-task）；rAF 合并；去/预烘焙 filter；合并导轨；视口裁剪；懒历史；终态独立 root；跨会话合拍；队列可观测 | 不为 2 节点上 Worker/GPU；不抬 64/160 |
| **R12（>100 subagent）** | 事件率/会话数上来 | Worker 池（VM build/history）；main utilityProcess；准入 + 有界活跃集；共享 vite / headless 测试档；确定性端口；桥单上游多路复用 | 不做 1000 并发承诺 |
| **R13（>500 空间视图）** | 产品确认刚性 | LOD/聚合 + Canvas2D/WebGL2 混合（DOM 留 HUD/卡片/语义镜像）；命中 CPU 索引 | 不做 GPU compute |
| **R14（>1000 累计）** | 人类明确目标 | 核 hot/warm/cold + 快照恢复 + 分片 + 全局调度器；renderer 只读薄投影 | 不承诺 1000 常驻；不靠加内存 |

## 5. 需人类拍板

- **D1**：>100/1000 subagent 是真实目标吗？（是 ⇒ 核分片/挂起恢复/准入是硬前提；否 ⇒ 不付这笔账）
- **D2**：≥500 节点空间视图是刚性需求吗？（是 ⇒ Canvas/WebGL 是使能前提；否 ⇒ 行视图 + 虚拟化即可）
- **D3**：300ms 是硬门禁还是人感目标？（人感 ⇒ 优先 p95/长任务；硬 ⇒ 可能需换范式）
- **D4**：内存门改公式 + 全局热池？（先测 0.9GB/subagent 边际常驻，再定 H）
- **D5**：多实例低后悔四件套（桥多路复用 / 共享 vite / headless 测试档 / 确定性端口）现在做吗？

## 6. 永久代价（不是纯收益）

- Worker：异步快照（seq+指纹）、双路径测试。
- Canvas：失去 DOM 语义/无障碍/测试锚点、双路径长期并存。
- 核分片：失去单核单真相；治理账本/GN-004 归因/对账需域感知（§4.11 奠基性权衡）。
- 多租户宿主：宿主崩=全部租户；隔离换共享。
- 内存墙：OOM 风险转移、缓存一致性、GC 调优脆弱。
- GPU：双渲染路径、驱动差异、确定性边界、像素基准不可移植。

## 7. 不做清单

React concurrent；SAB/WASM threads/off-heap/GC 旗标；GPU compute 算布局/聚合；先抬 64/160 再谈裁剪；多渲染进程解决单面板延迟；并行 SQLite 写；为"用满 CPU"盲目加 kernel 会话；H6 专用通道/flushSync/DOM-only/F6。

## 8. 双平面/双原核初步调研（2026-11-10）

- 委派：`ses_e3cd644a3ffeZnu5Wwe3Hfeg4b`（general，只读研究）。
- 结论摘要：唯一真相必要、单线程/单进程/单 DB 不必要；必要形态 = **每 session 单写者 + append-only + 去重 + fencing**。
- opencode 已是 **L3 热真相面**（`event_sequence`/`(aggregate_id,seq)` 唯一/`event_id` 去重/owner/Context Epoch/admit-promote）；P0 约 60–70% 是正式化已有能力。
- **F34**：A_main 可省 **20–40ms**；B_render 的 **170ms 是 React 提交**，不由真相面/预归约解决（store→commit 各 tier 165–184ms、与节点数不相关）。
- 双平面单独：p50 约 **320–345**，仍不过 300；叠加 renderer U1/U2+U4 才有 **250–300**（p95 结构 **>300**）。
- 大集群：0.9GB/subagent 是独立进程脚印；核 private **0.1273MB/session**；100 in-process 约 **7–246MB**；process-per-agent 不可行。
- 最大永久税：**两本账/双轨**（V1 legacy + session.next + Eureka anchors/U1/U3）；先定权威层级。
