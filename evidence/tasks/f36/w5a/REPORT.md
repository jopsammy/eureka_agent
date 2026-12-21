# f36 · W5a · 通道 A 缺口补测报告（W1-β / f36）

> **叶**：W1-β · f36 通道 A 缺口补测叶。**不宣称 f36 闭合。**
> **时间**：2026-10-21。
> **纪律**：只做测试与证据；**未启动真实核/dev、未触 4096/8770、未修改 `public/**`、未修改产品代码**。
> **依据**：`checklist.md` §三（v7，A-01~A-22）、`tasks.md` §四/§五/§十、`ledger/B0_design.md` §4.9、`ledger/D15_canonical_lease_ports.md`。

## 一、交付物

| 文件 | 性质 | 说明 |
|---|---|---|
| `modules/模块0_核适配层/test_f36_w5a_gaps.py` | 新增测试（16 条） | 纯 fake：A-20 / A-22 / A-19d / A-11 / A-10e / A-10f / A-15 / A-16 / A-17 / A-04 / A-09 / A-14 |
| `test_reports/f36/w5a/gap_matrix.md` | 证据 | A-01~A-22 逐条覆盖矩阵（覆盖/部分覆盖/缺口/需真机） |
| `test_reports/f36/w5a/red_first_w5a.py` + `red_first.json` / `.log` | 证据 | **15 案红先证两跑**（RED `AssertionError` + GREEN 通过），`allOk=true` |
| `test_reports/f36/w5a/scan_a10e.py` + `static_scan_a10e.txt` | 证据 | A-10e 静态单源扫描（当前 0 / 改前片段 1） |
| `test_reports/f36/w5a/probe_a17_unhealthy_ours.py` + `probe_a17_unhealthy_ours.json` | 证据 | A-17「本工程核仍在但 healthz 失败」分支探针（产品缺口 F-W5A-1） |
| `test_reports/f36/w5a/selfcheck.py` + `instrumentation_selfcheck.json` / `.log` | 器械自检 | pytest 真实执行计数 / 无真实端口 API / 证据落盘 / RSS+avail |
| `pytest_full.log` / `pytest_existing.log` / `pytest_w5a.log` | 证据 | 全量 + 分套日志 |

**未修改**：`kernel_guardian.py`、`u0_kernel_standalone.py`、`start_dev.py`、`portSpectrum.ts`、`public/**`、bridge、cherry、opencode。
**未新增测试钩子**（未改产品代码，也未在产品代码中加入任何 test-only 分支）。

## 二、矩阵统计

| 类别 | 条数 | 条目 |
|---|---|---|
| 已覆盖（通道 A / 含本叶新增） | **16** | A-01/02/04/05/06/07/08/09/10/11/14/15/16/19/20/22 |
| 部分覆盖（静态/假件覆盖，动态承重需真机） | **4** | A-03/13/17/18 |
| 缺口（本叶未覆盖） | **1** | A-21（动态需真机；静态弱证据未执行） |
| 需真实环境（未覆盖） | **1** | A-12（B2-0 前置 RED） |

> A-07/A-08/A-10a~d 的 TS 侧证据由 W3/W8 交付，本叶未复跑 vitest（任务范围为 Python 侧）。
> 逐条明细见 `gap_matrix.md` §二。

## 三、测试结果（精确计数）

```powershell
python -m pytest "modules\模块0_核适配层\test_u0_kernel_guardian.py" -q --tb=short
# 32 passed in 0.61s（32 collected / 32 passed / 0 failed / 0 skipped）

python -m pytest "modules\模块0_核适配层\test_f36_w5a_gaps.py" -q --tb=short
# 16 passed in 0.68s（16 collected / 16 passed / 0 failed / 0 skipped）

python -m pytest "modules\模块0_核适配层\test_u0_kernel_guardian.py" `
  "modules\模块0_核适配层\test_f36_w5a_gaps.py" -v --tb=short
# 48 passed（48 collected / 48 passed / 0 failed / 0 skipped；pytest_full.log）

python "test_reports\f36\w5a\scan_a10e.py"
# verdict=PASS：current_regex_hits=0 / scan_limit=0 / base_fallback=0 / source=scan=0
#                 presnap_regex_hits=1（红先证）

python "test_reports\f36\w5a\red_first_w5a.py"
# ALL_OK=True cases=15（RED 全部 AssertionError；GREEN 全部 ok）

python "test_reports\f36\w5a\selfcheck.py"
# SELFCHECK OK=True：pytest 48 passed；banned API 0；guardian runtime_ports 写入 0；
#                    RSS 20MB / avail 12584MB
```

**无宽松断言凑绿**：每条新增判据均包含显式 RED 反事实（`pytest.raises(AssertionError)`）；
`red_first_w5a.py` 再以独立装置对 15 条判据做两跑，避免「判据恒真」。

### 3.1 关键机判（本叶新增）

| 判据 | GREEN 实测 | RED 反事实 |
|---|---|---|
| A-20 | 42 次尝试；间隔 `[2,5,10,30] + 37×300`；fast=5 / slow=37；quiesce 后 3 poll 3 次告警；540s 不归零、600s 归零 | 间隔 `[2,5,10,20]` / 41 次 / 归零后仍报 42 → `AssertionError` |
| A-22 | `adopt`@4097、`adopted=true`、新 leaseId、spawn=0、存活核={9002}、无 4098 | `adopted=false` / `actualPort=4096` / 起 4098 → `AssertionError` |
| A-19d | 第二核出现后**第 12 个 poll（=1 个扫描周期）**检出 `multi_kernel_anomaly`；lease 不变、kill=0、spawn=0 | 未检出 / lease 改口 / 有 kill → `AssertionError` |
| A-11 | `2×`=fresh、`3×`=stale_warn、`3×+1`=blind、缺失=blind；sidecar.asOf 新鲜但 heartbeat 陈旧 ⇒ blind；反向 ⇒ fresh | `2×`=stale / `3×`=blind / 缺失=fresh → `AssertionError` |
| A-10e | 当前 `start_dev.py`：正则 0、三 token 0；改前片段：正则 1 | 改前片段「也 0」→ `AssertionError` |
| A-10f | `resolveSharedKernelPort` 函数体含 `resolveLeaseKernelPort`，不含 `runtime_ports` / `readFileSync` | 声称函数体直读投影 → `AssertionError` |
| A-15 | 4096 空闲 + 4097/4098 被非核占 ⇒ 仍绑 4096、`fallback.used=false` | 绑 4097 → `AssertionError` |
| A-16 | 4096 被占、4097 空闲、4098 被占 ⇒ 绑 4097（不跳口）；canonical 空闲但 4097 有本工程核 ⇒ 收养、spawn=0 | 绑 4098 / 另起第二核 → `AssertionError` |
| A-17 | lease pid 活但 healthz 失败且无 listener ⇒ 回收重建、新 leaseId、spawn=1、`stale_lease` 事件 | 沿用旧 leaseId → `AssertionError` |
| A-04 / A-09 / A-14 | attach 零 spawn；扫描不可得 `fail_loud`；avail<6144 / RSS>1024 拒绝 spawn | 对应反事实断言均抛 `AssertionError` |

## 四、器械自检

`instrumentation_selfcheck.json`：`selfcheckOk=true`。

- pytest 退出码 0，**48 passed**（不是空收集；计数由 selfcheck 独立复跑获得）；
- 两套测试源码静态扫描：`socket.socket` / `urlopen(` / `default_port_scan` /
  `default_kernel_health_fn` / `subprocess.Popen` 命中均为 **0** ⇒ 未触真实核/端口；
- `kernel_guardian.py` 对 `runtime_ports` 的写入调用 = **0**（lease 唯一写方未被破坏）；
- 8 份证据文件均存在且非空；
- 资源：自检进程 RSS **20MB**、系统 avail **12584MB**（限额 1024MB / 6144MB）；
- 单套测试时长 <1s（≤5min 硬限）；全部 Python 进程无窗，无周期性装置。

## 五、发现（按纪律只登记，未改产品代码）

### F-W5A-1（产品缺口，建议阻断 C-f36-8 该分支判绿）

**场景**：guard 重启（或启动决策）时，lease `state=ready`、`lease.pid` **存活**、端口仍由该本工程核监听，但 `GET /api/health` 失败。

**实测**（`probe_a17_unhealthy_ours.json`）：

```json
{"decision": {"action": "fail_loud", "reason": "ours_unhealthy", "port": 4096, "pid": 5001},
 "applied": false, "spawnCalls": [], "killed": [],
 "leaseAfter": {"present": false}, "events": ["stale_lease", "fail_loud"]}
```

- 行为：guard 先删除 lease（消费方失去寻址依据），随后因「本工程核仍占口但 healthz 失败」
  返回 `fail_loud:ours_unhealthy`，**不杀、不重建、不再决策**。
- 与判据冲突：C-f36-8 要求「lease pid 死 / **healthz 失败** → guardian 回收并重建，
  不产生第二核；`leaseId` 变化」；A-17 机判也以「回收并重建」为正向。
- 影响：核进入短暂不健康窗口时 guard 不自愈，且 lease 被删；需人工 `--reset`/重启。
- 状态：**未修复**（本叶禁止改产品代码）；已由本叶 fake 探针稳定复现（非真机依赖）。
- 建议归口：B2/W2 修复（判 dead 后精确单 PID 终止 → 同口重建；或仅在 lease 不可恢复时降级
  fail_loud），并由 W5 复验。

### O-W5A-1（口径观察，需裁定，未判为缺陷）

`classify_freshness(now, heartbeat)` 对**未来** heartbeat（`now < heartbeat`）按
`delta = max(0, now - heartbeat)` 判 **fresh**。checklist 只规定「缺失 ⇒ blind」，
未规定未来时钟。当前行为等价于容忍时钟回拨/前跳；若 heartbeat 被写为远期未来值，
blind 检测将长期不触发（fail-open 方向）。本叶按实际行为钉定并登记，**未改代码**，
建议在 W4/W6 明确未来时钟口径（clamp→fresh 或 `future` 独立判定）。

## 六、未闭合项（不宣称闭合）

1. **A-12**：需真实 dev 实例 + 共享核 + B2-0 协同窗口 → 本叶禁止执行。
2. **A-21**：动态承重证据需真机（基线不在场的 offset MDLT）；静态弱证据本叶未执行。
3. **A-03 双进程侧** / **A-13 真实窗口枚举** / **A-17 真机回收** / **A-18 端到端连通**：需真实环境。
4. **A-07/A-08/A-10a~d TS 侧**：引用 W3/W8 vitest 证据，本叶未复跑。
5. **F-W5A-1** 未修复 → A-17 仅「pid 死 / healthz 失败且无 listener」分支可判绿；
   「本工程核仍占口 + healthz 失败」分支**不得判绿**。
6. **O-W5A-1** 待裁定。
7. **f36 整体**：本叶只补通道 A 缺口，不构成 C-f36-1~10 闭合，亦不替代审查 T3 / GN-004 / 人类裁决。

## 七、接续入口

- 复跑：`python -m pytest "modules\模块0_核适配层\test_u0_kernel_guardian.py" "modules\模块0_核适配层\test_f36_w5a_gaps.py" -v`
- 红先证：`python "test_reports\f36\w5a\red_first_w5a.py"`（`allOk` 必须为 true）
- 静态：`python "test_reports\f36\w5a\scan_a10e.py"`
- 自检：`python "test_reports\f36\w5a\selfcheck.py"`
- 产品缺口复现：`python "test_reports\f36\w5a\probe_a17_unhealthy_ours.py"`
- 下一步：F-W5A-1 由 W2 修复后，本叶同一套件复跑 + 真机 A-17/A-12/A-21 归 W5 通道 B。


---

## 主线程处置（2026-10-21）

- **F-W5A-1（已修复）**：`ours_unhealthy` 改为 `reclaim`（精确 PID 终止 + 清 lease + 下一 poll 重建）；新增 `test_A17_ours_unhealthy_is_reclaimed_not_fail_loud`。
- **O-W5A-1（已修复）**：未来 heartbeat 判 `blind`（fail-closed）；测试期望已更新。
- **新增发现（已修复）**：detached 环境 `netstat` 中文状态词导致扫描恒空 → `parse_netstat_listeners` 改远端端口=0 判据；空快照短重试。新增 2 条回归测试。
- 复跑：`test_u0_kernel_guardian.py` + `test_f36_w5a_gaps.py` = **51 passed**。
