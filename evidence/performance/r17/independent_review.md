# R17-A 独立观察（GN-004 / W5）— independent_review

> 观察者：R17-A 独立观察者（GN-004）。**不属于执行线程，不发放「通过」，不闭合；本文件是输入，不是闭合凭据。**
> 观察时点：2026-11-19 20:44（快照；此时 offset 70 的 W3-R3 正在运行）。
> 只读声明：本观察**未修改**任何执行者产物；仅新增本文件 `test_reports/r17/independent_review.md`。

---

## 0. 召回记录（每节点最小留痕）

| 项 | 记录 |
|---|---|
| 我是谁 | R17-A 独立观察者（GN-004），审查族，非治理权力面 |
| 当前节点 | W5 独立复核（只读） |
| G0（lelouch） | 已加载；本任务为只读审查，按叶型闭合执行，独立读取原文优先于摘要 |
| popper-sword / popper-sword-coding | 已加载；走「复核声明」分流——对端 = 作出声明的执行者，证据源 = 原文产物/日志/代码 file:line；先布探针（指定读哪些实体）后判定；红归因锚三件套；探测候选不写成结论 |
| 翁法罗斯之环（M4） | **不适用**——单线只读独立观察，无跨支线协同节点（记录在案，非遗漏） |
| 石心十人（TSL） | **不适用**——无跨线共享面/依赖需协商（记录在案，非遗漏） |

---

## 1. 审查对象

R17-A（`D_total < 300ms` 产品接线与逼近物理下限）当前执行快照的：
1. 四锚 + note：`.trae/specs/r17-dtotal-under-300/{spec,topology,tasks,checklist,note}.md`
2. 证据：`test_reports/r17/**`（W1 C2 臂、W2 代表树、W3/W3-R2 测量、decomp、causal、arms）
3. 产品 diff（只读）：`cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts`、`.../hooks/agents/useSubagentRunning.ts`、`.../pages/agents/AgentChat.tsx` 及其 `__tests__`

---

## 2. 读取实体（独立读取原文清单）

> **已独立读取原文，非仅阅读执行者摘要。** 下列为实读路径（按块列出）。

**四锚 + note（原文逐份）**
- `.trae/specs/r17-dtotal-under-300/spec.md`（136 行）
- `.trae/specs/r17-dtotal-under-300/topology.md`（104 行）
- `.trae/specs/r17-dtotal-under-300/tasks.md`（87 行）
- `.trae/specs/r17-dtotal-under-300/checklist.md`（78 行）
- `.trae/specs/r17-dtotal-under-300/note.md`（76 行）

**证据原文**
- `test_reports/r17/arms/ARMS.md`
- `test_reports/r17/arms/c2/note.md`
- `test_reports/r17/arms/c2/preexisting_typecheck_baseline.md`
- `test_reports/r17/arms/c2/redfirst/hook-red/r17c2-hook-red/stdout.log`（RED 实读）
- `test_reports/r17/arms/c2/redfirst/state-red/r17c2-state-red/stdout.log`（RED 实读）
- `test_reports/r17/arms/c2/green/hook/r17c2-hook-green/stdout.log`（GREEN 实读）
- `test_reports/r17/tree/W2_REPORT.md`
- `test_reports/r17/tree/w2_tree_sample.json`
- `test_reports/r17/tree/w2-tree-08/tree_result.json`
- `test_reports/r17/tree/stop_pilot/STOP_PILOT_REPORT_2.md`
- `test_reports/r17/paired/W3_REPORT.md`
- `test_reports/r17/paired/W3_R2_REPORT.md`
- `test_reports/r17/paired/README.md`
- `test_reports/r17/paired/summary_desc.json`
- `test_reports/r17/paired/cases_desc.json`
- `test_reports/r17/paired/redfirst_analysis.json`
- `test_reports/r17/paired/redfirst_tui_desc.json`
- `test_reports/r17/paired/91_redfirst_analysis.py`
- `test_reports/r17/paired/92_redfirst_tui_desc.py`
- `test_reports/r17/paired/tui_predicate_r17.py`
- `test_reports/r17/paired/w3-a02-child/child_stop.json`
- `test_reports/r17/paired/w3-d03-c0/paired_desc.json`
- `test_reports/r17/paired/f40_w3-a02-child/01_02_child_stop_r17.py/{result,time_wall,resources,preflight,orphans}.json`（F40 九件套抽样）
- `test_reports/r17/paired/cleanup_final_r2.json`
- `test_reports/r17/decomp/DECOMP.md`
- `test_reports/r17/causal/CAUSAL.md`
- `test_reports/r17/baseline/README.md`
- `test_reports/r17/_harness/selftest.json` + `selftest_r17.py`（`t_static` 段）
- `test_reports/r17/_harness/redfirst.json`
- `test_reports/instances/OFFSET_REGISTRY.md`（offset 70 行，尾部）

**产品代码（只读）**
- `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts:842-926`
- `cherry-studio-v1.9/src/renderer/src/hooks/agents/useSubagentRunning.ts:41-210`
- `cherry-studio-v1.9/src/renderer/src/pages/agents/AgentChat.tsx:292`（`useRunningChildSessions(delegatedBlocks, readR166C2())`）
- `.../pages/agents/components/AgentSessionInputbar.tsx:400`（省略第二参）
- `.../pages/agents/__tests__/AgentChat.test.tsx`（findByRole/findByTitle 段）
- `.../hooks/agents/__tests__/useSubagentRunning.r7.test.tsx:360-500`

**运行态信号**
- `Get-NetTCPConnection` 端口 5243 / 9403 / 23403 / 8781 / 23342 / 23336 / 8770 / 23333 实测
- 进程启动时间（PID 11200 / 25972 / 27892 / 17204 / 10508 / 23188）
- 产品三文件 + 测试文件 mtime；`src/main`、`public`、`modules`、`current-note.md` mtime 扫描

---

## 3. 核心证据（逐条对应观察清单）

### 3.1 KPI 诚实性 —— 未见「冒充」，但存在口径重定义（见软阻断 SB-A）

**没有把 `D_DOM` / aux child-stop 冒充产品 `D_total`。**
- `test_reports/r17/arms/ARMS.md:5-7` 明确：C0/C2 为「主臂（KPI）」；`auxiliary_child_stop` 的「是否产品 KPI = **否**（仅 KPI 语义裁决输入）」。
- `paired/W3_REPORT.md:21-22` 明确 aux child-stop 为「PASS（1 valid）」但「非产品 KPI」；`D_total < 300ms` 判为「**未达成（pilot n=1，语义待裁决）**」。
- `paired/W3_R2_REPORT.md:23-24` aux 仍标「非 KPI」；`A_main/B_render` 标 `UNDECIDABLE(no_main_process_terminal_frame_ts)`，未用渲染层代理冒充主进程段（`decomp/DECOMP.md:4-6`、`causal/CAUSAL.md:20`）。
- 未发现任何 `D_DOM` 当产品 KPI 的措辞；`decomp/DECOMP.md` 明确「不得把 D_ingress 冒充 A_main」。

**`<300ms` 未出现「未经验证的 PASS」。**
- 全部有效样本均 >300ms：`w3-a02-child 436.2ms`、`w3-a07-child 390.3ms`（`cases_desc.json`）、`w3-d03-c0 566.1ms`、`w3-p02-c2 690.1ms`（retro）。`W3_REPORT.md:22` 与 `CAUSAL.md:20` 均如实写「未达成 / >300ms」。
- 仓库内无 `REPORT.md` / `GATE.json`（W4 未开始），因此不存在「最终报告宣称 <300 PASS」的证据。

**`t_ui` 算子化确有显式「待人类 [V]」标注，且保留 `root_no_terminal_affordance`。**
- `paired/tui_predicate_r17.py:1-16` 定义 `t_ui := first non-root terminal DOM flip`，并写明「KPI refinement, pending human [V]」「`t_ui_root` recorded as `null + root_no_terminal_affordance` … MUST NOT be reported as valid」。
- `paired/W3_R2_REPORT.md:32-37`：「该算子化为 **KPI 口径细化，待人类 [V] 确认**；不得据此判产品红，也不得隐去『root 无终态』事实」。
- `paired/summary_desc.json` 的 `tui_definition.status = "KPI refinement, pending human [V]"`、`t_ui_root = "null + root_no_terminal_affordance"`。
- 样本级证据保留事实：`w3-a02-child/child_stop.json` 与 `w3-d03-c0/paired_desc.json` 均有 `root_terminate_affordance.count = 0`；d03 的 `t_ui_root = {value:null, null_reason:"root_no_terminal_affordance"}`。
- ⚠ 但 `test_reports/r17/arms/ARMS.md` 的 R2 段（36-48 行）**未带 `[V]` 标注**（仅称「新 t_ui 谓词」），且该段表格有乱码（`\node≥10` 断行）——格式与标注一致性问题，见观察项 O-13。

### 3.2 红先证可复算 —— RED 确为 `AssertionError`，GREEN 正向，`pair_ok` 自洽

- `paired/91_redfirst_analysis.py:28-45`：`check()` 在 `got != expect` 时 `raise AssertionError`；`two_run()` 的 RED 分支以 `expect=False` 调用「本就为真」的谓词 → 必抛 `AssertionError` → `red_raised = not passed`。GREEN 以 `expect=True` 正向通过。`all_pair_ok` 由五个子项 `pair_ok` 的合取构成（132-134 行）。
- `redfirst_analysis.json`：P1 gate / P2 terminal==1 / P3 D_total 端点 / P4 恒等式 / P5 C2 override 均 `red_raised=true, green_passed=true, pair_ok=true`，`all_pair_ok=true`。可复算入口 = 运行 `91_redfirst_analysis.py`（确定性回放，不启实例）。
- `paired/tui_predicate_r17.py:63-90`：`red_first()` 用 `TuiPredicateError(AssertionError)` 子类；RED1（仅 root flip 却断言有值）抛、RED2（有后代 flip 却期望 None）抛；GREEN 取最早非 root flip（120/110 → 110）并通过；`pair_ok = red1 ∧ red2 ∧ green ∧ lh_stable ∧ lh_discriminates`。`redfirst_tui_desc.json` 对应全 true。
- 样本 `w3-d03-c0/paired_desc.json` 的 `red_first_predicate` 与每 case `preboot{live_red_ok, live_green_ok}` 均 true；C2 preboot RED/GREEN 亦有 `w3-p02-c2` 记录。
- `pair_ok` 自洽：JSON 值由脚本合取生成，未见手工硬编码 true（脚本内无对 `pair_ok` 的常量赋值）。
- ⚠ 覆盖点：P1–P4 的 red-first 主体是 **aux `w3-a02-child`**（非产品 KPI 主臂）；产品主臂（root-stop）的 red-first 实际只有「新 `t_ui` 谓词 + preboot」两处。见观察项 O-14。

### 3.3 器械自检 —— 观测动作确实发生的证据在场（IPv6 去重仅自报）

- `w3-a02-child/child_stop.json`：`selfcheck.mo_hits_gt0=true, mo_hits=1`；`terminal_ingress_gt0=true`（`read.evt` 有值）；`commit_seq={null, reason:"product_seq_mark_absent"}`；`process={runtime_pid:28448, alive:true, cdp_owner_pids:[28448], owner_dedupe_ok:true, ok:true}`；端口 owner：9403/23403 → 28448，5243 → 28416，8781 → 23408，23342 → 10932，与 runtime 一致。
- `w3-d03-c0/paired_desc.json`：`selfcheck{mo_hits_gt0:true, terminal_ingress_gt0:true, commit_seq null+reason, process pid 19108 alive, dedupe_ok:true}`；`selfcheck_desc.mo_desc_hits=9`；端口 9403/23403 → 19108 与 runtime 一致。
- F40 九件套抽样齐全（`f40_w3-a02-child/01_02_child_stop_r17.py/`）：`result.json`（status=PASS, exit 0, wall 47.978s < 118s, wall_violation=false）、`time_wall.json`、`preflight.json`、`cmd.json`、`stdout.log`、`stderr.log`、`progress.txt`、`resources.json`（avail_min 11266MB ≥6144；child RSS max 116.75MB <1024）、`orphans.json`（`orphans:[]`）。
- ⚠ **IPv4/IPv6 去重不可独立验证**：所有 `owners` 记录只有 `127.0.0.1` 单族条目，未见 IPv6 条目；`owner_dedupe_ok:true` 为执行者自报布尔值。见「当前不可判定」U-6。

### 3.4 四值与 invalid 处理 —— 大体合规，存在一处标签风险

- 四值使用：`BLOCKED`/`UNDECIDABLE` 未被写成 PASS（`cases_desc.json` 逐 case：d01/d04/d05/d06/d07/d08=UNDECIDABLE，d02=BLOCKED，d03=PASS；aux a02/a07=PASS，a01/a04/a05=UNDECIDABLE，a03/a06/a08=UNDECIDABLE(root_not_resolved)）。
- invalid 不计分母：`summary_desc.json.attempts` 分层 `attempted/pass/invalid/blocked`；`C0_root_stop {attempted:4, pass:1, invalid:3}`、`C2_root_stop {attempted:4, pass:0, invalid:3, blocked:1}`。
- 不 retry 同号：d01–d08 与 a01–a08 均为独立新号；未见同号重跑。
- clean/storm 不混：全部 `arm=clean`（`cases_desc.json`、`summary_desc.json`）。
- ⚠ **标签风险**：`summary_desc.json.verdicts.c0_baseline_new_predicate = "PASS (n=1 valid)"`。spec C3 / checklist K6 要求 C0 基线 `n≥21 valid`；n=1 不满足 C3。虽然括注了 n=1，但「PASS」字样可能被下游 GATE/报告误读为 C3 达标。见观察项 O-03。
- ⚠ d02 由 `BLOCKED(preflight kernel_api_200)` 被说明为「随后独立复核 200」的瞬时环境问题（`W3_R2_REPORT.md:115`），但未给出该「独立复核」的证据路径。见观察项 O-14（附）。

### 3.5 C2 不变量 I-1..I-6 —— I-2 改写「方向合理、有证据、但收窄覆盖」

逐项（以 `W3_R2_REPORT.md:130-137` 与 `w3-d03-c0/paired_desc.json` 为准）：

| 不变量 | 实际状态 | 观察意见 |
|---|---|---|
| I-1 terminal=1 | d03：**root session** terminal count=1（`paired_desc.json` `terminal`），但目标子节点终态另有事件、未计入该计数 | 收窄为「root 会话 terminal=1」；**目标子节点 exactly-once 未被断言** |
| I-2 DOM flip=1 | **显式语义改写** 为「t_ui 目标节点唯一翻转」；d03 `flip_count=2`（两个不同节点各 1 次），目标 1 次 | 见下方专项判断 |
| I-3 无重复节点 | d03 `ids_at_stop` 10 个唯一 id，`quota_dom={0:1,1:3,2:6}` | 成立 |
| I-4 exactly-once | root terminal 1 次；notify 计数未采 → 子项 UNDECIDABLE | 如实标不可判定 |
| I-5 layout/label/node 可比 | d03 `layout_hash=d8eceeb985cb31e1`、10/3；C2 无 fresh 样本 ⇒ 跨臂不可比 | 如实 |
| I-6 runId/terminalId | runId `null+not_exposed_by_probe`；terminalId `null` + `source:"truth_db.session.terminal"` | terminalId 缺显式 `null_reason`（见 O-10） |

**对 I-2 改写的专项判断：**
1. **是否合理**：方向合理。产品 KPI 的停止 = 输入栏 pause（stop-all），一次操作会让**多个在跑子节点**并发进入终态；「全树 flip 恰好 1 次」在 stop-all 下本身是伪不变量，改为「目标节点唯一翻转」符合产品语义。
2. **是否有证据支撑**：有。`w3-d03-c0/paired_desc.json` 的 `flips` 显示两个**不同**节点各翻转 1 次（`h022ye81t`, `k28d72xpe`），`dom_states_after_stop` 显示二者 `state=cancelled, terminated=true`，`dom_flip.flip_count=2`，目标节点 1 次——与改写陈述一致。
3. **是否掩盖真实缺陷**：**存在覆盖缺口，但未发现已被掩盖的实证缺陷**。
   - (a) 非目标节点若「同一节点重复翻转」不再被 assert（原 I-2 会拦）；
   - (b) 终态集合只含 `cancelled/failed/terminated=true`，**排除 `succeeded`**——而 d03 `dom_states_after_stop` 中 10 个节点有 **7 个为 `succeeded`（文案「停了（已完成；可复活）」）**；若产品把 `succeeded` 视作「停止可见态」，则真实首个可见变化可能早于 566.1ms。该口径会**保守高估** D_total（不会凭空制造 <300ms PASS），但属于口径待裁决；
   - (c) root-stop 路径的 exactly-once 只钉 root session，**未钉 t_ui 目标子节点的 terminal**（d03 无 `terminal_subject` 字段，a02 才有 `terminal_subject.is_child=true`）。
   - ⇒ 建议将 I-2 记为「I-2(rewritten, pending [V])」，并补「目标子节点 terminal==1」「同名节点重复 flip」两条断言。

### 3.6 写面 —— 产品改动落在 C2 授权区段；未见越界（current-note 一项待归因）

- **产品代码内容**：`subagentState.ts:842-926` 为 C2 区段（`C2_DEFAULT_ENABLED=true`、`coerceC2Switch`、`readC2Enabled`、兼容导出 `readR166C2`、`subscribePerNode`、`notifyCoalesced`）；`useSubagentRunning.ts:41-210` 为 C2 区段（`terminalFactSnapshotKey`、默认参数 `readC2Enabled()`、`c2Notify`、two-channel 收窄）。均在 spec §5 授权范围。
- **mtime 佐证**：`subagentState.ts` 17:05:53、`useSubagentRunning.ts` 18:44:34、`subagentState.test.ts` 17:03:29、`useSubagentRunning.r7.test.tsx` 18:43:41、`AgentChat.test.tsx` 17:14:27；`AgentChat.tsx` mtime = **12:35:46（早于 R17 开始 17:03，未改）**。故 G-1 字面「三个文件接线」实为 **2 个产品文件 + 测试**（`AgentChat.tsx` 经 `readR166C2` 兼容导出自动生效，功能等价）。见观察项 O-08。
- **未触碰主进程**：`cherry-studio-v1.9/src/main` 今日 09:00 后**无**修改文件（扫描为空）。
- **public/**：今日修改集中于 11:55–12:00（anchor schema/CHANGELOG），**早于 R17 开始（17:03）**，不归因 R17。
- **modules/**：源码修改最新 15:00（早于 R17 开始）；20:31 的 `data/b7/*` 为运行期数据（bridge 运行产物），非源码写。
- ⚠ **current-note.md**：mtime = **2026-11-19 19:57:54**，落在 R17 执行窗口内；R17 note 声明 `G2 = N/A（execution thread）`、不写 current-note。**无法归因到 R17**（可能为其他支线/主线程 G2）。见「当前不可判定」U-5。

**`preexisting_typecheck_baseline.md` 的「非本臂引入」论证：基本成立，但证据强度中等。**
- 成立点：module12 文件 mtime `2026-11-18 12:31:31`（早于 W1 全部改动约 29h）；W1 写集不含 module12；隔离运行 `--noUnusedLocals false --noUnusedParameters false` → exit 0（13.1s）；`canTerminateLifecycle` 仅命中 import 行。
- 弱点：隔离运行**禁用了未使用符号这一类**，因此只能证明「无其它类类型错误」，不能证明「W1 未引入本类错误」；mtime 也不是「未写」的行为证明。更严谨做法 = 只放行该单条既有诊断（如把已知 module12 TS6133 过滤为基线），其余诊断一律 fail。见观察项 O-09。

### 3.7 时间墙 / 清理 —— 已有案例合规；R3 清理尚不可得

- F40 适配器九件套 + 墙：`result.json` wall_actual 47.978s ≤ 118s，`wall_violation=false`，`wall_trigger=natural_exit`；`time_wall.json` 记录 case/whole/step/stall 与 approval。
- 清理：`cleanup_final_r2.json` → `verdict=PASS, residue=[], live_owners` 全空；5243/9403/23403/8781/23342 全 FREE；共享 8770(23188)/23336(10508) `record_only_unchanged=true`。
- 按名杀：清理记录按 `recorded_pids` 精确 PID（`orphans.json.kill_method=null`；`cleanup_final_r2.json.killed` 列出精确 PID 列表）。
- ⚠ **当前快照 offset 70 仍在用**：实测 5243(11200)/9403(25972)/23403(25972)/8781(27892)/23342(17204) 均 LISTEN，进程启动于 20:39:51–20:40:19；`OFFSET_REGISTRY.md` 最后一行 `R17-A W3 aux C0 samples（W3-R3）… IN USE | 20:39:45` **无对应 RELEASED 行**。这是**在运行的 R3**，不是孤儿；但 R3 的 finally 清理证据在快照时**尚不可得**。见「当前不可判定」U-7。

### 3.8 新事物双通道 —— A/B 均有设计，C2 的 live「效果」未独立观测

- checklist §2 明确两通道：A = W1 单测/不变量/红先证；B = W2 树 + W3 MDLT（提示词驱动真实树 → 点击停止 → 逐环机判）。
- 通道 A 实据在场：`arms/c2/redfirst/**` 与 `green/**`（hook RED 1 failed「expected 3 to be 2」→ GREEN 17 passed；state RED 5 failed「readC2Enabled is not a function」→ GREEN 62 passed）。
- 通道 B 实据在场：`tree/w2_tree_sample.json`（node=11/label=3，双侧 consistent=true）+ `paired/**`（root-stop / child-stop MDLT，含 preboot reload 自检）。
- ⚠ **C2 的 live 功能差异（per-node vs global 订阅）未被独立观测**：`W3_REPORT.md:86` 自述「无渲染计数探针 → 该子项 `当前不可判定`」。故「C2 产品化」在通道 B 的**效果**侧仍缺证据。

---

## 4. 硬阻断

**硬阻断：0。**

- 未发现「声称闭合 task 的实体文件缺失/为空」：W1 声称的 RED/GREEN stdout、W2 树样本与 `tree_result.json`、W3 case JSON 与 F40 九件套均实存。
- 未发现「测试输出与闭合声明矛盾」的确证：无 `<300ms` PASS 声明；无把 D_DOM/aux 写成产品 KPI 的声明。
- 未发现「绕过预定义闭合信号」：新增判据均走 red-first 双跑；case 均经 F40 入口。

> 注：不把「当前不可判定/未达成」当作硬阻断；按三值纪律，它们单列于第 6、7 节。

---

## 5. 软阻断（须原样送达人类）

### SOFT_BLOCK SB-A（1 项）：产品 KPI 端点被「Lead 裁决」重定义，人类 [V] 未到，却已产出 case 级 PASS

- **性质**：方向/口径实质偏离（spec §3 固定「点击停止 → 集群树终态 DOM 可见」；实现改为「首个非 root 终态 DOM flip」），且该重定义由 **Lead 裁决**作出，**人类 [V] 尚未确认**。它被用于把 `w3-d03-c0` 判为 case 级 `PASS`（D_total=566.1ms）。
- **证据**：
  - `paired/tui_predicate_r17.py:1-16`（pending human [V]）
  - `paired/W3_R2_REPORT.md:32-37`（KPI 口径细化，待人类 [V]）
  - `paired/summary_desc.json` `tui_definition.status`
  - `paired/w3-d03-c0/paired_desc.json`：`inner.verdict = UNDECIDABLE / reason=no_terminal_dom_flip_observed`（原口径），而**外层** `verdict = PASS / reason=descendant_terminal_visible_measured`（新口径）——同一份证据在同一文件内出现「原口径 UNDECIDABLE / 新口径 PASS」双重判定。
  - `arms/ARMS.md:36-48` R2 段未带 `[V]` 标注。
- **缓解事实（有助于人类裁定）**：重定义是**显式披露**的、并**保守**（把端点从 root 改为 descendant；d03 的 7 个 `succeeded` 节点未计入，故不会凭空制造更快数值）；所有样本仍 >300ms，**没有制造 `<300ms` PASS**。
- **为什么仍算软阻断**：KPI 端点定义是 spec 冻结项，属人类 [V]；在 [V] 前以新口径输出 case 级 PASS，存在被下游当作「产品 KPI 已验证」的漂移风险。须由人类裁定口径（root 终态 / 首个非 root 终态 / 树收起 / 产品加 root 终态标记），再决定 d03 的 PASS 是否成立。

> 其余未决项均未达到 SB-B（假闭合证据）/ SB-C（批量模板化 [V]）的触发条件，故不列为软阻断。

---

## 6. 观察项（非阻断，但需在 GATE/报告前处理）

- **O-01 tasks.md 状态板滞后于证据**：`tasks.md:41-50` 仍把「C2 接线/代表树/C0/C2」标为「未闭合」，`tasks.md:58-64` W3/W4/W5 仍为「待启动」，而 `test_reports/r17/{arms,tree,paired,decomp,causal}` 已有大量产出。属 SC-3/HC-3 状态同步缺口（非假闭合，因为未宣称已闭合）。
- **O-02 baseline 目录与 R2 汇总矛盾**：`baseline/README.md:4` 称「C0 基线未取得（n=0 valid）」，而 `paired/summary_desc.json` 的 C0 新谓词有 1 valid（566.1ms）。后者属实（在 `paired/` 而非 `baseline/`），但 `baseline/` 未同步，读者按目录会误读为 n=0。
- **O-03 「PASS (n=1)」标签风险**：`summary_desc.json.verdicts.c0_baseline_new_predicate="PASS (n=1 valid)"`。C3 要求 `n≥21`；建议改为「case-level valid=1；C3 未达标」。
- **O-04 不变量收窄（I-1/I-2）**：见 3.5。建议显式登记为「rewritten, pending [V]」，并补目标子节点 exactly-once、同节点重复 flip 断言。
- **O-05 终态集合排除 `succeeded`**：d03 中 7/10 节点最终 `succeeded`（「停了（已完成；可复活）」）。若产品把该状态视作停止可见，则「首个可见变化」可能早于 566.1ms；当前口径偏保守，需 [V] 确认「终态」是否含 `succeeded`。
- **O-06 C2 主臂停臂的归因**：C2 连续 3 次 invalid（均为 `root_idle_before_gate`/模型树不足）后停臂。invalid 与 C2 无关（环境/模型方差），据此停掉产品 KPI 主臂虽诚实，但使 C2-vs-C0 永久 `UNDECIDABLE`；建议重开一轮（新号）或显式记录「停臂属预算决策，不是 C2 无效」。
- **O-07 无 REPORT/GATE**：`test_reports/r17/` 根下无 `REPORT.md`/`REPORT.html`/`GATE.json`（W4 未启动）。故 checklist K17「报告/GATE 如实」与 GATE 的 `write_surface_check`（K16）在快照时不可核。
- **O-08 G-1「三文件」≠ 实际**：`AgentChat.tsx` mtime 12:35（未改），实际改 2 个产品文件；经 `readR166C2 = readC2Enabled` 兼容导出功能等价。建议在交付记录中显式说明「第三文件无需改动」。
- **O-09 typecheck 论证偏弱**：见 3.6 末。建议用「仅放行已知 module12 TS6133」的方式复核，而非全局禁用 `noUnusedLocals`。
- **O-10 terminalId 缺显式 `null_reason`**：d03 与 a02 均 `terminalId={value:null, source:...}`，无 `null_reason`；spec I-6 要求「有值或 `null+reason`」。建议补 `null_reason:"product_terminal_id_empty"`。
- **O-11 ARMS.md 格式损坏且缺 [V]**：`arms/ARMS.md:40-48` 两行表头被 `\n` 撕裂（`\node≥10`），R2 段未标 `[V]`。
- **O-12 W2 样本投影丢字段**：`tree/w2_tree_sample.json` 的 `dual_side.agents_db_path = null`，而 `tree/w2-tree-08/tree_result.json` 的 `dual_side.agents_db.path` 有值。样本投影应保真。
- **O-13 适配器 status 与 case verdict 的映射**：`paired/README.md:40` 说明「adapter status 来自退出码；UNDECIDABLE 也返回 1」——即 UNDECIDABLE 的 case 在 adapter 层会显示 FAIL。已披露，但易致误读；GATE 需以 case verdict 为准并标明。
- **O-14 red-first 覆盖主体**：产品主臂的 red-first 主体是 aux 样本（见 3.2 末）；d02 的「随后独立复核 200」缺证据路径（见 3.4 末）。

---

## 7. 当前不可判定（缺什么已写明）

| # | 项 | 状态 | 缺什么 |
|---|---|---|---|
| U-1 | C2 相对 C0 的增益 | `当前不可判定` | 无同栈交错 valid 对（C0 1 valid 在 d03，C2 0 fresh valid）；需重开一轮新号 paired |
| U-2 | 产品 `D_total` p50 / 分布 | `当前不可判定` | 有效样本 n=1（d03）；p50 不可算；且样本均 >300ms（点值「未达成」，分布不可判定） |
| U-3 | `A_main` / `B_render` / 物理下限 | `当前不可判定` | 无主进程终态帧时间戳（`kernel_timing.count=0`）；需主进程/桥只读时间戳（BLOCKED 写面 → 闸门包） |
| U-4 | C3「C0 基线 n≥21」 | `当前不可判定/未达` | 仅 1 valid；`baseline/**` 无 n≥21 样本 |
| U-5 | `current-note.md` 19:57 修改的归属 | `当前不可判定` | mtime 落在 R17 窗口，但无写入者证据；需主线程/其他支线认领 |
| U-6 | IPv4/IPv6 owner 去重 | `当前不可判定` | 证据只记录 IPv4 owner；缺 IPv6 枚举原始输出 / 去重算法输出 |
| U-7 | R3（offset 70）最终清理 | `当前不可判定` | 快照时 R3 在运行（端口 LISTEN、registry IN USE，无 RELEASED 行）；需其 `--stop` 后 cleanup + 端口 FREE 证据 |
| U-8 | K4「C2 root 订阅收窄生效」live 计数 | `当前不可判定` | 无渲染/订阅计数探针（`W3_REPORT.md:86` 自述） |
| U-9 | K17 / GATE 写面自检 | `当前不可判定` | W4 未产出 REPORT/GATE |
| U-10 | post-MO / paint 段 | `当前不可判定` | 沿用 R16.6；需独立 paint 自检成立 |

---

## 8. 未独立验证项（仅基于执行者声明，未经我独立验证）

1. **我没有重跑任何 live case / adapter / red-first**：我只读了脚本实现与已记录输出（RED/GREEN stdout、case JSON、九件套）。RED 的「确实抛 `AssertionError`」由**读脚本代码**确认其分支逻辑，非我实跑复现。
2. **双侧树真实性**：我读了 `w2-tree-08/tree_result.json` 的 `dual_side`（agents_db 11 行 / kernel 61 会话 / matched 10 / consistent=true），但**未重查**当时的 agents.db 与 kernel（R5 已注明 db 被后续 provision 清空）。按 §4.14 口径，我未执行当次三方对账。
3. **清理 PID 归属**：`cleanup_final_r2.json` 声明精确 PID 清理且共享 owner 不变；我核了共享端口 owner（10508/23188）与实例端口 FREE 的**当前**状态，但**未独立证明**被 kill 的每个 PID 均属 R17 自起（无启动归属原始记录逐条比对）。
4. **typecheck 归属**：mtime 与写集支持「非本臂引入」，但我**未重跑**官方 `tsgo` 与隔离命令。
5. **hash / 指纹**：未重算 `layout_hash`、module12 SHA256 等。
6. **R3 运行中**：快照时 API/bridge/kernel 活动存在（b7 数据更新），我未介入、未停止、未改变其状态。

---

## 9. 后续动作（输入，不是「通过」）

1. **【人类 [V]，对应 SB-A】** 裁定产品 KPI 的 `t_ui` 端点口径：
   - (a) 坚持 spec §3「root 终态」（则该产品上结构性无值，需另立可见性定义）；
   - (b) 接受「首个非 root 终态 flip」（则 d03=566.1ms 成立为 C0 基线样本，但仍 >300ms）；
   - (c) 改「树收起/回合切换可见」；
   - (d) 产品给 root 加终态标记（产品改动，需另开授权）。
   **在 [V] 前，`w3-d03-c0` 的 `PASS` 只能读作「新口径下 case 级有效」，不得读作产品 KPI 已验证。**
2. **【执行者，GATE 前】** 修 O-01/O-02/O-03 状态与标签：tasks 状态板同步、baseline 目录与 R2 汇总对齐、「PASS (n=1)」改为「case valid=1；C3 未达标」。
3. **【执行者，测量补强】** 补「目标子节点 terminal==1」「同名节点重复 flip」断言；补 IPv6 owner 枚举原始输出；补 d02 transient 200 的证据路径。
4. **【执行者，W4 前】** 产出 REPORT/GATE，并在 GATE `write_surface_check` 中显式记录：`current-note.md` 19:57 修改的归属（U-5）、`AgentChat.tsx` 未改的等价说明（O-08）、typecheck 既有错误的单条放行复核（O-09）。
5. **【人类/主线程】** 决定是否重开一轮 C0/C2 paired（新号、同模板、交错），以解 U-1/U-2；C2 live 效果需渲染计数探针（U-8）。
6. **【执行者】** R3 结束后补 `--stop` 清理与端口 FREE 证据，并补 OFFSET_REGISTRY 的 RELEASED 行（U-7）。

---

## 10. 观察结论摘要（不发放「通过」）

- **硬阻断：0**
- **软阻断：1（SB-A：KPI 端点由 Lead 重定义、人类 [V] 未到、已产出 case 级 PASS）**
- **观察项：14（O-01 ~ O-14）**
- **当前不可判定：10（U-1 ~ U-10）**
- **我的独立读取**：已独立读取四锚原文 + note + `test_reports/r17/**` 关键证据原文 + 产品三文件与测试 + 运行态端口/进程信号；未只读摘要。
- **一句话**：执行侧在诚实性上总体良好（无 `<300ms` 假 PASS、aux/D_DOM 未冒充产品 KPI、RED 确为 AssertionError、器械自检与九件套在场、清理有证据）；**核心未闭合**是「C2-vs-C0 paired 未成立」「`A_main` 不可测」「KPI 端点改写待人类 [V]」，且存在一处 KPI 口径软阻断与若干状态/标签需在 GATE 前收敛。

> 本文件是 GN-004 独立观察的**输入**，不是闭合凭据。硬阻断 / 软阻断须由主张者原样送达人类；闭合、接受、责任不在此线程。
