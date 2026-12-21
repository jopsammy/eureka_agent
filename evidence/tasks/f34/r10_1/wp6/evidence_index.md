# R10.1 · WP6 证据索引（输入包每条 → 上游文件 / 字段 / 复算命令）

> **身份**：WP6 叶执行者（general）｜Group lead = 上游 S5 权威代表｜写面 = `test_reports/f34/r10_1/wp6/**`。
> **性质**：**聚合索引，不新增测量**。本文件把 `R11_INPUT_PACKAGE.md` 的每个结论/数字回链到 `wp1`–`wp5` 的原文、字段或代码行，并给只读复算命令。
> **WP6 本轮只做了**：读上游 5 份 report + 5 份 evidence_index + `bill_matrix.json` + 3 个 evidence JSON + 逐字比对；**未执行**复算脚本、未起实例、未新增测量。
> **日期**：2026-11-10。

---

## 0. 证据源总表（上游）

| WP | 报告 | 证据索引 | 机器证据 / 产物 | 覆盖问题 |
|---|---|---|---|---|
| WP1 | `wp1/report.md` | `wp1/evidence_index.md` | `wp1/evidence_stats.json`；`wp1/f40_green|red/**` | Q1 主线程成分 / Q2 Amdahl |
| WP2 | `wp2/report.md` | `wp2/evidence_index.md` | `evidence/tier_metrics.json`、`evidence/derived_models.json` | Q3 排队/调度 |
| WP3 | `wp3/report.md` | `wp3/evidence_index.md` | `evidence/env_snapshot.json`、`derived_models.json` | Q4 多实例 |
| WP4 | `wp4/report.md` | `wp4/evidence_index.md` | `wp4/evidence/wp4_memory_model.json`、`judgment_matrix.md`、`f40_adapter/**` | Q5 内存 / 100 subagent |
| WP5 | `wp5/report.md` | `wp5/evidence_index.md` | `wp5/bill_matrix.json` | Q6 复用 / Q7 永久账单 |
| 共用 | — | — | `evidence/{tier_metrics,derived_models,env_snapshot}.json`；`evidence/{env,models,tiers}_{green,red_first}.txt` | 基线/派生/环境 |

---

## 1. 输入包 §1–§14 → 上游映射

### §1 执行摘要

| 输入包结论 | 上游 |
|---|---|
| 瓶颈搬到 store→commit/排队；frame→renderer 4.8ms | WP1 §1.1/§1.3；WP2 §0/§1；`tier_metrics.tiers.single` |
| 300ms 投影 250–300 / p95 380–520；双口径 | WP2 §3.9；`derived_models.projection_300ms`；本包 §10 |
| Worker N_node=100 上界 10.643ms/2.93% | WP1 §2.1/§2.2；`derived_models.amdahl.100` |
| 100 subagent in-process + 薄投影 + hot/cold + 准入；0.9GB 纠偏 | WP4 §1/§7；WP3 H5；`derived_models.memory.correction_0_9gb` |
| 纯收益优先序 / 永久税 Top3 | WP5 §2.1/§3/§4；`wp5/bill_matrix.json` |
| 推荐 B | WP2 §3.9；WP3 §5.3；WP4 §7；WP5 §3（本包 §5/§11 为归纳） |

### §2 实测基线表

| 输入包字段 | 上游文件 / 字段 | 标注 | 复算命令（只读） |
|---|---|---|---|
| p50 363.4 / p95 757.1 | `evidence/tier_metrics.json → tiers.single.D_total_click` | `[实测]` | `python -c "import json;d=json.load(open(r'test_reports/f34/r10_1/evidence/tier_metrics.json',encoding='utf-8'));print(d['tiers']['single']['D_total_click'])"` |
| 分段 A_main 119.0 / B_render 231.4 / frame→stream 4.8 / stream→store 2.4 / store→commit 170.4 / commit→DOM 48.4；D_abort 52.7；click+pre 17.8 | `derived_models.json → base_single.segments`；WP1 §1.1（D_abort）；`stats_round10`（上游） | `[实测]` | `python -c "import json;d=json.load(open(r'test_reports/f34/r10_1/evidence/derived_models.json',encoding='utf-8'));print(d['base_single']['segments'])"` |
| 加性误差 0.0ms（n=21） | WP1 §1.1；`wp1/evidence_stats.json → q1_single_segments.identity_max_abs_err_ms` | `[实测]` | WP1 适配器（§4 命令） |
| 七 tier 表 | `tier_metrics.json → tiers.*`；WP2 §1.2 | `[实测]` | `python test_reports/f34/r10_1/scripts/recompute_tiers.py` |
| CPU 累计秒（核 9624.7 / 桥 1115.9 / agent 20141.7·56.4·3137.8） | `evidence/env_snapshot.json → processes.*.cpu_s` | `[实测快照]` | 读 JSON（命令同上换 `env_snapshot.json`） |
| 内存 WS/private；avail 14020 / total 28357 | `env_snapshot.json → memory/processes`；`derived_models.memory.measured_now` | `[实测]` | `python -c "import json;d=json.load(open(r'test_reports/f34/r10_1/evidence/env_snapshot.json',encoding='utf-8'));print(d['memory']);print(d['self_check'])"` |
| N=10/50/100 的 p50/p95/事件率/队列/GC | **无**（WP1 §1.4、WP2 §6 U2/U5、WP4 §8 均标 UNMEASURED） | `[UNMEASURED]` | 测量方案见输入包 §2.3 |
| 事件率/队列/GC/CPU 利用率/GPU | 无 | `[UNMEASURED]` | 输入包 §2.3 |

### §3 工作成分 + Amdahl

| 输入包结论 | 上游 |
|---|---|
| store 写 0.0ms；纯计算 ≤0.3ms；未分类 110–160ms | WP1 §1.2；`tier_metrics.tiers.single.store_apply`；`derived_models.amdahl` |
| P1 −17.2 / +158.9 / +121.4（t=5.02，0/7）；P2 −10.6（t=−0.80）；P3 −0.2 | `tier_metrics.ab_paired.facts/skip/stable`；WP1 §1.2；WP2 §4 |
| r(s2c,mutation)=−0.76；七 tier s2c 165.6–183.8 | WP1 §1.2；`wp1/evidence_stats.q1_correlations`、`q1_tier_segments` |
| 441ms 忙碌块归因（5/21；慢样本 s2c 148.1 vs 174.7） | WP1 §1.3；`evidence_stats.q1_tail_*` | `[实测/推断]` |
| Amdahl N_node=1…5000 | WP1 §2.1；`wp1/evidence_stats.q2_amdahl`；`derived_models.amdahl`；f27 `bench.json`（N=500/2000/5000 锚点） |
| 不可搬清单 / Worker 阈值 N≳500–1000 | WP1 §2.3/§2.4 |

**复算（WP1）**：

```powershell
python test_reports\_harness\test_entry_adapter.py --script test_reports/f34/r10_1/wp1/analyze_wp1.py --cwd D:\eureka_agent --case-id wp1_green --evidence-dir test_reports/f34/r10_1/wp1/f40_green --case-timeout-s 120 --whole-timeout-s 120
python test_reports\_harness\test_entry_adapter.py --script test_reports/f34/r10_1/wp1/analyze_wp1.py --cwd D:\eureka_agent --case-id wp1_red_first --script-arg --red --evidence-dir test_reports/f34/r10_1/wp1/f40_red --case-timeout-s 120 --whole-timeout-s 120
```

### §4 排队图 + S1–S12

| 输入包 | 上游 |
|---|---|
| 三层五跳图 | WP2 §1（逐跳代码行）；代码事实索引见本文 §3 |
| S1–S12 | WP2 §2 全表；S1–S12 的证据映射见 `wp2/evidence_index.md §三` |
| 因果链 | WP2 §2.1 |

### §5 候选架构 A/B/C

| 输入包 | 上游 |
|---|---|
| A 保守（U17a+U15+U4+U11+U9+U8 单上游） | WP5 §3 纯收益优先清单；WP2 C3/C5；WP3 B/D/A |
| B 均衡（+U1/U2/U4、U14、最小 U6） | WP2 §3 C1–C4/§3.9；WP4 §7；WP5 §2.1/§3 |
| C 激进（+U6 完整、U5、U8 完整、U13） | WP2 C5/C6；WP3 E/A/G；WP5 §4 |
| 预期 p50/p95 区间 | WP2 §3/§3.9；`derived_models.projection_300ms` |
| 永久账单 | WP5 §2.2/§2.3；`wp5/bill_matrix.json` |

### §6 多实例 + 8G/16G

| 输入包 | 上游 |
|---|---|
| H1–H13 | WP3 §3 全表 |
| MI-A…MI-G | WP3 §5.1/§5.2 |
| 8G/16G 模型 1（WS） | WP3 §6.1/§6.2；`derived_models.memory.sensitivity_ws` |
| 8G/16G 模型 2（commit/4G） | WP4 §2.1/§4/§5.2/§5.3；`wp4/evidence/wp4_memory_model.json` |
| 公平性 | WP3 §4.3/§6.4 |
| 故障事件 | WP3 §4.2；`OFFSET_REGISTRY.md:90-95,48,58-59` |

**复算（WP4）**：

```powershell
python test_reports/f34/r10_1/wp4/scripts/wp4_memory_analysis.py
python test_reports/f34/r10_1/wp4/scripts/wp4_memory_analysis.py --red
python test_reports/_harness/test_entry_adapter.py --script test_reports/f34/r10_1/wp4/scripts/wp4_memory_analysis.py --case-timeout-s 120 --whole-timeout-s 120 --evidence-dir test_reports/f34/r10_1/wp4/evidence/f40_adapter
```

> 注意：green 会写 `wp4/evidence/**`；复核时请在副本/只读上下文使用，避免覆盖上游证据。

### §7 内存公式 / H_hot / OOM / 100

| 输入包 | 上游 |
|---|---|
| 0.9GB 纠偏 / 0.1273MB / 94.9× / 128.1–254.8GB | WP4 §1.1/§1.2；WP3 H5/C11；`derived_models.memory.correction_0_9gb` |
| 修正公式 / 基座 / 2281.7MB | WP4 §2.1；`wp4_memory_model.json`（formula/cap_4g） |
| m_session 区间（0.071–2.46 / 36.38 / 20 规划） | WP4 §3.2；`wp4/evidence_index.md §5` |
| H_hot 32/64/128；4G 天花板 115/63 | WP4 §4/§5.2 |
| OOM 70/85/92% | WP4 §6 |
| 100 架构（in-process/L0–L3/hot-warm-cold/事件率） | WP4 §7.1–§7.6 |
| 100 resident vs 100 concurrent 冲突 | WP3 §6.3 vs WP4 §7.1（见 §5 冲突登记） |

### §8 跨支线复用

| 输入包 | 上游 |
|---|---|
| I1–I5 | WP5 §1.2 |
| 暴露形态/契约变更 | WP5 §1.3；`public/schema/blackbox/*`；`ChildSessionCoordinator.ts` |
| X1–X8 | WP5 §1.4；`wp5/bill_matrix.json → f02_only_do_not_generalize` |
| 未触达矩阵 | WP5 §1.5 |

### §9 永久账单

| 输入包 | 上游 |
|---|---|
| U1–U17 九维表 | WP5 §2.1/§2.2/§2.3；`wp5/bill_matrix.json → candidates[*].dims`（九维原文） |
| 支付意愿 | plan §8；WP5 §2.4 |
| 人类裁决 Top3 + 术语张力 | WP5 §4；`bill_matrix.json → human_decisions_required` |

### §10 300ms

| 输入包 | 上游 |
|---|---|
| 缺口 63.4ms | 363.4 − 300（由 `tier_metrics` 实测值计算） |
| L1–L5 / [229.4,328.4] / p50_300_possible_but_unproven | `derived_models.projection_300ms`；WP2 §3.9 |
| C1+C2 / +C3 / +C4 组合 | WP2 §3.9 |
| p95 不可能 <300；残余 = 排队 | WP2 §3.9 + §2；`derived_models.projection_300ms.residual_note` |
| Canvas 不做 | plan C2/D2；WP5 §2.4/§6.7 |

### §11 推荐 + 阶段 + 验收 + 决策门

| 输入包 | 上游 |
|---|---|
| 推荐 B / 阶段 A→B→C | 本包归纳（依据 WP2 §3.9、WP3 §5.3、WP4 §7、WP5 §3） |
| 验收三轨 | 本包建议（阈值引 WP2 §3.9）；D3 待裁 |
| D1–D7 | plan §13/§16；WP3 §8；WP4 §8；WP5 §4 |

### §12 不做清单

| 输入包 | 上游 |
|---|---|
| §14 反模式 1–10 | plan §14 |
| U7/U12/U16/U3 独立形态 | WP2 C7、WP3 F/G、WP1 §2、WP5 §2.1/§3 |
| X1–X8 | WP5 §1.4/§6.7 |
| Canvas/1000/naive store/抬上限 | plan C2/D1/§14-3/§14-4；WP2 §4 |

### §13 证据索引

本文件；输入包 §13 的 5 个命令为最常用入口。

### §14 诚实边界

| 输入包 | 上游 |
|---|---|
| 实测/推断/未测总表 | WP1 §1.4/§2.5；WP2 §6；WP3 §8；WP4 §8；WP5 §6 |
| 不能决定项 | WP1 §4；WP2 §6 U1–U8；WP3 §8 U1–U9；WP4 §8；WP5 §6-6 |
| 冲突 K1–K8 | 见本文件 §5 |

---

## 2. 关键数字 → 证据（可逐条抽查）

| 数字 | 值 | 标注 | 上游定位 | 复算 |
|---|---:|---|---|---|
| 基线 p50/p95 | 363.4 / 757.1 | `[实测]` | `tier_metrics.tiers.single.D_total_click` | §1 命令 |
| store→commit | 170.4（p95 185.8） | `[实测]` | `derived_models.base_single.segments`；WP1 §1.1 | §1 命令 |
| store→commit 占投影面 | 47.8% | `[实测/派生]` | `derived_models.base_single.commit_share_of_D_proj_pct` | 读键 |
| commit→DOM | 48.4（p95 407.7） | `[实测]` | 同上；WP1 §1.1 | 读键 |
| p95−p50（single） | 393.7 | `[实测]` | WP2 §1.2/N4 | 相减 |
| mutation p50/p95；DOM | 685/1111；2 | `[实测]` | `tier_metrics.tiers.single` | 读键 |
| P1 D_total | +121.4（t=5.02，0/7） | `[实测]` | `tier_metrics.ab_paired.facts` | 读键 |
| P2 / P3 | −10.6（t=−0.80）/ −0.2 | `[实测]` | `ab_paired.skip/stable` | 读键 |
| P4 mirror | D_total −64.7；frame_to_stream −378.1（t=−7.34，7/0）；s2c +13.9 | `[实测]` | `ab_paired.mirror` | 读键 |
| Amdahl N_node=100 | 10.643ms / 2.93% / 1.030× | `[推断]` | WP1 §2.1；`derived_models.amdahl.100` | WP1 适配器 |
| 300ms 缺口 | 63.4 | 派生 | 363.4−300 | 手算 |
| p50 全杠杆带 | [328.4, 229.4] | `[推断]` | `derived_models.projection_300ms` | 读键 |
| C1+C2 / +C3 / +C4 p50 | 300–330 / 280–315 / 250–300 | `[推断]` | WP2 §3.9 | 读表 |
| C1+C2 / +C3 / +C4 p95 | 480–600 / 430–560 / 380–520 | `[推断]` | WP2 §3.9 | 读表 |
| 核 WS/priv | 321.9 / 971.6 | `[实测]` | `env_snapshot.processes["20004"]`；`derived_models.memory.measured_now` | 读 JSON |
| 桥 WS/priv | 5.4 / 76.5 | `[实测]` | `processes["3084"]` | 读 JSON |
| Cherry 树 WS/priv | 367.3 / 1107.3 | `[实测]` | `derived_models.memory.measured_now` | 读 JSON |
| agent 进程 WS/priv | 923.2–1456.4 / 1312.0–2609.2 | `[实测]` | `env_snapshot.processes`；`derived_models.memory.measured_now.agent_processes` | 读 JSON |
| avail / total | 14020 / 28357 | `[实测]` | `env_snapshot.memory` | 读 JSON |
| DB | 1235.9MB / 7634 / 2532 / 29282 / 81369 / max children 72 | `[实测]` | `env_snapshot.kernel_db` | K10（WP3 §3） |
| 0.9GB 矛盾 | 94.9×；7.6×；0.1273MB/session | `[实测÷推导]` | WP4 §1.2；`wp4/evidence_index.md §5` | `92160/971.6`；`971.6/7634` |
| m_session 区间 | 0.071–2.46 / 36.38 / 20（规划） | `[推断]` | WP4 §3.2 | 读 `wp4_memory_model.json` |
| 4G 会话预算 | 2306MB → 115 @20MB / 63 @36.38MB | `[推断]` | WP4 §5.2 | `4096/1.2−1107.3` |
| SSE 客户端 / worker / SSE 上游 / HTTP / backlog | 8 / 24 / 48 / 32 / 128 | `[代码事实]` | `u0_capacity_params.py:84,93,97,105,141` | WP3 K4 |
| 事件率模型（100 active） | 200–1000/s；renderer ≤60/s | `[推断]` | WP4 §7.5 | 读表 |

---

## 3. 代码事实索引（按需 `Select-String` 复核）

| # | 事实 | 文件:行 | 上游 |
|---|---|---|---|
| C1 | 桥 delta 可丢 / terminal 直通保序 | `modules/模块0_核适配层/u0_http_bridge.py:1982,1995,2002` | WP2 C1 |
| C2 | 桥投放分流 | `u0_http_bridge.py:4743,4764-4767` | WP2 C2 |
| C3 | 桥只有 2 个 delta 类型 | `u0_http_bridge.py:1969-1977` | WP2 C3 |
| C4 | 容量单点：20ms/4MB/SSE 8/500ms/worker 24/HTTP 32/backlog 128 | `u0_capacity_params.py:84,93,97,105,119,125,141,149` | WP2 C4；WP3 C6/C7 |
| C5 | 主进程总线 per-session 同步扇出、无订阅者即丢 | `.../channels/SessionStreamBus.ts:77,85,112` | WP2 C5 |
| C6 | 16ms 合帧 / 2000 上限 / terminal 优先 | `.../channels/sessionStreamDelivery.ts:3,4,125,170-198` | WP2 C6 |
| C7 | 2000 只提前 flush，不下压 | `sessionStreamDelivery.ts:166-175` | WP2 C7 |
| C8 | terminal 专用通道默认 OFF（实测无收益） | `.../subagent/terminalFrameChannel.ts:52-59` | WP2 C8 |
| C9 | IPC 单通道 | `.../channels/sessionStreamIpc.ts:228`；`preload/index.ts:977` | WP2 C9 |
| C10 | renderer 只按 sessionId 过滤（无 lane） | `.../hooks/agents/useSessionStream.ts:31-34` | WP2 C10 |
| C11 | 块级 rAF + 150ms + 每 5 次强制 | `.../store/thunk/messageThunk.ts:970,992,1011-1019` | WP2 C11 |
| C12 | 集群树双订阅 | `ClusterTreeTrigger.tsx:893-902` | WP2 C12 |
| C13 | 每变化重建 vm + layout | `ClusterTreeTrigger.tsx:1433-1459,1507` | WP2 C13 |
| C14 | 20 份历史重算 | `ClusterTreeTrigger.tsx:1530-1555`；`useClusterTurnHistory.ts:20,41-52` | WP2 C14 |
| C15 | 1.5s×N 轮询 | `ClusterTreeTrigger.tsx:1277-1286,1310` | WP2 C15 |
| C16 | 委派区 60ms 去抖 + BFS ≤64 | `useChildSessions.ts:30,55-103,219-222` | WP2 C16 |
| C17 | 桥 counters 完整；主/渲染段无 | `u0_http_bridge.py:5129-5146`；`sessionStreamDelivery.ts:220` | WP2 C17；WP5 E4 |
| C18 | P1 已证伪 | `f02OptimizationSwitches.ts:19-23` | WP2 C18 |
| C19 | P2/P3 已回滚 | `f02OptimizationSwitches.ts:25-35` | WP2 C19 |
| C20 | 每客户端一条上游；事件全局透传 | `u0_http_bridge.py:4582,4686`（均 `_sse_flow` 内）；`:4520-4523` | WP3 C3/C4；WP5 E5 |
| C21 | 单全局 loop | `u0_http_bridge.py:261-283` | WP3 C5 |
| C22 | SSE 池 8 + 503 | `u0_capacity_params.py:138-141`；`u0_http_bridge.py:4557-4576,5328` | WP3 C6 |
| C23 | 治理单文件路径 | `u0_mode_control.py:66-68` | WP3 C15 |
| C24 | 主进程 pendingCount 已存在 | `sessionStreamDelivery.ts:220` | WP5 E4 |
| C25 | blackbox 已有 droppedCount/pendingCount/droppedTransitions | `public/schema/blackbox/snapshot.schema.json:96,149,392` | WP5 E3 |

**复核命令样例**：

```powershell
Select-String -Path 'D:\eureka_agent\modules\模块0_核适配层\u0_http_bridge.py' -Pattern 'connect_event_stream\(\)|事件一律全局透传|_DroppingQueue|put_delta|put_terminal'
Select-String -Path 'D:\eureka_agent\modules\模块0_核适配层\u0_capacity_params.py' -Pattern 'BRIDGE_SSE_CLIENT_MAX|BRIDGE_MAX_WORKERS|SSE_MAX_CONNECTIONS|HTTP_MAX_CONNECTIONS|BRIDGE_LISTEN_BACKLOG'
Select-String -Path 'D:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\channels\sessionStreamDelivery.ts' -Pattern 'DEFAULT_STREAM_DELTA_FLUSH_MS|DEFAULT_MAX_PENDING_CHUNKS|pendingBySession|timerBySession|pendingCount'
Select-String -Path 'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\subagent\terminalFrameChannel.ts' -Pattern '默认 OFF|isTerminalDedicatedChannelEnabled'
```

---

## 4. 未测项 → R11 测量方案（索引）

| 未测项 | 上游标记 | 测量方案（本包 §2.3 / 上游） |
|---|---|---|
| N_session=10/50/100 p50/p95/分段 | WP1 §1.4；WP2 §6；WP4 §8 | synthetic/replay 100 路；小规模 live 递进；F40；≤120s/案 |
| CPU/GPU 利用率 | WP3 §8 U4；WP4 §8 | 逐进程 CPU 采样 + GPU 帧时间 |
| 事件率 | WP2 U5；WP3 U3；WP4 §7.5 | 桥 `/healthz bridgeCounters` + 核 `/event` + pendingCount |
| 队列深度 | WP2 U2；WP5 §6-6 | `pendingCount(sessionId)` + renderer ack（U15 落地后） |
| GC | WP1 §1.3/§4 | Chrome trace `v8.gc` + `performance.memory` |
| 170ms 内部四段 | WP1 §1.4 | longtask + mark/measure + Profiler；误差 ≤5% |
| 441ms 忙碌块成分 | WP1 §1.3/§4 | 有/无流式两臂 longtask + GC trace |
| m_session | WP4 §3.1 | 隔离核 + synthetic；F40 + 红先证；commit/WS 分开报 |
| N_instance live / 第 9 条 503 / 公平性 | WP3 §8 U1/U3/U5 | offset 实例 + 风暴 A/B；bridgeCounters；串行启动 |
| 100 live / 100 concurrent | WP3 U7；WP4 §7.6 | replay 优先；真 live 需人类批准 + 16G+/avail≥8G |
| 4G 上限执行效力 | WP4 §8 | 准入+水位实现后 live |
| Worker clone/roundtrip | WP1 §2.3-10 | Worker 原型 A/B |
| 长任务阈值 | 本包 §10.6 | longtask 首轮标定后冻结 |

---

## 5. 冲突登记（与输入包 §14.4 对应）

| # | 冲突 | A 侧 | B 侧 | 处置 |
|---|---|---|---|---|
| K1 | N 口径 | WP1 Amdahl N=**节点数** | §9 基线 N=**会话/子代理** | 输入包 §0.1 分列；不外推 |
| K2 | U2 分类 | WP2「纯收益为主」 | WP5「条件收益」 | 并列；收益不变，分类待组 lead/人类定 |
| K3 | 8G/16G 结论 | WP3 WS+共享核桥（8G 可 2 浅隔离） | WP4 commit+4G cap（8G 2 UI 仅 8 hot 也 TIGHT） | 基座不同；待 D4；不合并 |
| K4 | 16G 100 concurrent | WP3 不可行 | WP4 内存可行（9739MB）但 CPU 未测 | 待 R11 实测；不判红绿 |
| K5 | m_session | 规划值 20MB | 区间 0.071–2.46MB / 重尾 36.38MB | 20MB 是规划值；H_hot 随实测回填 |
| K6 | 核热池 | plan §8 愿付项 | 四线无对应候选；WP4 是会话热池 | 术语澄清（decision_gates 第 5 项） |
| K7 | 4G 口径 | 约束只写 4G | RSS vs commit 未定 | 待裁；WP4 建议 commit |
| K8 | 今日 dev 内存 | AGENTS §4.16 历史 2.6GB | 今日 5173/9333 空；UI 367.3/1107.3 | 2.6GB 未复测；勿混用 |
| K9 | private 估算系数 | WP3 8G full SI 用 WS×1.7 | WP4 实测 Cherry private/WS≈3.0× | WP3 full SI private 可能偏乐观；以 D4 口径 + 实测为准 |

---

## 6. 器械自检（5 处回链，数值逐字核对）

> 本会话**已直读**以下上游 JSON 原文/报告字段，非转述摘要。回链编号与输入包 §15.2 一致。

| # | 输入包引用 | 上游字段值（本会话读到的数值） | 结论 |
|---|---|---|---|
| 1 | `363.4 / 757.1` | `tier_metrics.json.tiers.single.D_total_click` → `p50=363.4`、`p95=757.1` | ✅ |
| 2 | `170.4 / 48.4 / 231.4` | `derived_models.json.base_single.segments` → `store_to_commit=170.4`、`commit_to_dom=48.4`、`B_render=231.4` | ✅ |
| 3 | `10.643ms / 2.93% / 1.030×` | `derived_models.json.amdahl["100"]` → `offloadable_total_ms=10.643`、`fraction_of_363ms=0.0293`、`max_speedup_if_infinite_workers=1.03` | ✅ |
| 4 | `94.9× / 0.1273MB` | WP4 §1.2：`971.6/7634 = 0.1273MB/session`、`92160/971.6 = 94.9×`；`wp4/evidence_index.md §5` 同值 | ✅ |
| 5 | `SSE 8 / 每客户端一条上游` | WP3 H1（`BRIDGE_SSE_CLIENT_MAX=8`）；WP5 §5 自检：`connect_event_stream()` 命中 `4582/4686` 均在 `_sse_flow` | ✅ |

**器械边界（诚实）**：
- 5/5 回链成立，只证明**本包没有脱离上游**，不证明上游结论本身正确；上游 `[推断]` 仍需 R11 A/B。
- 未逐行审计 WP2/WP3 引用的全部代码行；仅复核了 WP5 已抽查的 3 处 + 本包 5 处引用。
- WP6 **未执行**任何复算脚本/测试；文中命令是给 R11/复核者的只读入口。
- 仓库当前无初始提交（`git status` 全 untracked）；WP6 只写 `wp6/**`，未触碰产品/核/`public/`/AGENTS。

---

## 7. 诚实边界（本索引的限度）

1. **无新测量**：全部 `[实测]` 转引上游 JSON/报告；`[推断]`/`[UNMEASURED]` 保持上游标注，未升级。
2. **未做 live**：未起 dev、未重启共享核/桥、未跑 F40；时间/资源墙未触发（因无装置运行）。
3. **跨支线全部未触达**：f37/f39/f27/blackbox/模块8/10/12/共享桥 owner 均未协商；I1–I5 是技术面建议，不是共识。
4. **契约变更未发起**：lane（s0601 MINOR + §4.11）与 blackbox add-only 仅为建议；本轮禁写 `public/`。
5. **冲突未消解**：K1–K8 已显式并列，**不是**已裁决；R11 必须按 decision_gates 逐项处理。
