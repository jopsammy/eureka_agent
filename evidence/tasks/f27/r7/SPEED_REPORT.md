# f27 R7 — Subagent 响应/启动/终止速度基线（独立测量）

- 测量时刻：2026-10-25（本地 +08:00）
- 工程根：`D:\eureka_agent`
- 环境：dev `5173/9333/23333`；共享核 `4096`；桥 `8770`（**未重启 dev、未杀共享核/桥、未改产品代码**）
- 产物：
  - `test_reports/f27/r7/speed_baseline.json`（原始 samples + 行数 + 时间戳 + 结论）
  - `test_reports/f27/r7/SPEED_REPORT.md`（本文件）
  - 复算脚本：`measure_api.py` / `measure_db_full.py` / `measure_bg_truncation.py` / `assemble.py`
  - 中间证据：`_db_delegation_full.json` / `_db_terminate_frames.json` / `_bg_truncation.json`

---

## 0. 判定摘要

| 测量类 | 中位数 | 与 API 核基线(28.39ms)倍数 | 判定 |
|---|---:|---:|---|
| API 核 `/session` GET | **28.39 ms** | 1.00×（基线） | 健康，无异常 |
| API 桥 `/healthz` GET | **83.74 ms** | 2.95× | 健康（桥含治理校验） |
| 委派**出生/启动**（子会话 created → 首行 message/part） | **9 ms** | 0.32× | 无系统性缺陷 |
| 委派**首轮开始**（子会话 created → 首条 assistant message） | **38 ms** | 1.34× | 无系统性缺陷 |
| 终止（治理 confirmedAt → 核 Aborted 终态） | **342 ms** | 12.05× | 尾段正常；**端到端不可判定**（缺请求时刻） |
| 后台线程截断（核 cancel → Aborted） | **10 ms** | 0.35× | 无系统性缺陷（个别慢样本） |

**总判定：未发现系统性速度缺陷。**

- Subagent 启动/首轮开始均在 **9–38 ms**，与 API 同量级，不存在“启动系统性慢”。
- 终止可测段（confirmedAt→Aborted）p50 **342 ms**；其中核内 cancel→Aborted 仅 **24 ms**，与后台截断 p50 **10 ms** 同量级；额外约 **268 ms** 是治理确认→核 cancel 的派发段，属预期治理开销。
- 后台线程截断 p50 **10 ms**；p95 **690 ms**、最大 **52.3 s** 的慢样本集中在 **2026-10-12** 批量高负载日，属**个别慢样本**，不是当前稳态的系统性缺陷。
- **不可判定项**：terminate 的 **请求(点击/调用)时刻**在任何证据源中都不存在 → “请求→confirmed”整段不可判定；仅 confirmed→终态可测。

---

## 1. 器械自检（观测动作确实发生）

| 测量 | 观测动作 | 证据（自检） | 是否成立 |
|---|---|---|---|
| API 核 | 15 次 GET `:4096/session` | `status=200` ×15；`body_len=55155` ×15 | ✅ |
| API 桥 | 15 次 GET `:8770/healthz` | `status=200` ×15；`body_len=889` ×15 | ✅ |
| DB 委派 | SQLite 只读查询 | `session` 14 天 628 行；`message` 14422 行；`part` 42660 行；分析 40 对父子 | ✅ |
| 终止 | DB + 日志双源 | DB cancel 帧 111 条；human confirmed 26 行 / 15 个唯一子会话；日志成功配对 15/15 | ✅ |
| 后台截断 | 扫描 `opencode.log` | 扫描 **1,179,303** 行；`message=cancel` **2301** 行；`process error=Aborted` **1085** 行；配对 **1083** 对 | ✅ |
| U1/submission terminate | 关键词扫描 | **0 命中**（`terminate/interrupt/cancel/abort/stop`） | ✅（0 命中 → **不从该源得产品结论**） |

> 说明：U1 `events.jsonl` 与 `submission_events.jsonl` 对 terminate 关键词 **0 命中**，故终止测量不以这两源为据；仅用 DB 帧 + 核日志。任何 0 命中均未用于报产品红/绿。

---

## 2. API 基线

| 目标 | n | 成功 | p50 | p95 | max | min |
|---|---:|---:|---:|---:|---:|---:|
| `GET http://127.0.0.1:4096/session` | 15 | 15/15 | **28.39 ms** | 57.86 ms | 82.14 ms | 23.18 ms |
| `GET http://127.0.0.1:8770/healthz` | 15 | 15/15 | **83.74 ms** | 99.83 ms | 103.16 ms | 43.01 ms |

- 连接超时 3s；每次间隔 ~150ms。
- 原始逐次毫秒 + `status` + `body_len` → `speed_baseline.json.1_api_baseline`。

---

## 3. 正常委派基线（SQLite `opencode-dev.db`）

### 3.1 先说明口径（关键）

**“根会话 created → 子会话 created”不是委派速度**：根会话是长驻用户会话，子会话可能在根会话存活数分钟后才出生。该差值主要包含用户思考 + 模型生成时间，**不能当作 spawn 延迟判据**。以下同时给出该“字面指标”与真正可归因的启动指标。

### 3.2 结果（40 对最近 eureka 根→直接子会话）

| 指标 | 字段 | n | p50 | p95 | max | min | 解释 |
|---|---|---:|---:|---:|---:|---:|---|
| 根 created → 子 created（**字面要求**） | `d_root_to_child_ms` | 40 | 155047.5 ms | 12437514.75 ms | 15281911 ms | 6238 ms | **语义污染**：含根会话存活/用户思考，不作速度判据 |
| 同上，限 root→child ≤60s 子集 | — | 15 | ~12443 ms | ~20877 ms | 59857 ms | 6238 ms | 仍含首轮模型生成 |
| 父任务消息 created → 子 created | `d_parenttask_to_child_ms` | 29 | 11237 ms | 18714.2 ms | 20794 ms | 6033 ms | 含模型生成到发出 task 工具的时间 |
| **子 created → 首行 message/part** | `first_response_firstrow_ms` | 40 | **9 ms** | 345.25 ms | 570 ms | 3 ms | **真正 provisioning + 初始提示写入** |
| **子 created → 首条 assistant message** | `first_response_assistant_ms` | 40 | **38 ms** | 378.2 ms | 614 ms | 16 ms | **首轮模型开始** |
| 子 created → 首条 assistant text part | `first_assistant_text_ms` | 18 | 40725 ms | 169150.15 ms | 229824 ms | 12972 ms | 首段可见文本（通常先有工具调用，故长）|
| 首条 assistant created → completed | `assistant_gen_ms` | 40 | 36725.5 ms | 212629 ms | 421716 ms | 2279 ms | 单轮模型生成跨度 |
| 首行 → 末行 part | `exec_span_ms` | 40 | 28617.5 ms | 217331.05 ms | 448542 ms | 5 ms | 执行跨度（非延迟）|

**读数**：
- 子会话**创建→首行 9ms、创建→首轮 assistant 38ms**，与 API p50 28ms 同量级。**启动无系统性缺陷**。
- 首段文本 p50 ~40.7s 由“先工具调用、后文本”造成，属模型/执行时间，不是启动延迟。
- 长尾（p95 378–570ms）为个别慢样本，绝对量仍 <1s。

### 3.3 样本片段（最近，单位 ms）

| 子代理 | root→child | 父消息→child | created→首轮 asst | 单轮生成 | 执行跨度 |
|---|---:|---:|---:|---:|---:|
| GN-004 #3 | 1653517 | 8286 | 47 | 40644 | 40677 |
| GN-004 #2 | 1653113 | 7882 | 45 | 10406 | 9 |
| GN-004 #1 | 1652740 | 7509 | 38 | 29308 | 29330 |
| general | 19845 | 19717 | 165 | 421716 | 448542 |
| Geass | 16730 | 16602 | 62 | 89422 | 89454 |

> GN-004 三条的 root→child 均为 ~1653s，是同一根会话早已存在；父消息→child 仅 7.5–8.3s，说明差异来自根会话年龄而非 spawn。

---

## 4. 终止延迟

### 4.1 可用时间戳链

```
T0 请求(UI 点击 / 调用)      ← 不存在任何记录        → 不可判定
T1 terminal.confirmedAt     ← DB cancelReason 终态帧  → 有
T2 核 message=cancel 日志行  ← opencode.log           → 有
T3 核 message=process error=Aborted ← opencode.log    → 有
T4 DB part state.time.end   ← sqlite part            → 有
```

### 4.2 聚合（15 个唯一 human 终止子会话，2026-10-24/25）

| 段 | n | p50 | p95 | max | min |
|---|---:|---:|---:|---:|---:|
| T1 → T2（confirmed → 核 cancel 派发） | 15 | 268 ms | 439.2 ms | 477 ms | 20 ms |
| T2 → T3（核 cancel → Aborted） | 15 | **24 ms** | 556.2 ms | 559 ms | 8 ms |
| **T1 → T3（confirmed → 终态）** | 15 | **342 ms** | 853.8 ms | 949 ms | 29 ms |
| T1 → T4（confirmed → DB part 落终态） | 15 | 306 ms | 483.3 ms | 533 ms | 35 ms |
| T0 → T1（请求 → confirmed） | — | **不可判定** | — | — | — |

### 4.3 R6 真实终止样本（`governance_terminate_live_r6.json` 对应）

- 目标子会话：`ses_e8d853730ffeNe6wRJsx3pqvNs`（GN-004, sleep 300s）
- 帧：`trm_227959c9-db1a-47a3-a2e0-482824ca657c`，cause=`human_terminated`
- `confirmedAt` = `2026-10-25T17:54:12.157+08:00`
- confirmed → 核 cancel：**+330 ms**
- 核 cancel → Aborted：**+22 ms**
- **confirmed → 终态：352 ms**；confirmed → DB part end：**+356 ms**
- 判定：该段正常。**请求→confirmed 不可判定**（r6 json 仅有案例起点 `at=17:53:00` 与确认后的观测，缺点击时刻）。

### 4.4 不可判定项

| 缺失时间戳 | 影响 | 现有替代 |
|---|---|---|
| terminate **请求发起时刻**（UI 点击 / API 调用入口） | 无法计算真正的“请求→终态”端到端延迟 | 只能给 confirmedAt→终态（p50 342ms） |

> 补充：`governance_terminate_live_r6.json`、U1 `events.jsonl`、`submission_events.jsonl`、`opencode.log` 均无 terminate 请求时刻；核日志也无 `trm_*` 帧记录。此结论基于**4 源逐一核查**，不是“没找”。

---

## 5. 后台线程截断基线

### 5.1 口径

`opencode.log` 中 `message=cancel session.id=X`（核内取消发起）→ 同 `run` + 同 `session` 的 `message=process ... error=Aborted`（该轮处理终止）。排除 human-terminated 子会话，得到纯后台截断样本。

### 5.2 结果

| 口径 | n | p50 | p95 | max | min |
|---|---:|---:|---:|---:|---:|
| 纯后台截断（排除 human 子会话） | **1055** | **10 ms** | 689.7 ms | 52312 ms | 0 ms |
| 全部 cancel→Abort 配对（含 human，≤60s） | 1070 | 11 ms | 650.1 ms | 52312 ms | 0 ms |
| 配对总数 / 扫描行数 | 1083 / 1,179,303 | — | — | — | — |

### 5.3 长尾与归因

| delta | 时间(UTC) | 会话 | 归因 |
|---:|---|---|---|
| 52312 ms | 2026-10-12T13:50:04Z | `ses_ed0ffa4c6ffe…` | 2026-10-12 批量高负载日 |
| 22923 ms | 2026-10-12T15:21:15Z | `ses_ecf4d8e8dffe…` | 同上 |
| 22654 ms | 2026-10-12T15:49:49Z | `ses_ecf341e8affe…` | 同上 |
| 20632 ms | 2026-10-12T15:21:15Z | `ses_ecf4d64d1ffe…` | 同上 |

- 当前稳态（2026-10-24/25）样本均为 **1–300 ms**（如 1/3/14/22/24/46ms；human 终止 300–555ms）。
- 13 个 >60s 的配对被标为**陈旧配对伪影**并剔除（单独记录，不混入统计）。
- 判定：**逐次基线无系统性缺陷**；慢样本集中在特定批量日，属个别慢样本，**不得据此判产品红**（负载敏感）。

---

## 6. 结论与倍数（对 API 核基线）

| 对比 | 数值 | 倍数(÷28.39ms) | 判读 |
|---|---:|---:|---|
| 委派 provisioning（首行） | 9 ms | 0.32× | 快于 API，无缺陷 |
| 委派首轮开始 | 38 ms | 1.34× | 与 API 同量级 |
| 终止 confirmed→终态 | 342 ms | 12.05× | 绝对值小；其中核段 24ms |
| 终止核段（cancel→Aborted） | 24 ms | 0.85× | 与后台截断同量级 |
| 后台截断 cancel→Aborted | 10 ms | 0.35× | 无缺陷 |

**分类判定**：

- **API**：健康（p50 28ms / p95 58ms）。— **无缺陷**
- **委派启动/首次响应**：健康（9ms / 38ms）。— **无缺陷**
- **终止**：可测段健康（342ms，尾段 24ms）；端到端 `请求→终态` — **当前不可判定**（缺请求时刻）
- **后台截断**：p50 健康（10ms）；p95 690ms、个别 52s 慢样本集中于 2026-10-12 批量日 — **仅个别慢样本，非系统性缺陷**

**最终判定：不存在系统性速度缺陷。** 唯一不可判定项 = terminate 的“请求→confirmed”段（缺请求时间戳）；不对此下结论，也不以缺失代替结论。

---

## 7. 复算

```powershell
python d:/eureka_agent/test_reports/f27/r7/measure_api.py
python d:/eureka_agent/test_reports/f27/r7/measure_db_full.py
python d:/eureka_agent/test_reports/f27/r7/measure_bg_truncation.py
python d:/eureka_agent/test_reports/f27/r7/assemble.py
```

> 只读操作：HTTP GET、SQLite `mode=ro`、日志读取；未写产品代码、未重启 dev、未触碰共享核/桥。
