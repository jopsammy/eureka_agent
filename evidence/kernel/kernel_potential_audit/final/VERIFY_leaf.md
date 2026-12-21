# VERIFY_leaf — 核潜力审计汇总独立复核（只读 / 离线复算）

- 复核角色：独立复核叶（未采信汇总结论，回到 raw JSON/JSONL 复算）
- 复核时间：2026-11-18
- 复核范围：`final/metrics.json`、`final/gaps.json` 及其引用的 wave1/wave2 原始证据
- 纪律：未启动核/桥/实例、未跑 live、未改 `metrics.json` / `gaps.json` / 产品代码；仅写本文件
- 时间墙：单步 ≤30s、整轮 ≤300s；全部为一次性读取 + 本地统计，无长轮询、无 spawn

> 结论摘要：**FAIL 6 项（A/C/D/E/F/G） / PASS 1 项（B）**。发现 1 条明确数值错误（T3-G2/G02「3/3 截断」）、1 条内部自相矛盾的协同声明（E）、1 条无法回溯的常数（G01 的 0.58s）。T1 九格中 8 格可从 `summary.json` 逐字复现，B7 行用的是 create 子集而非 summary 聚合值。

---

## 1) 逐项核对表（A–G）

### A. T1 九格数值与 summary.json 一致性 —— **FAIL（1/9 不一致）**

复算方式：逐格取 `metrics.t1.rows[*].{old,new,delta}.{p50,p95}`，与 `wave1_baseline/summary.json#cells[cell].{old,new}.latency_ms` 对比。

| 格 | metrics old p50/p95 | summary old | metrics new p50/p95 | summary new | 判定 |
|---|---|---|---|---|---|
| B1 | 50.294 / 88.447 | 50.294 / 88.447 | 23.591 / 75.818 | 同 | PASS |
| B2 | 35.076 / 72.574 | 同 | 33.818 / 63.876 | 同 | PASS |
| B3 | 1362.43 / 1863.63 | 同 | 767.23 / 1175.37 | 同 | PASS（数值）；但见下 |
| B4 | 2239.7 / 2939.88 | 同 | 767.28 / 1187.39 | 同 | PASS |
| B5 | 14.987 / 35.005 | 同 | 5.234 / 25.541 | 同 | PASS |
| B6 | 18.581 / 25.387 | 同 | 5.859 / 7.75 | 同 | PASS |
| **B7** | **119.342 / 214.246** | **118.617 / 213.649** | **73.155 / 182.137** | **58.663 / 139.782** | **FAIL** |
| B8 | 14987.27 / 17635.7 | 同 | 3764.25 / 5189.272 | 同 | PASS |
| B9 | 73.13 / 205.88 | 同 | 56.21 / 88.8 | 同 | PASS |

- **B7 失败原因**：metrics 行的 `old.p50/p95` = `cells.B7.old.by_op.create`（119.342/214.246），`new.p50/p95` = `by_op.create.new`（73.155/182.137）；而 summary 的 `cells.B7.{old,new}.latency_ms`（overall）= 118.617/213.649 与 58.663/139.782。行仍引用 `evidence: summary.json#cells.B7`，但该 evidence 无法复现行内数字。Δ（-46.19/-32.11）也只是 create 子集差，`diffs_new_minus_old.B7.latency_ms` 给的是 -59.954/-73.867。
- 不可比格理由核对：
  - **B3 = 不可比（口径更正）：理由成立**。`B3_old` 的 `latency_ms` 逐条等于 `extra.first_token_ms`（旧核=首个 delta），`B3_new` 的 `latency_ms` 等于 `extra.first_token_ms`（新核=part.text 终值）——同一字段跨核语义不同。**但行内仍展示 Δ -595.2/-688.26**，与「不可比」自相矛盾（见错误 E1）。
  - **B5 = 不可比（语义不同）：理由成立**。`cells.B5.old.returned_count=0`，`new=72`，比较对象不同。
  - **B8 = 不可比（工作量不同）：理由成立**。`new.tool_events.p50=0`（有效 9/53），`old.p50=5`（21/21）。
  - **B9 = 部分可比：勉强成立**。9/30 `no_terminal_after_abort` 在剔除后只统计 21 个成功样本，存在选择偏差，但行内已显式标注。

### B. 首 token 更正与账本支撑 —— **PASS（1 处小口径瑕疵）**

复算脚本见 §4。以 `raw/B3_{old,new}.jsonl` 的 `extra.terminal_or_idle_ms - extra.first_token_ms`（`idle_ms` 兜底）逐样本计算：

| 指标 | 复算值 | metrics 声明 | 判定 |
|---|---|---|---|
| old gap p50 / min / max | **927.41 / 623.10 / 1410.01**（n=21） | 927.41 / 623.1 / 1410.01 | PASS |
| new gap p50 / min / max | **0.04 / 0.02 / 12.02**（n=21） | 0.04 / 0.02 / 12.02 | PASS |
| new `near_zero` | **20**（阈值 ≤1ms；21 个样本中 1 个为 12.02ms） | **21** | **口径不透明/疑似错 1** |
| old `near_zero` | 0 | 0 | PASS |

- 「跨核不可比」**成立**：旧核 `first_token_ms` = 首个 `message.part.delta`，新核 = 终值 `part.text`；两字段不可直接比。
- `wave1_ledger.json`：`sessions_prompted=160`、`prompted_with_terminal=160`、`all_with_terminal=160` → **支持「160/160 有 terminal」**。
- `timing_report.json`：`sessions` 长度 **53**，`terminal_after_user_ms` 非空 **53**，max = **8167ms = 8.167s < 16s** → **支持「53/53 有 terminal 且 max 8.17s < 16s」**。
- B 项判 PASS；`near_zero=21` 需补阈值定义（若定义是「<15ms」则为 21，但 metrics 未给阈值，当前不可判定具体口径）。

### C. T3 逐数字溯源 —— **FAIL（至少 1 条明确错误 + 3 条选择性呈现）**

| T3 项 | 声明值 | 复算值 / 源文件字段 | 判定 |
|---|---|---|---|
| T3-G6 | 424.5 / 1906.6 / 2248ms | `A1_streaming/logs/probe4.json#new_kernel.groups["tool_intent=True"].advance_ms_latency_minus_ttft` = p50 **424.5** / p95 **1906.6** / max **2248** | **PASS** |
| T3-G6 | 工具轮 ttft 1873.5 / latency 2657 | 同文件 `tool_intent=True.ttft_ms.p50=1873.5`、`latency_ms.p50=2657` | PASS |
| T3-G3 | 503 + 566–628ms（4/4） | `raw/c1b.jsonl#terminal_bridge` ttfb = 565.865 / 584.204 / 610.407 / 628.473，status 全 503 | **PASS** |
| T3-G3 | 200 + 1.47–3.17ms（4/4） | 同文件 `terminal_direct` = 2.618 / 2.379 / 1.469 / 3.173，全 200 | **PASS** |
| T3-B02 | 8.429ms / 4842B | `raw/b2.jsonl#summary.per_n["100"].full` = 8.429ms / 4842B | PASS |
| T3-B02 | 1.739ms / **373B** | `state_targeted` 在 n=100 的 `p50_bytes=**374**`（373B 是 n=1/n=10 的体积） | **FAIL（字节配对错）** |
| T3-G2 | 默认 arm **3/3 截断** | `arm_new_default_s0/s1` = 3 轮后 `TOOL_ROUND_LIMIT`，**`s2` = UNDECIDABLE / `stall_no_progress`、0 工具调用** | **FAIL（把 UNDECIDABLE 写成截断）** |
| T3-G2 | 高预算 arm 3/3 达成 100% | `arm_new_hi_s0/s1/s2`：tool_calls=5、`reached_5=true`、`terminal_reason=completed`（3/3） | PASS |
| T3-G1 | 16.22 新端口/s/流；M*≈6.33 | `run_baseline2/result.json#per_connection_rate_per_s=16.22`；C=102.7、M*=102.7/16.22=**6.33**（C 见 events findings A-07：N_eff≈12330、T=120.1s） | PASS（C 为推导常数，已可回溯） |
| T3-G4 | 220.92/s（13.6×），1.49s 断流 | `run_globalfan50/result.json#per_connection_rate_per_s=220.92`；220.92/16.22=**13.62**；samples 在 t=1.49 `sse_alive=0`、`client_10048=1` | PASS |
| T3-G14 | 29–31ms / 176KB | `raw/b3_offline.json#router_replay_messages` = 29.947/29.346/29.9/31.125/30.313，bytes 均 176000 | PASS |
| T3-G14 | 0.10–0.16ms / 15,264B | `readmodel_list_messages` = 0.809 / 0.157 / 0.115 / 0.098 / 0.144 ms，bytes 均 15264。完整范围是 **0.098–0.809ms**；「0.10–0.16」剔除了首样本 0.809 | **部分 FAIL（选择性区间）** |
| T3-G14 | catch_up 3617.6ms | `b3_offline.json#readmodel_catch_up.ms=3617.624` | PASS |
| T3-G14 | rebuild_all 241.5ms | `raw/b3b_rebuild.json#rebuild_all.ms=241.514`（**第二次 304.648ms 未披露**） | 部分 PASS（单次择优） |
| T3-G18 | 桥 ~46ms | `b4e.selfcheck.json#b4e_residual_new_minus_direct_ms=45.966`；另 `b4_fresh.selfcheck.json#delta=59.417`、`b4.selfcheck.json#b4_create_delta_ms=66.967` → **+59.4/+67.0/+46.0 三值可复现** | PASS |
| T3-G14 | 200× / 12× | 30/0.15≈200；176000/15264=**11.53**（报告写 12×，可接受） | 近似 PASS |

### D. 缺口台账（19 条 + 3 器械 + 5 判定） —— **FAIL（计数自洽，但 2 条分类/依据错误）**

- 计数复算：`gaps` 长度 **19**；priority `{P0:3(G01/G02/G03), P1:8(G04/G05/G06/G07/G08/G09/G11/G14), P2:8(G10/G12/G13/G15/G16/G17/G18/G19)}`；`by_type`：能力缺失 7 / 配置未启用 3 / 投影策略 6 / 契约错配 2 / UNDECIDABLE 1 / 器械假象 0 —— 与 `meta.counts` **完全一致**。
- 32 卡覆盖：events `findings.json` 11 张（A-01..A-11）+ capability 21 张（A-01..A-11、B-01..B-10）= **32**；`gaps.members + artifacts.members + non_defect_findings.members` 去重 = ES-A-01..11（11）+ CR-A-01..11（11）+ CR-B-01..10（10）= **32，无漏项、无重复**（**PASS**）。注意两个 `findings.json` 共用 `A-01..A-11` 命名空间，靠 `ES-` / `CR-` 前缀才不致混淆——建议在 findings 源头就加命名空间。
- **P0 理由**：
  - **G01 P0 成立**：terminal 已落账但未投递 → 用户侧永不结束、全局订阅断流，属「消费者硬失败 + 数据已产生未送达」。
  - **G03 P0 成立**：终态会话经桥 4/4 = 503 + 566–628ms，终止确认/状态回读硬失败；有 live 原始 body（`TX_UNAVAILABLE: terminal event 缺少 V2 必需字段`）。
  - **G02 P0 有瑕疵**：机制属实（3 轮后 `TOOL_ROUND_LIMIT`），但**量化依据写错**（见 C 项）：默认 arm 是 2/3 截断 + 1 UNDECIDABLE，不是 3/3。且 P0 规则要求「无未决前置」，而 `config.py:146-153` 已有 env 覆盖、生产启动器落点被自己列为 `U06` 未决 → 「无未决前置」未满足。建议降为 P0（保留）但改理由为「任务必败」，或明确 env 注入落点后维持。
- **G06 / G07 是否应合并**：**不建议合并**。G06 是产品能力（无 delta 投影），G07 是契约+测试钉死（实施前置阻塞）。二者层次不同（代码 vs 契约），合并会掩盖「改契约需同批改测试」的工作量。但应在 G06 的 `precondition` 显式写「G07 未解除前 G06 不得实施」——当前只在 fix_surface 提了一句。
- **G18 是否应计入**：**不应计入 `product_gaps_total`**。它是 `type=UNDECIDABLE` 的未归因残差，且同时出现在 `undecidable_items.U02` —— 属于**双重登记**。`meta.note` 明说「器械假象与判定而非缺陷不计入 product_gaps_total」，UNDECIDABLE 同属「未判定」，应移出 gaps 或改为 `product_gaps_total=18`。
- 另：`G01` 与 `G04`、`G05` 同属 SSE 端口族，已用 `family` 标注，可接受；`G02` 的 `fix_surface` 与 `G17`「先修 G09/G11 再放开深度」的依赖顺序未在优先级中体现，属 P2 可接受。

### E. R15 冲突声明 —— **FAIL（声明夸大且内部自相矛盾）**

对照 `.trae/specs/r15-stop-scope-identity/tasks.md`：

- **§零.1 写面令牌登记只列 4 类**：`cherry EurekaAgentService.ts`、`ChildSessionCoordinator.ts`、`模块12` 清单文件、`test_reports/r15/**`。**不含任何 `modules/模块i_EurekaProkaryon/session/**` 或 `模块0` 的 `u0_*.py`**。因此以 §零.1 为「R15 写面」，则汇总声称的「除 G02/G05 外全部重叠」**不成立**（几乎全部不在 §零.1 表内）。
- 若改以 W1 各叶实际写面为准：`§零.3 W1-E7 写面 = modules/模块i_EurekaProkaryon/session/** (+测试)`，这**确实覆盖** `execution.py / http_api.py / router.py / event_port.py / builtin_tools.py / config.py`；E9 覆盖核 SSE；E10 覆盖 `u0_http_bridge.py`；E12 覆盖 lease/aep。按此口径：
  - `builtin_tools.py`（G08/G11/G17）**在** E7 的 `session/**` 内 → 但 `gaps.json` 这三条各自写「builtin_tools.py 未列 R15 写面；同目录串行」→ **与 tasks.md §零.3 矛盾**。
  - `config.py`（G02）也在 `session/**` 内 → **G02 应算重叠，不应在例外名单**。
  - `u0_capacity_params.py`（G05）不在 E1/E6/E10 的桥/适配器文件清单 → **G05 是唯一真正不重叠者**。
- 结论：正确的例外名单应为 **仅 G05**；「除 G02/G05 外」既错在 G02（实际重叠），也错在「全部重叠」的表述无法用 §零.1 支撑。`shared_write_surfaces` 第 2 组把 `builtin_tools.py` 归到 `owner=R15 W1-E7/E9/E12`、同时单条 gap 说「未列写面」，**同一文件两处结论相反**。
- 遗漏：`gaps.json` 未提及未在 R15 写面清单里的 `u0_capacity_params.py` 与 `contracts/**` 的版本串行风险（G07 已提，但 E7b 的 `truth_hot_contract/execution_contract 0.1.0→0.2.0` 与 G07 的 `architecture_contract@1` 是否同文件族未核）——标 UNDECIDABLE。

### F. 可回溯性 —— **FAIL（1 条无法回溯 / 1 条数值与证据矛盾）**

| # | 数字/断言 | 问题 | 证据 |
|---|---|---|---|
| F1 | G01 impact「单流 16.22 连接/s（**0.58s → 123 个去重端口**）」 | `run_baseline2` 中 `tw_to_gw_first=3 @t=0`、`tw_to_gw_last=123 @t=7.58`；123 个去重端口是 **7.58s** 内累积，不是 0.58s。0.58s 无任何源字段支撑（疑为 7.58s 笔误） | `run_baseline2/result.json#samples` |
| F2 | G09「wave1 **231 行全 active**」 | 必读输入（`ledger_report.json`）只有 schema，无 active 计数；`sql_lease_new*.json` 未在给定输入内，本叶无法复算 | 输入缺失 |
| F3 | T3-B02「373B」 | N=103 的 `p50_bytes=374`，373 来自 n=1/10 | `b2.jsonl#summary` |
| F4 | T3-G14「0.10–0.16ms」 | 5 个样本含 0.809ms，被区间排除 | `b3_offline.json` |
| F5 | corrections.first_token `near_zero=21` | ≤1ms 实测 20 | 同上 B 项 |
| F6 | G05「生产共享实例常年 10–14 条流」 | `prod_shared_snapshot.json` 存在但不在必读输入；10/10/13 的可复算性本叶未验证 | 输入缺失 |

其余数字（424.5/1906.6/2248、566–628、1.47–3.17、220.92、16.22、3617.6、241.5、46/59.4/67.0、8.429/4842）均可逐字回溯到指定文件字段。

### G. 方法论 —— **FAIL（1 处 UNDECIDABLE 被写成确定性红）**

- ✅ 做得对的：B3 被显式标「不可比（口径更正）」；G18 被标 UNDECIDABLE 且单列不进合计；`aggregation_warning` 明确不同流量收益不可相加；`U12/U13` 承认环境相关（wave1 订阅数不可回溯、M* 是清空假设）。
- ❌ 问题：
  1. **T3-G2 / G02 把 `arm_new_default_s2`（UNDECIDABLE / stall_no_progress）写成「3/3 截断」** —— UNDECIDABLE 被并入失败计数，属「把不可判定写成红」。
  2. B3 行虽标「不可比」，却仍列出 Δ -595.2 —— 读者会把它读作已兑现收益，属「不可比仍给差值的推断当事实」。
  3. G14 的「≈200×」用热样本 0.15ms + 首跑 241.5ms 组合，未给方差/第二跑（304.6ms），属选择性呈现（非致命）。
  4. T3-G1 的 M*=6.33 已标「环境相关」，但 G01 的 impact 把「M*≈6.33 条流」当固定事实（未同时写 U13 假设），措辞略强。

---

## 2) 发现的错误清单

| # | 严重度 | 错误 | 证据 | 建议修正 |
|---|---|---|---|---|
| E1 | **高** | T3-G2 / G02 称默认 arm「3/3 截断」 | `arm_new_default_s2.json`: `tool_calls=0`、`status=UNDECIDABLE`、`note=stall_no_progress`；只有 s0/s1 是 `TOOL_ROUND_LIMIT` | 改为「2/3 截断 + 1 不可判定（stall）」；G02 的 `impact.quantified` 同步修正 |
| E2 | **高** | 「除 G02/G05 外全部与 R15 写面重叠」不成立 / 自相矛盾 | tasks.md §零.1 只列 cherry+模块12+test_reports；§零.3 W1-E7 写面含 `session/**`（含 builtin_tools.py、config.py）；gaps.json 三条 gap 却说 builtin_tools.py「未列 R15 写面」 | 明确以哪张表为「写面」；若按 E7 的 `session/**`，例外只有 G05，并删去 G08/G11/G17 的「未列」表述 |
| E3 | 高 | G01 impact「0.58s → 123 个去重端口」 | `run_baseline2`：3→123 跨 t=0→7.58s（≈16.2/s） | 改为「7.58s → 123 端口（16.22/s）」 |
| E4 | 中 | B7 行 old/new p50 用的是 create 子集，却引用 `summary#cells.B7` 聚合 evidence | metrics B7 old 119.342/214.246 vs summary 118.617/213.649；new 73.155/182.137 vs 58.663/139.782 | 标注 `p50_create` / `p50_prompt`，或改用聚合值并单列 by_op |
| E5 | 中 | G18 同时计入 `product_gaps_total=19` 与 `undecidable_items.U02` | gaps.json meta.counts / U02 | 移出 product gaps（total=18）或说明「UNDECIDABLE 计入缺口」的口径 |
| E6 | 低 | T3-B02 定向体「373B」 | N=103 时 p50_bytes=374 | 改 374B（或注明取样 N） |
| E7 | 低 | T3-G14「0.10–0.16ms」剔除 0.809ms 首样本；rebuild_all 241.5 为两次中较优 | `b3_offline.json` 五样本；`b3b_rebuild.json` 241.514 与 304.648 | 给全区间 [0.098, 0.809] 并注明冷/热；rebuild 给两次或中位数 |
| E8 | 低 | corrections `near_zero=21` 与 ≤1ms 实测 20 不符（阈值未声明） | B3_new 样本 max 12.02ms | 补阈值定义（如 <15ms）或改 20 |
| E9 | 低 | B3 行标「不可比」仍展示 Δ | metrics.t1.rows[B3].delta | 不可比行不显示 Δ 或加删除线/警示 |
| E10 | 低 | 两个 findings.json 共用 `A-01..A-11` 卡号 | events 11 张 + capability A-01..11 | 源头加 `ES-` / `CR-` 命名空间（gaps 已靠前缀消歧） |

---

## 3) 我认为最薄弱的 3 个结论

1. **「除 G02/G05 外全部与 R15 写面重叠」**（E / gaps.json.r15_coordination_summary）
   —— 用 §零.1 无法支撑，用 §零.3 E7 又会让例外只剩 G05；单条 gap 与汇总组表对同一文件（builtin_tools.py）给出相反结论。基于此的「必须串行」排期不可靠。

2. **G02 的「默认 3/3 截断、达成率 0%」**（C/D）
   —— 第三例是 UNDECIDABLE（stall），不是截断。作为一个 P0 缺口，其核心量化依据有 1/3 是错的；且 P0 要求的「无未决前置」与自列的 U06（生产启动器 env 落点未定）冲突。

3. **G14 的「≈200× 时延 / ≈12× 体积」**（C）
   —— 分子取重放 30ms、分母取热样本 0.15ms（剔除了 0.809ms 冷样本），且 2000 事件 fixture 的 176KB 与产品真实消息形状是否一致未说明；「200×」是上界式择优，不宜作为对外主结论。

---

## 4) 复算命令 / 脚本片段

均在 `D:\eureka_agent` 下执行，只读，未启动任何进程。

**B. 首 token 差额复算（B3）**
```python
import json, statistics
b="test_reports/kernel_potential_audit/wave1_baseline/raw/"
for name in ["B3_old","B3_new"]:
    rows=[json.loads(l) for l in open(b+name+".jsonl",encoding="utf-8") if l.strip()]
    rows=[r for r in rows if r.get("valid")]
    vals=[]
    for r in rows:
        e=r["extra"]; tm=e.get("terminal_or_idle_ms") or e.get("idle_ms")
        vals.append(tm-e["first_token_ms"])
    v=sorted(vals)
    print(name, len(v), round(statistics.median(v),3), round(min(v),3), round(max(v),3),
          "near<=1ms:", sum(1 for x in v if x<=1.0))
# B3_old: 21 927.41 623.1 1410.01 near<=1ms 0
# B3_new: 21 0.04   0.02  12.02   near<=1ms 20
```

**A. T1 逐格对比**
```python
import json
b="test_reports/kernel_potential_audit/"
m=json.load(open(b+"final/metrics.json",encoding="utf-8"))
s=json.load(open(b+"wave1_baseline/summary.json",encoding="utf-8"))["cells"]
for r in m["t1"]["rows"]:
    c=r["cell"]; so=s[c]["old"]["latency_ms"]; sn=s[c]["new"]["latency_ms"]
    ok = (r["old"]["p50"]==so["p50"] and r["new"]["p50"]==sn["p50"])
    print(c, ok, r["old"]["p50"], so["p50"], "|", r["new"]["p50"], sn["p50"])
# 仅 B7 = False（create 子集 vs overall）
```

**B. 账本 160/160、timing 53/53 与 max**
```python
import json
r="test_reports/kernel_potential_audit/wave2_deepdive/capability_read/leaf_b2/evidence/raw/wave1_ledger.json"
print(json.load(open(r))["prompted_with_terminal"], json.load(open(r))["sessions_prompted"])  # 160 160
t=json.load(open("test_reports/kernel_potential_audit/wave2_deepdive/capability_read/leaf_b1/evidence/ledger/timing_report.json"))
print(len(t["sessions"]), max(s["terminal_after_user_ms"] for s in t["sessions"]))  # 53 8167
```

**C. 端口速率 / 臂**
```python
import json
for f in ["run_baseline2","run_globalfan50"]:
    d=json.load(open(f"test_reports/kernel_potential_audit/wave2_deepdive/events_stream/A2_eventloss/logs/{f}/result.json"))
    print(f, d["per_connection_rate_per_s"], d["tw_to_gw_first"], d["tw_to_gw_last"], d["measure_elapsed_s"])
for i in range(3):
    d=json.load(open(f"test_reports/kernel_potential_audit/wave2_deepdive/capability_read/leaf_b1/evidence/arm_new_default_s{i}.json"))
    print("default",i,d["tool_calls"],d["terminal_error"],d["status"],d["note"])
for i in range(3):
    d=json.load(open(f"test_reports/kernel_potential_audit/wave2_deepdive/capability_read/leaf_b1/evidence/arm_new_hi_s{i}.json"))
    print("hi",i,d["tool_calls"],d["reached_5"],d["status"])
```

**C. b3_offline 读面**
```python
import json
d=json.load(open("test_reports/kernel_potential_audit/wave2_deepdive/capability_read/leaf_b2/evidence/raw/b3_offline.json"))
print([x["ms"] for x in d["router_replay_messages"]], [x["bytes"] for x in d["router_replay_messages"]])
print([x["ms"] for x in d["readmodel_list_messages"]], [x["bytes"] for x in d["readmodel_list_messages"]])
print(d["readmodel_catch_up"]["ms"])
```

**C. b2 斜率 / 定向体**
```python
import json
for l in open("test_reports/kernel_potential_audit/wave2_deepdive/capability_read/leaf_b2/evidence/raw/b2.jsonl",encoding="utf-8"):
    d=json.loads(l)
    if d.get("op")=="summary": print(d["per_n"]["100"])
```

**D. gaps 计数与 32 卡覆盖**
```python
import json
g=json.load(open("test_reports/kernel_potential_audit/final/gaps.json",encoding="utf-8"))
print(len(g["gaps"]), g["meta"]["counts"]["by_priority"])
ids=[m for x in g["gaps"] for m in (x.get("members") or [])]
ids+=[m for x in g["artifacts"] for m in (x.get("members") or [])]
ids+=[m for x in g["non_defect_findings"] for m in (x.get("members") or [])]
print(len(ids), len(set(ids)))  # 32 32
```

**E. R15 写面**
```python
import re
t=open(".trae/specs/r15-stop-scope-identity/tasks.md",encoding="utf-8").read()
i=t.find("零.1"); print(t[i:i+900])   # 仅 cherry / 模块12 / test_reports
i=t.find("W1-E7"); print(t[i:i+200])  # 写面 = modules/模块i_EurekaProkaryon/session/**
```

---

## 附：未闭合项（本复核自身）

- `G09` 的「231 行全 active」与 `G05` 的「生产 10–14 条流」：必读输入不含 `sql_lease_new*.json` / `prod_shared_snapshot.json`，**UNDECIDABLE（缺输入）**，未判红绿。
- G07 与 R15 E7b 的契约版本是否同文件族：tasks.md 只给 `truth_hot_contract/execution_contract 0.1.0→0.2.0`，未给 `architecture_contract@1` 是否同族 → **UNDECIDABLE**。
- `corrections.first_token.near_zero` 的阈值定义未在 metrics 中声明 → 该项精确口径 **UNDECIDABLE**（数值本身可复现）。
