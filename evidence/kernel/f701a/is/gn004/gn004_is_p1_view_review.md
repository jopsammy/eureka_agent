# GN-004 独立核验 · F701-a-IS · IS-P1 视图层（IS-3/4/5 + 回归）

- 审查时间：2026-11-15
- 审查类型：关键检查点审查（T2 口径；独立读取原文，不采信执行者摘要）
- 审查对象：`test_reports/f701a/is` 下 V4 / IS-CP1b 决策与写面 + 本轮（2026-11-15 17:54–18:02）改动的 6 个产品文件 + 4 个新增测试 + 指定证据 JSON
- **结论：警示放行（CAUTION-PASS）** — HARD 0 / SOFT 8 / INFO 6
- 声明：**本审查不替代人类 V4 裁决与最终验收**；不声称 IS-3/4/5 产品态闭合、不声称 SLO 达标、不声称增量已证明。

---

## 1. 范围与方法（独立读取声明）

本审查**未接受执行者摘要替代原文**，逐份独立读取以下实体（只读；未修改任何产品代码/锚点）：

**A. 决策与写面**
- `test_reports/f701a/is/v4/v4_record.md`（91 行）、`v4/v4_freeze.json`（190 行）
- `test_reports/f701a/is/cp1b/cp1b_status.md`（44 行）、`cp1b/write_surface_registration.md`（45 行）
- `.eureka/specs/F701-a/note.md` §十四（17:52 版）、`subs/F701-a-IS/spec.md` / `tasks.md` / `checklist.md`（15:5x 版）

**B. 本轮产品改动（逐文件读全文）**
- `modules/模块12_集群树可视化/src/domain/structureState.ts`（237 行）
- `.../src/view/ClusterTreeCanvas.tsx`（1919 行）
- `.../src/view/ClusterTreeIso.tsx`（722 行）
- `.../src/view/LabelLayer.tsx`（1210 行）
- `.../src/view/ClusterTreePanel.tsx`（456 行）、`.../src/view/r13PanelMemo.ts`（168 行）
- 旁证只读：`.../src/view/preTerminationOverlay.ts`、`.../src/domain/labelSolver.ts`、`.../src/__tests__/r13CanvasMemo.test.ts`

**C. 新增测试**
- `isNodeEdgeIncremental.test.tsx`（279）、`isLabelCameraIncremental.test.tsx`（190）、`isTerminalPriority.test.tsx`（168）、`isRegression.test.tsx`（158）

**D. 证据**
- `model/runs/20261115_is_p1_view_r2/summary_is_p0.json`（523）与同 run `f40/is_p1_view/{result,time_wall,preflight,cmd,orphans}.json`
- `model/runs/20261115_is_p1_regression_r4/regression_summary.json`（254）与同 run `f40/is_p1_regression/{result,time_wall}.json`
- `model/run_is_stub_tests.py`（392，用于判读 RED 口径）
- `view_probe/r1r10_good.json` / `r1r10_bad.json`

**独立核对动作（非运行信号）**：文件清单 + mtime（判断本轮写面与「未触碰」路径）；代码逐行核对；JSON 证据逐字段核对。**本次未复跑测试**（见 §6 未独立验证项；复算命令见 `summary_is_p0.json.recompute`）。

---

## 2. 必核项逐项判读

| # | 必核项 | 判读 | 依据（摘要） |
|---|---|---|---|
| 1 | OFF 逐字旧行为 | **部分**（行为/DOM 一致；执行路径非「完全旁路」） | `data-is-*` 仅在 master ON 产出（`ClusterTreeCanvas.tsx:1421-1424`、`ClusterTreeIso.tsx:615`）；比较器门控 `isIncrementalActive(...)` OFF=false（`ClusterTreeCanvas.tsx:486-488`、`ClusterTreePanel.tsx:422-424`）；回归 468 tests 全绿 + G1 parity。**但**探针计数器在 OFF 路径无条件自增、rails 每帧调用 `terminalFactOf` 早返 → 见 S-01 |
| 2 | 红先证归因 | **不通过（SOFT）** | RED 失败大多来自目标断言；但 **RF-L2 及 N-5/T-3/T-4/T-5/G1 在 BAD 下仍绿且未登记 green-only**（S-03）；**RF-N4 的红来自案内「状态-only」子断言，不是「结构变更必重建」子断言**（S-04）；T-5 为 `null === null` 空真（S-03） |
| 3 | IS-3 真实性 | **通过** | `isoNodeRenders` 插桩在 `IsoNodeImpl` 渲染体（`ClusterTreeCanvas.tsx:240`）；`railRebuilds` 仅在缓存 miss 后自增（`:1300-1306`）；结构门控依赖 `topologyKey`（`structuralKeyOf`）（`:612`、`ClusterTreeIso.tsx:251-274`）。缓存键不完整见 I-02 |
| 4 | IS-4 真实性 | **键通过；证据空真（SOFT）** | `r13LabelSolveKey` 无 `node.state`（`LabelLayer.tsx:432-449`），并含相机/viewport/成员/名称/points/overlay；键变化必改（测试 L-4 反证相机变化改键）。**但**测试场景 `fullscreen=false ⇒ target=0 ⇒ memberIds=[]`，零标签，`labelSolves=0` 为真空真（S-02） |
| 5 | IS-5 边界 | **部分通过（SOFT）** | 只接受 `confirmed===true`（`ClusterTreeCanvas.tsx:616-623`）；`preTerminationOverlay` 仍为非终态（`preTerminationOverlay.ts:8,103-111`，未被修改）；幂等 Set（`appliedTerminalKeysRef`，`:625-637`）；祖先 stats 已在测试头登记为未覆盖（`isTerminalPriority.test.tsx:12`）。**但**缺 integrity/source 校验、节点硬编码 `cancelled`、5.c 级联未实现未登记、`terminalFacts` 无生产调用方（S-05） |
| 6 | 越界主张 | **通过（未发现越界）** | 未发现「增量已证明 / SLO 达标 / FC-IS-3/4/5 PASS / IS 闭合」表述；`scope_note` 明确「不是产品级增量证据」（`summary_is_p0.json:522`）；`r1r10_good.json` 的 R2/R3/R10 = `not-applicable-at-view-layer`、R8 = `partial` 且 `domMutations:null`（如实标注）。措辞风险见 S-02 / I-04 |
| 7 | 写面 | **通过（授权成立；文档滞后）** | 本轮产品写面 = 6 文件（`structureState.ts` 仅追加区 133-237；5 个 view 文件）+ 4 测试；`cherry-studio-v1.9/**` 源码、`src/index*`、`public/**`、`.eureka/.anchors/**`、`current-note.md` 均**无写入**（mtime + 内容核对；cherry 仅在 `node_modules/.vite-offset-52/**` 有 dev 运行期缓存，非源码）。授权来源 = `.eureka/specs/F701-a/note.md:405`（17:52「IS-P1 已生效」逐文件列名）。`cp1b/write_surface_registration.md:5,28` 仍写「src/view 未生效」→ 文档滞后（S-08） |

---

## 3. 发现表（HARD / SOFT / INFO）

### 3.1 HARD（0）

无。本审查未发现硬性红线违反、假闭合声明或绕过预定义闭合信号。

### 3.2 SOFT（8）

| id | 等级 | 位置 | 证据 | 建议 |
|---|---|---|---|---|
| **S-01** | SOFT | `structureState.ts:159-194`；`ClusterTreeCanvas.tsx:240,603,760,1030,1306,1335-1352`；`ClusterTreeIso.tsx:263-264,271-272`；`LabelLayer.tsx:533,740,773` | 判据要求「OFF 时不得额外调用」。实际：`isProbeBump('canvasRenders'/'isoNodeRenders'/'fitCalls'/'cameraApplies')` 在 OFF 渲染路径**无条件执行**；OFF 分支显式 `isProbeBump('isoRebuilds'/'pointsRebuilds'/'labelSolves')`；`rails` 每次重算都调用 `terminalFactOf` 早返。`data-is-*` 确为仅 ON 产出，DOM 行为一致（G1 + 468 regression），故属**执行路径非逐字**。`isIsProbeEnabled` 已定义但从未使用（`:160-162`） | 二选一：① 用 `isIsProbeEnabled()` 门控全部探针；② 把「计数器常开、零语义」写入 `spec.md:359` 的 OFF 例外，并删除/接线 `isIsProbeEnabled` |
| **S-02** | SOFT | `labelSolver.ts:65`；`LabelLayer.tsx:709-729`；`isLabelCameraIncremental.test.tsx:5-6,122-133` | RF-L1 声称「状态-only placement 命中缓存」。但测试场景非全屏 ⇒ `labelBudgetFor` 返回 `target:0`；无 hover/选中 ⇒ `memberIds=[]` ⇒ **没有任何标签被求解**。`labelSolves=0 / labelSolveReuses≥1` 只证明 memo 包装器被调用（空集合命中），**不证明真实标签 placement 不重解**。红臂失败也只是「legacy 对空集合仍调用求解器」 | 构造至少 ≥1 个真实标签的条件（fullscreen=true 或注入 forced 成员），再断言 `labelSolves=0`；测试头 GREEN 描述降级为「空成员集下缓存命中」 |
| **S-03** | SOFT | `run_is_stub_tests.py:43-54,265-268,344-352`；`summary_is_p0.json:41-54,302-306,406-410`；`isTerminalPriority.test.tsx:159-167` | ① RF-L2、N-5、T-3、T-4、T-5、G1 在 BAD 臂均**仍绿**，但 `expected_red` 之外无任何 `green_only` 登记（summary 无该字段）；② T-5 在 BAD 下 `first=null, second=null` ⇒ `expect(second).toBe(first)` 通过，属**空真**（缺 `expect(first).not.toBeNull()`）；③ red run 的 `reason` 在被完整命中时仍写 `red_expectation_missing`（`run py:265-268`），证据语义自相矛盾 | 在 `RED_EXPECT` 旁增 `GREEN_ONLY` 显式清单并写入 summary；T-5 补非空前置断言；修正 `reason` 语义（如 `red_expected_failure_observed`） |
| **S-04** | SOFT | `isNodeEdgeIncremental.test.tsx:165-184`；`summary_is_p0.json:187-191`；`run_is_stub_tests.py:346-351` | RF-N4 被列为 `expected_red`/`red_hits`，但红臂 `first_line = "expected 1 to be +0"` 对应**行 173 的状态-only 断言**；「加节点必须重建」的 `toBeGreaterThanOrEqual(1)` 在 BAD 下同样成立 ⇒ **结构变更门控从未被红证**。harness 仅按用例名匹配，未定位具体断言行，`red_unattributed:[]` 不代表归因锚齐备 | 拆分 RF-N4 为两条用例（状态-only 不重建 / 结构变更必重建）；或让 harness 记录失败断言行并与期望锚点比对 |
| **S-05** | SOFT | `ClusterTreeCanvas.tsx:560-567,616-623,1339-1341,1514-1518`；`terminal_ui/design.md:15,35`；`isTerminalPriority.test.tsx:90-95,138-146` | 自定冻结渲染规则 = 「仅 `status=confirmed && integrity=verified` 显示已终止，pending/failed/compat/unverified 一律拒绝」。实现只判 `fact.confirmed`，`integrity`/`source` 明确「不参与确认判定」；证据类型允许 `integrity:'unverified'|'corrupt'`、`source:'bridge_compat'`，无拒绝路径/测试；节点与入边被硬编码为 `state:'cancelled', terminated:true`（事实里无目标状态字段）；5.c 级联（目标→祖先 stats→后代）未实现且未登记；`terminalFacts` 仅存在于 Canvas prop，Panel/Iso 均未接线（休眠路径） | 二选一：① 实现 `confirmed && integrity==='verified'`（并补 unverified/corrupt/compat 拒绝用例）；② 把「上游已保证 verified/kernel」写进消费契约并留证据。接线前补 5.c 与状态字段，或显式登记为残余 |
| **S-06** | SOFT | `LabelLayer.tsx:139-161`；`isRegression.test.tsx:139-157` | ON 路径改用 `tierOfStructural`：不再因 `blocked/failed/cancelled` 升 A；`k>1.2 && depth>2` 一律 C（legacy 仅 running）。⇒ 异常态/深层节点标签字号与截断**与 OFF 视觉不同**（如 depth=2 blocked：legacy A → ON B）。该取舍未在 `label_camera/design.md` 登记；G1 parity 只跑全 running、depth=1，覆盖不到 | 在 parity 用例中加入异常态 + depth>2；在 design 明确「state 不参与 placement」导致的 tier 视觉降级及可接受性 |
| **S-07** | SOFT | `ClusterTreeCanvas.tsx:486-488,1292-1333`；`LabelLayer.tsx:531-562`；`node_edge/design.md:23-24,36-40,52-53`；`spec.md:41,117,297` | 本轮 view 增量 = 「值比较器 bail + structuralKey 缓存」，**未实现 N-1 对象级复用**（`next.nodes[id]===prev.nodes[id]`）与 FC-IS-2 可复算脏集合；测试亦未断言对象身份。项目自身把「memo 冒充增量」列为 L-4 风险、J7 要求对象级身份/版本/脏传播/提交调度 | 明确标注「本轮 = memo/缓存层，非对象级增量」；IS-2 脏集合接线前不得以本轮证据主张对象级增量闭合 |
| **S-08** | SOFT | `note.md:405,421`；`subs/F701-a-IS/tasks.md:206-210,230`；`checklist.md:67-68`；`test_reports/f701a/is/README.md:4,52`；`cp1b/write_surface_registration.md:5,28` | 状态锚点滞后于实际写面：tasks/checklist（15:53/15:52）仍写 IS-3/4/5「待回填/未开始」；note §14.7-4（17:52）仍写「IS-3/4/5 视图层未动」；README 仍写「无产品码」；cp1b 写面仍写「src/view 未生效」。本轮 P1 证据未登记到任务第二落点（rules-7-a §四） | closeout 前 append 本轮写面/证据/残余到 `subs/F701-a-IS/{tasks,checklist}.md` 与 note；README/cp1b 加一行「已被 note §14.5 取代」 |

### 3.3 INFO（6）

| id | 等级 | 位置 | 证据 | 建议 |
|---|---|---|---|---|
| **I-01** | INFO | `ClusterTreeCanvas.tsx:1424` | `data-is-terminal-facts` = `Object.keys(terminalFacts).length`，含未确认事实，易被读成「已确认终态数」 | 改为仅统计 `confirmed===true`，或改名为 `data-is-terminal-facts-received` |
| **I-02** | INFO | `ClusterTreeCanvas.tsx:1300-1306,1317-1328`；`ClusterTreeIso.tsx:646` | rails 缓存键仅 `topologyKey`，但 `d` 依赖 `points`（含 `baseL/worldL`）；`structuralKey` 不含 baseL，iso/points 键含 `|baseL`。窗口宽变化导致 baseL 变而 topologyKey 不变时，rails 可能保留旧 `d`（低触发；N++ 基座既有） | 缓存键并入 `points` 身份/`baseL`；或让 `structuralKey` prop 携带 `|baseL` |
| **I-03** | INFO | `ClusterTreeCanvas.tsx:614,625-637`；`structureState.ts:213-229` | `appliedTerminalKeysRef` 与模块级 `isMarkList` 无上限增长（仅 terminal 事件触发；长会话/多 terminal 下泄漏） | 加容量上限或按 terminal 生命周期清理；marks 仅在 probe 开启时记录 |
| **I-04** | INFO | `view_probe/r1r10_good.json:18-23` vs `r1r10_bad.json:18-23` | R4 的 `isoRefReused/pointsRefReused/rebuildDelta` 在 good/bad 两臂**完全相同**（直接调用纯函数 + Canvas 无 Iso），不具区分力；文件内 R2/R3/R10 诚实标 N/A、R8 partial，未发现把 N/A 当 measured | R4 标注「helper 级、非区分性」或改用 `isoElementOf` 场景采集 |
| **I-05** | INFO | `isNodeEdgeIncremental.test.tsx:53-67`；`isLabelCameraIncremental.test.tsx:58-74`；`isTerminalPriority.test.tsx:43-66`；`isRegression.test.tsx:93-123`；对照 `r13CanvasMemo.test.ts:118-123` | 新测试在 `afterEach` 未 `delete __eureka_is_*`；同分片共享 fork 时可能污染后续文件（现有 r13 测试有清理惯例）。当前 468 tests 全绿，未观测到失败 | afterEach 删除 4 个 flag（或每条用例显式设定） |
| **I-06** | INFO | `isTerminalPriority.test.tsx:109-113` | `terminal_commit` 与 `dom_flip` 在同一次 effect 内相邻 `isMark`，顺序断言近乎同义反复；真正的证据是随后对 DOM 终态的断言 | 保留 DOM 断言为主证据；顺序断言注明「同 effect 内赋值」 |

**SOFT_BLOCK 评估**：SB-A（方向显著偏离）不成立；SB-B（假闭合证据）**不升格**——RF-L1 的 GREEN 主张强于实测，但同文件有边界声明且无 task 闭合主张（按 S-02 观察项处理）；SB-C（批量模板化确认）不成立。故不触发 `[SOFT_BLOCK]`。

---

## 4. 已独立验证（正向）

1. `isIncrementalActive(false)` 恒 false；`__eureka_is_incremental` 默认 OFF 且**无生产代码设置**（仅测试设置，`structureState.ts:150-170`）。
2. `data-is-*` 仅在 master ON 产出（Canvas/Iso 各 1 处）；OFF 下无新增 DOM 属性。
3. IS-3 三项真实：渲染体插桩位置正确；rails 计数仅在 cache miss；结构门控由 `structuralKeyOf` 驱动。
4. IS-4 键成分静态正确（不含 `state`），且键对相机变化有区分力（测试 L-4 反证）。
5. IS-5：`preTerminationOverlay` 未被修改且语义仍为「非终态」（`preTerminationOverlay.ts:8,103-111`）；幂等 Set 存在。
6. 证据/装置：两轮均经 F40 唯一入口（`case=120s/whole=120s/step=30s/stall=30s`，无 overrun、`no_window=true`、`orphans=[]`、资源门通过）；view 33.24s、regression 60.16s，均 natural_exit。
7. 回归无损：47 files / 12 shards / **468 tests 全 PASS**（`regression_summary.json`），含 `r13StructureState`、`r13CanvasMemo`、`r13LabelIncremental`、`r13PanelMemo`、`preTerminationOverlay.*` 等既有守卫。
8. 写面：`cherry-studio-v1.9` 源码、`public/**`、`.eureka/.anchors/**`、`current-note.md`、`src/index*` 本轮零写入；`structureState.ts` 的可辨识变更为追加区（133-237），既有四导出回归通过（`r13StructureState.test.ts`）。**注**：无 git 基线，append-only 无法逐字证明（见 §5-8）。

---

## 5. 未独立验证项

1. **未复跑测试**：本轮结论基于代码与 JSON 证据静态核对；未执行 `python test_reports/f701a/is/model/run_is_stub_tests.py` 与 F40 适配器（只读审查约束）。
2. **note.md（17:52）作者归属**：内容含 TX/BP/IS 全支线并以「PL 代写」标注；无法从文件独立判定 IS lead 是否越权写主锚（文件权限层面无法证明）。
3. **cherry `node_modules/.vite-offset-52/**`（17:56）归属**：判断为 dev 实例运行期缓存（非源码、非本轮提交物），但无法独立证明由哪个实例产生。
4. **真实运行期行为**：无 live/dev 注入，IS-3/4/5 的真实帧时序、DOM commit 次数、SLO 均**未测**（与执行者声明一致：`当前不可判定`）。
5. **IS-5 native 链路**：BP `TerminalView` 未就绪、`terminalFacts` 无生产调用方；真实终止路径**当前不可判定**。
6. **祖先 stats / 级联（FC-IS-5.c）**：Canvas 层无 stats 投影，未覆盖；测试头仅登记「祖先 stats」，级联未登记。
7. **大 N（>160 fallback）与 N 档位**：本轮未涉及，**当前不可判定**。
8. **append-only 无独立基线**：仓库 `git log` 无任何提交（`main` 无 commit），无法用 diff 证明 `structureState.ts` 既有区段（1-131）与 view 文件未发生区段外改写；本审查仅能确认「追加区存在 + 既有导出/既有测试回归通过」。若需强证明，须由执行者提供改前快照或等价基线。

---

## 6. 后续动作

1. **可继续**（本轮 P1 视图层证据可作「机制级」输入），但**不得**据此宣告 IS-3/4/5 产品态闭合、不得改默认开关为 ON。
2. **closeout 前必须处理（SOFT）**：S-01（OFF 旁路口径）、S-02（IS-4 空真）、S-03/S-04（红绿登记与归因）、S-05（IS-5 接受面）、S-08（第二落点/状态锚点）。
3. **推进前建议处理**：S-06（tier 漂移）、S-07（对象级增量口径）；I-02/I-03/I-05 随实现收敛。
4. **需人类裁定**：S-05 的「integrity/source 由上游保证 vs UI 自校验」属契约级取舍（BP `TerminalView` 冻结前）；S-07 的「本轮是否接受 memo/缓存层作为 IS-P1 首版」属架构口径取舍。

---

## 7. 可证伪性声明

后续审查者读本文件 + 相同实体文件应可复现同一结论：所有发现均附 `file:line` 或 JSON 路径/字段；判读口径为「代码事实 vs 判据原文 vs 证据字段」三方对照（HC-1/EC-3），未使用推断性归因。HARD/SOFT/INFO 仅为本审查分级，不替代人类最终验收。
