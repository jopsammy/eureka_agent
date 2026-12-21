---
timestamp: "2026-11-26 22:30:00"
issue_id: "模块i-20261126-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/cold/service.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/cold/test_cold.py"
  - "d:/eureka_agent/test_reports/f702/d/d6/live/incident_recovery/redfirst_error_backoff.py"
  - "d:/eureka_agent/test_reports/f702/d/d6/live/incident_recovery/RECOVERY.md"
affected_modules: ["模块i_EurekaProkaryon"]
---

# F702 事故 · prokaryon `_error_backoff` 溢出导致共享核 23336 crash-loop 修复

> 授权：人类 2026-11-26 裁决 A「修缺陷 + 协调重启共享核」。
> 事故发现：F702 面-D D6 通道 B（MDLT live 真测）收尾窗口。

## 第一章：问题分析

- **问题现象**：共享核 prokaryon `23336` DOWN（`/healthz` 不可达）；`kernel_standalone --status`：guardian `alive=false`、lease stale（pid 6460 state=ready）、`kernelHealthy=false`、`freshness=blind`；桥 `8770` `kernelChannel=down`。基线 dev `5173`/API `23333` 仍 200（eureka 侧不可用）。
- **影响范围**：所有 attach 共享核 23336 的支线（面-B/面-C/人类 Cherry eureka 侧）eureka 功能不可用。
- **根因**：`modules/模块i_EurekaProkaryon/cold/service.py:415` `_error_backoff`：
  ```python
  return min(self._error_backoff_ms * (2 ** exponent), self._max_error_backoff_ms)
  ```
  `_error_backoff_ms` 为 float（默认 200.0）；`2 ** exponent` 在 `exponent` 极大时是超出 float 表示范围的大整数，`float * int` 抛 `OverflowError: int too large to convert to float`；`min` 在乘法之后已无效 ⇒ 错误处理路径自身抛异常 ⇒ crash-loop ⇒ guardian 死。

## 第二章：修复方案

- **方案**：在乘法前封顶 `exponent = min(exponent, 30)`。`2**30 ≈ 1.07e9`，乘 float 不溢出，且已远超任何合理 `max_error_backoff_ms`（5000.0），`min` 仍取上限。
- **替代方案与否决**：① 先 `min(2**exponent, cap/backoff)` 再乘——等价但改动更大；② 改 float 运算顺序——仍可能溢出。取最小 cap 方案。
- **风险评估**：正常路径 `consecutive=1..30` 结果不变（200→400→…→5000）；cap 30 远大于实际达到上限所需（`2**5*200=6400>5000`，实际 6 次即封顶），无行为副作用。
- **回退**：删除 `exponent = min(exponent, 30)` 一行即回原逻辑（但会复现溢出，不建议）。

## 第三章：实现步骤

- [x] `cold/service.py` `_error_backoff` 增加 `exponent = min(exponent, 30)` + 事故注释。
- [x] `cold/test_cold.py` 新增 `test_error_backoff_overflow_guard_regression`（`ColdPlaneService.__new__` 绕过构造，断言 `_error_backoff(2000)==5000.0` + 正常路径 1..6 不变）。
- [x] 红先证固化脚本 `test_reports/f702/d/d6/live/incident_recovery/redfirst_error_backoff.py`（RED=修前表达式必 OverflowError / GREEN=真实方法封顶 / NORMAL 不变）。
- [x] 共享核恢复：`u0_kernel_standalone --stop`（清 stale）→ `--backend prokaryon --port 23336 --truth-db ... --provider-contract ... --model-ref ...`（详见 RECOVERY.md）。

## 第四章：预期效果

- **验证方式**：
  - 红先证：`python test_reports/f702/d/d6/live/incident_recovery/redfirst_error_backoff.py` → `PASS`（RED=True / GREEN=5000.0 / NORMAL={1:200,5:3200,30:5000}）。
  - 回归单测：`pytest modules/模块i_EurekaProkaryon/cold/test_cold.py -k error_backoff` → `1 passed`。
  - 运行期：`:23336/healthz`=200、`freshness=fresh`；桥 `:8770/healthz` `kernelChannel=up`。
- **回滚方案**：删 cap 行；回退共享核为原参数启动。

## 关联代码

- `modules/模块i_EurekaProkaryon/cold/service.py`（`_error_backoff`，+4 行注释/1 行 cap）
- `modules/模块i_EurekaProkaryon/cold/test_cold.py`（新增回归单测）
- `test_reports/f702/d/d6/live/incident_recovery/`（RECOVERY.md / restart_prokaryon.py / redfirst_error_backoff.py / guardian 日志）

## 已知后续（不属本修复，登记）

- `COLD_TERMINAL_DUPLICATE` 持续错误环（backoff 已封顶 5000、核稳定未崩）——需另立工单追根因。
- guardian reader 线程 `UnicodeDecodeError`（良性日志健壮性缺陷）——另立。
