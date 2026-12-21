# 面-B · 核心执行与事件链面 · face-spec（定形面，派生）

> **派生**：派生自 F702 v2.2 spec（§一价值判据 1/3、§三 FC1/FC3/FC4/FC5/FC2(B1/B3/B8/B9)、§七红线、§2.1 V 表、§十三-10）。

## 一、契约 7 项（P4 派生）

| 项 | 内容 |
|---|---|
| **角色 / 边界** | 面-B leader 门后落地事件/文本/读面/主进程消费/增量投影 + 执行引擎。**可写白名单**：`u0_http_bridge.py`(T-bridge)、`u0_kernel_adapter.py`(T-adapter)、`EurekaAgentService.ts`/`OpenCodeKernelManager.ts`(T-cherry-main)、`session/execution.py`(T-exec **全段** A2→B1→B3→B9→E2→B8)、`session/event_port.py`/`http_api.py`/`router.py`/`config.py`/`tool_intent.py`/`model_runner.py`、`aep/**`、`contracts/**`+`public/schema/**`（经 s0601）；门后承接 1-01b（launcher/OCM，OCM 已在白名单）。**禁写**：`session/builtin_tools.py`（面-C）、cherry-renderer 三文件 subagentState/sentinel/useChildSessions（面-D）、module12（面-E）、public 直改。 |
| **交付物** | E1 契约；新核 UI 文本可达；N=103 定向 busy 1.739ms/374B；catch_up≤350ms；无 4096 暗路；canonical 终态消费（D1–D5）；增量投影首可见 p50≤424.5ms；**工具轮无硬上限+安全阀（B1）**；lease active→released（B3）；`_sessions` 有界（B9）；默认给工具（B8，V5=A）。 |
| **消费者** | 面-D（渲染消费：消费 canonical terminal/busy 接口）、面-E（F1/F2/F4 测量、Baseline）、主线程（G2）、cherry 用户。 |
| **验收（面闭合判据）** | 原子全闭合 AND 接口按版本交付（canonical terminal / event_envelope / readmodel / capacity / 安全阀基线 / 深度-异步接口）。原子：FC1+FC3+FC4(D1–D5)+FC5+FC2(B1/B3/B8/B9)。 |
| **失败回退** | A1→50ms 轮询；A2→旧读路 compat（需人类确认）；A3/D5→旧 mapper+idle GetHistory；A4/E2→delta_sink=None；C1→全表 busy；C2→账本读；D1→旧 resolve（紧急）；B1→恢复上限；B3→仅 E12；B8→维持硬门（异常）；B9→不淘汰。 |
| **拓扑依赖** | 上游：门（面-A）+ E1（s0601）。面内：W2 单车道 A1→A2→C4b→A3→A5→A6；T-exec 全段 A2→B1→B3→B9→E2→B8（**面内，无跨面**）；W3 [P] 组；W4 D1–D5。跨面（仅接口，非写面）：面-C 的 B2 依赖本面 B1「安全阀基线」；面-D 的 D6/D8 依赖本面 canonical/busy。下游：面-D、面-E。 |
| **成本窗口** | 2-01 1.0 / 2-02 1.8 / 2-04 1.0 / 2-05(cherry-main) 0.8 / 2-06 0.6 / B1 0.5 / B3 0.2 / B8 0.2 / B9 0.2（活日，聚合）；单案 ≤120s、整轮 ≤300s、avail≥6144MB、RSS≤1GB，renderer 2048 例外需审批。 |

## 二、面不变量

- **INV-B-1（单一真相源）**：核真相权威；桥/UI 只投影；无 4096 暗路（D1 fail-closed）。
- **INV-B-2（canonical 终态唯一）**：canonical `session.status`/TX4 14 字段为本面终态唯一形状；两写路归一（A2=V1 已裁 A）。
- **INV-B-3（无写放大）**：E2 写放大 ≤ +10%，不产生 fencing。
- **INV-B-4（契约先行）**：E1 契约先于 E2/A4；delta 生命周期 started/delta/ended 幂等。
- **INV-B-5（execution 单写者）**：`session/execution.py` 全段（A2/B1/B3/B9/E2/B8）在本面内按 T-exec 固定序单写者串行，不与他面共享。
- **INV-B-6（B9 per-shard bound）**：`EUREKA_MAX_SESSIONS` 为**单分片**上限；全局总量 = 分片数 × 上限（每分片自界内存，**不引入跨分片全局锁**）；`0` = 关闭淘汰。消费者不得按「全局上限」语义校验。
- **INV-B-6（B9 上限 = per-shard bound，2026-11-26 残差 R-1 定稿）**：`EUREKA_MAX_SESSIONS`（`ExecConfig.max_sessions`，默认 2048）是**单个执行分片**内 `_sessions` 驻留会话数的上限——**不是**跨分片全局上限；**全局总量 = 分片数 × 上限**。每分片独立淘汰、只在插入点触发、超限批量降到低水位；**不得引入跨分片全局锁/全局计数器**（per-shard 自界内存即正确设计，本项不改淘汰实现）。`0` = 关闭淘汰（回退开关，仍为每实例单点开关）。判据：单分片连续建 >上限会话后 `resident ≤ 上限` 且确有淘汰；两独立分片合计可 > 单分片上限、≤ 分片数×上限（证据 `session/test_b9_per_shard_bound.py`）。
- **INV-B-7（读模型增量下界 + stub→merge，2026-11-26 残差 R-3/R-8 定稿）**：① 读面 `list_sessions(start=)` 以 `updated_at_ms` 为**含**下界（与 EAS 已发 `time_updated` 增量参数同义）返回「更新方向」子集，**不改**排序契约、**不改** `limit ≤ 200`、不做无界查询；不带 `start` 行为逐字不变。② 当 `part.text.started/delta` 先于 `message.assistant` 到达，projector 建 stub message，随后 `message.assistant` **必须合并到同一 message**（不产生重复行、不丢 text / 终态元数据）；契约由 `readmodel/test_readmodel.py` 的 RED+GREEN 钉死。

## 三、面闭合判据（FC(S_f) ∪ 面级）

- 原子：FC1（A1–A6/D5）+ FC3（C1–C3/C4b/C5）+ FC4 主线（D1–D5）+ FC5（E1–E2）+ FC2 的 B1/B3/B8/B9。
- 面级：**原子全闭合 AND 接口按版本交付（canonical terminal + event_envelope + readmodel + 安全阀基线）**。

## 四、面接口契约

| 接口 | 提供方 | 消费方 | 版本 / 冻结 |
|---|---|---|---|
| `event_envelope`（E1） | 面-B | 面-B（A6/C3）/ 面-D/面-E | V2 已批 MINOR，s0601 冻结 |
| canonical `session.status`（A2/A3/D5） | 面-B | 面-D（D6/D8）/ 面-E | R15 收口版本 |
| readmodel 契约（C2） | 面-B | 面-B（C1） | 模块内版本 |
| `run_start_seq`（C3） | 面-B | 面-B（C3） | additive（s0601） |
| busy（C1） | 面-B | 面-D（D8） | 定向 busy 接口（`TBD@gate`） |
| 安全阀基线（B1） | 面-B | 面-C（B2 前置）/ 面-E | 基线冻结（TBD@gate） |
| 深度/异步契约（B5/B6 产出，消费在面-C） | 面-C | 面-B（B8）/ 面-D | 若改 public limits → s0601 |
| 容量参数（C4a） | 面-A | 面-B（C4b） | `u0_capacity_params.py` 版本 |

## 五、面红线

- 不直改 `public/`（s0601+Geass）；契约令牌与代码令牌正交。
- 不重启共享核/桥；不按名清场；不抢 R15 写面。
- 不用固定 sleep / 加大超时兜底；不用短回复做流式 A/B。
- 不把 `BLOCKED/UNDECIDABLE` 写成 PASS/0；不跨窗比较。
- 同文件严格串行（25 令牌固定序）；不伪并行。

## 六、面人裁点（真 `[V]`）

- **E1 契约 s0601**（V2 已批 MINOR，落盘走 s0601+Geass）。
- **A6 错误契约 / C3 additive 的 s0601**（E1 伞下）——落盘走 s0601+Geass。
- **A2 若触 public schema**（V1=A 已裁，若动 public 走 s0601）。
- **C4a 容量墙阈值**（V9 已裁；执行撞硬件上限的墙阈值需人裁）。
- **B2（面-C）事故暂停 shell 的跨面确认**（若触发，面 leader 升级）。

## 七、三段交接（强制）

- **(1) 工程过程**：派生自 spec §三+topology §三/四/五/六+tasks §一/三+checklist §二。
- **(2) 交接状态**：**`已闭合`（人类签收 2026-11-26）**。原子 FC1+FC3+FC4(D1–D5)+FC5+FC2(B1/B3/B8/B9) 全达；接口按版本交付（`event_envelope` 1.1.0 / `sse_error_frame` 1.0.0 / canonical terminal 14 字段 / readmodel 0.1.1 / 安全阀基线 `sv-baseline-v1`）。
- **(3) 最终结果**：契约 7 项+不变量+判据+接口+红线+人裁点在案；**随签残差** = R-9 纯长写放大（按工作负载判据、纯长单列）、R-4-c 真核冷首调 ≈602ms（待裁是否暖核）、R-14 移交面-E F1、资源门偏离口径（laneF 轻量探针 `avail<6144`）。接续 = 面-D/面-E 消费本面接口。

## 八、变更区（append-only）

> v0（2026-11-24）：派生首版。
> v1（2026-11-24）：5 面重构——execution.py 全段（B1/B3/B8/B9）并入本面；D6/D7/D8 移出至面-D；新增 INV-B-5。
> v2（2026-11-26）：**已闭合（人类签收）**——三段交接更新；补 `INV-B-6`（B9 为 per-shard bound，见 face-spec §二 增补）；接口 5/5 交付；残差随签清单见 `face-tasks.md §八 v24`。
> v2（2026-11-26）：残差收尾（laneB）——新增 INV-B-6（B9 上限 = per-shard bound；不引入跨分片全局锁；不改淘汰实现）与 INV-B-7（读模型 `start=` 增量下界 + stub→merge 契约）。R-3/R-8/R-1 三条残差定稿。
