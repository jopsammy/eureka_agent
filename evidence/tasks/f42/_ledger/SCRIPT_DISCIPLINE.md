# f42 脚本纪律（强制 · 2026-11-27 事故后立）

> 适用：f42 支线的一切 Python / PowerShell / Node 脚本与装置——**包括一次性探针、临时服务、适配器、harness、验证脚本**。
> 不因「不是 MDLT 正式案」而豁免。

## 一、事故登记

| 项 | 事实 |
|---|---|
| 时间 | 2026-11-27 13:05–13:44 |
| 触发 | 7C-1 叶在临时验证中起 `%TEMP%\opencode\f42_bridge_8774.py` |
| 违规 | 该脚本**无代码级时间墙**、无迭代上限、无自终止；任务被取消后进程存活并占用 8774 |
| 后果 | 主线程发现后按 PID 8168 精确清除；8770 未受影响；桥代码本身完整（14 单测全过） |
| 判定 | **违反 AGENTS §4.16 第 4 条（代码级时间墙）**；非 MDLT 案亦不豁免 |

## 二、硬规则

1. **代码级时间墙**：每个脚本必须有内部 watchdog（线程/timer + 可中断等待 + 每轮 `check()` + `finally` 清理）。外部 `subprocess(timeout=)` 只是第二层，**不得单独作为时间墙**。
2. **迭代上限**：任何 `while`/重试/轮询必须有显式 cap；禁止无界循环。
3. **时限**：单步 ≤30s / 单案 ≤120s / 整轮 ≤300s。超时即停、落 partial 证据、不得报产品红绿。
4. **临时服务**：必须绑定已登记端口（或 ephemeral 后打印实际端口）、启动即打印 `pid`、自带 deadline 自终止、`finally` kill 自身 PID；不得依赖主线程事后清理。
5. **可观测**：脚本 summary 必须含 `deadline_s` / `iterations` / `wall_ms`；缺这些字段 = 未按纪律执行。
6. **例外**：确需 >300s 或 >120s 的单轮，必须**跑前**取得人类显式授权并记录授权引用；未获批 = 不得执行。
7. **MDLT 正式案**：仍必须经 `test_reports/_harness/test_entry_adapter.py`；本纪律是叠加，不替代。

## 三、委派强制条款（每个 f42 委派必须逐字包含）

> 「本任务的一切脚本必须内建代码级时间墙（watchdog 线程 + 每轮 check + finally 清理 + 迭代上限），单步 ≤30s / 单案 ≤120s / 整轮 ≤300s；外部 subprocess timeout 只作第二层；临时服务启动即打印 pid 并自带 deadline 自终止；超时即停并落 partial 证据。无时间墙 = 第一等工程事故。」

## 四、共享实现

- 共享助手：`test_reports/f42/_harness/deadline.py`（`Deadline` / `watchdog()` / `run_with_wall()`）。
- 已改造脚本与证据：见 `SCRIPT_DISCIPLINE_AUDIT.md`（由纪律改造叶产出）。
