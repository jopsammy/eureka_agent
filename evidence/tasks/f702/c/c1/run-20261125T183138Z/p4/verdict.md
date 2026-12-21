# C1 / G13 · 判定（P4）—— **待独立复核**

> 判定 owner ≠ 实现者：本文件由 **C1 实现叶**起草，**不构成 C1 闭合**；点级三值 = `未闭合`。
> 闭合/接受由面-B leader / GN-004 / 人类裁定。live 腿（真实核窗口 N=103 端到端）无窗口 → `BLOCKED(kernel_window)`，不伪作 PASS。

## 一、P0 现状（改前取证 · `p0/f40/p0/forensics.json`）

- 静态：`fetch_session_busy` 使用 `GET /session/status`，无 `/state`。
- 功能（adapter 旧路径）：`path=/session/status`，**query_count=103，bytes=4842**。
- 模块 HTTP 边界（N 档，n=21）：全表 vs 定向（定向端点 `/session/{id}/state` 已存在）——

| 端点 | N=10 | N=20 | N=50 | N=100 | N=103 |
|---|---|---|---|---|---|
| 全表 `/session/status` bytes | 471 | 941 | 2351 | 4701 | **4842** |
| 全表 query_count | 10 | 20 | 50 | 100 | **103** |
| 定向 `/session/{id}/state` bytes | 395 | 395 | 395 | 395 | **395（≈374B 量级）** |
| 定向 query_count | 1 | 1 | 1 | 1 | **1** |
| 定向 p50（ms） | 0.98 | 0.70 | 0.66 | 1.03 | **0.98** |

**根因**：busy 查询按会话发起，却返回/聚合全表；每次轮询 O(N)。

## 二、实现（`p2/impl.md`）

`u0_kernel_adapter.py`：`fetch_session_busy` prokaryon(strict) 默认**定向** `GET /session/{id}/state`
（404⇒False；形状漂移⇒`KernelShapeError`；语义 busy⇔state=="busy"）；旧全表逻辑抽为
`_fetch_session_busy_full_table`（opencode legacy / `EUREKA_BUSY_DIRECTED=0` / `interrupt_session`
A_main_kernel 确认轮询使用，保 `status_poll` 计时契约）。`session/router.py` 零改动（`/state` 定向端点已有；改
`state()` 会触 A2 语义）。未用 readmodel 派生值做终止/lease。未触碰禁写文件（§六）。

## 三、判据逐条（四值 + 证据）

| 判据 | 阈值 | 实测（`p3/f40_final/.../green.json`，n=21） | 结果 |
|---|---|---|---|
| **query_count**（硬） | ==1 | target 全 N 档 **1/1** | `PASS` |
| **响应字节** | ≤512 | target **395B** 全 N 档 | `PASS` |
| **p50 时延** | ≤1.739ms | target N=10/20/50/100/103 = 1.072/0.710/1.003/0.815/**0.895** | `PASS` |
| p95 时延 | informational（P0 定一次） | target ≤1.473ms；全表臂出现对称 15-25ms 调度毛刺 ⇒ p95 不作硬门 | `informational` |
| adapter 实际请求路径 | 定向 | `fetch_session_busy` → `/session/{id}/state`，`hit /session/status=false` | `PASS` |
| busy 语义 | 5/5 | busy→True / idle→False / terminal→False / 404→False / drift→`KernelShapeError` | `PASS` |
| live 端到端（真实核窗口） | — | 无核窗口 | `BLOCKED(kernel_window)` |

**目标对比（N=103）**：全表 `103 query / 4842B` → 定向 `1 query / 395B / p50 0.895ms`（≈374B / 1.739ms 量级）。

## 四、红先证（两跑制 · `p1/f40/red/redfirst.json`）

- RED `module_full`（`/session/status` @N=103）：query_count=103 → 同一 judge `AssertionError`（`busy query_count=103 != 1`）。
- RED `adapter_old`（旧全表 replica）：path=`/session/status`，query_count=103，bytes=4842 → `AssertionError`。
- GREEN（`p3/f40_final`）：定向 query_count=1 / bytes=395 / p50≤1.739 / 语义 5/5 → 通过。
- `all_red = true`。

## 五、两门（`prereg.json`）

- CP-iter-G1：`prereg.json` mtime = `2026-11-25T18:36:14Z` < P1 首采样 start `2026-11-25T18:36:20Z` ✓。
- CP-iter-thr：阈值 spec 给定（非 UNMEASURED），无需 threshold_manifest；p95 依 spec「P0 可定一次」定为 informational。
- CP-iter-P2：实现只改实现（adapter），未改阈值/判据；RED 先于实现。
- CP-iter-P4：四值齐；判定 owner ≠ 实现者；本 verdict `待独立复核`。

## 六、回归

- `test_u0_kernel_backend_r13_5.py` + `test_u0_identity_passthrough.py` = **39 passed**（A_main_kernel status_poll 计时 + busy 形状 fail-closed 保留）。
- `test_u0.py` = **84 passed, 14 subtests**。
- `readmodel/test_readmodel.py` + `session/test_tx5_replay.py` + `session/test_terminal_route.py` + `session/test_r15_e9_sse_longconn.py`（A1/A5）+ `session/test_compat_opencode.py` = **47 passed**（C2/A1/A5 不回归）。
- `test_u0_governance_submission.py` + `test_r15_stop_fresh_read.py` = **61 passed**。
- 未触碰：`execution.py` / `http_api.py` / `test_run_revival.py` / `builtin_tools.py` / `u0_http_bridge.py` / `u0_governance_consumer.py` 的 sha256+mtime 前后一致（`p0/*_snapshot.json`）；`router.py` 零改动；`public/**` 未改。

## 七、既有失败交办：`c13ShortCircuit` P-1 计时断言（归因结论）

- **对象**：`cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.c13ShortCircuit.test.ts:372-403` P-1；断言 = 预检腿②(桥 status) 与腿③(核 busy 对账) 的**首访时刻差 < 100ms**；D1 叶报实测 **162ms**（≈腿②延迟 150ms + 开销 = 串行签名）。
- **归因（相对 C1）**：**既有、非 C1 引入，亦不能由 C1 修复**。理由：
  1. 该测试是 **cherry 主进程**单测，腿②/腿③ 的 HTTP 全部由 `installFetchRouter` **mock**，**完全不经过** Python `u0_kernel_adapter`（C1 写面）；
  2. 断言测的是两腿**并发启动**（`EurekaAgentService.ts:5924` 用 `Promise.all`），162ms≈串行签名 ⇒ 属 **T-cherry-main（D 车道）** 的腿并发/调度问题，与「busy 读快慢」无关（即使 busy 更快，mock 延迟固定 150ms、断言仍看**起始时刻差**）；
  3. C1 写面禁写 cherry（`EurekaAgentService.ts` 属 T-cherry-main 串行车道），且该失败不因 C1 的 Python 改动而变。
- **处置**：**移交 T-cherry-main / D 车道 owner**（D1/D 组）复跑并定位腿③是否被同步前置阻塞；C1 **不修**（越写面 + 机制上不可达）。登记为本支线**非 C1 归属的既有残差**，不计入 C1 判据。

## 八、残余 / 回退

- **live 腿** `BLOCKED(kernel_window)`：真实核窗口 N=103 端到端 busy 定向未验证。
- **D8 接口**：renderer 哨兵（面-D D8）当前经 bridge `/api/session/status`（全表）消费，**不属 C1 写面**（bridge 禁写 + D8 面-D）；C1 提供 adapter 侧定向 busy（governance consumer 已受益），D8 自身的定向/订阅切换属面-D。
- **回退开关**：`EUREKA_BUSY_DIRECTED=0`（或 opencode legacy 后端）→ 逐字旧全表路径。
- **A_main_kernel 确认轮询**：本支线保持全表轮询（`status_poll` 契约钉定）；如需定向，须由 A_main_kernel owner 连同其计时测试一并改（C1 不擅动）。

## 九、结论（待独立复核）

机制级（通道 A 进程内装置）**PASS**：query_count=1（全 N 档）、bytes=395（≤512）、p50≤1.072ms（≤1.739）、
adapter 实际走 `/session/{id}/state`、busy 语义 5/5、红先证全红、A1/A5/C2 与 u0 回归全绿。
**live 腿 `BLOCKED(kernel_window)`；点级三值 `未闭合`。本叶不宣称 C1 闭合**，提请面-B leader / GN-004 / 人类独立复核。
