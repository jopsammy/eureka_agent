# L2 独立复核（Q4 回跑 + Q3 测试有效性）

- 时点：2026-11-26T16:45Z ~ 16:59Z（UTC）／本地 2026-11-27 00:45+
- 角色：独立复核 L2 叶；只读仓库，仅写本目录 `L2_tests/`
- Python：`D:\miniconda3\python.exe`（pytest 9.0.2）
- 资源门：开工时 avail=10063.5MB；复核后期 avail=5864.5MB < 6144MB 硬门 → 按 §4.16 停止后续 spawn（心跳适配器即在此中止）
- 约束遵守：未改 `execution.py`、未改实现方测试、未改变更档、未 git、未杀共享进程、未起 dev 实例
- 说明：被测测试自身 `_evidence()` 会按设计写入实现方目录 `test_reports/f701a/lease_heartbeat_review_20261126T161950Z/logs/`（文件名带本叶 phase `l2indep*`，不覆盖既有 green/red 证据）；这是测试代码的既有副作用，非本叶编辑。

---

## Q4 · 独立回跑

### 直跑（开发迭代直跑；`pytest -q -p no:cacheprovider`，cwd=session）

| 文件 | 命令（原文） | passed | failed | skipped | errors | elapsed(PowerShell) | pytest wall |
|---|---|---|---|---|---|---|---|
| test_f701a_lease_heartbeat.py（默认，slow 臂 skip） | `& D:\miniconda3\python.exe -m pytest "<session>\test_f701a_lease_heartbeat.py" -q -p no:cacheprovider` | 2 | **1** | 1 | 0 | 58.5s | 56.96s |
| test_f701a_lease_heartbeat.py（run2，同命令） | 同上 | 3 | 0 | 1 | 0 | 58.3s | 56.87s |
| test_f701a_lease_heartbeat.py（显式 slow：`EUREKA_F701A_SLOW_DEFAULT_TTL=1`，`EUREKA_TEST_CASE_WALL_S=60`，`EUREKA_TEST_WHOLE_WALL_S=180`） | `& D:\miniconda3\python.exe -m pytest "<session>\test_f701a_lease_heartbeat.py" -q -p no:cacheprovider` | 4 | 0 | 0 | 0 | 90.2s | 88.90s |
| test_r15_e12_lease_reclaim.py | `... -m pytest "<session>\test_r15_e12_lease_reclaim.py" -q -p no:cacheprovider` | 8 | 0 | 0 | 0 | 1.7s | 0.30s |
| test_execution.py | 同上（换文件） | 20 | 0 | 0 | 0 | 5.8s | 3.92s |
| test_a1_model.py | 同上（换文件） | 41 | 0 | 0 | 0 | 6.7s | 4.86s |
| test_tx6_fencing.py | 同上（换文件） | 1 | 0 | 0 | 0 | 1.8s | 0.52s |

原始输出：`raw_*.txt`（`raw_test_f701a_lease_heartbeat.txt`、`_run2`、`_slow`、`raw_test_r15_e12_lease_reclaim.txt`、`raw_test_execution.txt`、`raw_test_a1_model.txt`、`raw_test_tx6_fencing.txt`、`raw_case2_rerun.txt`、`raw_case1_case2_sequence.txt`）。

**关键发现（默认跑非全绿）**：run1 中 `test_ablation_without_heartbeat_expires_and_is_reclaimed` FAIL：
`AssertionError: terminal` vs 期望 `idle`（`test_f701a_lease_heartbeat.py:377`）。run2 全通过；case2 单跑、case1+case2 子集亦通过 → **case2 为时序竞态 flaky**（1 次失败 / 4 次执行）。根因链：`_reclaim_locked` 先置 `cancel/halt` 且 `sess.state=_IDLE`（`execution.py:2142-2144`），随后 worker 线程 `ModelCancelled` → `_on_model_cancelled` → `_terminate_locked(...,"interrupted")`，把会话从 idle 推进到 terminal；断言恰在两者之间取值。实证：失败那轮的 `case2_ablation_l2indep.json` 在断言前捕获 `state_after_reclaim=idle`（reclaimed=1），而同一轮断言随后读到 `terminal` —— 即证据快照与断言之间发生了 idle→terminal 推进。产品语义（reclaim=idle 还是最终 terminal）需裁决；测试断言对该竞态不稳定。

### 适配器（唯一入口 `test_reports/_harness/test_entry_adapter.py`）

参数：`--cwd <session> --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 0 --mdlt-gate off`。
`--stall-s 0` 理由：pytest 直到末行才输出，30s 无输出会误报 STALL（实现方自有适配器跑心跳即因此得到 `STALL`，见其 `heartbeat_20261127T003321Z/summary.json`）。`--mdlt-gate off` 为通道 A 合法用法。

| case | 适配器结论（adapter_status） | 说明 |
|---|---|---|
| r15e12_v2 | **PASS**（rc=0，wall 2.17s） | stdout `8 passed in 0.31s` |
| execution_v2 | **PASS**（rc=0，wall 5.80s） | 包装器 `wrappers/run_pytest_execution.py` |
| a1model_v2 | **PASS**（rc=0，wall 6.85s） | 包装器 `wrappers/run_pytest_a1_model.py` |
| tx6_v2 | **FAIL**（rc=2） | **调用方式错误≠产品结论**：直接跑文件触发 `__main__` argparse 要求 `--out` |
| tx6_v3 | **PASS**（rc=0，wall 2.74s） | 改用包装器 `wrappers/run_pytest_tx6.py`，stdout `1 passed in 0.65s` |
| heartbeat_v2 | **BLOCKED**（`resource_avail_low`，28.1s，P0/P1 中途） | avail 跌破 6144MB，非产品红/绿 |
| heartbeat slow | **未执行（资源门停手）** | 直接跑已覆盖：4 passed / 88.90s |

**适配器过程码 ≠ 产品结论**：heartbeat adapter 为 BLOCKED；tx6_v2 FAIL 为命令形状错误。产品级计数以上表直跑为准。

---

## Q3 · 测试有效性（红先证）

### 1）RED 臂是否真「切断心跳」？——**消融成立 ≠ 旧公式可单独复现**

- `_NoHeartbeatService` 仅覆盖 `_start_lease_heartbeat → None`（`test_f701a_lease_heartbeat.py:154-159`）。生产 `_run_turn` 通过 `self._start_lease_heartbeat(sess)` 多态调用（`execution.py:1113`），覆盖后心跳线程**从未 start**；`_maybe_renew_locked` 仍存在于 turn 阶段点（`execution.py:1341/1383/1389/1537/1568/1595/1759/1792`），但 `_BlockingRunner.chat` 是单次阻塞调用（`test:144-151`），阻塞期间不会触发 → 等价「心跳从未起」。**消融支 [已证实]**。
- 「旧 cadence 公式会失败」能否仅由该测试文件在当前源码上复现：**不能**。当前源码已是修复公式 `interval = max(0.2, min(10.0, ttl_ms/3000.0, margin_ms/2000.0))`（`execution.py:1165`）。RED 记录来自修复前/回退公式：实现方自述 `B_tests.md:128-130`「把 interval 切换回旧公式」；`logs/red_first_run.txt`、`logs/case1_ttl18_red.json` 显示 token 停在准入值 2、expires 未推后、`state=idle / terminal_reason=interrupted`，即旧公式下**零续租**后的过期回收。**结论：RED 只在旧公式下成立；在现源码上必须回退公式才能复现 [已证实]**。当前默认跑 case1 为 GREEN。

### 2）GREEN 臂是否走生产路径 / `_LeaseStorePort` 是否可信

- 路径：`_create → service.prompt`（`test:238-245,296`）→ `_ensure_lease_locked`（`execution.py:954`）→ `_admit_locked → _start_worker`（`execution.py:1070`）→ `_run_turn`（`:1104-1150`）→ `_run_turn_model`（`:1129`）。**走生产路径，非自建替身 [已证实]**。
- `_LeaseStorePort` 委托真实 `LeaseStore`（`test:85-129,187-194`），同一 sqlite 行；token 轮换 +1 真实（`event/lease.py:137`）；过期判定 `expires_at_ms <= now` 真实（`:271`）；`AepController.renew` 经 `port.get_lease` 取真实 holder 再 renew（`aep/controller.py:133-144`）。**可信 [已证实]**（小瑕：`_LeaseStorePort.acquire` 丢弃入参 `ttl_ms`，改用 LeaseStore 构造期 ttl，本测试两者一致 → 不影响结论）。
- `FakeEventPort` 角色：事件落账 + fencing（active + token 相等，`fake_event_port.py:55-67`）；`now_ms` = 真实墙钟单向递增（`:41-45`），与 `LeaseStore` 的 `time.time()` 同源，无假时钟分叉。**局限**：它不校验 lease 过期（只校验 active/token），且非生产 `EventStore`；对本 DUT（租约心跳）足够，但不能外推为事件面生产验证 **[已证实+局限]**。

### 3）恒真断言 / skip 当通过 / 只测私有辅助

- **默认跑 skip 掉默认 TTL**：`ttl-30s-default` 臂 `skipif EUREKA_F701A_SLOW_DEFAULT_TTL!=1`（`test:280-284`）→ **「默认 TTL=30s 有效性」在默认跑中根本没覆盖 [已证实]**。实测显式开启后 4 passed（含 30s 臂，88.9s），证明该臂本身有效；但默认 CI/回归不会覆盖它。
- **case2 竞态**（见 Q4）：断言对瞬时状态 `idle`（`test:377`）不稳定 → **flaky [已证实]**。
- **case1 过宽（可假绿）**：只要求中点 `expires>now` + `token>基线` + `expires>基线`（`test:319-327`）。若心跳只在 t≈15s 成功续租一次即死，则 15+18=33s > 18.4s，所有断言仍过 → **不能证明「整段持续 beat」[已证实，按算术]**。真正持续性的证据是 case3（失败后还要再续租一次），但仍不排除「续租两次后死」。
- 未发现纯恒真断言；也未只测私有辅助（确实经集成路径）。**综合：存在 1 个 flaky + 1 个覆盖缺口 + 1 个宽松断言**。

### 4）器械自检是否成立

- 自检项均在：token 递增（`test:324`）、expires 推后（`:326`）、`state_at_mid=busy`（`:328`，其读路径 `service.state` 会触发 reclaim，`execution.py:2160-2164`，故确能区分过期与否）、`terminal=completed`（`:330`）。
- 基线：`lease0` 取在 `prompt` 准入之后（`test:298-300`），避免把准入 `acquire(+1)` 误当心跳 → **基线正确 [已证实]**。
- 但「因基线取错而假绿」的风险不成立；真正的假绿风险来自第 3 条「单次续租即通过」，与基线无关。**自检成立 [已证实]，持续性证明不足 [已证实]**。

### 5）时窗等价性（TTL=18000/block=19/mid=18.4 vs 默认 TTL=30000）

- 旧公式（`B_tests.md:38`、`A_code_audit.md:69`）：`interval=max(0.5,min(10,ttl/3000))`。
  - @18000 ⇒ interval=6s；@30000 ⇒ 10s。失效条件 `interval > margin(5000)` ⇒ `ttl>15000`；两档都满足，**失效机制相同 [已证实]**。
  - 边界：ttl=15000 ⇒ interval=5s=margin；beat 落在到期时刻，`_assert_holder_token` 用 `<=`（`event/lease.py:271`）仍判 STALE ⇒ 边界也是失效。
- 新公式（`execution.py:1165`，含 `margin/2000`）：@18000 与 @30000 都 ⇒ 2.5s，保证 `[expires-5s, expires)` 内至少一次 beat、且 `<= margin/2`。修复方向下两档同样等价 **[已证实]**。
- **「仅把 10s 缩为 6s」不精确**：margin 是绝对值 5000ms，未随 TTL 缩放。
  - 快臂 interval/margin = 1.2（仅高出 1s），慢臂 = 2.0（高出 5s）。旧代码下，若 12s 的 beat 被调度延迟 ≥1s 落入 `[13s,18s)`，就会成功续租并**掩盖旧缺陷**；慢臂需 ≥5s 延迟才会掩盖。⇒ 快臂是「同一失效机制」，但**更贴近阈值、对抖动更敏感、RED 更易偶发假绿 [已证实计算] / [推断 抖动影响]**。
  - block/mid 按 ~0.6 等比缩放（19/32≈0.59、18.4/30.6≈0.60），时窗结构可比，但不改变上述 margin 绝对值不缩放的差异。

---

## 归并建议（不越级闭合）

- Q4：5 个文件直跑均无收集错误；但 `test_f701a_lease_heartbeat.py` **默认跑出现 1 次 case2 FAIL（flaky）**，另有 1 次全绿；其余 4 文件全绿；心跳默认 TTL 臂仅显式开启时覆盖且通过。
- Q3：消融与生产路径可信；RED 不可由现源码单独复现（须回退公式）；存在 1 个 flaky 断言、默认 TTL 覆盖缺口、case1 宽松断言；时窗等价「同机制成立、精确等价不成立」。
- 适配器：r15e12/execution/a1model/tx6 = PASS；heartbeat = **BLOCKED(resource_avail_low)**；slow 未执行（资源门）。
- **建议四值：`PARTIAL`** —— 修复在直跑中表现为有效（含默认 TTL 显式臂），但测试有效性有 flaky/覆盖缺口，且关键心跳适配器证据缺失（BLOCKED）。最终归并由中层裁决；本叶不宣称闭合。

## 证据清单（本目录）
- `raw_*.txt`：直跑原始输出（含 run1/run2/slow/子集复跑）
- `adapter/<case>_v2|v3/`：适配器证据（`summary.json`、`result.json`、`stdout/stderr`、`phases.jsonl`、`resources.json`）+ `*.adapter.log`
- `wrappers/`：无 `pytest` 入口文件的适配器包装器（execution / a1_model / tx6）
