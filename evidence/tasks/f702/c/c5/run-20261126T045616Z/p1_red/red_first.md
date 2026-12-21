# C5 红先证（两跑制）· RED → GREEN

> 判定 owner ≠ 实现者 → 待独立复核。
> 测试：`cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.c5ExplicitFresh.test.ts`。
> 同一断言两输入：RED = `C5_MODE=red`（subject = **改前**生产轮询形态：非 fresh coalesced，逐拍回放 120ms TTL）；
> GREEN = `C5_MODE=green`（subject = 改后 `__pollKernelSessionIdleForTest`，默认显式 fresh）。
> 运行器：`run_vitest_c5.py`（node.exe via Python subprocess，代码级时间墙 + 心跳；非 PIPE）。

## RED（改前形态）— `p1_red/vitest.txt`

- 结果：`Test Files 1 failed (1)` / `Tests 2 failed | 3 skipped` / `EXIT_CODE=1`。
- **m1 一条（C5-R1，期望失败）**：`RED: 改前无显式 fresh=1: expected 0 to be greater than 0`；自检 `[C5-SELFCHECK-RED-M1]` `freshCount=0`。
- **m4 一条（C5-R2，期望失败）**：`RED: 确认滞后 dt=130ms: expected false to be true`；自检 `[C5-SELFCHECK-RED-M4] {"fetchCalls":2,"freshCount":0,"idle":false,"elapsedMs":130}`。
- 判读：改前停止链**零 fresh**，kernel 实际已 idle 仍因 EAS 120ms TTL 回放旧 busy，确认滞后 **130ms**（桥 500ms 微缓存会使真实场景更久）。

## GREEN（改后）— `p2_green/vitest.txt`

- 结果：`Test Files 1 passed (1)` / `Tests 3 passed | 1 skipped` / `EXIT_CODE=0`。
- 自检原文：
  - G1（m1/m4）：`{"fetchCalls":2,"urls":["…/api/session/status","…/api/session/status?fresh=1"],"idle":false,"elapsedMs":1}`
  - G2（m2）：`{"fetchCalls":2,...}`（非 fresh 两次仅 1 次实算=缓存命中；fresh 第 2 次实算=显式旁路）
  - G3（m3）：`{"fetchCalls":3,...,"result":"unknown"}`（fresh 连续不可达 ⇒ unknown，不静默当新鲜）
- 判读：显式 fresh 后同一断言全绿；确认时延 130ms → **1ms**。

## 时延对比（m4）

| 形态 | fresh 请求 | 确认 idle 时延（机制级） |
|---|---|---|
| RED（改前非 fresh） | 0 | **130ms**（EAS 120ms TTL 即时下限；桥 500ms 可再放大） |
| GREEN（改后显式 fresh） | ≥1（`?fresh=1`） | **1ms** |

> 不以加大超时/缩短轮询凑绿：轮询间隔两跑同参（10ms），差异只来自「fresh 旁路 vs 回放 TTL」。

## 形式入口说明

vitest main 项目 boot RSS ≈ 1.13–1.19GB > adapter 默认 1GB 门（AGENTS §4.16；2048MB 例外仅限 renderer-browser/web typecheck）⇒ adapter 对 vitest 子进程判 `BLOCKED(resource_rss_high)`（`p1_red/adapter*`）。与 D1/D2/D5 同 precedent：vitest 机制证据走专用 runner 并落原始 `.txt`，**不写 adapter PASS**；形式入口维度记 `UNDECIDABLE(entry_not_applicable)`。Python 探针（桥侧）仍走 adapter 且 PASS（见 `p3_bridge/`）。
