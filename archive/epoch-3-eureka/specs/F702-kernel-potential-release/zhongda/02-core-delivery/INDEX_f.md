# 面-B · 核心执行与事件链面 · INDEX_f（面索引）

> **派生**：派生自 F702 v2.2 四锚（spec §三 FC1/FC2-part/FC3/FC4(主线)/FC5；topology §一/三/四/六；tasks §一/三；checklist §一/二）。四锚权威，本件派生。
> **状态灯**：✅ **已闭合（人类签收 2026-11-26）**——22 点机制级 + live/live 等效全覆盖；接口 5/5 已具备；三轮 GN-004 均 CAUTION（HARD 0 / SOFT_BLOCK 0）；残差随签清单见 `face-tasks.md §八 v24`。
> **写面（文件级）**：`u0_http_bridge.py`、`u0_kernel_adapter.py`、`EurekaAgentService.ts`、`OpenCodeKernelManager.ts`、`session/execution.py`、`session/event_port.py`、`session/http_api.py`、`session/router.py`、`session/config.py`、`session/tool_intent.py`、`session/model_runner.py`、`aep/**`、`contracts/**`＋`public/**`（经 Geass s0601）。**不含** `session/builtin_tools.py`（面-C）、cherry-renderer 三文件（面-D）、module12（面-E）。

## 一、面名与语义

- **面名**：核心执行与事件链面（Core Execution & Event Chain）
- **一句话语义**：门后核心写面块——投递/终态/桥映射/读面/主进程消费/增量投影，外加执行引擎（容量安全阀 B1 / lease B3 / tool_intent B8 / 淘汰 B9）；因与 A2/E2 共享 `session/execution.py`，B1/B3/B8/B9 归本面（融会贯通，保文件级写面不相交）。
- **属流**：Stream A（关键 bridge 链）+ Stream B（主进程渲染消费 D1–D5）+ Stream C（读面/E2 轮换）。

## 二、契约摘要（详见 `face-spec.md` 契约 7 项）

- 角色/边界：见上「写面」；禁写 builtin_tools（面-C）/cherry-renderer 三文件（面-D）/module12（面-E）/public 直改。
- 交付物：新核 UI 文本可达（G20 端到端）；读面回收可量化（N=103 busy 1.739ms/374B）；无 4096 暗路；canonical 终态消费；增量投影首可见；工具轮无硬上限+安全阀；lease 释放；`_sessions` 有界；默认给工具。
- 消费者：面-D（渲染消费，消费 canonical terminal/busy 接口）/ 面-E（测量/验收）/ 主线程（G2）/ cherry 用户。
- 验收：FC1（A1–A6/D5）+ FC3（C1–C3/C4b/C5）+ FC4 主线（D1–D5）+ FC5（E1–E2）+ FC2 的 B1/B3/B8/B9。
- 失败回退：A1→50ms 轮询；A3/D5→旧 mapper+GetHistory；E1/E2→契约回滚+delta_sink 关；B1→恢复原上限；B3→仅 E12；B8→维持硬门（异常）；B9→不淘汰。
- 拓扑依赖：门（面-A）+ E1（s0601）。面内 W2 单车道 A1→A2→C4b→A3→A5→A6；T-exec 全段 A2→B1→B3→B9→E2→B8（**本面内**，无跨面）；W3 [P] 组；W4 D1–D5。
- 成本窗口：2-01/02/04/05/06 + B1/B3/B8/B9 聚合；单案 ≤120s、整轮 ≤300s、avail≥6144MB。

## 三、锚点支线清单（k_f = 6）

| # | 支线 | 一句话 | 归属判据 | 回追指针 |
|---|---|---|---|---|
| ① | 契约支线 | E1 G07 delta 解钉 + s0601 MINOR | FC5/E1 | spec §2.1 V2；topology §八 E1 |
| ② | 事件链支线 | A1–A6：投递/终态/桥映射/去扇出/错误帧 | FC1 | topology §三 A |
| ③ | 读面支线 | C1–C3 + C4b + C5 | FC3 | topology §三 C |
| ④ | 主进程消费支线 | D1–D5：无 4096/热扫/看门狗/语义/主进程映射 | FC4(D1–D5) | topology §三 D1–D5 |
| ⑤ | 增量投影支线 | E2：delta 首可见提前 | FC5/E2 | topology §三 E2 |
| ⑥ | 执行引擎支线 | B1 安全阀 / B3 lease / B8 tool_intent / B9 淘汰 | FC2(B1/B3/B8/B9) | topology §三 B1/B3/B8/B9 |

## 四、上游指针 + 版本

- spec §三 FC1/FC3/FC4/FC5 + FC2(B1/B3/B8/B9)（v2.2）；topology §三 矩阵 / §四 冲突图 / §五 MIS 12 / §六 25 令牌；tasks §一 W1–W4 / §三 [P] 组 / §六 双通道；checklist §二 三值。
- 规划指引 §5 2-01/2-02/2-03(execution 段)/2-04/2-05(cherry-main)/2-06；§6.4 关键路径（bridge+execution 瓶颈）。

## 五、三段交接（强制）

- **(1) 工程过程**：zhongda 切分叶派生；合并 event(A)+read(C)+main-consumption(D1–D5)+E2+execution 引擎(B1/B3/B8/B9)（因共享 `session/execution.py` 与 bridge/adapter/cherry-main，文件级连通 → 一并）。
- **(2) 交接状态**：**`已闭合`（人类签收 2026-11-26）**。门 OPEN（2026-11-25）→ E1 契约 → 22 点首轮落地 → live 回填（发现并修复 3 个真实缺陷：A5 自死锁 / D1 legacy limit / adapter busy fail-open）→ 残差全收口 → GN-004 三审 CAUTION。**2026-11-27 收口后补丁 B5/G20**（D5 `isTurnComplete` + A3 `_resolve_run_start_seq`；F1 21/21 PASS），面-B 闭合结论不变。
- **(3) 最终结果**：5 件齐；本面调度 bridge/adapter/cherry-main/session-exec 相关令牌；**接口交付**：`event_envelope` 1.1.0、`sse_error_frame` 1.0.0、canonical terminal 14 字段、readmodel 0.1.1、安全阀基线 `sv-baseline-v1`。接续 = 面-D/面-E 消费本面接口；随签残差见 `face-tasks.md §八 v24`；补丁见 §六 v3。

## 六、变更区（append-only）

> v0（2026-11-24）：派生首版。
> v1（2026-11-24）：**5 面重构**——吞并原面-C 的 B1/B3/B8/B9（execution.py 全段归本面，消除跨面写面交集）；移出 D6/D7/D8 至新面-D（渲染消费）。写面文件级与面-C/面-D/面-E 两两不相交。
> v2（2026-11-26）：**面-B 已闭合（人类签收）**——状态灯转 ✅；三段交接更新；接口 5/5 交付；残差随签清单指针 `face-tasks.md §八 v24`。
> v3（2026-11-27）：**收口后补丁 B5/G20（面-D 越面修，人类授权）**——① `EurekaAgentService.ts isTurnComplete` 认 durable `session.terminal` / 无 `legacy` 的 compat terminal-bearing `session.idle`（排除 native-pump 合成投影）；② `u0_http_bridge.py _resolve_run_start_seq` 改 kernel/BP-4 **monotonic max**（防陈旧 `/state` 把新 run 文本判旧 run post-terminal）。红先证 + 回归 30 tests 全绿；**F1（S2 H1/H2）通道 B 全量 21/21 PASS**（`test_reports/f702/f/f1fix/run-20261126T171856Z/full21/`，21/21 visible+settled，first p50 1544.7 / p95 3064.0ms）。**面-B 闭合结论不变**（人类签收 2026-11-26），本补丁为收口后修复。
