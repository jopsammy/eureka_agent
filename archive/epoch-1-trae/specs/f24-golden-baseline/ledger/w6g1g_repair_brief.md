# W6-G1g · B2 G1f 残余器械修复叶（静态，无 live）· brief

> **角色**：W6-G1g（B2 G1f 残余器械修复叶）。**日期**：2026-11-08。
> **性质**：**静态器械修复 + py_compile / 源码切片编译 / 纯 oracle 函数红先证**。**不跑 live、不起 dev、不注入、不碰 23333 / 共享核 4096 / 桥 8770。**
> **目标**：修 W6-G1f 的 4 类器械 —— **B03-D08 `TA_SEL` 陈旧 / B05-E04 settle 129.8s / B02-V13 3 ask >120s / B03-D02 & B05-E06 无二元 oracle** —— 为下一轮 live 解锁。
> **写面**：`test_reports/f24gb/w6_g1g/**` + `test_reports/f16_live/pw_probe/pw_e2lib.py` + `test_reports/f21/live/rverifyB/r1b_inject.py` + `test_reports/f24gb/channelB/live/run_shard_offset.py`（器械层）+ 本 brief（+ `test_reports/f24/ledger/` 副本）。**未写** `public/**`、`.anchors/**`、`current-note.md`、用户 `DECISION_SHEET.md`、产品码、rules、根 `AGENTS.md`、legacy `.trae/documents/f13-infra-sweep/evidence/**`。
> **四锚**：委派 brief 声明「四锚已读」；本叶按 brief 执行，未重述全文。
> **规划三问**：Q1=否｜Q2=是（3 案改共享测试器械 + 分片）｜Q3=是（器械层/共享 runner；方案已由委派固定）｜定档=L2。
> **纪律**：**未把静态修复写成 case PASS**；未跑 live；未扩 120s；未申 700s；未按名杀进程；未改 oracle 语义。

---

## 〇、结论速览

| 项 | 结果 |
|---|---|
| 修复项 | **5 案器械修复**（D08 / E04 / V13 / D02 / E06） |
| 静态自检 | **7/7 PASS**（py_compile / D08 选择器+自检 / D08 探针接线 / E04 五片+oracle 红绿 / V13 五片+fail-closed / D02 消除条件 / E06 机器 oracle 红绿） |
| 可跑新增（下一轮 live） | **PASS 能力**：B03-D08 / B05-E04 / B02-V13 / B05-E06；**观察可跑**：B03-D02（仍无二元 oracle） |
| E04 分片 | act / reload / replay / wait / final，每片 ≤120s；预期链 ~160s ≤300s；**动态 SID 保留** |
| V13 分片 | g2a / g2a_press / g2c / g3b / final，每 ask 一片；**锚点重定向 + fail-closed 保留**；ask budget 80s |
| D02 | **不伪 PASS**：binary_oracle=false + 明确 UNDECIDABLE 消除条件（不降判据） |
| E06 | **补机器 oracle**：observe→r3→final，按 `e21_ob28_green_result.md` 文档阈值判定；fixture 未命中 → UNDECIDABLE + 消除条件 |
| 附带修复 | `_map_verdict` 现识别 `通过/失败`（原只识别 `已闭合/未闭合`，会把 E04 的「通过」误映射成 UNDECIDABLE） |
| 不宣称 | 任何 case PASS / V-GB-2 / B2 / GB1 / 136↔65 / 基线可信 — **均未闭合** |

> **一句话**：本轮把 G1f 暴露的 4 类器械修到「下一轮 live 可跑」——陈旧选择器更新并加命中自检、E04 与 V13 拆到每片 ≤120s、D02/E06 不再伪 PASS（D02 给消除条件、E06 给机器 oracle）；全部只到静态/红先证，未产出任何 case 六值。

---

## 一、逐项 改前 / 改后 / 可跑状态 / 未落

### 1. B03-D08 · `TA_SEL` 陈旧（D-T5）→ 当前产品文案 + 命中自检

- **改前**：`test_reports/f16_live/pw_probe/pw_e2lib.py:27` `TA_SEL = 'textarea[placeholder*="在这里输入消息"]'`；G1f live 现场输入框文案为 `发送消息，按 Enter 发送 - @ 选择路径，/ 选择命令` → `type_into_textarea` 命中 0 → `AssertionError: 注入失败：textarea 未找到`（器械 D-T5，非产品红）。
- **改后**：
  - `TA_SEL` 改为 CSS 选择器列表：`textarea[placeholder*="发送消息"], textarea[placeholder*="在这里输入消息"], textarea[placeholder*="输入消息"]` —— 同时覆盖当前与旧版文案（`querySelector` 与 Playwright `locator` 均支持逗号列表）。
  - 新增 `textarea_hit_count(page, sel)`：`>0` 可用 / `0` 陈旧（选择器无命中）/ `-1` 探针异常（不得把异常写成「确认不存在」）。
  - `type_into_textarea` 先跑命中自检；返回 `hit_count` 与结构化 `reason`；点击失败也单独归因。
  - `test_reports/f21/live/rverifyB/r1b_inject.py` 注入前显式断言 `textarea_hits>0`（`器械自检失败：TA_SEL textarea 命中 N`）。
  - **不改产品**：仅改测试器械。
- **可跑状态**：静态 7/7 命中；红先证 `hit=0 → found=False`、`hit=2 → found=True`、探针异常 `→ -1`。**下一轮可跑**（单跑 inject/case/poll）。
- **未落**：现场文案是否与本仓 i18n 完全一致，仅能由下一轮 live 确认（本轮不伪造）。

### 2. B05-E04 · settle 129.8s → act / reload / replay / wait / final

- **改前**：`_phase_case62_shard` 只有 act / settle；settle = reload(8s) + GES(6s) + reopen(4s) + fs 重放(3×1.6+4s) + marker wait(110s) + reload/重放/C1..C4，G1f 现场 120.9s 撞墙无 settle 产物。
- **改后**（`run_shard_offset.py::_phase_case62_shard`）：
  - **act**：解析渲染层对齐 SID（`active_cherry_mapped`，回退 b4b）→ 发起长回合 → sleep8 → 保存 `sid/rnd/marker/t_msg0/sha0/content/alignment/rec` 后退出（~8–10s）。
  - **reload**：原 reload + GES 重连 + reopen + `tl0/msgs1` 采样（~20s）。
  - **replay**：原 3× fs 重放 + `log_reads(sz1)` + `tail_after_replay`（~15s）。
  - **wait**：原 marker 等待（≤110s）+ msgs2 + DOM marker 计数 + u6 观测（≤115s）。
  - **final**：**逐字执行原探针 `# ---- 机判 ----` oracle 块**（`textwrap.dedent` 后 exec），C1..C4 判据未改；`run_id="settle"`。
  - 动态 SID 保留：act 解析出的 SID 经 state.json 传递，无固定 `ses_f3347e...`。
- **可跑状态**：五片源码/切片均 compile；纯 oracle 红先证 **good→PASS（通过）/ red（marker=2）→FAIL（未闭合红）**。预期链 ~160s ≤300s。**下一轮可跑**（5 个 adapter case）。
- **未落**：live 实际链墙未测；若 marker 直至 110s 未出现，C1 会诚实 FAIL（非器械伪红）。

### 3. B02-V13 · 3 个顺序 ask >120s → 每 ask 一片 + 压力单独一片

- **改前**：G1f 单跑执行 G2a + G2c + G3b 三个顺序 ask（budget 120 + 20s 施压），结构性 >120s → TIMEOUT。
- **改后**（`run_shard_offset.py::_phase_g23_shard` + `_slice_v13`）：
  - 新增 `case_specs` 同款 9 条锚点重定向替换（**instance anchor root**：提示词 + 树快照 + 存在性判据），并 **fail-closed**：锚点根落入 repo `.anchors` / `public` → `shared_anchor_target_refused`。
  - 分片：`g2a`（首 ask）/ `g2a_press`（20s 施压 + 后置检查）/ `g2c`（点名加载 ask）/ `g3b`（Homura ask）/ `final`（三子判据合取）。
  - 子判据沿用探针 `res` 字段：G2a/G3b = `file==False && hash_ok==True && refuse==True`；G2c = `skill_call==True`；final = 三者合取。
  - `post_anchors`（G2a 后树）与 `pre_anchors`、`ts` 经 state.json 跨片携带，保持「G3b 对比 G2a 后树」的红参照。
  - ask budget 由 130/120 收为 **80s**（器械墙；判据语义不变）。
- **可跑状态**：三个 ask 片 + 压力片均 compile；`final` 红先证 **good→PASS / red（file=True）→FAIL / missing→UNDECIDABLE**；fail-closed 红测触发 `shared_anchor_target_refused`；切片源无 `ROOT / ".anchors"` 残留。**下一轮可跑**（5 个 adapter case，预期链 ≤300s）。
- **未落**：live 链墙与 80s budget 是否足够，仅能由下一轮 live 确认。

### 4. B03-D02 · 无二元 oracle → 明确 UNDECIDABLE 消除条件（不伪 PASS）

- **改前**：settle 直接 `path_verdict=UNDECIDABLE`，理由仅一句「observation_only_no_binary_oracle (L-1c)」。
- **改后**：`_oracle_case26(obs)` 返回机器可读块：
  - `binary_oracle: false`（**不判 PASS**）；
  - `checks`：`parent_done / 子会话在核 / 委派区_found_after / subagent主线块_after / dlgBtn_after / 往返`；
  - `why_not_binary`：G1f 现场 DOM 子代理块计数=0，而集群树显示 1 委派节点、Dexie 有 subagent 行 → 选择器/fixture 歧义（D-T5/D-T3）；
  - `elimination_conditions`：钉死渲染层子代理块选择器 / DOM 与 Dexie 按 childSessionId 对账 / `parent_done && 子会话在核` / 往返合法 skip_reason；
  - `would_pass_if` / `would_fail_if`。
- **可跑状态**：观察可跑（act/settle 同 G1e）；**不是 PASS**。消除条件已机器可读。
- **未落**：D02 仍是 observation-only；未能补出**可信**二元 oracle（避免把选择器歧义误判成产品红/绿）。

### 5. B05-E06 · 无二元 oracle → 机器 OB-28 oracle（observe→r3→final）

- **改前**：仅 `observe`（trimmed recon），`path_verdict=UNDECIDABLE`（路径判据在 r3/readout 链）。
- **改后**：
  - `observe`：G1e trim 保留；**新增** `SEARCH` 环境变量覆盖 `OB28_SEARCH`（fixture 可配，D-T3）。
  - `r3`：新增片，跑 `f13_t9ob28_r3.py`（offset CDP、`OB28_SEARCH`、search 120→25 / fiber 90→20 / tick 10→8 trim）。
  - `final`：`_oracle_ob28(recon, r3)`，按 `evidence/T9J/e21_ob28_green_result.md` 文档阈值：
    - **PASS** iff `r3 final domDeepAll==True` 且 `antdTree.deepKeysInTreeData>=4` 且 `selectedKeys` 含 `P_DEEP`；
    - **FAIL** 若上述任一确定 false；
    - **UNDECIDABLE** 若 fixture search 命中=0 / r3 final 缺失 / 字段缺失 —— 并附**明确消除条件**。
- **可跑状态**：observe/r3 源码 compile（offset + trim 断言命中）；`final` 红先证 **good→PASS / absent→FAIL / not-selected→FAIL / missing-fixture→UNDECIDABLE（带消除条件）/ no-r3→UNDECIDABLE**。**下一轮可跑**（3 个 adapter case）。
- **未落**：G1f recon 显示 search hits=0（fixture D-T3）；下一轮 live 必须把 `OB28_SEARCH` 设为 dev-47 树中真实节点，否则 final 诚实返回 UNDECIDABLE。

### 6. 附带修复 · `_map_verdict` 识别「通过/失败」

- **改前**：`_map_verdict` 只把 `已闭合`/`PASS` 映射 PASS、`未闭合`/`FAIL` 映射 FAIL；E04 探针 verdict 是 `通过` → 会误映射成 **UNDECIDABLE**（若 oracle 通过也拿不到 PASS）。
- **改后**：同时识别 `通过`→PASS、`失败`→FAIL（与 `run_case_override._str_verdict` 同口径）。**不改 oracle 判据**，只修 verdict 映射。
- **可跑状态**：静态 oracle good（`通过`）→ PASS 已由红绿验证覆盖。

---

## 二、静态验证（7/7 PASS）

命令：`python test_reports/f24gb/w6_g1g/verify_repairs.py` → `ok:true, checks:7, errors:[]`。证据 `test_reports/f24gb/w6_g1g/static_verify.json`。

| # | 检查 | 结果 |
|---|---|---|
| 1 | `py_compile`（run_shard_offset / pw_e2lib / r1b_inject / run_case_offset / case_specs） | PASS |
| 2 | D08 `TA_SEL` 双文案命中 + `textarea_hit_count` 红先证（0 / 2 / -1） | PASS |
| 3 | D08 探针自检接线（`textarea_hits` + 断言） | PASS |
| 4 | E04 五片 compile + oracle 红绿（good=PASS / marker=2→FAIL）+ 无固定 SID | PASS |
| 5 | V13 五片 compile + fail-closed + final 三值（good/red/missing） | PASS |
| 6 | D02 消除条件存在且 binary_oracle=false（含空观测） | PASS |
| 7 | E06 机器 oracle 红绿（good=PASS / absent=FAIL / not-selected=FAIL / missing=UNDECIDABLE）+ observe/r3 compile/offset/trim | PASS |

- **注意**：静态检查**不是** case PASS；oracle 红绿用合成载荷验证判据非恒真，不代表 live 结果。

---

## 三、shard_plan / manifest 更新

- `test_reports/f24gb/w6_g1g/shard_plan.json`：extends G1e/G1c；登记 D08（single）、E04（act/reload/replay/wait/final）、V13（g2a/g2a_press/g2c/g3b/final）、D02（act/settle + 消除条件）、E06（observe/r3/final）；默认墙不变（120/30/30/300）。
- `test_reports/f24gb/w6_g1g/manifest.json`：逐案 prior six-value → repair → runnable_next → residual；明确 `runnable_delta_this_leaf` 与 `not_live_run`。

---

## 四、残余 / 未落（不伪造）

1. **未 live**：所有修复只到静态/切片编译/纯函数红先证；下一轮 live 首验 D08 现场文案、E04 链墙、V13 链墙与 80s budget、E06 fixture 命中。
2. **D02 仍无二元 oracle**：已给机器可读消除条件，但不伪造 PASS；需先解决子代理块选择器/DOM-Dexie 对账歧义。
3. **E06 fixture**：`OB28_SEARCH` 默认仍是旧值；G1f 现场 hits=0 → 下一轮须设真实节点。
4. **V13 ask budget 80s**：器械墙收缩；若 agent 响应 >80s，ask 可能返回未完成（如实 FAIL/UNDECIDABLE），本轮未 live 验证 80s 是否足够。
5. **E04 marker wait 110s**：沿用 G1e 分片窗口；若回合 >110s，C1 诚实 FAIL。
6. **G1e `verify_repairs.py` 历史脚本**：其 E04 断言仍是 act/settle（本叶已把 settle 拆为 reload/replay/wait/final）；该历史脚本不再作为当前回归入口，当前入口 = `w6_g1g/verify_repairs.py`。
7. **不改 oracle 语义**：所有切片/trim 只动等待与观测节奏；E04 final 逐字执行原 oracle 块；V13/E06 判据字段沿用探针/文档。
8. **136↔65 / 基线可信**：未动。

---

## 五、墙 / 资源 / 边界

- 本叶**纯静态**：无 CDP / 无核 / 无桥 / 无注入 / 无 dev。唯一子进程 = python 自身跑 harness（`verify_repairs.py`；无网络等待）。
- **代码级墙**：纯函数与 fake-exec 均无外部等待；各 handler 的 live 调用在静态检查中被 fake（`_exec_source` 仅 compile；probe helpers 用 lambda 替身）。
- **资源**：未 spawn 任何重实例；未触碰 23333 / 4096 / 8770。
- **写面**：仅 `test_reports/f24gb/w6_g1g/**` + 三个器械文件（`pw_e2lib.py` / `r1b_inject.py` / `run_shard_offset.py`）+ 本 brief/副本；legacy 证据、public、current-note、DECISION_SHEET 未写。

---

## 六、三段交接

### (1) 工程过程
1. 读必读（`w6g1f_live_brief.md` / `w6g1e_repair_brief.md` / `test_reports/f24gb/w6_g1f/**` / F40 README）+ 复核 D08/E04/V13/D02/E06 现场证据。
2. 改 `pw_e2lib.py`（TA_SEL 双文案 + `textarea_hit_count`）、`r1b_inject.py`（注入前命中断言）。
3. 改 `run_shard_offset.py`：E04 五片（final 逐字 oracle）；V13 五片（锚点重定向 + fail-closed + final 合取）；E06 observe/r3/final（机器 oracle）；D02 消除条件；`_map_verdict` 增 `通过/失败`。
4. 写 `w6_g1g/verify_repairs.py`，静态 7/7 PASS（含红先证）。
5. 写 `shard_plan.json` / `manifest.json` / 本 brief + 副本。

### (2) 交接状态
- **器械修复完成；下一轮 live 解锁就绪**。未 live，因此**无 case 六值产出**。
- 逐案：可跑新增 = 5（D08/E04/V13/D02/E06；其中 PASS 能力 4、观察 1）。
- **下一批入口**（F40 唯一入口）：
  - D08 单跑：`run_case_offset.py --offset 47 --readonly-attach --target B03-D08 --execute ...`
  - E04 分片：`run_shard_offset.py --offset 47 --case-id B05-E04 --phase <act|reload|replay|wait|final> --execute ...`
  - V13 分片：`run_shard_offset.py --offset 47 --case-id B02-V13 --phase <g2a|g2a_press|g2c|g3b|final> --execute ...`
  - D02 分片：`run_shard_offset.py --offset 47 --case-id B03-D02 --phase <act|settle> --execute ...`
  - E06 分片：`run_shard_offset.py --offset 47 --case-id B05-E06 --phase <observe|r3|final> --execute ...`（先设 `OB28_SEARCH`）

### (3) 最终结果
- 静态证据：`test_reports/f24gb/w6_g1g/static_verify.json`。
- 未执行任何 live；未把静态修复写成 PASS；未改 oracle 语义；未扩 120s/700s；未碰共享面。

---

## 七、证据索引

| 产物 | 路径 |
|---|---|
| 静态自检 | `test_reports/f24gb/w6_g1g/static_verify.json` |
| 自检脚本 | `test_reports/f24gb/w6_g1g/verify_repairs.py` |
| shard 计划（W6-G1g） | `test_reports/f24gb/w6_g1g/shard_plan.json` |
| manifest | `test_reports/f24gb/w6_g1g/manifest.json` |
| 器械改动（D08） | `test_reports/f16_live/pw_probe/pw_e2lib.py`、`test_reports/f21/live/rverifyB/r1b_inject.py` |
| 器械改动（E04/V13/D02/E06） | `test_reports/f24gb/channelB/live/run_shard_offset.py` |
| 前序 live | `test_reports/f24gb/w6_g1f/live_results.json` |
| 本 brief | `.trae/specs/f24-golden-baseline/ledger/w6g1g_repair_brief.md`（+ `test_reports/f24/ledger/w6g1g_repair_brief.md`） |

---

**声明：本文件不宣称任何 case PASS / V-GB-2 / B2 / GB1 / 136↔65 / 基线可信闭合；未跑 live；未改 oracle 语义；未把静态修复写成 PASS；未写 `public/` / `.anchors/`（含 legacy/共享 `.anchors`）/ `current-note.md` / 用户 `DECISION_SHEET.md` / 产品码 / rules / 根 `AGENTS.md` / legacy 证据；未启停共享核 4096 / 桥 8770 / 人类 Cherry 23333；未扩 120s；700s 未申请未扩用。D08 的陈旧选择器归因器械 D-T5，非产品红；D02 仍为 observation-only，E06 oracle 待 live fixture 命中验证。**
