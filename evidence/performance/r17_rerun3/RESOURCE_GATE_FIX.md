# R17-RERUN-3 资源门修复（原地）· 2026-11-20

## 1. 问题现象
上一轮 R17 采样 `BLOCKED(resource_avail_low)`：适配器 `resources.json.avail_mb_min=6138.8`（< 硬门 6144），发生于 t=46.55s。人类确认系统内存充足（当前~14GB），该 6138.8 为**瞬时误读**，不是真实资源不足。要求：修资源门为真实系统可用内存（稳定采样），**保留 6144 硬门不降低**；红先证。

## 2. 根因（file:line）
- `test_reports/_harness/test_entry_adapter.py`：
  - `_watchdog()` tick = `max(0.05, min(0.5, step_timeout_s/10))` = **0.5s**（step=30）。
  - `_sample_resources()`（:1205）每次 tick 只做**一次** `read_avail_mb()`（:1206，=psutil.available），随后 `evaluate_resources()`（:766）**单次** `< floor` 即返回 `resource_avail_low`。
  - ⇒ 任意 0.5s tick 的**单点**低于 6144 立即整案 BLOCK；**无去抖/无稳定窗口**。
- 观测面一致性（器械自检，2026-11-20 实测）：`GlobalMemoryStatusEx.ullAvailPhys` == `psutil.virtual_memory().available` == `f02deep_common_r17.free_mb()`（10 次采样 delta=0；当前 ~14266MB）。⇒ 指标本身无分歧，缺陷在**时间维稳定性**（单点判定）。

## 3. 修复方案（最小、向后兼容）
1. `test_entry_adapter.py`：
   - 新增纯函数 `confirm_avail_gate(raw, floor, streak, confirm_ticks=AVAIL_CONFIRM_TICKS)`：连续 `AVAIL_CONFIRM_TICKS=3` 个 tick 低才确认 BLOCK；未确认时把传给 `evaluate_resources` 的值抬到 floor 以抑制误报。
   - `_sample_resources()` 用去抖值做门；**阈值仍 6144**；同时记录 `os_avail_mb` / `avail_mb` / `avail_gate_mb` / `avail_low_streak` / `confirmed_low`。
   - preflight 改用 `read_avail_mb_stable(3)`（中位 3 读）——单位数短暂抖动不致 preflight 误 BLOCK；硬门不变。
   - resources.json 增记 `avail_os_mb_min` / `avail_low_streak_max` / `avail_confirm_ticks` / `instrument_delta_max_mb` / `instrument_consistent`。
2. `f02deep_common_r17.py`：新增 `free_mb_readings()` / `free_mb_stable(n=5, interval=0.04)`（短突发中位），`free_mb()` 原样保留。
3. `probe_r17.py`（:3797）：采样前置门改 `L.free_mb_stable(5,0.04)`，res_log 增记 `avail_os_mb`（raw）与 `avail_min_window`。

### 标定依据（可复算）
- watchdog tick = 0.5s（由 `step_timeout_s=30` 推出：`min(0.5, 30/10)=0.5`）。
- `AVAIL_CONFIRM_TICKS=3` ⇒ 确认窗口 = 3×0.5s = **1.5s**：短于 1.5s 的瞬时下探被拒；连续 ≥1.5s 低于 6144 仍 BLOCK（硬门保留）。
- probe `free_mb_stable`：5×40ms ≈ **160ms** 突发中位，拒单点毛刺。

## 4. 红先证（red-first）
- RED（构造低于 6144）：`confirm_avail_gate(6000, 6144, streak=0/1/2)` 连续 3 次 → 第 3 次 `confirmed_low=True`（BLOCK）；`evaluate_resources(6000,...)="resource_avail_low"`（阈值未变）。e2e：`--avail-floor-mb 100000000` 于 preflight → BLOCKED（S11 语义保持）。
- 去抖反例：`confirm_avail_gate(6000,…)` 后 `confirm_avail_gate(14000,…)` → streak 归零、不 BLOCK（瞬时误读被拒）。
- GREEN（真实充足）：当前 ~14000MB，稳定读 ≥6144 → 不 BLOCK；适配器默认 floor 跑样例 → PASS。

## 5. 验证与回归
- 独立红先证脚本 `test_reports/r17_rerun3/_harness/redfirst_avail_gate.py`（纯函数 + e2e 两跑）。
- 适配器 `--selftest`（S11 preflight resource block 等）回归无损（debounce 只在 runtime watchdog，S11 走 preflight）。
- 器械自检：`instrument_consistent = abs(os_avail - psutil_avail)_max <= 64MB`。

## 6. 边界
- 仅改测试 harness（`test_reports/_harness/`、`test_reports/r17/_harness/`）；**未改** public/桥/核/cherry/modules/启动脚本。


## 7. 验证结果（本轮）
- 红先证：`evidence/redfirst_avail_gate.json` **10/10 PASS**（阈值保留：6000→BLOCK、14000→PASS；单次瞬时不停、连续 3 次停；OS/psutil/L.free_mb 一致）。
- 回归：`test_entry_adapter.py --self-test` → **ALL_PASSED=True**（S1–S21）。
- 重跑中资源门未再触发：offset-77 dev 运行期 avail ~11–14GB，4 个 R17 案（最长 104s）均无 `resource_avail_low`。
- 追加使能（非产品）：`stop_pilot_r17.py` root_k 延迟解析 + root_k pending 时抑制 idle 误判（应对 R-PANEL 注册滞后）。
- 结果：R17 门被 R-PANEL 阻断（DOM max 9 / label 0 / root_k 未解析），n=0；资源不再是阻塞。详见 `RESUME_REPORT.md`。
