---
timestamp: "2026-11-16 15:30:00"
issue_id: "模块0-20261116-04"
status: "已完成"
related_files:
  - "d:/eureka_agent/test_reports/f701a/p0/e4b_safe_20261116/runner/hardening.py"
  - "d:/eureka_agent/test_reports/f701a/p0/e4b_safe_20261116/runner/e4b_safe_runner.py"
  - "d:/eureka_agent/test_reports/f701a/p0/e4b_safe_20261116/selftest/run_selftest.py"
affected_modules: ["模块0"]
---

# U-43：cleanup 不复位 aborted run 的 boot_attempted，阻断下一次授权 run

## 第一章：问题分析

### 现象

E4b live r4a（2026-11-16 15:18）：`preflight PASS` → `seed PASS` → `boot` 立即返回 `BLOCKED(boot_already_attempted_single_boot_policy)`，0 boot；根因是 `run/e4b/off/dev/repro_state.json` 仍带 r3 的 `boot_attempted=true`/`boot_count=1`。r3 被 F40 资源门杀掉，未走正常 cleanup；cleanup 本身也不复位该状态。

### 影响

- 仅 F701-a 测试资产；产品/`public/` 不受影响。
- 后果：任何 aborted run 之后，下一次**已授权** run 会被 single-boot 守卫误拦（U-43），直到人工复位状态（r4a 即如此）。

### 根因

`phase_boot` 的 single-boot 守卫读持久 `repro_state.json`（`e4b_safe_runner.py:831`），但 `phase_cleanup` 只写 `boot_count`，不复位 `boot_attempted`；aborted run 的 finally cleanup 也不会清。

## 第二章：修复方案

- 新增 `hardening.should_reset_boot_attempt(state, alive_map, ports_still_listening)`：仅当 `boot_attempted=true` 且**无 recorded pid 存活**且**无实例端口仍监听**时返回 True；live dev 仍保留守卫。
- `phase_cleanup` 在 `alive`/`residual_alive`/`still` 计算后调用；True 时 `update_state({"boot_attempted": False, "boot_count": 0})`，并在 `cleanup.json` 记录 `boot_attempt_reset=true`、`boot_count_before_reset`、`boot_count`=0、`boot_count_source=reset_after_aborted_run`。
- 补 selftest `u43_boot_attempt_reset`（红先证 + 纯函数）。
- **不改产品 / public / 契约 / 共享面；不跑 live。**

### 替代方案与否决

- 永久删除 `repro_state.json`：丢失 boot_count/时间证据；否决。
- 让 `phase_boot` 忽略 `boot_attempted`：取消 single-boot 守卫；否决。
- 只人工复位：每次 aborted 都复发；否决。

### 风险评估

- `alive` 已覆盖 roots/recorded/launcher；`still` 覆盖实例端口；两者任一存活/监听则不复位，避免与 live dev 并发。
- 低风险；不影响正常 live 的 single-boot（boot 期间 dev 存活 → 不复位；结束后 cleanup 复位供下一次授权 run）。

## 第三章：实现步骤

- [x] `hardening.py` 新增 `should_reset_boot_attempt`。
- [x] `phase_cleanup` 接入复位与报告字段。
- [x] selftest 新增 `u43_boot_attempt_reset`（同时把 `u39_read_json_missing` 的 boot 断言改为 type/shape，避免 live 产物导致假红）。
- [x] F40 静态 selftest：`rev_u43_2/f40_selftest` = **PASS**，**17/17**（wall 14.046s）。
- [x] 对当前 stale state 跑 `--phase cleanup`（静态，不 boot）：`rev_u43_1/cleanup_reset` = **PASS**；`boot_attempt_reset=true`、`boot_count_before_reset=1`、`boot_count=0`、`reset_after_aborted_run`；`repro_state.json` 已为 `boot_attempted=false`/`boot_count=0`。

## 第四章：预期效果

- aborted run 的 cleanup 后 `repro_state.boot_attempted=false`/`boot_count=0`；下一次已授权 run 不再被 `boot_already_attempted` 误拦。
- live dev 存活/端口监听时**不**复位，single-boot 守卫仍有效。
- 复算：F40 `run_selftest.py`（18 案）+ `--phase cleanup` 后读 `repro_state.json`。
- 回滚：恢复 `hardening.py`/`e4b_safe_runner.py` 对应段落（本档记录行段）。

## 结果

- **红先证**：`u43_boot_attempt_reset` RED = legacy cleanup 保持 `boot_attempted=true` → AssertionError；GREEN = 无存活 pid/无端口监听时复位为 `false/0`，有存活 pid 或监听端口时保持守卫；self=true。
- **静态 selftest**：`rev_u43_2/f40_selftest` = **PASS**（17/17，wall 14.046s，`orphans=[]`）。
- **端到端复位验证**：`rev_u43_1/cleanup_reset` F40 run `20261116T072605Z_21960` = **PASS**（0.543s）；`cleanup.json`：`boot_attempt_reset=true`、`boot_count_before_reset=1`、`boot_count=0`、`boot_count_source=reset_after_aborted_run`、`residual_alive=[]`、`ports_still_listening={}`；`repro_state.json` 已复位。
- **边界**：仅 test artifact；`public/` 零写入；未跑 live；未启动 dev/桥/核。
- **残余**：`U-42`（F40 RSS/dev 树）未实施，选项包见 `20261116_模块0_U42_F40_RSS与dev树选项包.md`。
