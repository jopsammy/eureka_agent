# E4b 安全补丁独立复核报告（静态层 · 只读 + 静态 selftest）

> 复核叶：E4b 安全补丁独立复核叶（fresh，向 F701-a-PL 汇报）· 日期 2026-11-16
> 方法：G0-zero-mask-meta-discipline-ritual（叶角色，逐节点召回）→ popper-sword 骨架 + popper-sword-coding
> 边界：**未起 dev / 未跑 live / 未重启共享核桥 / 未杀任何进程 / 未改被核文件**；写面仅 `verify_20261116/**`
> 对端：作出「安全补丁已完成」声明的一方（其自述不采信）；对象代码按确定性机制勘察

## 0. 结论

**安全补丁 = 部分采信（静态层）。**

- 采信：P0-1（主路径）/ P0-2 / P0-3（门与测量）/ P0-4 / D5 / 单 dev 锁 / 共享面快照。
- **不采信**：D1 的「30s 无进展 → STALL」判据——在真实循环里**恒不触发**（实测 40s 零进展无 STALL，见 §6）。
- **不采信（承重性）**：selftest case-1 的 GREEN 不承重——父死看护失效时该用例仍会 PASS（见 §7）。
- 限定：真实 dev 树形态、真实 hung API、掉电式父死均**未**验证（静态层边界）。

## 1. P0-1 父死看护

| 子项 | 判定 | 证据 |
|---|---|---|
| PID+create_time 防 PID 复用 | 通过 | `runner/dev_watchdog_launcher.py:150-154`（`abs(ct-parent_ct)>2.0` 即判父亡） |
| 精确树终止、无按名 | 通过 | `dev_watchdog_launcher.py:37-64`（`taskkill /PID <exact> /T /F`；无进程名匹配）；`e4b_safe_runner.py:1928-1950`（root `/T` → 记录后代逐个 `/F` → launcher **不带 `/T`**） |
| runner finally/异常路径清理 | 通过 | `e4b_safe_runner.py:2065-2086`（try/finally 必调 `phase_cleanup`）；`phase_cleanup` 内 kill 失败也继续 |
| atexit/信号路径 | **有保留** | 全文无 `atexit` / `signal`：硬 kill 场景由 watchdog + sentinel 兜底（设计如此），但 magic kill 后**无 cleanup.json**（下一轮 preflight 会 BLOCK，属 fail-closed） |
| `--phase boot/panel_observe` 拒绝 | 通过（有旁路） | 拒绝逻辑 `:2106-2114`；实测 `run/e4b/run_result.json` = `BLOCKED(detached_phase_not_permitted_use_--phase_run)`；**但** `:2097-2098` 提供 `--allow-detached-phases` 旁路，与该文件 docstring「唯一支持形态 = --phase run」不符 |
| 残余清理逻辑 | **有缺陷** | `dev_watchdog_launcher.py:62` 在 root 已死后才 `pids_in_tree(root_pid)` → 必为空，所谓「残余 pid 逐个精确清理」在正常路径是 **no-op**；`:174 dev_pids_after` 同理**恒 `[]`**，不能作为「无残留」证据 |

## 2. P0-2 崩溃哨兵

| 子项 | 判定 | 证据 |
|---|---|---|
| 每 1s 写 sentinel.json | 通过 | `runner/hardening.py:227-267`（`interval_s=1.0`）；启动 `e4b_safe_runner.py:166-172`、`:2032` |
| 字段齐（ts/runner pid/dev pids/avail/tree rss） | 通过 | `hardening.py:204-224`（含 `runner_create_time`） |
| preflight 拒绝「无 cleanup」 | 通过 | `hardening.py:270-311`；接入 `e4b_safe_runner.py:603-620`、boot 二次校验 `:728-737` |
| 排除自身 pid | 通过 | `hardening.py:292` + `e4b_safe_runner.py:605/730`；case 9 GREEN 覆盖 |
| cleanup 更晚正确放行 | 通过 | `hardening.py:300`（`ts <= cleaned_at+grace and not alive`） |
| PID 复用假放行 | **有保留** | `:292` 仅按 `runner_pid` 相等跳过；旧 runner PID 被复用时会跳过真实未清场哨兵（概率极低，方向为 fail-open） |
| 关闭顺序 | **有保留** | `phase_cleanup` 先 `close_sentinel`（`:2006`），`_run_all_phases` 之后才 `stop_sentinel`（`:2071`）→ stop 之前写线程可能在 `.closed` 后**重建 sentinel.json**；仅靠 `grace_s=2.0` 侥幸放行 |

## 3. P0-3 资源门

| 子项 | 判定 | 证据 |
|---|---|---|
| 含全部后代 | 通过 | `hardening.py:96-108`（`children(recursive=True)`）/ `:119-139`（去重求和） |
| floors 8192 / 2048 | 通过 | `hardening.py:30-31`；`e4b_safe_runner.py:78-80` |
| preflight / boot / 观测都判 | 通过 | preflight `:629-632`；boot `:755-768` + `gate_now("boot_wait")` `:859`；观测每 10s `:1630-1646` |
| resources.json 真写字段 | **部分** | preflight `:664-676` 写全；boot 字段落 `boot.json`（`:923-942`）；观测字段落 **`resources_obs.json`**（`:1800-1806`），**不是** `resources.json`；`_append_resource_sample`（`:194`）**定义未调用（死代码）** |
| 测量不可用 | **有保留（fail-open）** | `resource_gate(None, rss)` 跳过 avail 检查（`hardening.py:338`）；`tree_rss=None` 同样跳过（`:342`）；psutil 缺失时 `tree_rss_mb` 返回 `0.0` |

## 4. P0-4 HTTP 熔断

| 子项 | 判定 | 证据 |
|---|---|---|
| ≤2 并发 / 5s / 连续 6 次 | 通过 | `hardening.py:33-35`；`e4b_safe_runner.py:82-97`（pre-http 与观测窗同用） |
| 熔断实现 | 通过 | `hardening.py:362-511`（worker 数 = 并发上限，结构性 ≤2；`:402-406` streak≥6 → `stopped` + `BLOCKED(api_hung)`） |
| 彻底移除 1s/16×15s | 通过 | 活路径无 15s/cap16；仅测试反事实模型 `hardening.py:514`、`e4b_safe_runner.py:448` |
| 触发 → `BLOCKED(api_hung)` | 通过 | `e4b_safe_runner.py:1647-1653`、`:1708-1709`（写入 `resource_block`） |
| 队列有界 | **不实** | `hardening.py:380` `queue.Queue()` 无 maxsize——PATCH_DIFF §4「有界队列」不成立（靠 2s cadence 隐式限流） |
| 触发延迟 | 有保留 | 熔断检查嵌在「每 10s 资源采样」块内（`:1630-1653`）→ 最长 ~10s 才被主循环捕获 |

## 5. D1 / D5

**D5（cleanup 强制）：通过**
- `cleanup.json` 在 `phase_cleanup` 内主路径必写（`:2004-2005`），kill 抛异常也写（`hardening.py:617-635`）。
- 缺失 → `cleanup_ok=false` 且 PASS 降 FAIL、返回码 3（`e4b_safe_runner.py:2076, 2081-2084`）。
- 清理等待有界 25s（`:1952-1960`）。
- 保留：`phase_cleanup` 若在 `:2004` 之前抛错（如 `read_state()` 解析失败），cleanup.json 不写；但完成门仍判 `cleanup_ok=false`，不会假闭合。

**D1（deadline + 30s stall）：不通过（stall 判据失效）**
- `hardening.py:562-566`：`beat()` **无条件** `self.last = clock()`，`key` 只被记录、不参与判定。
- 两个真实调用点**每轮都 beat**：boot `e4b_safe_runner.py:857-858`（每 2s）、观测 `:1616-1620`（每 0.2s）。
- ⇒ `silent_for()` 永不达 30s，`check()` 永不触发。**实测见 §6。**
- 有界性不受影响（obs_deadline 120s / hard_deadline 210s 仍在），但**声明的 30s 无进展早停并不存在**。
- 附：`spawn_stall`（`:823, :836`）在 20s 循环内不可达（死判据）。

## 6. StallGuard 失效的独立实证（静态、无 dev）

```
ini  hardening.StallGuard(30.0, clock=fake)
for 200 iters (40s):  g.beat(key=(不变量签名)); g.check()
→ raised = None, silent_for = 0.2s         # 40s 零进展，无 STALL
control: 完全不 beat，时钟 +30.5s → raised = stall_no_progress:30.0s
```
=> 判据只在「循环停止调用 beat」时有效；**对「循环在跑但毫无进展」这一目标场景无效**。
selftest case-6（`selftest/run_selftest.py:560-571`）恰好只测「不 beat」形态 → 无法暴露该缺陷（覆盖盲区）。

## 7. 独立重跑 selftest（F40 唯一入口）

- 命令：`python test_reports/_harness/test_entry_adapter.py --script <verify copy>/rerun/selftest/run_selftest.py --case-id e4b_safe_static_selftest --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 --evidence-dir .../verify_20261116/f40_run`
- 采用 **byte-identical 副本**（5 文件 sha256 与原件一致）复跑，**未写对象目录**。
- 结果：`run_id=20261116T041849Z_19040`，adapter **PASS**，exit 0，wall **11.35s**，counts `{PASS:1}`，`orphans=[]`，`child_rss_max=124.5MB`，`avail_min=12236.5MB`，`wall_violation=false`。
- selftest 内部：`overall=PASS`，`counts={"PASS":9}`，`wall=11.148s`，`self_rss=24.0MB`。
- 每案：red_ok=True / green_ok=True / self_ok=True（9/9）。

**RED 可红性审计（是否真红、有无恒真）**

| 案 | RED 载体 | 判定 |
|---|---|---|
| 1 parent_death | 真实 legacy detached 行为（父杀 4s 后仍活） | **强红** |
| 2 sentinel | `legacy_sentinel_verdict`（真实 legacy 函数） | 强红 |
| 3 resource_gate | `legacy_resource_gate`（真实 legacy 函数） | 强红 |
| 4 http_breaker | `simulate_legacy_http`（**手写常量模型**，`breaker_tripped` 硬编码 False） | **恒红**（只证明断言有假分支，不证明 legacy 码坏） |
| 5 cleanup | `legacy_finalize/legacy_completion_allowed`（真实） | 强红 |
| 6 deadline_stall | `simulate_legacy_loop`（**手写常量模型**） | **恒红** + 覆盖盲区（见 §6） |
| 7 single_dev_lock | `legacy_lock_check`（常量 return True） | 恒红 |
| 8 shared_owner_guard | `legacy_shared_owner_guard`（常量 return ok） | 恒红 |
| 9 sentinel_self_ignore | 用 hardened 函数自身做反事实 | 弱（非「旧行为必红」） |

**case-1 GREEN 不承重（关键）**：`selftest/run_selftest.py:283-287` 只把 `root_gone_within_12s / child_gone / watchdog_parent_dead / exit_reason / killed` 放进 `detail` **返回**，`green_fn` 内**无任何对应断言**。⇒ 若 P0-1 全面失效，该案仍 PASS。
本轮实测该行为确实发生（`parent_death_watchdog/green/watchdog.json`：`parent_dead=true`、`exit_reason=parent_dead`、`killed[0].ok=true`、`dev_pids_after=[]`、`sentinel_source=watchdog_launcher`）——**行为成立，但判据不成立**。

## 8. 锁 / 共享面

- 单 dev 锁：`hardening.py:660-684`（`dev_lock.json` 含 owner pid + create_time；存活 owner → `dev_lock_held`）；接入 `e4b_safe_runner.py:740-747`；case-7 RED/GREEN 均成立 → **通过**。
  - 保留：锁在**固定 `BASE`**（`:56`），故只约束「同一 runner」并发；未按崩溃检讨 P2-1 的 `runtime_ports_dev-57.json` 口径判定（改由端口占位 + `instance_db` 门兜底，`:623/:633`）。
- 共享面 4096/8770/23333 前后快照：`e4b_safe_runner.py:719`（before）、`:921`（boot after，变更即 `BLOCKED(shared_owner_changed)`）、`:1962-1963`（cleanup after，变更即 `cleanup_ok=false`）；`hardening.py:177-191` → **通过**。
  - 保留：`listening()` 捕获异常返回 `{"_error":...}` 时，各端口映射为空列表 → before==after==[] → guard **ok（fail-open）**（`hardening.py:161-174, 186-189`）。

## 9. 原文件未改（sha / mtime）

| 文件 | mtime | size | sha256 | 对照 |
|---|---|---|---|---|
| `e4b_repro2.py` | 2026-11-16 11:27:00.891 | 78,623 | `26B2EF8D96F7B9B5…` | CRASH_REVIEW:58 记 11:27:00.891 → **一致** |
| `e4b_repro.py` | 2026-11-16 11:19:19.787 | 66,524 | `85F9A7B1D424FA41…` | 落在 R0 作业窗内（检讨书未单列该文件 mtime） |

- R2 `cleanup.json` 仍 **不存在**（`Test-Path=False`）→ 与检讨书「未清理」一致。
- 关键证据 mtime 全部与 CRASH_REVIEW §2.1 引用一致：R2 `preflight.json` 11:27:29.006 / `boot_precondition.json` 11:27:30.067 / `result.json` 11:28:43.697 / `http_samples_pre.json` 11:28:57.767；R0 `preflight.json` 11:15:20.361 / `cleanup.json` 11:19:58.358。
- **不一致项（非补丁所致，报 PL）**：R2 `off/dev/dev57_stdout.log` 现为 **11:29:22.137 / 2,823,265 B**，而 CRASH_REVIEW:66 记 **11:29:58.159 / 2,823,416 B**（检讨书 §三又不写 11:29:22）。该文件 mtime 远早于补丁作业时段（11:55+）→ 无法由补丁造成；结论：检讨书该行口径**当前不可判定**，其「上界 11:29:58」不可由文件复现（实际 11:29:22）。
- 检讨书**未登记 sha** ⇒ 无法做 sha 级「与检讨记录一致」核对，只能 mtime/size 级。

## 10. 其他代码/文档一致性缺陷

1. `e4b_safe_runner.py:392-394`：`boot_precondition_ok` docstring 与内嵌 selftest `:532-537` 仍按 **9500MB** 写，实际常量为 **8192**（`:79`）→ `--phase selftest` 的 `RED_precondition_9499_9_blocks_boot` 现在**必然 FAIL**（9499.9 ≥ 8192 判 True）。同时 PATCH_DIFF §3「再 9500 前置门」**并不存在**——相对 R2 的 9500 实际被**放宽**为 8192。
2. `hardening.py:380` 队列无界；PATCH_DIFF §4「有界队列」不实。
3. `e4b_safe_runner.py:194` `_append_resource_sample` 死代码；观测期资源字段落 `resources_obs.json`，与 PATCH_DIFF §3「resources.json …（preflight/boot/obs）」不符。
4. `--allow-detached-phases` 旁路（`:2097-2098`）重新打开 detached 单 phase（该模式不启 sentinel、无 finally cleanup）。

## 11. 必改项与严重级别

| # | 项 | 级别 | 落点 |
|---|---|---|---|
| 1 | StallGuard 语义：仅在 **progress 签名变化**时刷新时钟（`silent_for` 以 last-change 计），两处调用点同步；补「同 key beat 30s 必红」RED | **中-高** | `hardening.py:552-574`；`e4b_safe_runner.py:857, 1616` |
| 2 | case-1 GREEN 补断言（root/child 消失、`parent_dead`、`exit_reason`、`killed.ok`、pre-kill 记录 vs 事后存活） | **中** | `selftest/run_selftest.py:270-294` |
| 3 | 9500/8192 口径统一（恢复 9500 前置门，或更正 PATCH_DIFF + docstring + 内嵌 selftest(10)） | **中** | `e4b_safe_runner.py:79, 392-394, 532-537`；`PATCH_DIFF.md §3` |
| 4 | 关闭/加固 `--allow-detached-phases`（旁路内亦起 sentinel + finally cleanup） | 低-中 | `e4b_safe_runner.py:2097-2106` |
| 5 | watchdog：先取树再杀；`dev_pids_after` 改用 pre-kill 记录的存活复核 | 低-中 | `dev_watchdog_launcher.py:52-64, 174` |
| 6 | `resources.json` 运行期采样接线（或删死代码并改文档） | 低 | `e4b_safe_runner.py:194`；`PATCH_DIFF.md §3` |
| 7 | sentinel 先 `stop_sentinel` 再 `close_sentinel`（去掉对 2s grace 的依赖） | 低 | `e4b_safe_runner.py:2006, 2071` |
| 8 | 显式 fail-closed：`resource_gate(None)`→`UNDECIDABLE/BLOCKED`；共享面采样异常→不判 ok | 低 | `hardening.py:334-348, 161-191` |

## 12. 边界声明（自证）

- **未起 dev、未跑任何 live、未重启共享核/桥、未杀任何非自测进程**；仅只读采样（`Get-CimInstance`/文件 stat）+ F40 静态 selftest（其内部假 sleeper 由用例按精确 PID 自清，adapter `orphans=[]`）。
- 未写对象目录：selftest 复跑用 byte-identical 副本（5 文件 sha256 相同）；对象 `selftest/latest_summary.json` 仍为 12:13:11。
- 未改 `e4b_repro*.py`（sha/mtime 见 §9）、`public/**`、产品代码、`current-note`、主锚。
- 写面仅 `test_reports/f701a/p0/e4b_safe_20261116/verify_20261116/**`。
- **E4b live 仍需 PL 放行；F701-a 未闭合；R14 未跑。**
