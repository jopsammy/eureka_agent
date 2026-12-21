# F40 测试入口适配器 —— note（跨断面交接）

> **定位**：与四锚同族同目录；**note 不是第五锚**。承接过程 / 状态 / 结果三段交接。
> **写权**：group lead（本会话）维护；叶只读。`current-note.md` 由主线程写，本支线只读、不改。
> **状态**：未闭合。

---

## 一、三段交接

### (1) 工程过程

1. **2026-11-07**：读取工程现状（无 f40 目录 / 无 `_harness` / 无 f40 报告）；确认 Python 3.13.5 + psutil 7.2.2；确认 V=0（git 无 commit）。
2. **2026-11-07**：加载 `G0-meta-discipline-ritual`（角色 = 中层）+ `s0401-safe-file-writing`（写前闸门 = 工程交接锚点 → `ALLOWED`）。
3. **2026-11-07**：建立 `.trae/specs/f40-test-entry-adapter/`、`test_reports/_harness/`、`test_reports/f40_test_adapter/` 目录。
4. **2026-11-07**：冻结四锚（`spec.md` / `topology.md` / `tasks.md` / `checklist.md`）+ 本 note + 变更文档。
5. **2026-11-07**：拉起 writer 叶（task_id `ses_e4e38dbd2ffegchHeHSxNJjG5n`）实现 adapter + README + self-test；group lead 验收发现 FIX-1~5，同 task_id 修复并复验（self-test 7.312s）。
6. **2026-11-07**：拉起 GN-004 R1（task_id `ses_e4e2d66e5ffeKFWstXFgHq0mkh`）= **警示放行**（无 HARD/SOFT_BLOCK）；8 soft findings + O5 转 R1b。
7. **2026-11-07**：GN-004 R1b = 警示放行（8 soft + O5 全关闭）；writer R1c 补 S12 + N-1~N-4；W3 trial T1/T2/T3 全 PASS；GN-004 R2 = 警示放行（C1–C12 成立；「可进入主线程 AGENTS 强化」）。
8. **待续**：主线程 `AGENTS.md` 强化（需授权）+ 人类签收；本支线**未全局闭合**。

### (2) 交接状态

- **当前节点**：W5（汇报）——R2 终审已完成。
- **三值状态**：**进行中**（非已闭合、非当前不可判定）。
- **已闭合**：T0 契约冻结；W1 writer 交付 + group lead 验收；W2 GN-004 R1 = 警示放行；R1b = 警示放行；W3 trial = 3 runs / 4 cases 全 PASS；W4 R2 = 警示放行（C1–C12 成立）。
- **未闭合**：主线程 `AGENTS.md` 强化（待授权）、人类签收、现有脚本迁移/CI 拦截/非 Windows 移植（后续批次）。
- **当前不可判定**：`.eureka/skills/**` mtime 归因（O8，R2 判非 F40 外部写入，具体写者当前不可判定）。

### (3) 最终结果

- **F40 支线未全局闭合**（本报告不写「已闭合」）。R1/R1b/R2 均无 HARD/SOFT_BLOCK；自测 15 场景全 pass；trial 4 case 全 PASS。**可进入主线程 AGENTS 强化**。

---

## 二、五字段

### 2.1 做到哪了

- T0：四锚 + note + 变更文档落盘；s0401 判定 `ALLOWED`。
- T1：writer 交付 adapter/README/self-test；group lead bootstrap 验收通过（7.312s）。
- T2：GN-004 R1 = 警示放行（无 HARD/SOFT_BLOCK）；R1b = 警示放行（8 soft + O5 全关闭）。
- T3：FIX-1~5 + R1 soft + O5 + N-1~N-4 收口；self-test 9.567s / 15 场景。
- T4：trial 3 runs / 4 cases 全 PASS（T1 exe / T2 .py / T3 并行 2）。
- T5：GN-004 R2 = 警示放行（无 HARD/SOFT_BLOCK；C1–C12 成立；「可进入主线程 AGENTS 强化」）。
- 当前：W5 汇报；主线程 AGENTS 强化待授权。

### 2.2 为什么

- 需求要求「所有测试的唯一入口 + 代码级时间墙」；先把组级契约冻结，再让叶实现，避免边写边改契约。
- 串行而非并行：单一 core artifact + 审查/试用消费同一版本；并行 trial 会在待修版本上产出无效证据。
- 不为并行而并行；资源门与每次墙均由 adapter 执行，但本批不接 dev/核/桥/Cherry。

### 2.3 未闭合项

- 主线程 `AGENTS.md` 强化（本批未写，待 GN-004 后授权）。
- 人类签收 / 全局闭合裁决。
- 现有脚本迁移、CI 强制拦截、非 Windows 移植（后续批次，本批不做）。
- detached 孙进程逃逸、O4 自然退出后代清理、O6 资源读数未知 fail-open（R2 接受为残余，建议后续收口）。
- `.eureka/skills/**` mtime 归因（O8：R2 判非 F40；具体写者当前不可判定）。
- R2-N1（cli_help 旧版）已重生成；R2-N2（变更文档）已回填。

### 2.4 接续入口

- 读取四锚原文（`spec.md` / `topology.md` / `tasks.md` / `checklist.md`）+ 本 note；当前节点 = W5（汇报）。
- trial 证据 = `test_reports/f40_test_adapter/trial/{T1_python_ok,T2_existing_script,T3_parallel}/**`。
- GN-004 R1/R1b/R2 记录 = `test_reports/f40_test_adapter/gn004/{R1_review,R1b_review,R2_review}.md`。
- 台账在 `tasks.md §三`；下一步 = 主线程 `AGENTS.md` 强化（需授权）+ 人类签收。

### 2.5 四锚读取

- **四锚已读（创建者，2026-11-07）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（本目录，均为本会话写入并复核）。
- 后续跨断面接续者必须**逐份读原文**；只看到摘要 → 写「四锚未读，当前不得执行」。

---

## 三、关键决策与理由

| # | 决策 | 理由 |
|---|---|---|
| D1 | 适配器是入口与墙执行者，**不是 oracle** | A/B/RT 判据仍在各自脚本；避免适配器越权改判据 |
| D2 | stdout/stderr 重定向文件，不用 PIPE | 防管道死锁；文件增长 = heartbeat |
| D3 | `Popen` + watchdog 线程 + `time.monotonic` 为第一层墙 | 满足 AGENTS §4.13 v46「代码级时间墙」 |
| D4 | 只按自记录 PID 树 `taskkill /PID <pid> /T /F` | 不误杀 dev/核/桥/人类 Cherry |
| D5 | 审批门 `>120s` / `>300s` 分级 | 与用户硬需求一致；缺省拒绝 |
| D6 | 六值状态 + 必填墙字段 | 超时不写成空/False，保持三值/四值语义 |
| D7 | 多 case 通过 `--script` 重复 + `--script-arg` 绑定最近脚本 | 简单、可预测；避免 JSON 配置面扩散 |
| D8 | 本批不改现有脚本、不做 CI 拦截 | 用户明确「先做兼容入口；后续迁移另批」 |
| D9 | 自测用缩小参数（case=2s / stall=1s），总 <60s | 用户硬要求；避免自测本身成为长跑 |
| D10 | trial 用只读脚本 `check_independent_set.py --check-order` | 不写授权写面外；不改现有脚本；秒级完成 |

---

## 四、task_id 台账（拉起方捕获，逐字登记）

| 节点 | subagent_type | task_id | 状态 |
|---|---|---|---|
| T1-W1-writer | `general` | `ses_e4e38dbd2ffegchHeHSxNJjG5n` | 已完成（group lead 验收通过） |
| T2-W2-gn004 | `GN-004` | `ses_e4e2d66e5ffeKFWstXFgHq0mkh` | 已完成（R1 警示放行；无 HARD/SOFT_BLOCK） |
| T3-W1b-writer | `general` | `ses_e4e38dbd2ffegchHeHSxNJjG5n`（同会话续接，retry_count=1，group lead FIX-1~5） | 已完成 |
| T3b-W1c-writer | `general` | `ses_e4e38dbd2ffegchHeHSxNJjG5n`（同会话续接，retry_count=2，R1 soft + O5） | 已完成（S10a/S10b/S11 + O5；self-test 8.934s） |
| T3c-W2c-gn004 | `GN-004` | `ses_e4e21ca2bffePuwLh9puOtSxrG` | 已完成（R1b 警示放行；8 soft + O5 全关闭） |
| T3d-W1d-writer | `general` | `ses_e4e38dbd2ffegchHeHSxNJjG5n`（同会话续接，retry_count=3，N-4 S12 + N-2 文案） | 已完成（S12；self-test 9.567s / 15 场景） |
| T3-W2b-gn004 | `GN-004` | （条件触发；R1/R1b 若报 HARD/SOFT_BLOCK） | 未开始 |
| T4-W3-trial | `general` | `ses_e4e1c01d4ffewPa7Jd4qZ4a47g` | 已完成（3 runs / 4 cases 全 PASS） |
| T5-W4-gn004 | `GN-004` | `ses_e4e1a9f3effeFVNa8Nd6xtjbs0` | 已完成（R2 警示放行；C1–C12 成立） |

> 回填纪律：首次看到 `task` 工具返回的 `task_id` → 立即逐字回填本表 + `tasks.md §三`；不得先总结后补写。

---

## 四点五、2026-11-07 增量（writer 交付 + FIX 轮）

- **writer 交付（T1）**：`test_reports/_harness/test_entry_adapter.py`（总 1565 / 非空 1452 行，SHA256 `A57690AE…280BD56`）+ `README.md`（总 147 / 非空 114 行）；writer 首轮自测 6.893s / 11 场景全 pass（该 artifact 已在修复轮被 writer 清理；现存 writer 修复轮 run = `20261106T170337Z_8180`，7.15s）；无 PIPE、无 `subprocess.run(`、taskkill 仅 `/PID`、orphans 全空。
- **group lead 验收发现 4 类契约偏差**（FIX-1~5）：① case 墙包含 preflight（spec 要求排除）；② H10「资源不足降并发/串行」未实现；③ `_wait_done` 安全网可能超过 whole 墙；④ 退出码口径与 spec 需对齐；⑤ 自测缺并发 cap 断言。
- **修复（T3，同 task_id `ses_e4e38dbd2ffegchHeHSxNJjG5n`，retry_count=1）**：计时起点移到 spawn；新增 `EST_CASE_MB=2048` + `cap_concurrency` + summary 降级字段；`_wait_done` 限 whole 剩余 + ≤5s；spec §5.5 由 group lead 改为「内部 UNDECIDABLE → exit 3，其余非 PASS → 1」、README 同步；S8/S4/S5 补强。
- **复验**：py_compile exit 0；self-test 7.312s / 11 场景全 pass；`summary all_passed=true`；10 个 case `orphans=[]`；证据 `test_reports/f40_test_adapter/self_test/20261106T170439Z_28936/`。
- **group lead 验收记录**：`test_reports/f40_test_adapter/group_lead_acceptance/ACCEPTANCE.md`。
- **状态**：T0/T1/T3 已完成；T2 GN-004 R1 = 警示放行；T3b（R1 soft + O5）待拉起。**未闭合**。

---

## 四点六、2026-11-07 GN-004 R1（task_id `ses_e4e2d66e5ffeKFWstXFgHq0mkh`）

- **结论**：**警示放行（CAUTION-PASS）**；**HARD_BLOCK = 无；SOFT_BLOCK = 无**；spec §九 8 条红线 0 命中；C1–C9 成立（C10 = 当前不可判定，待 W3）。
- **审查记录**：`test_reports/f40_test_adapter/gn004/R1_review.md`（410 行）。
- **8 项 soft（R1b 前关闭）**：G-S1 四锚/note 状态矛盾；G-S2 `cli_help.txt`/参数用例缺失；G-S3 六值只演练 4 值；G-S4 spec §5.5 改写无留痕；G-S5 H11 指向不存在的 §六.2；G-S6 无 `BLOCKED(resource)` 端到端证据；G-S7 ACCEPTANCE 行数/初版 artifact 不实；G-S8 缺假设清单 + 重开条件。
- **观察 O5**：whole 墙耗尽后仍排队 spawn → R1b 前加 pre-spawn whole-deadline 检查。
- **观察 O8**：`.eureka/skills/**` 三文件 mtime 2026-11-07 01:04:16-17，内容 0 处 F40 引用；F40 写面不含 `.eureka/**`；归因 `当前不可判定`，转 R2/主线程。
- **group lead 关闭动作**：G-S1/G-S2/G-S4/G-S5/G-S7/G-S8 已由 group lead 在本轮文档修正；G-S3/G-S6/O5 交 writer（同 task_id）；O8/O13 已登记。关闭映射见 `checklist.md §九`。
- **状态**：R1b 待拉起；**未闭合**。

---

## 四点七、2026-11-07 R1b 修复轮（writer 同 task_id，retry_count=2）

- **交付**：adapter SHA256 `323F0A3B…CCE6CAF11A`（总 1741 / 非空 1620 行）；README SHA256 `AD9D21E5…029921E9A07`（总 147 / 非空 114 行）。
- **G-S3**：新增 S10a FAIL 端到端（`sys.exit(7)` → `FAIL`/exit 7/rc1）+ S10b `classify_exit` 纯函数（内部 `UNDECIDABLE` → 3、非内部 → 1）。
- **G-S6**：新增 S11 `BLOCKED(resource)` 端到端（`--avail-floor-mb 100000000` → preflight `resource_avail_low`、未 spawn、exit 2、`blocked_reason` 可证）。
- **O5**：`CaseRunner.run` pre-spawn whole-deadline 检查；定向证据 `self_test/_r1b_o5_check2` = `TIMEOUT` / `whole_deadline_exceeded_before_spawn` / `wall_actual=0.0` / 未 spawn。
- **复验**：py_compile exit 0；self-test run `20261106T171712Z_30396` = **8.934s / 14/14 场景全 pass**；`summary all_passed=true`；12 个 case `orphans=[]`；无 PIPE / 无 `subprocess.run(` / taskkill 仅 `/PID`。
- **证据保留**：writer 未删除任何既有 run；现存 `170337Z_8180` / `170439Z_28936` / `171617Z_11940` / `171712Z_30396` / `_r1b_o5_check*`。
- **状态**：R1b 产物已就绪；待 GN-004 R1b 独立复核。**未闭合**。

---

## 四点八、2026-11-07 GN-004 R1b + R1c（S12）

- **GN-004 R1b（task_id `ses_e4e21ca2bffePuwLh9puOtSxrG`）**：**警示放行**；HARD/SOFT_BLOCK = 无；spec §九红线 0 命中；G-S1~G-S8 + O5 全部「已关闭」；C1–C9/C11/C12 成立，C10 = 当前不可判定（待 W3）。记录 = `test_reports/f40_test_adapter/gn004/R1b_review.md`。
- **R1b 新发现（低优先）**：N-1 topology B6 文档滞后；N-2 adapter `--help`/README 文案仍写 S1–S9；N-3 两个 14 场景 run 仅引其一；N-4 运行时 RSS `BLOCKED(resource)` 无端到端。
- **R1c 收口（writer 同 task_id，retry_count=3）**：
  - **N-2**：`--help` / README 文案改 `S1–S12`；README 补 S12 说明。
  - **N-4 → S12**：`--rss-limit-mb 1` + 静默 sleep；已 spawn 后 watchdog 触发 `resource_rss_high` → kill + `BLOCKED`，exit 1，`wall_violation=true`，`blocked_reason=resource_rss_high`，`kill_method=taskkill`，`orphans=[]`。
  - **N-1**：topology §八 B6 已改「S11 + S12 均通过」。
  - **N-3**：checklist 证据清单同时保留 `172244Z_30780`（writer）与 `172321Z_28704`（group lead）。
- **R1c 复验**：adapter SHA256 `E7DC5DA8…8BD69E67C1`（总 1800 / 非空 1679 行）；README `0BFE8505…B53A38D`（总 207 / 非空 153 行）；self-test run `20261106T172321Z_28704` = **9.567s / 15/15 场景全 pass**；13 个 case `orphans=[]`；无 PIPE / 无 `subprocess.run(` / taskkill 仅 `/PID`。
- **状态**：R1b + R1c 关闭；下一步 W3 trial → R2 终审。**未闭合**。

---

## 四点九、2026-11-07 W3 trial（task_id `ses_e4e1c01d4ffewPa7Jd4qZ4a47g`）

- **T1**：`--script python --script-arg -c --script-arg "print('ok')"` → `PASS`，exit 0，`resolved_kind=exe`，stdout `ok`，`orphans=[]`，外层墙 0.688s。
- **T2**：`--script test_reports/f39/graph/check_independent_set.py --script-arg --check-order` → `PASS`，exit 0，`resolved_kind=python`，stdout `COVERAGE: PASS / STRICT_ORDER: 19 edges / RESULT: PASS`，`orphans=[]`，外层墙 0.676s；未改该脚本。
- **T3**：`--parallel 2` + 两 case → 2×`PASS`，独立证据子目录 `01_python/` 与 `02_check_independent_set.py/`，`requested=2 / effective=2 / degraded=false`，`orphans=[]`，外层墙 0.716s。
- **聚合**：T1 `counts.PASS=1` / T2 `counts.PASS=1` / T3 `counts.PASS=2`，三者 exit 0；所有 case `wall_violation=false`。
- **审批**：60s/120s 均 ≤120s，`case_level=allowed` / `whole_level=allowed`，无需特批。
- **证据**：`test_reports/f40_test_adapter/trial/{T1_python_ok,T2_existing_script,T3_parallel}/**`。
- **状态**：C10 试用证据已就绪；待 R2 终审。**未闭合**。

---

## 四十、2026-11-07 GN-004 R2 终审（task_id `ses_e4e1a9f3effeFVNa8Nd6xtjbs0`）

- **结论**：**警示放行（CAUTION-PASS）**；HARD_BLOCK = 无；SOFT_BLOCK = 无；spec §九红线 0 命中；**整体未闭合**（审查不宣称闭合）。
- **C1–C12**：全部成立；**C10 = 成立**（T1/T2/T3 4 case 全 PASS、`orphans=[]`、`wall_violation=false`、`resolved_kind` 覆盖 exe/python）。
- **H1–H12**：全部成立。
- **特别裁决**：T2 未修改现有脚本（mtime 早于 trial、只读 edges.json）；S12 确为已 spawn 后运行时资源断言；`_r1b_o5_check2` 确为 pre-spawn whole 阻断；O8 判**非 F40 外部写入**（具体写者当前不可判定，不阻断）；O1/O2/O3/O4/O6/O9/O11/O12 全部接受为观察/残余，不阻断。
- **新发现（低/信息）**：R2-N1 `cli_help.txt` 旧版（S1-S9）→ group lead 已用当前 `--help` 重生成（S1-S12）；R2-N2 变更文档 status/§五 → group lead 已回填；R2-N3 其他禁写面 mtime 非 F40。
- **最终一句**：**可进入主线程 AGENTS 强化**。
- **记录**：`test_reports/f40_test_adapter/gn004/R2_review.md`。

---

## 五、审查记录

- **GN-004 R1（2026-11-07）**：警示放行；无 HARD/SOFT_BLOCK；8 soft + O5 转 R1b。记录 = `test_reports/f40_test_adapter/gn004/R1_review.md`。
- **GN-004 R1b（2026-11-07）**：警示放行；无 HARD/SOFT_BLOCK；8 soft + O5 全部关闭；N-1~N-4 低优先转 R1c。记录 = `test_reports/f40_test_adapter/gn004/R1b_review.md`。
- **R1c 收口**：S12 + 文案对齐 + N-1/N-3；R1b 复核后确认。
- **W3 trial（2026-11-07）**：T1/T2/T3 全 PASS；C10 证据就绪；无 orphan / 无 wall_violation。
- **GN-004 R2（2026-11-07）**：警示放行；无 HARD/SOFT_BLOCK；C1–C12 成立；「可进入主线程 AGENTS 强化」。记录 = `test_reports/f40_test_adapter/gn004/R2_review.md`。

---

## 六、终态处理

（未到终态；待 W4/W5 后回填。）

---

## 四点十一、2026-11-07 S-B3 收口准备叶（静态，不跑 live / 不改产品）

- **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + 本 note（2026-11-07 09:41 +08:00，逐份原文）。
- **交付**：`.trae/specs/f40-test-entry-adapter/ledger/s_b3_closeout_package.md`（三段交接 + 判据表 + 迁移清单 + 非 Windows 阻塞 + O4/O6 + 人类签收包）。
- **判据核对**：self-test 15/15（最新既有 run `20261106T173336Z_31060` = 8.635s；锚点引用 `172321Z_28704` = 9.567s）；trial 4/4；GN-004 R1/R1b/R2 均 CAUTION-PASS；四锚/证据齐备；根 AGENTS §4.10/§4.13/§4.16 文本已上提。**未重跑 self-test**（已有证据且 ≤60s）。
- **全局缺口**：**人类签收 / 全局闭合裁决未发生**（唯一硬阻断）；CI 强制拦截未实现；迁移未开始；非 Windows 未移植；O4/O6 未关闭（R2 接受为残余）。
- **迁移清单**：P0 **16** 个闭合证据脚本 + P1 **31** 个可复用套件/门脚本；P2 一次性诊断与 P3 环境副本（instances 60,180 + f17_r4 30,919）不迁移。方案为「配方 + 薄包装」，不动脚本、不改产品。
- **非 Windows 阻塞**：12 项（taskkill、无进程组、信号、无窗旗标、GlobalMemoryStatusEx、conhost、WinError 映射、路径、`.cmd`、RSS/orphan 读数、自测期望）。
- **O4**：自然退出后已记录后代不清扫（`_finalize` L714–716 / `_collect_orphans` L687–711）；选项 A/B/C/D，建议 B（默认关）+ C（仅 CI/闭合套件）。
- **O6**：`avail=None` 资源门 fail-open（`_preflight` L515–520 / `evaluate_resources` L198–208 / `_avail_mb_ctypes` L138–162）；选项 A/B/C/D，建议开发 C、CI/闭合门 B，随 N3 落地。
- **待人类**：8 项（判据签收、AGENTS 正式化、O4、O6、迁移授权、非 Windows、O8、文档更新）。
- **状态**：**未闭合**；不宣称 F40 闭合。**未写** `current-note.md` / 根 `AGENTS.md` / `public/**` / 产品码 / rules。
