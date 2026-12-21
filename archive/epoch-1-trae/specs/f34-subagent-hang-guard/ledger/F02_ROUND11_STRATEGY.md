# F02-ROUND11 战略研判（R10 后 · 主线程/GPU/内存三线独立调研综合）

> 性质：分析研判 + 决策建议；非代码变更档。基于 R10 报告 + 三份独立只读调研（2026-11-10）。
> 口径：绝对毫秒不可跨环境比较；只读结构与配对 A/B。不宣称 <300ms / f34 闭合。

## 0. 三份独立调研台账（rules-7-a）

| WP | 主题 | subagent_type | actual_agent_id (task_id) | 状态 |
|---|---|---|---|---|
| R-A | 渲染主线程单线程与并行化 | general | `ses_e3d999677ffeTCGHVZ4lVj8Grl` | 已完成 |
| R-B | GPU 充分利用（非仅绘图） | general | `ses_e3d998877ffeJh5NjvsGTZtwj2` | 已完成 |
| R-C | 内存利用与整体调度收益 | general | `ses_e3d997d1effexWjjY4E96pZbBr` | 已完成 |

> 拓扑说明：三个 WP 均为**独立只读研究**、无共享写面；主线程持统一评估口径，三叶直派、结果回主线程综合；无组级产物，故不设中层语义层（rules-7-b §三）。

## 1. 三份调研的硬结论

| 线 | 结论 | 关键证据 |
|---|---|---|
| 主线程 | **单线程不可移除**（run-to-completion + DOM 不可重入，规范级）。只能"搬走计算 / 做薄提交"。React 并发/时间切片**已证伪**且与同帧契约冲突 | `ClusterTreeTrigger.tsx:806/950` 逐事件全树重建；`CubeNode.tsx:619` 每节点 filter；`ClusterTreeCanvas.tsx:1169` 无虚拟化；`ClusterTreeArchive.tsx:28` 160 断崖 |
| GPU | **不是"把 2 个节点画更快"，而是"解锁 160+ 的空间视图"**。GPU compute（布局/聚合）在本工程 1–2ms CPU 量级，搬 GPU 净亏且破坏逐值确定性 | layout p95 1.37ms@5000；VM build p95 27.12ms@5000；1.27MiB/VM（`f27/wp-f/bench.json`）；无任何 GPU 代码（绿地） |
| 内存 | **不是延迟主因**；最高价值是**可用性/调度吞吐**（renderer OOM → 级联杀核 → 全部在飞 subagent 作废）。真正规模内存瓶颈在核侧 ~0.9GB/subagent | renderer 357MB private/414MB WS；dev 实例 2.6GB；`useChildSessions.ts:34` 64 上限；`useClusterTurnHistory.ts:18` 20 份深冻结快照 |

## 2. 综合判断（五条）

1. **R10 已证明当前架构的上限**：p50 363（gap 63）、commit 170、p95 757/帧段 p95 441；继续 memo/稳定引用边际≈0（P1/P3 已证伪）。
2. **仍有"便宜的 struct 改动"**（低后悔，R11 必做）：rAF 合并全树重建、去/预烘焙每节点 filter、合并导轨、视口裁剪、历史懒构建、流式增量、最小终态 patch、纯计算 Worker 化。
3. **贵的范式切换（DOM→Canvas/WebGL/WebGPU）是"大规模空间视图"的使能前提，不是 2 节点的提速药**；由产品对"≥500 节点空间视图"的刚性需求裁决。
4. **GPU compute / SAB / WASM threads / off-heap / GC 调优**：当前负载下负 ROI 或永久代价过高，不做；布局/命中/聚合永远留 CPU。
5. **内存不是本支线决胜杠杆**：做 P0 可观测 + 每根缓存淘汰 + 生产构建；真正的规模内存账在核侧 subagent 保留策略。

## 3. 决策门（需人类拍板）

- **D1 大规模空间视图**：是否把"≥500 节点仍可空间可视"列为刚性需求？
  - 是 → 规划 Canvas2D/WebGL2 混合（先 >500，>10k 再 WebGPU），预算永久代价（无障碍/测试判据/双路径/确定性边界）。
  - 否 → 保持 DOM，只做 R11 便宜项；接受 160 断崖走行视图。
- **D2 300ms 性质**：是硬门禁还是人感目标？
  - 硬门禁 → 必须压 commit + 治 p95；Canvas 可能成为前提。
  - 人感 → 优先 p95/长任务，而非继续抠 p50。
- **D3 内存投入**：是否以"避免 OOM 整实例报废"为第一优先？
  - 是 → P0 可观测 + 自愈（先只告警）；否则不投 GC/SAB/off-heap。

## 4. R11 建议（低后悔优先，与大决策解耦）

1. **先画像（强制前置）**：React Profiler + long-task observer；拆 170ms commit 成分与 441ms 忙碌窗口内容；实测 300/500/800 节点 DOM 帧时间。
2. **P0 便宜项**：rAF 合并 `setStateTick`/全树重建；去/预烘焙 filter；合并导轨；iso 视口裁剪；历史懒构建；流式增量。
3. **最小终态 patch**：选择性订阅/子树 memo；**不要** naive `useSyncExternalStore`（R10 P1 双提交 +121ms）。
4. **Worker 化纯计算**：先搬 **VM build（27ms@5000）/树构建**；布局（1.37ms）不必搬；快照带 seq + 输入指纹。
5. **A_main 只小修**：P4 已见效；轮询 50→20 仅尾巴；utilityProcess/worker_threads 不解决 renderer commit。
6. **口径修正**：441ms 是"帧→renderer 段 p95"（忙碌窗口），不是 single 总 p95（757ms）；引用必带档位。

## 5. 不做清单（避免重蹈）

- React concurrent / `startTransition` 全局化（已证伪 + 同帧契约冲突）。
- SAB / WASM threads / off-heap / V8 GC 旗标（永久代价高、当前无负载）。
- GPU compute 算布局/聚合/命中（负 ROI + 破坏确定性）。
- 先抬 64/160 上限再谈裁剪（会先炸 B_render）。
- 多渲染进程 / 独立 renderer（除非 OOM 复发或多面板同屏）。
- H6 专用通道 / flushSync / DOM-only fastpath / F6（R9 已证伪或人类否决）。
