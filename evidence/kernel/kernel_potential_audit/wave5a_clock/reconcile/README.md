# wave5a 时钟对账 · 旧核「波1 2.24s vs 波5A 1.18s」差异归因

> 窗口：**2026-11-19 07:22–07:29（本地）**。只读产品，隔离端口 4098 / XDG，旧核 `opencode serve`。
> 执行：全部经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`（4 次适配器运行，均 PASS）；证据写本目录。
> 模型 `deepseek-flash` / `deepseek-v4-flash`（真实配置只声明后者），密钥仅经 env 注入，未落盘。

## 0. 结论（先行）

1. **~1s 差的主因 = 时间窗 / provider 侧（TTFT 与流式收尾行为）**，**不是** config/plugins/MCP/agents/skills、
   不是 agent 选择、不是 prompt 文本、不是「每轮新建 session」、不是 warmup（详见 §3/§4/§5）。
2. 本窗口旧核温态 **p50 ≈ 916ms**（probe n=32）；内核真相 DB 独立复算 **897ms**（n=32）。provider 直连 **p50 ≈ 715–742ms**。
   旧核开销 ≈ 180–250ms。
3. **warmup 只消除每进程首个请求的冷启动（3.4–4.4s）**；对 n=5 的 p50 无稳定影响（A vs B、C vs D 无一致下降），
   对波1 的 n=21 p50 更不可能有影响 ⇒ 不构成 wave1↔wave5a 的差分变量。
4. 波1 的 2239.7ms **不是仪表假红**：内核真相 DB 独立复算其 B3 会话 `turn_ms` median = **2203ms（21/21 匹配）**。
   它在其窗口内是真实的，但**不可跨窗口当作旧核基线**。
5. **波1 2.24s 处置建议 = 降级**：保留为「2026-11-18 18:32 窗口 + 无 warmup + 默认 agent/model（build + deepseek-v4-flash）」的
   历史值，加窗口标注；不得作为旧核通用基线，也不得与 wave5a / 本窗口数字直接做跨窗口比较。

## 1. 口径与矩阵

- prompt 逐字 `reply with OK`（波1 精确复现臂用波1原文 `Reply with the single word: OK`）。
- 计时起点 = `prompt_async` POST 之前瞬间；终点 = 首个 `session.status(idle)` / `session.idle`；**session 创建单独计 `create_ms`，不计入 total**。
- 每格 **5 valid 样本**；有 warmup 的格 = 1 warmup（不计入统计）+ 5 valid；无 warmup 的格 = **首样本即冷启动**。
- 每格 **独立新内核进程**（fresh），采样完立即精确 PID 清理、端口复核 FREE。

### 1.1 指定 2×2（+ 因真实配置不声明 `deepseek-flash` 的必要修正）

| 格 | config | warmup | agent | model | prompt | n | **p50 total_ms** | 温态 med(idx≠1) | 冷启动 idx1 | DB p50 |
|---|---|---|---|---|---|---|---|---|---|---|
| **A** | 真实 | 无 | eureka | deepseek-v4-flash | reply with OK | 5 | **925.1** | 920.7 | **3805.7** | 910 |
| **B** | 真实 | 有 | eureka | deepseek-v4-flash | reply with OK | 5 | **994.8** | 968.6 | 1095.6¹ | 976 |
| **C** | 最小 | 无 | eureka | deepseek-flash | reply with OK | 5 | **914.2** | 895.0 | **3797.3** | 896 |
| **D** | 最小 | 有 | eureka | deepseek-flash | reply with OK | 5 | **759.9** | 827.9 | 628.0¹ | 744 |

¹ B/D 的首个 valid 已在 warmup 之后，非冷启动。

### 1.2 补充隔离臂

| 格 | 设计目的 | p50 total_ms | 温态 med | 冷启动 idx1 | DB p50 |
|---|---|---|---|---|---|
| **R** | realprofile（真实配置+`deepseek-flash`）+ 无 warmup + eureka（=波5A 配置，去掉 warmup） | 888.5 | 812.6 | 4354.0 | 865 |
| **W** | realprofile + warmup + eureka + flash（**=波5A 精确复现**） | 836.2 | 782.5 | 901.7¹ | 815 |
| **E** | **波1 精确复现**：真实配置 + 无 warmup + prompt body **不带 agent/model**（⇒ build + v4-flash）+ 波1 prompt | 1111.6 | 1088.9 | 3908.9 | 1090 |
| **F** | 真实配置 + 无 warmup + eureka + v4-flash + 波1 prompt（隔离 prompt 文本） | 1079.6 | 1011.9 | 3415.0 | 1047 |
| **T** | 仪器诊断（事件时间线，2 样本） | 715.8 | 734.8 | — | 696 |

**没有任何一格落在 2239.7ms ±10%（2016–2463ms）区间**，包括波1 精确复现臂 E（1111.6ms）。

## 2. 会话实验（回答「新建 session 是否每轮多付 ~1s」）

同一内核、同窗口、交错执行：`S-new`（每轮新建）vs `S-reuse`（同一 session 连续 5 轮）。

| 指标 | S-new | S-reuse |
|---|---|---|
| total_ms p50 | 1052.2 | 830.0 |
| create_ms p50 | **14.6** | 0 |

⇒ 新会话创建成本 **~15ms**，量级上不可能造成 ~1s；new vs reuse 的 222ms 差在样本噪声范围内（reuse 略优）。

## 3. provider 直连（同时段校准）

| model | ttft_ms p50 | total_ms p50 | n |
|---|---|---|---|
| `deepseek-flash` | 715.4 | 715.5 | 3 |
| `deepseek-v4-flash` | 720.2 | 742.2 | 3 |

两别名同量级 ⇒ **模型别名不是差值来源**；本窗口 provider 自身 ~0.72s，旧核叠加 ~0.2s。

## 4. 仪器诊断（排除「终端观测口径」伪差）

单元测试级 trace（`rig/runs/m4_trace/trace_T.json`）：`session.status(idle)` 与 `session.idle` **同毫秒到达**
（如 696.8 / 696.8ms）。波1 的 `_is_idle` 只认后者的风险被实测排除 ⇒ 波1 的 idle 与本次 idle 是同一事件类型/同一时刻。

## 5. 第二证据源（内核真相 DB，独立于 SSE 探针）

只读 sqlite（`rig/db_crosscheck.json`，`db_crosscheck.py` 复算）：`turn_ms = assistant.message.time.completed − user.message.time.created`。

| 窗口 | probe p50 | DB `turn_ms` p50 | 匹配数 |
|---|---|---|---|
| 波1（11-18 18:32） | 2239.7（idle） | **2203** | 21 / 21 |
| 波5A o-eureka（11-19 05:48） | 1181.0 | **1161** | 5 / 5 |
| 波5A o-bare | 1294.1 | 1283 | 5 / 5 |
| 本次 reconcile（温态） | 916.1 | **897** | 32 / 32 |

两源一致（差 ≤33ms）⇒ 三个窗口的数字都是真实的窗口内现象，差值来自窗口本身（provider 侧），不是测量方法。

## 6. 判定与置信

- 判定：**时间窗 / provider 侧 TTFT + 流式收尾行为差异** 为主因；本窗口复现不到 2.2s。
- 参考量级：本窗口旧核温态 p50 **916ms**（n=32，min 500 / max 1484）；冷启动首请求 **3.4–4.4s**（每新内核进程必现）。
- `UNDECIDABLE`：① 波1 窗口的 provider 侧 TTFT 无法回溯实测，18:32 同窗口复跑不可行；
  ② provider 连接是否跨样本复用未直接观测（两波结构相同：同一内核进程内连续 21 / 5 样本，故不预期构成差分）。
  ③ 波1 与 wave5a 的 agent/model 原始设置不同（波1 为默认 build + v4-flash；wave5A 为 eureka + flash），但臂 E/F 已分别复现两者方法，结果均 ~1.0–1.1s。

## 7. 给人类的口径校准（选择题）

- **(a) 推荐**：保留波1 2239.7ms 为**窗口标注的历史值**，把旧核基线改为「本窗口温态 p50 ≈ 0.92s（冷启动 3.4–4.4s）」。
- (b) 保留波1 作历史值的同时，在最终报告里把所有跨窗口旧核数字标注窗口 + 降级，不改 `final/REPORT.*` 数值本身。
- (c) 需要严格旧核 vs 新核对比时，**必须在同一窗口同时测两核**；跨窗口对比一律视为无效比较。

## 8. 产物 / 复算 / 清理

- 产物：`samples.jsonl`（68 行，含 smoke/失败臂）、`matrix_summary.json`、`config_diff.md`、`cleanup.json`、本 README。
- 原始运行证据：`rig/runs/<tag>/{samples.jsonl,preflight.json,cleanup_*.json,redfirst_*.json}`；适配器九件：`rig/padapter/<tag>/`。
- 复算：`python reconcile\rig\db_crosscheck.py` → `python reconcile\rig\aggregate_reconcile.py`。
- 清理：每格 `taskkill /PID <自记录 pid> /T /F`，10/10 清理成功，4098/4099 结束态 FREE，无残留内核进程；全程 avail ≥ 9.8GB。
- 未触碰：4096 / 4099 / 23336 / 23333 / 8770 / dev-58；未改任何产品/契约/规则文件与 `final/REPORT.*`。
- **独立复核**：1 叶（`task_id=ses_e0efe3d1fffejsZFotiHEZl1ZE`）从原始证据独立复算，逐格数字与本目录
  `matrix_summary.json` 逐项一致；确认「无任何格落在 2239.7±10%」。台账见 `LEDGER.md`。
