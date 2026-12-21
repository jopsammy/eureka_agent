# A1 / G01 · P0 机制取证（实现者视角；待独立复核）

> run: `test_reports/f702/a/a1/run-20261125T161046Z/`
> 证据原文：`p0/forensics.json`（探针 `a1_probe.py --mode forensics`，2026-11-25T16:1xZ）
> 装置：进程内真实 `_serve_sse` + 真实 `RouterService` + 真实 `GatewayEventPort`（keep-alive 池）→ 127.0.0.1 fake shard（HTTP/1.1，计数接受的 TCP 连接）。未启动/未重启共享核/桥；未使用共享端口。

## 一、取证事实（四项）

| # | 试验 | 观测 | 结论 |
|---|---|---|---|
| F-1 | legacy 连接路径（每请求 `urlopen`，= gaps.json G01 旧机制）3 会话 × 3s | 新建连接 **134 次 / 3.009s = 44.54 连接/s**；终端仍送达 3/3 | G01 原始机制 = **每 50ms 轮询每请求新建 TCP** → 端口 churn（审计 16.22/s 同量级；此处会话数更少但节奏更快） |
| F-2 | 当前连接路径（`GatewayEventPort._get` = keep-alive 池）6 会话 × 5s | 新建连接 **0 次 / 5.016s = 0.0 连接/s** | **连接复用已在场**（R15 W1-E9 的池化，event_port.py mtime 11/23），m1 现已满足「≈0」 |
| F-3 | 读面瞬态错误：注入 1×WinError 10048（connect 处）+ 503 序列，随后 21 会话 terminal | 注入 10048=1；**流被服务端关闭**（SSE 数据流出现非 SSE 文本，`stream_garbage=true`）；**terminal 送达 0/21**；`ledger_but_not_live=21` | **当前仍可复现「账本有终态 / live 未送达」**：任一次读面瞬态错误（含 10048）都会让 `_serve_sse` 抛出 → SSE 循环退出 → terminal 帧根本未写出 |
| F-4 | 订阅时序：连接建立后 8ms 内追加 terminal | 送达 1/1，**latency=8.2ms** | **(b) 订阅时序竞态不成立**（连接后立即可取；游标从 -1 起读）。无证据支持 b。 |

补充（游标/写帧）：

| # | 试验 | 观测 | 结论 |
|---|---|---|---|
| F-5 | 首帧 `flush()` 抛 `BrokenPipeError` 时共享 live 游标是否推进 | 当前代码：`cursor_after` 已推进（`advanced_after_failed_flush=true`），且 flush 失败 | **(c) 写帧丢失放大器**：共享 live 游标在 **flush 成功之前** 推进 → 未真正送达的行被后续连接当作「已读」跳过（at-most-once 泄漏） |
| F-6 | 第二消费者（无 Last-Event-ID）连接 | consumer A 收到 terminal；consumer B **收不到同一 terminal**（tail 由 live 游标种子） | **(a) 游标作用域**：live 游标是进程级、跨消费者共享；与 R15 E9 的 tail 契约一致（E10-a 已登记边界），本次不改 E9 语义，仅登记为边界事实 |

## 二、根因判定

- **G01 原始主因（端口 churn）**：50ms 忙轮询 × 每请求新建 TCP → ephemeral 端口耗尽 → 连接失败（10048）→ SSE 循环退出 → terminal 未投递。**该机制在现状代码已由 keep-alive 池消除（F-2 = 0.0/s）**。
- **仍存活的致丢路径（本次要修）**：
  1. **写帧丢失（c）**：读面瞬态错误（`EUREKA_SHARD_DOWN` / `EUREKA_NOT_READY` / `OSError` 含 10048）未被 SSE 循环吸收 → 整个流退出 → terminal 帧未写出（F-3 0/21）。
  2. **游标失效（a，放大器）**：共享 live 游标在 flush 成功前推进 → 一旦写失败/断连，重连会跳过未真正送达的行（F-5）。
- **(b) 订阅时序竞态：证据不足/不成立** —— F-4 显示连接后 8ms 内即可取到 terminal；未观测到「注册前发生即永久丢失」的路径（durable 账本 + 游标回放兜底）。

> 实现者视角判定：`(c) 写帧丢失（读面瞬态错误导致循环退出）为主 + (a) 游标先推进后 flush 为放大器；b 不成立`。**待独立复核**（判定 owner ≠ 实现者）。

## 三、修形（进入 P2）

1. `_serve_sse`：对读面瞬态错误做**有界重试**（不退出流）；仅连续超预算才失败（保持 fail-closed）。
2. `_serve_sse`：共享 live 游标改为**整批 flush 成功后**推进（写失败即不推进 → at-least-once）。
3. `_serve_sse`：50ms 固定忙轮询 → **控制面活动唤醒 + 有界空闲回收**（活动期 50ms / 空闲 500ms，`EUREKA_SSE_A1_FIX=0` 恢复旧语义作回退）。
4. 不改 E9 的 `full/tail/after-seq/Last-Event-ID` 语义（E10-a 跨消费者边界登记，不在本叶改）。
