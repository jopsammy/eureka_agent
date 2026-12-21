# GN-004 独立观察记录 · R15 收口复核 r2（SB-B 整改复核 + strict6）

- 观察者：GN-004 独立观察者（无知之幕；**唯一相位 = 咨询；不授权 / 不闭合 / 不发放"通过"**）
- 时间：2026-11-25 断面
- 工程根：`D:\eureka_agent`
- 性质：**纯只读**复算 + 独立重算；仅写本文件；未改被观察产物、未起实例、未重启共享核/桥、未做无界循环。
- 落盘：本文件为唯一写（`test_reports/f702/review/gn004_r15_closure_r2.md`）。
- 元纪律：本节点第一动作已显式加载 `G0-zero-mask-meta-discipline-ritual`；按 GN-004 角色执行"独立复算、不采信二手摘要、不给授权语义"。

---

## 1. 审查对象

上轮 SOFT_BLOCK SB-B（round9 inst1 实跑 16 例、报告以 6 呈现）的**整改真实性**，以及新臂 `round10/strict6`（声称 4 实例 × 恰 6 = 24 valid）与 `CLOSURE_V2.md` 的口径。

## 2. 读取实体（独立读原文，非摘要）

| # | 对象 | 证据源 |
|---|---|---|
| ① | round9 整改 | `round9/CORRECTION.md`、`round9/apply_correction.py`、`round9/verify_counts.py`、`round9/r16/RESULT.json`(+`correction` 块)、`RESULT_both_arms.json`、`round9/r16/mine_r16.py`、`finalize_r16.py`、`REPORT.html` |
| ② | round9 逐案原始 | `round9/r16/inst{1..4}/cases/c*/case.json`、各 `inst*/kernel-data/truth_eureka.db`(+wal 拷贝后只读) |
| ③ | strict6 汇总 | `round10/strict6/{prereg.json,RESULT.json,REPORT.html,mine_strict6.py}` |
| ④ | strict6 逐案原始 | `round10/strict6/inst{1..4}/cases/c*/{case.json,truth.json,frames.jsonl}`、`inst*/preflight.json`、`gate/ownership.json`、`redfirst.json`、`kernel-data/truth_eureka.db`(拷贝后只读)、`f40/c*/{preflight.json,summary.json,cmd.json,phases.jsonl}` |
| ⑤ | 内核真值交叉 | 四个 strict6 `truth_eureka.db` 的 `event/event_sequence/event_run_terminal`；round9 四实例同 |
| ⑥ | 原始 dev 日志（A-2 探针链底） | `test_reports/instances/dev-64/detached_child.out.log`（22MB，逐行解析 `F20-MIRROR-DIAG probe` 块） |
| ⑦ | 判据/口径原文 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（4573–4767 `probeKernelBusyNearRealTime` / `probeKernelBusyForStop`）、`redfirst_e14.py`（`judge_a2/judge_a3`） |
| ⑧ | 收口文档 | `CLOSURE_V2.md`、`CLOSURE_DRAFT.md`；renderer 共享面 `instances/dev-64/userData/Data/agents.db`（只读） |

> 复算均为临时只读脚本（`%TEMP%\gn004_*`）；内核 DB 一律 `copy2` 到 temp 后用 sqlite 打开（**不触碰原库**）。

---

## 3. A. 逐项复算与一致性

### 3.1 round9 整改是否真实 —— **真实（三路独立证）**

| 检查 | 声称（CORRECTION/RESULT.correction） | 独立复算 | 判定 |
|---|---|---|---|
| inst1 attempted | 16 | `inst1/cases` 目录 **16**（c01–c08 OFF + c20–c27 ON） | 一致 |
| inst1 valid | 8 | c20–c27 全部 `valid=true`（c01–c08 `valid=false`，observation.stages_n=0） | 一致 |
| 实例总 attempted/valid | 34 / 26 | inst1 16/8 + inst2/3/4 各 6/6 = **34/26** | 一致 |
| 内核真值交叉（非目录口径） | 未列 | `inst1` truth DB：**32 aggregate / 32 `session.terminal`**（=16 例×2 会话）；inst2/3/4 各 12（=6×2）。注入 nonce：inst1 **16 distinct**，其余各 6 | **一致（决定性）** |
| 原始逐案 rows 未改 | "UNCHANGED" | `apply_correction.py` 仅追加 `correction`/`n_attempted*`，不重写 `rows`；rows 仍 24 行（c20–c25×4） | 一致（字面） |
| excluded 列表 | c01–c08 OFF + c26,c27 overflow | c26=16.0/c27=7.0 确为 valid 且低于 6 口径被排除 | 一致 |
| sub_gate_verdict | VIOLATED(inst1) | 成立 | 一致 |

> 结论：SB-B 整改**不是话术**——inst1=16 例由「目录 16」「truth DB 32 会话」「16 distinct 注入 nonce」三重独立证据坐实，且原数据未被篡改。

**残留（非假闭合，仅簿记）**：`RESULT.json` 顶层 `n_valid` 仍为 **24**（真值 valid=26），而 `n_attempted` 已改为真值 **34** ⇒ 34/24 互斥于"10 无效"，真值只有 **8 无效**。建议 `n_valid` 改 26 或改名为 `n_valid_in_stats`。

### 3.2 strict6 的 ≤6 子门 —— **真满足（truth 侧数字）**

> ⚠️ 口径：**terminal/aggregate 数 = 2 × case**（每例 1 个 eureka 根会话 + 1 个 `@general subagent` 注入会话）。不可用 aggregate=12 误判为 12 例。

| 实例 | case 目录 | 注入 nonce（truth `message.user`） | truth aggregate | event_run_terminal 行 | valid | 判定 |
|---|---|---|---|---|---|---|
| inst1 | 6 (c01–c06) | **6** | 12（=6×2） | 12（每会话 1 行，`run_start_seq=0`） | 6 | ≤6 ✅ |
| inst2 | 6 | **6** | 12 | 12 | 6 | ≤6 ✅ |
| inst3 | 6 | **6** | 12 | 12 | 6 | ≤6 ✅ |
| inst4 | 6 | **6** | 12 | 12 | 6 | ≤6 ✅ |
| 合计 | 24 | 24 | 48 | 48 | **24** | **PASS** |

- 未发现 OFF 臂、overflow、隐藏第 7 例（nonce 数 = 目录数 = 6，双向一致）。
- `prereg.json` mtime **17:43:53** < 首次采样 `f40/c01/preflight` **17:47:15** < 首案 `case.json` **17:48:26** ⇒ **prereg 先于采样成立**。

### 3.3 strict6 统计独立重算（逐案原始，非汇总）

| 指标 | 声称 | 独立复算（逐案 `case.json.parsed.post_idle`） | 判定 |
|---|---|---|---|
| n_valid / n_attempted | 24 / 24 | 24 / 24 | 一致 |
| post_idle p50 / p95 / max / min | 31.0 / 57.35 / 60.0 / 8.0 | **31.0 / 57.35 / 60.0 / 8.0** | **逐字节一致** |
| 各实例 p50/p95/max | — | inst1 18.5/50.5/60；inst2 30.5/46.25/48；inst3 37.5/55.0/59；inst4 33.0/40.0/40 | — |
| branch(last poll) | fresh-confirm 24 | 24/24 | 一致 |
| truth.terminal | 24/24 | 24/24（`terms` 含 `session.terminal`；DB `event_run_terminal` 全命中） | 一致 |
| live frame | 24/24 | `t_frame_emit` 非空 + `frames.jsonl` `frame_emit`≥1：24/24 | 一致 |
| canonical>0 | 24/24 | `bridge_delta.terminalCanonicalEmitted=2`：24/24 | 一致 |

### 3.4 A-2 逐探针复核（**关键区分**）

从原始 dev 日志解析每个 case sid 的 `F20-MIRROR-DIAG probe` 序列（strict6 窗口 17:43–18:24，命中 24/24 case sid）：

- **每例恰 2 拍**：第 1 拍 `fast`(14) / `fallback`(10)，`result=true`（仍 busy）；第 2 拍 **`fresh-confirm`，`result=false`（结算）**。
- **结算拍**：`fresh-confirm` **24/24**，`false` **24/24**；**无** `fallback-fresh` / `fresh-unknown` / `bounded-fresh`。
- 但全序列中**存在 `fallback` 探针 10/24**（均为第 1 拍、`result=true` 的 mirror-path 读，**非结算**）。

> 语义（代码核对）：`probeKernelBusyForStop` 仅在 mirror **非 busy** 时走 `fresh=true` 结算腿（→`fresh-confirm`/`fallback-fresh`）；mirror busy 时返回 true 且**不打 `fallback` 标签**。因此 `fallback` 行来自 fresh=false 的旁路状态探针（`getSessionRunningState` 等），**不是停止解锁来源**。

### 3.5 A-1 的 `run_start_seq` 事实核对（**推翻一句口径**）

- CLOSURE_V2 称"truth 导出仅含 sid+terminal seq，**无 run_start_seq** ⇒ 当前不可判定该字段"。
- 事实：`truth.json`（导出）确无该字段；但**内核真值库 `event_run_terminal` 表存在 `run_start_seq`**，四实例均 `run_start_seq=0`、12 行/实例、**distinct aggregate=12**（每会话恰 1 行 ⇒ **每会话恰 1 个 run**）。
- ⇒ 该字段**可判定**（不是"不可得"）；真实限制是"**本批每个会话只有 1 个 run，故'旧 run 不封新 run / 两回合复用'在 live 层未被触发**"。

### 3.6 旁证数字核对（供人类参考）

- round9 全 valid（含 overflow）独立重算：**n=26，p50 34.0 / p95 66.5 / max 70**（CLOSURE_V2 写 `34.5/~67/70`：`34.5` 是 24 子集 p50，非 26 值 p50）。
- round9 storm：n=6，值 [52,27,48,42,20,21] ⇒ p50 34.5 / p95 51.0 / max 52（一致）。
- renderer 共享面 `agents.db` sessions 现值 **577**（CLOSURE_V2 写 457，属**旧值**；"共享且已暖"结论不变）。
- storm 内核：`session.created=161`；6 case×2=12 新 → **存量 149**（CLOSURE_V2 "预置 151"差 2；不影响 storm 数字方向）。

---

## 4. B. HARD BLOCK / SOFT_BLOCK

### HARD BLOCK：无

- 未见"宣称 R15 已闭合"：CLOSURE_V2 首行/尾行均"候选、不宣称闭合"，整体写"未闭合候选"；未见关键产物缺失/为空。

### SOFT_BLOCK：1 项（须送达人类裁定）— **SB-B（声称与实体证据矛盾，限口径子句）**

- **对象**：`round10/strict6/RESULT.json` 的 `A2_new.criterion="branch=fresh-confirm AND last confirm_poll=false AND fallback=0"` 与 `24/24`；`CLOSURE_V2.md:22`"24/24 满足（all fresh-confirm、末拍 false、**无 fallback**/expired）"。
- **矛盾证据**：
  1. `mine_strict6.py` 的 `A2_ok` **并未计算 fallback**（只判 `branch=="fresh-confirm" and str(lastp)=="false"`；`branch not in ("fallback","expired")` 在同条件下恒真）。`fallback=0` 是**断言、非测量**。
  2. 原始 dev 日志在 **10/24 case sid** 出现 `fallback` 探针（第 1 拍、result=true，非结算）。
  3. 所附 `redfirst.json` 的 A-2 红先证是**旧口径**（`branch=fast 多数 + fallback(ageMs≥1200) 少数登记`，`judge_a2` 基于 `age>=1200`），**未覆盖**新口径（`fresh-confirm ∧ 末拍 false ∧ fallback=0`）——**新判据无红先证**（违 `rules-MDLT §五.1` 两跑制）。
- **诚实的边界（重要）**：此项**不推翻机制**——**结算拍 24/24 均为 `fresh-confirm`（`?fresh=1` 真实核快照）且 `false`，无结算 fallback**，故"解锁不来自 ageMs≥1200"的**机制成立**。SB 仅针对"`fallback=0` 照字面可被原始日志反证 / 未测量 / 无红先证"这一**口径子句**。
- **建议（交人类）**：把 A-2 判据改写为明确可测：`settlement_branch ∈ {fresh-confirm} ∧ last_poll=false ∧ settlement_fallback_count=0`（并说明"结算拍"定义、排除 fresh=false 旁路探针），并对新判据补 RED（构造 fallback-fresh/unknown 结算 → 必须 FAIL）。

### 观察项（非 SOFT_BLOCK，送达即可）

1. **A-1 `run_start_seq` 误述**：见 §3.5——字段在核库可得（`=0`），真限制是"每会话仅 1 run"。应改述，不要把"未触发"写成"不可得"。
2. **MDLT 正式凭据缺口**：全部 strict6 F40 运行 `mdlt_gate="off"`、`manifest=null`、`case_verdict=null`（adapter 仅 PASS 过程态，判定在 `mine_strict6.py`）。按 `rules-MDLT §四.3`，`off` 产物**不得充当 MDLT 正式证据**。若 A-1/A-2/A-3 要以"通道 B"入收口，需补 `recipe_id+manifest` 与红先证；否则只能作通道 A 补充。
3. **A-3 窄口径需重申**：`post_idle = t_frame_emit − first_confirm_poll_t`（主进程窗）；同批 `D_total` 仍可达 ~200ms 量级（上一轮实测 241–249ms）。"p95≤100"成立但**不等于端到端 ≤100ms**。
4. **簿记不一致**：round9 顶层 `n_valid=24` vs 真值 26；CLOSURE_V2 round9 行 `34.5`（24 子集）配 `n=26`；agents.db `457`→现 `577`；storm 预置 `151` vs DB 存量 `149`（Δ2）；prereg `unlock_gate` 把 dev 口 `5237/9397/23397` 记为"须全 FREE"，而 `preflight.ports_open` 全为 true（gate 文本与事实不符——这些口本就该开）。
5. **两份收口并存**：`CLOSURE_DRAFT.md`（expectations 段仍留"4×≤6=24 valid"旧框，结论行已降格）与 `CLOSURE_V2.md` 并存；建议以 V2 为唯一现状源并归档 DRAFT。
6. **"sessions=0 at boot" 未独立验证**：per-instance `preflight.json` 是**案后快照**（`sessions_total=2`），不能直接证 boot 时 0；仅 kernel 重启节奏 + `cold.db` 空文件为旁证。clean 的"kernel 会话面冷"结论**部分成立、未完全证**。

---

## 5. C. a–e 逐条回答

**a. 整改是否真实？——是。** 依据：inst1=16 例由**目录 16 / truth DB 32 会话 / 16 distinct 注入 nonce** 三路独立坐实；correction 块如实写 `attempted=16 / valid=8 / sub_gate=VIOLATED(inst1)`；`apply_correction.py` 仅追加、rows 未改（字面成立）。

**b. strict6 的 ≤6 是否真满足？——是。** 每实例 truth 侧：**6 个 case 目录 = 6 个 distinct 注入 nonce = 12 个会话（6×2）= 12 行 `event_run_terminal`（每会话 1 run）**；4 实例合计 24 例 / 24 valid，无 OFF/overflow/隐藏例。

**c. 是否仍有未披露的假闭合或口径漂移？——无"计数型"假闭合；有口径漂移 1 处（已列 SOFT_BLOCK）+ 若干观察项。** 具体：A-2 `fallback=0` 未测量且被 raw 日志的 10 条 fallback 探针字面反证（但结算面干净）；A-1 `run_start_seq` 误述为"不可得"；MDLT `gate=off` 凭据不足；陈旧计数（457→577 等）。均**不推翻** A-3 / A-1 送达 / A-2 机制方向。

**d. 四项三值（我的判断）**：

| 项 | 三值 | 依据 |
|---|---|---|
| A-1 | **未闭合**（送达面 已闭合；run 级复用 未闭合） | truth.terminal+frame+canonical 24/24；但每会话仅 1 run ⇒ "旧 run 不封新 run/两回合"**未触发**；帧↔terminal **无 id/seq 级对齐** |
| A-2 | **未闭合（口径待修；机制面已证）** | 结算 24/24 `fresh-confirm=false`（真实核快照，挣脱 age 循环）；但 `fallback=0` 未测量/无红先证/被旁路 fallback 探针字面反证 |
| A-3 | **已闭合（strict6，窄口径）** | n=24，p50 31.0 / p95 57.35 / max 60 <100；逐案可复算 |
| R16 | **未完全闭合**（结构 已闭合；seq 子项 未闭合） | clean ≤6=24（truth 证）、storm n=6 已跑、HTML 齐、attr 30/30；**seq 全 null（既存）**；GN-004 复核=本文件 |

**必须作为收口残差显式登记的**：
1. **A-1 run 级复用**：两回合 live / 旧 run 不封新 run（需 `run_start_seq` 采集 + 2-run 会话）；帧↔terminal id/seq 级对齐。
2. **A-2 判据重述 + 红先证**（结算口径），撤销/限定"fallback=0"字面表述。
3. **R16 seq 全 null**（分落盘产物"空"）。
4. **renderer 共享且已暖**（agents.db 现 577；clean 仅 kernel 面）。
5. **MDLT 正式凭据**（gate=off / 无 manifest / 新判据无红先证）——是否作为通道 B 收口凭据由人类定。

**e. 可提交人类收口裁决？——观察上不反对**（整体仍是"未闭合候选"，不存在据 V2 自称闭合的假闭合），**但**人类裁决时必须先看到下列关键数字 / 事实：

- **整改真实性**：round9 inst1 = 16 attempted / 8 valid（真值），≤6 子门 VIOLATED（已如实降格）。
- **strict6 ≤6**：4 实例 × 6 = 24；**truth 侧 = 6 nonce/实例、12 会话/实例（6×2）**。
- **A-3**：n=24，p50 **31.0** / p95 **57.35** / max **60.0**（全 <100，逐案可复算）。
- **A-1**：truth.terminal **24/24**、live frame **24/24**、canonical **24/24**；**run 级复用未触发**（每会话 1 run）。
- **A-2**：结算拍 `fresh-confirm=false` **24/24**；**但 fallback 旁路探针 10/24（非结算）**，`fallback=0` 口径需澄清 + 红先证。
- **R16**：seq 全 null；renderer userData 共享（577）；storm n=6（存量 ~149 vs 声称 151）。
- **流程**：strict6 全部 F40 `mdlt_gate=off / manifest=null`。

---

## 6. D. 元纪律自查

- □ 已显式加载 `G0-zero-mask-meta-discipline-ritual`；角色 = GN-004 独立观察（咨询相位），**未自称主线程/未授权/未发"通过"**。
- □ 拓扑复核：本任务为"独立复核他人自建产物"，结论独立性即价值 ⇒ 由本观察者亲做，未再下沉（下沉会引入非独立源）。
- □ 独立读原文（非摘要）：round9 correction/apply 脚本/逐案/truth DB；strict6 prereg/RESULT/mine/逐案/truth DB/preflight/f40；原始 dev 探针日志；实现代码 `probeKernelBusy*`/`judge_a2`；两份 CLOSURE；agents.db。
- □ 独立复算：p50/p95/max 逐案重算；`≤6` 用"注入 nonce 数"独立于目录法与 aggregate 法的第三证；A-2 用原始日志逐探针重建（非采信 `branch_dist`）。
- □ 自我纠错：上轮 §3.5"fallback=0"是由"last-poll branch 分布"得出；本轮回溯原始日志**更正**为"结算拍 fallback=0、旁路探针有 fallback"。
- □ 未把"未验证"伪装为结论：`sessions=0 at boot`、`mdlt` 凭据、D_DOM 暖态影响均显式列为限制/观察项。
- □ 只读边界：内核 DB 先拷 temp 再读；未改被观察产物、未起实例、未重启共享面、未无界循环；写仅限本文件。
- □ 三值：全文用 已闭合/未闭合/当前不可判定；整体 R15 = **未闭合（候选）**。
- □ 结论可复现：复算方法（nonce 计数、`event_run_terminal` 行数、探针块解析、分位法）与路径均在 §2/§3 给出。
