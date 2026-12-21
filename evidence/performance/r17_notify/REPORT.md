# R17-NOTIFY-FIX 报告（新中层，独立）· 2026-11-20

> 角色：R17-NOTIFY-FIX 新中层（独立；人类直接派单）。上游基线 = R17-CLEAN2 干净池（`test_reports/r17_clean2/`）。
> 纪律：G0（middle-layer，显式加载）→ popper-sword → popper-sword-coding；F40 唯一入口；四值；红先证；offset-77 配方；共享不重启；offset-59 不碰；按 PID 清场。
> 一句话结论：**notify_gap 的 749ms 已定位为「主进程确认 → 渲染器首次处理」段（占 89%）中的渲染器主线程串行阻塞；根因是「每个 sibling 终态各自触发一次整棵集群树 commit（label 全量重解/重测 + 全屏布局，单次 140–350ms）」**。已落地最小修复：**终态窗口事件同帧合并派发 + root record 同步 flush + root 优先派序**（事实语义不变）。首例（n=1）`notify_gap = 638.1ms`（基线 p50 748.9，−110.8ms / −14.8%），但 **n<3，未确认显著；`D_total` 1016.9（基线 p50 1002.5）未下降；`<300ms` = FAIL**。后续采样被**资源门 BLOCKED（avail<6144，外部会话内存压力）**中断，n≥21 未达。**残差主源已收敛为可操作的下一刀：阻止 sibling 终态引发的整树重布局（或让 root 终态先于 sibling 呈现），而非 IPC/队列本身。**

## 0. 四锚读取与纪律

- 四锚已读原文（2026-11-20）：`D:\eureka_agent\.trae\specs\r17-dtotal-under-300\{spec.md,topology.md,tasks.md,checklist.md}` + `note.md`。
- 本中层逐节点召回：G0（Zero/lelouch）、popper-sword、popper-sword-coding；M4-ringofamphoreus 单线执行不适用（记录）；TSL `cross-branch-coordination`：无跨线共享写面（记录）。
- 单装置窗口由本中层持有（唯一重实例，不可并行）；静态分析外置给 1 个只读叶（L1，`task_id=ses_e079c7103ffeSC92kGcF58bln6`）。

## 1. notify_gap 定位（popper-sword 观测层）

### 1.1 证据源与口径
- 基线：`test_reports/r17_clean2/measure/cases/*/timing_decomp.json`（9 valid）+ 主进程日志 `test_reports/r17/arms/clean/userData-77/logs/app.2026-11-20*.log`（JSON lines，`F20 terminal frame emitted.atMs`）。
- L1 只读叶量化报告：`test_reports/r17_notify/analysis_L1.md`（9 样本逐行 + file:line）。
- `notify_gap = render_start(root) − t_main`；`t_main = terminal record.confirmedAt`（主进程时间戳）。四段：S1（主 emit→renderer 首次触达）/ S2（触达→store_post）/ S3（store_post→render_start）/ S4（render_start→t_ui）。

### 1.2 量化结论（n=9，基线）
| 段 | p50 | 范围 |
|---|---:|---:|
| **S1 主 emit→renderer 首次触达** | **668.3** | 226.6–1577.0 |
| S2 触达→store_post | 0.1 | 0.0–0.1 |
| S3 store_post→render_start | 11.2 | 3.1–194.7 |
| S4 render_start→t_ui | 114.3 | −16.9–460.8 |
| **notify_gap（S1+S2+S3）** | **748.9** | 242.4–1593.0 |

- 主导 = S1（89.2%）；S2+S3 p50 仅 11.3ms ⇒ **不是 store / React 调度优先级问题**。
- S1 不是纯 IPC：`pre`（主→首个 sibling render_start）p50 192.6 + `Σ 前序 sibling 渲染周期` p50 222.0 + `post`（末周期→root render_start）p50 129.4；12 个 sibling 周期 `render_start→iso_layout` = 137.5–352.6ms（`label_end→label_layout` p50 171.2ms）。
- 多例 sibling `render_start` 早于 `t_main`（cl2g-108 pre=−24.2、cl2g-109 pre=−168.2），root 恒在全部 sibling `iso_layout` 之后 ⇒ **renderer 串行渲染 + root 排最后**（机制证实）。
- 等式「notify_gap ≈ Σ sibling commit」**证伪**（Σ/ng = 0.21–0.80，p50 0.41）——剩余由 pre/post 填充；`cl2h-112` post=454.6ms 无 f02m 阶段（L1 标「当前不可判定」）。
- 反例缺口：9 valid 无「零 sibling」样本 ⇒「单终态仍大」当前不可判定。

### 1.3 传播链（file:line，承重点）
1. `subagentTerminal.ts:106` / `useClusterTreeActions.ts:392-393` 每终态**同步** `window.dispatchEvent('eureka:cluster-terminal')`（无队列/节流）。
2. `useClusterTerminalFacts` → `setFacts` → `ClusterTreeTrigger.tsx:1605` vm `useMemo` deps 含 `terminalFacts` ⇒ 每事实换 vm 身份。
3. `LabelLayer.tsx:700-716,729,432-449`：终态节点进入 anomaly label 成员 ⇒ placement 键变 ⇒ 全量 label 重解。
4. `LabelLayer.tsx:768`（render 体强制 `getBoundingClientRect`）+ `:816-830`（`useLayoutEffect` 全量重测）。
5. 每次 commit 的 `label_end→label_layout` = 浏览器布局段（JS 已返回）≈171ms p50；单次周期 140–352ms。
6. `clusterTerminalFactsStore.ts:300` 每事件 notify 一次；生产默认 `__eureka_facts_store_shared=false`（R10 A/B 证伪共享 store +121ms）⇒ 走 per-hook 路径，仍按事件各提交一次。

## 2. 修复（最小改动；不重写布局；不碰 public/核/桥）

### 2.1 落地（变更档 `.trae/documents/20261120_模块0_R17NOTIFY终端事件合帧.md`）
| 文件 | 改动 |
|---|---|
| `renderer/src/services/subagent/terminalEventQueue.ts`（新增） | 终态窗口事件同 task 合并派发（`MessageChannel` 宏任务）；`flushTerminalEvents()` 供 root 同步冲批；`__eureka_terminal_event_batch=false` 逐字回退同步；上限 256 有界 |
| `renderer/src/services/subagent/subagentTerminal.ts` | 子终态帧 fact 事件改走 `enqueueTerminalEvent`（事实写入仍在调用点同步） |
| `renderer/src/pages/agents/hooks/useClusterTreeActions.ts` | record 投影两处派发改走 `enqueueTerminalEvent`；`scope==='root'` 时 root 目标**首位**派发；root record 投影后 `flushTerminalEvents()`（避免被已排队 sibling IPC 任务推迟） |
| `renderer/src/services/subagent/__tests__/terminalEventQueue.r17.test.ts`（新增） | 合帧 / FIFO 保序 / root 同步 flush / 开关回退（4 用例） |

### 2.2 消融与回退记录
- A 臂（仅延迟合并，deferred flush）：nf-001 n=900.9 / nf-002 n=903.3 / nf-003 n=998.1 ⇒ **反而比基线差~150ms**（root 被已排队 sibling 渲染任务压在后面）。→ 加 root 同步 flush（B 臂）。
- 额外消融：R11-P5 `__eureka_entry_narrow=true`（nf-002）对 notify_gap **无影响**（903.3 vs 900.9）⇒ 已**回退默认 OFF**（未采纳）。
- 回退：`globalThis.__eureka_terminal_event_batch = false`（无需改码）⇒ 逐字同步派发。

## 3. Live 验证（F40 唯一入口；offset-77 配方不变）

| case | token | D_total | A_main | B_render | notify_gap | 备注 |
|---|---|---:|---:|---:|---:|---|
| nf-001-c2 | C2 | 1169.1 | 162.4 | 1006.7 | 900.9 | A 臂（deferred only） |
| nf-002-c2 | C2 | 1514.7 | 145.9 | 1368.8 | 903.3 | A 臂 + entry_narrow ON（消融，已回退） |
| nf-003-c0 | C0 | 1246.0 | 303.5 | 942.5 | 998.1 | A 臂 |
| **nf-007-c2** | **C2** | **1016.9** | **128.4** | **888.5** | **638.1** | **B 臂（最终修复）** |
| nf-004-c2 | C2 | — | — | — | — | UNDECIDABLE（t_click/t_main missing） |
| nf-008-c0 | C0 | — | — | — | — | BLOCKED(resource_avail_low) |
| nf-009-c2 | C2 | — | — | — | — | BLOCKED(resource_avail_low) |

- 器械自检：nf-007 `capture.present=true`、`t_main_present/t_ui_present=true`、`identity_ok=true`；`__f02m` 有 3 个 id 的 evt/store/render/commit。
- **nf-007 关键观察**：3 个终态事件 evt 落在 **+616.6/+617.5/+618.4ms**（同一 task，跨度 1.8ms → 合帧生效）；root evt→render_start **+19.7ms**；root render_start +638.1 → commit +865.1 → t_ui +888.5，**render_ms = 250.4ms**（其中 `label_end→label_layout` 占 149ms）。**notify_gap 638.1 中的绝大部分（~616ms）是「主进程已 send → renderer 首次处理」的渲染器主线程阻塞**，而非我们的队列延迟。
- 不变量（nf-007，PASS）：`terminal_count=1`、selfcheck ok、root DOM flip=true、ids unique、`commit_seq` 存在、恒等 `abs_err=0`。
- **`<300ms` = FAIL**（最好样本 D_total 1016.9）。

## 4. 物理剩余（更新）

- nf-007：`A_main 128.4 + notify_gap 638.1 + render_ms 250.4 = 1016.9`（恒等成立），notify 段占 `B_render` 的 71.8%，render 段 28.2%。
- 若把「sibling 终态触发的整树重布局」从 root 呈现路径移除（只剩 1 次 commit），按单次周期 ~140–350ms 估计，notify 可望落到 ~150–250ms；但 render_ms（root 自身 commit 250ms，全屏 label/iso 布局）仍需另刀。`D_total` 的量级估计 ≈ 128 + 200 + 250 ≈ 580ms（估计，非实测）。
- `<300` 需要同时压低 render_ms（~250ms）与 A_main（~130–200ms），本轮未达。

## 5. 正确性 / 合规

- 单元回归：`terminalEventQueue.r17.test.ts` 4/4 PASS；`clusterTerminalFactsStore.r10.test.ts` 7/7；`useClusterTerminalFacts.r15.test.tsx` 5/5；`useClusterTreeActions.test.tsx`（renderer-browser）11/11；`entryEvidence.r11.test.ts` 7/7。
- typecheck:web：仅存在**既存** `modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx:41 TS6133`（本轮未触碰 module12）；本轮文件零新增错误。
- 写面：`cherry-studio-v1.9/src/renderer/**`（3 改 1 增 + 1 测试）+ `test_reports/r17_notify/**` + `.trae/documents/20261120_模块0_R17NOTIFY终端事件合帧.md` + `test_reports/r17/{REPORT.md,GATE.json}` 指针段。**未写** `public/**`、核/桥源码、`modules/**`、`current-note.md`、offset-59。
- 清场：本实例 5250/9410/23410/8788/23349 **全 FREE**、`residue=[]`。**stop verdict=FAIL 为外部共享面漂移**：`record_only_unchanged.8770=false`（owner 23188→13996，非本线所为）；其余 23336/23333/8779/4096 unchanged。另：收尾时 kernel 端口已无 owner（记录的 37012 在内存压力下已退出；stop 拒绝按名/错 PID 误杀，`port_free=true`）。

## 6. 残差（不掩盖）

1. **n=1（最终修复）< 3–5 目标；n≥21 未达**：`nf-008/nf-009` 被 F40 资源门 **BLOCKED(resource_avail_low)**（系统 avail 5657–6271MB，外部 opencode 会话占 ~7.5GB）；未降 6144、未伪造。补采样需 avail≥8192 稳定或人类独占窗口。
2. **notify_gap 未「显著下降」**：单例 −110.8ms（−14.8%），n 不足；A 臂 3 例反而 +150ms（已由 root 同步 flush 修正）。
3. **`D_total<300` = FAIL**；D_total 未下降（+14.4ms vs 基线 p50）。
4. **主导残差 = pre-event 渲染器阻塞**：`nf-007` 显示 root record 在 t_main+618.6ms 才被 renderer 处理，其间一个 sibling 终态触发了整树 commit（render_start +256 → iso_layout +502）并伴随长 paint。缺 `send_at`/`ipc_recv`/事件循环 lag 锚，主进程 send 延迟 vs 渲染器忙的最终切分**当前不可判定**（L1 §6 已给最小插桩建议）。
5. 生产默认 `terminal_facts` per-hook 路径（shared store 关闭）；本次合并只在窗口事件层，**不覆盖** per-frame 的 block/registry 同步写触发的提交。
6. 内核在内存压力下自行退出（收尾端口无 owner）——资源环境不稳，非本轮代码所致。
7. 本中层 `task_id`（主线程）未由 `task` 工具分配；唯一子代理 L1 = `ses_e079c7103ffeSC92kGcF58bln6`。

## 7. 闭合口径

- 可宣称：定位（四段量化 + file:line + 机制裁决）；最小修复落地（合帧 + root 同步 flush + root 优先）；单测回归全绿；nf-007 单例 notify_gap 638.1（相对基线 p50 −110.8ms）；清场本实例 PASS。
- 不可宣称：notify_gap 显著下降（n<3 且含变体混合）；`D_total<300`；n≥21/paired；R17 全局闭合；G2（归主线程）。
