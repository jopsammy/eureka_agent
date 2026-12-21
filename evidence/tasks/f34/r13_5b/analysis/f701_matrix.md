# R13.5b · F701 复现差异矩阵（`A_main_kernel` 同名 ≠ 同物）

> 只读复算。数据源：
> - F701：`test_reports/f701_eureka_prokaryon/run_e0b/m1m3/{base,a0}/M1.*.json`、`run_e1/{m_baseline_M1,m_fixed_M1,post_m_fixed_M1}/M1.*.json`、`metrics/probe_m1.py`
> - F34：`test_reports/f34/r13_5b/analysis/per_sample_r135b.json`（n=21+1 smoke）、`harness/probe_r13_5b.py`、`modules/模块0_核适配层/u0_kernel_adapter.py:1365-1439`

---

## 1. 「31.5 vs 409.0」是什么

| 侧 | 值 | 臂 | workload | n | 证据 |
|---|---:|---|---:|---:|---|
| F701 | **409.0 ms**（p50，`p95 460.5`） | `baseline`（未修复核） | `probe_m1.collect_sample`：新建 session → 注入**长任务** prompt（"枚举 200 个候选条目…"）→ 等 `state=busy` → `POST /session/{id}/interrupt` → 25ms 轮询 `state ∈ {idle,terminal}` → 再要求 sqlite 事件表 **W=200ms 无新增行**（静默窗） | 20（`samples_n=20`，`samples_total=20`） | `run_e0b/m1m3/base/M1.baseline.json`（`arm=baseline`、`value=409.0`、`detail.p50_ms=409.0`、`samples_n=20`、`window_ms=200`） |
| F701 | **31.5 ms**（`p95 58.2`） | `fixed`（处理臂，a0 实例 offset=50） | 同上 | 20 | `run_e0b/m1m3/a0/M1.fixed.json`（`arm=fixed`、`value=31.5`、`detail.terminal_ok=true`） |
| F701（复现二） | 388.0 → 47.5 / 18.0 | baseline → fixed / post-fixed | 同上 | 各 20 | `run_e1/m_baseline_M1`、`m_fixed_M1`、`post_m_fixed_M1` |

- 两臂**不同实例**：baseline offset=49（端口 3829，pid 31424）、fixed offset=50（端口 3051，pid 19980）。
  `selfcheck.instance_not_shared_kernel` 均 OK（非共享核）。
- 两臂**数据库规模不同**：baseline 静默窗 `count_before=9`、fixed `count_before=3~4`（`quiet` 字段）——
  即 baseline 臂所在实例的 event 表行数更多（9 vs 3/4）。
- baseline 臂 `terminal_count=0`（无 `session.terminal` 行）、`state_hits=2~7`；fixed 臂 `terminal_count=1`、
  `terminal_event_ids` 各 1 条 ⇒ 「31.5」是**带终态行**的处理臂读数，「409.0」是**无终态行**的基线臂读数。

⇒ **31.5 与 409.0 是 F701 自己 M1 定义下的 baseline/fixed 两臂**，n 均为 **20**，workload 相同；
差异含「代码版本 + 实例 + 会话表规模」三重混杂，**不是纯代码效应**。

---

## 2. 两侧 `A_main_kernel` 的**事件语义**差异（核心）

| 维度 | F701 `A_main_kernel`（M1） | F34 `A_main_kernel`（U0） | 可比？ |
|---|---|---|---|
| 计时起点 | HTTP `POST /session/{id}/interrupt` 响应里的服务端 `accepted_at_ms` | **发出 abort 之前的**本地 `time()*1000`（`u0_kernel_adapter.py:1391`） | ❌ 起点不同源（服务端时钟 vs 客户端时钟；F701 另有 `skew_ms` 校正） |
| 判定「已停」 | `GET /session/{id}/state ∈ {idle, terminal}` **且** sqlite 事件表在 **W=200ms** 内 `count/max(appended_at)` 不变 | 主力：**busy 集合不含该 sid**（`fetch_session_busy`），或 abort 响应 `confirmedAt` | ❌ 谓词不同：状态机终态+DB静默 vs busy 集缺席 |
| 数据面 | 核 HTTP `state` + **sqlite 直读**（外部证据面） | 核 HTTP `/session/status`（prokaryon = **全量 list_sessions**） | ❌ 数据面不同 |
| 是否含「静默窗」 | **含**（W=200ms，强制无新 durable 行） | **不含**（命中即返回） | ❌ 结构不同（F701 天然多 ≥200ms 地板） |
| 代码路径 | prokaryon 核内 abort + state；**不经 cherry / 桥 / U0** | cherry/U0 桥接链；`confirm_source ∈ {abort_response, status_poll}` | ❌ |
| 附加断言 | 处理臂要求 `terminal_count==1 && post_terminal_events==0` | 无（K_target 仅 `accepted/affectedSessionIds`） | ❌ |
| n | 20/臂（`samples_n=20`；探针 `--samples` 决定） | 21 正式 + 1 smoke（`per_sample_r135b.json`） | 量级相近但非同一实验 |

### 2.1 地板差（机制性）

- F701 fixed 臂 31.5ms **小于** W=200ms 静默窗 ⇒ 说明 31.5 的计时**不含**整段 W（`quiet` 检查在候选点之后、且
  探针用「候选点 + W 后仍静默」确认，`m1_ms = candidate_ms - t0`，W 只作**确认**不改写读数，见 `probe_m1.py:135-169`）。
  即便如此，其 25ms 轮询粒度（`POLL_MS`）与 `state` 端点 RTT 构成地板 ≈ 25~50ms。
- F34 的 prokaryon `status_poll` 路径：50ms 间隔 + **全量枚举** `/session/status`（`u0_kernel_adapter.py:1408-1425`、`:1766`），
  地板 ≈ 一次全表枚举 RTT。实测 F34 `A_main_kernel` p50 **28.8ms**（min 13.19 / p95 47.65 / max 99.44，n=22）。
- ⇒ 两侧「几十毫秒」级读数**数值巧合**，不构成互相印证：谓词不同（busy 集 vs state+DB）、计时源不同、数据面不同。

### 2.2 不可比点清单（逐条）

1. **计时源**：服务端 `accepted_at_ms`（F701）vs 客户端 abort 前时刻（F34）。
2. **成功谓词**：`state∈{idle,terminal}` + DB 静默（F701）vs busy 集缺席（F34）。
3. **端点与形状**：`/session/{id}/state`（单会话状态帧；prokaryon = `service.state()`）vs `/session/status`（全量映射）。
4. **静默窗**：F701 有 W=200ms 的外部静默要求；F34 无。
5. **链路位置**：F701 直连核；F34 经 U0（并可选经桥 ⇒ 桥 500ms 读合并 TTL）。
6. **附带断言**：F701 处理臂要求终态行恰好 1 且无 post-terminal；F34 不要求。
7. **实例与库规模**：F701 两臂不同 offset（49/50）、不同 event 行数（9 vs 3/4）。
8. **n 与统计口径**：20/臂 vs 21（+1 smoke）；百分位实现不同实现（`probe_lib.percentile` vs 探针内联）。

---

## 3. 结论（三值）

| 问题 | 判定 |
|---|---|
| 31.5 与 409.0 是否同一臂同一 workload | **PASS（已澄清）**：同 workload（M1 长任务 + interrupt），**不同臂**（fixed vs baseline），n=20/臂 |
| 这两个数能否与 F34 `A_main_kernel` 直接比较 | **FAIL（不可比）**：8 条不可比点（§2.2），谓词/计时源/数据面/静默窗全不同 |
| 能否用 F701 的 31.5 作为 F34 / prokaryon 链路的性能目标 | **UNDECIDABLE**：需先统一到同一谓词（建议：以「busy 集缺席」+ 单时钟源）重跑；或反向把 F34 改成 state+静默窗 |
| F701 内 fixed 优于 baseline 的效应 | **UNDECIDABLE（混杂）**：代码版本 × 实例 × event 行数三重混杂；`run_e1` 复现方向一致（388→47.5→18.0）但不消除混杂 |

### 3.1 若要建立可比（最小补观测）

1. **同实例双臂**：同一 prokaryon 实例内，先 `baseline` 后 `fixed`（或反之），逐样本配对；避免 offset/库规模混杂。
2. **同谓词**：两侧都记录 `t_request`（客户端）与 `t_state_ready`（`GET /session/{id}/state`）、`t_busy_absent`（`/session/status` 缺席）、
   `t_db_quiet`（W 窗）四个锚点，任一侧可复算另一侧谓词。
3. **单时钟源**：所有锚点用同一进程时钟（或落 `skew` 并在每样本校正），禁跨进程派生量（见 `static_attribution.md` §A1-4 告警）。
4. **库规模注记**：记录 `session_count` 与 `event_row_count`（prokaryon `/session/status` 是全量枚举 ⇒ 直接相关）。
