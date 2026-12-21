# B3 / G09 · P0 取证（改前事实，可复算）

> 叶：F702 面-B ⑥执行引擎支线 B3（G09 lease 终态释放），T-exec 唯一写者（`session/execution.py` + `aep/**`）。
> run-scoped：`test_reports/f702/b/b3/run-20261125T173546Z/`。改前 `execution.py` sha256 = `aea301f262214d8d18a3e19a6a62f3ce6ac55def488168b1bca612a0525d100a`（与 B1 冻结基线一致，说明 B1 未回退）。
> 复算：`python p0/forensics.py`（脚本内置，产出 `pre_edit_snapshot.json` + `forensics.json`）。

## 一、lease 完整生命周期与所有分支（改前）

| 阶段 | 位置（`execution.py`） | 行为 |
|---|---|---|
| acquire | `create_session`→`_acquire_lease`:478/544；`_ensure_lease_locked`:655；`_reopen_run_locked`:629(回退)；`adopt_session`:1735；`_reclaim_locked` 接管:1532 | token 来自 gateway；写入 `sess.fencing_token` |
| renew | `_maybe_renew_locked`:679（由 turn 心跳 `_start_lease_heartbeat`:800、模型循环:1010/1016、legacy 循环:971 调用）；`_reopen_run_locked`:626 | 近过期才续；**新 token 写回 sess** |
| 终态 | `_terminate_locked`:1306 → `port.request_terminal`:1316（**唯一 durable 终态写路**） | 写 durable terminal 后置 `state=terminal` |
| release | **改前仅**：`_release_lease_quietly`:557 ← create 出生事实落账失败:512 | **终态路径完全不 release** |
| E12 过期回收 | `reclaim_expired_leases`:1443 → `_reclaim_if_expired`:1510 → `_reclaim_locked`:1522 | 仅 busy+过期；**接管（acquire token+1）+ 落 idle**，不写 terminal、不 release；独立于终态 |
| 死分片恢复 | `router.py:_recover`:1619-1648（**非本叶写面**） | 先写 terminal `failed` 再 release 旧 active lease（已合规） |
| adopt(closed) | `adopt_session`:1756-1784 | 对「账本最新=terminal」的会话 `_acquire_lease` 后置 `state=terminal`，**不 release**（泄漏：terminal 但 lease active） |

**结论：改前 `active 但 run 已 terminal` 真实存在**（E1/E2 实测 `lease_state=active` / `state=terminal`；`madopt` 实测 adopt-closed 后 `lease_state=active`）。E12 回收只解决「busy+过期」，不解决终态泄漏。

## 二、fencing_token 单调性与 `EUREKA_FENCING_STALE` 触发条件（`event/lease.py`，只读）

- `acquire`（同 holder）与 `renew` 都 **token +1**；`release` 保留最后 token，下次 acquire 继续 +1（严格递增）。
- `_assert_holder_token`：token 不匹配 / state≠active（release 允许 draining）/ 已过期 / holder 不符 → `EUREKA_FENCING_STALE`。
- `EventStore.append` **step 3 = fencing 先判**（store.py:497），step 之后才判 terminal-once（:529）。FakeEventPort 同序（fake:57-67 先于 82-100）。

## 三、e2e 冲突发现（E3 实验，**须上级裁决**）

改前：terminal 后同 run 迟到写入（`part.text.delta`，携带 terminal 时的 token）→ `EUREKA_SESSION_TERMINAL`（因 lease 仍 active，append 通过 fencing 后命中 terminal-once）。
E3：手动把 terminal 的 lease 置 released 后再同 token 写入 → **`EUREKA_FENCING_STALE`**（fencing 先判，见上）。

⇒ **在终态处 release 会把「同 run 迟到写入」的错误码从 `SESSION_TERMINAL` 变为 `FENCING_STALE`**。既有 R15 测试硬钉前者：
- `session/test_execution.py:363-367`（fake 端口；注意 stock FakeEventPort.release 缺 `shard_id`，controller.release 抛 TypeError→本叶 release 静默失败→此用例仍绿）；
- `session/test_run_revival.py:134-142`（**真 gateway e2e**；release 生效→将变 `FENCING_STALE`→该用例预期转红）。

此为用户可见错误码/lease 语义变化，超出本叶「不得新增 lease 语义契约 / 需改则停手返回闸门包 + s0601」授权范围 → 见 `p4/verdict.md` 闸门包。

## 四、工具链事实

- stock `FakeEventPort.release()/renew()` 签名缺 `shard_id`（与 `AepController` 契约漂移）→ 本叶探针用 `ConformantFakePort` 仅补签名、委托同一内存语义，使真实 `controller.release` 路径可执行；m4 用真实 `event.lease.LeaseStore` 验证 token 轮换与并发 renew。
- 资源：`avail≈13.9GB ≥ 6144MB`；`execution.py`/`aep/**` sha256 快照见 `pre_edit_snapshot.json`。
