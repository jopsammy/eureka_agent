# 面-D · 渲染消费与集群树面 · INDEX_f（面索引）

> **派生**：派生自 F702 v2.2 四锚（spec §三 FC4(D6–D8)；topology §一/§三 D6–D8/§六 T-render；tasks §一/二；checklist §二）。四锚权威，本件派生。
> **状态灯**：🟡 **待终复核（未闭合）**——三叶证据齐：D6 正式 PASS / D7 过程 PASS / D8 实质 PASS；均「未闭合」，待独立复核 + 人类终裁。
> **写面（文件级）**：`subagentState.ts`、`turnConvergenceSentinel.ts`、`useChildSessions.ts`、`api/agent.ts`、`routes/agents/index.ts`、`public/schema` 子树契约（D7 若改，经 Geass s0601）。**不含** cherry-main（EAS/OCM，面-B）、模块12 本体（面-E 3-03）、session/bridge（面-B）。

## 一、面名与语义

- **面名**：渲染消费与集群树面（Renderer Consumption & Cluster Tree）
- **一句话语义**：门后渲染层消费——canonical 终态消费（D6）/ 集群树 BFS 可控（D7）/ 收敛哨兵定向化（D8）。仅写 cherry-renderer 文件，与面-B（bridge/main EAS）文件级不相交，故独立成面以提高并行。
- **属流**：Stream B（并行：渲染消费）。

## 二、契约摘要（详见 `face-spec.md` 契约 7 项）

- 角色/边界：可写 cherry-renderer 三文件 + 子树契约（s0601）；禁写 cherry-main/session/bridge（面-B）、builtin（面-C）、module12 本体（面-E）。
- 交付物：canonical 终态→状态机进 terminal（D6）；集群树批量/增量无 256/2s 截断（D7）；哨兵单会话/订阅 ≤374B、无假终态（D8）。
- 消费者：面-E（测量 UI 可达性）、主线程（G2）、cherry 用户。
- 验收：FC4 的 D6/D7/D8。
- 失败回退：D6→legacy 分支；D7→256 BFS（记录成本）；D8→全表 busy（记录成本）。
- 拓扑依赖：面-B canonical terminal（D6←A2/A3）、busy（D8←C1）、子树契约（D7 s0601）。下游：面-E（测量）。
- 成本窗口：2-05 的 D6/D7/D8 聚合 ≈0.6 活日；renderer 2048MB 例外需审批；单案 ≤120s。

## 三、锚点支线清单（k_f = 2）

| # | 支线 | 一句话 | 归属判据 | 回追指针 |
|---|---|---|---|---|
| ① | 终态/哨兵消费支线 | D6 canonical 终态 + D8 收敛哨兵 | FC4(D6/D8) | topology §三 D6/D8；FOLLOWUP W4-06/G13 |
| ② | 集群树支线 | D7 集群树 BFS + 子树契约 | FC4(D7) | topology §三 D7；FOLLOWUP W4-11 |

## 四、上游指针 + 版本

- spec §三 FC4(D6–D8)（v2.2）；topology §三 D6/D7/D8 / §六 T-render-*；tasks P-W3-6/P-W4（D6/D7/D8 段）；checklist §二 D6/D7/D8。
- 规划指引 §5 2-05（渲染段）。

## 五、三段交接（强制）

- **(1) 工程过程**：zhongda 切分叶派生；5 面重构把 D6/D7/D8 从原面-B 拆出（cherry-renderer 文件级独立于 EAS/OCM → 可并行）。
- **(2) 交接状态**：`未闭合`（待终复核/终裁）——三叶 **A+B 双通道均齐**：D6（A `run-20261126T120259Z` 19/19+4/4 + B `live/run-20261126T141152Z__d6_live`）；D7（A `20261126T092948Z_27980__d7` 44 + B `live/run-20261126T233348Z__d7_live` 真实深树 depth2）；D8（A `run-20261126T091932Z` + B `live/run-20261126T154853Z__d8_live` 定向单会话，U-2=A）。U-1..U-5 已裁/落地。
- **(3) 最终结果**：5 件齐；证据落 `test_reports/f702/d/d{6,7,8}/**`（含三叶 `live/`）；写权 `cherry-write-surface.md` V 组；**INCIDENT**：共享核 23336 根因修复（`_error_backoff` OverflowError + `COLD_TERMINAL_DUPLICATE` 冷面幂等 + provider 恢复）；pid 漂移用 30min knob 缓解（深修待 §4.11 裁）；接续 = ① 人类终裁 D6/D7/D8 + CP-D-render；② 主线程同步 AGENTS（已 U-3=A/U-5=A 落地）；③ 面-E 消费测量输入。

## 六、变更区（append-only）

> v0（2026-11-24）：**新建面-D 渲染消费**（从原 4 面体系的面-B 拆出 D6/D7/D8，cherry-renderer 文件级独立，提升并行）。
> v1（2026-11-26）：门后首波执行。三叶 task_id 回填 face-tasks 台账；三值更新；4 项待裁（U-1 D6 接线 / U-2 D8 字节口径 / U-3 装置+2048 门 / U-4 写权登记）。
> v2（2026-11-26）：人类 U-1..U-4 全裁 A 并落地——D6 接 AgentChat 收口点（caller 静态 PASS，正式两跑 BLOCKED(resource_avail_low)）；D8 字节按消费层+N 无关判满足（752B 残差）；纯逻辑 jsdom 合法+2048 扩展（AGENTS 正文待主线程落地）；`cherry-write-surface.md` V 组补登记。GN-004 二次观察 = 无硬阻断/无 SOFT_BLOCK。
> v3（2026-11-26）：面-B 资源释放后 D6 正式两跑 PASS（`run-20261126T120259Z` GREEN 19/19 / RED 4/4 / D6.1–D6.5）；三叶均达「待独立复核/终裁」；状态灯转 🟢。
> v5（2026-11-26）：GN-004 全量审漏（无硬阻断/无 SOFT_BLOCK；1 高危 + 7 中低）→ 已处理 #2-#5/#7/#8（双通道矩阵、主 tasks 台账回填、残差/引用登记）；#1 高危 `COLD_TERMINAL_DUPLICATE` 活跃错误环已登记（冷面幂等缺陷，待核 owner）；#6 U-5 待人裁。共享核 = 可达性恢复（healthz 200/桥 up）+ 冷面持续错误环。
> v6（2026-11-26）：**追加任务分派中层修好（人类授权越面修）**——① 核冷面修复组：`COLD_TERMINAL_DUPLICATE` 根治（consumer 批末游标 + store 幂等/首条为准），红先证+回归 22 passed，共享核重启后错误环=0；② 文档口径组：AGENTS §4.8/§4.16 对齐 U-3=A/U-5=A、主 checklist D8 交叉引用、pid 口径；③ D7 补齐组：通道 B live PASS（真实深树 depth2）+ tests_passed=44/approval_ref；④ D8 补齐组：通道 B live PASS（定向单会话 directed=1/fullTable=0）+ case_result 机器可判/approval_ref=U-3=A；⑤ 共享核 provider 恢复（真实 /prompt "OK"）+ pid 漂移 knob 缓解（深修待 §4.11 裁）。三叶 A+B 双通道齐。
