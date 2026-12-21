# B3 / G09 · P2 实施与修形（实现者视角）

> 依据：`p0/forensics.md`（改前终态不 release，active-but-terminal 实证）+ 父锚点 `topology.md §八 B3`「不在最后事实前 release」+ `checklist.md §二 B3`「terminal lease active→released；无 FENCING_STALE」。
> 纪律：只写 `session/execution.py`（T-exec）+ 证据；**未动** `aep/**`（无需改）、`public/**`、`builtin_tools.py`、`model_runner.py`/`tool_intent.py`、cherry、`current-note.md`；不改 B1 阀触发/终态语义；不放宽 fencing。

## 一、设计

1. **终态后释放 lease**：在唯一 durable 终态写路 `_terminate_locked` 中，`port.request_terminal(...)` **返回之后**（终态已 durable）调用 `_release_lease_on_terminal_locked`，把 lease `active→released`。→ 满足「release 发生在最后一条 durable 事实之后」。覆盖：正常完成 `_finish_turn`、失败 `_fail_model`/`_fail_locked`、安全阀 `_on_model_cancelled`/`_ensure_turn_terminal`、interrupt。
2. **终态 + release 与续租/重开互斥**：`_terminate_locked` 全程持 `sess.lock`（RLock，可重入），使「写终态 + 释放」原子、用与终态一致的 token；避免心跳在 release 后误续租。
3. **续租终态守卫**：`_maybe_renew_locked` 顶部加 `if sess.state == _TERMINAL: return`；release 后不再对 released lease 发起 renew（防误触发 `EUREKA_FENCING_STALE`）。
4. **adopt-closed 释放**：`adopt_session` 接手「账本最新=terminal」的已关闭会话时，在 `_acquire_lease` 后立即释放取得的 lease（`_release_lease_quietly`）——封死「死分片恢复 replay / 迁移 adopt」在终态会话上残留 active lease 的泄漏。后续 `prompt` 走 run 复活（renew 失败→acquire 新 token）。
5. **E12 不动**：`reclaim_expired_leases`/`_reclaim_*` 未改；它只处理 busy+过期，接管后置 idle，不写 terminal、不 release。两条路径互不夺权。

## 二、改动文件 + 行号 + diff 摘要

### `modules/模块i_EurekaProkaryon/session/execution.py`（sha256 `aea301f…` → `37429ed209c8f7a83b943f8893022e541f6a5747a80337f2f103c7abd0a48303`）

| 区段 | 行号（改后） | 摘要 |
|---|---|---|
| 新增 `_release_lease_on_terminal_locked` | 566-584 | best-effort `controller.release(sess.fencing_token, executor_id, shard_id)`；失败仅探针、不回退终态 |
| `_maybe_renew_locked` 终态守卫 | 692-708 | 顶部 `if sess.state == _TERMINAL: return`（release 后不误续租） |
| `_terminate_locked` | 1332-1365 | 全段 `with sess.lock:`；`request_terminal` 返回→置 terminal→末尾调用 release（1365） |
| `adopt_session`（closed） | 1813-1819 | `closed and lease` → `_release_lease_quietly` + 清 executor_shard_id/pid |

**未新增 lease 语义契约**；不触 `public/**`；无 s0601（详见判定 §六 闸门）。

## 三、写面纪律（pre/post sha256 对账，`p2/snapshot_diff.json`）

- changed：**仅** `session/execution.py`（本叶写面，预期）。
- unchanged：`aep/**`（无改动）、`public/**`（全量、sha256 全同）、`session/http_api.py`、`session/router.py`、`session/config.py`、`session/builtin_tools.py`、`session/model_runner.py`、`session/tool_intent.py`、`modules/模块0_核适配层/u0_http_bridge.py`（本次窗口内 sha256 均未变，无需按并行兄弟区分归属）。

## 四、工具链事实（探针器械）

- stock `FakeEventPort.release()/renew()` 签名缺 `shard_id`（与 `AepController` 契约漂移）→ `controller.release` 在 stock fake 上抛 `TypeError`（被静默捕获，故 fake 单测里 lease 实际不释放）。探针用 `ConformantFakePort` 仅补签名、委托同一内存语义，使真实 `controller.release` 路径可执行；m4 用真实 `event.lease.LeaseStore` 验证 token 轮换与并发 renew。

## 五、回归（经唯一入口 `test_entry_adapter.py`）

| 套件 | 结果 | 证据 |
|---|---|---|
| B3 探针 m1/m2/m3/madopt/m4 | 5/5 PASS | `p3/green/` |
| E12 lease reclaim（m5） | 8 passed | `p3/regress-e12/` |
| cancel + execution（26） | 26 passed | `p3/regress-exec/` |
| tx4 + tx6 + run_revival（8） | **7 passed / 1 failed** | `p3/regress-txfence/` |
| r15 run_contract + authority + terminal_route（16） | 16 passed | `p3/regress-r15/` |
| B1 探针 V1–V4（red/green）+ step5（9） | 9/9 PASS | `p3/regress-b1/` |

**唯一失败 = `test_run_revival.py::test_run_revival_after_terminal`**：终态 release 后，同 run 迟到写入由 fencing 先判 → `EUREKA_FENCING_STALE`（lease_state=`released`），而该 R15 e2e 用例硬钉旧码 `EUREKA_SESSION_TERMINAL`。这是 B3「terminal⇒released」的**预期语义取代**（且 fencing-first 是更强封口），非功能回退。**改测试/契约超出本叶写面授权** → 见判定 §六 闸门包。

## 六、残余 / 回退

- **闸门（须父/人类裁决）**：`SESSION_TERMINAL → FENCING_STALE` 的 late-write 码变化；详见 `p4/verdict.md §六`。判定 owner ≠ 实现者。
- 回退：B3 回退 = 移除 `_terminate_locked` 末尾 release 调用与 `adopt` closed 释放段，保留 `_maybe_renew_locked` 守卫即回到「仅 E12」。
- 探针器械：stock `FakeEventPort` 签名漂移（release/renew 缺 `shard_id`）为测试双缺陷（非本叶写面），已在探针用 conformant 子类规避并登记。
