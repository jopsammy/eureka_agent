# Leaf A 证据 — `start_dev.py --stop` 死父 aep shard 扫描

> 角色：Leaf A（叶）。组级契约 = `../GROUP_CONTRACT.md`；变更档 = `.trae/documents/20261204_模块0_aep-shard孤儿泄露根治.md`。
> 通道：通道 A（pytest 机械化）。未越级宣称 f48 全局闭合。

## 1. 改动文件
- `start_dev.py`（唯一生产改动）
  - `_aep_shard_parent_dead_reason(ppid, child_create_time, pid_exists_fn=None, create_time_fn=None)`（:5047）
    - 纯判据：返回 `'parent_missing'` / `'parent_pid_reused'` / `None`（活父）。
    - 防 PID 复用：父存在但 `parent.create_time > child.create_time` ⇒ `parent_pid_reused`（死父）。
      父 `create_time` 读不到 ⇒ 保守按活父（不动）。
  - `sweep_dead_parent_aep_shards()`（:5090）
    - psutil `process_iter` 枚举；双条件：cmdline 含 `aep.shard_worker`/`aep/shard_worker.py` **且** 父已死。
    - 死父 → `taskkill /PID <pid> /T /F`（`creationflags=_NO_WINDOW`）；失败 WARN 继续。
    - psutil 缺席 → 返回 `[]` + WARN（不伪造）。返回 `list[dict{pid,ppid,reason}]`；幂等，活父绝不动。
  - `cmd_stop` 接线：
    - 主路径（:5380）：`_stop_instance(...)` 之后调用（停核后才覆盖本实例产生的孤儿），异常 WARN 不阻断、不影响退出码（退出码仍由 `result['released']` 决定）。
    - `not_running` 早退路径（:5339）：核崩溃常无 state，也扫一遍死父孤儿（仅动死父，安全幂等）。
    - `--json` payload：`swept_orphan_shards: list`（主路径 :5396、not_running :5347、projection 拒绝路径 :5367 置 `[]`）；人类输出增 `swept_orphan_shards=<n>` 摘要。

## 2. 测试文件
- `A/test_sweep_dead_parent_shards.py`（新增）
  - `test_dead_parent_shard_swept`：父 `taskkill /F`（不带 /T）→ 子成孤儿 → sweep 清除（reason=parent_missing）。
  - `test_live_parent_shard_untouched`：活父 → 子保留（GREEN）。
  - `test_pid_reuse_dead_reason_unit`：纯判据单测（复用=死父 / 早=活父 / 缺失=死父 / 不可读=活父）。
  - `test_counterfactual_naive_kill_all_has_teeth`：naive cmdline-only 杀掉活父子（证明活父判据能红）。
  - `test_external_live_shard_17812_untouched`：外部 17812/13200 不被 sweep 触碰。

## 3. 通道 A：RED / GREEN 两跑（红先证）
- RED（反事实改法：`SWEEP_IMPL=naive` 用 cmdline-only 实现，scope 仅限本测试 pid）：
  `test_live_parent_shard_untouched` **FAIL**（AssertionError：live-parent shard wrongly swept）→ 见 `RED_naive_pytest.txt`，`RED_EXIT=1`。
- GREEN（真实实现）：**5 passed**，`GREEN_pytest.txt`，`GREEN_EXIT=0`。
- 判据能红：naive 下活父 shard 被误杀 → 「活父不动」断言失败；真实实现下通过。

## 4. 实测「死父→清 / 活父→不动」（pytest 内含具体 pid）
- 死父：父被 /F 杀 → 子（argv 含 `aep.shard_worker`）sweep 前存活、sweep 后 `pid_exists=False`，`swept` 含 `{pid, ppid, reason:'parent_missing'}`。
- 活父：父存活 → sweep 返回不含该子 pid，子与父均 `pid_exists=True`。
- 红先证具体 pid 示例（RED 跑）：naive 误杀 `14668`/`18116`；GREEN 跑真实实现不动活父子。

## 5. 外部在跑栈未触碰（只读观测）
`BONUS_stop_not_running.txt`（真实 `python start_dev.py --stop --json`，`EUREKA_SPECTRUM_OFFSET=997` 无 state）：
- BEFORE `13200_alive=True 17812_alive=True`
- JSON：`{"status":"not_running",...,"swept_orphan_shards":[]}`，`STOP_EXIT=0`
- AFTER `13200_alive=True 17812_alive=True`

机器扫描（跑前）：`aep.shard_worker` = pid 4880(ppid 20528,活) / 17812(ppid 13200,活) / 20528(ppid 31048,活) —— 全部活父，sweep 不动（实测返回 `[]`）。

## 6. 残余 / 风险
- psutil 缺席：sweep 返回 `[]` + WARN（不伪造，符合契约）。
- `ppid` 复用竞态：父存在但 `create_time` 不可读 ⇒ 保守按活父（不漏杀为优先，可能漏清极窄竞态窗口）。
- 真实 `sweep` 是全局扫描：若机器存在历史死父孤儿会被一并清理（这正是修复目的，安全——仅动死父）；本次跑前扫描无历史孤儿，故实测 `[]`。
- 外部 churn：本 leaf 只按自己记录 pid 精确清理；未按名/端口杀。

## 7. 时间墙
- 单案：各 pytest 用例 < 5s；GREEN 全量 14–19s；RED 5–9s；bonus < 5s。全部 < 30s/案、< 120s/轮。
