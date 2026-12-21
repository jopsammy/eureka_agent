# B9 / G10 ｜ `_sessions` 有界淘汰 + 读面回落账本 — VERDICT

> **判定 owner = 面-B leader + 独立复核（本叶仅实现者）**。本文件结论 **待独立复核**。
> 四值口径：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`；`BLOCKED` 不写产品红/绿。
> 叶：F702 面-B ⑥执行引擎支线 **B9（G10）**，T-exec 唯一写者 `session/execution.py`（+ `config.py`）。
> 证据根：`test_reports/f702/b/b9/run-20261125T185853Z/`。

## 一、验收判据（m1–m6）四值

| # | 判据 | 结论 | 证据 |
|---|---|---|---|
| m1 | 构造 > 上限会话 → `_sessions` 条目数**有界** | **PASS** | `p3/green_battery/m1_green`（limit=8，24 created → resident 4/8/8/8/8/8） |
| m2 | 活跃 run 保护：超限后 busy 会话不被淘汰（worker/lease/state 不变） | **PASS** | `p3/green_battery/m2_green`（post: present/busy/worker_alive/lease=active，resident=7≤8） |
| m3 | 淘汰后读面回落账本一致（重建 `/state`/messages 与淘汰前同值） | **PASS** | `p3/green_battery/m3`（evicted=true；state_equal 排除运行时驻留 `executor_shard_id/executor_pid`=true；messages_equal=true；rebuilt=2） |
| m4 | 淘汰计数/条目数可观测 | **PASS** | `p3/green_battery/m4`（resident=4/evicted=8/max=4；全活跃拒绝场景 rejected=1） |
| m5 | B1（V1–V4）+ B3（release/revival）+ E12 回归全绿 | **PASS** | `p3/regress`（**58 passed**：e12 8 + exec 26 + r15 16 + txfence 8）+ `p3/regress_extra`（21 passed）+ `p3/regress_a1`（31 passed） |
| m6 | live 腿无窗口 → `BLOCKED(kernel_window)` | **BLOCKED** | `p4/m6_window_check.txt`（4096/4097/5173/9333 均 not-listening；无 Cherry/核窗口） |

## 二、红先证（两跑制；`p1/red_first.json`）

| 判据 | RED（期望失败） | GREEN |
|---|---|---|
| m1 有界 | `p1/red_battery/m1_red`：`EUREKA_MAX_SESSIONS=0`（回退开关）→ resident 4/8/12/16/20/**24** → FAIL | `p3/green_battery/m1_green` → 8 有界 → PASS |
| m2 活跃保护 | `p1/red_battery/m2_red`：`EUREKA_SESSION_EVICT_IGNORE_ACTIVE=1` 消融 → busy 会话被淘汰（present=false，lease 仍 active）→ FAIL | `p3/green_battery/m2_green` → busy 存活 → PASS |

> 两条 RED 均**在实现后刻意打开失败模式**复现（回退开关 / 消融），证明判据非恒真；`p0/growth/p0_growth`
> 另在**改前代码**上测得 resident 120/120 线性增长（`p0/growth`）。

## 三、P0 现状（改前）

- `p0/growth/p0_growth`：创建 120 个会话并逐一终态化 → `_sessions` resident = **120/120 线性增长**，
  RSS 30.1→32.0MB；`p0/no_eviction_point.txt`：`_sessions` 仅 2 处插入（L534 create / L1812 adopt），
  **无 `del`/`pop`/`clear`**（无淘汰点）。
- 界定：**活跃 run** = `state=busy` ∨ worker 存活 ∨ `pending` 非空 ∨ `expected_next_seq` 未完 ∨
  **非终态且持有 active lease**；**可淘汰** = 非活跃且 `state ∈ {terminal, idle}`（terminal 为主；idle 仅在
  无 active lease 时）。

## 四、未触碰证据（写后 `p2/snapshot_diff.json`）

- 仅 `session/execution.py`（本叶写面）+ `session/config.py`（同车道）改动；**bystanders_changed = execution.py**。
- `router.py` / `http_api.py` / `test_run_revival.py` / `u0_kernel_adapter.py` / `u0_http_bridge.py` 逐字不变。
- `public/**`：**90 文件 0 changed / 0 added / 0 removed**。

## 五、资源与器械自检

- 单案墙内自然结束（最长 exec 5.35s）；RSS < 1GB；`avail≈10.8GB ≥ 6144MB`；适配器无 STALL/TIMEOUT。
- 器械自检：RED 臂实际观察到「无界增长 / busy 被删」；GREEN 臂观察到「resident 有界 / busy 存活 / 重建值相等」。
- 器械漂移登记：stock `FakeEventPort.release()/renew()` 缺 `shard_id` → 探针 `ConformantFakePort` 仅补签名
  （沿用 B3 做法），不改产品。
- 说明：`p3/green/`（4×BLOCKED）为**整轮墙 280s 未审批**导致的 preflight 拒绝（未 spawn），**非有效运行**；
  有效 GREEN 运行 = `p3/green_battery/`。

## 六、残余 / 回退开关

- **回退开关**：`EUREKA_MAX_SESSIONS=0` → 关闭淘汰（等价改前无界；m1_red 即此形态）。
- **消融开关**：`EUREKA_SESSION_EVICT_IGNORE_ACTIVE=1` 仅用于红先证；生产/正式跑必须 False。
- **残余**：`aep/pool.py` 的 `shard.sessions` 仍保留已绑定 session 的终态条目（池侧无删除接口）→ 内存的第二条
  增长路径；B9 只解 `_sessions`，pool 侧回收需 aep 写面协调（follow-up，不在本叶强改）。
- 读面重建的 `executor_shard_id`/`executor_pid` 属运行时驻留（非 durable），重建后为 `None`（m3 已显式排除并留证）。

## 七、三段交接

- **(1) 工程过程**：P0（成长曲线 + 无淘汰点）→ 实现（config + execution）→ RED 两跑 → GREEN m1–m4 → 回归 58+21+31。
- **(2) 交接状态**：点级三值 = **`未闭合`（机制级全绿；待独立复核 + live 腿 BLOCKED(kernel_window)）**。
- **(3) 最终结果**：m1–m5 机制级 PASS，m6 BLOCKED；回退/消融开关在案；残余登记在案。
