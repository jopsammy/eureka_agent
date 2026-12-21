# DIAGNOSIS — P5 child-stop「树只到 2 节点」只读证据勘察（R17-RERUN-V4 / 叶 D）

> **状态：未闭合。候选归因，不作产品结论，不作四值裁定。**
> 本件只登记「证据勘察看到什么」与「归因候选及其证据强度」。任何一条都**不是**产品缺陷结论；不宣称闭合。
> 配套机器可读件：`diagnosis_nodegrowth.json`（同目录）。

---

## 0. 边界与只读声明

| 项 | 事实 |
|---|---|
| 范围 | `runs/P5_SS_N21V4/**`（child-stop，34 attempts / 33 个 `stop_pilot.json`），交叉参考 `R17_ROOT_N21V4` |
| 只读手段 | sqlite `file:<path>?mode=ro` + `PRAGMA query_only=ON`；未执行 UPDATE/DELETE/VACUUM |
| 未做 | 未启停栈、未注入、未改样本/证据、未触碰共享核/桥/Cherry/dev-77 |
| 判定 | 本件不是 MDLT 判定；P5 run-level 仍以原 `REPORT.md` / `SUMMARY.json` 的 `UNDECIDABLE` 为准 |

**证据源**

1. 核真值 DB：`test_reports/r17/arms/clean/kernel-data-70/truth_eureka.db`
   - 表：`event` / `aep_lease` / `event_run_terminal` / `event_sequence` / `outbox`。
   - **该 DB 没有 session / message / part 表**（与 opencode 核不同）；会话树由 `event(type=session.created).data.parentID` 重建，工具调用由 `event(type=tool.call).data.name` 计数。
2. cherry 登记：`test_reports/r17/arms/clean/userData-70/Data/agents.db`（`sessions.id / parent_session_id / agent_session_id / created_at`）。
3. 看守事件：`test_reports/kernel_guardian_events.log`（**已找到**，见 §5）。
4. 每案例：`runs/P5_SS_N21V4/<case>/run/stop_pilot.json` 的 `poll_trace` / `poll_trace_summary` / `root_mapping` / `root_idle_status` / `inject`。

**关键口径**（来自读码，非猜测）

- `stop_pilot` 的 `node_count` = 面板 DOM 中 `[data-cluster-node]` 元素数（`f02deep_common_r17.py:643-675`）。
- `dbn` = cherry `sessions` 按 `parent_session_id` 展开的子树行数（`build_tree_r17.py:214-237`）。
- child-stop 的 gate = `root_busy ∧ busy_n≥1 ∧ node_count≥4`（`stop_pilot_r17.py:626`）。
- `root_idle_before_gate` = 轮询期间 root 状态先变为非 busy（`stop_pilot_r17.py:681-684,702-705`）。

---

## 1. 三个案例的会话树（核 + cherry）

> **nonce → 会话的绑定证据**：`stop_pilot.json` 的 `nonce`（如 `R17STOP-1795334397`）出现在 (a) `event(type=session.created).data.title` 的后缀（`TREE-C1-R17STOP-1795334397 (@general subagent)`）；(b) root 的 `message.user` 首行 `nonce=...`。据此把案例目录与核会话确定性对齐，无需时间近似。

### 1.1 `P5SSV4-S1-01`（典型 30s 截断）

| 层级 | 核 session | cherry session | 建立 | task 调用 | 结束 |
|---|---|---|---|---|---|
| root | `ses_ihcgmdj4b2tqj57rzbebdyae` | `session_1795334397774_inhr0tfv0` | +0.000s | **1**（→C1，+2.458s） | **无 terminal**；`session.status{idle,reason=lease_expired}` @ +30.559s |
| C1 | `ses_dbtnyk2h6nltupot2hjjlb66` | `session_1795334415078_0nhmf72rc` | +2.463s | **1**（→K1G1，+4.153s） | `session.terminal{user_interrupt,forced=true}` @ +30.635s |
| K1G1 | `ses_xfy6ckkl6zlhcikwwdsutdq7` | `session_1795334416602_5tvh9om09` | +4.158s | bash `ping -n 25` +5.599s | bash result @ +29.866s；`run_completed` @ +30.655s |

- 核树 3 节点 / cherry 3 节点 / **DOM max_node = 2**。
- root 只派了 C1 就在等 C1；C1 在等 K1G1 的 25s ping；**K1G1 结果回传（+29.87s）后 0.7s，root 被回收**。

### 1.2 `P5SSV4-S6-04`（同一机理的边界样本：树其实到 4 节点）

| 层级 | 核 session | cherry session | 建立 | task 调用 | 结束 |
|---|---|---|---|---|---|
| root | `ses_6ypsfb3hr77vqdy3ldlnh3q3` | `session_1795336976304_136xubtsk` | +0.000s | **1**（→C1，+2.194s） | 无 terminal；`idle{lease_expired}` @ +30.577s |
| C1 | `ses_qpbpxxlcaegcfns2rficxp3f` | `session_1795336993306_wodr8bkxj` | +2.215s | **2**（G1 +3.406s / G2 **+30.422s**） | `user_interrupt{forced}` @ +30.593s |
| K1G1 | `ses_45pzlsbc6jhajmjfcbl5qeu3` | `session_1795336994472_jjf5ip43r` | +3.425s | bash +4.112s | result +28.403s；`run_completed` +29.047s |
| K1G2 | `ses_zw7jjah5citdpcyb2i7qfcu3` | `session_1795337021474_2h3l4dent` | **+30.450s** | —（未及执行） | `user_interrupt{forced}` @ +30.636s |

- 核树 **4** / cherry **4** / **DOM max_node = 2**。
- C1 确实在 +30.42s 发了第二个孙代理（提示词要求被遵循），**但 root 已在 +30.58s 被回收，G2 被级联打断**。

### 1.3 `P5SSV4-S2-01`（对照：未被 30s 截断，树长到 12 节点）

| 层级 | 核 session | task 调用 | 结束 |
|---|---|---|---|
| root | `ses_mixzrpqenux5nga5n55zs3ym`（cherry `session_1795334782880_3ow49pr1y`） | **4**（+1.742s / +52.693s / +111.024s / +170.615s） | 无 terminal；`idle{lease_expired}` @ **+180.362s** |
| C1 | `ses_clvvfsuohqceefibxqnnymm5` | 2（G1/G2） | `user_interrupt` @ +49.782s |
| C1' | `ses_rxfdicf6objddxapnhgwbnqp` | 2 | `run_completed` @ +108.602s |
| C2 | `ses_trkl4bwjuyusbg3rprxcgmfk` | 2 | `run_completed` @ +168.562s |
| C3 | `ses_nn4db2b7nhrm6ocdm2ui6bek` | 1 | `user_interrupt` @ +180.372s |
| 孙代理 ×7 | `ses_cm3… / v4fe… / zzjq… / xiqt… / nn4v… / fmk6… / 35ie…` | 各 1 次 bash | 多数 `run_completed`，末位 `user_interrupt` |

- 核树 12 / cherry 10 / **DOM max_node = 4**。
- 该案例 gate 曾达到（`node=4`），随后 selfcheck 失败；root 在 +180s 才因租约回收转 idle。

> **三案例共同点**：root 会话确实创建、确实调用 `task`；**不存在「prompt 已发出但 agent 从不调用 task」的样本**。

---

## 2. 跨案例事实（聚类）

| 聚类 | n | 特征 | 说明 |
|---|---|---|---|
| **A：30s 租约回收** | **18** | root `idle{lease_expired}` @ **30.191–30.621s**；核树 3（S6-04=4）；root `task` 调用 **1**；DOM 2（S7-04/06=3） | 15 例 `invalid(root_idle_before_gate)` + 3 例 `gate_not_reached_while_busy`（S5-05/S6-05/S7-06，签名完全相同） |
| **B：树已长出来、面板没到 gate** | **9** | root `run_completed` @ 169–197s（S2-01/S5-01/S6-01 为 +180s `lease_expired`）；核树 **10–12**；DOM **2–4** | S2-01/S2-02/S3-01/S3-02/S4-01/S5-01/S6-01/S6-02/S7-01 |
| **C：未进入观测** | **6** | `root_not_resolved` / `preflight_failed:kernel_api_200` / `probe_total_wall_exceeded` | S1-03/S1-06/S5-02/S5-06/S7-02/S7-03 |

- 全量 33 案例的逐案数值见 `diagnosis_nodegrowth.json → cases[]`。
- 三个口径（核子树 / cherry 子树 / DOM）在聚类 A 为 **3/3/2**，聚类 B 为 **10–12 / 7–10 / 2–4**。
  → **「只到 2 节点」是 DOM 口径；核与登记口径并不是 2。**

---

## 3. 归因候选（全部为 candidate，不是结论）

| id | 候选 | 类型 | 证据强度 | 核心证据 |
|---|---|---|---|---|
| **C1** | **会话被截断**：root turn 在阻塞等 task 子代理期间超过 30s 未续租，被 AEP 租约回收为 `idle(lease_expired)`，回收级联打断子会话 | 实例/核行为 | **高** | 18 例 `idle{lease_expired}` 全落在 30.191–30.621s；`aep_lease` 行 span = **30000ms**；root 无 `tool.result`；子会话同刻 `user_interrupt{forced}`；`execution.py:37,1284-1426`（回收只写 status，不改 terminal 原因集）；历史同型：`20261119_模块0_R17实施记录.md:50`、`20261121_模块0_R17历史child-stopMDLT注册与lease重启.md:26` |
| **C2** | **UI 未渲染/未展开**：同一时刻 DOM `[data-cluster-node]` 少于核/登记节点（3→2、4→2、10→3） | 渲染可见性 | **中** | 逐 poll `node` vs `dbn`（S1-01 自 t=4.3s 起 `dbn=3`、`node=2` 持续 27s）；S6-04 核/登记 4、DOM 2；`f02deep_common_r17.py:643-675` 的计数口径 |
| **C3** | **模型未派活** | 模型行为 | **低** | 全部聚类 A 案例 root `task` 调用=1（**无 0 次**）；S6-04 的 C1 在 +30.42s 仍按提示词派第二个孙代理 |
| **C4** | **核重启截断** | 实例生命周期 | **低（作为普遍成因）** | 15:50–16:59 有 13 次 respawn，但 18 例聚类 A 中仅 S2-05 与重启窗口重叠，且 `half_dead` 早于 idle 9s、`respawn` 晚于 idle 2s；`respawn` 可直接解释的是 S5-02（`root_not_resolved`）与 S5-06（`preflight_failed:kernel_api_200`） |
| **C5** | **cherry 登记滞后/缺口** | 登记时序 | **低-中** | 聚类 B：核 10–12 vs cherry 7–10（S2-01 12/10、S3-01 10/7、S4-01 10/8、S6-02 10/9）；聚类 A 为 3/3、4/4 对齐 |

**两个必须分开陈述的事实**：

- **模型行为侧**：没有任何案例显示「注入成功但模型不调用 task」。聚类 A 的停止点是**租约回收**，不是模型拒绝派活。
- **实例/核行为侧**：cluster A 的 `idle{lease_expired}` 是核侧 durable 事件，且有代码路径与历史同型记录支持；但**续租失败的具体竞态**（心跳 `ttl/3=10s` + `margin 5s` 与 reclaim tick 的先后；哪些路径会 `_maybe_renew_locked`）本叶**未能从只读证据定论**，故只登记为候选。

**关于 lease TTL 的一个可复算事实（F7）**

- `kernel_config_70.json` 写 `"lease_ttl_ms": 180000`；
- 但活核进程 cmdline（pid 46952）为 `session/server.py --host 127.0.0.1 --port 23342 --db ...`，**无 `--config`**；
- 守护侧 `ProkaryonBackendStrategy.spawn_cmd/prepare_env`（`kernel_guardian.py:1348-1375`）只注入 host/port/db/model 等，**不注入 `lease_ttl_ms` / `EUREKA_LEASE_TTL_MS`**；
- 核配置默认 `lease_ttl_ms: int = 30000`（`session/config.py:91`）；
- 实测 `aep_lease.expires_at_ms - acquired_at_ms = 30000`。
  → **本轮实际生效的租约 TTL 是 30000ms**（不是 180000）。这是事实；把它归因为「本该 180000 但没接通」需下一轮受控验证（V1）。

---

## 4. 核 pid 时间线 vs 案例时间线（粗对照）

看守事件日志中的重起链（窗口 2026-11-22 15:50–16:59）：

| 时刻 | 事件 | pid |
|---|---|---|
| 15:52:15 | adopt | 43948 |
| 15:55:01 | respawn_ok | 43112 |
| 16:02:29 | respawn_ok | 17688 |
| 16:05:16 / 16:05:50 | respawn_ok / adopt | 43900 / 34212 |
| 16:12:05 | respawn_ok | 43416 |
| 16:14:43 | respawn_ok | 10844 |
| 16:16:40 | adopt | 32588 |
| 16:26:25 / 16:26:46 | respawn_ok / adopt | 3380 / 25216 |
| 16:31:40 | respawn_ok | 6120 |
| 16:35:24 / 16:35:51 | respawn_ok / adopt | 31984 / 22068 |
| 16:41:46 | respawn_ok | 3320 |
| 16:45:25 | respawn_ok | 33072 |
| 16:46:43 | adopt | 42924 |
| 16:52:43 | respawn_ok | 46712 |
| 16:56:06 | respawn_ok | 46952 |

与案例窗口重叠的只有 4 例：

| 案例 | 窗口内 kernel 事件 | 结果 |
|---|---|---|
| S2-05 | half_dead ×3（16:14:28/33/38）→ respawn 16:14:39 → respawn_ok 16:14:43 | root idle 16:14:37（在 half_dead 之后、respawn 之前）→ 重叠但非清晰因果 |
| S5-02 | half_dead ×5 → respawn 16:31:37 → respawn_ok 16:31:40 | `root_not_resolved`（与核重启一致） |
| S5-06 | respawn 16:35:20 → respawn_ok 16:35:24 | `preflight_failed:kernel_api_200`（与核重启一致） |
| S7-04 | half_dead 16:52:34/39 → respawn 16:52:40 → respawn_ok 16:52:43 | root idle 16:52:34（与 half_dead 同秒） |

→ **核重启是真实的背景噪声源（13 次），但不是聚类 A 的普遍成因**（17/18 无重启重叠）。

---

## 5. 看守日志

- **已找到**：`test_reports/kernel_guardian_events.log`（2038 行，覆盖 2026-11-21 11:59 → 2026-11-22 17:06）。
- 窗口 15:50–16:59 计数：`half_dead=46`、`probe_miss=46`、`respawn=13`、`respawn_ok=13`、`adopt=6`、`stale_lease=6`、`startup_scan=6`。
- `half_dead` 的 reason **全部**是 `event_append_lag_ms_exceeded`（写平面判据：事件追加滞后超阈值）。
- 本窗口**未出现** `truth_db_writable` 型 half_dead（该判据存在于 `kernel_guardian.py:1159,1392`，本轮未触发）。
- 最近事件：`16:56:03 respawn → 16:56:06 respawn_ok pid 46952`；之后 `17:06:06 retry_reset`。
- 未发现独立于该文件的 kernel 专用日志（`runs/P5.../*_driver_logs` 未含 guardian 事件）。

---

## 6. 下一轮最小验证建议（候选，需人类授权者已标注）

| id | 动作 | 目的 | 授权 |
|---|---|---|---|
| **V1** | 受控重启一次实验核，令其**真正拿到** `lease_ttl_ms=180000`（走守护 spawn 路径注入 env 或修 spawn 形参），重跑 1–2 例 child-stop | 红=当前 30s 处 `idle+lease_expired`；绿=`aep_lease` span=180000 且 30s 处仍 busy | **需人类授权**（启停栈） |
| **V2** | 同一案例在 t≈+8s / +20s 抓 `ENUM_IDS_JS`（DOM id 列表）+ `agents.db` 行，与核子树三面对账 | 把 C2 的四种解释（未渲染/折叠/scene 过滤/滞后）分开 | 只读，可做 |
| **V3** | 对聚类 B 抽 2 例（S2-02/S6-02）在 root 完成前抓 DOM id 集合 | C2 的最强样本（现有只有计数、没有 id 集合） | 只读，可做 |
| **V4** | 若采清洁室，另起独立实例并避免案例窗口内 half_dead/respawn | 降低 C4 混淆 | **需人类授权** |
| **V5** | 对聚类 B 的 cherry 登记缺口在固定时点复算 | 区分 C5「滞后」与「真实缺口」 | 只读，可做 |

---

## 7. 不做的事 / 未闭合项

- 不把任何候选写成产品缺陷；不改 `stop_pilot` 判据、不改样本、不改 runner。
- 不裁定 P5 的 PASS/FAIL（原 `UNDECIDABLE` 保持不变）。
- 未闭合：
  1. 续租心跳与 reclaim tick 的竞态（C1 boundary）；
  2. DOM 少渲染 1–2 节点的具体解释（C2 boundary）；
  3. cherry 登记缺口是否收敛（C5）；
  4. 本件结论对象是「证据勘察」，独立复核（GN-004）未发起。
