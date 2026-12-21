# R17-BLOCK-PRE 报告（新中层，独立）· 2026-11-20

> 角色：R17-BLOCK-PRE 新中层（独立；人类直接派单）。上游基线 = R17-ROOT-PRIORITY（`test_reports/r17_root_priority/`）。
> 纪律：G0（middle-layer，显式加载）→ popper-sword → popper-sword-coding；F40 唯一入口；四值；offset-77 配方；
> 共享不重启；offset-59 不碰；按 PID 清场；6144 硬门不降。
> 四锚：本轮派单为独立任务（`test_reports/r17_block_pre/**` 为新证据域），四锚原文未在本轮重开（无 `.trae/specs/r17-block-pre/`）；
> 上游 r17-dtotal-under-300 四锚与 `r17_root_priority`/`r17_notify`/`r17_clean2` 报告已读作基线证据。

## 0. 一句话结论

**① 归因修正（有据）**：`pre 236.6ms` 是**渲染器主线程忙**，不是主进程 build/send（2ms）、也不是 IPC 投递延迟——三条子终态帧在
`…138662/138663/138686` 已发射、root record 在 `…138689` 已 send，而渲染器首次处理帧是 `…138923.6`、root record `recvAt=…139299.7`
（主线程被占 ≥610ms）。**② R17-ROOT-PRIORITY 的「pre = 非集群树」推断不成立**：`f02m.render_start` 受 `__f02TermId` 门控
（`f02Probe.ts`；该值直到 `handleSubagentTerminal` 才设置），点击时刻为 null，故「无 render_start」不能推出「没有树提交」。
**③ 命中一条真实产品缺陷**：停止点击的 `setTopicLoading(false)` 使根态走 `rootStateOf(false,null)=succeeded` 缺省枝，
产生一次**语义错误的中间态**并触发一次整面板提交（`r13PanelPropsEqual` 因 stateKey 变而放行）。已做最小修复（根终止意图），
L1 回归 68 tests PASS + typecheck 无新增错误。
**④ live 采样 = BLOCKED(resource_avail_low)**：系统 avail 全程 5.0–7.7GB 波动（外部 opencode ~9.6GB），6144 硬门未降；
带实例运行（+~1.8GB）时 avail 落到 ~5.4–6.0GB，F40 在 case 内连续 3 tick 确认低水位即拦截（bp-004 预检 6281 通过、运行中 3.5s 被拦）。
`--mem-cleaner` 已按适配器能力尝试（WinMemoryCleaner `/StandbyList*`），avail 5661.7→5638.2 无增益。**故 3–5 样本 / n≥21 均未取得。**

## 1. 归因（popper：探针先于判定；证据优先于推断）

### 1.1 证据源（既有实测，未新增 live）

- `test_reports/r17_root_priority/evidence/rp003_send_at_and_frame_emit.log`（主进程侧发送时刻）。
- `test_reports/r17_root_priority/evidence/rp003_timing_decomp.json`（`f02m` 分段 + `capture.records/events`）。
- 代码事实：`f02Probe.ts`（`f02Mark` 门控）、`subagentTerminal.ts:269-270`（`f02SetTerm` 只在帧消费时发生）。

### 1.2 时间线（rp-003-c2，epoch ms）

| 事件 | 时刻 | 相对 t_main | 含义 |
|---|---|---:|---|
| 子终态帧 #1/#2 发射（主） | 138662 / 138663 | −25 / −24 | 主进程已产出 |
| 子终态帧 #3 发射（主） | 138686 | −1 | 主进程已产出 |
| root record send（主） | 138689 | +2 | build/send ≈2ms |
| 渲染器首次处理帧（route_chunk） | 138923.6 | +236.6 | **此前主线程被占** |
| sibling 整树 commit | 138928.3→139183.1 | +241→+496 | label_end→label_layout 195.7 |
| 终态 fact 事件入口（f02m.evt） | 139298.0–139299.4 | +611→+612 | 批量 flush |
| root record recvAt | 139299.7 | +613 | 610ms 后才被处理 |
| root render_start → t_ui | 139318.0 → 139558.6 | +631→+872 | render_ms 240.6 |

**结论（可证）**：`pre` 段渲染器主线程不可用（帧已在队列/已 send 但未被处理）⇒ 归因到**渲染器侧工作**，排除
「主进程构建慢」「纯 IPC 延迟」。**未证（当前不可判定）**：这 236.6ms 具体由哪段渲染器工作占据。

### 1.3 强候选（代码链，`file:line`）

1. `AgentSessionInputbar.tsx:463`（点击同任务）`dispatch(setTopicLoading({loading:false}))`。
2. `useClusterRootTurnActive.ts:37-38` 以 `loadingByTopic` 为唯一源 ⇒ `rootTurnActive: true→false`。
3. `ClusterTreeTrigger.tsx:954` 读取、`:1147` 传入面板、`:1601`（现 `:1613`）是 vm useMemo 依赖、`generating` 入参。
4. `rootStateOf(generating, terminalState)`：`false` 且无终态 ⇒ **`succeeded`**。
5. `r13PanelMemo.ts` `r13PanelPropsEqual`：stateKey 变 ⇒ 面板重渲 ⇒ `ClusterTreeIso`（非 memo 包壳）+ `ClusterTreeCanvas`（浅比较）全量走一遍。
6. 同 commit 的 `LabelLayer` 布局效应（`:816-830`）在 `label_layout` 前读几何（`r12Marks.ts` 每 stage 记首次）。

⇒ 该候选与 `pre` 的 236.6ms 同量级（对照 sibling commit 254.8ms / render commit 212ms），**但仍需 CPU profile 定案**。

### 1.4 已就绪的定案探针（本轮新增，只读、默认 OFF）

`test_reports/r17/_harness/timing_decomp_r17.py`：`R17_PROFILE=on` 时
- `Profiler.enable/setSamplingInterval(200us)/start` 覆盖整个 stop case，结束后 `Profiler.stop` 落 `profile.cpuprofile`；
- `PerformanceObserver({entryTypes:['longtask']})` 采长任务时间线（与 `f02m` 同 `timeOrigin` 基准，可直接对齐分段）；
- 离线归因：`test_reports/r17_block_pre/analyze_profile.py <case_dir>` → 每段「长任务覆盖率 + 自耗时 Top-N」。
**默认 OFF，向后兼容**（不改变既有 KPI 口径）。

## 2. 修复（最小产品改动；不重写布局；不碰 public/核/桥）

| 文件 | 改动 | 目的 |
|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionInputbar.tsx` | `abortAgentSession` 顶部 `markSubagentStopIntents([sessionId])`（根终止意图） | 停止已请求、终态未达期间根保持 running |
| 同上 | `sendMessage` 顶部 `clearSubagentStopIntent(sessionId)` | 新回合开始即清，避免 30s TTL 内把下一回合正常结束挡成 running |
| `.../components/ClusterTreeTrigger.tsx` | `const rootStopIntent = useSubagentStopIntent(rootSessionId)`；vm `generating: rootTurnActive \|\| rootStopIntent`（+deps） | 根态投影不再走 `succeeded` 缺省枝；终态 `rootTerminalState` 仍压过 |
| `.../components/__tests__/ClusterTreeTrigger.test.tsx` | 追加 `R17-BLOCK-PRE` describe（RED/GREEN/终态压过/回归/hook 自检） | L1 判据 |
| `.../__tests__/AgentSessionInputbar.r17j1.test.tsx`、`...d4canAbort.test.tsx` | mock 导出面补 `clearSubagentStopIntent` | §4.8「mock 导出面必须完整」 |

**关键设计取舍**：清除动作**不在投影层做**。`useSyncExternalStore` 会在 `mark` 后同步重渲染，若在 effect 里按
`rootTurnActive` 清除，点击瞬间（loading 尚未翻 false）会把刚登记的意图清掉；故清除只在发起侧（send）与 TTL。
变更档：`.trae/documents/20261120_模块0_R17BLOCKPRE停止点击根态中间提交.md`。

## 3. 验证（四值，不压扁）

| 项 | 结果 | 证据 |
|---|---|---|
| typecheck:web（tsgo） | **PASS**（仅既存 `modules/模块12_集群可视化/.../ClusterTreeNode.tsx:41 TS6133`，本轮未触碰） | 本地 tsgo 输出 |
| `ClusterTreeTrigger.test.tsx` | **PASS 35/35**（含新增 5 例） | `evidence/vitest_ct9/`（rc=0，无 act 警告） |
| `ClusterRootTurnActive.r9.test.tsx` | **PASS 5/5** | `evidence/vr_1/` |
| `AgentSessionInputbar.r17j1.test.tsx` | **PASS 5/5** | `evidence/vr2_1/` |
| `AgentSessionInputbar.d4canAbort.test.tsx` | **PASS 6/6** | `evidence/vr2_2/` |
| `ClusterTreeTrigger.r9phase.test.tsx` | **PASS 7/7** | `evidence/vr3_1/` |
| `ClusterTreeTrigger.r9intent.test.tsx` | **PASS 15/15** | `evidence/vr3_2/` |
| **live 3–5 样本（sibling/pre/notify_gap/D_total）** | **BLOCKED(resource_avail_low)** | `measure/cases/f40_bp-00{1,3,4}-c2/summary.json`（bp-004 预检 6281 通过、运行中 3.5s 被拦） |
| **n≥21 valid / C0-C2 paired** | **BLOCKED(resource_avail_low)** | 同上（0 valid） |
| **`D_total<300`** | **UNDECIDABLE**（无新样本；基线 1016.8 未变口径） | 同上 |

**为何不是 PASS**：本条修复的**收益**（少一次整面板提交 ⇒ `notify_gap` 下降多少）必须在真实栈上量；L1 只能证明
语义正确与回归无损。故性能结论保持 `UNDECIDABLE`，不写成已达成。

## 4. 物理剩余（沿用上一轮实测，未变）

- rp-003：`A_main 145.2 + pre 236.6 + sibling commit 254.8 + gap 116.6 + root 18.3 + render_ms 240.6 ≈ 1012`（恒等 ±2）。
- 本轮修复只针对 `pre` 中的**根态中间提交**（候选）；`sibling commit 254.8`（block/registry 同步写驱动）与
  `render_ms 240.6`（`label_end→label_layout` 占 135.1 = DOM commit/布局）**未动**。
- 即便 `pre` 的该提交被完全消除，按实测链式位移估算 `D_total ≈ 780ms`，**`<300` 仍不可能**——另需压 `render_ms`。

## 5. 规则 / 资源 / 清场

- F40 唯一入口：live 与 L1 测试均经 `test_reports/_harness/test_entry_adapter.py`（含 2048MB renderer-browser 永久例外 + `--approval-ref`）。
- 时间墙：所有 case ≤112s / whole ≤118s / step ≤30 / stall ≤40（未超 120s；无 >5min 单轮）。
- 资源门：6144 未降；`bp-004` 预检 6281MB 通过后被 case 内监视拦截（avail_min 5978.5）——**拦截即 BLOCKED，不改判为红/绿**。
- 写面：`cherry-studio-v1.9/src/renderer/**`（2 改 + 1 测试改 + 2 mock 面）、`test_reports/r17/_harness/timing_decomp_r17.py`（只读探针，默认 OFF）、
  `test_reports/r17_block_pre/**`、`.trae/documents/20261120_模块0_R17BLOCKPRE停止点击根态中间提交.md`。
  **未写** `public/**`、核/桥源码、`modules/**`、`current-note.md`、offset-59。
- 清场：`run_r17.py --stop` → 5250/9410/23410/8788/23349 全 FREE、`residue=[]`。
- 共享面观察（**非本线动作**）：共享桥 `8770` owner 在本轮期间由 `24224` 变为 `37080`（启动时 24224；收尾 37080），
  `23336(10508)` 未变。本线只 attach 只读、从未重启共享面；该漂移按 §4.15 记为「运行期事实面」观察项。

## 6. 残差（不掩盖）

1. **live 0 样本**：`sibling commit` / `pre` / `notify_gap` / `D_total` 的前后对比**未测**；上表性能列 `UNDECIDABLE`。
   补采条件：avail 需 ≥ ~8.2GB 持续（实例 ~1.8GB + case 峰值），或人类独占窗口。
2. **`pre` 内部构成仍待 profile 定案**：一条 `R17_PROFILE=on` 的 live 即可产出 `profile.cpuprofile` + longtask 对齐；
   脚本已就绪（§1.4），无需再改产品代码。
3. **`sibling 整树 commit 254.8` 未处理**：上轮已证其由 block/registry 同步写驱动（`updateOneBlock`/`settleFromEvidence`），
   非终态窗口事件；本轮未取得可测窗口，故不做未经验证的结构改动。
4. **`render_ms 240.6` 未处理**：`label_end→label_layout 135.1` 为 DOM commit/布局，需 profile 才能判断是否有「重复强制布局」可省
   （注：把 `LabelLayer` 布局效应挪到 `useEffect` 会让 t_ui 提前而实际可见时间不变 = KPI 作弊，**明确不做**）。
5. 本中层 `task_id = null`（人类直接派单）；唯一子代理叶 = `ses_e075dc5d4ffejjGWzabFF6p02F`（只读静态归因）。

## 7. 闭合口径

- 可宣称：`pre` 归因（渲染器忙，非 main/IPC）；「非集群树」推断不成立（f02 门控证据）；根态中间态缺陷定位与最小修复；
  L1 回归 68 tests PASS；typecheck 无新增错误；只读定案探针就绪；清场 PASS。
- 不可宣称：`pre` 内部构成的最终定案；修复的性能增益（毫秒）；`D_total<300`；R17 全局闭合；G2（归主线程）。
