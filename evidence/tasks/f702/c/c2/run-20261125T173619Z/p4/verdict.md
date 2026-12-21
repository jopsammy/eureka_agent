# C2 / G14 · 判定（P4）—— **待独立复核**

> 判定 owner ≠ 实现者：本文件由 **C2 实现叶** 起草，**不构成 C2 闭合**；点级三值 = `未闭合`。
> 闭合/接受由面-B leader / GN-004 / 人类裁定。live 腿无窗口 → `BLOCKED(kernel_window)`，不伪作 PASS。

## 一、P0 现状（改前取证 · `p0/run/p0/forensics.json`）

| 项 | 改前实测（601 事件 / 单会话） | 判定 |
|---|---|---|
| `catch_up` p50 | **898.9 ms**（5 样本 871–970ms） | 超 350ms 阈值 |
| 单轮事务数 | **601** `BEGIN` / **601** `COMMIT`（逐行 apply 逐行事务） | 根因确认 |
| router 取历史 | `_replay_messages` → `port.fetch_events` 原始重放；无 readmodel | 绕过 readmodel |
| router `/state` | shard HTTP | 权威路径（STAY） |
| 接入缺失点 | `router.py` 无 `readmodel` / `catch_up` 引用 | 未接入 |
| seed | 601 事件（EventStore.append + LeaseStore 真实信封） | 见 seed_ms=1011.8 |

**根因**：`ReadModelProjector.catch_up` 每条事件一次 `apply`（=一次 `BEGIN IMMEDIATE`/`COMMIT`），N 事件 N 事务 → 冷投影线性放大。

## 二、实现（`p2/impl.md`，顺序：先 catch_up 批事务 → 再接 router 读路径）

- `readmodel/projector.py`：`catch_up`/`apply_many` → `_apply_batch`（**物化+校验在写事务之外 → 单事务批量应用**）。N 次写锁降为 1；账本读在锁外（不反压写路径）；异常整体回滚。单事件 `apply` 语义不变。
- `contracts/readmodel_contract@0.md`：§三 增「批事务」条 + §八 changelog `0.1.0→0.1.1`（**PATCH，无 schema/语义变更**，`@0` 文件名不变）。
- `session/router.py`：新增惰性 readmodel 读面（`_ensure_readmodel` / `_readmodel_catch_up` / `readmodel_state` / `_readmodel_messages` / `readmodel_stats`），`_replay_messages` 优先 readmodel、否则原样回退；`state()` 仍 shard 权威（INV-B-1，A2 出口不动）；shutdown 收口。A1 唤醒 / A5 去扇出代码未改。

## 三、判据逐条（四值 + 证据）

| 判据 | 阈值 | 实测 | 结果 | 证据 |
|---|---|---|---|---|
| catch_up p50 | ≤350ms | **27.26ms**（min 23.6 / max 33.7，n=21） | `PASS` | `p3/f40_green/green/green.json` |
| catch_up 事务数 | ==1 | **21/21 == 1** | `PASS` | 同上 |
| 热读 state p50 | ≤1ms | **0.0242ms**（max 0.141） | `PASS` | 同上 |
| 热读 messages p50 | ≤1ms | **0.5458ms**（max 0.857） | `PASS` | 同上 |
| 回压（append 失败） | ==0 | **0** | `PASS` | `p3/f40_backpressure/backpressure/backpressure.json` |
| 回压（append max） | ≤500ms | **138.4ms**（10 轮 catch_up 并发 / 7 append，p50 3.7ms） | `PASS` | 同上 |
| router readmodel 接入 | 成立 | `available=true`，`catchup_rounds=1`，`applied_total=601`，msg=50 / roles=[user] | `PASS` | `p3/f40_router/router/router.json` |
| 账本不变（只写 rm_*） | == | 601 → 601 | `PASS` | 同上 |
| **live 端到端** | — | 无核窗口 | `BLOCKED(kernel_window)` | — |

## 四、红先证（两跑制 · `p1/f40/red/redfirst.json`）

- RED `catch_up`：逐行 apply p50 **1081.8ms** → `judge_catch_up` 抛 `AssertionError`（复现根因）。
- RED `hotread`：`EUREKA_ROUTER_READMODEL=0` → `judge_router_integrated` 抛 `AssertionError`（readmodel 缺失）。
- RED `backpressure`：持写锁 0.5s 坏投影 → append **551.1ms** → `judge_no_backpressure` 抛 `AssertionError`。
- GREEN：批事务 / readmodel 接入 / 短锁投影 → 三 judge 正向通过。
- `all_red = true`（三 metric 均能红）。

## 五、两门（`prereg.json` mtime = `2026-11-25T17:36:41.151Z` < P1 首采样 `17:41:06Z`）

- CP-iter-G1 ✓（prereg 早于 P1）。
- 阈值 spec 给定（catch_up≤350ms / 热读≤1ms / 回压=0），非 UNMEASURED，无需 threshold_manifest。
- CP-iter-P2 ✓（实现只改实现，未改判据/阈值）。
- CP-iter-P4：判定 owner ≠ 实现者；本 verdict `待独立复核`。

## 六、回归

- `readmodel/test_readmodel.py` + `session/test_tx5_replay.py` + `session/test_terminal_route.py` = **27 passed**。
- `session/test_r15_e9_sse_longconn.py`（A1/A5 去扇出/长期连）= **1 passed**。
- 未触碰：`execution.py` / `http_api.py` / `u0_http_bridge.py` / `u0_kernel_adapter.py`（mtime 前后一致，见 `p0/snapshot.json`）；`public/**` 未改。

## 七、残余 / 依赖 / 回退

- **live 腿** `BLOCKED(kernel_window)`：真实核窗口内端到端 catch_up / 热读 / 回压待后续窗口。
- readmodel 仅在 db 可解析（`EUREKA_READMODEL_DB` / `EUREKA_TRUTH_DB` / `port.db_path`）时接入；否则 fail-open 旧路径（不改 A1/A5）。
- **C1 依赖提示**：C1 定向 busy 可复用 `readmodel_state()` / `readmodel_stats()`（派生只读入口；**非权威**，不作终止/lease 裁决）。
- 回退：`EUREKA_ROUTER_READMODEL=0` 关闭 router readmodel 读路径（逐字节回退 `_replay_messages` 原始重放）。

## 八、结论（待独立复核）

机制级（通道 A 进程内装置）全臂 `PASS`：catch_up 27.26ms/单事务、热读 ≤0.55ms、回压 0、router 接入成立、红先证全红。**live 腿 `BLOCKED(kernel_window)`**，点级三值 `未闭合`。**本叶不宣称 C2 闭合**，提请面-B leader / GN-004 / 人类独立复核并裁定。
