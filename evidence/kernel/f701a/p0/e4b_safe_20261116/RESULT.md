# E4b 安全补丁结果与就绪声明（test artifacts only）

> 日期：2026-11-16 · 叶：E4b 安全补丁叶 → F701-a-PL
> 本目录只含测试资产：**未启动 dev、未跑任何 live、未重启共享核/桥、未改产品/public/契约/current-note/主锚**。

## 一、三值

| 项 | 三值 | 说明 |
|---|---|---|
| 安全补丁（代码 + 静态自测） | **就绪（待复核 3）** | P0-1..P0-4 + D1/D5/P2-1/P2-2 + 复核必改 1–4（含子项 ①–⑦）+ **R2-1（obs 签名剔除无条件计数）** + **R2-2（dev_lock 以 runtime_ports owner 存活参与拒绝）** 已落；12/12 案 RED/GREEN/self 经 F40 入口全 PASS；内嵌 selftest 16/16 PASS |
| E4b live | **仍冻结** | 补丁完成 ≠ 已 live 验证；待第二次独立复核 PASS 前禁止重跑 `e4b_repro*.py` / 本 runner |
| F701-a | **未闭合** | 本叶只交付补丁与静态证据 |
| R14 | **未跑** | — |

## 二、补丁文件

| 文件 | 行数 | 作用 |
|---|---|---|
| `runner/e4b_safe_runner.py` | 2236 | R2 加固副本；新增 `--phase run`（唯一 live 形态，try/finally 必清理）；obs 进度签名为纯状态量 |
| `runner/hardening.py` | 905 | 哨兵 / 资源门 / 熔断 / deadline+stall / 进度签名 / cleanup 判定 / 单 dev 锁 / 共享面 guard / detached 决策 |
| `runner/dev_watchdog_launcher.py` | 207 | dev 侧父-PID 看护；父死按精确 PID 树杀 dev（pre-kill 快照复核） |
| `selftest/run_selftest.py` | 1103 | 12 案 RED/GREEN + 器械自检（case_stall / case_dev_lock 含 R2-1 / R2-2 扩展） |
| `selftest/fake_dev.py` | 31 | 假 dev 进程树（父+子），仅静态自测 |
| `rev_r2_1/run_embedded_selftest.py` | 48 | 内嵌 `--phase selftest` 的写重定向包装（仅测试卫生） |

逐文件/行段差异 → [PATCH_DIFF.md](PATCH_DIFF.md)。

## 三、静态 selftest / 红先证（正式执行经 F40 唯一入口）

**F40 运行（R2-1 收口轮，2026-11-16 修订叶；正式执行经唯一入口）**

```
full:  run_id = 20261116T050155Z_24916
cmd  = python test_reports/_harness/test_entry_adapter.py \
         --script test_reports/f701a/p0/e4b_safe_20261116/selftest/run_selftest.py \
         --case-id e4b_safe_static_selftest_r2_1 --case-timeout-s 120 --whole-timeout-s 120 \
         --step-timeout-s 30 --stall-s 30 \
         --evidence-dir test_reports/f701a/p0/e4b_safe_20261116/rev_r2_1/f40_full_v2
result = PASS (exit 0, wall 12.941s, orphans=[], child_rss_max 126.562MB, avail_min 10711.8MB)
selftest summary = selftest/evidence/20261116T050155Z_11044/summary.json
                   overall=PASS counts={"PASS":12} wall=12.558s

embedded: run_id = 20261116T050213Z_23016
cmd  = ... --script test_reports/f701a/p0/e4b_safe_20261116/rev_r2_1/run_embedded_selftest.py \
         --case-id e4b_safe_embedded_selftest_r2_1 --case-timeout-s 120 --whole-timeout-s 120 \
         --step-timeout-s 30 --stall-s 30 --evidence-dir .../rev_r2_1/f40_embedded_v2
result = PASS (exit 0, wall 0.528s, orphans=[], selftest checks 16/16 PASS)

F40 adapter --self-test: 20261116T045728Z_20612 → SELF_TEST_ALL_PASSED=True (S1–S12, 9.653s)
```

> 前序 PASS 轮次（同轮 preflight/boot reason 文案微调前）：`20261116T045640Z_19140`（12/12）、
> `20261116T045716Z_22556`（内嵌 16/16）；复核 1 修订后：`20261116T043750Z_26188`（12/12）、
> `20261116T043803Z_24820`（内嵌 13/13）；更早 `20261116T043332Z_24104`、`20261116T041300Z_21116`。
> **诚实记录**：同日 12:05:01 的首次 F40 运行被适配器判 `BLOCKED(resource_avail_low)`
> （运行期 avail 实测跌到 6126.6MB < 6144 门限，证据保留在
> `selftest/f40_run/adapter.log` 与上一轮 case 目录中）。**未下调任何门限绕过**；
> 待系统 avail 恢复（≥ 6.3GB）后重跑，最终 PASS。

**逐案 RED / GREEN（原文见 `selftest/evidence/20261116T043750Z_18640/summary.json`）**

| # | 案 | RED（反事实必红） | GREEN（加固后通过） | 器械自检 |
|---|---|---|---|---|
| 1 | parent_death_watchdog | legacy detached dev 在父进程被杀 4s 后仍活 → `AssertionError: legacy detach survived parent` | **9 条承重断言**：root ≤12s 消失、孙进程消失、watchdog `parent_dead=true`/`exit_reason=parent_dead`、`killed[0]`=root `/T` 且 ok、pre-kill 记录含 root+child、`dev_pids_after=[]`、事后无 pre-kill pid 存活、sentinel source=watchdog_launcher | 假树 2 层实测存活 + pre-kill 记录 |
| 2 | sentinel_preflight | legacy 预检放行「哨兵无 cleanup」→ AssertionError | 无 cleanup → `prev_uncleaned_dev_alive`；cleanup 更新更晚 → 放行 | 哨兵文件确已写、dev pid 实测存活 |
| 3 | resource_gate | legacy 门放行 avail=7000 / 看不见 dev 树 / **None 输入 fail-open** → AssertionError | 7000 → `BLOCKED(resource_avail_below_8192)`；2500 → `dev_tree_rss_high`；**None → `*_unmeasurable`（fail-closed）**；8192 边界 true/false/false | 实测 dev 树 4 pid / 40.2MB |
| 4 | http_breaker | legacy 1s/15s/cap16 模型：15–16 并发、无熔断 → AssertionError | 6 连超时 → `BLOCKED(api_hung)`、并发≤2、streak 6；5 连不停；慢探针并发=2；**队列有界（maxsize=并发×4）** | 探针实际启动数 >0、并发计数实测 |
| 5 | cleanup_mandatory | legacy 把无 cleanup 的 PASS 计为完成 → AssertionError | 缺 cleanup.json → 拒绝完成；kill 抛异常仍写 cleanup.json、`cleanup_ok=false`；成功路径 `cleanup_ok=true` | 清理文件存在性观测真实执行 |
| 6 | deadline_stall | **同 key 40s 零进展**旧语义（无条件刷新）**+ 原始样本计数签名 42s 零进展** → 均不 STALL → AssertionError（实测 `unconditional_refresh=None raw_sample_counter=None`，CF1b 由 residual 升为 RED） | 同 key 40s → 30s 必 `stall_no_progress`；**状态签名 42s 零进展 → 30.0s 必 STALL（distinct_states=1）**；eval 成功 / 日志写 / DOM 变化 / HTTP 状态变化均刷新，重复 timeout **不**刷新；Deadline 有界 | 时钟确已推进；签名 6 字段、在列表增长下稳定、能识别 HTTP 变化 |
| 7 | single_dev_lock | legacy 无锁、允许双开 → AssertionError | 存活 owner 占锁 → `dev_lock_held`（含 owner_offset / runtime_ports_path）；owner 死后可获取；**R2-2：无锁但 runtime_ports.pid 存活 → `runtime_ports_owner_alive`**；锁记录 `runtime_ports_dev-57.json` 口径 | 锁文件存在、holder 实测存活、rt owner sleeper 实测存活 |
| 8 | shared_owner_guard | legacy 变更不告警 + **采样异常 fail-open** → AssertionError | owner 变更 → `shared_owner_changed`；不变 → ok；**`_error` → `shared_owner_unobservable`（NOT ok）** | before/after 输入实测不同 |
| 9 | sentinel_self_ignore | 无 ignore 时「自己的哨兵」也被判 prev_uncleaned → AssertionError | 忽略本进程 runner_pid → 放行；上一轮哨兵（他 pid 存活）→ `prev_uncleaned_dev_alive` | 哨兵文件与 dev pid 实测存活 |
| 10 | resource_samples | legacy 把 boot/observe 样本写进 `resources_obs.json`，`resources.json` 只有 preflight 一条 → AssertionError | `append_resource_sample` 追加 2 条 → samples=3、phase=observe、status=BLOCKED | baseline 文件确已写 |
| 11 | sentinel_stop_close | legacy close→stop 顺序下写线程 0.05s 内重建 sentinel → AssertionError | stop→close 后 0.3s 无重建，归档 `.closed` | writer 实测写入 |
| 12 | detached_phase_refused | legacy `--allow-detached-phases` 放行 detached boot → AssertionError | boot/panel_observe 一律 `BLOCKED(detached_phase_not_permitted_use_--phase_run)`；flag 仅 `WARNING: ... REFUSED`、`allow_flag_ignored=true`；`run` 放行 | 纯决策函数（无进程） |

**汇总**：`overall=PASS`，`counts={"PASS":12}`，`wall=12.558s`；内嵌 `--phase selftest` 16/16 PASS。

## 四、不能静态验证的部分（列明）

1. **真实 dev 启动链**：`start_dev.py → electron → bridge` 的实际 PID 树形态、boot 时长、
   真实 `dev_tree_rss_mb` 量级（基线 627MB 目标 → 2048 门）只能由 live 验证。
   本补丁只证明「门与看护逻辑正确 + 能看见任意多级进程树」，不证明真实 dev 树在上述阈值下行为。
2. **真实 hung API**：熔断用等价探针（5s 超时返回）证明，未对真实挂死 API 做注入。
3. **真实断电 / 硬复位**：父死看护用「精确 kill 父进程」模拟；OS 掉电时看护者能否抢到写盘/杀进程
   不可静态保证（这正是「不可归因」事故的边界）。
4. **共享桥归属**：`launcher` 不带 `/T` 的清理路径未在真实「桥为本实例子进程」场景实测
   （本补丁对桥只做 owner 前后对账 + 拒绝连带）。
5. **F40 适配器侧 dev 树资源门**：本补丁在 runner 侧产出 `dev_tree_rss_mb`；适配器自身
   `resources.json` 的镜像采样（P0-3 后半）尚未改，属后续批次。
6. **RSS/阈值标定**：8192/2048/5s/2/6 取自人类指令（P0-1..P0-4）与本机既有事实，
   未做本轮独立底噪标定（静态测试无真实负载可标）。
7. **D1 stall 真实触发窗口**：静态层以可控时钟证明「同 key 30s 必红 / 变化刷新 / boot 循环接入」；
   R2-1 后**观测窗 30s 可达性**也由静态证明（状态签名零进展 → 30.0s STALL，原始样本计数旧签名 → 不 STALL）；
   真实 boot 停滞 30s、观测窗无进展 30s 的端到端触发仍只能由 live / 真实故障注入验证（E4b live 冻结中）。

## 五、边界遵守（自证）

- 未起 dev / 未跑 live / 未重启共享面：本叶只 spawn 了 `python -c time.sleep` 假进程，
  全部在 case 内按精确 PID `taskkill /PID <exact> /T|/F` 清理；F40 `orphans.json` = `[]`
  （`rev_r2_1/f40_full_v2` 与 `rev_r2_1/f40_embedded_v2` 均为空）。
- 未按名杀；未触碰 4096/8770/23333 owner（静态 case 用合成快照，未做真实杀）；
  `test_reports/runtime_ports_dev-57.json` 未被读取以外的方式触碰（mtime 仍为 11:27:49）。
- 未改 `e4b_repro*.py` 原文件、未改产品/`public/**`/`.eureka/**`/`current-note.md`/主锚。
- 写面仅 `test_reports/f701a/p0/e4b_safe_20261116/**`；对象目录 `run/e4b/**` mtime 未变
  （`run_result.json` 12:09:42、`selftest/selftest.json` 12:38:03，内嵌自测经写重定向包装）。
- 时间墙：每案 ≤45s、整轮 ≤120s（F40 本轮 wall 12.941s / 0.528s）；RSS < 1GB（child_rss_max 126.6MB）；
  F40 墙 120/120/30/30，`wall_violation=false`；F40 适配器自测 S1–S12 全过（9.653s）。

## 六、后续（交 PL / 独立复核）

1. **第三次独立复核（复核 3）**：复核 2 的唯一必改残留 **R2-1** 已修（obs 签名剔除无条件计数），可选 **R2-2** 已做；
   请按 `verify_20261116_r2/VERIFY_REPORT_R2_20261116.md` §5 残留项逐条复验。复核 PASS 前 E4b live 保持冻结。
2. 复核通过后若恢复 live：唯一入口 = F40 + `--phase run`（单个 case），
   case 墙需按 `--approved-overrun` 审批（obs 120s + boot 90s + 余量 > 120s）。
3. P0-3 适配器侧镜像、P1-3 日志上限另批。

## 七、复核必改项处置索引（逐条 before→after 见 PATCH_DIFF §9）

| 复核项 | 处置 | 主要落点 |
|---|---|---|
| 1 StallGuard 语义 | 已修（签名变化才刷新）；**R2-1：obs 签名剔除无条件计数，改纯状态签名** | `hardening.StallGuard:613-652`；`hardening.obs_progress_signature:688-719`；`e4b_safe_runner.py:836-848,1693-1706`；`run_selftest.py:case_stall` |
| 2 case-1 GREEN 承重 | 已补 9 条断言 | `run_selftest.py:case_parent_death green_fn` |
| 3 9500/8192 统一 | 已统一 8192（docstring/内嵌/文档） | `e4b_safe_runner.py:378-380,519-522`；`hardening.boot_precondition_ok:376`；`PATCH_DIFF §3/§9` |
| 4① detached 旁路 | 已拒绝（flag 仅强告警） | `hardening.detached_phase_decision:664`；`runner:2099-2120` |
| 4② watchdog | 已先取树再杀 + pre-kill 复核 | `dev_watchdog_launcher.py:52-75,186-190` |
| 4③ resources 采样 | 已接线（boot/observe 追加） | `hardening.append_resource_sample:381`；`runner:848,1637` |
| 4④ sentinel 顺序 | 已改为 stop→close | `runner:2008,2074` |
| 4⑤ fail-closed | 已改 | `hardening.resource_gate:348`；`hardening.shared_owner_snapshot/guard:177,187` |
| 4⑥ 队列有界 | 已改 | `hardening.CircuitBreakerProbe._q/_spawn:433-434,495` |
| 4⑦ dev_lock 口径 | 已按 runtime_ports_dev-57 登记；**R2-2：runtime_ports.pid 存活参与拒绝** | `hardening.dev_lock_conflict:828-853`；`hardening.acquire_dev_lock:855`；`runner:726`；`run_selftest.py:case_dev_lock` |
| **R2-1（复核 2 必改）** | **已修**：obs 进度签名 = `last_http_state / http_timeout_active / log_last_write / last_eval_ok_ts / dom_hash / panel_open`，无条件计数全剔除；CF1b 升为 RED，GREEN 30s 必 STALL | `hardening.http_state_tag:655`、`dom_state_hash:673`、`obs_progress_signature:688-719`；`runner:1693-1706`；`run_selftest.py:case_stall` |
| **R2-2（复核 2 低/可选）** | **已做**：无锁但 rt owner 存活 → `runtime_ports_owner_alive`（纯判定 + 端到端佐证） | `hardening.dev_lock_conflict:828-853`；`acquire_dev_lock:855`；`runner:phase_selftest (15)`；`run_selftest.py:case_dev_lock` |
