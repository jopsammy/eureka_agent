# f36 · B2 · W2 执行报告（看护本体 + lease 唯一写方）

> 执行叶：W2（f36 B2）。**不声称闭合**；本报告只覆盖 W2 写面与 W2 单元证据。
> 依据：`ledger/D15_canonical_lease_ports.md`、`ledger/B0_design.md` §4.2~§4.9、
> `topology.md` W2 行、`tasks.md` B2、`checklist.md` A-01~A-06/A-17~A-22。
> 时间：2026-10-20。

## 一、改动文件（严格限定在 W2 写面）

| 文件 | 性质 | 说明 |
|---|---|---|
| `modules/模块0_核适配层/kernel_guardian.py` | 新增 | 看护本体：跨进程锁、lease 唯一写方、heartbeat、所有权谓词、全区间收养、升序首个空闲回退、42 次有界重试、周期二核检测、status/stop |
| `modules/模块0_核适配层/u0_kernel_standalone.py` | 新增 | 全脱离 launcher：`DETACHED_PROCESS \| CREATE_NEW_PROCESS_GROUP \| CREATE_NO_WINDOW` + stdin DEVNULL + std 落文件 + close_fds + pidfile/launch 锁单实例 + 秒退 |
| `modules/模块0_核适配层/test_u0_kernel_guardian.py` | 新增 | 32 个单元测试；fake spawn / health / port scan / ownership / clock / lock；**不触真实 4096/8770、不启真实核** |
| `test_reports/f36/w2/**` | 证据 | 本报告 + pytest 日志 + 红先证 + 器械自检 |

未修改：`public/**`、`bridge_guardian.py`、`start_dev.py`、cherry、opencode、桥文件、`runtime_ports.json`。
未执行：git commit、真实核/桥启停、真实端口绑定。

## 二、核心行为

1. **lease 唯一权威**：`kernel_instance.json`（`kind:"kernel_lease"`，`leaseSchemaRev:"1.0.0"`，
   W2 冻结临时契约）由 guard 原子写（`.tmp` → `os.replace`）；字段含
   `schemaVersion / kind / leaseId / leaseSchemaRev / guardPid / pid / kernelPid /
   canonicalPort / actualPort / startedAt / configHash / fallback{used,reason,from} /
   state / adopted / asOf / generation / guardSeq / anomaly`。
   `pid` 为 D15 规范字段，`kernelPid` 为本次任务要求的同值别名（两者始终相等）。
   本 WP **不写** `runtime_ports.json`。
2. **canonical 优先**：4096 空闲 → 绑 4096，`fallback.used=false`。
3. **确定性回退**：仅 canonical 被**非本工程进程**占用时，按 4096→4115 **升序取首个空闲**
   （4097 空闲即 4097；4097 也被占则 4098），`fallback.reason=canonical_occupied_by_non_kernel`、
   `fallback.from=4096`。
4. **所有权谓词操作化**（B0 §4.9）：F1 `exe()`（psutil + ctypes 兜底）、F2 配置根
   （出生证 / cmdline / lease 三源）、F3 `create_time` vs 出生证 `createdAtMs`（±2s）；
   按 §4.9.3 矩阵归并：`ours / foreign_kernel / non_kernel / undecidable`。
   F1 负向与 F3 负向（PID 复用）决定性否决；F2 单独为负不否决；全不可得 / 仅单字段正向
   ⇒ `undecidable`（fail-closed，不 spawn、不收养）。
5. **全区间收养（W-1）**：guard 重启 + lease 丢失时，逐口探测 4096→4115；发现本工程核
   （含回退口）且健康 ⇒ 收养（`adopted=true`、新 `leaseId`），**不 spawn 第二核**；
   本工程核存在但 healthz 失败 ⇒ `fail_loud`（不劫持、不 spawn）；多个本工程核 ⇒
   `multi_kernel_anomaly`（不杀、不收养、不改 lease）；canonical 占用者不可判定 ⇒
   `undecidable` 红信号；全区间无空闲 ⇒ `fail_loud`。
6. **D5 42 次有界**：前 5 次严格 `[0,2,5,10,30]` 秒（不指数、不重算）+ 后 37 次每 300s；
   耗尽 ⇒ `state=quiesced` + 每 poll 持续 `quiesced_alert`；连续健康 600s 计数归零。
7. **判死/重起**：连续 3 次 healthz 失败才 respawn（`/api/health` 200，不是端口 LISTENING）；
   核缺失期间 lease 显式降级为 `state=degraded`（消费方不应再看到 ready）；`lease.pid` 必须
   仍存活且（可获取时）与端口 owner 一致，否则按陈旧回收。精确单 PID；仅当 2s 后同一已核验
   PID 仍占同口才受控 `/T`（D10=B），`--stop` 不 `/T`。
8. **周期二核检测（O-8）**：持有效 lease 时每 12 poll（默认 5s ⇒ ≈60s）单次 `netstat -ano`
   （deadline ≤1s，TCP/TCPv6 去重）；`owner != lease.pid` 且判为 ours ⇒
   `multi_kernel_anomaly`（**不杀/不收养/不改 lease**）；不可判定 ⇒ WARN
   `undecidable_owner`；非本工程 ⇒ 仅记录。
9. **launcher 全脱离/无窗**：三旗标或运算 + `stdin=DEVNULL` + stdout/stderr 文件 +
   `close_fds=True`；guard pidfile + launcher 短锁双保险；已有活 guard ⇒ exit 3；秒退。
   guard 自身日志（`kernel_guardian_stdout/stderr.log`）与核日志（`kernel_stdout/stderr.log`）
   分文件；launcher 向 guard 环境固化 `PYTHONPATH=<modules>`、`PYTHONUTF8=1`、
   `PYTHONIOENCODING=utf-8`（中文模块名/路径稳定解码）。
10. **资源护栏**：spawn 前 avail ≥ 6144MB；guard RSS > 1024MB 停手；所有循环有界 /
    deadline；容器化测试无真实端口。
11. **人类恢复（D5）**：launcher / guard 的 `--reset` 写 `kernel_reset.request`；
    guard 下一 poll 消费该文件、清零 42 次预算并重新做启动决策（不杀 guard/核）；
    也可 `--restart`（先停再起）。

## 三、测试命令与精确计数

```powershell
# 1) 主单元测试
python -m pytest "D:\eureka_agent\modules\模块0_核适配层\test_u0_kernel_guardian.py" -q --tb=short
# 结果：32 passed in 1.0s（32 collected / 32 passed / 0 failed）

# 2) 逐用例日志（证据）
python -m pytest "D:\eureka_agent\modules\模块0_核适配层\test_u0_kernel_guardian.py" -v --tb=short
# 结果：32 passed（见 pytest_verbose.log）

# 3) 红先证（3 条关键判据 × RED/GREEN 两跑）
python "D:\eureka_agent\test_reports\f36\w2\red_first_proof.py"
# 结果：ALL OK = True（canonical_first / non_kernel_fallback / d5_42_quiesce）

# 4) 器械自检（含 CLI --status 冒烟）
python "D:\eureka_agent\test_reports\f36\w2\selfcheck.py"
# 结果：SELFCHECK OK = True

# 人类恢复（不杀 guard/核；guard 下一 poll 消费）
python -m 模块0_核适配层.u0_kernel_standalone --reset

# 5) 只读回归（桥未改，验证既有点未被影响）
python -m pytest "D:\eureka_agent\modules\模块0_核适配层\test_u0_bridge_standalone.py" -q --tb=short
# 结果：13 passed in 23.35s

# 6) 邻接回归（核重锚既有测试，未改其实现）
python -m pytest "D:\eureka_agent\modules\模块0_核适配层\test_u0_kernel_reanchor.py" -q --tb=short
# 结果：7 passed in 0.34s
```

覆盖映射（A 组 W2 相关）：

| 用例 | 覆盖 |
|---|---|
| `test_A01_env_sanitize` | 实例偏移族剔除 / 核口与 config 强制 |
| `test_A02_lease_atomic_and_corruption` | lease 原子写、损坏不伪造、字段集 |
| `test_A19_ownership_matrix` / `_row4_row6` | §4.9 三态矩阵（1/3/4/5/6/7/10/11/12 行） |
| `test_A15_canonical_first` | 4096 优先、fallback.used=false |
| `test_A16_non_kernel_occupant_fallback` | 非核占用 → 4097 + reason |
| `test_A16_first_free_is_ascending_not_plus_one` | 4096/4097 均占 → 4098（首个空闲，不是 +1） |
| `test_A16_foreign_kernel_occupant_is_not_adopted` | 外来核不收养 |
| `test_A17_stale_lease_reclaimed` | 陈旧 lease 回收、`leaseId` 变化 |
| `test_A17_lease_owner_mismatch_is_stale` | lease.pid 活但端口 owner 不同 → 视为陈旧（D15 §4.6） |
| `test_A19a_single_guard_cross_process_lock` | 真实 CrossProcessLock 单实例 |
| `test_A19a_run_refuses_when_lock_busy` | 锁失败拒绝启动（exit 3） |
| `test_A19c_undecidable_occupant_fail_closed` | 不可判定 → 不 spawn + 红信号 |
| `test_A22_adopt_fallback_port_without_spawn` | guard 重启 + 回退口 4097 收养、核数=1 |
| `test_A22_adoption_uses_birth_cert_and_real_predicate` | 出生证 + 真实 F1/F3 谓词识别 4097 → 收养 |
| `test_A19d_periodic_second_kernel_anomaly` | 第 12 poll 报 anomaly、lease 不变、不杀 |
| `test_A05_respawn_only_after_three_misses` | 3 连失才 respawn |
| `test_respawn_does_not_spawn_when_old_kernel_still_owns_port` | 旧核杀不掉且仍占同口 → 阻断 respawn（不产生第二核） |
| `test_A20_retry_budget_42_strict_sequence` | 42 次 + 严格 `[0,2,5,10,30]` + 37×300 |
| `test_A20_retry_reset_after_ten_minutes` | 600s 归零 |
| `test_A06_quiesced_alert_emitted_every_poll` | quiesce 后每 poll 告警 |
| `test_A06_quiesced_recovers_after_ten_minutes_healthy` | quiesce 后核连续健康 600s → 计数归零恢复 |
| `test_A06_exhaustion_quiesces_without_spawn` | 第 42 次 quiesce |
| `test_manual_reset_flag_clears_quiesce` | `--reset` 请求文件被消费、预算清零并重新决策 |
| `test_A11_freshness_boundaries` | `d==2×` fresh / `d==3×` stale_warn / `>` blind |
| `test_stop_flow_never_removes_foreign_lease` | `--stop` 不误删他 guard 的 lease |
| `test_launcher_*` | 三旗标 / DEVNULL / close_fds / PYTHONPATH+UTF8 / 单实例 / 陈旧 pidfile / PID 复用识别 / 锁忙 |

## 四、红先证证据

文件：`red_first.log`、`red_first.json`、`red_first_proof.py`。

| 判据 | RED（错误期望 → 期望 AssertionError） | GREEN（正向） | 结果 |
|---|---|---|---|
| canonical 优先 | 断言 `port == 4097` → AssertionError | `port == 4096` 且 `fallback.used == false` | 两跑均 OK |
| 非核占用回退 | 断言 `port ∈ {4096, 4099}` → AssertionError | `port == 4097` + reason/from | 两跑均 OK |
| D5 42 次 quiesce | 断言 `total == 41` 或 `fast_used == 6` → AssertionError | 42 次、快 5/慢 37、`delays[:5]=[0,2,5,10,30]`、`delays[5:42]=[300]*37`、`delays[42]=None`、quiesced | 两跑均 OK |

单元测试内另有 **43 处** `pytest.raises(AssertionError)` 反事实断言（A-15/A-16/A-17/A-19/A-20/A-22 等），
保证判据不是恒真。

## 五、器械自检

文件：`instrumentation_selfcheck.json` / `.log`。全部 `OK`：

- pytest 日志确认 **32 passed**（测试确实执行，不是空收集）；
- 红先证 `allOk=true`，且 3 个 case 名齐全；
- 测试源码静态计数：`socket=0`、`subprocess.Popen=0`、`urlopen=0`、`http.server=0`、
  `default_kernel_health_fn/default_port_scan=0` ⇒ 单测没有触真实端口/真实核；
- guard 源码 `runtime_ports` 写入调用 = **0**（lease 唯一写方）；
- CLI `--status` 入口冒烟：exit 0，输出 `guardPresent=false`（`cli_status.log`）；
- 资源：自检进程 RSS **29MB**、系统 avail **14963MB**（最后一次运行；限额 1024MB / 6144MB）。

## 五之一、环境事实（本机实证）

- 直接 `python -m 模块0_核适配层.<mod>` 需 **`PYTHONPATH=D:\eureka_agent\modules`**；
  否则 `ModuleNotFoundError`。
- PowerShell 直传中文模块名时，若未设 **`PYTHONUTF8=1`**，`sys.argv` 可能出现乱码
  （本机实测）；launcher 已向 guard 子进程固化该变量。`STARTUP.md` 的 runbook 由 W8 更新时
  应一并写入（本 WP 未改 STARTUP.md）。
- `PYTHONIOENCODING=utf-8` 用于 guard 日志/JSON 输出稳定（launcher 已固化）。

## 六、未决 / 当前不可判定项（不声称闭合）

1. **W4 正式契约未落**：W2 只冻结临时字段集（`leaseSchemaRev=1.0.0`）。`configHash` 在
   config 缺失时为 `null`（W4 schema 需确认 `string|null`）；`pid` 与 `kernelPid` 双字段
   别名需在 W4 契约中明确为「同值」或收敛为单字段（W4 审查阻断项）。
2. **真实核未启动**：本 WP 按任务要求**不启真实共享核**，`opencode serve` 在
   DETACHED + stdio 文件下的稳定性未活测（B0 §14.2 项 3）——留 B2-0/B3 协同窗口。
3. **launcher 全脱离旗标只做单元断言**：未在真实 dev 实例树上验证「停实例不连带」；
   B-02/B-03 的 RED 属 B2-0，GREEN 属 B3。
4. **周期二核检测的真机延迟**：单测用 fake poll/scan 验证第 12 poll 触发；真实
   `netstat -ano` 在 N=3~4 下的负载与 ≤120s 检出窗口未实测（A-19d 通道 B）。
5. **消费方（W8）未改**：`portSpectrum.ts` / `start_dev.py` / bridge / manager 仍按旧口径；
   本 WP 只保证 lease 写方正确，端到端「消费方只读 lease」未联调（CP-f36-2b 前置）。
6. **`runtime_ports` 投影**：按 D15 属 W8，本 WP 未写；C-f36-9 需 W8 落地后验证。
7. **变更档**：W2 任务写面限定为上述文件，未新建 `.trae/documents/` 变更档；
   按 rules-6 需在 B2 合流前由 B2 主责补齐（建议
   `20261020_模块0_f36_B2核独立看护与lease.md`）。此为本叶的**未闭合项**，不代主责宣称。
8. **Windows 限定**：`netstat` 解析、`taskkill`、detached 旗标为 Windows 实现；
   POSIX 分支只保留最小语义，未测试。
9. **不可判定占用者的作用域（口径解释）**：本实现按 D15 §2.3 的判定顺序——只有
   **canonical 的不可判定占用者**阻断 spawn；非 canonical 的不可判定占用者仅 WARN
   （不收养、不 spawn 在该口）。若审查认为「区间内任何不可判定者都应全区间 fail-closed」，
   需在 B3/审查中裁定；当前实现未做全区间阻断（避免一个无关未知进程占 4100 就让核完全起不来）。
10. **guard 自身 healthz HTTP 面**：`--healthz-port` 可选（缺省 0=关闭），默认只读入口为
    `--status`（已冒烟）。HTTP 面未纳入单元测试（未绑任何真实口），其字段/状态语义待
    W8/审查确认是否成为消费方接口。
