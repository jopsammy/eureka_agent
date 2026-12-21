# F40 测试入口适配器 —— GN-004 独立审查（R1b）

> **触发类型**：R1 之后的修复复审（T2 关键检查点审查）。**完整独立重审**，非只审 R1 那一点。
> **审查者角色**：独立审查者（与 writer 叶 / group lead 隔离）。**未修改任何代码 / 四锚 / note / 变更文档**；本文件为唯一写入物（写面 `test_reports/f40_test_adapter/gn004/**` 已授权）。
> **判据正本**：本审查宪法（GN-004）+ spec §四（H1–H12）/ §五（CLI 与审批）/ §六（证据契约）/ §七（时间墙语义与 §7.3 S1–S11）/ §九（红线）/ §十（C1–C12）；组织侧 SP-01..SP-09 + PR-01/03/06。
> **审查基线**：R1 = 警示放行（无 HARD/SOFT_BLOCK；8 soft + O5 转 R1b）；本 R1b 复核 8 soft + O5 关闭，并做完整回归 / 范围复核。

---

## 1. 审查对象（六字段 1）

| 类别 | 路径（R1b 版） |
|---|---|
| 定形面 | `.trae/specs/f40-test-entry-adapter/spec.md`（338 行；含新增 §7.3 S1–S11、§5.5 批内修订留痕） |
| 结构面 | `.trae/specs/f40-test-entry-adapter/topology.md`（213 行；含新增 §八 假设清单 + 重开条件） |
| 执行面 | `.trae/specs/f40-test-entry-adapter/tasks.md`（91 行） |
| 证据面 | `.trae/specs/f40-test-entry-adapter/checklist.md`（173 行；含 §九 R1 soft 关闭映射、残差表） |
| 交接件 | `.trae/specs/f40-test-entry-adapter/note.md`（150 行；含 §四点五/四点六/四点七） |
| 变更记录 | `.trae/documents/20261107_模块0_测试入口适配器.md`（121 行） |
| 被测实现 | `test_reports/_harness/test_entry_adapter.py`、`test_reports/_harness/README.md` |
| R1b 自测证据 | `test_reports/f40_test_adapter/self_test/20261106T171712Z_30396/**` |
| O5 定向证据 | `test_reports/f40_test_adapter/self_test/_r1b_o5_check2/**` |
| 历史 run（未删） | `20261106T170337Z_8180` / `20261106T170439Z_28936` / `20261106T171617Z_11940` |
| 验收记录 | `test_reports/f40_test_adapter/group_lead_acceptance/{ACCEPTANCE.md, cli_help.txt, param_checks.txt}` |
| R1 记录 | `test_reports/f40_test_adapter/gn004/R1_review.md` |

---

## 2. 读取实体（六字段 2｜独立读取，逐条列名）

**四锚 + note + 变更文档**：上述 6 份**全部读原文**（非摘要）。

**代码（全文逐段读，1741 行 / 非空 1620 行）**：
- `test_reports/_harness/test_entry_adapter.py` 1–1296 + 1297–1741（两次 `read`）
- `test_reports/_harness/README.md` 1–207

**证据（逐份打开）**：
- `self_test/20261106T171712Z_30396/summary.json`、`time_wall.json`、`self_test.log`（3312 B）
- `S1_fast_pass` / `S2_timeout` / `S3_stall` / `S4_parallel(01/02/03)` / `S5_approval_reject` / `S6a` / `S6b` / `S6c` / `S10a_fail` / `S11_blocked_resource` 各 `evidence/**/result.json`（12 case 全量程序化聚合）
- `S11_blocked_resource/evidence/01_python.exe/{result,preflight,cmd}.json`
- `S10a_fail/evidence/01_python.exe/result.json`
- `_r1b_o5_check2/{summary.json, 01_python/{result,cmd,preflight}.json}`
- `group_lead_acceptance/{ACCEPTANCE.md, cli_help.txt, param_checks.txt}`
- R1 记录 `gn004/R1_review.md`（410 行）

**实体计算 / 复算（我自己跑的，非采信声明）**：
- `Get-FileHash -Algorithm SHA256`：adapter = `323F0A3B222DFB2B38485BAD696BBA8C0B9A3B9081B354D221B646CCE6CAF11A`（与声明一致）；README = `AD9D21E5A353DFCE4245391A2FBFB830953047B70434EE1D13A13029921E9A07`（一致）
- 行数：adapter **1741 / 非空 1620**；README **147 / 非空 114**（与 ACCEPTANCE/spec 声明**一致**，R1 的"README 203"已作废）
- `python test_entry_adapter.py --help` 实跑：`HELP_RC=0`，逐项列出 H2 **20** 个选项（19 参数 + `--allow-window`；H2 19 项全覆盖）
- 源码定向计数（纯文本）：`stdout=PIPE`=0 / `stderr=PIPE`=0 / 裸 `PIPE`=0 / `subprocess.run(`=0 / `shell=True`=0 / `taskkill`=4（仅 L354 调用 + L358/359 方法标签）/ `classify_exit(`=5（定义 L250 + main L1062 + S10b L1626/1627/1628）
- 12 case `result.json` 程序化聚合：`cases=12, nonEmptyOrphans=0`；状态 = `PASS×6 / BLOCKED×3 / FAIL×1 / TIMEOUT×1 / STALL×1`
- 历史 run 存在性：`8180 / 28936 / 11940 / 30396` 均存在；`_r1b_o5_check / _r1b_o5_check2` 存在
- 写面 mtime 扫描（F40 窗口 2026-11-06T16:50Z–17:20Z）：`public/ opencode/ .eureka/rules modules/ .trae/rules` **均无写入**；授权面（`.trae/specs/f40…`、`test_reports/_harness`、`test_reports/f40_test_adapter`、变更文档）有 R1b 写入
- **器械自检（防恒真/恒假）**：①内容扫描正向对照 `.eureka/skills` 检索 `kongming` = **11 命中**（证明 Select-String 有效，故"F40 引用 0"非空工具）；②mtime 扫描首轮用 `-Include` 误得 0 结果，经改用 `Get-ChildItem -Recurse -File` 校正后发现 `.eureka/skills` 三文件确在窗口内 → 记录并采用校正后结果（器械缺陷已被识别并纠正，未使用首轮假 0）

**未读（明示）**：f39/f24 产品代码、cherry、opencode 源码——本审查对象不涉及，且属禁写面。

---

## 3. 核心证据（六字段 3｜每项标注条件编号）

### 3.1 R1 的 8 项 soft + O5 + O8 + O13 逐项独立核实

| soft/观察 | R1 发现 | R1b 独立核实 | 判定 | 实体证据 |
|---|---|---|---|---|
| **G-S1** | 四锚/note 状态互相矛盾且滞后 | 状态段三向已一致：`topology §七`（W0/W1/W2/W2b 已完成；W2c 已完成待 R1b；W3–W5 未开始）↔ `tasks §二`（T0/T1/T2/T3 已完成；T4–T6 未开始）↔ `note §一(2)`（当前 W2c/进行中；未闭合 R1b·W3·W4·W5；当前不可判定 C10·O8）↔ `checklist §六`（自测 已完成待 R1b；R1 soft 已关闭待 R1b；O5 已修复待 R1b） | **已关闭**（附 §八 B6 轻微滞后，见 N-1） | topology.md:161-174；tasks.md:28-36；note.md:21-27；checklist.md:111-125 【HC-3/SC-3】 |
| **G-S2** | C1 声明的 `cli_help.txt`/参数用例不存在 | 两文件真实存在且可复算：`cli_help.txt` 列全 20 选项 + `HELP_EXIT=0`；`param_checks.txt` 三例（arg_before_script / case_id_count_mismatch / missing_script）**均 rc=2**；我独立复跑 `--help` = rc0 | **已关闭** | `group_lead_acceptance/cli_help.txt`（62 行）、`param_checks.txt`（26 行）【HC-1/EC-3】 |
| **G-S3** | 六值只演练 4 值（无 FAIL/UNDECIDABLE） | S10a：`sys.exit(7)` → `FAIL`/`exit_code=7`/适配器 rc=1/`wall_violation=false`/reason 非空（result.json 实证）；S10b：`classify_exit` 纯函数 内部 trigger→3、内部 reason→3、非内部→1、`schema_problems=[]`；`main()` **L1062 真实调用** `classify_exit(results, approval_ok)` | **已关闭** | S10a `result.json:11-14`；summary S10a/S10b detail；adapter L250/1062/1582-1646 【HC-1/EC-3】 |
| **G-S4** | spec §5.5 改写无版本/旧表述留痕 | §5.5 已加「批内修订留痕」：**旧表述引文**（「1｜…；3｜内部错误…」）+ 修订理由 + 依据（GN-004 R1 观察 S4）+ 待 R1b 复核标记 | **已关闭**（本 R1b 确认修订正确，见 §3.3） | spec.md:156 【HC-3/SC-3】 |
| **G-S5** | H11 指向不存在的 §六.2 S1–S9 | spec 新增 **§7.3 自测场景（S1–S11）**（S1..S11 逐条冻结定义）；H11 改指 **§7.3 的 S1–S11** | **已关闭** | spec.md:249-267；H11 spec.md:90 【HC-1/SC-2】 |
| **G-S6** | 资源门无 `BLOCKED(resource)` 端到端 | S11：`--avail-floor-mb 100000000` → preflight `blocked=true reason=resource_avail_low`；`result.status=BLOCKED`、`wall_violation=false`、`wall_trigger=preflight`、`blocked_reason=resource_avail_low`、`wall_actual=0.0`；`cmd.json.pid=null`（未 spawn）；stdout 空；适配器 rc=2 | **已关闭** | S11 `result.json:11-18,32-40`；`preflight.json:4-5`；`cmd.json:12`；summary S11 【EC-3/HC-1】 |
| **G-S7** | ACCEPTANCE 行数不实 / 初版 artifact 被清理 | 行数更正为 **1741/1620 + 147/114**（我复核一致）；记录初版 run `20261106T170120Z_22924` 被 writer 清理 + "no further evidence deletion"；R1b 未删任何证据 | **已关闭** | ACCEPTANCE.md:12-15,33,41；实测哈希/行数 【HC-3/EC-3】 |
| **G-S8** | 缺假设清单（已验证 vs 推断）+ 重开条件 | topology **§八** 新增：A1–A8 已验证（含证据）+ B1–B6 推断/未验证 + **8 条重开条件**；标注"推断项不得当绿" | **已关闭**（附 B6 滞后，见 N-1） | topology.md:178-213 【HC-1/SC-3】 |
| **O5** | whole 墙耗尽后仍排队 spawn | `_spawn` 前 whole-deadline 检查存在（L446-453）→ `TIMEOUT/whole_deadline_exceeded_before_spawn`、`wall_violation=true`、`wall_actual=0.0`；定向证据 `_r1b_o5_check2`：preflight 通过（blocked=false）后 whole=0 → **未 spawn**（`cmd.json.pid=null`、stdout/stderr 0 B、orphans 空）、适配器 exit 1 | **已关闭** | adapter L446-453；`_r1b_o5_check2/01_python/{result.json:10-16, cmd.json:12, preflight.json}`；summary 【EC-3】 |
| **O8** | `.eureka/skills/**` mtime 落 F40 窗口 | 如实登记：内容 **0 处 F40 引用**（我独立复核 0）；F40 写面**不含** `.eureka/**`；状态 `当前不可判定`，转 R2/主线程；三文件 mtime **2026-11-06T17:04:16–17Z** 确在窗口内 | **已如实登记**（当前不可判定，符合要求） | checklist.md:123；note.md:27,57；ACCEPTANCE.md:94；topology.md:208；实测 mtime + 内容 0 【EC-3/EC-6】 |
| **O13** | 清理耗时计入 `wall_actual` | 接受并文档化：README §6.7 明确 `wall_actual` 含 kill/reap 开销、清理受 `step_timeout_s` 约束；ACCEPTANCE residual #8 | **已文档化** | README.md:193；ACCEPTANCE.md:108 【HC-3/EC-6】 |

> 合计：**8/8 soft 已关闭；O5 已关闭；O8 已如实登记（当前不可判定）；O13 已文档化。**

### 3.2 回归检查（修复不得引入新问题）

| 回归项 | 结论 | 证据 |
|---|---|---|
| `classify_exit` 抽取后 `main()` 退出码与 spec §5.5 完全一致（0/1/2/3） | **成立** | 优先级实现（L250-270）：审批/res preflight→2 > 内部→3 > 其他非 PASS→1 > 全 PASS→0；实跑证据：S1/S4/S6a/S6b rc=0；S2/S3 rc=1；S5/S6c/S11 rc=2；S10b 内部→3；S10a FAIL→rc1 【HC-1/SC-2】 |
| S10a/S10b/S11 是否改变 S1–S9 行为 | **未改变** | S1–S9 全部仍 pass（14/14）；新增三场景追加在 S9 之后、`finally` 之前；S1–S9 代码块与 R1 版一致 【HC-1】 |
| 自测 <60s / all_passed / expected_ids 覆盖 S1–S11 / orphans 全空 | **成立** | `summary`: `wall_actual_total=8.934<60`、`all_passed=true`、`expected_ids`=S1..S11(14)、`counts{passed:14,failed:0}`；12 case `orphans=[]` 【HC-1/EC-3】 |
| pre-spawn whole 检查只阻断"已耗尽"路径、不误伤正常 | **成立** | L446 `if time.monotonic() >= run_start + whole_timeout` 仅在已耗尽时触发；R1b 正常场景（whole=20/300）全部正常 spawn，无伪 whole-TIMEOUT 【SC-2】 |
| 仍保证 case/whole/stall/资源墙 | **成立** | watchdog 判定链 L605-623（资源→case→whole→stall→自然退出）未改；S2/S3 仍触发 TIMEOUT/STALL 【HC-2】 |
| 证据只追加未删除 | **成立** | 8180/28936/11940/30396 + `_r1b_o5_check{,2}` 全在；R1b 未删任何目录（初版 22924 为上一轮已登记删除） 【EC-1】 |
| 写面合规（无禁写面写入） | **成立（附 O8 归因）** | 窗口内 `public/opencode/.eureka/rules/modules/.trae/rules` 零写入；`.eureka/skills` 三文件 17:04Z 修改（O8，内容 0 F40 引用） 【EC-2/EC-6】 |

### 3.3 §5.5 批内修订复核（确认"待 R1b 复核"项）

- 修订：`UNDECIDABLE(内部) → exit 3`；`BLOCKED(preflight) → exit 2`；`BLOCKED(runtime resource) → exit 1`；其余非 PASS → 1；全 PASS → 0。
- 实现 `classify_exit` L250-270、`main` L1062、README §3.5 L111-120 **三处一致**；实跑 S5/S6c/S11=2、S10b=3、S10a/S2/S3=1、S1/S4/S6a/S6b=0 全部吻合。
- **判定：修订有效、无歧义、与实现对齐。R1b 复核通过。**

### 3.4 完整范围复核（不只看新增项）

- **H1–H12**：全部仍成立（H1 文件/哈希/行数；H2 20 选项实跑；H3 Popen+watchdog+monotonic、`subprocess.run`0；H4 无 PIPE；H5 progress+stall；H6 仅 `/PID` taskkill；H7 finally 清理+orphans；H8 result/summary 字段；H9 资源门+ctypes 兜底；H10 并行+cap；H11 自测覆盖 S1–S11 <60s；H12 README 六项）。【HC-1/EC-3】
- **spec §九 红线 8 条**：**0 命中**（无 PIPE；无 `subprocess.run(timeout=)` 唯一墙；仅 `/PID` 杀；缺审批不 spawn；六值不塌空；未改现有脚本/未写禁写面；无假 PASS；无闭合宣称）。【SC-3】
- **A/B/RT 覆盖（spec §八）**：三行齐备；B 通道明确"不替代 MDLT 前置门/器械自检/红先证/四值"；checklist §二明确"本批不跑 MDLT 实机"。**无过度宣称**。【HC-1】
- **CLI/证据契约 / 代码级墙 / 审批门 / 资源门 / 并行 / 六值语义 / README 六项 / 无越级闭合**：逐项复核均成立（minor：README §2/`--help` 仍写"S1–S9"，见 N-2）。
- **组织侧 SP-01..SP-09 / PR-01/03/06**：状态段一致性已修复（SP-03/SP-04 的 soft 由 G-S1 关闭）；假设清单已补（SP-06/PR-06 关闭）；C↔节点映射可由 tasks+checklist 推出（SP-01 余项为可接受余项）。【HC-3/SC-2】

### 3.5 闭合判据 C1–C12（逐项）

| # | 判据 | 结论 | 依据 / 缺口 |
|---|---|---|---|
| **C1** | CLI 契约完整 | **成立** | `--help` 20 选项实跑 rc0 + `cli_help.txt` + `param_checks.txt`（3× rc2）【G-S2 关闭】 |
| **C2** | 代码级墙成立 | **成立** | Popen L535 + watchdog L592-628 + monotonic；S2 TIMEOUT / S3 STALL |
| **C3** | 无 PIPE | **成立** | 定向计数 stdout=PIPE 0 / stderr=PIPE 0 / 裸 PIPE 0 |
| **C4** | 资源门成立 | **成立** | S8 合成 + **S11 端到端 `BLOCKED(resource)`**；preflight/runtime 调用点 L516-524 / L605-608 |
| **C5** | 并行 / 多发成立 | **成立** | S4 3×PASS + 3 独立目录 + `requested=effective=3/degraded=false` |
| **C6** | 审批门成立 | **成立** | S5/S6a/S6b/S6c + `time_wall.approval` 留痕 |
| **C7** | 清理无 orphan | **成立** | 12 case `orphans=[]`；S7 `token_hits=[]`；S5 marker 未生成 |
| **C8** | 六值 + 墙字段完整 | **成立（附口径）** | S9 `problem_count=0` + S10a FAIL e2e + S10b UNDECIDABLE 纯函数（schema `[]`）；**UNDECIDABLE 无独立 result.json e2e**，仅合成样本——符合 spec §7.3 S10"不制造真实内部故障"口径 |
| **C9** | README 完整 | **成立** | 六项齐（§1 纪律 / §2 CLI / §3 证据 / §4 迁移 / §5 失效 / §6 残余）；minor：§2 仍写"S1–S9"（N-2） |
| **C10** | 真实试用 | **当前不可判定（待 W3）** | `trial/` 仍未执行；本 R1b 不越权提前判定 |
| **C11** | GN-004 无 HARD/SOFT_BLOCK | **成立（就 R1+R1b 而言）** | R1 警示放行；本 R1b 无 HARD/SOFT_BLOCK；终审 R2 待 W3 |
| **C12** | 写面合规 | **成立（附 O8 归因）** | 窗口内禁写面零写入；`.eureka/skills` 三文件 O8 当前不可判定（内容 0 F40 引用） |

### 3.6 器械自检与红先证（本次审查自身可证伪）

- **内容扫描非恒真**：`.eureka/skills` 检索 `kongming`=11 命中（正控），故"F40 引用 0"为有效测量。
- **mtime 扫描纠错**：首轮 `-Include` 误得 0，改用 `Get-ChildItem -Recurse -File` 后正确发现 17:04Z 三文件 → 器械缺陷被发现并纠正，未把假 0 当结论。
- **实体复算**：哈希/行数/12-case 聚合均由我实跑，与声明逐项一致 → 声明非空口。

---

## 4. 结论等级（六字段 4）

# 结论：**警示放行（CAUTION-PASS）**

| 项 | 内容 |
|---|---|
| **HARD_BLOCK** | **无** |
| **SOFT_BLOCK** | **无**（未命中 SB-A 方向显著偏离 / SB-B 假闭合证据 / SB-C 批量模板化） |
| 红线（spec §九 8 条） | **0 命中** |
| R1 soft（8 项） | **8/8 已关闭** |
| R1 O5 | **已关闭** |
| O8 / O13 | O8 已如实登记（当前不可判定）；O13 已文档化 |
| 新观察 | N-1 ~ N-4（均为低优先，不阻断） |
| 既有观察（R1 已登记，R1b 未要求关闭、仍未处理） | O1/O2/O3/O4/O6/O9/O11/O12 |

**分级理由**：R1 的 8 项 soft 与 O5 均以实体证据独立复核为**已关闭**；完整回归（退出码一致性、S1–S9 未回归、<60s、无 orphan、证据未删、写面合规）全部成立；H1–H12 / 红线 / C1–C9·C11·C12 成立，C10 仍 `当前不可判定（待 W3）`。HARD 门槛（红线命中 / 判据无证据 / 假闭合 / 三向漏映射 / 假点 / 伪并行 / 减路回避 / 三值降二值）均未触发。仅余少量**文档滞后型观察**（N-1/N-2）与既有低优先观察，不改变"适配器技术实现与 R1 修复成立"的判定。**本支线整体仍未闭合**。

---

## 5. 新发现（R1b 引入或残留）

| # | 级别 | 位置 | 描述 | 修复建议 |
|---|---|---|---|---|
| **N-1** | 低（文档滞后） | `topology.md:202`（§八 B6） | B6 仍写"`BLOCKED(resource)` 端到端成立 — **待 S11**"；而 S11 已实现并通过（G-S6 已关闭），应移入"已验证"或标注"已由 S11 关闭" | 更新 B6 为已验证（证据 S11），避免假设清单与实物再度脱节 |
| **N-2** | 低（文档滞后） | `test_entry_adapter.py:898`（`--self-test` help）、`README.md:50` | 帮助串与 README 参数表仍写"运行内置 **S1–S9** 自测"，实际覆盖 **S1–S11** | 改为 S1–S11，与 §7.3 / README §7 一致 |
| **N-3** | 信息 | `self_test/` | 存在两个 R1b 14 场景全通过 run：`20261106T171617Z_11940`（8.712s）与 `20261106T171712Z_30396`（8.934s）；checklist/note 仅引 30396 | 无害；建议 checklist §八注明两 run 关系（traceability），非缺陷 |
| **N-4** | 低（残留覆盖） | adapter L605-608（runtime 资源 kill 路径） | R1 S6 曾建议"再补一例**运行时**资源 `BLOCKED(resource_rss_high)`（wall_violation=true、exit 1）"；R1b 仅补了 **preflight** 资源 e2e（S11）。运行时资源 kill→BLOCKED 路径仍仅代码可读、无 e2e | W3 或后续补一例 `--rss-limit-mb` 极小值触发 runtime `BLOCKED(resource_rss_high)`，断言 `wall_violation=true`、exit 1 |

> **既有低优先观察（承接 R1，未处理，仍成立）**：O1（审批短路 preflight 把"未评估"写成 `false`/`null`，三值塌二值）；O2（STALL `wall_limit` 记 case 墙 8.0 而非 stall 1.0，见 S3 result）；O3（TIMEOUT/STALL `exit_code=1` 与自然 FAIL 同形，见 S2/S3 result）；O4（root 已退出但后代滞留只上报不清理）；O6（`avail=None` 资源门 fail-open）；O9（`--max-concurrency` 覆盖优先级未写入冻结 spec §5.1）；O11（`finalize_error` 兜底不落 result.json）；O12（try/except(BaseException) 替代字面 finally）。均不阻断 R1b，建议 R2/W3 前择机收口或显式登记为接受残余。

---

## 6. 未独立验证项（六字段 5｜仅基于声明的判断）

| 项 | 原因 | 当前状态 |
|---|---|---|
| **C10 真实 trial**（`python -c print('ok')` + `check_independent_set.py --check-order`） | W3 未执行，`trial/` 不存在 | `当前不可判定（待 W3）` |
| **运行时资源** `BLOCKED(resource_rss_high)` 端到端 | 未构造（N-4） | 未验证（代码可读；S11 仅覆盖 preflight 资源） |
| UNDECIDABLE 的**真实** result.json e2e | 仅 S10b 纯函数合成样本（spec §7.3 S10 口径允许） | 未制造真实内部故障；字段完整性由合成样本验证 |
| detached / 跨用户孙进程逃逸 | 需构造 DETACHED_PROCESS；不在 R1b 范围 | 未验证（README §6.1 已声明已知残余） |
| 无 `psutil` 降级路径（S7 不可用、资源仅 ctypes） | 本机 psutil 在位 | 未验证（README:176 "不得当绿"） |
| 非 Windows 移植 | 明确 Windows-only | 不适用 |
| `.eureka/skills/**` 17:04Z 写入归属 | 无 git 历史（V=0）、内容 0 F40 引用 | `当前不可判定`（O8，转 R2/主线程） |
| 真实 MDLT / 红队剧本经适配器运行 | 本批显式不做 | 不适用（已声明不替代） |

---

## 7. 后续动作（六字段 6）

**R1b 放行条件（已满足）**：无 HARD、无 SOFT_BLOCK、R1 8 soft + O5 均已关闭 → **可进入 W3 trial**。

**W3 前建议处理（非阻断）**：
1. N-1：topology §八 B6 更新为"已验证（S11）"。
2. N-2：`--help` help 串与 README §2 改 S1–S9 → S1–S11。
3. （可选）N-4：补运行时资源 `BLOCKED(resource_rss_high)` e2e。

**W3 执行要求（trial 叶）**：
- 只写 `test_reports/f40_test_adapter/trial/**`；不改 adapter、不改现有脚本、不接 dev/核/桥/Cherry。
- 每 case 断言：`status=PASS`、`exit_code=0`、`orphans=[]`、`wall_violation=false`、证据九件齐；`resolved_kind` 覆盖 `python`（`.py`）与 `exe`。
- 单次 ≤300s、无进展 30s 停、失败即停并保留 partial。

**R2（终审）必须验证的点**：
1. **C10 证据实体**（`trial/**` 两例 PASS、`orphans=[]`、`wall_violation=false`）。
2. **O8 归因结论**（`.eureka/skills/**` 17:04Z 写入归属，须 R2/主线程给出结论或显式接受残余，不得沉默）。
3. **N-1/N-2 是否收口**（文档滞后）；**N-4** 运行时资源 e2e 是否补上或显式登记为接受残余。
4. **既有观察 O1/O2/O3/O4/O6/O9/O11/O12** 逐条：收口或显式登记接受。
5. **C11 重新判**（纳入 trial 证据）；**C12 重新扫写面**。
6. 确认 trial 证据写明"适配器不替代 oracle"口径。

**不得**：以本 R1b 放行宣称整体闭合；不得据此写 `AGENTS.md` / `current-note.md`；不得把"警示放行"表述为"通过"；本支线整体仍**未闭合**。

---

## 附：本审查复算命令（供后续审查者复现同结论）

```powershell
# 1) 哈希与行数
Get-FileHash test_reports/_harness/test_entry_adapter.py -Algorithm SHA256   # 323F0A3B...CCE6CAF11A
Get-FileHash test_reports/_harness/README.md -Algorithm SHA256              # AD9D21E5...029921E9A07
python -c "t=open(r'test_reports\_harness\test_entry_adapter.py',encoding='utf-8').read().splitlines(); print(len(t), sum(1 for l in t if l.strip()))"   # 1741 1620

# 2) CLI 契约（应 rc=0 且含 19 H2 参数）
python test_reports/_harness/test_entry_adapter.py --help

# 3) 红线文本计数（应 PIPE/subprocess.run/shell=True = 0；taskkill 仅 /PID）
python -c "s=open(r'test_reports\_harness\test_entry_adapter.py',encoding='utf-8').read(); [print(p,s.count(p)) for p in ['stdout=PIPE','stderr=PIPE','subprocess.run(','shell=True','taskkill']]"

# 4) 12 case 聚合（应 cases=12, nonEmptyOrphans=0）
#    逐 result.json 读 status/wall_violation/orphans

# 5) O5 定向（应 TIMEOUT / whole_deadline_exceeded_before_spawn / wall_actual 0.0 / pid null）
#    见 self_test/_r1b_o5_check2/01_python/{result,cmd,preflight}.json

# 6) 历史 run 存在性（应 8180/28936/11940/30396 全在）
```

---

> **本文件只追加事实与判定，不修改被审对象。** R1b 结论：**警示放行（无 HARD / 无 SOFT_BLOCK）**；R1 8 soft + O5 **已关闭**；O8 当前不可判定（已如实登记）；C10 **当前不可判定，待 W3**；整体**不闭合**。
