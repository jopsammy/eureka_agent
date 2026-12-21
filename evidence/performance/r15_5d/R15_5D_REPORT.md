# R15.5d · F2（终态扇出合并）修复报告

> 角色：**R15.5d F2 修复中层**（group lead）。**不自闭合**；最终验收归上级 / 人类。
> 纪律：G0（Zero/lelouch）→ `popper-sword` → `popper-sword-coding`；先布探针后判定；红归因锚三件套；探测候选不写成结论。
> 人类授权：**Q-L2**（允许查 / 改 commit→DOM flush 路径）。**R16 未启动**；未碰 E4b / IS / 共享面；未写 `current-note.md`。
> 组级契约：`test_reports/r15_5d/CONTRACT.md`。上游：`test_reports/r15_5c/R15_5C_REPORT.md`。

---

## 0. 结论先行

1. **F2 已实施并回归通过，但未达绿**：`D_DOM p50` **339.2 → 199.7（−139.5ms，−41.1%）**，仍 **> 100**（目标 ≤100）。
2. **`D_commit` 的"+57.1ms 劣化"不可采信**：独立复核判 **`CONFOUNDED`**（D-T4）——green 期间宿主 avail 仅 6147–6385MB、6/12 例被 F40 `BLOCKED(resource_avail_low)`，而未改代码段 `A_main` p50 同时 +39%（整机变慢的独立指示器）；且 localStorage 写移出 updater 使测量窗口位移。⇒ 记为 **`UNDECIDABLE`**，不作产品结论。
3. **方向性收益稳健**：在**更差**的宿主环境下测得 **更好**的 `D_DOM`（−41%）；`D_DOM` 全部 6 例 168.5–270.1，即使按负载修正也难以回到 ≤100。
4. **语义红线 6/6 通过**（逐条读码 + 动态 `ui_flips` 6/6 + 静态 diff）：`completed/unknown` 未合并；`endedAt` 单调判据逐字未动；`noteRunIdEvidence` 仍先于 `rememberTerminalFact`；bridge detail **未加** `runId`；保护集守卫仍在 dispatch 前；`shared` / `flushSync` / 串行回退三路行为未改。
5. **停手**：F2 为**有界有效但不充分**。要达到 ≤100 需要 **F1（产品默认值 nplus）** 或 **F3（module12 label/canvas 降本 + 重建 dist）** —— 两者都超出本轮写面与 Q-L2 边界。**R16 不启动。**

---

## 1. 写面登记（s0401 判定：`ALLOWED`，人类 Q-L2 + 本轮任务书显式指定）

`cherry-write-surface.md` 新增 **R 组（R15）** 行（逐文件、不泛化）：

| 文件 | 允许区段 | 本轮实际写入 |
|---|---|---|
| `R/services/subagent/subagentTerminal.ts` | `handleSubagentTerminal` 收口调用序 | ✅ |
| `R/pages/agents/hooks/useClusterTerminalFacts.ts` | 旧 per-hook `onTerminal` apply 区段 | ✅ |
| `R/services/subagent/terminalFacts.ts` | `notify` 批处理原语区段 | ✅（新增 `runFactsBatch`，add-only） |
| `R/pages/agents/components/ClusterTreeTrigger.tsx` | 仅当 F2 必须时 | **未改**（设计判定不需要） |
| 三个文件同目录 `__tests__/**` | 仅 R15 断言区段 | ✅（新增 3 个测试文件） |

未写：`public/`、主进程、module12 与 dist、产品默认开关值、`current-note.md`。改前备份 + sha256：`test_reports/r15_5d/backup/{*.bak,改前sha256.json}`。

---

## 2. 红先证（A_clean，fresh provision，sessions=0）

| 项 | 值 |
|---|---|
| valid / attempted | **7 / 9**（batch1 3/3 · batch2 1/3 · batch3 3/3；每实例 ≤3 attempted） |
| `D_DOM` 逐值 | 285.4 / 36.1 / 466.0 / 29.3 / 339.2 / 518.7 / 341.1 |
| **p50 / p95 / min / max** | **339.2** / 502.89 / 29.3 / 518.7 |
| `D_commit` p50 / p95 | 132.8 / 175.88 |
| 判定 | **`RED_CONFIRMED`**（n=7≥6 且 p50=339.2>300） |

- 分布双峰（快簇 29.3/36.1，慢簇 285.4–518.7，5/7 落慢簇）；**未挑样、未剔除、未 retry 同号**。
- invalid 2 例：`c05 route_mismatch:None!=chunk`、`c06 ui_anchor_zero_no_render_defect_claim`（dom_hits=0，按纪律**不判渲染缺陷**）；`D_DOM=null` + `null_reason`，**未读成 0**。
- 器械自检 7/7：DOM 命中 1 / needle_found 2 / 端口 owner ∈ 自起树 / raw+五分量齐。
- 同码历史对照（**非本轮样本**）：R15.5c A_clean p50=415.5(n=6)、X0 p50=441.1(n=7)。

---

## 3. F2 实施（3 文件，最小面）

### 3.1 `terminalFacts.ts` — 单次 notify 批原语（add-only）
`notify` 拆为 `notifyNow` + 批深度；新增 `export const runFactsBatch`。**只抑制通知**，写入顺序 / `endedAt` 单调 / run 门证据顺序全部不动。

### 3.2 `subagentTerminal.ts` — 单次同步收敛段
- `matched` 扫描提前（纯读）；动态 `import()` **先发起不 await**（保证仍在帧入口同一同步 tick）。
- `serial === true`：**旧串行路径逐字保留**（bridge 先发 → await import → 逐块 await persist → settle → clear）。
- 批量路径：`converge()` 内顺序 **bridge → 块 dispatch → settle → clear**，全程无 `await`；持久化在 `converge()` 之后，仅针对实际写入（非 protected）块，`changes` 与 dispatch 同一份。
- 守卫 `SUBAGENT_TERMINAL_PROTECTED_STATUSES` 原样在 dispatch 前；bridge detail 字段未增删（**未加 runId**）。

### 3.3 `useClusterTerminalFacts.ts` — updater 纯化 + 单次 notify
- `runFactsBatch(() => { noteRunIdEvidence(...); return rememberTerminalFact(...) })` —— 顺序不变。
- `factsRef` 渲染期镜像；`localStorage.setItem` **移出 `setFacts` updater**，值等提前 return（不再产生无意义 render）。
- `shared` / `flushSync` 两分支行为不变；**未新增**模块级 window 监听或 fanout 模块（本轮不做）。

> **未改 `ClusterTreeTrigger.tsx`**：hook 签名与两个调用点（`:845` / `:1174`）不变，nplus / layout memo / commit 探针语义不受影响。

---

## 4. 绿测（同一 arm / 同序 / 同档）

| 指标 | RED（pre-F2） | GREEN（post-F2） | Δ |
|---|---:|---:|---:|
| n_valid / attempted | 7 / 9 | 6 / 12 | — |
| **`D_DOM` p50** | **339.2** | **199.7** | **−139.5（−41.1%）** |
| `D_DOM` p95 | 502.89 | 261.08 | — |
| `D_DOM` min / max | 29.3 / 518.7 | 168.5 / 270.1 | — |
| `D_commit` p50 | 132.8 | 189.9 | +57.1 |
| `D_commit` p95 | 175.88 | 263.38 | — |
| `D_total` p50（参考） | 554.2 | 577.4 | +23.2 |

`D_DOM` 逐值：270.1 / 168.5 / 210.5 / 188.9 / 234.0 / 176.0（p50 **199.7**）。

**判定：`NOT_GREEN`**
- 判据① `D_DOM p50 ≤ 100` —— **不满足**（199.7）。
- 判据② `D_commit 不劣化` —— **`UNDECIDABLE(CONFOUNDED)`**（见 §5），不写成 FAIL，也不写成 PASS。
- 判据③ 语义红线 —— **通过**（§6）。
- 判据④ 器械 4 项 —— 6/6 全真；`D_DOM` 缺失一律 `null + null_reason`；`post_idle` 全 null = `f02r9b_instrument_off`（未伪造 0）。

> 观测（不写成结论）：`D_total` 基本持平而 `D_DOM` 大降、`D_commit` 大升 ⇒ F2 把工作从「commit 之后」搬到了「commit 之前」，**总量未减**。这与「单次收敛段先做 facts 再 dispatch」的结构一致，属候选解释，未做逐段归因。

---

## 5. 独立复核（GN-004，只读）

`test_reports/r15_5d/review/gn004.md` —— 总体 **`CAUTION`（警示放行）**，**无 HARD_BLOCK**。

| # | 发现 | 严重度 | 处置 |
|---|---|---|---|
| 1 | **测量混淆 `CONFOUNDED`**：red `avail_mb_min` 8321–10969，green 6147–6385（6/12 `BLOCKED(resource_avail_low)`）；未改代码段 `A_main` p50 +39% | 中 | `D_commit 劣化` 改记 **UNDECIDABLE**；`D_DOM` 方向稳健、绝对电平不与 red 直接相减 |
| 2 | **口径位移**：localStorage 写从 updater 内移到 `setFacts` 前，同一指标前后测的不是同一段工作（位移对新版有利，实测反而更慢 ⇒ 佐证环境因素） | 中 | 已登记；不改判据 |
| 3 | 绿 `NOT_GREEN` 经独立复算成立 | 中 | 采纳 |
| 4 | green summary 的静态度量行数（`+25/−0` 等）算错（实测 `+28/−1`、`+104/−54`、`+30/−17`）；「0 removed ⇒ 守卫未动」的推论路径不成立（结论仍对） | 低-中 | 见 `test_reports/r15_5d/CORRECTIONS.md`；结论以读码为准 |
| 5 | 「3 文件红先证」表述不实：`useClusterTerminalFacts.r15` 5 案属**回归钉**而非红先证 | 低-中 | 已更正 |
| 6 | `red_terminalFacts_batch.log` 来自已删除的临时测试文件，区分力靠 final test 内反事实断言保留 | 低 | 已登记 |
| 7 | 契约表述偏差（`n_min:3` vs 实际 n≥6；§4 写面漏列 `terminalFacts.ts`；串行路径「逐字」实为行为等价） | 低 | 已改 `CONTRACT.md` |
| 8 | 两 hook 实例仍各写一次 localStorage（设计 §4.3(c) 的单点写未落地）；`factsRef.current = facts` 在 key 切换窄窗与旧 updater 语义不同（未实测） | 低 | 登记残余，不判缺陷 |

**typecheck 归因**：`modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx(41,3) TS6133`（`canTerminateLifecycle` 未使用）—— 文件 mtime `2026-11-18 12:31:31`，早于本轮备份/写入，且本轮写面不含 `modules/**` ⇒ **非本补丁引入**；但无法判定它由同日哪一轮引入，**不宣称"长年遗留"**。

**越界检查**：`public/` 0、主进程 0、module12 dist 未改、`ClusterTreeTrigger.tsx` 未改、产品默认开关值未改、`current-note.md` 未写。

---

## 6. 语义红线核对（逐条）

| # | 红线 | 结论 | 证据 |
|---|---|---|---|
| ① | `completed/unknown` 不得合并 | **通过** | facts 值域仅 `cancelled/failed`；bridge 只接受二者；snapshot 逐 id 投影、不跨 id 聚合 |
| ② | 终止事实单调（不调小 / 不推后过期） | **通过** | `rememberTerminalFact` 单调判据逐字未动；batch 只抑制 notify |
| ③ | f39 run 门 | **通过** | `noteRunIdEvidence` 仍先于 `rememberTerminalFact`；bridge detail **无 `runId`** |
| ④ | 写者分权 / 禁降级 | **通过** | `SUBAGENT_TERMINAL_PROTECTED_STATUSES` 守卫原样，仍在 dispatch 前 |
| ⑤ | 防分叉（事件丢失仍收敛） | **通过** | 内存事实 + localStorage 均在 defer 之前落地；listener 隔离保留 |
| ⑥ | `flushSync` / `shared` / 串行回退三者语义 | **通过** | 三分支代码路径未改（串行为行为等价，非逐字） |
| 动态 | `attr_term` / `attr_state` 仍终态 | **通过** | valid 6/6 `ui_flips` 非空且 `path_detail.consistency=true` |

---

## 7. 回归（I1 叶实跑）

| 套件 | 结果 |
|---|---|
| `--project renderer`：7 个服务层文件（含新增 `terminalFacts.batch.r15`、`subagentTerminal.f2batch.r15`） | **7 files / 75 tests PASS** |
| `--project renderer`：3 个 hook 文件（含新增 `useClusterTerminalFacts.r15`） | **3 files / 29 tests PASS** |
| `--project renderer-browser`：`ClusterTreeTrigger.test.tsx` | **1 file / 22 tests PASS** |
| 失败数 | **0** |
| `typecheck:web` | **FAIL RC=2** —— 仅 module12 `ClusterTreeNode.tsx:41 TS6133`（非本轮引入，见 §5） |

红先证（新判据）：
- `runFactsBatch`：未批时 2 次 listener 调用 → 断言"1 次"失败（`backup/red_terminalFacts_batch.log`）。
- `subagentTerminal` 顺序：旧实现下「模块未 resolve 时块已 dispatch」为 0 次 → 断言失败（`backup/red_subagentTerminal_batch.log`）；改后 GREEN。

---

## 8. 是否可进 R16

**否。** 依据任务书停手条件 + `CONTRACT.md` §3：
- `D_DOM p50 ≤ 100` 未达成（199.7）。
- 进一步下降需 **F1（产品默认值 nplus）** 或 **F3（module12 label/canvas 降本 + 重建 dist）** —— 属默认值 / 跨仓 dist 决策面，超出 Q-L2 与本轮写面。
- 且 R16 门槛本身要求「修复/红绿完成（或人类明确接受当前产品态）」+ n≥21 分臂 —— 两者均未满足。

---

## 9. 残余（显式）

| # | 项 | 性质 |
|---|---|---|
| R15.5d-1 | `D_commit 劣化` 归因 | **UNDECIDABLE(CONFOUNDED)**：需在干净宿主（avail ≥8GB、无并发 agent）重跑 green 才能定量 |
| R15.5d-2 | green 6/12 例 `BLOCKED(resource_avail_low)` | 环境门，非产品红/绿；未计入 valid、未重试 |
| R15.5d-3 | F2 只合并了「通知/渲染轮次」，未减少**单次渲染成本** | 剩余 199.7ms 的逐组件占比未测（F3 的输入） |
| R15.5d-4 | 两 hook 实例仍各写一次 localStorage；未引入单点 fan-out 模块 | 设计未落地项（GN-004 #8），登记不判缺陷 |
| R15.5d-5 | `factsRef.current = facts` 在 `key` 切换窄窗与旧 updater 语义的差异 | 未实测；登记 |
| R15.5d-6 | `typecheck:web` 被 module12 `TS6133` 阻断 | 非本轮引入；需 module12 owner 清理 |
| R15.5d-7 | `green/summary.*` 的静态度量行数算错 | 已在 `CORRECTIONS.md` 更正，不改证据原件 |
| R15.5d-8 | `seq`（`__f02seq`）仍无有效提交计数 | 「补丁后是否恰好一次 facts render」= UNDECIDABLE |

---

## 10. 证据索引

| 内容 | 路径 |
|---|---|
| 组级契约 | `test_reports/r15_5d/CONTRACT.md` |
| 机制 / 扇出分析（只读） | `test_reports/r15_5d/analysis/f2_fanout.md` |
| harness（r15_5d 路径隔离副本） | `test_reports/r15_5d/_harness/**` |
| 红测汇总 | `test_reports/r15_5d/red/summary.{json,md}` |
| 绿测汇总 | `test_reports/r15_5d/green/summary.{json,md}` |
| 红测机器证据 | `test_reports/r15_5d/arms/clean/cases/c0*/**` |
| 绿测机器证据 | `test_reports/r15_5d/arms/clean/cases/g1_c*/**` |
| 改前备份 + sha256 | `test_reports/r15_5d/backup/**` |
| 红先证日志 | `test_reports/r15_5d/backup/red_*.log` |
| 回归日志 | `test_reports/r15_5d/backup/green_*.log`、`typecheck_web.log` |
| 独立复核 | `test_reports/r15_5d/review/gn004.md` |
| 证据更正 | `test_reports/r15_5d/CORRECTIONS.md` |
| rules-6 变更档 | `.trae/documents/20261118_模块12_F2终态扇出合并.md` |

---

## 11. 委派台账

| 节点 | 角色 | subagent_type | task_id | 状态 |
|---|---|---|---|---|
| D1 扇出只读分析 | 叶 | `general` | `ses_e116b895cffexdxp2iVApJMepU` | 已完成（只读） |
| M1 红测（3 批次） | 叶（续接 1 次） | `general` | `ses_e116b7247ffefacPwDdP10NocK` | 已完成 |
| I1 F2 实施 + 回归 | 叶 | `general` | `ses_e1154bfb8ffeK0QNME0nUExQCP` | 已完成 |
| G1 绿测（4 批次） | 叶 | `general` | `ses_e114e5570ffeF3Um5QJTkAJU11` | 已完成（STOP 汇报） |
| V1 独立复核 | 独立观察 | `GN-004` | `ses_e1130f772ffecSXo7CbjR1nsCs` | 已完成（CAUTION，无 HARD_BLOCK） |
| R15.5d 中层 | 中层 | 主线程（非 subagent） | — | 停手汇报，不自闭合 |

> 拓扑复核：D1 ∥ M1 并行（只读 + 重装置，互不争写面）；I1 依赖 D1 设计 + M1 红证；G1 依赖 I1（单重栈串行）；V1 在 G1 后（避免与延迟敏感测量争 CPU）。未建下级中层：本轮无跨支线的组级共享契约（仅本支线单栈）。
