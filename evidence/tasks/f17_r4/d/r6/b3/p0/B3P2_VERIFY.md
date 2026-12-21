# B3-P2 修复 · 独立验证报告（通道 A + 通道 B）

> 执行者：**独立验证会话**（与实施者不同会话，独立重推、不信实施者摘要）
> 日期：2026-10-09 18:00 ~ 18:10
> 验证对象：`cherry-studio-v1.9/src/renderer/src/hooks/agents/useDelegatedSubagentBlocks.ts`
> 修复 = 订阅面收窄：整张 `messageBlocks.entities` map（引用相等）→ 派生 SUBAGENT 数组 + `shallowEqual`
> 纪律：只读产品码；探针只落 `b3\`；slot 0 串行独占；不 commit；env 失败≠产品判定；未越权拉 GN-004。

---

## 0. TL;DR

| 通道 | 结果 |
|---|---|
| **通道 A（过饱和机械化测试）** | **全绿** — 实施者等价单测 6/6（独立复跑）＋本会话新增验证用例 **9/9**（含显式红先证 RED/GREEN ＋ topic 切换/空/多 ref 混入等边界）＋ combo 13f/97/6 · thunk 12f/63/3 · browser 5/6f(26) · typecheck 0/0 · lint 0/0（与实施者数字逐项一致）|
| **通道 B（机械活测 MDLT，复用既有 `b3p2fix_live.py`）** | **红/绿/消融三态独立复现 + 器械自检通过** — 修复态 TGT **10.0/10.3/10.4ms**、ORP 3.0ms、`inputbar=0`、**无 longtask**；消融回红（`__b3_ablate_delsub=1`＝复现旧宽订阅）TGT **88.0/75.8/83.1ms**、ORP 64.8ms、`inputbar=1`、**longtask 108~139ms** |
| **判定** | **闭合（订阅面因果坐实）** — 无关块更新不再触发调用点重渲，提交成本 75~88→10ms（TGT ~8×）、孤儿块 64.8→3.0ms（**~21.6×**）、>50ms longtask 消除。**残余 = 目标块自身渲染 ~10ms（≤16.7ms 单帧预算，未超预算）**，本刀范围外。**边界（非阻断）= 未跑真实核 prompt-injection 端到端 + crown raf-gap p95 未直测**（共享核 down；详见 §4） |

---

## 1. 通道 A（过饱和机械化测试）

### 1.1 独立重跑 · 实施者等价单测（不改产品码）

命令：`pnpm.cmd exec vitest run --project renderer useDelegatedSubagentBlocks.equiv`

```
renderer  useDelegatedSubagentBlocks.equiv.test.ts  (6 tests)
Test Files  1 passed (1)      Tests  6 passed (6)     Duration 2.37s
```

✅ 6/6（与实施者 B3P2_FIX.md §5 一致）。

### 1.2 本会话新增验证用例（红先证两跑 + 边界，独立补）

新增文件：`src/renderer/src/hooks/agents/__tests__/useDelegatedSubagentBlocks.verify.test.ts`（**本会话新增**，不改产品码）。
命令：`pnpm.cmd exec vitest run --project renderer useDelegatedSubagentBlocks.verify`

```
Test Files  1 passed (1)      Tests  9 passed (9)     Duration 2.39s
```

| 用例 | 判据 | 结果 |
|---|---|---|
| V1 | 独立 oracle（不复用产品派生函数）与 `selectDelegatedSubagentBlocks` 逐项同引用/同序 | ✅ |
| **V2-RED** | **红先证·能红**：旧整表订阅体（`entities` map）对**无关 MAIN_TEXT 更新** → `before!==after` 且 `shallowEqual(before,after)` 反事实断言 `true` → **如实抛 AssertionError**（try/catch 捕获 `threw=true`） | ✅ 判据非恒真 |
| **V3-GREEN** | **红先证·能绿**：新窄订阅派生数组对同一无关更新 → `after!==before`（每次新数组）但 `shallowEqual=true`（元素引用不变 ⇒ react-redux 返回上一引用）；正控=更新确生效 | ✅ |
| V4 | 无关块 upsert（孤儿）→ `shallowEqual=true` | ✅ |
| V5 | SUBAGENT 更新 → `shallowEqual=false`、指向更新后实体、状态正确 | ✅ |
| V6 | **topic 切换**：TA/TB 各自派生互不泄漏；TB 更新不影响 TA 派生引用 | ✅ |
| V7 | **空 topic / null / 未知名** → 空数组且稳定引用 | ✅ |
| V8 | **同 ref 多次委派**（多轮）→ 不去重、逐次展示、顺序保持 `['S1','S1']` | ✅ |
| V9 | **混入非 SUBAGENT 块 + 跨消息** → 仅取 SUBAGENT、保序 `['a2','x1']` | ✅ |

> 红先证判定：V2-RED **观察到 AssertionError** ＋ V3-GREEN **正向成立** ⇒ 「无关块更新不改引用」判据**有区分力、非恒真**（`redfirst=PASS`）。

### 1.3 全量回归 · 独立复跑数字（与实施者逐项对照）

| 桶 | 命令 | 本会话结果 | 实施者结果 | 对照 |
|---|---|---|---|---|
| combo | `vitest run --project renderer f17r6b2p3 f17r6b2p2 f17r6b2p1 Markdown.fastlane displayLaneRead connectionRecovery.f17r5b4b5 burstReveal fastTail segmentSplit messageThunk.f17r4 MainTextBlock featureFlags.retire` | **13 files / 97 passed / 6 skipped** | 13/97/6 | ✅ 一致 |
| thunk | `vitest run --project renderer store/thunk/__tests__` | **12 files / 63 passed / 3 skipped** | 12/63/3 | ✅ 一致 |
| browser | `vitest run --project renderer-browser AgentChat AgentSessionMessages` | **6 files：5 passed（26 passed）**；`AgentChat.test.tsx` = 导入期 TDZ `Cannot access 'MermaidPreview' before initialization` | 同（pre-existing） | ✅ 一致 |
| typecheck web | `tsgo --noEmit -p tsconfig.web.json --composite false` | **exit 0** | exit 0 | ✅ 一致 |
| typecheck node | `tsgo --noEmit -p tsconfig.node.json --composite false` | **exit 0** | exit 0 | ✅ 一致 |
| lint oxlint | `oxlint <3 files>` | **0 warnings / 0 errors** | 0/0 | ✅ |
| lint eslint | `eslint <3 files>` | **exit 0** | exit 0 | ✅ |

> browser `AgentChat.test.tsx` TDZ：**pre-existing**——我新增的 verify 测试不导入 `AgentChat`，且 TDZ 发生在 `CodeBlockView/constants.ts` 的 `MermaidPreview` 循环依赖（F19-E4/F17R4/R8/F21 均已登记），与本修复无因果。

### 1.4 盲区扫描（同类过宽订阅）

`useDelegatedSubagentBlocks` 调用点 **3 处**：`AgentChat.tsx:175`、`AgentSessionInputbar.tsx:386`、`useDelegatedSessions.ts:107`（后者被 `Sessions.tsx` 消费）——**均继承新窄订阅**，无重复缺陷。

同类「整表 `messageBlocks.selectEntities` 订阅」盘点：

| 位置 | 状态 |
|---|---|
| `AgentSessionMessages.tsx:135` | **仍是宽订阅**（默认 `equalityFn=undefined`＝引用相等；自带消融门 `__b3_ablate_asmsg` 默认关）— **display lane（显示道）**，非本刀范围 ⇒ **登记（跨刀口）** |
| `MessageOutline.tsx:31` / `Blocks/index.tsx:303` / `MessageMenubar.tsx:236` | 已窄化（F17 R6-St2 a1：逐-id 恒等 equalityFn） ✅ |
| `useChatContext.ts:106` | 事件回调内 `store.getState()` 读取，**非订阅** — 无问题 ✅ |

> 盲区结论：本刀范围内（委派 hook 链）无遗留同类缺陷；`AgentSessionMessages.tsx` 的宽订阅为**同构但异域**问题，已登记，不在本刀范围。

---

## 2. 通道 B（机械活测 MDLT · 端到端）

### 2.1 器械与触发路径

- **器械**：`D:\eureka_agent\test_reports\f17_r4\d\r6\b3\p0\b3p2fix_live.py`（既有 P2 MDLT 探针，`B3P2_FIX.md` 同源）——launch dev（slot 0，vite 5175/cdp 9334/api 23335，自管桥 8772）→ doc-start 装 ST1B 仪器 → `#/agents` 就绪门（store＋textarea）→ 合成挂载 `main_text` 目标块（6000 字符）→ 测「目标块更新」与「孤儿块更新」两相位 → 读 `__st1b.commits[]` 的 `root_ms/total/mb` ＋ `AgentChat`/`AgentSessionInputbar` 重渲命中 ＋ `PerformanceObserver('longtask')`。
- **触发**：`store.dispatch(updateOneBlock)`（**与真实流式路径同一条 store action**）。本批两跑：
  - Run A `--gate-default 0` = 修复态（窄订阅，默认）；
  - Run B `--gate-default 1` = 消融态（`window.__b3_ablate_delsub=1` ⇒ `equalityFn=undefined`＝引用相等 ⇒ **复现旧整表宽订阅唤醒**）。
- **消融回红机制**：门控**只改 equalityFn**（产品码零改动），`delsub_hits` 命中计数证明门控生效。

### 2.2 结果（页钟 ms · 两跑均 valid：目标块确挂载 `mb` 含 synth mid）

| 相位 | 门控 `delsub_hits` | TGT `root_ms` (×3) | ORP `root_ms` | `inputbar`/`agentchat` | longtask max | ncomps |
|---|---|---|---|---|---|---|
| **GREEN**（A · 修复态窄订阅） | 0 | **10.0 / 10.3 / 10.4** | **3.0** | **0 / 0** | **0（无 longtask）** | 182 |
| **RED**（B · 消融＝旧宽订阅） | 55 | **88.0 / 75.8 / 83.1** | **64.8** | **1 / 1** | **139 / 125 / 139 / 108** | 202~203 |

**对照判读**：

- **调用点重渲翻转**：同一 `updateOneBlock`，旧宽订阅提交含 `AgentChat`＋`AgentSessionInputbar`（`inputbar=1`），修复态**不含**（`inputbar=0`）— 订阅源修复的直接证据（ncomps 203→182 亦印证）。
- **孤儿块（最纯对照，不被任何消息渲染）**：其提交成本**只**来自订阅广播 ⇒ **64.8ms → 3.0ms（~21.6×）**。
- **目标块**：88.0/75.8/83.1ms → **10.0/10.3/10.4ms（中位 ~8.1×）**，且 longtask(≥50ms)**完全消除**。
- 与实施者 B3P2_FIX.md §2 量级一致（RED 目标 73~87ms/孤儿 57.5ms；GREEN 目标 12~18ms/孤儿 2.0ms）。本会话 RED 略高、GREEN 略低，方向与量级吻合。

### 2.3 crown 判据（跨-uob 可见帧间隙 p95 ≤16.7ms）

- B3-P0 定义：pre-fix 跨-uob rAF 帧间隙 **p50 127.0 / p95 162.3ms**（远超 16.7ms＝帧预算）⇒ 红。
- 本器械**未直接 dump raf-gap**；以**主线程遮挡直接证据**为代理：RED 每提交 longtask **108~139ms**（≫50ms，即帧被顶掉）；GREEN **无任何 longtask**、提交 **~10ms** ⇒ 跨更新帧间隙**上界 ≈ 单次提交 ~10ms ≤16.7ms** ⇒ **绿**。
- ⚠️ **器械边界（如实登记）**：本器械测窗内页面 rAF 采样仅 ~10~11/s（`raf_per_s_default`），而外部 env-check 为 **115~120/s** — 疑为测窗内窗口失焦导致的 rAF 节流伪影（`b3p2fix_live.py` **无 env-keeper**，仅一次性 unthrottle）。故**未用 raf-gap 直测 crown**（避免器械假红），crown 以 longtask 有无 + 提交 root_ms 代理判定。literal raf-gap p95 复测需带 env-keeper 的 `b3_seq.py` 路径（需共享核，见 §4）。

### 2.4 器械自检（观测动作确发生 · §4.13）

| 自检项 | Run A（GREEN） | Run B（RED） | 判定 |
|---|---|---|---|
| 就绪门（store＋`#/agents`＋textarea） | `ready_default.ta=2` | `ta=2` | ✅ |
| 合成目标挂载（`setup.ok` + TGT `mb` 含 synth mid） | injected=true / TGT mounted=Y | injected=true / TGT mounted=Y | ✅ |
| `__st1b` 仪器在场 | `st1b_present=true`, commits_n=67 | true, commits_n=60 | ✅ |
| 门控命中（区分力·对照） | `delsub_hits=0` | `delsub_hits=55` | ✅ |
| 观测区分力（非恒真） | `inputbar=0`（无重渲） | `inputbar=1`（有重渲） | ✅ |
| env（rAF 非节流，external） | env-check raf=115/s | env-check raf=120/s | ✅ |
| 单会时限（§4.16 v32 ≤5min） | ~58s | ~57s | ✅ |

> **无效相位如实登记**：两跑的 `gate_on` 相位（reload 后）均 `mb=[]`（会话/topic 丢失 ⇒ `selectDelegatedSubagentBlocks` 返回常量 `EMPTY_DELEGATED_BLOCKS` ⇒ 门控态下也**不**重渲）——非产品绿，为**器械相位失效**；本报告 RED 主证取 **Run B 的 `default`（首挂载、会话有效）**，非该无效相位。

---

## 3. 判定

**判定 = 闭合（订阅面修复因果坐实）**，依据：

1. **通道 A 全绿**（独立复跑，含红先证两跑 + 边界）。
2. **通道 B 红/绿/消融三态独立复现**：单一自变量（`__b3_ablate_delsub`）翻转 ⇒ 调用点重渲 1→0、提交 75~88→10ms、孤儿块 64.8→3.0ms、>50ms longtask 由 108~139ms 降为 0。因果链闭合。
3. **器械自检通过**（观测动作确发生 + 判据有区分力 + 两跑口径一致）。

**残余（如实）**：目标块**自身**渲染 ~10.0~10.4ms（实施者报 12~18ms）——**≤16.7ms 单帧预算，未超预算**（与任务预设「仍需标部分闭合/待后续」不同：本测未复现为超预算）。该残余属**本刀范围外**（流式期目标块渲染抑制 / 多更新叠加，F17 后续刀口）。

---

## 4. 边界与未决（非阻断）

| # | 边界/未决 | 性质 | 处置 |
|---|---|---|---|
| B-1 | **未跑「真实核 prompt-injection 端到端」**：本批触发为 `store.dispatch(updateOneBlock)`（与真实流式同一条 action，因果faithful），但未走 §4.13「textarea 注入 → 真实 agent 行为链」 | 需**共享核/LLM**（当前 down）；拉起共享核＝跨支线共享面变更（§4.15 需协调）⇒ **超出本刀授权** | 登记，呈主干按需补 |
| B-2 | **crown raf-gap p95 未直测**（器械无 env-keeper，测窗 rAF 节流伪影）| 器械能力边界 | 以 longtask/root_ms 代理判定；literal 复测需 `b3_seq.py`+env-keeper（需核）|
| B-3 | `AgentSessionMessages.tsx:135` 同类宽订阅（display lane） | 异域、同构 | 跨刀口登记，不在本刀范围 |
| B-4 | 目标块自身渲染残余 ~10ms | 后续刀口 | F17 后续（流式期渲染抑制）|

> **未触发价值判断 / 未改产品码 / 未越权拉 GN-004**，故无停手上报项。

---

## 5. 回退

- **产品码回退**（若需）：删 `selectDelegatedSubagentBlocks` + `EMPTY_DELEGATED_BLOCKS` + `shallowEqual` 导入，恢复 hook 为 `useAppSelector(selectEntities) + useMemo/prevRef`（逐行依据见 `B3P2_FIX.md §8`）。门控 `__b3_ablate_delsub` 默认关、可回退。**最终磁盘态 = 修复态**（本会话已核验 `useDelegatedSubagentBlocks.ts` 为窄订阅 + `shallowEqual`）。
- **验证产物回退**：删本会话新增的 `useDelegatedSubagentBlocks.verify.test.ts`（未提交，工作区增量）。
- **不 commit**（遵纪律）。本会话**未改任何产品码**；仅新增 1 个测试文件 + 本报告（`b3\` 域）。

---

## 6. 产物索引 / 命令

| 件 | 位置 |
|---|---|
| 通道 A 新增验证用例 | `cherry-studio-v1.9/src/renderer/src/hooks/agents/__tests__/useDelegatedSubagentBlocks.verify.test.ts`（9/9） |
| 通道 B Run A（GREEN） | `b3\p0\runs\B3P2VERIFYA\b3p2fix_B3P2VERIFYA.json` |
| 通道 B Run B（RED） | `b3\p0\runs\B3P2VERIFYB\b3p2fix_B3P2VERIFYB.json` |
| 通道 B 运行台账 | `b3\p0\B3P0_RUNS_STATUS.md`（[b3p2fix] 行） |

```powershell
# 通道 A
C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd exec vitest run --project renderer useDelegatedSubagentBlocks.equiv
C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd exec vitest run --project renderer useDelegatedSubagentBlocks.verify
# 通道 B（slot 0 串行独占；各自 ~1min <5min）
python b3p2fix_live.py --tag B3P2VERIFYA --gate-default 0
python b3p2fix_live.py --tag B3P2VERIFYB --gate-default 1
```

> 收尾核查：实例/桥已按自有 PID 精确关停；5175/9334/23335/4100/8772 段无监听；无残留 electron；空闲内存 7768MB。
