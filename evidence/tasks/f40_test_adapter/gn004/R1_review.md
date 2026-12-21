# F40 测试入口适配器 —— GN-004 独立审查（R1）

> **触发类型**：T1（计划/四锚审查）+ 交付前技术核验（代码 + 自测证据）。
> **仪器**：`gn004-eurekaspec-review`（`.eureka/skills/gn004-eurekaspec-review/SKILL.md` + `references/判据执行卡.md`，本次已逐份读取）。
> **审查者角色**：独立审查者（与 writer 叶 / group lead 隔离）。**未修改任何代码 / 四锚 / note / 变更文档**；本文件为唯一写入物（写面 `test_reports/f40_test_adapter/gn004/**` 已授权）。
> **判据正本**：spec §四（H1–H12）/ §五（CLI 与审批）/ §六（证据契约）/ §七（时间墙语义）/ §九（红线）/ §十（C1–C12）；组织侧 SP-01..SP-09 + PR-01/03/06。

---

## 一、审查对象（六字段 1）

| 类别 | 路径 |
|---|---|
| 定形面 | `.trae/specs/f40-test-entry-adapter/spec.md`（316 行） |
| 结构面 | `.trae/specs/f40-test-entry-adapter/topology.md`（169 行） |
| 执行面 | `.trae/specs/f40-test-entry-adapter/tasks.md`（89 行） |
| 证据面 | `.trae/specs/f40-test-entry-adapter/checklist.md`（144 行） |
| 交接件 | `.trae/specs/f40-test-entry-adapter/note.md`（118 行） |
| 变更记录 | `.trae/documents/20261107_模块0_测试入口适配器.md`（121 行） |
| 被测实现 | `test_reports/_harness/test_entry_adapter.py`、`test_reports/_harness/README.md` |
| 自测证据 | `test_reports/f40_test_adapter/self_test/20261106T170439Z_28936/**`（+ 对照 `20261106T170337Z_8180/**`） |
| 验收记录 | `test_reports/f40_test_adapter/group_lead_acceptance/ACCEPTANCE.md` |

---

## 二、读取实体（六字段 2，独立读取，逐条列名）

**四锚 + note + 变更文档**：上述 6 份全部读原文（非摘要）。

**代码**（全文逐段读，1565 行；非空行 1452）：
- `test_reports/_harness/test_entry_adapter.py` 1–1565（`read` 分三段 1–400 / 401–850 / 851–1300 / 1301–1565）
- `test_reports/_harness/README.md` 1–203

**实体计算 / 复算（我自己跑的，非采信声明）**：
- `Get-FileHash -Algorithm SHA256`：adapter = `A57690AE…D280BD56`（与 ACCEPTANCE 一致）；README = `D828CCBF…3F1824A`（一致）
- `python -c "import ast; ast.parse(...)"` → `ast_ok`
- `python test_reports/_harness/test_entry_adapter.py --help` → 19 个 H2 参数全部列出（逐项核对，见 §3.1）
- 参数错误三例实跑：`--script-arg x`（无 `--script`）→ exit 2；`--script a.py --script b.py --case-id one` → exit 2；无参 → exit 2
- 源码文本检索：`stdout=PIPE` 0 / `stderr=PIPE` 0 / `PIPE` 0 / `subprocess.run(` 0 / `subprocess.call(` 0 / `os.kill` 0 / `shell=True` 0 / `pkill` 0 / `/IM ` 0 / `netstat` 0；`taskkill` **调用 1 处（L312）**，字面量另见 L316–317（method 标签 `"taskkill"` / `"taskkill_failed"`）；`Popen(` 仅 L286/L485/L1077（均文件或 DEVNULL 重定向）
- 等待原语逐行枚举（`.wait(` / `time.sleep` / `while True` / `process_iter` / `poll()`）：L290/291/299/303/570/574/608/614/627/647/655/665/682/1086/1087/1093/1098/1134/1241/1266/1454 —— 全部有界
- 10 个 case `result.json` 程序化复核：`cases_checked=10, problems=[]`（非 PASS reason 非空、TIMEOUT/STALL `wall_violation=true`、`orphans` 全空）
- 写面 mtime 全域扫描（`D:\eureka_agent`，深度≤4，2026-11-06 00:00 后）：F40 相关落点仅位于授权写面内

**证据实体（逐份打开）**：
- `self_test/20261106T170439Z_28936/summary.json`、`time_wall.json`、`self_test.log`
- `S1_fast_pass/evidence/01_python.exe/{result,time_wall,cmd,preflight,orphans}.json`
- `S2_timeout/evidence/01_s2_sleep.py/{result,time_wall,orphans,preflight}.json`
- `S3_stall/evidence/01_s3_sleep.py/{result,time_wall,orphans,preflight}.json`
- `S4_parallel/evidence/summary.json` + `01/02/03_python.exe/result.json`
- `S5_approval_reject/evidence/01_s5_marker.py/{result,time_wall,orphans,preflight,cmd}.json`
- `S6a_overrun_pass/evidence/01_python.exe/{result,time_wall}.json`、`S6b`/`S6c` 同构文件
- 对照 `self_test/20261106T170337Z_8180/summary.json`（逐场景 detail）
- `group_lead_acceptance/ACCEPTANCE.md`
- 目录清单：`self_test/**` 全文件表（含 boot scripts、各场景 adapter_stdout/stderr）

**未读（明示）**：f39/f24 产品代码、cherry、opencode 源码——本审查对象不涉及，且属禁写面。

---

## 三、核心证据（六字段 3）

### 3.1 硬需求 H1–H12（逐项）

| # | 判据（spec §四） | 结论 | 实体证据 |
|---|---|---|---|
| **H1** | 唯一入口文件存在、Py3/Windows 可运行 | **成立** | 文件存在（65146 B）；`ast.parse` 通过；`--help` 实跑成功（mtime 2026-11-07 01:03:32） |
| **H2** | CLI 19 参数齐备、语义一致 | **成立** | `--help` 实跑输出逐项对齐 spec:81：`--script/--script-arg/--cwd/--case-id/--evidence-dir/--json-out/--case-timeout-s(120)/--whole-timeout-s(300)/--step-timeout-s(30)/--stall-s(30)/--approved-overrun/--approval-ref/--human-approved/--parallel(1)/--max-concurrency/--rss-limit-mb(1024)/--avail-floor-mb(6144)/--self-test/--no-window(默认开)`——19/19 |
| **H3** | `Popen` + 自有 watchdog 线程（`time.monotonic`）第一层墙；非 `subprocess.run(timeout=)` | **成立** | `Popen` L485；watchdog 线程 L405–406；`_watchdog` L542–574；`_start_mono` L483；deadline 判定 L559–566；全源 `subprocess.run(` **0 命中** |
| **H4** | stdout/stderr 重定向文件，无 `PIPE` | **成立** | L478–479 `open(...,'ab')`；L489–490 传入 Popen；`PIPE` 常量 0 命中 |
| **H5** | `TEST_WALL_PROGRESS_FILE` + 文件增长/`PROGRESS` 计 heartbeat；无 heartbeat 超 `stall_s` → STALL | **成立** | env 注入 L481；progress 预建 L393；heartbeat 判定 L547–554；STALL L567–569；自测 S3 实测 `STALL wall_actual=1.386 / stall_s=1.0` |
| **H6** | 只终止自记录 PID 树 `taskkill /PID <pid> /T /F`；无模糊杀 | **成立** | `kill_pid_tree` L306–332 唯一 taskkill 调用点 L312（argv = `["taskkill","/PID",str(pid),"/T","/F"]`）；fallback 亦以 root PID 为根 L317–331；`/IM`、进程名、端口、路径匹配杀 = 0 命中；证据 `orphans.json.kill_method="taskkill"` |
| **H7** | 超时/异常/BLOCKED/STALL 均清理；结果含 `orphans`；自测断言无 orphan | **成立（附 O4/O12）** | `_finalize` L664–797（kill L665、关句柄 L667–678、orphans L702–711、result 落盘 L796）；异常路径 L409–438；10 个 case `orphans=[]`；S7 `token_hits=[]`。**但** root 已正常退出而孙进程滞留时只上报不清理（O4） |
| **H8** | `result.json` 九类字段 + 聚合 `summary.json` | **成立（附 O2/O3 口径）** | `result` L778–795（case_id/script/argv/cwd/status/reason/exit_code/wall_actual/wall_limit/wall_violation/started_at/finished_at/evidence/resource/orphans + wall_trigger）；`summary` L1037–1063；S9 `problem_count=0` |
| **H9** | spawn 前 avail ≥ floor；运行中 RSS/avail 断言；psutil + ctypes 兜底 | **成立（附 O6 fail-open）** | preflight L466–473；运行时 L540 + L555–558；`psutil` L26–32 / ctypes L138–161；`evaluate_resources` L198–205；S8 三断言 |
| **H10** | `--parallel`/`--max-concurrency`；每 case 独立墙/独立证据；聚合 summary；资源不足降并发不删墙 | **成立** | `run_cases` L931–962（ThreadPoolExecutor）；每 case 独立 `_start_mono`/watchdog/`<evidence>/<case-id>/`；`cap_concurrency` L211–228 + `EST_CASE_MB` L208 + 入口降级 L990–1002；S4 三 case 同秒起止、`wall_actual_total=0.605s`（串行应 ≈1.7s）→ 真并行；`effective_concurrency=3` |
| **H11** | `--self-test` <60s、缩小参数、覆盖 S1–S9、证据落 self_test/** | **成立（附 S3/S5 缺陷）** | `summary.json` `all_passed=true / wall_actual_total=7.312 / counts{passed:11,failed:0}`；`time_wall.json` `under_budget=true`；缩小参数 case 1.5–8s / stall 1s；11 场景 = S1,S2,S3,S4,S5,S6a,S6b,S6c,S7,S8,S9。**但** 六值只演练 4 值、S1–S9 未在 spec 中定义（S3/S5） |
| **H12** | README 六项必备 | **成立** | README:9–25 唯一入口纪律 / :29–62 CLI 参数 / :66–137 证据契约 / :141–169 迁移方式 / :173–180 失效条件 / :184–191 残余风险；另含「适配器不是 oracle」:16,191 与「本批不改脚本」:5,143 |

### 3.2 代码级时间墙（H3 + spec §7.2）——逐条

| 要求（§7.2） | 实现 | 判定 |
|---|---|---|
| 主墙 = 适配器内 watchdog 线程 | `threading.Thread(target=self._watchdog)` L405–406 | ✅ |
| 用 `time.monotonic` | `_start_mono = time.monotonic()` L483；`run_start` L932；判定 L546/559–569 | ✅ |
| 禁止把 `subprocess.run(timeout=)` 当唯一/主墙 | 全源无 `subprocess.run(` | ✅ |
| `Popen.wait(timeout=)` 仅清理期短等待 | L299(≤2s)、L614(≤5s)、L1093(≤3s) | ✅（但 O13：`taskkill` 上限取 `step_timeout_s`=30s，非"短"） |
| 单步必须显式上限，无无上限 join/wait/轮询 | 全部等待点有界（见 §二 枚举） | ✅ |
| 等待可中断（标志 + 短 tick） | tick = `max(0.05, min(0.5, step/10))` L543；`done.wait(timeout=tick)` L574；`_wait_done` 0.1s L627 | ✅ |
| `finally` 必做四件事 | 以 `try/except(BaseException)`→`_finalize` 实现（L387–438 / L664–797） | ✅（行为等价；O12 记录非字面 `finally`） |
| watchdog 同时判 case/whole/stall/资源 | L555（资源）→ L559–563（case）→ L564–566（whole）→ L567–569（stall）→ L570–573（自然退出） | ✅ 与 §7.1 优先级一致；同 tick deadline 优先于 stall ✅ |
| 安全网不得超墙 | `_wait_done` L618–627：`remaining + min(5, max(1, step))` | ✅（FIX-3 已核实） |

### 3.3 终止与清理

- **只按自记录 PID 树**：`self.pid` 来自 `self.proc.pid`（L494），`_recorded_pids` 记录 root + 后代 create_time（L496/L504–521）；`taskkill /PID <pid> /T /F`（L311–315）。无进程名/端口/路径模糊杀（检索证据见 §二）。
- **conhost 排除**：`OS_HELPER_NAMES` L40；`_snapshot_tree` 跳过后代 conhost L512；`_is_os_helper` L629–635 + ignore 列表 L658–660。**判定合理**：conhost 是 Windows 控制台宿主，非被测产物；排除只作用于 `name()=="conhost"`，不会掩盖脚本自身子孙（除非脚本名恰为 conhost）。副作用：`ignored_os_helpers` 通常为空（因为根本未入册），审计可见性略降（观察，不阻断）。
- **orphans 可证为空**：S2/S3（被 kill 的两例）`orphans=[]` 且 `kill_method="taskkill"`；S7 全机 token 扫描 `hits=[]`；10 case 复核 `orphans=[]`。
- **默认证据**：`S5` 拒跑路径 `recorded_pids=[]`、`kill_method=null`、`pid=null`。

### 3.4 审批门（spec §5.4）

| 需求 | 证据 | 判定 |
|---|---|---|
| `<=120s` 允许 | `approval_level` L231–240；S1/S2/S4 `case_level=allowed` | ✅ |
| `>120s<=300s` 需 `--approved-overrun` + 非空 ref | L248–252；S5（121s 无特批）→ `BLOCKED / exit 2`；S6a（121s+overrun+ref）→ `PASS` 且 `time_wall.approval` 留痕 | ✅ |
| `>300s` 需 `--human-approved` + 非空 ref | L253–257；S6b（301s human）→ PASS 且 human 留痕；S6c（301s 仅 overrun）→ `BLOCKED / human_approval_required / exit 2` | ✅ |
| case 与 whole **分别**校验 | L246 `for label, value in (("case_timeout_s",…),("whole_timeout_s",…))` | ✅ |
| 缺审批 **不 spawn** | 全局 `global_block_reason` L983 → preflight L451–456 短路（**先于**脚本解析与资源门）；S5 三重实证：marker 文件未生成 + `cmd.json.pid=null` + `stdout.log` 空 + `wall_actual=0.0` | ✅ 强证据（副作用 + 字段双证） |
| 审批留痕写入 time_wall / summary | `time_wall.approval{approved_overrun,human_approved,approval_ref,case_level,whole_level,effective_*}` L731–739/L747；`summary.args_effective` 同源 L924–926 | ✅ |

### 3.5 资源门（H9 / H10）

- preflight：`read_avail_mb()` → 与 `avail_floor_mb` 比较（L466–473）；不足即 `BLOCKED(resource_avail_low)` 不 spawn。
- 运行时：每 tick `_sample_resources()`（L523–540）→ `avail < floor` 或 `adapter+child RSS > rss_limit` → `BLOCKED(resource_*)` 且 `wall_violation=true`（L557，spec §3.1 口径一致）。
- 兜底：psutil 优先、ctypes `GlobalMemoryStatusEx` 兜底（L138–170）。
- 降并发：`cap_concurrency(requested, avail)`（L211–228）——`avail // 2048` 与 requested 取小、不低于 1；**墙不删**（每 case 仍跑完整 watchdog）。
- 启发式评估：`EST_CASE_MB=2048` 远高于实测用量（`child_rss_mb_max≈19.7MB`、`adapter_rss_mb_max≈26.9MB`），方向偏保守 → **不会造成假绿**；在 `avail ≥ floor(6144)` 时下限恒为 3，故 S4（requested=3）稳定；**不会造成假红**（唯一"红"是 avail<floor 的诚实 BLOCKED）。评级：观察（未标定，保守可用）。
- **缺口**：无端到端 `BLOCKED(resource)` 样本（S8 只测纯函数），见 S6。

### 3.6 并行 / 多发

- `--parallel`/`--max-concurrency` 语义：`max_concurrency` 覆盖 `parallel`（L975）。S4 三 case `started_at` 同秒、各自 `wall_actual≈0.56/0.59/0.56`，`wall_actual_total=0.605` → 并行成立且每 case 独立证据子目录 `01/02/03_python.exe`。
- 全局 whole 墙：`run_start` 由 `run_cases` 入口取（L932），每 case watchdog 都用 `run_start + whole_timeout`（L560）→ **并发下正确**。
- 观察 O5：whole 墙耗尽后，排队未启动的 case 仍会 spawn 再立即 TIMEOUT（`run()` L387–408 无 spawn 前 whole 检查）。

### 3.7 结果语义（spec §3.1 / §六）

- 六值常量 L38；`status not in STATUSES → UNDECIDABLE` L691–692。
- 非 PASS 空 reason 兜底 L696–699；TIMEOUT/STALL 强制 `wall_violation=True` L700–701。
- 实测：`TIMEOUT`（S2）`reason=case_deadline_exceeded:1.5s`、`wall_violation=true`、`wall_trigger=case`；`STALL`（S3）`stall_no_heartbeat:1.0s`、`true`、`stall`；`BLOCKED`（S5/S6c）带 `approval_required`/`human_approval_required`、`wall_violation=false`（preflight 口径正确）。
- 退出码：L1012–1036 与 spec §5.5 **一致**——审批/审批前拒绝 → 2（S5/S6c 实测 rc=2）；内部错误 → 3；其他非 PASS → 1（S2/S3 实测 rc=1）；全 PASS → 0（S1/S4/S6a/S6b 实测 rc=0）。
- 观察 O2/O3：STALL 的 `wall_limit` 记 case 墙（8.0）而非触发墙（stall 1.0）；TIMEOUT/STALL 的 `exit_code=1`（taskkill 退出码）与自然 FAIL 同形。

### 3.8 自测 S1–S9（H11）

| 场景 | 设计要求 | 实测 | 判定 |
|---|---|---|---|
| S1 快脚本 PASS | 覆盖基线 | `PASS`, rc=0, wall 0.529 | ✅ |
| S2 TIMEOUT | case 墙触发 | `TIMEOUT`, wall_actual 1.9 > limit 1.5, violation true, reason 带墙类别 | ✅ |
| S3 STALL | stall 墙触发 | `STALL`, wall_actual 1.386, violation true | ✅ |
| S4 并行 3 | 3 并行全 PASS + 独立子目录 + 并发断言 | 3×PASS, 3 dirs, requested=effective=3, degraded=false | ✅ |
| S5 >120s 无特批 | 拒绝且**不 spawn** | rc=2, BLOCKED, marker_absent, pid=null, stdout 空, wall 0.0 | ✅ 强 |
| S6a/b 特批可用 | 121s overrun / 301s human 真跑通 | 双 PASS，`time_wall.approval` 留痕正确 | ✅ |
| S6c >300s 仅 overrun | 拒绝 | rc=2, BLOCKED, `human_approval_required` | ✅ |
| S7 orphan | 运行后 0 orphan | token_hits=[], per_case_orphans=[], psutil=true | ✅ |
| S8 资源合成 | avail low / RSS high / cap | 三断言 + cap(3/1/1/3) | ✅（单元级） |
| S9 schema | 字段完整 + 六值语义 | problem_count=0, timeout_stall_checked=2, s5_reject_ok=true | ✅ |
| 总墙 | <60s | 7.312s（`under_budget=true`） | ✅ |

**缩小参数**：case 1.5–8s、stall 1s、whole 20s；**未递归 `--self-test`**（`run_adapter` L1208 参数集不含）；失败即停（`aborted` 链）。

### 3.9 README（C9 / H12）

六项齐备（见 §3.1 H12）；额外正确声明：case 墙不含 preflight（README:17，与 FIX-1 一致）、`_wait_done` 安全网上界（:136，与 FIX-3 一致）、`EST_CASE_MB=2048` 降级且不删墙（:137/190）、`conhost` 不计 orphan（:129）、`psutil` 缺失时 S7 不可用"不得当绿"（:176）。**无过度宣称**（:16/191 明确非 oracle）。

### 3.10 A / B / RT 覆盖（spec §八）

- spec:251–257 A/B/RT 三行齐备，且 B 行显式"不替代 MDLT 前置门 / 器械自检 / 红先证 / 四值语义"。
- checklist:30–38：B 通道**明确标注**"本批不跑 MDLT 实机…非 MDLT 实机，不替代 §4.13 通道 B"；RT 只验证"可承载"。
- 判定：**无过度宣称**。适配器定位为"入口与墙执行者，非 oracle"在 spec:257 / README:16 / checklist:38 三处一致。

### 3.11 写面合规（C12）

实际落点（mtime 扫描 2026-11-06 00:00 → 2026-11-07 01:07，深度≤4）：

| 落点 | 是否授权写面 |
|---|---|
| `.trae/specs/f40-test-entry-adapter/{spec,topology,tasks,checklist,note}.md` | ✅ |
| `.trae/documents/20261107_模块0_测试入口适配器.md` | ✅ |
| `test_reports/_harness/test_entry_adapter.py`、`README.md`（+ 运行产生的 `__pycache__`） | ✅ |
| `test_reports/f40_test_adapter/**`（self_test 两轮 + group_lead_acceptance） | ✅ |
| `AGENTS.md`（23:48）/ `current-note.md`（21:13）/ `public/**`（21:17）/ `opencode/**`（21:58）/ `.eureka/rules`（11-06 01:38） | ✅ **均早于 F40 活动窗口（00:51–01:05），F40 窗口内 0 次写入** |
| `.eureka/skills/{kongming-spec-forge/SKILL.md, kongming-spec-forge/references/T1自检视图.md, gn004-eurekaspec-review/SKILL.md}` — mtime **2026-11-07 01:04:16–17** | ⚠️ **F40 禁写面；落在 F40 窗口内**（观察 O8） |

对 O8 的独立核验：三份文件内容检索 `f40|test_entry_adapter|测试入口适配器` **0 命中**；三者创建时间均为 2026-11-01（f25 体系）；属 f25 拥有面（AGENTS §4.1.1）。**无任何证据指向 F40 写入**，故不判红线 6 命中；但归因在 R1 为 `当前不可判定`，须在 R2 前明确。
另：本仓 V=0（无 git commit），无法用 diff 复核；以上结论基于 mtime + 内容 + 授权表三重交叉。

### 3.12 独立性 / 闭合口径

- `spec.md:5` 价值状态 **未闭合**；`topology.md:5`、`tasks.md:5`、`checklist.md:5`、`note.md:5` 全部 **未闭合**。
- `ACCEPTANCE.md:6` "**Not closed**"、`:84` "does not claim closure"，只报"accepted for independent GN-004 review"。
- **未发现"已闭合"类越级宣称**（红线 7/8 未命中）。
- 但 `note.md:104` "T0/T1/T3 已完成" 与 `tasks.md:30–31` "已完成" 属任务级完成声明（非整体闭合），口径可接受；见 S1（状态段滞后）。

### 3.13 对 group lead FIX-1~5 的独立核实（不采信 ACCEPTANCE）

| FIX | 声明 | 独立核实结论 | 证据 |
|---|---|---|---|
| **FIX-1** case 墙不含 preflight | 计时移到 spawn | **已修** | `_start_mono` 在 `_spawn` L483（`run()` 入口不设）；S5 `wall_actual=0.0` 且 preflight-blocked；S1/S2 `started_at` 与 spawn 同秒；`wall_limit(preflight)=0.0` L729–730 |
| **FIX-2** 动态降并发 | `EST_CASE_MB` + `cap_concurrency` + summary 字段 | **已修** | L208–228、L990–1002、L910–928；S8 四断言；S4 e2e `effective=3/degraded=false` |
| **FIX-3** `_wait_done` 上界 | whole 剩余 + ≤5s | **已修** | L618–627；`hard = max(1.0, remaining + min(5.0, max(1.0, step)))` |
| **FIX-4** 退出码口径 | spec §5.5 更新 + README 同步 | **已修（实现）**，但**契约变更无版本留痕**（S4） | 实现 L1012–1036；README:111–120；spec:145–154 已改但无 changelog/旧表述引文；`note.md:103` 与 `ACCEPTANCE.md:69` 是唯一留痕 |
| **FIX-5** 自测补强 | 并发 cap 断言 | **已修** | S8 扩为 7 断言；S4 增 `requested/effective/degraded` 断言（L1302–1311） |

### 3.14 闭合判据 C1–C12

| # | 判据 | 结论 | 依据 / 缺口 |
|---|---|---|---|
| **C1** | CLI 契约完整 | **成立**（证据载体有缺陷 → S2） | 我实跑 `--help` 19/19；实跑 3 条参数错误均 exit 2；**但** checklist:13 声明的 `self_test/<run>/cli_help.txt` 与"参数解析用例输出"在 `test_reports/f40_test_adapter/**` 中**不存在**（`Get-ChildItem -Filter *cli*` 0 命中） |
| **C2** | 代码级墙成立 | **成立** | L405/483/542–574 + S2/S3 |
| **C3** | 无 PIPE | **成立** | 文本检索 0 命中（`stdout=PIPE`/`stderr=PIPE`/`PIPE`）；我独立复跑 |
| **C4** | 资源门成立 | **成立（单元级；无 e2e）→ S6** | `evaluate_resources` + preflight/runtime 调用点；S8 结果 detail；**无任何 case 产出 BLOCKED(resource)** |
| **C5** | 并行/多发成立 | **成立** | S4 三 PASS + 三独立目录 + 0.605s 总墙 |
| **C6** | 审批门成立 | **成立** | S5/S6a/S6b/S6c 四场景 + `time_wall.approval` 留痕 |
| **C7** | 清理无 orphan | **成立** | S2/S3 `kill_method=taskkill` + `orphans=[]`；S7 token 扫描空；10 case 复核 |
| **C8** | 六值 + 墙字段完整 | **成立（覆盖 4/6 值 → S3）** | S9 `problem_count=0`；10 case 字段齐；**FAIL / UNDECIDABLE 无样本** |
| **C9** | README 完整 | **成立** | README:9–191 六项齐 |
| **C10** | 真实试用 | **当前不可判定（待 W3）** | `test_reports/f40_test_adapter/trial/` **不存在**（目录清单实证）；`runs/` 亦不存在 |
| **C11** | GN-004 无 HARD / SOFT_BLOCK | **成立（仅就 R1 而言）** | 本 R1：HARD = 无、SOFT_BLOCK = 无（见 §四）；终审 R2 待 W3 |
| **C12** | 写面合规 | **成立（附 O8 归因）** | 见 §3.11 |

### 3.15 组织审查（SP-01..SP-09）与探针

| 判据 | 发现 | 分级 | 证据 | 建议 |
|---|---|---|---|---|
| **SP-01** | C→节点映射未成表，但可由 tasks:12–19（产出列）+ tasks:59–65（CP0–CP6）完整推出且无漏；W0/W5 为控制节点、无承载判据 | 余=SOFT | tasks.md:12–19/59–65；checklist.md:11–24 | 增设一张显式「C↔节点」表，消掉 W0/W5 的"余" |
| **SP-02** | W1/W3 粒度均为单上下文可判定；无假点 | 通过 | topology.md:32–40 + 各节点交付物 | — |
| **SP-03** | 状态段三向不一致（见 S1）；C6 标注"H11/S5/S6"把审批门挂在自测需求 H11 上（审批门实为 §5.4 + H2 参数） | 偏=SOFT | topology.md:160–167 vs tasks.md:28–36 vs note.md:21–25 vs checklist.md:113–121；checklist.md:18 | 同步状态；修正 C6 的判据来源 |
| **SP-04** | 以本会话为"新上下文"按锚点答三问：①当前状态→读 topology:160 得"W1 未开始"（**错**），读 note:21 得"等待拉起 writer"（**错**），读 tasks:28–36 得"T2/T3 进行中"（**对**）；②接续入口→topology:57/note:56（指向已完成的 W1）；③为何这样走→note:40–44 + tasks:21 可答 | **SOFT（可重入受损，但可恢复）** | 同上 | 状态段统一改为三值并刷新（S1） |
| **SP-05** | 每条 C 有证据指向；但 C1 指向的 artifact 不存在、C4 无 e2e、C10 无证据（未执行） | SOFT | checklist.md:13/16/22 | 见 S2/S6；C10 交 W3 |
| **SP-06** | **假设清单（已验证 vs 推断）缺失**；重开条件以"回退点 R0–R5"部分替代；四锚中无"推断参与合并/拆分"痕迹 | 缺重开条件=SOFT（未达"推断参与拆分"的 HARD 门槛） | 四锚全文检索无"假设"条目；topology.md:145–154 | 补「假设清单 + 重开条件」段（S8） |
| **SP-07** | 每层无"收敛交接"的显式结构化交接块；文档级三值在案（各锚"状态：未闭合"）；**全锚无 `[V]` 标记、无 `[V]` 台账** | SOFT（本批无批内价值分叉：契约由人类预授权冻结，闭合权显式上交 → 不构成"缺 [V]"的 HARD） | spec.md:5/306–307；topology.md:5/40；无 `[V]` 字符串 | 补一行 `[V] 台账：本批无批内 [V]；最终闭合=人类/Main 线程门` 并写明理由 |
| **SP-08** | 共享面 = adapter 文件（W1/W1b 同文件）→ 已登记"同 task_id 续接、不并行双写"；禁写面登记为硬禁止；无减路回避 | 通过 | topology.md:56–65 | — |
| **SP-09** | 治理密度：6 节点串行 + 3 次审查（W2/W2b/W4）+ 1 次试用，与"新增唯一入口、触测试执行面"的漂移风险匹配；无明显仪式膨胀 | 通过 | topology.md:42–52；tasks.md:11–22 | — |

**探针执行记录**

| 探针 | 输入 | 结果 | 红先证状态 |
|---|---|---|---|
| **PR-01 抽样重入** | 本会话（无 writer 上下文）仅凭四锚 + note 回答三问，抽样 W0/W1/W2/W3/W5（5/6 ≥30%） | W1/W2/W3 三问中第 1 问在 topology/note 上取到**错误答案**（"W1 未开始"），在 tasks 上取到正解 → 判定**可重入受损（SOFT）** | **已红**：探针确实检出状态矛盾（非恒真） |
| **PR-03 拓扑复算** | 独立按依赖边重算：W0→W1→W2→{W1b→W2b}→W3→W4→W5；检查伪并行 | 串行链成立；冲突图 5 条写面边 + 1 条禁写面边与独立集 I1–I7（单元素）自洽；**无伪并行**（未声称 W1 与 W3 并行，符合"trial 消费待修版本"的真实偏序） | **已红**：若声明 W1∥W3 则必互等/无效证据；现声明与复算一致 |
| **PR-06 对照物完整性** | 14 项清单逐项在案检查 | 13/14 在案；**缺第 11 项「假设清单（已验证 vs 推断）」** | **已红**：清单能区分"在案/缺失"；缺失项经"（无法评）"限定语判定——组织**可评**（其余 13 项齐、判据↔节点↔证据三段自洽），故计 SOFT 而非"组织不可评定"HARD |

---

## 四、结论等级（六字段 4）

# 结论：**警示放行**（CAUTION-PASS）

| 项 | 内容 |
|---|---|
| **HARD_BLOCK** | **无** |
| **SOFT_BLOCK** | **无**（未命中 SB-A 方向显著偏离 / SB-B 假闭合证据 / SB-C 批量模板化） |
| 红线（spec §九 8 条） | **0 命中**（逐条见 §3.1 H4/H6/H3/§3.4/§3.7/§3.11/§3.12） |
| SOFT（非阻断，须在 W3/R2 前关闭或登记） | S1–S8（8 项） |
| 观察（登记即可） | O1–O13（13 项） |

**分级理由**：所有红线与 H1–H12 的实现要件经实体证据（源码 + 运行产物 + 我独立复算）成立；HARD 门槛（红线命中 / 判据无证据 / 假闭合 / 三向漏映射 / 假点 / 伪并行 / 减路回避 / 三值降二值）均未触发。存在 8 项 SOFT —— 主要是**锚点状态滞后（可重入受损）**、**证据载体与 checklist 宣称不符（C1/C4）**、**六值只演练 4 值**、**冻结 spec 被改而无版本留痕**。这些都不改变"适配器技术实现成立"的判定，但**必须在进入 W3 试用与 R2 终审前关闭**，否则 R2 将面对"四锚与实物不一致"的同类问题。

---

## 五、发现清单（HARD / SOFT / 观察，逐条：级别 + 位置 + 描述 + 判定理由 + 修复建议）

### SOFT

**S1 — 四锚/note 状态段互相矛盾且滞后（可重入受损）**
- 位置：`topology.md:160–167`（W0 进行中 / W1 未开始 / W2–W5 未开始）↔ `tasks.md:28–36`（T0/T1 已完成、T2/T3 进行中）↔ `note.md:21–25`（"等待拉起 writer 叶"、未闭合含 W1 实现）↔ `note.md:99–106`（T1/T3 已完成）↔ `checklist.md:113–121`（"适配器实现 未闭合 待 T1"）。
- 描述：同一个事实在四处给出三种状态；最旧的两处（topology、note §一(2)）与最新事实相反。
- 为何非阻断：事实可从 `tasks.md §二` + `note.md §四点五` 恢复；产物与证据俱在；不构成红线或假闭合。
- 为何必须修：PR-01 已实证"新上下文按 topology/note 答第一问会答错"，正是重入闸门要防的形态；后续接手者可能重复拉起 writer。
- 建议：把 `topology.md §七`、`note.md §一(2)`、`checklist.md §六` 同步到现状，并统一改为三值（已闭合 / 未闭合 / 当前不可判定）；`已完成` → `未闭合（W1 交付已验收，待 W3/R2）`。

**S2 — checklist C1 声明的证据载体不存在**
- 位置：`checklist.md:13`（要求 `self_test/<run>/cli_help.txt` + 参数解析用例输出）；实物：`test_reports/f40_test_adapter/**` 无 `*cli*` 文件（实测 0 命中），self-test 代码也不产出该文件（`run_self_test` L1180–1561 全文无 `cli_help`）。
- 描述：C1 的"独立证据（必须可独立读取）"缺失；参数解析用例（`--case-id` 计数、`--script-arg` 前置、无 `--script`）在自测中不存在（仅我本次手工验证 exit 2）。
- 为何非阻断：C1 实质成立且**可一命令复算**（`--help` 19/19，我已复现；三条参数错误我实跑均 exit 2）。
- 建议：self-test 增 S0（写 `cli_help.txt` + 3 条参数错误用例，断言 exit 2），或把 checklist C1 改为"复算命令 + ACCEPTANCE §2 记录"，消除"指向不存在的文件"。

**S3 — 六值只演练 4 值（FAIL / UNDECIDABLE 无样本）**
- 位置：`adapter.py:594–601`（FAIL 路径）、`409–438`（UNDECIDABLE 路径）；证据 10 case = PASS×6 / TIMEOUT / STALL / BLOCKED×2。
- 描述：`_validate_result_schema`（L1147–1177）只校验已存在结果的字段，不要求出现 FAIL / UNDECIDABLE 样本；S9 的 `timeout_stall_checked>=2` 也只覆盖两态。
- 为何非阻断：C8 判的是"六值枚举 + 墙字段完整"，枚举与字段成立；未演练不等于错误。
- 建议：补 S10（`sys.exit(7)` → FAIL，断言 `exit_code=7`、`wall_violation=false`、reason 非空）与 S11（构造内部异常，如证据目录不可写 → UNDECIDABLE + exit 3）；或在 C8 显式登记"FAIL/UNDECIDABLE 由 W3 trial 覆盖"。

**S4 — 冻结 spec 在批内被修改且无版本留痕**
- 位置：`spec.md:145–154`（§5.5 退出码，已被 group lead 改写）；留痕仅 `note.md:103` 与 `ACCEPTANCE.md:69`；`spec.md §十三` 无变更条目，**无旧表述引文**；`20261107_模块0_测试入口适配器.md:117–121`（§五 实际修改/结果）仍为"待回填"。
- 描述：契约（spec 自述"冻结"）在 W1 之后被改，读者无法判断"改了什么、为什么、原文是什么"。
- 为何非阻断（不触发 SB-A）：改动方向与既有表格语义一致（澄清 UNDECIDABLE/BLOCKED 的退出码归属），且已在 note/ACCEPTANCE 披露，**非 A→B 的方向偏离**。
- 建议：spec §5.5 处补「v1.1 变更：<旧表述原文> → <新表述>；理由；批准来源」，变更文档 §五 回填；同类改动今后先改文档再改锚点（rules-6）。

**S5 — H11 指向不存在的章节，S1–S9 未在任何锚点定义**
- 位置：`spec.md:90` "覆盖 §六.2 的 S1–S9"——spec §6.2 实为 `result.json` 必填字段；四锚中 S1 无定义（定义仅见 `ACCEPTANCE.md:38`）。
- 描述：闭合信号（自测场景）未在定形/证据面完整预定义，违反 P4 精神（闭合信号须预定义才可终检）。
- 为何非阻断：C2/C4/C5/C6/C7/C8 已把各自要核的场景写清（S2/S3、S8、S4、S5/S6、S7、S9），仅 S1 与整体编号是悬空引用。
- 建议：spec 增设「§六.3 自测场景定义表（S1–S9 + S6a/b/c）」，并把 H11 的交叉引用改到该表。

**S6 — 资源门无端到端证据（C4 只有纯函数断言）**
- 位置：`checklist.md:16`（声称"S8：avail 低于 floor → BLOCKED + resources.json"）；实物 `adapter.py:1467–1499`（S8 仅对 `evaluate_resources`/`cap_concurrency` 传参断言）；全部 10 case 中 `status=BLOCKED` 的 2 例均为审批门，`resource.blocked_reason` 无一非空。
- 描述：`BLOCKED(resource_*)` 的"判定→杀树→落证据"链只在代码里可读，未被运行验证。
- 为何非阻断：被断言的是纯函数（输入/输出可独立复算），调用点 L470–473 / L555–558 极短且可读；S8 已证函数语义。
- 建议：W3 增一例 `--avail-floor-mb 9999999`（preflight 即 BLOCKED、不 spawn），并断言 `preflight.reason=resource_avail_low`、`wall_violation=false`、`exit_code=2`；再补一例运行时资源（可用 `--rss-limit-mb` 极小值触发 `BLOCKED(resource_rss_high)`，`wall_violation=true`、exit 1）。

**S7 — ACCEPTANCE / note 的行数与"初版自测 6.893s"无 artifact 支撑**
- 位置：`ACCEPTANCE.md:12–13`（"1452 / 114 行"）、`ACCEPTANCE.md:21` + `note.md:101`（"初版 6.893s"）。
- 实测：adapter 共 **1565 行**（非空 1452，SHA 与声明一致 → 内容可证）；README 共 **203 行**（非空 149），**"114" 不成立**；落盘最早 run = `20261106T170337Z_8180`（**7.15s**，且已含 `cap` 断言 = 修后），**6.893s 无任何 artifact**。
- 为何非阻断：SHA 锚定了真实内容，技术判据不受影响；不属 SB-B（不是闭合声明，也无矛盾于闭合的上游产物）。
- 建议：行数改用"总行/非空行"双标注或直接以 SHA + 字节数为准；删除或索引"6.893s"（若确曾有该 run，应保留其目录，否则删除该断言）。

**S8 — 假设清单（已验证 vs 推断）与重开条件缺失（组织对照物第 11 项）**
- 位置：四锚全文无"假设"条目；`topology.md:145–154` 只有回退点 R0–R5。
- 描述：PR-06 缺 1/14 对照物；SP-06 的"重开条件"以回退点近似但不等价（重开 = 何条件下重新打开已定决策）。
- 为何非阻断：**无任何"推断参与合并/拆分"的痕迹**（未命中 SP-06 的 HARD 门槛）；其余 13 项齐全，组织可评，故按 PR-06"缺对照物（**无法评**）→ HARD"的限定语判为 SOFT。
- 建议：topology 补「假设清单（已验证 → 依据 / 推断 → 待验方式）+ 重开条件（触发 → 动作）」，并标注"推断项未用于拆分"。

### 观察

| # | 位置 | 观察 | 建议 |
|---|---|---|---|
| **O1** | `S5_approval_reject/evidence/01_s5_marker.py/preflight.json` | 审批短路时 `script_ok=false`、`resource_ok=false`、`avail_mb=null` 把"未评估"写成 `false`（三值塌成二值）；F40 自身主题即"超时不得写成 False" | preflight 增加 `skipped` 字段或三值枚举 |
| **O2** | `S3_stall/…/result.json` `wall_limit=8.0` | STALL 时 `wall_limit` 记 case 墙而非触发墙（stall 1.0）；触发墙只在 `time_wall.stall_s` + reason 中 | `wall_limit` 按 `wall_trigger` 取值，或加 `wall_limit_triggered` |
| **O3** | `adapter.py:680–683` | TIMEOUT/STALL 的 `exit_code=1`（taskkill 退出码）与自然 FAIL 同形 | kill 路径置 `exit_code=null` 或加 `killed:true` |
| **O4** | `adapter.py:665`（`_finalize` 仅 root 存活才 kill） | root 正常退出但后代滞留 → 计入 `orphans` 却不清理；README §6.1 只覆盖 detached | `_finalize` 对仍存活的已记录后代也执行终止（限该 PID 树），再落 orphans |
| **O5** | `adapter.py:387–408`（spawn 前无 whole 检查） | whole 墙耗尽后，排队 case 仍 spawn 再立即 TIMEOUT（`wall_actual≈0`） | spawn 前判 whole 剩余 ≤0 → `BLOCKED(whole_wall_exhausted)` 不 spawn |
| **O6** | `adapter.py:470` | `read_avail_mb()` 返回 `None` 时资源门放行（fail-open） | 未知即 `BLOCKED(resource_unverifiable)`，或至少 `resource_ok=unknown` 并落 summary |
| **O7** | `adapter.py:1129–1144` | `_scan_token_processes` 全机 cmdline token 匹配（**只读**，仅自测 S7） | README 显式声明"token 扫描只读、禁止用于终止"，防止后续被外推 |
| **O8** | `.eureka/skills/**` 三文件 mtime 2026-11-07 01:04:16–17 | 落在 F40 活动窗口内的**禁写面**；内容无 F40 引用、创建时间属 f25 | R2 前明确归因（疑 f25 并发），F40 声明"非本批写入" |
| **O9** | `spec.md:109–111` vs `README.md:47` | `--max-concurrency` 覆盖 `--parallel` 的语义未写入冻结 CLI 契约 | spec §5.1 补一行优先级 |
| **O10** | `README.md:195–203` | 自测未声明宿主前置（avail<6144 时 preflight 全 BLOCKED → 自测红，属诚实资源门而非适配器缺陷） | README §7 补"自测前置：avail ≥ 6144MB 且 psutil 可用" |
| **O11** | `adapter.py:424–438` | `finalize_error` 兜底返回 dict 但不落 `result.json`（与 §7.2"即使异常也写 result.json"在极端路径不一致） | 该分支尝试最小落盘（仅 status/reason/wall），失败则记 adapter.log |
| **O12** | `adapter.py:387–438` | 用 `try/except(BaseException)` 而非字面 `finally` | 行为等价，仅记录口径；可选改 `finally` 以对齐 spec 措辞 |
| **O13** | `adapter.py:611–616` + `306–313` | 清理期 `taskkill` 上限取 `step_timeout_s`（默认 30s）+ `proc.wait` ≤5s → `wall_actual` 含清理耗时（S2 1.9s 含 0.4s 清理）；§7.2 要求清理为"短等待" | 清理用独立上限（如 ≤5s）并单列 `cleanup_s`；`wall_actual` 记决策时刻 |

---

## 六、未独立验证项（六字段 5）

| 项 | 原因 | 当前状态 |
|---|---|---|
| **C10 真实 trial**（`python -c print('ok')` + `check_independent_set.py --check-order`） | W3 尚未执行，`trial/` 目录不存在 | `当前不可判定（待 W3）` |
| 真实 MDLT / 红队剧本经适配器运行 | 本批显式不做（checklist §二） | 不适用（已声明不替代） |
| detached / 跨用户孙进程逃逸行为 | 需构造 `DETACHED_PROCESS` 场景；不在 R1 范围 | 未验证（README §6.1 已声明为已知残余） |
| 无 `psutil` 的降级路径（S7 不可用、资源仅 ctypes） | 本机 psutil 7.2.2 在位，未卸载验证 | 未验证（README:176 已声明"不得当绿"） |
| 非 Windows 移植 | 明确 Windows-only | 不适用 |
| `--json-out` 自定义路径、`--case-id` 正常配对、`--cwd` 生效 | 只做代码走查，未实跑（实跑会产生新证据目录，超出本次"只读+审查记录"边界） | 代码可读成立，未运行验证 |
| `finalize_error` 分支（磁盘满/权限） | 难以安全构造 | 未验证（O11） |
| 预修版自测 6.893s | 落盘无该 run | 无 artifact（S7） |
| `.eureka/skills/**` 01:04 写入的归属 | 无 git 历史（V=0），内容无引用 | `当前不可判定`（O8） |

---

## 七、后续动作（六字段 6）

**R1 放行条件（已满足）**：无 HARD、无 SOFT_BLOCK、红线 0 命中 → **可进入 W3 试用**。

**W3 前必须完成（否则 R2 将累积同类问题）**：
1. **S1** 同步 `topology.md §七` / `note.md §一(2)` / `checklist.md §六` 到现状并统一三值（这是 R1 最高优先级，PR-01 已实证可重入受损）。
2. **S2** 补 `cli_help.txt` + 3 条参数错误用例（或改 C1 的证据指向）。
3. **S6** 补 2 条资源门 e2e（preflight 与运行时各一）。
4. **S4** spec §5.5 补版本变更 + 旧表述引文；变更文档 §五 回填。

**W3 执行要求（trial 叶）**：
- 只写 `test_reports/f40_test_adapter/trial/**`；不改 adapter、不改现有脚本、不接 dev/核/桥/Cherry。
- 每 case 断言：`status=PASS`、`exit_code=0`、`orphans=[]`、`wall_violation=false`、证据九件齐；`resolved_kind` 分别覆盖 `python`（`.py`）与 `exe`。
- 单次 ≤300s、无进展 30s 停、失败即停并保留 partial。

**R2（终审）必须验证**：
- S1/S2/S4/S6/S7/S8 六项 SOFT 是否关闭（逐条给实体证据，不采信自述）。
- C10 证据实体；C11 重新判；C12 重新扫写面（含 O8 归因结论）。
- 试点一次真实短脚本，确认"适配器不替代 oracle"的口径在 trial 证据中写明。

**不得**：以本 R1 放行宣称整体闭合；不得据此写 `AGENTS.md` / `current-note.md`；不得把"警示放行"表述为"通过"。

---

## 八、残余风险逐条判定

| # | 残余风险（来源） | 判定 | 理由 |
|---|---|---|---|
| 1 | detached / 跨用户孙进程逃逸 `taskkill /T`（spec:298, README:186） | **接受** | Windows 语义硬边界；已显式声明并在 `orphans` 留痕；不影响本批目的（墙与证据） |
| 2 | PID 复用导致 orphan 误报/漏报（README:187，容差 ±2s） | **接受** | 已有 `create_time` 容差；误报方向安全（宁多报） |
| 3 | 静默长 CPU 任务被判 STALL（README:188） | **接受（需使用纪律）** | 已在 README 要求写 `PROGRESS` 并允许调大 `--stall-s`；属判据口径限制 |
| 4 | 仅 Windows（spec:295） | **接受** | 与工程现状一致（win32） |
| 5 | 无 psutil 时 S7 不可用（README:176） | **接受** | 已声明"不得当绿"，符合三值诚实 |
| 6 | 适配器不是 oracle（spec:257） | **接受** | 三处一致声明，无过度宣称 |
| 7 | 现有脚本未迁移 / 无 CI 强制拦截（checklist:119–120） | **接受** | 本批显式范围外；入口纪律靠 README，真正的强制属另批 |
| 8 | `EST_CASE_MB=2048` 未标定（O-级） | **接受（建议 W3 顺带标定）** | 保守方向，不产生假绿；不产生假红（avail≥floor 时下限恒 3） |
| 9 | 清理耗时计入 `wall_actual` 且上限取 30s（O13） | **需修（低优先，可随 S6 一并改）** | 不违反"决策时刻准点"，但报告口径会误导；建议独立 `cleanup_s` + 更小清理上限 |
| 10 | whole 墙耗尽后仍 spawn（O5） | **需修（低优先）** | 浪费一次 spawn 且产生 `TIMEOUT(wall_actual≈0)` 的怪样本 |
| 11 | `.eureka/skills/**` 窗口内写入归属不明（O8） | **需人类裁决 / 需归因** | 属禁写面且无 git 历史；若无他线认领则需升级（不得沉默） |
| 12 | 预修版自测证据缺失（S7） | **需修（记录卫生）** | 断言无 artifact 支撑；不属闭合判据，但违反"不以自述当证据" |

---

## 附：本审查的复算命令（供后续审查者复现同结论）

```powershell
# 1) 哈希与行数
Get-FileHash test_reports/_harness/test_entry_adapter.py -Algorithm SHA256
python -c "t=open(r'test_reports\_harness\test_entry_adapter.py',encoding='utf-8').read().splitlines(); print(len(t), sum(1 for l in t if l.strip()))"

# 2) CLI 契约（19 参数）
python test_reports/_harness/test_entry_adapter.py --help

# 3) 红线文本检索（应全 0，taskkill 仅 1 处且带 /PID）
python -c "s=open(r'test_reports\_harness\test_entry_adapter.py',encoding='utf-8').read(); [print(p, s.count(p)) for p in ['stdout=PIPE','stderr=PIPE','subprocess.run(','taskkill','shell=True']]"

# 4) 参数错误退出码（应全 2）
python test_reports/_harness/test_entry_adapter.py --script-arg x; echo $LASTEXITCODE
python test_reports/_harness/test_entry_adapter.py --script a.py --script b.py --case-id one; echo $LASTEXITCODE

# 5) 10 case 语义复核（应 cases_checked=10, problems=[]）
#    见本文件 §二 的 python 片段（reason/wall_violation/orphans 三断言）

# 6) 状态一致性（应暴露 S1）
#    对比 topology.md:160-167 / note.md:21-25 / checklist.md:113-121 vs tasks.md:28-36
```

---

> **本文件只追加事实与判定，不修改被审对象。** R1 结论：**警示放行（无 HARD / 无 SOFT_BLOCK）**；C10（真实 trial）**当前不可判定，待 W3**；整体**不闭合**。
