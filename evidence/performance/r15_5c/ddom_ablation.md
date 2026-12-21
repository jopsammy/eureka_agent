# R15.5c L5 · D_DOM（commit→DOM）消融定位

> 角色：R15.5c L5 叶（`test_reports/r15_5c/CONTRACT.md` 已读；上级冻结口径不漂移）。
> 纪律：G0（Zero/lelouch，叶）→ `popper-sword` → `popper-sword-coding`；先布探针后判定；红归因锚三件套；探测候选不写成结论。
> 冻结事实（未重测）：A_clean `D_DOM p50=415.5`（n=6）⇒ PRODUCT_PATH。
> 本文件 = `ddom_ablation.json` 的叙述层（数值以 JSON 为准）。

---

## 0. 结论（含证据边界）

**415ms 不是「commit 没把终态属性写进 DOM」。** 探针 A 实测：`f02SetTerm` 之后**第一次** `commit` 时，目标节点**已经带终态标识**（探针按 `data-cluster-terminated==='true'` **或** `data-cluster-state ∈ {cancelled,failed}` 的**析取**判定；两个取值本轮**未分别落盘**，见 §6 残余 6）。
证据面口径（**不得放大**）：默认开关臂（`nplus=off`，即产品默认）**2/2 valid 样本** `p2c01/p2c03` 为 `seen`；另有 3 例 `seen` 来自 **nplus=on 诊断臂**，该臂只产生 1 次 commit ⇒ **不构成对「二次 commit」命题的检验**（该臂不可测 H1）。因此「H1 证伪」的正确表述是：**在默认开关、可检验该命题的 2 例上未观察到 absent**。

`D_DOM` 的全部时长落在 **`commit` → 结束于 `t_ui` 的那条长任务末尾**之间（20/20 valid 样本 `|t_ui − LT_end| ≤ 1.0ms`），即「终态事件所在**同一 JS 任务**在 cluster-tree commit 之后的剩余同步工作 + MutationObserver 微任务投递」。
⇒ **H4 成立**（有独立算术证据）；**X1/X2 未见收益**（X1 更慢、X2 无变化）；**X3 UNDECIDABLE（n=1，不参与「不承重」判定）**。

---

## 1. 阶段 1：renderer 开关消融（零产品代码改动）

口径：offset 65 / vite 5239 / cdp 9398 / api 23398 / 桥 8775 / 核 23335、`--tier single`、同 viewport、provider `deepseek:deepseek-flash`、`EUREKA_F02R9B_INSTRUMENT=0`；**同一 `arms/clean` 数据与 `userData`**，但**中途重启过一次 dev**（见 §1.1）；无 retry 同 case（新增 case 号 = 新样本）。
**偏离登记（CONTRACT §2 要求每臂 ≥5 valid）**：本叶按任务书「每臂 ≥3 valid（不足则如实 UNDECIDABLE）」执行 ⇒ X1=3 / X2=3 / X3=1 / X4=3，**低于组级契约 5**；已在 §6 与 R16 门槛中登记恢复为 ≥5。

| 臂 | 额外开关 | n valid/attempted | **D_DOM p50** | p95 | D_commit p50 | A_main p50 | B_render p50 | D_total p50 | 判读 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| **X0** 基线（= A_clean 复现） | 无（r11 defaults，`nplus=off`） | 7/8 | **441.1** | 512.1 | 172.0 | 132.5 | 602.1 | 790.8 | **复现 PRODUCT_PATH（≥300）✅ RED 成立** |
| **X1** facts flushSync | `__eureka_terminal_facts_flush_sync=on` | 3/3 | **528.2** | 644.0 | 203.6 | 190.2 | 739.4 | 983.5 | 未见收益（更慢）⇒ H2 不成立（3 例） |
| **X2** terminal block flushSync | `__eureka_terminal_flush_sync=on` | 3/3（重启后健康实例） | **428.2** | 469.5 | 140.5 | 123.1 | 595.8 | 718.9 | 未见收益（与 X0 同量级）⇒ 不承重（3 例） |
| **X3** shared facts store | `__eureka_facts_store_shared=on` | **1/3** | 288.3 | 288.3 | 118.4 | 160.7 | 412.9 | 573.6 | **UNDECIDABLE**：2 例 `STALL(stall_no_heartbeat:30.0s)`，停在 `bind_active_root`（`injection.ok=false`、无 timeline）；**不判「承重/不承重」** |
| X4 诊断（nplus） | `__eureka_r13_nplus=on` | 3/3 | **320.7** | 332.0 | 111.8 | 380.7 | 439.1 | 872.2 | 部分下降（去掉可见提交级联），**未收敛**；**不用于检验 H1**（该臂只有 1 次 commit） |

**阶段 1 判定**：无任何臂收敛到 `D_DOM ≤ 100`；**X1/X2 未见收益**，X3 UNDECIDABLE。⇒ 现有 renderer 开关（已测的两个）不承重，进入阶段 2（只读插桩二分）。

### 1.1 器械发现：长生命期退化 + 不可归因样本（D-T3 / D-T1）

`X2` 首次执行（6 例）只 1 例 valid：`x2c01/c03/c06` 全部 `ui_anchor_zero_no_render_defect_claim`（`dom_nodes` 只剩 d0 根节点、无 d1 子节点；`path_at_anchor.reason=iso_panel=1 iso_stage=1` 但 `dom=` 空）。

- **基线对照**（`--case-prefix x0b`，无任何开关）在同一时段同样 2/2 失败，且 `f40` 为 PASS、失败原因是 `ui_anchor_zero` ⇒ **失败与开关无关**，是**同一 dev 实例跑满 ~16 例后的渲染层退化**（renderer 长生命期状态）；**不是**产品渲染缺陷（不申报渲染缺陷），也**不是**臂效应。
- 重启同一实例（`--stop` → `--start`，数据不动）后：基线 2/2 valid（400.9 / 513.0）、`X2` 复跑 3/3 valid ⇒ 健康度恢复。

**关于 `x2c02 = 64.6`（自我更正）**：该样本**不满足**「与失败邻例同一状态」——它 `instrument` 四项全 true、`dom_hits=1`、`dom_nodes` 含 d0+d1，但 `A_main=450.8 / D_abort=371.8`（健康 X2 为 123.1/36.1）。⇒ 它既不是可比的「假绿」样本、也不构成对任何臂的支持证据：**降级为「不具备样本级归因，任何方向都不作判据」**（要判定需健康实例上 1 例复测 + `__r155c_commits` 读回）。

⇒ **R16 门槛（新增）**：单实例最多连跑 **6 例** 后必须重启 dev（或加「d1 子节点必须出现」的健康前置门）；任何 `ui_anchor_zero` 样本一律 `UNDECIDABLE`，**不得反向推断**（既不得判绿、也不得判红）。

---

## 2. 阶段 2：只读插桩（探针 A）二分 H4 vs H1/H2

- 变更档：`.trae/documents/20261118_模块12_DDOM二次更新探针.md`（先写文档后改码；rules-6）。
- 改动：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx:1604` 的 `useLayoutEffect` 内、`f02Mark('commit')` **之前** +29 行只读探针：
  - 读目标节点 `data-cluster-terminated` / `data-cluster-state` / `data-state`；
  - `f02Mark('attr_seen_at_commit'|'attr_absent_at_commit', tid)`（首写锁定 ⇒ 记录**第一次** commit 的布尔）；
  - `f02Mark('commit<n>', tid)` / `f02Mark('commit<n>_seen|_absent')`（n ≤ 4）⇒ 同一 tid 的**提交序号**（首写锁定给出每次 commit 的时刻）；
  - 有界 `globalThis.__r155c_commits`（≤64，`try/catch` 永不抛）——**注意：全仓无读回通道，该数组本轮未被采集**（GN-004 SB-1）；本轮结论不依赖它。
- `f02Mark('commit')` 位置/语义/首写规则**未改**；`public/`、主进程、module12 dist **未改**。
- 备份：`test_reports/r15_5c/instrument/backup/ClusterTreeTrigger.tsx.bak`（sha256 `C846C3CC…9CA`）；补丁：`test_reports/r15_5c/instrument/probe_A.patch`。
- **收口：插桩已还原**（还原后文件 sha256 = 备份 sha256；两仓均无 VCS commit 基线，比对为「备份↔现文件 + 备份创建时间」双重旁证，见 §6 残余 7）。

### 2.1 逐样本证据（`t` 单位 ms，相对 `evt`；`evt` = `f02SetTerm` 前的 `f02Mark('evt')`）

| case | D_DOM | **首次 commit 时属性** | commit1 | commit2 | commit3 | commit4 | t_ui | 覆盖 evt 的 longtask |
|---|---:|---|---:|---:|---:|---:|---:|---|
| p2c01 | 362.9 | **seen** | 132.1 | 332.4 | 463.5 | 532.7 | 495.1 | n=19, max 534 |
| p2c03 | 355.1 | **seen** | 129.2 | 305.8 | 453.8 | 513.4 | 484.3 | n=23, max 484 |
| x4c01（nplus=on） | 333.3 | **seen** | 103.2 | — | — | — | 436.5 | n=19, max 606 |
| x4c02（nplus=on） | 280.2 | **seen** | 111.8 | — | — | — | 392.1 | n=21, max 658 |
| x4c03（nplus=on） | 320.7 | **seen** | 187.6 | — | — | — | 508.3 | n=19, 覆盖段 [1144188..1144687]（dur 499） |

同一样本的首个渲染内部分解（p2c01）：`label_start 19.1` → `label_layout 126.3` → `canvas_layout 131.8` → `commit1 132.1`。
⇒ **p2c01 的第一次整树渲染+布局 ≈ 130ms，其中 label 布局 ~105ms**；此后 `commit2` 再晚 200ms、`commit3` 再晚 131ms（默认 `nplus=off`，`vm` 每次换引用 ⇒ 多轮全树重算）。
**外推限制**：其余样本 `label_layout` = 99.7 / 108.6 / 181.2ms（近 2 倍波动）⇒ 「每轮 ~130ms」只适用于 p2c01 一例，**不得当作每轮常数**。

**粘性 tid 的仪器痕迹（必须登记，已解释非产品异常）**：`f02Probe.ts:82-97` 的 `__f02TermId` **永不清空** ⇒ 探针安装/热更新后的一次重渲染会沿用**上一个样本**的 tid。实测：`p2c01`（及 p2c03/x4c0*）的 `marks.attr_absent_at_commit` / `commit1_absent` / `commit2_absent` / `commit3_seen` 携带 **`x3c03` 的 tid**（该样本终止于 19:31，探针装于 19:32）。这是**探针在旧 tid 上的污染记录**，与 p2c01 自身的判定无关（p2c01 的 `commit1_seen`/`attr_seen_at_commit` 属于它自己的 tid）。⇒ 同一 timeline 内的 `attr_*` 判定**必须按本样本 tid 取键**（本报告与 `analyze_ablation_l5.py` 均按 tid 取键）。

### 2.2 判读（三选一不变量：对账收口）

1. `attr_seen_at_commit`：**默认开关臂 2/2**（p2c01/p2c03）为 seen ⇒ 这 2 例上「属性等第二次 commit 才落地」不成立；**nplus=on 诊断臂的 3 例不构成对该命题的检验**（该臂只有 1 次 commit）。合起来 5 例 `seen`，但**只有 2 例可判 H1**。
2. **`t_ui` = 某条 longtask 的结束时刻**（本轮 **20** 个 valid 样本（含 X3 的 1 例与 X2-degraded 的 1 例），`|t_ui − LT_end|` 最坏 **1.0ms**；对齐锚 = `read.timeOrigin`，已持久化到 `timeline.json`）⇒ **算术恒等式**：`LT_dur = (commit − LT_start) + D_DOM`（p2c01: 494 = 131.2 + 362.9）⇒ `D_DOM` = **该长任务在 commit 之后的剩余段**（H4 的机制表述）。
3. `X4`（nplus=on）把**可见**提交次数从 4 降到 1，`D_DOM p50 441→321`；但**剩余段仍有 280–333ms** ⇒ 剩余段主体**不是** cluster-tree 的再次提交（注意：该臂 `A_main p50=380.7` vs X0 132.5，横向面波动大，n=3）。
4. `X1/X2` 打开 flushSync 后 `D_DOM` 不变或变大 ⇒ 剩余段**不是**「facts/terminal block 的 setState flush 时机」（**3 例/臂，且 X1 跑在重启前实例上**，见 §6 残余 2）。

---

## 3. 承重路径（file:line）

| # | 路径 | 位置 | 证据 |
|---|---|---|---|
| **C1** | 终态事件在同一任务内派发 ⇒ 同任务内多轮整树渲染+布局（默认 `nplus=off`，`vm` 每渲染换引用） | `ClusterTreeTrigger.tsx:1520`（`if (!nplus) return next`）、`:1590-1596`（`layoutMemoKey = vm`）、`:1604-1617`（commit 打点）；label/canvas 布局在 module12：`modules/模块12_集群树可视化/src/view/LabelLayer.tsx`、`ClusterTreeCanvas.tsx` | 默认臂 commit1→commit2 = 200ms、commit2→commit3 = 131ms（p2c01 单例内部分解 130ms，其中 label 布局 ~105ms） |
| **C2** | `t_ui` 观测面 = MutationObserver **回调投递**（微任务在任务结束才跑），故 `D_DOM` 天然含「同任务剩余全部工作」 | `test_reports/r15_5c/_harness/probe_r155c.py:974-985`（观察者 `now()` = `timeOrigin + now()`；`READ_MULTI` 回传 `timeOrigin`） | 20/20 valid 样本 `|t_ui − LT_end| ≤ 1.0ms`；恒等式 `LT_dur = (commit − LT_start) + D_DOM` 逐样本成立 |
| **C3（候选，**未**测成因）** | 终态 fan-out 在同 tick 内串行执行（facts + 逐块 blocks 更新 + 各监听者同步 setState）——**候选**触发源清单，**不是**已识别的剩余段成因 | `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentTerminal.ts:274-286`（`f02SetTerm` → `bridgeTerminalFrameFact` → 全量扫 `messageBlocks.entities`）、`:300-339`（逐块 `updateOneBlock`）；`cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTerminalFacts.ts:527-604`（`setFacts` + `localStorage`；flushSync 门 `:596-604`） | **仅**证明「同任务内有多轮提交且不来自 cluster-tree 自身」；**不识别**剩余段成分 |

> **C3 的边界（GN-004 SB-5 后收紧）**：本轮证据**只**支持「剩余段在同任务内、且不是 cluster-tree 的再次提交」。剩余段的**逐组件占比未测**（需 CDP Performance trace 或「消息区卸载」消融）——**不得**把 C3 读作「已识别的触发源/成因」，也不得写成「消息区导致 D_DOM」。

---

## 4. 红归因锚三件套

### 4.1 主结论（H4：`D_DOM` = 同任务剩余，不是「commit 未落属性」）

```yaml
red_attribution_anchor:
  defect_stack:
    - "RED: expect(attr_at_first_commit).toBe('absent') -> AssertionError: observed attr flags ['seen']"
    - "产品位置: cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx:1604-1617（commit 打点所在的 useLayoutEffect）"
    - "属性写入侧: modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:285/290/292/300-301（NodeWrap 的 data-cluster-* 由 vm.nodes[].state/terminated 驱动）"
  log_line:
    - "p2c01 marks（相对 evt）: handle=-0.2 / evt=0 / store_pre=0.2 / store_post=0.2 / commit1=132.1 / commit2=332.4 / commit3=463.5 / t_ui=495.1"
    - "p2c01 longtask: n=19；覆盖段 LT=[726912..727406]（dur=494），t_ui_rel_origin=727406.2 ⇒ t_ui − LT_end = **+0.2ms**"
    - "全部 20 个 valid 样本 |t_ui − LT_end| 最坏 **1.0ms**（ddom_ablation.json.redfirst.longtask_alignment）"
  state_snapshot:
    - "commit1 时刻: 目标节点存在，且「terminated==='true' 或 state∈{cancelled,failed}」析取为真（探针**未分别落盘**两个取值 ⇒ 不能断言是哪一个，见 §6 残余 6）"
    - "t_ui 时刻: 长任务恰在此结束；**不对本样本 tid 之外的同名 marks 作任何推断**（旧 tid 的粘性记录见 §2.1 仪器痕迹段）"
  attribution_argument:
    - "属性在 commit1（132ms）已落地（终态标识析取为真），t_ui（495ms）晚 363ms；这 363ms 内同一 tid 又发生 commit2/3/4 且 t_ui 与长任务结束逐毫秒对齐 ⇒ 红来自「同任务剩余工作 + 微任务投递」，而非「属性未写入 / 未提交」。"
```

**归因二次验证（换视角自审）**：若 `attr_seen_at_commit` 是仪器假象（例如 `f02Mark` 的 tid 与 DOM 查询 id 不同源），则 `ui_flips` 的 key 与会话 id 应失配 —— 实测 `ui_flips[tid]` 与 `marks.commit[tid]` 同 key 且 `dom_nodes` 中该 id 唯一（无 remount）；`path=iso`、`dom_hits=1`、器械 4 项全 1。⇒ 排除「仪器把别的节点属性读成终态」。
**该自审的边界**：它只覆盖「tid ↔ DOM 节点」同源问题；**不覆盖**「terminated 与 state 两条件谁是触发者」（未分别落盘），也**不覆盖**「旧 tid 的粘性 marks」（已在 §2.1 独立登记为探针污染，按 tid 取键即不受影响）。

### 4.2 阶段 1 各臂（无收敛）

```yaml
red_attribution_anchor:
  defect_stack:
    - "RED: X0 D_DOM p50 < 100 -> AssertionError: baseline p50=441.1（PRODUCT_PATH 复现）"
    - "X1: expect(D_DOM p50 ≤ X0 p50) 不成立 -> 528.2 > 441.1（flushSync 反而更慢；X1 跑在重启前实例，见 §6 残余 2）"
    - "X2: expect(D_DOM p50 ≤ 100) 不成立 -> 428.2（重启后健康实例 3/3 valid）"
  log_line:
    - "逐样本 D_DOM 见 §1 表 与 ddom_ablation.json arms.*.D_DOM.vals"
  state_snapshot:
    - "每例 renderer_flags 回读：X1 facts_flush_sync=on / X2 p1b_flush_sync=on（timeline.json.renderer_flags 逐例核对，均已生效）"
    - "X3 的 1 例回读 r10_facts_store=on；另 2 例 **无 timeline**（STALL 于 bind 阶段）⇒ 开关生效性在失败例上不可核"
  attribution_argument:
    - "X1/X2 在各自可判样本上均未把 D_DOM 打进 ≤100，且 X2 与同实例健康基线同量级；X3 只有 1 例 ⇒ 只能承「X1/X2 未见收益」，不能承「X3 不承重」。"
```

### 4.3 红先证（两跑制，脚本可复算）

`python test_reports/r15_5c/analyze_ablation_l5.py`（**RED 四条**期望 `AssertionError` + **GREEN 四条**正向；RED/GREEN 在同一进程内成对求值，见 §6 残余 8 的两跑制口径说明）：

| # | 断言 | 结果 |
|---|---|---|
| RED-1 | 「基线 p50 < 100」 | ✅ AssertionError（实测 441.1） |
| RED-2 | 「无效样本泄漏 D_DOM 值」 | ✅ AssertionError（无泄漏） |
| RED-3 | 「所有 valid 样本 attr=absent」 | ✅ AssertionError（实测全 `seen`） |
| RED-4 | 「`t_ui` 从不与任何 longtask 结束重合」（\>50ms） | ✅ AssertionError（实测最坏 1.0ms） |
| GREEN-1 | 基线 p50 ≥ 300 | ✅ |
| GREEN-2 | 缺失 D_DOM 从不当 0 且总体非空 | ✅ |
| GREEN-3 | 探针 A marks 存在（5 例） | ✅ |
| GREEN-4 | 全部 valid 样本 `\|t_ui − LT_end\| ≤ 2ms`（n=20） | ✅（最坏 1.0ms） |

---

## 5. 最小修复：**未实施（按停手条件）**

任务书写明：若承重路径需要**主进程 / 契约 / module12 dist** 改动，则只出补丁包 + 红先证设计、停手上报。本轮的承重结构正是如此：

| 候选 | 改法（file:line） | 预期 | 为什么本叶不动 |
|---|---|---|---|
| **F1（局部）** | `ClusterTreeTrigger.tsx:1105-1110` `isR13NPlusEnabled()` 默认值改为 ON（或接线处默认开） | 实测 `D_DOM p50 441→321`（n=3），去掉可见提交级联 | 只削掉 1 轮渲染，**不达 ≤100**；且是产品默认值变更（F34-R13 决策面），属架构取舍，须人类裁决 |
| **F2（主线）** | 把终态 fan-out 合并为**单次渲染**：`subagentTerminal.ts:281-339` 的逐块 `updateOneBlock` + `useClusterTerminalFacts.ts:579-590` 的 `setFacts`/`localStorage` 收敛到一个 batch（一次 notify / 一次 render） | 目标 `D_DOM p50 ≤ 100` 且 `D_commit` 不升 | 跨文件行为改动（terminal/settlement 路径），需独立红绿 + 回归（R15.5c 的 `post_idle`/`D_commit` 面），超出 L5 单叶写面与墙 |
| **F3（成本）** | label/canvas 布局 ~105ms/次降到 O(树规模)：`modules/模块12_集群树可视化/src/view/LabelLayer.tsx`、`ClusterTreeCanvas.tsx` | 每轮渲染成本 ↓ ⇒ 级联总时长 ↓ | **module12 src 改动需重建 dist**（本叶禁改 dist）⇒ 停手 |

**红绿设计（供后续实施方直接用）**：

```yaml
red:  断言 "同输入 clean 臂 D_DOM p50 < 100"  -> 期望 AssertionError（当前实测 441.1，n=7）
green: 修复后同输入 >=3 样本：D_DOM p50 <= 100
       且 A_main / B_render / D_commit / D_total 的 p50 不劣化（<= 各自基线 p95）
       且 attr_seen_at_commit 仍为 'seen'（属性不得后移）
复算: python test_reports/r15_5c/analyze_ablation_l5.py
器械: 每案 4 项自检（DOM 命中 / 注入可检索 / 端口 owner ∈ 自起树 / raw 非空）
```

---

## 6. 停手 / 残余 / 给 R16 的门槛

**是否停手：是**（按 CONTRACT §7-2「预计 ≥3 轮才能定位干净」与任务书「需主进程/契约/module12 ⇒ 停手」）。已完成的两阶段足以判定 **H4 成立**、**默认臂 2/2 未观察到「属性等第二次 commit」**、**X1/X2 未见收益**；剩余定位（同任务剩余段的逐组件占比、F2 的合并收益）需新写面。

**已排除项**：
1. 「`data-cluster-terminated` 由第二次 commit 才写入」— 默认臂 2/2 `seen`（**仅 2 例可判**；nplus 臂不可判该命题）。
2. facts 通路 flush 时机（`__eureka_terminal_facts_flush_sync`）— 3 例，未见收益（更慢）。
3. terminal block flushSync（`__eureka_terminal_flush_sync`）— 3 例（重启后健康实例），未见收益。
4. 「长任务导致 D_DOM」这类因果表述 — 只保留**算术/对齐事实**（`t_ui` = 结束于 t_ui 的那条长任务末尾）。
5. Canvas 的 `terminalFacts`/`is_terminal_priority` 通道 — **生产未接线**，不可作消融手段（`ClusterTreeIso.tsx:523/626` 未传 prop）。

**残余（显式）**：
1. **同任务剩余段 ~280–333ms 的逐组件归因未测**（需 CDP Performance trace 或「消息区卸载」消融；不得猜）。
2. **跨臂可比性**：X1 跑在重启前实例（19:05–19:07），X2/X3/X4 在重启后；X0 跨重启（x0c + x0d）。重启后基线 400.9/513.0 落在重启前区间内，**量级结论不受影响**，但「X1 更慢」这类精细判读**无实例隔离论证**。
3. `X3`（shared facts store）1 valid（288.3），**UNDECIDABLE**：另 2 例为 `STALL(stall_no_heartbeat:30.0s)`，停在 `bind_active_root`（`injection.ok=false`、无 timeline、`dom_hits` 无值）——**失因不是「终态帧未发」**，而是适配器前置阶段停滞，**与开关的因果关系未建立**。
4. 渲染层长生命期退化（§1.1）的根因未查（表现为 d1 子节点不再渲染）；已用「重启」绕过并登记为 R16 前置门。
5. `seq` 通道仍不可用（`f02Seq` 只认 `process.env`，renderer 无 node process）；本轮用 `commit1..4` marks 替代。
6. **`attr_seen_at_commit` 的判定是析取**（`terminated==='true'` **或** `state∈{cancelled,failed}`），两个取值**未分别落盘**；`__r155c_commits`（含 term/st 原文）**无读回通道** ⇒ 「属性具体是哪一个」当前**不可验证**。
7. **还原无 VCS 基线**：根仓与 `cherry-studio-v1.9` 均无 commit；还原核对 = 「备份↔现文件 sha256 相同 + 备份创建时间早于改动」，`fix/README.md` 的 `git checkout` 回滚路径**不可用**（应改为 `Copy-Item` 备份）。
8. **红先证口径**：脚本在同一进程内成对求值 RED/GREEN（非两次独立运行）；RED-1/RED-4 是 GREEN 的逻辑取反 ⇒ 只证「断言可触发」，不证器械灵敏度。另：`CONTRACT.md:29` 冻结的 RED 设计为「A_clean 断言 `p50>350`（期望 AssertionError）」——按实测 441.1 该断言**不会**抛错，故本轮改用反向反事实（`p50<100`）；**该替换已在此登记**。
9. `D_DOM` 与 `B_render` 在数值上重叠（非独立，不可相加）——R16 报告须声明。
10. 全部样本的 `timeline.samples[0].judge.verdict` 为 `UNDECIDABLE / guard_face_not_established`（`t_record=null` + `EUREKA_F02R9B_INSTRUMENT=0`）；本报告用的「valid」= 五分量齐 + 器械 4 项（`ab_clean_summary.md §6` 口径），**与 `judge.verdict` 同名异义**，R16 必须并列呈现。
11. `P2` 臂 `p2c02` 为 `TIMEOUT(sample_wall_55.0s)`（未计入 valid）。

**R16 门槛（建议冻结）**：
- **命名**：`D_DOM` 改称/注释为「terminal-task remainder after cluster commit（观测面 = MutationObserver 投递）」；若要「commit→属性写入」真延迟，另加 `t_attr_write`（探针 B `setAttribute` 钩子）。
- **健康前置**：每 dev 实例 ≤6 例后重启；或注入前断言「目标 root 的 d1 子节点已出现」（防 §1.1 退化；`ui_anchor_zero` 样本一律 UNDECIDABLE，不得反向推断）。
- **n**：clean/storm 各 ≥21 valid 仍成立；**每臂 ≥5 valid 恢复为硬门**（本轮回落到 3，已登记为偏离）；**分臂必须分实例**（避免长生命期退化混淆）。
- **必带分量**：`D_DOM` + `attr_seen/absent_at_commit` + **`attr_term` / `attr_state` 两个独立布尔（不得只落析取）** + 覆盖 evt 的 longtask（起止）+ `t_commit`/`t_ui` 绝对值（保留 timeOrigin 以便对齐 longtask）+ `judge.verdict` 并列呈现。
- **器械补强（低成本，建议 R16 前做）**：`READ_MULTI` 回读 `globalThis.__r155c_commits`（至少 `term/st/el`）；或在 `f02TermId` 消费后按 case 重置 `__r155c_n`，消除粘性 tid 造成的跨样本 marks 污染。
- **修复进入条件**：先实施 F2（或 F1+F3）并有 pre-fix 红 / post-fix 绿并排，再开 R16 全量。

---

## 7. 产物清单

| 文件 | 内容 |
|---|---|
| `test_reports/r15_5c/ddom_ablation.json` | 逐臂逐样本（全分量 + 探针 A + 器械 4 项）+ p50/p95 + 红先证结果 |
| `test_reports/r15_5c/ddom_ablation.md` | 本文件（叙述层 / 结论 / 红归因锚 / 停手与门槛） |
| `test_reports/r15_5c/analyze_ablation_l5.py` | 复算脚本（只读 case 证据；可复跑） |
| `test_reports/r15_5c/instrument/probe_A.patch` | 探针 A 补丁（可复现，未留在产品默认值上） |
| `test_reports/r15_5c/instrument/backup/ClusterTreeTrigger.tsx.bak` | 改前原文（sha256 与还原后文件逐字一致） |
| `.trae/documents/20261118_模块12_DDOM二次更新探针.md` | rules-6 变更档 |
| `_harness/run_r155c.py`（+`--case-prefix` / `--probe-arg`） | 只为分臂隔离证据目录与透传开关；默认行为不变 |

---

## 8. 三段交接

- **(1) 工程过程**：读契约/机制/汇总/harness → 加 harness 两参数（前缀 / 开关透传）→ 起栈 → X0（8 例）→ X1（3）→ X2（6，遇器械退化）→ 基线对照（2，仍失败）→ 重启 → X0 复跑（2）→ X2 复跑（3）→ X3（3）→ 探针 A 插桩（rules-6 文档 + 备份）→ P2（3）→ X4 nplus 诊断（3）→ 还原插桩 → 复算与红先证 → 收口。
- **(2) 交接状态**：**阶段 1 已闭合**（4 臂表 + 1 诊断臂；X1/X2 未见收益、X3 UNDECIDABLE）；**阶段 2 机制二分已闭合**（H4 成立；默认臂 2/2 未观察到「属性等第二次 commit」）；**修复未实施（停手）**；**GN-004 观察 = SOFT_BLOCK（5 项），已按观察逐项改口径**（见 §9）。
- **(3) 最终结果**：见 §0/§1/§2/§5；红先证 4 RED + 4 GREEN 全成立；器械 4 项在全部 valid 样本为 1；插桩已还原（sha256 逐字一致）。

---

## 9. 独立观察记录（GN-004，2026-11-18）

- 入口：`task(subagent_type='GN-004')`，task_id `ses_e11874231ffeZEm2ertd6KqXoO`（只读；未运行 live；未改任何文件）。
- 结论等级：**SOFT_BLOCK（警示放行）**——主机制结论（`D_DOM` = 该长任务在 cluster-tree commit 之后的剩余段 + 观察者微任务投递）有可复算独立证据链、可采；外围判读过度。
- 逐项处置（**已在本文件改口径**）：

| # | GN-004 观察 | 处置 |
|---|---|---|
| SB-1 | 存在未报告的 `attr_absent_at_commit`（旧 tid `x3c03` 的粘性 marks）；`__r155c_commits` 从未读回；`terminated` vs `state` 不可分 | §2.1 新增「粘性 tid 仪器痕迹」段；§2 明写「未读回」；§0 改为析取表述；残余 6 |
| SB-2 | 「X3 不承重」与 n=1 矛盾；X3 失因误述为 `canonical=0` | §0/§1/§4.2/残余 3 全部改为「X3 UNDECIDABLE（STALL 于 bind 阶段，因果未建立）」 |
| SB-3 | 跨实例健康度比较未论证；每臂 <5 valid 未登记 | §1 口径段 + 残余 2 + R16 门槛（恢复 ≥5） |
| SB-4 | `x2c02` 的「假绿」无样本级证据（其 `dom_hits=1`、d0+d1、`A_main=450.8`） | §1.1 改为「不具备样本级归因，任何方向都不作判据」 |
| SB-5 | C3「触发源集合」越界 | §3 C3 改为「候选，未测成因」并收紧边界 |
| O1–O8 | 变更档时间戳/乱码、红先证条数与 `CONTRACT §3` RED 设计不一致、`judge.verdict` 同名异义、20/20 含不可判臂、`useClusterTerminalFacts.ts` 路径、x4c03 长任务「—」、无 VCS 回滚基线、P2 `p2c02` TIMEOUT | 已逐项修正（残余 7/8/10/11；§2.1 表 x4c03 补 LT；`fix/README.md` 路径与回滚命令同日修正） |

- 未因观察而改变的部分：H4 主结论、`t_ui = LT_end`（20/20，最坏 1.0ms）、`X1/X2 未见收益`、停手决定、插桩已还原。
- 灰区（呈人类）：Q-L2「允许查/**改**已定位的 commit→DOM 路径」是否覆盖 F2 的整段（`subagentTerminal.ts` + `useClusterTerminalFacts.ts`）；本叶按保守选择停手。
