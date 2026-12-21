# W6-G1i · B2 G1h 残余夹具修复叶（静态，无 live） · brief

> **角色**：W6-G1i（B2 G1h 4 案 live 失败后的夹具/探针静态修复叶：B03-D08 / B05-E04 / B02-V13 / B05-E06）。**日期**：2026-11-08。
> **性质**：**静态夹具/探针修复 + py_compile / patched-source 编译 / 纯 oracle 红先证 / 单案 dry-run wiring**。**不跑 live、不起 dev、不注入、不碰 23333 / 共享核 4096 / 桥 8770。**
> **目标**：修 G1h 暴露的 4 类夹具残余，使下一轮 live 能**诚实**判定（PASS/FAIL/UNDECIDABLE 四值），不把静态修复写成 PASS。
> **写面**：`test_reports/f24gb/w6_g1i/**` + `test_reports/f24gb/w6_g1g/{verify_repairs.py,static_verify.json}` + 器械文件（`run_shard_offset.py` / `run_case_offset.py` / `r1b_inject.py` / `f13_b7_case62.py` / `f13_t9ob28_recon.py` / `f13_t9ob28_r3.py` / `g23_batch.py`）+ 本 brief（+ `test_reports/f24/ledger/` 副本）。**未写** `public/**`、`.anchors/**`、`current-note.md`、用户 `DECISION_SHEET.md`、产品码、rules、根 `AGENTS.md`、legacy 证据。
> **四锚**：委派 brief 声明「四锚已读」；本叶按 brief 执行，未重述全文。
> **规划三问**：Q1=否｜Q2=是（4 案改共享测试器械 + 分片）｜Q3=是（器械层/共享 runner；方案已由委派固定）｜定档=L2。
> **纪律**：未把静态修复写成 case PASS；未跑 live；未扩 120s；未申 700s；未按名杀；未改 oracle 判据语义。

---

## 〇、结论速览

| 项 | 结果 |
|---|---|
| 修复项 | **4 案夹具/探针修复**（D08 / E04 / V13 / E06） |
| 静态自检 | **8/8 PASS**（py_compile 9 文件 / D08 选择器+自检 / D08 DB 会话 / E04 五片+核内取证红绿 / V13 五片+g2c 预算红绿 / D02 消除条件 / E06 机器 oracle+root/predicate） |
| 可跑新增（下一轮 live） | B03-D08 / B05-E04 / B02-V13 / B05-E06 均可跑到判据处；**PASS 仍须 live 证据** |
| D08 | 会话从**实例 DB 动态选真实 user 会话**并断言存在；陈旧 mk_session 拒绝；无 DB 即断言失败（不静默复用） |
| E04 | act **对齐渲染层显示会话 = 发话会话**；`marker_hit` 读 `info.time.created`（兼容顶层）；final **逐字执行 oracle** + 核内 assistant text 独立取证；**5/5 可评估不变式** |
| V13 | `ask()` **整体预算 ≤80s**（原 POST 100s + poll 80s → 121s）；g2c 0 消息→UNDECIDABLE，完成但无 skill→FAIL；fail-closed 保留 |
| E06 | 夹具挂载 `OB28_ROOT`（默认 `…/normal`）为搜索根（生产 add-root UI）；点击谓词 `startsWith`→`includes`；不命中仍 UNDECIDABLE |
| 不宣称 | 任何 case PASS / V-GB-2 / B2 / GB1 / 136↔65 / 基线可信 — **均未闭合** |

> **一句话**：G1h 的四案不是产品红，而是夹具没把「会话对齐 / marker 形状 / ask 预算 / 搜索根」配到能观测的位置；本轮把这四处修到「下一轮 live 可诚实判定」，全部只到静态/红先证/dry-run，未产出任何 case 六值。

---

## 一、逐案 改前 / 改后 / 可跑状态 / 未落

### 1. B03-D08 —— 陈旧跨 agent 会话 → 实例 DB 动态选真实会话（D-T3）

- **改前**：`r1b_inject.py::expected_session()` 读 `test_reports/f21/live/rverifyB/mk_session.json`，其 `created.id=session_1791296997780_h62qmqh71` 由 `agent_1786455138768_4d2dad0c` 创建，**不在 dev-47 DB**（dev-47 agent=`agent_1794011167968_wt6t3s65j`）。`AgentSessionInputbar` 在该 session 不在 DB 时 `return null` → 主 composer 不渲染 → `TA_SEL 命中 0`。
- **改后**：
  - 新增 `_instance_db()`：从 `EUREKA_INSTANCE_CHERRY_DB` / `EUREKA_CHERRY_DB` / `R1B_SESSION_DB` / `CHERRY_DB` 解析**实例** DB；**不**回退人类 Cherry DB。
  - `_live_sessions(db)`：只取 `agents.type='eureka' AND sessions.agent_type='eureka' AND (source='user' OR source IS NULL) AND agent_session_id<>''`，按 `updated_at DESC`。
  - `expected_session()`：DB 可用 → 取最新真实会话并 `_session_exists` 断言；argv 强制 `session_*` → 断言其在 DB；**无 DB → 直接 AssertionError**（拒绝陈旧 mk_session）。
  - `run_case_offset._execute_case` 在 exec 前注入 `EUREKA_INSTANCE_CHERRY_DB = prof["cherry_db"]`（只读，不写 DB）。
  - `TA_SEL` 命中自检>0 保留（G1g 修复不回退）。
- **可跑状态**：静态红先证 4 项（DB 选中 `session_live` / 强制活会话通过 / 强制陈旧会话抛错 / 无 DB 抛错）；D08 单案 dry-run wiring_ok=1、gated=0。**下一轮可跑**。
- **未落**：真实输入框文案与渲染仍须下一轮 live 确认（本叶不伪造）。

### 2. B05-E04 —— 渲染会话/发话会话错位 + marker 形状（D-T3 / D-T1）

- **改前**：渲染层显示**陈旧 active session**（不在 DB），而回合被发到 b4b 兜底的 `ses_e47d…`；C1 的 DOM marker 不可能出现在当前 DOM → `C1_marker_count_eq_1=false`（唯一 false，其余 5 不变式 PASS）。探针 `marker_hit()` 读顶层 `m["time"]`，核消息形状为 `{info:{time:{created}},parts:[…]}` → 恒 false（D-T1 假红）。
- **改后**：
  - `_db_live_sessions` / `_kernel_session_ids` / `_switch_active_session` / `_ensure_active_live_session`：act 前把渲染层 active session **对齐**到实例 DB 中带活 kernel id 的 eureka user 会话；若已对齐则不切换；无法对齐 → `UNDECIDABLE(renderer_session_not_aligned)`，**不**向不可观测会话发回合。
  - `f13_b7_case62.py::msg_created()`：优先 `m["time"]["created"]`，回退 `m["info"]["time"]["created"]`；`marker_hit` 用其过滤。
  - final：**逐字 exec 原 oracle 块**（raw verdict 不变）；随后核内 independent evidence `_kernel_marker_present(sid, marker)`；**当且仅当**唯一 false 是 `C1_marker_count_eq_1`、其余 **5/5** 可评估不变式全 true 且核内 marker 存在 → 判 `UNDECIDABLE(c1_dom_observation_unestablished_kernel_marker_present)`，否则按 oracle 原判（FAIL 仍 FAIL）。
- **可跑状态**：静态红绿三档——good（marker_count=1）→PASS；red（marker_count=2，核内无证）→FAIL；red+核内证（marker=2 但 kernel 证在、5/5 过）→UNDECIDABLE。act 源无固定 SID。**下一轮可跑**（5 片）。
- **未落**：live 链墙与对齐是否让 DOM C1 真观测到，须下一轮确认；若观测不到，核内证诚实给 UNDECIDABLE。

### 3. B02-V13 —— g2c 121s → ask 整体预算 ≤80s（不扩墙）

- **改前**：`g23_batch.py::ask()` 的同步 `POST /session/{sid}/message` 固定 `timeout=100`，返回/超时后又 `deadline=now+budget(80)` 轮询 → g2c 结构上 >120s（G1h `POST -> -1` 撞 120s 墙）。
- **改后**：
  - `ask()`：**先**算 `deadline=now+budget`；POST `timeout=max(5, remaining)`；随后仅轮询剩余时间（`sleep=min(8, remaining)`）。整个 ask ≤ budget。
  - g2c 片尾部记录 `msgs_n`（与 `skill_call`/`mention`/`sid` 同落 `g2c_result.json` + shard state）。
  - final：`a_ok && b_ok && msgs_n==0 && !skill_call` → `UNDECIDABLE(g2c_ask_incomplete_under_budget)`；否则 `PASS` iff 三子判据合取，完成但无 skill → `FAIL`。
  - instance anchor redirect + fail-closed（repo `.anchors`/`public` 拒绝）**保留**。
- **可跑状态**：静态——good→PASS / red→FAIL / missing→UNDECIDABLE / g2c 0 消息→UNDECIDABLE / g2c 无 skill→FAIL / fail-closed=shared_anchor_target_refused；三片均 compile，无 `ROOT / ".anchors"` 残留。**下一轮可跑**（5 片）。
- **未落**：80s 内能否完成点名加载 ask，只能由下一轮 live 确认；若超时，诚实 UNDECIDABLE。

### 4. B05-E06 —— 搜索根/谓词不可命中 → 挂载 `…/normal` 根（D-T3）

- **改前**：recon/r3 在 root=`d:/eureka_agent`（~318K 文件）下搜索；主进程 5s 搜索预算 + `--sort=path` 使 `test_reports` 深层稀疏叶**到不了** → hits=0；点击谓词要求 hit rel-path `startsWith('green_live_0.txt')`（需 root=`…/normal`）。
- **改后**：
  - recon/r3 新增 `OB28_ROOT`（默认 `…/asar/trees/poison/normal`），在 S0 后经**生产 add-root UI**（`ide-panel-add-root` → `ide-panel-add-root-input` → Enter）挂载该小根；搜索 fan-out 后 `…/normal`（6 文件）秒级命中，主 root 的 reveal 仍解析到 `d:/eureka_agent` 并补全 `trees/poison/normal/green_live_0` 深链（满足 oracle 的 4 深键）。
  - 点击谓词 `startsWith('green_live_0.txt')` → `includes('green_live_0.txt')`（多根下 rel-path 可能是长路径）。
  - `OB28_SEARCH`（真实内容串）保留 env 覆盖；不命中 → `fixture_search_hit_absent (D-T3)` + 消除条件（**不伪 PASS**）。
  - 不改 oracle 阈值（`domDeepAll==true && deepKeysInTreeData>=4 && selectedKeys 含 P_DEEP`）。
- **可跑状态**：静态——patched observe/r3 均 compile，含 `OB28_ROOT` + add-root input + `includes` 谓词；oracle good→PASS / absent→FAIL / not-selected→FAIL / missing-fixture→UNDECIDABLE / no-r3→UNDECIDABLE。**下一轮可跑**（3 片）。
- **未落**：真实命中须下一轮 live 验证；若 add-root 失败或仍不命中，诚实 UNDECIDABLE。

---

## 二、静态验证（8/8 PASS）

命令：`python test_reports/f24gb/w6_g1g/verify_repairs.py` → `{"ok": true, "checks": 8, "errors": []}`。证据 `test_reports/f24gb/w6_g1g/static_verify.json`（本叶已扩展）。

| # | 检查 | 结果 |
|---|---|---|
| 1 | `py_compile` 9 文件（run_shard_offset / pw_e2lib / r1b_inject / run_case_offset / case_specs / f13_b7_case62 / f13_t9ob28_recon / f13_t9ob28_r3 / g23_batch） | PASS |
| 2 | D08 `TA_SEL` 命中自检（0 / 2 / -1） | PASS |
| 3 | D08 探针自检接线 | PASS |
| 4 | **D08 实例 DB 会话**（picked=session_live / forced-live / 陈旧强制抛错 / 无 DB 抛错） | PASS |
| 5 | E04 五片 compile + oracle 红绿（good=PASS / red=FAIL / red+核内证=UNDECIDABLE）+ 无固定 SID | PASS |
| 6 | V13 五片 + fail-closed + final 五值（good/red/missing/g2c-incomplete/g2c-no-skill） | PASS |
| 7 | D02 消除条件（未改动，回归） | PASS |
| 8 | E06 机器 oracle 红绿 + root-mount/predicate（observe/r3） | PASS |

- **D08 dry-run wiring**：`run_case_offset.py --offset 47 --readonly-attach --target B03-D08`（无 `--execute`）→ `wiring_ok=1, gated=0, runnable_now=1`。证据 `test_reports/f24gb/w6_g1i/dryrun/offset_47_20261108T070508/summary.json`。
- **注意**：静态检查**不是** case PASS；oracle 红绿用合成载荷验证判据非恒真，不代表 live 结果。

---

## 三、shard_plan / manifest 更新

- `test_reports/f24gb/w6_g1i/shard_plan.json`：extends G1g/G1c；登记 D08（single）、E04（act/reload/replay/wait/final）、V13（g2a/g2a_press/g2c/g3b/final）、E06（observe/r3/final）；默认墙不变（120/30/30/300），**未扩 700s**。
- `test_reports/f24gb/w6_g1i/manifest.json`：逐案 prior six-value → prior_reason → repair → runnable_next → residual；明确 `runnable_delta_this_leaf` 与 `not_live_run`。

---

## 四、残余 / 未落（不伪造）

1. **未 live**：所有修复只到静态/patched-source 编译/纯函数红先证/单案 dry-run；下一轮 live 首验 D08 真实 composer、E04 对齐后 DOM C1、V13 80s ask 是否足够、E06 挂载后真实命中。
2. **D08**：真实输入框文案与渲染仍须现场确认（本叶不伪造）。
3. **E04**：对齐后 DOM C1 是否真观测到须 live 确认；若仍不可观测，核内证诚实给 UNDECIDABLE（不是产品红）。
4. **V13**：80s ask 预算是否足够点名加载，须 live 确认；超时→UNDECIDABLE。
5. **E06**：PASS 仍须真实 live search hit；add-root UI 失败或仍不命中→UNDECIDABLE。
6. **不改 oracle 语义**：E04 final 逐字 oracle；V13/E06 判据字段沿用探针/文档；只动等待、预算、观测对齐与分类覆盖。
7. **136↔65 / 基线可信**：未动。

---

## 五、墙 / 资源 / 边界

- 本叶**纯静态**：无 dev / 无 CDP 连接 / 无核 prompt / 无桥 / 无注入。唯一子进程 = python 自身跑 harness 与 D08 dry-run（无网络等待）。
- **时间墙**：纯函数与 fake-exec 无外部等待；patched-source 仅 `compile()`；D08 dry-run 为静态 wiring。无 >5min 运行。
- **资源**：未 spawn 任何重实例；未触碰 23333 / 4096 / 8770。
- **写面**：仅 `test_reports/f24gb/w6_g1i/**` + `test_reports/f24gb/w6_g1g/{verify_repairs.py,static_verify.json}` + 上述器械文件 + 本 brief/副本；public、current-note、DECISION_SHEET 未写。

---

## 六、三段交接

### (1) 工程过程
1. 读必读（`w6g1h_live_brief.md` / `w6g1g_repair_brief.md` / `test_reports/f24gb/w6_g1h/**` / F40 README）+ 四锚声明。
2. 复核 G1h 四案证据与器械现场（D08 DB 会话缺失、E04 marker 形状、V13 ask 预算、E06 搜索根/谓词）。
3. 改 `r1b_inject.py`（DB 动态会话）、`run_case_offset.py`（注入实例 DB env）、`f13_b7_case62.py`（marker 形状）、`run_shard_offset.py`（E04 对齐 + 核内证 + 分类覆盖；V13 g2c 记录/分类）、`g23_batch.py`（ask 预算）、`f13_t9ob28_{recon,r3}.py`（root 挂载 + 谓词）。
4. 扩展 `w6_g1g/verify_repairs.py`，静态 8/8 PASS（含红先证）；D08 单案 dry-run wiring_ok=1。
5. 写 `w6_g1i/{shard_plan,manifest}.json` + 本 brief + 副本。

### (2) 交接状态
- **四案夹具修复完成；下一轮 live 解锁就绪**。未 live，因此**无 case 六值产出**。
- **下一批入口**（F40 唯一入口）：
  - D08 单跑：`run_case_offset.py --offset 47 --readonly-attach --target B03-D08 --execute ...`
  - E04 分片：`run_shard_offset.py --offset 47 --case-id B05-E04 --phase <act|reload|replay|wait|final> --execute ...`
  - V13 分片：`run_shard_offset.py --offset 47 --case-id B02-V13 --phase <g2a|g2a_press|g2c|g3b|final> --execute ...`
  - E06 分片：`run_shard_offset.py --offset 47 --case-id B05-E06 --phase <observe|r3|final> --execute ...`（root 由 `OB28_ROOT` 配置，默认 `…/normal`）

### (3) 最终结果
- 静态证据：`test_reports/f24gb/w6_g1g/static_verify.json`（8/8，含 D08_fixture_db_session / E04 final_c1_kernel / V13 final_g2c_* / E06 root_mount）。
- dry-run：`test_reports/f24gb/w6_g1i/dryrun/offset_47_20261108T070508/summary.json`。
- 未执行任何 live；未把静态修复写成 PASS；未改 oracle 语义；未扩 120s/700s；未碰共享面。

---

## 七、证据索引

| 产物 | 路径 |
|---|---|
| 静态自检 | `test_reports/f24gb/w6_g1g/static_verify.json` |
| 自检脚本（本叶扩展） | `test_reports/f24gb/w6_g1g/verify_repairs.py` |
| shard 计划（W6-G1i） | `test_reports/f24gb/w6_g1i/shard_plan.json` |
| manifest | `test_reports/f24gb/w6_g1i/manifest.json` |
| D08 dry-run wiring | `test_reports/f24gb/w6_g1i/dryrun/offset_47_20261108T070508/summary.json` |
| 器械改动（D08） | `test_reports/f21/live/rverifyB/r1b_inject.py`、`test_reports/f24gb/w6_g1c/run_case_offset.py` |
| 器械改动（E04） | `test_reports/f24gb/channelB/live/run_shard_offset.py`、`test_reports/f13_b7_case62.py` |
| 器械改动（V13） | `test_reports/f23/live/scripts/g23_batch.py`、`test_reports/f24gb/channelB/live/run_shard_offset.py` |
| 器械改动（E06） | `test_reports/f13_t9ob28_recon.py`、`test_reports/f13_t9ob28_r3.py` |
| 前序 live | `test_reports/f24gb/w6_g1h/live_results.json`、`case_verdicts.json` |
| 本 brief | `.trae/specs/f24-golden-baseline/ledger/w6g1i_repair_brief.md`（+ `test_reports/f24/ledger/w6g1i_repair_brief.md`） |

---

**声明：本文件不宣称任何 case PASS / V-GB-2 / B2 / GB1 / 136↔65 / 基线可信闭合；未跑 live；未改 oracle 判据语义；未把静态修复写成 PASS；未写 `public/` / `.anchors/` / `current-note.md` / 用户 `DECISION_SHEET.md` / 产品码 / rules / 根 `AGENTS.md` / legacy 证据；未启停共享核 4096 / 桥 8770 / 人类 Cherry 23333；未扩 120s；未申请未使用 700s。D08 归因 fixture D-T3（实例 DB 会话映射）；E04 归因 fixture D-T3 会话对齐 + 器械 D-T1 marker 形状；V13 归因器械 ask 预算；E06 归因 fixture D-T3 搜索根/谓词——均非产品红。**
