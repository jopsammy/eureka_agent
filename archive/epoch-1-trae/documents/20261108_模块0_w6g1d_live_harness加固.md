---
timestamp: "2026-11-08 05:00:00"
issue_id: "模块0-20261108-01"
status: "修复中"
related_files:
  - "d:/eureka_agent/test_reports/f24gb/w6_g1c/run_case_offset.py"
  - "d:/eureka_agent/test_reports/f24gb/w6_g1c/case_specs.py"
affected_modules: ["模块0"]
---

# W6-G1d · offset runner live 加固（D-T2/前置缺陷）

## 第一章：问题分析

- **问题现象**：W6-G1c 的 `run_case_offset.py` 只做静态接线；接 F40 适配器做 live 时暴露四个器械/前置缺陷（D-T2 / D-T3）：
  1. `_execute_case` 用 `sys.stdout = io.StringIO()` 捕获探针输出，而多数探针调用 `sys.stdout.reconfigure(...)`；StringIO 无 `reconfigure` → 所有此类探针在 exec 期 `AttributeError`（器械假红）。
  2. 探针输出被整段缓存，F40 的 stdout/stderr heartbeat 在运行期不增长 → 长案在 30s stall 窗口被误判 `STALL`。
  3. `_apply_module_patches` 失败（如缺 `pw_lib` / `e1_cdp_lib`）只记录 `*_error` 后继续执行；探针会退回硬编码基线 9333/5173（fail-open，可能触碰人类 Cherry）。
  4. 两个真实前置缺陷：`m3_lib.load_cherry_map(cdb=CDB)` 的默认参数在 def 时就绑定到人类 Cherry DB（改 `m3_lib.CDB` 无效）；`e5_case_lib.ensure_dev_window_visible()` 硬编码 9333 并可能 `SW_RESTORE` 人类 Cherry 窗口。
- **影响范围**：B2 runnable 9 案的 live 接线正确性与证据域隔离；不涉及 oracle/断言。
- **根因**：静态迁移未覆盖 live 执行期的 stdout/心跳/模块补丁失败/默认参数绑定。

## 第二章：修复方案

- 在 `run_case_offset.py` 增加 **仅接线层** 的加固，**不改任何 oracle/判据**：
  1. `_TeeOut`：透传并刷新到真实 stdout（保留 tail 缓存），实现 `reconfigure` 空转兼容；探针输出可见 → 自然 heartbeat。
  2. `TEST_WALL_PROGRESS_FILE` 心跳线程：每 5s 追加 `PROGRESS`，防 stdout 缓冲导致的假 `STALL`。
  3. 模块补丁 **fail-closed**：case 声明 `modules` 任一补丁失败/值不匹配（CDP/vite/kernel/instance DB）→ 直接 `BLOCKED`，不执行探针。
  4. `m3_lib.load_cherry_map.__defaults__` 重绑到本实例 agents.db。
  5. `e5_case_lib.ensure_dev_window_visible` 替换为 no-op（不触碰 9333 人类 Cherry）。
  6. exec 前把脚本所在目录加入 `sys.path`（等价 `python script.py` 的隐式路径），并在 exec 时支持 `execute_args`（如 m3 的 `--outdir`）。
- **替代方案**：新建 G1d 独立 runner → 否决（偏离「经 run_case_offset.py」的委派口径）；改探针源码 → 否决（W1-B/G1c 同范式：原探针零改动）。
- **风险评估**：改动仅影响 runner 的 IO/心跳/前置校验；oracle 与证据格式不变。m3/e5 补丁只在 runner 进程内生效，不落盘。

## 第三章：实现步骤

- [ ] `run_case_offset.py`：加 `_TeeOut` + 心跳线程 + 模块 fail-closed 校验 + m3/e5 补丁 + script-dir path + `execute_args`。
- [ ] `case_specs.py`：B01-G08 增加 `execute_args`（`--tag w6g1d --outdir <ev>/m3`）。
- [ ] 静态自检：`--dry-run` 仍 11/11 wiring；不改变 disposition。

## 第四章：预期效果

- **验证方式**：G1d live 9 案经 F40（case 120s / whole 120s / stall 30s）；心跳/输出可见；模块失败案 fail-closed 为 `BLOCKED`；legacy MD5 不变。
- **回滚方案**：恢复 `run_case_offset.py` / `case_specs.py` 到 W6-G1c 版本；或直接用 `git`/备份文件还原；不影响既有 `migration_summary.json` 与静态证据。

## 结果

- 修复后 9 案 live 结果、逐案六值与残余 → `.trae/specs/f24-golden-baseline/ledger/w6g1d_live_brief.md`。
- 本文件不宣称任何 case PASS / V-GB-2 / B2 / GB1 / 136↔65 / 基线可信闭合。
