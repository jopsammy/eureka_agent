# GATE_ANALYSIS — R17-RERUN-V4 gate 失败只读归因（叶 GATE-AN）

> **状态：未闭合（候选归因，不作产品结论，不改四值裁定）。**
> 本件只回答「gate 为什么没达/为什么误判」以及「应该怎样修（不实施）」。所有归因均为**候选**，标了证据强度；不得把候选当结论，不得据此裁 PASS/FAIL。
> 机器可读件：`gate_analysis.json`（同目录）。
> 只读边界：未改样本/代码、未启停栈、未采样/注入、未触碰共享面/Cherry/dev-77；truth DB 以 `mode=ro` + `PRAGMA query_only=ON` 读取。
> 本件不是 MDLT 判定：`BLOCKED` / `UNDECIDABLE` / `PASS` / `FAIL` 的产品语义不变。

---

## 0. 观测层设计（先布探针，后判定）

| 项 | 内容 |
|---|---|
| 观测面 | ① `stop_pilot.json` 的 `poll_trace` / `last_poll` / `pause_probe_counts` / `kernel_session_count_at_gate`；② `samples.jsonl` 汇总；③ **第二证据源** = `truth_eureka.db` 的 `session.status` / `session.terminal`；④ 登记口径 = `agents.db` 子树行数（`dbn`） |
| 参照通道（基线） | 「root 真值状态」以 truth event 为基线；「树是否代表性」以 `dbn`（登记）与 DOM `node` 双通道对照；「gate 是否可达」以成功案例的实测时标为基线 |
| 触发条件 | 既有样本（39 root + 6 probe + 34 P5），非本叶制造；本叶只做结构性对账，不注入 |
| 模式 | **探测模式**（只产异常候选）→ 对最高价值候选补「红归因锚」；**未跑 RED**，故不闭合 |

已登记的环境事实（引用，不重踩）：V4 批量运行期存在 **30s 级 lease 回收**（truth 事件 `session.status{idle,reason=lease_expired}` @ root age 30–59s；DIAGNOSIS_NODEGROWTH §3 已登记生效 TTL=30000ms）；`_STAB` 以 180s TTL 重建后 `lease_probe` busy 74.5s 无 `lease_expired`（`runs/_STAB/STAB_SUMMARY.json`、`lease_probe.json`）。故本件把 **lease 归为环境主因**，不混入 gate 机制归因。

---

## 1. 失败分类总表（39 个 gate-attributed 失败）

原始 reason 只有两个大桶，与真值不对齐：

| 原始 reason | n | 分布 |
|---|---:|---|
| `invalid(root_idle_before_gate)` | 30 | root V4 13 / PROBE 2 / P5 15 |
| `gate_not_reached_while_busy` | 9 | root V4 1 / PROBE 1 / P5 7 |

### 1.1 按第二证据源（truth DB）重分类

| truth 事实 | n | 原 reason | 判读 |
|---|---:|---|---|
| `status=idle, reason=lease_expired` | **24** | 21 idle + **3 while_busy** | 环境（lease 回收）；其中 3 个 `gate_not_reached_while_busy` 是 **status map 仍报 busy 的误标** |
| `terminal=completed` | **7** | 2 idle + **5 while_busy** | root 在 gate 前正常结束；5 个被误标 while_busy（status map stale） |
| `terminal=failed` | **1** | 1 idle | root turn 失败，被写成 root_idle |
| 无 truth 事件（status/terminal 均无） | **7** | 3 idle + 3 root_k_pending + 1 while_busy | 观测缺口（事件丢失/核重启/映射未建） |

> 结论（候选）：**9 个 `gate_not_reached_while_busy` 中 8 个在真值上已非 busy**（3 lease + 5 completed）；「while_busy」在后置对账中不成立。

### 1.2 按树的可见性（登记 vs DOM）

target = 10（root-stop）/ 4（child-stop）；`dbn` = agents.db 子树行数；`node` = DOM `[data-cluster-node]`；`node_none` = `read_layout` 失败。

| 可见性类别 | n | 典型样本 |
|---|---:|---|
| `registry_ahead_dom_gap`（dbn≥target，DOM<target） | **9** | root S3-04（dbn13/DOM8）、S4-03（12/4）、S3-05（10/8）、PROBE S2-03（13/8）；P5 S6-04（4/2）、S2-02/S3-02/S4-01（4/3）、S6-02（4/2） |
| `tree_short_dom_readable`（dbn<target，DOM 可读） | **22** | 绝大多数 lease 案例（dbn3、DOM2）；root S1-05（dbn1，root failed） |
| `tree_short_and_dom_unreadable`（dbn<target，且 node_none≥2） | **5** | root S5-02（nn4）、P5 S5-05/S6-05/S7-06（nn2-3）、PROBE S1-02（nn3） |
| `root_k_pending` | **3** | root S4-05、S4-06、PROBE S2-02（均 polls=1） |

> 两类表可重叠：例如 S3-05 同时是「registry ahead」与「DOM 读阻塞」。

### 1.3 每类统计（max_node / busy_n / label_count / k@gate / polls / wall）

| 类别 | n | max_node p50(max) | max_busy_n p50(max) | max_label p50(max) | k@gate p50(max) | polls p50(max) | wall p50(max) |
|---|---:|---|---|---|---|---|---|
| GATE_OK | 8 | 10 (12) | 3 (4) | 0 (0)¹ | 10 (12) | 54 (65) | 44.2 (52.2) |
| POST_GATE_DOMFLIP | 10 | 10 (13) | 3 (4) | 0 (0)¹ | 10 (13) | 58 (62) | 55.8 (77.1) |
| POST_GATE_OTHER | 6 | 4 (10) | 3 (4) | 0 (0)¹ | 4 (10) | 76 (114) | 69.4 (84.5) |
| IDLE_lease_expired | 21 | 2 (8) | 3 (5) | 0 (0) | — | 72 (75) | 48.0 (81.7) |
| IDLE_other | 6 | 1.5 (8) | 2 (3) | 0 (0) | — | 26 (111) | 66.6 (99.5) |
| IDLE_rootk_pending | 3 | 1 (1) | 0 (0) | 0 (0) | — | 1 (1) | 38.4 (61.4) |
| GATE_NOT_REACHED | 9 | 3 (8) | 6 (12) | 0 (0) | — | 22 (30) | 87.1 (93.3) |
| WALL_LABEL | 11 | — | — | — | — | — | 46.0 (100.0) |
| PREFLIGHT_BLOCKED | 3 | — | — | — | — | — | 2.5 (4.3) |
| PRE_GATE_INFRA | 2 | — | — | — | — | — | 90.4 |

¹ `max_label=0` 是 **trace 记账缺陷**：trace 在 fullscreen 重读前写入（`stop_pilot_r17.py:601-608` vs `610-620`），而 gate 的 `label>=2` 恰在重读后才成立。gate-reached 案例的 `label_count_at_stop` 实为 3–4。不得用 `max_label=0` 反推标签未填。

其它请求字段：
- `pause_present=false`：**0 例**。24 个 gate-reached 案例 `pause_present_at_gate=true`（24/24）；`pause_probe_counts` 全为 `null`（sequential 臂在 gate 期根本不探 pause）。
- `no_busy_child_anchor`：**0 例生产者**。契约有 `no_busy_child_anchor_for_control_arm`（`v4_common.py:80`），但 `stop_pilot_r17.py` 从不发出；child 树不足被并入上面两个大桶。
- `wall`（假墙）：11 个 `probe_total_wall_exceeded_100.0s` 中 **8 个实际 `wall_actual_s` 仅 7.6–48.5s**；仅 3 个为真 100s（S5-06 / S7-06 / P5 S7-02）。

---

## 2. gate 判定分支与根因（file:line）

主判定代码：`test_reports/r17/_harness/stop_pilot_r17.py`（下称 `SP`）。

```
deadline = now + TOTAL_WALL_S(100s)                     SP:53,425
while now < deadline - LOOP_TAIL_S(20s):               SP:540      # 有效 gate 窗口 ≈80s，从 run() 起算
  st = read_layout(...)                                 SP:546
  seen_node_ge_min = node>=10                           SP:551-552
  dbn = agents_db_tree(...)                             SP:553
  refresh_trigger = dbn>=10 or kernel_new>=10           SP:559-560  # 阈值写死 10
  if SUPPRESS... and seen_node_ge_min: refresh=False    SP:566-567
  if refresh and tree_gate_ok(...): close→open          SP:574-584  # 583-584 except: pass
  root_busy = statuses.get(root_k) == "busy"            SP:594-597  # 全局 status map
  busy_n = count(statuses == busy)                      SP:598      # 全局，不是本树
  big_gate = tree_gate_ok(node,label)                   SP:610     # node>=10 且 label>=2
  if not big_gate and node>=10 and root_busy and not fs:
      enter fullscreen; 重读 st/last; big_gate=...      SP:611-620
  if child-stop: want = root_busy and busy_n>=1 and node>=4   SP:626
  else if style in (parallel...): want = big_gate and root_busy and pause_present  SP:636-647
  else: want = big_gate and root_busy                   SP:649
  if want and big_streak>=GATE_STABLE_POLLS: gate=last; break   SP:650-666
  # idle:
  if style in (parallel...): idle_streak>=3 → idle      SP:667-680  # 有 root_k None 守卫 672-673
  elif (not root_busy) and not big_gate: idle=True; break  SP:681-684  # 无 root_k 守卫；首个 idle 即停
if idle_before_gate: UNDECIDABLE invalid(root_idle_before_gate)  SP:702-705
if not gate:        UNDECIDABLE gate_not_reached_while_busy      SP:706-708
main: except asyncio.TimeoutError → probe_total_wall_exceeded_100.0s  SP:934-937
```

### 根因清单（候选；标注证据强度）

| id | 根因 | file:line | 证据（样本） | 强度 |
|---|---|---|---|---|
| **G1** | sequential 臂 idle 分支**缺 root_k pending 守卫**，poll #1 即判 idle | `SP:681-684`（对照 `672-673` 已有守卫） | root S4-05/S4-06、PROBE S2-02：`polls=1`、`root.kernel_pending=true`、`busy_polls=0`、`last_root_busy=false` | **强**（单一分支可直接复算） |
| **G2** | `root_busy` 取**全局 `/session/status` map**；lease 回收/terminal 后仍返回 busy（stale） | `f02deep_common_r17.py:410-432`；消费 `SP:594-597` | 9 个 while_busy 中 8 个真值已非 busy（3 lease + 5 completed）；root S3-05 truth terminal completed @+45.8s，trace 到 61.4s 仍 busy=true | **强**（双源对照） |
| **G3** | `root_last_status_reason` 只读 `session.status`，**漏 `session.terminal`**；failed/completed 统一写成 root_idle | `SP:202-211`；报告 `SP:702-705` | root S1-05 truth terminal=failed @+2.67s；S4-03/PROBE S2-03 truth terminal=completed，却都是 `invalid(root_idle_before_gate)` 且 `root_idle_status=null` | **强** |
| **G4** | idle 判据是「**首个 not-busy 即中止**」，无连续窗口/无“先见过 busy”前置 | `SP:681-684`；parallel 对照 `667-680` | 本语料所有 resolved-root 的 idle run 恒为 1（缺陷自截断，无法标定瞬态） | **强** |
| **G5** | **child-stop 的刷新/展开阈值沿用 NODE_MIN=10**，而 child gate 只要 4；小树永不刷新/展开 | `SP:57,551-552,559-560,611-612` vs `626` | P5 15×lease：dbn=3、DOM=2；STAB child：dbn 3→6、DOM 恒 1–2、91 polls、无 `panel_refreshes` | **强** |
| **G6** | refresh 失败 `except: pass`，计数器只在成功时 +1 → 「无需刷新」与「刷新失败」不可分；且 close→open 会重置快照 | `SP:574-584`（`583-584`） | root S3-04：`panel_refreshes=11`、DOM 末值 1、dbn=13（自扰振荡）；S4-03/S3-05 无记录 | **中强** |
| **G7** | trace 在 fullscreen **重读前**记录，`max_label` 恒 0，与 gate 实际用的 label 不一致 | `SP:601-608` vs `610-620` | 24/24 gate-reached 的 `max_label=0`，`label_count_at_stop=3–4` | **强**（证据面失真，非放行 bug） |
| **G8** | 外层 `except asyncio.TimeoutError` 捕获**任何内层 timeout**，全部写成 `probe_total_wall_exceeded_100.0s`，并丢掉 rec 全部阶段字段 | `SP:934-937`；内层 `428-429/452-453/476-477/615` | 8 例 reason=100s 而 wall=7.6–48.5s（自相矛盾）；rec 仅剩 case_id/verdict/reason | **强**（矛盾即证） |
| **G9** | gate 窗口 100s（loop 80s）**从 run() 起算**，与后置 stop/测量共用；语义不清 | `SP:53,56,425,540` | 成功 root gate 达 10 节点 22.1–31.0s（p50≈24.9）；P5 while_busy wall 82.7–93.3s（窗口被耗尽的表征） | **中**（非主因） |
| **G10** | reason 词表不足，两个大桶混合 lease/terminal/pending/dom/cdp/registry 六类事实；`no_busy_child_anchor` 无生产者 | `SP:702-708`；`v4_common.py:77-81,440-443` | truth 侧：lease 24 / completed 7 / failed 1 / no_event 7；`no_busy_child_anchor` 全语料 0 次 | **强** |
| **G11** | `busy_n` 是**全局** busy 计数，不是本树 | `f02deep_common_r17.py:425-431`；`SP:598,626` | PROBE S1-02：dbn=4 而 max_busy_n=12；P5 多例 dbn=4/max_busy_n=6 | **中强**（可能掩盖「无 busy child」） |
| **G12** | DOM 读失败（`read_layout` error → `node=None`）无独立类，被当作“未达 gate”继续轮询；单 poll 可阻塞 6–25s | `SP:546,610`；`build_tree_r17.py:240-249` | 11 例 `node_none>=2`；P5 S5-05/S6-05/S7-06 poll 间跳 20s，10–30 polls 就吃满 80s 窗口 | **强** |

### 2.1 红归因锚（抽样，格式三件套；未跑 RED，故不闭合）

**G1（poll#1 误判）**
- 缺陷栈：`SP:681-684` 分支在 `root_k=None` 时 `statuses.get(None)` → `root_busy=False` → `not big_gate` → 立即 `idle_before_gate=True`。
- 日志行：PROBE `R17ROOTV4-S2-02-.../run/stop_pilot.json` → `polls=1`、`last_poll={"node_count":1,"root_busy":false}`、`root.kernel_pending=true`。
- 状态快照：同刻 `root_mapping.mapped=true`（cherry 已解析）但 `root_kernel=null`；`pool_trace` 仅 1 条。
- 归因论证：同一时刻 truth DB 为 root `session.created` 后 `busy`，不存在 idle；abort 仅由「未映射 + 无守卫」解释。

**G2（busy stale）**
- 缺陷栈：`f02deep_common_r17.py:425-431` 把 `/session/status` 原样映射为 busy/idle；`SP:597` 直接信任。
- 日志行：root `R17ROOTV4-S3-05-...` truth `session.terminal{completed}` @ +45.8s；stop_pilot trace 到 `t=61.4s` 仍 `busy=true`，最终 `gate_not_reached_while_busy`。
- 状态快照：`last_poll={"root_busy":true,"busy_n":6}` 与 truth terminal 矛盾；P5 S5-05/S6-05/S7-06 同型（truth `idle{lease_expired}` @ ~30.3–30.5s，trace 到 64.8–71.3s 仍 busy）。
- 归因论证：若 status map 已与 truth 对齐，sequential 分支应在首个 idle 即进入 `root_idle`；未进入只能由 map 仍报 busy 解释。

**G8（假墙）**
- 缺陷栈：`SP:934-937` 的 `except asyncio.TimeoutError` 与内层 `wait_for`（30/38/12s）共用同一异常类型。
- 日志行：11 个 `probe_total_wall_exceeded_100.0s`；其中 8 个 `wall_actual_s` = 7.608/43.953/45.835/45.891/46.010/46.037/46.928/48.488。
- 状态快照：这些 rec **没有** `checks`/`mode`/`poll_trace`，而正常 rec 有；说明异常发生在 run() 内并丢弃了局部 rec。
- 归因论证：100s 超时不可能在 <50s 触发 → 必有内层 TimeoutError 被同型捕获；外层次序（934）与内层（428 等）共同排除“真墙”。

---

## 3. gate 修复设计（**不实施**）

### 3.1 总原则

1. **树不足时绝不强停**：接受条件必须是「代表性树 ∧ root_busy（双源一致）∧ 可停控件」的合取；**idle 永远不是放行条件**。
2. **root busy 双源**：`/session/status` map + truth `session.status/terminal`；不一致 → `cross_check_mismatch`，不采信任一方。
3. **每个拒绝都要可区分**：root_idle / gate / pause / dom / tui / cdp 六族，各自独立子因。
4. **不放宽、不新增绿**：修复的目标是把 `UNDECIDABLE` 的**归因**改对，而不是把树不足/idle 变成 PASS。

### 3.2 建议的 gate 状态机（设计稿）

- `T_gate` 起点 = `inject.ok` 时刻（记录 `t_inject_ok`），`GATE_BUDGET_S=60`（见 §4）；不再用 run() 起点。
- 每 poll 带**单 poll 硬超时（≤6s）**，结果类：`ok` / `dom_error` / `cdp_error`；后两者**不计 idle、不作树证据**，并累计错误计数。
- **root_k pending**：持续等；解析前**禁止** idle 判定；窗口末仍 pending → `root_k_pending`。
- **idle 判定前置（全满足）**：root_k 已解析 + 注入后**至少见过一次 root_busy** + `idle_streak>=IDLE_CONFIRM_POLLS` 且 idle 跨度 `>=IDLE_CONFIRM_S`。
- **gate 接受**：`tree_ok(arm_target)` ∧ `root_busy`（双源一致）∧（root-stop：`pause` 已见；child-stop：可解析 busy descendant 锚点）∧ 连续成功读 `>=GATE_STABLE_POLLS(3)`。
- **失败类（互斥，首命中）**：`root_idle_confirmed_before_gate` / `root_completed_before_gate` / `root_failed_before_gate` / `root_k_pending` / `tree_short_model` / `registry_ahead_dom_gap` / `dom_unreadable` / `cdp_unstable` / `pause_absent` / `no_busy_child_anchor` / `gate_window_exhausted`。
- **树不足**（root idle/completed/failed 且 `dbn<target`）：`UNDECIDABLE(tree_short_model)`；**不注入 stop、不产生 PASS**。

### 3.3 等待/重试策略（bounded）

| 触发 | 动作 | 上限/退避 | 记录 |
|---|---|---|---|
| `registry_ahead_dom_gap` | close→open 刷新 + fullscreen（按 arm target） | 最多 3 次；1.0/2.0/4.0s | `refresh_attempts[]`：`{t,reason,before_node,after_node,error}` |
| 刷新后 | 至少 2 次成功读且 node 稳定 | — | 稳定读计数 |
| `dom_error` | 单 poll 超时即记，退避后重试 | 连续 3 次 → `dom_unreadable` | 错误原文（不 `pass`） |
| `cdp_error` | 退避重试；不重试悬挂路径 | 连续 3 次 → `cdp_unstable`，停手 | 错误类型 |
| `pause` 未出现（tree_ok & root_busy 已成立） | 每 poll 探 pause；继续等到预算末 | — | `pause_probe_counts{present,absent}` |
| `root_k` 未解析 | 持续懒解析 | 到预算末 | `root_k_resolved_at_s` |

> **pause 出现后再判 busy**：对 root-stop KPI 臂，先要求 `tree_ok` 且 `pause_seen`；在此之前不把「not busy」当作 root 结束的证据（W8 的可停控件语义前移）。

### 3.4 原因标签规范化（不改冻结 reason）

- **保留** `CONTRACT_V4` 冻结 reason 字符串（`v4_common.py:77-81`），**新增** `gate_class` / `gate_subreason` / `evidence_quality` 字段。
- 映射示例：
  - `invalid(root_idle_before_gate)` + truth `lease_expired` → `gate_class=root_idle / subreason=lease_expired`
  - `invalid(root_idle_before_gate)` + truth `terminal=completed` → `gate_class=root_completed`
  - `gate_not_reached_while_busy` + truth `terminal=completed` → `gate_class=root_completed`（`status_map_stale=true`）
  - `gate_not_reached_while_busy` + `dbn>=target>DOM` → `gate_class=gate_tree / subreason=registry_ahead_dom_gap`
  - `node_none>=2` → `gate_class=dom / subreason=read_layout_error`
  - `probe_total_wall_exceeded_100.0s` 且 wall<100 → `gate_class=wall / subreason=inner_timeout_mislabel`
- child-stop：补 `no_busy_child_anchor`（对齐契约键 `no_busy_child_anchor_for_control_arm`），**禁止**再并入两个大桶。
- **纪律**：细分只改归因，不改放行；`BLOCKED`/`UNDECIDABLE`/`PASS`/`FAIL` 语义与判定顺序不变。

### 3.5 标定依据（每类窗口 N 的来源与安全系数）

| 常量 | 值 | 依据 | 状态 |
|---|---:|---|---|
| `NODE_MIN` | 10 | 代表性树 spec；实测 root 达 10 节点 22.1–31.0s（n=19，p50≈24.9，max 43.3） | 沿用 |
| `GATE_BUDGET_S` | 60（自 inject ok） | p95 tree-ready ≈31s × 1.9；并在总墙 100s 内给 stop/measure 留 ~40s | **候选** |
| `GATE_STABLE_POLLS` | 3 | R17-CLEAN live 首证（`20261120` note）+ 现有 parallel 分支 streak=3；**只计成功读** | 沿用 |
| `IDLE_CONFIRM_POLLS` | 3 | 与 `SP:678` 既有 streak=3 一致，避免另造数字 | **候选** |
| `IDLE_CONFIRM_S` | **TBD** | 现有语料因「首 idle 即 break」**测不到 idle 时长**；须专用只读观测（不中止）采样后取「最坏瞬态 ×2」 | **未标定，禁止先写死** |
| `REFRESH_MAX / backoff` | 3 / 1,2,4s | 现有 rate-limit 1.5s；S3-04 的 11 次刷新自扰振荡是上界反证 | **候选** |
| child target | 4 | P5 gate-reached 案例 node=4 达于 4.3–6.4s | 沿用 |
| `busy_n` 口径 | 本树 | 现为全局（`f02deep_common_r17.py:425-431`）；PROBE S1-02 dbn4/max_busy12 证明会污染 | **须改** |

> 采样纪律：不得用「拍脑袋窗口」过测；`IDLE_CONFIRM_S` 与 `REGISTRY_AHEAD_CONFIRM_READS` 明确列未标定，须先测后定。

---

## 4. 风险与红线（避免「为通过而通过」）

1. **不得放宽到 idle 也停**：任何修复都不得把「root idle + 树不足」变成 gate/PASS；应保持 `UNDECIDABLE` 并改正归因。
2. **修复可能“增加 invalid”而非减少**：双源 busy 会暴露更多「root 已结束」；这是正确性提升，不是回归，验收看归因是否可复算，不看 PASS 数。
3. **reason 变更契约风险**：`CONTRACT_V4 §5` 冻结；建议只加字段不改字符串；否则重跑口径漂移。新增类若必须入契约，走 s0601。
4. **refresh 下调阈值可能引入新振荡**：必须配 refresh 上限 + 刷新后稳定读，否则重演 S3-04（refreshes=11 → node=1）。
5. **`busy_n` 改树内口径后**，child-stop 的 `no_busy_child_anchor` 才会真实出现；在此之前 `busy_n>=1` 可能是他会话噪声。
6. **窗口延长**须与总墙 100s / 单次 ≤5min / 后置停测预算一起重算，不得简单加时。
7. **lease 不能计入 gate 修复效果**：必须在 STAB 重建后的栈上重跑（180s TTL 已证 74.5s busy）；否则 24/39 的 lease 主因会再次污染结论。
8. **DOM 读阻塞是 CDP/装置层**：`dom_unreadable` 不得被写成产品树缺陷；基建缺陷按 §4.10/popper-sword-coding Guardrail ⑤ 单独归因。

---

## 5. 未闭合项与接续

| # | 未闭合 | 说明 |
|---|---|---|
| 1 | `IDLE_CONFIRM_S` 标定 | 现语料无 idle 持续时长（缺陷自截断）；需专用只读观测 |
| 2 | `registry_ahead` 的四种解释未分离 | 未渲染 / 折叠 / scene 过滤 / 滞后（DIAGNOSIS_NODEGROWTH §6 V2/V3 建议） |
| 3 | `no_truth_event` 7 例 | 事件丢失 vs 核重启 vs 映射缺口；需对 guardian/核日志逐案归因 |
| 4 | 内层 TimeoutError 具体来源 | 已证「假墙」，未逐案定位到哪次 CDP/cmd/HTTP 超时（需插桩） |
| 5 | 本件未跑 RED/GREEN | 探测模式只出候选；关闭需按 §3 设计实施后做红先证 + 全量回归 |
| 6 | GN-004 独立复核未发起 | 本件结论对象为证据勘察，建议交独立复核 |

**证据路径**
- `runs/R17_ROOT_N21V4/samples.jsonl`、`runs/R17_ROOT_N21_PROBE/samples.jsonl`、`runs/P5_SS_N21V4/samples.jsonl`
- 逐案 `runs/<run>/<case>/run/stop_pilot.json`（`poll_trace` / `last_poll` / `root` / `root_mapping`）
- `runs/_STAB/STAB_SUMMARY.json`、`runs/_STAB/lease_probe.json`（lease 环境事实）
- `DIAGNOSIS_NODEGROWTH.md` / `diagnosis_nodegrowth.json`（树增长独立勘察，与本件交叉一致）
- 代码：`test_reports/r17/_harness/stop_pilot_r17.py`、`build_tree_r17.py`、`f02deep_common_r17.py`、`_harness/v4_common.py`
- 第二证据源：`test_reports/r17/arms/clean/kernel-data-70/truth_eureka.db`（`mode=ro`）
