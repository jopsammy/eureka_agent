# F20 W0 器械校准 + W3/O12-phase1 ⑤ 分解 —— 报告

> **任务**：F20 停止语义支线 · W0（器械校准，交付 1）+ W3/O12-phase1（⑤ 分解 → 定刀建议，交付 2）；以只读观测为主。
> **纪律**：显式调用 `popper-sword-coding`（红先证 / 器械自检 / 观测层先于判定层）；**不改产品代码 / 桥 / 他线锚点**；**不重启 dev/核/桥**；单次 ≤5min（§4.16 v32）；收尾按 PID 精确。
> **环境**：vite 5173 / CDP **9333** / api 23334 / 核 4096 / 桥 8770（与 `test_reports/runtime_ports.json` 一致，dev-default offset 0）。
> **观测动作**：本轮新增探针 20 次调用（w6L）；有效 W0 观测 18 轮、干净校准基线 6 轮（n≥5）；每轮均先 `pw_prewarm` 唤醒 CDP。

---

## 0. 方法摘要

| 部分 | 观测面 | 判据 | 红先证 |
|------|--------|------|--------|
| **W0 校准** | in-page watcher（MutationObserver + setInterval 8ms + `store.subscribe` + PerformanceObserver longtask + rAF），判据等价 `mb_converged`（performance.now 分辨率） | `calibrated_t_conv` = 点击 → **DOM 实际翻转**（端到端）；同轮记旧标签 `t_conv` | I8 #1/#2 |
| **W3 分解** | ① dev stdout C2 帧锚（t0）；② store 订阅者（t3 dispatch 级）；③ watcher 块级/组级 DOM 锚（t5）+ 观测回调（t6） | ⑤ 拆 t0~t6；t5 分块级终态翻转 / 组级收敛翻转；帧 spread vs 块间间隙隔离受理串行 | I8 #3/#4/#5 |

**观测隔离（关键器械修正）**：每轮 watcher 需先 `reload` 整页（清除历史 watcher 僵尸 Redux 订阅者 / 定时器 / MO）——否则跨轮 `store.subscribe` 泄漏会污染 `blockTermSeq`（实证：未 reload 轮 `n_block_term_flips`=4~12 混入历史会话块）。**本报告 W3 数据一律取自 reload+无污染轮**（`n_block_term_flips == 场景子数 == 2`）。reload 非重启栈（dev/核/桥不动）；仅重置渲染层。

**器械自检（观测动作发生性）**：6/6 干净轮 `selfcheck.all_ok=True`（watcher `evals>0` ∧ 点击前 `pre.conv=False` ∧ 每轮含 `conv=true` 标记 ∧ C2 帧数==子数 ∧ 点击命中按钮）。

---

## 1. W0 器械校准（交付 1）

**旧标签偏早实证**：旧口径 `t_conv`（b63k2 采样循环：**先记 `dt` 再 `await ev(MB_JS)`**）在提交期主线程忙时被拖后返回，标签系统性**早于**真实翻转。校准版改采 watcher 的 DOM 实际翻转（performance.now 分辨率）。

### 1.1 校准后基线（n=6 干净轮，主口径）

| 指标 | p50 | p95 | 样本 |
|------|-----|-----|------|
| **校准后 `t_conv`**（点击→DOM 翻转） | **1.962s** | **2.313s** | 1.684/2.061/1.788/1.863/2.128/2.374 |
| 旧标签 `t_conv` | 1.577s | 1.901s | 1.454/1.525/1.498/1.629/1.978/1.671 |
| **标签偏移**（校准−旧，正=旧偏早） | **+0.262s** | +0.662s | 0.230/0.536/0.290/0.234/0.150/0.703 |

**全体有效观测（n=18，含 reload 前轮）**：校准 p50 **1.927s** / p95 **2.334s**；旧标签 p50 1.595s；偏移 p50 0.344s。与刺探 B（偏早 ~0.38s）同向、同量级。

**判定**：旧口径 **系统性低估真实收敛 ~0.15~0.70s**。按校准后口径，G1（`t_conv ≤2s`）**p50 恰在临界（1.96s）、p95 超线（2.31s）**——旧口径下的「贴线/偶绿」是观测伪影。**这也解释了 O12 的必要性**：真实收敛中约 0.55s 是 ⑤ 产品段（见 §2），可压缩而未被旧口径反映。

### 1.2 W0 红先证（I8）

- `W0-calibrated-later-than-label`：RED（反事实「校准==旧标签」期望 AssertionError）+ GREEN（6/6 偏移 >0）→ **判据有效** ✅
- `W0-instrument-selfcheck-all`：RED（反事实「观测未发生」）+ GREEN（6/6 自检全过）→ **判据有效** ✅

---

## 2. W3 / O12-phase1 ⑤ 分解（交付 2）

### 2.1 t0~t6 分段表

| 段 | 定义 | 观测手段 | 结果 |
|----|------|----------|------|
| **t0** | C2 终态帧发射（main → dev stdout） | dev 日志解析（`childSessionId` 匹配） | 锚；**同轮两帧 spread ≤ 1ms**（两帧几乎同时发出） |
| t1 | renderer `onChunk` 收帧入口 | 不可分测（产品 bundle 内部，无插桩点） | **当前不可判定**（合并进 t0→t3） |
| t2 | `handleSubagentTerminal` 入口 | 不可分测 | **当前不可判定** |
| **t3** | `dispatch(updateOneBlock)` 落 store | `store.subscribe`（dispatch 级观测） | **块1: t0 + 中位 0.006s；块2: 块1 + 中位 0.386s** |
| t4 | React 起渲 | 不可分测（无 `__st1b` / Profiler 挂点） | **当前不可判定** |
| **t5** | commit / DOM 锚 | MutationObserver（`data-delegation-running/-stopping`、`[data-subagent-stopping]`、块状态） | 块级随 t3；**组级收敛（badge 撤场）= 块2 + 中位 0.166s** |
| **t6** | 观测回调 | watcher tick（8ms） | t5 + 0~8ms |

> **观测能力诚实边界**：t1/t2/t4 无产品侧插桩点（本会话禁重启 + `subagentTerminal.ts` 无 toggle），仅能合并为「t0→t3 = 中位 0.006s」的整段下界；t3/t5/t6 为可测。**t1/t2/t4 的分段细分须 W3-phase2 产品侧插桩**（见 §3.3）。

### 2.2 ⑤ 产品段分段（n=6 干净轮）

**场景**：2 个 background task 子（复用 b63k2 场景 harness）→ 就绪 → 点「终止」。

| 分段 | 定义 | p50 | 范围 | 占 ⑤ 比 |
|------|------|-----|------|---------|
| C2 帧 spread | t0 两帧发射差 | **≤0.001s** | 0~0.001 | ~0% |
| C2 → 块1 dispatch | t3(块1) − t0 | **0.006s** | 0.005~0.064 | ~1% |
| **块间（块1→块2 dispatch）** | = 受理循环内 `await persistFields(块1)` | **0.386s** | 0.197~0.541 | **~70%** |
| **组收敛间隙（块2→badge 清）** | = `await persistFields(块2)` + settle/clear | **0.166s** | 0.146~0.227 | ~30% |
| **产品段合计（t0 → DOM 收敛）** | t5(组级) − t0 | **0.548s** | 0.427~0.719 | 100% |
| （点击 → t0，非本条目标） | — | ~1.43s | 1.13~1.66 | — |
| 组头 `running→0` | 早于终态帧（stop intent 驱动） | ~0.17s（点击后） | 0.15~0.28 | — |
| 主线程 max longtask | PerformanceObserver | ~220ms | 192~319 | — |

### 2.3 两锚判定（块级 vs 组级，F18 §13.2-3）

- **块级终态翻转**（`updateOneBlock` → 块 status=FAILED）：块1 @ t0+0.006s，块2 @ 块1+0.386s。
- **组级收敛翻转**（`data-delegation-running→0` ∧ `data-delegation-stopping` 撤场 ∧ 块全终态）：@ 块2+0.166s。
- **判定 = 被受理串行隔开的多个 commit，非同 commit**：
  1. **C2 两帧 spread ≤ 1ms**（帧同刻到达，排除「上游帧发射串行」解释）；
  2. 块1 dispatch 紧贴帧到达（+0.006s）；
  3. 块2 dispatch 落后块1 **0.386s**，其间**无新帧到达** ⇒ 间隙由**渲染侧受理逻辑**产生；
  4. 组级收敛再落后块2 **0.166s**（settle/clear 排队于 persist 之后）。
  ⇒ 块级锚与组级锚**非原子**，被两段 persist 等待串行隔开。**直接决定 b) 项（受理串行化）预期收益：~0.55s 可压。**

### 2.4 受理串行化证伪分析（`subagentTerminal.ts:161-204`）

产品代码（F20 C2 资产，实读 `src/renderer/src/services/subagent/subagentTerminal.ts`）：

```
160  if (matched.length > 0) { persistFields = (await import('@renderer/services/delegationAbort')).persistDelegationBlockFields }
161  for (const block of matched) {
163    if (PROTECTED.has(block.status)) { skipped++; continue }
167    const changes = {...status: terminalBlockStatus(terminal)}
175    deps.dispatch(updateOneBlock({ id: block.id, changes }))   // ← t3 dispatch（块级翻转）
176    if (persistFields) {
179      await persistFields(block.id, changes, block)             // ← await（块间串行点）
180    }
184    written++
185  }
187  subagentStateRegistry.settleFromEvidence(childSessionId, terminal, ...)  // sync
203  clearSubagentStopIntent(childSessionId)                     // ← badge 撤场（组级翻转）
```

**证伪结论**：
- 两 dispatch 之间**唯一 await** = `await persistFields(block1)` ⇒ 块间 0.386s 归属该 persist 等待（`persistDelegationBlockFields` = `db.message_blocks.update()` Dexie 写）。
- `settleFromEvidence` + `clearSubagentStopIntent` **排队于全部 persist 之后** ⇒ 组级收敛间隙 0.166s = `await persistFields(block2)` 的尾随。
- **onChunk 位序（a 项）证伪为非瓶颈**：C2 帧到达后块1 dispatch 仅 +0.006s ⇒ 状态帧**未被流式 delta FIFO 拖延**（停止时无竞争 delta）；a 项本场景 **≈0**。
- 签名吻合刺探 B「首块 +0.24s → 全收敛再 +0.22s」第 2 段（本批主线程更忙时两段均放大到 0.39/0.17s）。

### 2.5 在线消融（尝试与结论）

- **尝试**：`--ablate-ms 150` page 内对 `message_blocks` store 的 IDB `put/add` 注入 150ms 延迟（`IDBObjectStore.prototype` 包装 + `onsuccess`/`addEventListener('success')` 双路拦截），验证块间间隙是否随 persist 延迟同步增长。
- **结果**：`ablate_read.calls = 0`（2 次尝试）——Dexie 经其自有 Promise 包装（疑 `openCursor`/`modify` 路径）**未走被拦截的回调挂载**；`window.db` / `window.Dexie` 均未暴露，无 Dexie 级句柄。⇒ **在线消融 = 当前不可判定**（不得降级为概率性测试冒充，`popper-sword-coding` fallback_and_escalation）。
- **替代证据链（已成立）**：§2.3 的**结构隔离**（帧同刻到达 + 块间无帧）+ §2.4 **静态唯一 await** = 串行化的承重判据；未直测者 = 「摘除该 await 后间隙是否归零」（须 §3.3 产品侧 A/B）。

### 2.6 W3 红先证（I8）

| 判据 | RED（反事实期望 AssertionError） | GREEN | 有效 |
|------|----------------------------------|-------|------|
| `W3-two-anchor-positive-gap` | 「块间/组收敛零间隙」 | 6/6 块间>0 ∧ 组间隙>0 | ✅ |
| `W3-block-gap-not-frame-arrival` | 「块间 ≤ C2 帧 spread」 | 块间 >> 帧 spread（≥0.1s 差） | ✅ |
| `W3-product-segment-nontrivial` | 「产品段 ≈0」 | 6/6 产品段 ≥0.1s | ✅ |

---

## 3. 定刀建议（交付 2）

### 3.1 刀口

| 项 | 内容 |
|----|------|
| **文件:行** | `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentTerminal.ts` **:161-204**（受理循环 `:161-185` + `settle/clear` 排队 `:187-204`） |
| **主刀** | ① **批量 dispatch 先行**：循环内先对所有 `matched` 块 `dispatch(updateOneBlock)`（使块级终态翻转合并进同一 React commit）；② **`settleFromEvidence` + `clearSubagentStopIntent` 提前**至 persist 之前/并行（badge 立即撤场）；③ **persist 改 fire-and-forget 或 `Promise.all`**（不阻塞 commit/组收敛）。 |
| **预期收益** | ⑤ 产品段 **~0.55s → ~0.05s**（仅剩 帧→dispatch→commit）；校准后 `t_conv` **p50 ~1.96s → ~1.45s、p95 ~2.31s → ~1.80s** ⇒ **G1（≤2s）p50/p95 双双转绿**。 |
| **风险** | 低-中。①**持久化时序**：persist 由「阻塞式」改「并行/后台」——失败路径本已 try/catch 非致命（内存态保留），仅缩短崩溃持久化窗口；②**MB-2 锚语义不变**（F18 固化）：仍是「running==0 ∧ stopping 撤场 ∧ 块全终态」，本刀使块级/组级更原子（**改善** F18 §9.4-2 的「可观测原子一致」）；③**禁旁路订阅反模式**：批量 dispatch 仍走 `updateOneBlock`（同一 store action），未绕过订阅、未强制重渲——不触 F18 底线。 |
| **是否触 F17/F18 资产** | **否**。该文件 = **F20 C2 资产**（协同 MD §14.1 已更正口径；文件头「F20 C2-3 / Task 7」）；`subagentStopIntent` = F20 C1 资产。**不触 F17（`turnConvergenceSentinel`/`useDelegatedSubagentBlocks`）、不触 F18（`DelegationGroup`/`SubagentBlock`）**。⇒ **O12-phase2 无需发起跨支线协同**（I-4/I-7 零违反）。 |
| **W4 验收** | 无须改他线代码；建议 **W4 联合复验时请 F18 复跑受面基线 39 项**（锚语义/呈现零改动 → 应为无损），并按 §五 G1 复跑校准探针 `w6_p1p2_b63L.py` 取 p50/p95。 |

### 3.2 实施前提（诚实登记）

- **W3-phase1（本批）= 分解（非改码）**：刀口具名 + 分段数据齐；**实际改码 = W3-phase2**，须人类波次放行（O12 已立项，phase2 = 定刀实施）。
- 改码走 F20 变更纪律：先写变更档（`YYYYMMDD_模块0_...`）+ 红先证两跑 + 削面基线（renderer/main）+ GN-004 类复核 + 锚点回填。

### 3.3 产品侧消融计划（W3-phase2 前置，补 §2.5 空档）

- 在 `subagentTerminal.ts` 加**默认关** A/B 门控（F20 资产、`globalThis.__f20_term_batch`）：旧=串行 await；新=批量 dispatch + settle/clear 先行 + persist `Promise.all`。
- 用 `w6_p1p2_b63L.py` 的 reload + watcher 在 page 内切门控（module 级门控须 reload 生效——探针已带 reload），对比 **块间间隙/组收敛间隙**：旧 ~0.39/0.17s → 新应 → ~0.01s。**此即 §2.5 缺失的移除消融**，落地于 phase2（须人类放行改码）。

---

## 4. 器械自检 / 红先证证据

- **器械自检**：6/6 干净轮 `selfcheck.all_ok=True`（逐项 `watcher_evals_gt0`/`pre_conv_false`/`has_conv_mark`/`c2_frames_eq_children`/`click_hit`/`click_found`）。
- **红先证 I8（5/5 判据有效）**：W0 2 条 + W3 3 条（§1.2 + §2.6），RED 侧全抛真实 `AssertionError`、GREEN 侧全过；明细见 `wL_aggregate_out.json.i8`。
- **观测隔离自检**：reload `timeOrigin_changed=True`（6/6）；干净轮 `storeEv_n=2`（仅本轮 2 子终态翻转，无历史污染）。

---

## 5. 产物清单 + SHA256

| 产物 | 路径 | SHA256 |
|------|------|--------|
| 校准/分解探针 | `test_reports/f20_live/wave/w6_p1p2_b63L.py` | `3EEBDD6F41E6D73A0FDA4BF213B928BCA5587780621B8038B01EA46BFCAE6585` |
| 聚合+红先证 | `test_reports/f20_live/wave/wL_aggregate.py` | `68F7ECB6E270A8893DEC4C3C954EC1B6E8245309CAC1EF945B135AF960EFCB47` |
| 聚合证据 | `test_reports/f20_live/wave/wL_aggregate_out.json` | `4F73BC61321C5DF83229102205A0B7A83D88E5BAED32DFA1A0976C998C4D1FBF` |
| recon 探针 | `test_reports/f20_live/wave/_wL_recon.py` | `8B18AE0DAF7985AF733C84529151775BF855BB57A04D5BF86A743AD04F606F39` |
| 干净轮证据 ×6 | `test_reports/f20_live/wave/w6L_20261009_{234753,234840,235234,235319,235409,235503}.json` | `55B5955A…EA54` / `29455EE2…18FA` / `AD9FEE01…328C` / `35D3E821…3B11` / `9EE05243…8708` / `782E3DDD…821F` |
| 本报告 | `test_reports/f20_live/wave/b6_waveW0W3_report.md` | （本文件） |

---

## 6. 不确定项 / 当前不可判定

1. **t1/t2/t4（产品内部段）**：无插桩点 ⇒ **当前不可判定**；合并为 t0→t3 整段（中位 0.006s）。属 W3-phase2 产品侧打点域。
2. **在线移除消融**：IDB 层拦截无效（`calls=0`）、无 Dexie 句柄 ⇒ **当前不可判定**；替代 = §3.3 产品侧 A/B（phase2）。
3. **样本边界**：干净 n=6（各 2 子）；「多块连续终态帧叠加」（≥3 子）形态未采（场景固定 2 子）——块间间隙应随子数线性叠加（串行化推论），待 phase2 3 子复验。
4. **校准后基线样本量**：干净 n=6（≥5 达标）；reload 前 n=12 受历史 watcher CPU 负载轻度影响（已由 reload 修正）。
5. **F18 观察项（非本批）**：探针 `data-delegation-running` 读首组（多委派组场景未采）——本批单组，注册为后续修订。

---

## 7. verdict

- **W0**：✅ 完成。校准后基线（n=6 干净轮）**p50 1.962s / p95 2.313s**（旧标签 p50 1.577s，偏早 +0.262s）。**旧口径系统性低估真实收敛**。
- **W3/O12-phase1**：✅ 分解完成 → **定刀 = `subagentTerminal.ts:161-204` 受理串行化**（块间 `await persistFields` ~0.39s + settle/clear 尾随 ~0.17s = ⑤ 产品段 ~0.55s 的 ~100%）。**不触 F17/F18 资产**（F20 C2 自有文件）。**在线消融 = 当前不可判定**（已给产品侧 A/B 计划）。
- **场景就绪 / 观测动作**：全部成立（自检 6/6）⇒ 结论为**有效观测**，非「不可判定」。
