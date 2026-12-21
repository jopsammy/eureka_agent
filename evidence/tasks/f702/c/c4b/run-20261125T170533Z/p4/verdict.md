# C4b / G05 · P4 定论（实现者视角 · 待独立复核）

> run：`test_reports/f702/c/c4b/run-20261125T170533Z/`
> **判定 owner ≠ 实现者**：本文件只给实现者视角判定；未外置独立复核 → 不得据此宣称 C4b 点闭合。

## 1. 三值 / 四值

| 对象 | 结论 |
|---|---|
| C4b 点（闭合态） | **未闭合** |
| 通道 A 机制级（六项） | **PASS** |
| 通道 B / live 腿（真核/Cherry 并发饱和） | **BLOCKED(kernel_window)**（无隔离实例窗口；他路实例在场，按 §4.15 未起隔离栈） |
| 迭代轮次 | round 1，P2 未 FAIL（RED 为预期反事实失败），无需开新轮 |

## 2. 六项判据逐条（`p3/green.json`）

| 判据 | 阈值 | 实测 | 判定 |
|---|---|---|---|
| m1 达预算新连接被拒 | `==1` | 3 占满后第 4 → **503** | PASS |
| m2 Retry-After 存在且非 0 | `==1` | `Retry-After: 1`（整数≥1） | PASS |
| m3 未饱和不拒 | `==1` | 预算 3 开 2 → 全 200 | PASS |
| m4 槽位释放后可再连 | `==1` | 关一个占用后新连接 → 200 | PASS |
| m5 护栏关（回退）不拒 | `==1` | guard=0 预算=1 开 2 → 全 200 | PASS |
| m6 A1 四项回归 | `==1` | 0.0/s、10048=0、21/21、ledger_but_not_live=0 | PASS |

`all_ok = true`。执行经唯一入口 `test_entry_adapter.py`（`p1/f40` RED、`p3/f40d` GREEN），code-level watchdog armed（110s），实际 wall≈3.2s。

## 3. 红先证（两跑制）

- **RED**（`p1/red_first.json`，guard=0 旧行为，预算=1 开 2）：m1=0、m2=0 → **assertions_raised=2/2，RED_CONFIRMED**（超预算不拒、无 Retry-After）。
- **GREEN**（`p3/green.json`）：m1/m2=1，新增行为由修复承载。
- 说明：m3/m4/m5/m6 为**不变量/回归**判据（旧代码亦满足）；其反事实即「过激护栏」方向，本探针以 m5（护栏关）+ m4（释放）覆盖边界。逐 metric 的 RED 仅对发生行为变化的 m1/m2 成立，余者按不变量证据登记。

## 4. Retry-After 取值依据

`_sse_retry_after_s()` = `max(1, min(30, ceil(max(idle_poll_s, 1.0))))`：以 SSE 空闲回收节拍为下界（≥1s）、上界 30s 防过长；**可计算、非 0 占位**。缺省 idle_poll=0.5s ⇒ 取 1s。

## 5. 残余与回退开关

- 回退：`EUREKA_SSE_ENTRY_GUARD=0` 移除入口护栏（逐字节旧行为）。
- 预算覆盖：`EUREKA_SSE_ENTRY_MAX` / `EUREKA_BRIDGE_SSE_MAX_CONNECTIONS` / `U0_SSE_MAX_CONNECTIONS`。
- **预算单点跨模块口径**：C4a `u0_capacity_params.SSE_MAX_CONNECTIONS` 与本文 `_sse_entry_budget` 缺省同式（2×worker），运行期以**同一 env** 对齐；**不跨模块 import**（守 `rules-4 §4.3` 模块边界）。若后续需绝对单源，建议由维护方决定是否经 public 契约投影（不在本叶范围）。
- live 腿 `BLOCKED(kernel_window)`：解除条件 = 隔离实例窗口（独立 offset + 独立 userData/CDP + OFFSET_REGISTRY 登记）。

## 6. 未触碰文件（mtime 证据）

本叶写面仅 `session/http_api.py`（mtime 2026-11-26T01:05:17）与 `session/router.py`（01:17:37）。`session/execution.py` mtime 01:02:59 **未变**（本叶未写）。`u0_http_bridge.py`（01:09:33）与 `config.py`（01:10:56）mtime 变化来自**并行 A3/B1 叶**（非本叶；本叶从未写这两个文件）。`public/schema/prokaryon/event_envelope.schema.json` 未变（2026-11-25T23:34:33）。
