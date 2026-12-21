# f48 C3 · 精确 stop 入口（start_dev --exclude-pid + 三 standalone 核实）

- **叶**：W1-P1-C3（parent = W1 group lead）
- **判据**：FC6 / FC7 / FC8 / FC13（`checklist.md` C3 行；`tasks.md §6.1` C3 行）
- **时间**：2026-12-04 17:37:31
- **三值状态**：`未闭合`（叶交付最小可验收单元，闭合权在 group lead / 主线程；不越级宣称闭合）

## 一、改动 / 新增清单

| 文件 | 类型 | 内容 |
|---|---|---|
| `start_dev.py` | 修改 | ① argparse `--stop` 增 `--exclude-pid`（`action='append', type=int`，可重复）；② `cmd_stop` 读取并透传 `exclude_pids`，payload 增 `excluded_pids`；③ `_stop_instance(tag, state, exclude_pids=None)`：排除集在 `_terminate_pid_tree` 之前生效——直接根 PID 从终止集剔除；若待终止子树含排除 PID，则逐 PID（不带 `/T`）精确终止子树内**非排除**进程 |
| `test_reports/gui-tray-lifecycle/tests/test_start_dev_exclude_pid.py` | 新增 | 26 用例（24 正向 + 2 RED 反事实门控）；参数解析 / 排除过滤 / 子树保留 / 无排除不变 / 静态无按名 kill / kill 调用点精确 PID |

**核实未改**：`u0_kernel_standalone.py`、`u0_bridge_standalone.py`、`f34_eureka_guard_standalone.py`、`start_dev._run_guard_stop` / `_full_isolation_guard_stops` —— 见 §二（均 `N/A`）。

## 二、P2/P3/P4 核实结论（file:line + 缺口判定）

> **核实口径**：C3 需确认三 standalone `--stop` 是否可能连带杀掉发起退出的 Electron（若会，则须向它们透传 `--exclude-pid`）。判据 = 停止是否按**精确单 PID**（非 `/T` 树杀、非按名）。

### P3 `u0_kernel_standalone.py` —— 无缺口（N/A）

- `--stop` 参数：`u0_kernel_standalone.py:283`。
- 停止实现：`main()` `u0_kernel_standalone.py:328` → `kg.stop_flow` = `kernel_guardian.py:2969`；docstring `kernel_guardian.py:2973` 明确「**不树杀**」；guard 精确停 `:2990`，kernel 精确停 `:3001`（`stop_pid_fn` 单 PID）。
- **Electron 风险**：无（只停 guard + kernel PID，与 Electron 无关）。
- **缺口**：无 → `--exclude-pid` 透传 `N/A`。

### P4 `u0_bridge_standalone.py` —— 无缺口（N/A）

- `--stop` 参数：`u0_bridge_standalone.py:1487`。
- 停止实现：`stop_flow` `:1232`；guard 精确停 `:1257`，bridge 精确停 `:1270`，b7 worker `:1277`；全部 `stop_pid_fn` 单 PID（`stop_pid` 用 `taskkill /PID … /F`，`u0_bridge_standalone.py:249`）。
- **Electron 风险**：无（只停 guard/bridge/b7 worker）。
- **缺口**：无 → `N/A`。

### P2 `f34_eureka_guard_standalone.py` —— 无缺口（N/A）

- `--stop` 参数：`f34_eureka_guard_standalone.py:784`。
- 停止实现：`stop()` `:412`；先 supervisor `:416` 后 guard `:417`；`_terminate_recorded` `:223` → `base.terminate_pid` = `f34_hang_guard.py:479`（docstring `:480`「只终止指定 PID（**禁树杀、禁按名杀**）」）。
- **Electron 风险**：无（只停 supervisor + guard PID）。
- **缺口**：无 → `N/A`。
- **覆盖说明（guardian/HSG/AEP）**：
  - **guardian**：由本 `--stop`（supervisor + guard）覆盖。
  - **HSG**：不由三 standalone 覆盖，由 `start_dev._stop_instance` 经 `state.hsg.pid`（`owned` + `_pid_verified_instance` 校验）精确停（`start_dev.py:4892-4907`）。
  - **AEP**：在 `modules/模块0_核适配层/` 无独立 AEP 进程；AEP 相关仅为 bridge HTTP 路由 `/aep/leases`（`u0_http_bridge.py` / 测试引用），无 standalone AEP `--stop` 需求。

### 汇总

三 standalone `--stop` 全部按**精确单 PID** 停止，**无 `/T` 树杀、无按名匹配**，与 Electron 进程无关 ⇒ **不会连带杀发起退出的 Electron** ⇒ **无需向三 standalone / `_run_guard_stop` / `_full_isolation_guard_stops` 透传 `--exclude-pid`（`N/A`）**。

## 三、`--exclude-pid` 语义与实现要点

- **参数**：`--exclude-pid <PID>`（可重复）。`args.exclude_pid` 为 `list[int] | None`。
- **直接根过滤**：`pids` 中命中的 PID 直接跳过、不终止。
- **子树保护（「不杀 excluded 及其自身」）**：若某待终止根的 `_child_tree_pids` 含排除 PID（或其子树成员），则不调用 `_terminate_pid_tree`（其 `/T` 会连带杀），改为对该子树内**非排除**成员逐个 `taskkill /PID <p> /F`（不带 `/T`）。排除闭包 = 排除 PID + 其 `psutil` 递归子进程。
- **缺省不变**：`exclude_pids=None` → 与改前逐字一致（`_terminate_pid_tree` 路径）。

## 四、测试与红先证（两跑制）

| 跑 | 命令 | 退出码 | 结果 | 日志 |
|---|---|---|---|---|
| GREEN | `python -m pytest test_reports/gui-tray-lifecycle/tests/test_start_dev_exclude_pid.py -v` | `0` | 24 passed, 2 skipped | `GREEN.log` |
| RED | `$env:F48_C3_RED=1; python -m pytest … -k red` | `1` | 2 failed（反事实断言） | `RED.log` |

- **RED 反事实**：①「应存在按名 kill」→ `assert present is True` 失败；②「排除 PID 仍被终止」→ `assert 2000 in {1000,3000}` 失败。
- **GREEN 正向**：参数解析、直接根排除、子树保留（逐 PID 无 `/T`）、无排除不变、静态无按名 kill（start_dev + 三 standalone + kernel_guardian + f34_hang_guard）、taskkill 必带 `/PID` 不带 `/IM`、`_full_isolation_guard_stops` 三条 `--stop`、`_terminate_pid_tree` 用 `/PID`。
- **结论**：两跑同时成立 → 判据非恒真。

## 五、漂移记录

1. **实现口径扩展（限 `_stop_instance` 内）**：契约要求「不杀 excluded 及其自身」。仅过滤 `pids` 不能阻止 `_terminate_pid_tree` 的 `/T` 连带杀排除 PID，故在 `_stop_instance` 内新增「子树含排除 PID → 逐 PID（不带 /T）精确终止」分支。**未修改 `_terminate_pid_tree`，未新增模块级函数**，写面仍限于契约列名的 `_stop_instance`。
2. **`_run_guard_stop` / `_full_isolation_guard_stops` 未透传**：经 P2/P3/P4 核实为 `N/A`（§二），非遗漏。

## 六、未闭合 / 阻塞

- **未闭合**：
  - FC6/FC7/FC8 的 live 退出快照（PID/端口清空、共享口 owner 不变）待 C2/C4 集成与 VB-Live 批次；本叶仅通道 A + 静态。
  - C3 的通道 B（MDLT 提示词注入驱动真实退出链）未在本叶执行。
- **阻塞**：无（`--exclude-pid` 已落地，无 BLOCKED）。

## 七、证据落点

- 主：`test_reports/gui-tray-lifecycle/fc13/`（本目录：`RED.log` / `GREEN.log` / `result.json` / `notes.md`）。
- 第二落点：`test_reports/gui-tray-lifecycle/fc6/`（FC6 停止能力引用）、`note.md` / `tasks.md §四` 台账（由 group lead / 主线程回填）。
