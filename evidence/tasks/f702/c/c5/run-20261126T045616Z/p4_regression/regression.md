# C5 回归（m5）与形式执行记录

> 判定 owner ≠ 实现者 → 待独立复核。

## 1. 结构性保证：桥侧零改动

`u0_http_bridge.py` sha256 before = after = `A42C0A89F57148E870D52E93FCF539C9265796A482B734C3CF872BA3FAE554FC`（= A4 verdict 的 after 值）。
⇒ **A3 映射 / A4 delta 分类 / 丢帧计数代码逐字未动**，不存在回归面；下列测试为行为回归确认。

## 2. 桥侧（adapter 正式入口，均 PASS）

| 用例 | 入口 | 结果 | 证据 |
|---|---|---|---|
| `c5_bridge_probe.py`（500ms 缓存保留 / fresh 旁路 / fresh 计数 / 错误不缓存 / A4 delta 集+丢帧计数 / A3 durable mapper） | `test_entry_adapter.py` | **PASS**（rc=0） | `p3_bridge/adapter_probe/**` |
| `test_r15_stop_fresh_read.py`（真实 HTTP：fresh bypass 500ms 缓存、默认请求命中缓存、fresh 计数、header 等价、在途合流） | `test_entry_adapter.py` | **PASS**（rc=0，4/4） | `p3_bridge/adapter_r15b/**` |

> `p3_bridge/adapter_r15/` 的 `BLOCKED(approval_required: whole_timeout_s=150>120)` 为一次误设整轮墙的调用（未 spawn），由 `adapter_r15b`（120/120）重跑 PASS 取代。

`c5_bridge_probe` 自检关键值：`BRIDGE_READ_COALESCE_TTL_MS=500`；非 fresh 两次 `realCalls=1`（命中）；fresh `realCalls=2`（旁路）；`readCoalesceFreshRequests/Bypasses≥1`；错误注入后 `realCalls=2`（不缓存为成功）；`DELTA_EVENT_TYPES=[part.text.delta, session.next.reasoning.delta, session.next.text.delta]`；`sseDeltaDrops=3`；A3 mapper → `started/delta/ended` 且 ended 全文、重放 0 帧。

## 3. 主进程 vitest 回归（runner 机制证据，D1/D2/D5 同 precedent）

`p4_regression/vitest_regression.txt`：

| 文件 | 覆盖 | 结果 |
|---|---|---|
| `EurekaAgentService.d3WatchdogStateSource.test.ts` | D3 证据源 `/state` canonical + 失败关闭 | **2/2 PASS** |
| `EurekaAgentService.r15StopFresh.test.ts` | R15 E3 fresh 读 / mirror 复核 | **PASS** |
| `EurekaAgentService.r15StopBoundedFresh.test.ts` | R15 E11 有界 fresh（B1–B6） | **6/6 PASS** |
| `EurekaAgentService.f39W2Pure.test.ts` | f39 终止纯函数 | **PASS** |
| 汇总 | | **Test Files 4 passed / 1 skipped；Tests 40 passed / 5 skipped** |

`d5FrameMapping.test.ts`（需 `D5_FRAMES_JSON`）另跑 `p4_regression/d5_vitest.txt`：`D5_INPUT=mapped` + 复用 D5 真实 frames（`test_reports/f702/d/d5/run-20261126T041422Z/p1_frames/frames.json`）⇒ **5/5 PASS**。

> 说明：上述 vitest 文件均以「无输入时 skip」的既有约定运行；D5 文件在第一批因无 `D5_FRAMES_JSON` skip，已单独补跑。

## 4. 类型检查

`typecheck:node`（tsgo，`run_typecheck_node.py`，Python→node.exe）：**rc=0**（2.90s），`p4_regression/typecheck_node.txt`。
（adapter 对 tsgo 子进程同样判 `BLOCKED(resource_rss_high)`，child RSS 1.296GB；同 §2 口径记形式入口不适用。）

> 并发支线注：05:04 首次 rc=0；05:05–05:08 另一支线（f42 P1.9 / module16 TUI）在写 `src/main/services/EurekaTuiLauncher.ts`（mtime 05:08:02→05:08:08 持续变化），期间 tsgo 报该文件 `TS6133/TS2339/TS2554/TS2353`（`surfaceParent` 等）——**均不在 C5 写面**（`EurekaAgentService.ts` 零报错）。待该支线落定后复跑 **rc=0**，证非 C5 引入。

## 5. 未触碰面（sha 复核）

`execution.py` / `router.py` / `http_api.py` / `event_port.py` 前后 **SAME**（`p0/static_after.json.untouched_files`）。`public/**` 零写（工具层 deny 生效）。
