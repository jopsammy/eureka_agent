# f27 · S5 W1 · reload 假 working 修复与复测（offset 25 / dev-25 / 2026-11-03）

> 承接：`test_reports/f27/w1/live_r8_20261103/`（r8 live：reload 判红 —— working 11 帧 /
> 983.6ms，窗口起点晚于核回合结束 +5401.4ms）。
> **人类裁决（2026-11-03）**：**收窄判据 + 修假 working**——reload 中断在飞回合属预期；
> 但「**无在飞回合却显示 working**」是产品红。
> 环境 `EUREKA_SPECTRUM_OFFSET=25`（vite 5198 / cdp 9358 / api 23358）。
> 写面：`modules/模块12_集群树可视化/**`（f27 自有模块，r8 先例同面）+ §4.2.1 B 组 f27 列名
> cherry（仅 `ClusterTreeTrigger.tsx` 所在组件的**测试期望**同步，见 §6 登记）。
> **未改**：`public/**`、`.eureka/**`、`AGENTS.md`、`opencode/**`、主进程服务、
> `messageThunk.ts`、`useClusterRootTurnActive.ts`；未 git 提交。
> 共享核 4096（owner 30864）/ 桥 8770（owner 25880）/ 人类 Cherry 23333（owner 3620）
> **attach 只读，未重启未停止**。

## 0. 三值结论（先给答案）

| # | 判据 | 三值 | 核心证据 |
|---|---|---|---|
| 1 | **reload 后无假 working**（核侧无在飞回合时 working 帧数 = 0） | **已闭合** | a/b 两跑：12s 窗 557/494 帧**全 idle**，`working=0`；核 `/session/status` 空集、`sid_busy=false`、尾 assistant `completed + MessageAbortedError`；**同时观测到 loading 帧 14/13（历史拉取确实发生，判据非空转）** |
| 2 | **同帧（ghost→real 同 commit）回归** | **不回退（主判据绿；hole_ms 负载敏感项如实登记）** | fix1/fix3 两判定跑：`coexist=0`、`hole_frames=0`、`empty_commits=0`、替换 commit **同批** `added>0 && removed>0`、`same-frame` 标记；`hole_ms=50.1 / 16.8ms`（>16.7，见 §4 负载敏感口径） |
| 3 | **相位单调 + 单源回归** | **不回退** | t1/t2：`idle→preparing→working→idle`；panel=chip **0 mismatch**（446/531 帧）；无 regression / flicker |

## 1. 根因定位（只读，实证）

### 1.1 结论（文件:行）

- **主因（历史拉取把「回合级 loading」点亮）**：
  `cherry-studio-v1.9/src/renderer/src/store/thunk/messageThunk.ts:1979`
  `dispatch(newMessagesActions.setTopicLoading({ topicId, loading: true }))`
  —— `loadAgentSessionMessagesThunk` 的**历史快照拉取**无条件置 topic 级
  `loadingByTopic=true`（该标志的原始语义是「消息加载中」）。
- **消费链（把 loading 翻译成 working）**：
  1. `pages/agents/hooks/useClusterRootTurnActive.ts:37-38`
     `loadingByTopic[topicId] → isTopicRunning()`；
  2. `pages/agents/components/ClusterTreeTrigger.tsx:822 / 907-912`
     `rootTurnActive → deriveGeneratingForPhase(...)`；
  3. `modules/模块12_集群树可视化/src/view/rootPhase.ts:93-96`（r8 分支：
     `turnStartAtMs===null` + `rootTurnActive` ⇒ 生成）→ `deriveRootPhase` 落 `working`。
- **reload 场景**：reload 后 Redux `messages` 为空（`messages` 在 persist blacklist 内）
  ⇒ 无回合边界 `turnStartAtMs=null` ⇒ r8 分支把历史拉取的 loading 直接翻成 `working`；
  拉取结束 `finally` 清回 ⇒ **0.9–1.0s 假 working**。

### 1.2 不是 busy-replay（纠正 r8 README 的归因）

r8 `README §4.2` 把该窗口归因为「busy-replay 依据滞后运行态」。**实测不成立**：

| 时刻（r8 dev-25 日志，epoch ms） | 事实 |
|---|---|
| `1793676375544` | reload 后新 `timeOrigin`（nav_type=reload） |
| `1793676375576` | 核 assistant `completed`（回合在 reload 边界结束） |
| `1793676380191` | `F20-MIRROR-DIAG`：mount `getSessionRunningState` → **`result:false`** |
| `1793676380977` | **working 窗口起点**（= 历史 thunk 起始 `setTopicLoading(true)`） |
| `1793676381074` | GetHistory 内 busy 探针 → **`result:false`** ⇒ **envelope `running=false`**（busyReplay **未武装**） |
| `1793676381961` | working 窗口终点（≈ 历史 thunk `finally` 清 loading） |

⇒ `busyReplayArmed` 未触发（信封 running=false），假 working 的**唯一来源是历史拉取本身**。

## 2. 修复（最小改动，f27 自有模块）

`modules/模块12_集群树可视化/src/view/rootPhase.ts` `deriveGeneratingForPhase`：

```ts
if (running > 0 || pending > 0) return true
// r9-fix：rootTurnActive 的唯一源 loadingByTopic 也被历史快照拉取置位；
// 无回合上下文（turnStartAtMs===null）时它不是「回合在飞」。
if (input.rootTurnActive !== true) return false
return input.turnStartAtMs !== null
```

- 真实回合（`sendMessage` 先 `addMessage(user)` 再入队置 loading）⇒ `turnStartAtMs` 非 null
  ⇒ `preparing/working` 不变；
- 核 busy 的 reload / 切回：GetHistory 把尾 assistant 置 `processing` + 回合边界在场 ⇒ 仍 working；
- 无回合上下文（reload 冷 store）⇒ 不生成 ⇒ `idle`（无假 working）。
- 原文保真：r8 口径「reload（turnStartAtMs=null）+ 根回合活跃 ⇒ working（不得落 idle）」已
  在代码注释与测试头注中**保留为引文**，并标注 2026-11-03 人类裁决推翻。

### 2.1 变更清单 + 哈希（改前 → 改后）

| 文件 | 改前 SHA256 | 改后 SHA256 |
|---|---|---|
| `modules/模块12_集群树可视化/src/view/rootPhase.ts` | `518D58CB…BAA4198D` | `4B39E0F1…C0350B5C0` |
| `modules/模块12_集群树可视化/src/__tests__/cpvPhaseSource.r7.test.ts` | `C0CD8292…B3EBE3E2D` | `D29F02C0…15C99942EA` |
| `cherry-studio-v1.9/.../__tests__/ClusterTreeTrigger.r9phase.test.tsx` | `591D99EC…FFA8B868B` | `94F6FC41…4D863281` |

完整 diff = `diff.patch`；改前字节备份 = `backup/`；变更档 =
`.trae/documents/20261103_模块12_f27reload假working修复.md`。

## 3. 通道 A（机械化）回归

| 项 | 结果 | 证据 |
|---|---|---|
| module12 目标两文件（`cpvPhaseSource.r7` / `rootPhase.r9`） | **19/19 passed** | 本次执行 |
| module12 全量 | **20 files / 259 tests passed** | 本次执行 |
| module12 `tsc --noEmit` | **exit=0** | 本次执行 |
| cherry `ClusterTreeTrigger.r9phase`（renderer-browser） | **7/7 passed** | 本次执行 |
| cherry `ClusterTreeTrigger.r9intent` / `r9e2e` / `ClusterTreeTrigger.test` / `ClusterRootTurnActive.r9` | **15 / 1 / 22 / 3 passed** | 本次执行（逐文件 BATCH=1） |
| cherry `typecheck:web`（tsgo） | rc=2 · **2 个既有基线错误**（`R2C1DetailSafe.r2c1.test.tsx` 引 `clusterIso` 的 `ISO_DEPTH_FACTOR/ISO_SLOT_FACTOR`，与本改动无关）；本次改动文件 **0 错误** | 本次执行 |

## 4. 通道 B（MDLT live，offset 25）

### 4.1 器械自检（a/b 两跑均通过）

| 项 | a | b |
|---|---|---|
| `timeOrigin` 变 | `1793677735589.8 → 1793677783390.3` | `1793677783390.3 → 1793677856921.8` |
| `nav_type` | **reload** | **reload** |
| 采样帧 / 锚点 | 1409 / 1041 | 1351 / 967 |
| store 通道可读 | 557 帧（12s 窗） | 494 帧 |
| **loading 帧（历史拉取确实发生）** | **14 帧**（rel 4183.9–5500.9ms） | **13 帧**（rel 4434.1–5734.4ms） |
| 注入可核检索 / DOM echo | true / true | true / true |
| 核侧无在飞回合 | `/session/status={}`、`sid_busy=false` | 同；尾 assistant `time.completed` + `error=MessageAbortedError` |
| reload 前确有在飞回合 | `pre_reload_busy={ses_…:{type:busy}}` | 同（同一 ses） |

### 4.2 判据结果

| 窗 | a working / fake | b working / fake | loading（phase=idle） |
|---|---|---|---|
| reload 后 2s | **0 / 0** | **0 / 0** | 0 |
| reload 后 12s | **0 / 0** | **0 / 0** | 14 / 13 |

> 机制证据：**loading=true 帧全部落在 `phase=idle`**（14/14、13/13）——历史拉取照旧发生，
> 但相位不再把它翻成 working。这正是修复要达成的区分。

### 4.3 红先证（两跑制 + 跨版本）

1. **同数据两跑**（`reload_{a,b}.json.red_first`）：GREEN（`fake_working==0`、`loading>0`）
   通过；RED（反事实 `fake_working>0` / `working>0` / `loading==0`）**均 AssertionError** ⇒ 判据非恒真。
2. **跨版本**（`RED_FIRST_CROSS_VERSION.json`，同一判据施加于修前/修后原始帧）：
   - 修前 r8 帧：`working=11 帧 / 983.6ms`（rel 2908.8–3892.4ms）；
   - 修后 a/b 帧：`working=0 / 0`；
   - RED = 断言「修后 working>0」→ **AssertionError**；GREEN = 「修前>0 且修后==0」→ 通过。
   ⇒ 判据对产品修前/修后**有区分力**（非恒真）。

## 5. 同帧 / 相位回归（不复跑不回退）

| case | 轮次 | 结果 | 备注 |
|---|---|---|---|
| 同帧 swap | fix1 | ghost 3 帧、`coexist=0`、`hole_frames=0`、`same-frame`、`gapFrames=1`；commit 级 `added=5/removed=1` 同批、`empty_commits=0` | `hole_ms=50.1`（负载敏感） |
| 同帧 swap | fix2 | `ghost_frame_count=0`（`intent→start` 小于 150ms 揭示窗） | **不判定**（非产品红，r8 r2/r3 同型） |
| 同帧 swap | fix3 | ghost 5 帧、`coexist=0`、`hole_frames=0`、`same-frame`、`gapFrames=1`；commit 级 `added=20/removed=16` 同批、`empty_commits=0` | `hole_ms=16.8`（临界） |
| 相位 | t1 | `idle→preparing→working→idle`；panel=chip **0/446 mismatch** | 全绿 |
| 相位 | t2 | `idle→preparing→working→idle`；panel=chip **0/531 mismatch** | 全绿 |

> **负载敏感口径（AGENTS §4.13 R-04 #4）**：`hole_ms` 是相邻 rAF 帧间隔派生量，本次两判定跑
> 的帧率约 25Hz（dt≈40ms）⇒ `hole_ms` 50.1 / 16.8ms **超过 16.7ms 阈值**，但**同帧主判据**
> （`hole_frames=0`、`coexist=0`、`empty_commits=0`、替换 commit 同批增删、`same-frame` 标记）
> 两跑全绿。按 R-04「负载敏感时序判据」登记为**负载敏感项未达阈值（非产品红）**，不作为
> 回归阻断；与 r8 的 8.3/8.2ms 差异归因于本次运行的帧率（环境负载），非代码变更（本次改动
> 仅相位纯函数，不触及 swap 路径）。

## 6. 写面登记与闸门包

### 6.1 已改（授权面）

- `modules/模块12_集群树可视化/**`：f27 自有模块（r8 先例写面）。
- `cherry-studio-v1.9/.../ClusterTreeTrigger.r9phase.test.tsx`：**列名外唯一一处**，属
  「缺陷回归」——该文件 `:187` 的 `reload⇒working` 断言正是 r8 旧口径，已被 2026-11-03
  人类裁决推翻；不同步则产品修复必然留红测试。**已在此显式登记，如需严格授权请主线程裁决。**

### 6.2 未改 · 闸门包（根因层，需主线程请示）

| # | 文件:行段 | 最小补丁建议 | 风险 |
|---|---|---|---|
| G1 | `cherry-studio-v1.9/src/renderer/src/store/thunk/messageThunk.ts:1979`（历史拉取置 loading） | 拆分「历史加载」与「回合在飞」：`loadAgentSessionMessagesThunk` 不再写 `loadingByTopic`（或新增独立 `historyLoadingByTopic`），仅当信封 `running=true`（`:1992-1999`）才置回合级 loading | 影响所有消费 `loadingByTopic` 的面（输入栏 `canAbort`、`AgentWorkingIndicator`、`BackupService` 等）；需全量回归。**根治**，但超出 f27 写面 |
| G2 | `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterRootTurnActive.ts:37-38` | 在 hook 内加「回合上下文」门（`turnStartAtMs !== null` 或活跃 assistant） | 与 G1 二选一；同样列名外 |
| G3 | 残余（不阻断本次判据）：同一 topic **已有消息**时的二次快照重拉（dirty / frameGap）仍会在拉取窗出现短 working（`turnStartAtMs` 非 null） | 需 G1 根治 | 不属 reload 判据；如实登记 |

## 7. 资源与收尾

| 项 | 值 |
|---|---|
| 环境闸门 | `ENV_GATE.json` 全 true（avail 13324MB ≥8500；5198/9358/23358 空；核 4096/桥 8770/23333 在） |
| 启动 | launcher pid 29232；vite 5198=7940 / cdp 9358=11576 / api 23358=11576 |
| 资源 | 起 avail **13324MB**；reload a/b 前后采样 10526/10551、10627/10588MB（全程 >6144） |
| 单次时长 | reload 12s 采样窗（case 墙钟 <120s）；swap 10.8–91.5s；phase 16.7s（均 <5min） |
| 收尾 | `dev25_cleanup.json`：自起 launcher + 端口 owner/子树**精确 PID** 停止（未 `/T`、未按名）；5198/9358/23358 全 FREE；共享 4096/8770/23333 owner 前后不变；verdict=PASS |

## 8. 文件索引

| 文件 | 内容 |
|---|---|
| `FINAL_ANALYSIS.md` | 根因定位（文件:行 + 日志时刻表 + 非 busy-replay 纠正） |
| `diff.patch` / `backup/**` | 改动 diff / 改前字节备份 |
| `reload_a.json` / `reload_b.json` / `reload_{a,b}_frames_raw.json` | live 两跑原始帧（含逐帧 loading/msgCount/activeAssistant） |
| `case_summary_reload_fix_{a,b}.json` | 两跑汇总（analysis + red_first） |
| `RED_FIRST_CROSS_VERSION.json` | 跨版本红先证（修前 11 帧 vs 修后 0） |
| `swap_case*.json` / `phase_t*.json` | 同帧 / 相位回归原始证据 |
| `ENV_GATE.json` / `DEV_START.json` / `PRECHECK_reload_fix.json` / `dev25_cleanup.json` | 环境与收尾 |
| `tools/**` | 探针与复算脚本（只读产品，除本文件登记的修复面） |

## 9. 复算入口

```powershell
python test_reports/f27/w1/reload_fix_20261103/tools/env_check.py
python test_reports/f27/w1/reload_fix_20261103/tools/start_dev25.py
python test_reports/f27/w1/reload_fix_20261103/tools/probe_reload_fix.py --tag a
python test_reports/f27/w1/reload_fix_20261103/tools/redfirst_cross_version.py
python test_reports/f27/w1/reload_fix_20261103/tools/probe_regression.py --case swap --tag fix3
python test_reports/f27/w1/reload_fix_20261103/tools/probe_regression.py --case phase
python test_reports/f27/w1/reload_fix_20261103/tools/cleanup_dev25.py
```
