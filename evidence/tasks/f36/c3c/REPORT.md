# f36 · C-3-C · ours_unhealthy 条件化（连续确认）执行报告

> 执行者：W1-β f36 技术执行子代理｜日期：2026-10-21
> 范围：仅 C-3-C 实现 + 测试；未改 `public/`、未改 `.trae` 锚点、未重启共享核/guard、未动运行中的 guard 22600、未起 dev。
> 裁决依据：人类 2026-10-21 对 C-f36-8 的 `ours_unhealthy` 语义条件化。

## 一、改了什么

### 1. 产品代码

| 文件 | 变更 |
|---|---|
| `modules/模块0_核适配层/kernel_guardian.py` | ① 新增常量 `OURS_UNHEALTHY_CONFIRM_THRESHOLD = 3`；② `KernelGuardian.__init__` 新增实例态 `_ours_unhealthy_counts: Dict[Tuple[int, int], int]`（按 `(port, pid)` 计数，非全局变量）；③ `startup_decision()` 在 `len(ours)==1` 且 healthz 失败时改为连续确认：<br>· `count < 3` → `{"action":"fail_loud","reason":"ours_unhealthy_confirming","port","pid","confirmCount","threshold":3}`，**不杀、不删 lease**；<br>· `count >= 3` → `{"action":"reclaim","reason":"ours_unhealthy",...,"confirmCount"}`；<br>· 每次失败落 `ours_unhealthy_confirm` 事件（含 `confirmCount`/`threshold`，不静默）；④ 计数清零：healthz 恢复（attach/adopt/running healthy）、`(port,pid)` 变化（键裁剪）、ours 消失（全清）、reclaim 完成（按键清）；⑤ `apply_decision` 的 `fail_loud` 事件透传 `confirmCount`/`threshold`；`reclaim_unhealthy` 事件与 `_reclaim_unhealthy()` 接收并记录 `confirmCount`；⑥ **lease 保留**：`startup_decision` 对「无效 lease」不再无条件立即删除——仅当该 lease 的 `pid+actualPort` 与唯一待确认的本工程核一致时保留（寻址依据），其余分支仍在判定后删除（原行为不变）。 |

`_reclaim_unhealthy` 既有行为保持不变：精确单 PID 停止（必要时同 PID 受控 `/T`）、确认 pid 已死、删除 lease、清空内存态、`_next_attempt_at=now`，下一 poll 重新走 canonical/回退判定并重建（leaseId 变化）。

### 2. 测试代码

| 文件 | 变更 |
|---|---|
| `modules/模块0_核适配层/test_f36_w5a_gaps.py` | ① `Harness` 新增 `health_calls` + `_health()`（healthz 调用计数，器械自检用）；② A-17 用例按新语义改写并更名为 `test_A17_ours_unhealthy_is_reclaimed_after_three_confirmations`；③ 新增 5 个 C-3-C 用例：healthz 恢复清零、pid/端口变化重置、ours 消失清零、非本工程进程绝不回收、器械自检取证落 JSON。 |

### 3. 证据文件（本报告同目录）

| 文件 | 说明 |
|---|---|
| `pytest.log` | 相关测试全量输出（56 passed） |
| `instrumentation_selfcheck.json` | 决策轨迹 + pid/端口/healthz 调用次数自检 |
| `red_first_c3c.py` / `red_first.json` / `red_first.log` | 红先证（阈值注入模拟错误行为） |
| `REPORT.md` | 本报告 |

## 二、测试结果

命令（cwd = `modules/模块0_核适配层`，单次 < 5min）：

```powershell
python -m pytest test_f36_w5a_gaps.py -k "A17_ours_unhealthy or c3c" -v   # 6 passed, 18 deselected
python -m pytest test_f36_w5a_gaps.py test_u0_kernel_guardian.py -v       # 56 passed in 0.87s
```

- 最终相关面：**56 passed / 0 failed**（`test_f36_w5a_gaps.py` 24 + `test_u0_kernel_guardian.py` 32），exit 0。
- 新增/改写用例：
  - 第 1/2 次：`decision=fail_loud, reason=ours_unhealthy_confirming, confirmCount=1/2`；pid 存活、未 stop、lease 仍在且 leaseId 未变。
  - 第 3 次：`decision=reclaim, confirmCount=3`；pid 被杀、lease 删除、计数清零；下一 poll 重建（新 pid、`actualPort=4096`、`leaseId` 变化、`spawn=1`、存活核数=1）。
  - healthz 恢复：计数清零，再次故障从 1 重新开始。
  - pid / 端口变化：旧键作废，新键从 1 重新开始。
  - ours 消失：计数清零。
  - 非本工程进程占 canonical：始终 `spawn` 回退，绝不 stop 该进程。
  - 未满 3 次期间 `fail_loud` 事件含 `confirmCount`；`ours_unhealthy_confirm` 事件序列 `[1,2,3]`。

## 三、红先证（判据非恒真）

`python test_reports/f36/c3c/red_first_c3c.py` → `allOk=true`（exit 0）：

| 反事实 | 注入方式（仅进程内、fake） | 观测 | 判据结果 |
|---|---|---|---|
| 第 1 次就 reclaim | `OURS_UNHEALTHY_CONFIRM_THRESHOLD=1` | `actions=[reclaim,reclaim,reclaim]` | 断言「第 1 次不得 reclaim」→ **AssertionError（红）** ✅ |
| 第 3 次仍 fail_loud | `OURS_UNHEALTHY_CONFIRM_THRESHOLD=99` | `actions=[fail_loud,fail_loud,fail_loud]` | 断言「第 3 次必须 reclaim」→ **AssertionError（红）** ✅ |
| 默认阈值 3（GREEN） | 不注入 | `actions=[fail_loud,fail_loud,reclaim]`，`confirmCounts=[1,2,3]` | 全通过 ✅ |

上述两项同时成立 ⇒ 判据具备区分力（非恒真）。pytest 用例内亦内嵌同型 `pytest.raises(AssertionError)` 反事实断言。

## 四、器械自检（观测动作确实发生）

`instrumentation_selfcheck.json`：

- 决策轨迹：`fail_loud(1) → fail_loud(2) → reclaim(3)`；前两步 `pidAlive=true / stopped=[] / leasePresent=true`，第三步 `pidAlive=false / stopped=[7001] / leasePresent=false`。
- 目标 pid：`7001 → 6001`（**pidChanged=true**；重建核为 fake spawn 分配）。
- 目标端口：`4096 → 4096`（**portSame=true**；未漂移到 4097/第二核）。
- `healthzCalls=7`，端口集合 `[4096]`（观测动作确实发生，非空跑）。
- `stoppedPids=[7001]`；`spawnCalls=[4096]`；`aliveAfter=[6001]`（核数=1）。
- `leaseId`：`selfcheck-lease → ece87f4c-…`（**leaseIdChanged=true**）。

## 五、与 spec 的冲突 / 需主线程回写

1. **D15 §2.3 a-2 / B0 §4.4 旧口径与本次实现冲突**：两处仍写「本工程核但 healthz 失败 ⇒ `fail_loud`，不再持、不 spawn 第二核」；checklist C-f36-8 则要求「监护并重建」。本次按 **2026-10-21 人类裁决**实现为「连续 3 次确认后 reclaim」。锚点未改（按指令由主线程回写）：D15 §2.3 a-2、B0 §4.4、checklist A-17/C-f36-8 需要更新为条件化语义。
2. **A-17 测试名变更**：`test_A17_ours_unhealthy_is_reclaimed_not_fail_loud` → `test_A17_ours_unhealthy_is_reclaimed_after_three_confirmations`（原名与新语义不符）。`test_reports/f36/w5a/REPORT.md` L146、checklist 证据列仍引用旧名，属历史证据，未改写；主线程按需登记。
3. **lease 保留属于必要行为调整**：为满足「前两次 lease 未被删」，无效 lease 的删除从「扫描前无条件」改为「扫描判定后按分支删除；唯一例外是与待确认 ours 的 `(pid, actualPort)` 完全一致的 lease」。其余路径行为与旧实现一致（既有 56 用例回归全绿）。
4. **w5a 旧探针不可直接复用**：`test_reports/f36/w5a/probe_a17_unhealthy_ours.py` 是「一次性启动决策」探针（旧语义），在 C-3-C 下首次调用只会看到 `fail_loud:ours_unhealthy_confirming`，不能作为「reclaim 已发生」的证据；C-3-C 证据以本目录 `instrumentation_selfcheck.json` 为准。w5a 报告作为历史证据未改写。
5. **未做真实进程活测**：本批为通道 A（fake）实现与测试，未起真实核/dev、未触碰共享面（4096/8770/guard 22600）。C-3-C 的通道 B / 活测由主线安排。

## 六、未闭合项

- 真实运行期验证（通道 B / MDLT）未执行：连续 3 次 healthz 失败 → 真实 reclaim → 重建的实测证据未产出。
- 计数状态为 guard 实例内存态：guard 重启后归零（保守，不误杀）；此语义未写入 spec（建议主线程在 D15/B0 回写时明确）。
- 未修改 `.trae` 锚点、`public/`、w5a 历史证据；未重启共享核/guard，未动 guard 22600。
