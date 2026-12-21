# R14 终止链报告规格（设计稿）

> **性质：设计，不是运行结论。** 本文不含 R14 实测数据；出现的所有数字均为 R13.5c / R13.5b / R13.5 / R11 的**基线**，已逐项标注来源。R14 运行叶按本文产出报告；**不得把本文当 R14 结果引用**。
>
> 日期：2026-11-17 · 角色：`R14-REPORT-DESIGN` 叶（只读设计面）
> 纪律：`G0-zero-mask-meta-discipline-ritual`（lelouch，逐节点召回）→ `popper-sword` → `popper-sword-coding`
> 边界：只写 `test_reports/f34/r14/report_design/**`；不跑 live/dev；不写 `public/`、`current-note.md`；不改产品代码；命令 ≤30s。
> **未自闭合声明**：本文为设计交付，未运行、未独立复核；须父层 / R14 spec / GN-004 复核后方可作为运行叶输入（见 §9）。

---

## 0. 阅读前必读（使用约定）

### 0.1 口径优先级（冲突时按此裁定）

| 优先级 | 来源 | 状态 | 说明 |
|---|---|---|---|
| 1 | **R14 spec 四锚**（`.trae/specs/.../` 或 `.eureka/specs/r14/`） | **尚未检索到** | 开工时 `test_reports/f34/r14/**` 无任何运行产物；`.trae/specs/f34-subagent-hang-guard/topology.md:330` 只有一行「接续」，无 R14 四锚 |
| 2 | 本文 | 设计候选 | A/B/C/D 定义与判据为**临时冻结候选**，待 R14 spec 确认 |
| 3 | `r13_5b/report.md` §3（R14-A/B/C/D 动作） | 已有原文 | 本设计的直接依据 |
| 4 | `r13_5c/contract.md`（段定义 / 恒等式 / null 纪律） | 已冻结 | R14 沿用，除非 R14 spec 显式改写 |

**已知冲突（必须在 R14 spec 中裁掉）**：

- `r13_5/decision.md` §9.4（2026-11-13）把「主进程/桥 frame emit 路径（A_main tail）」列为 R14 第一优先；而 `r13_5b/report.md` §3（2026-11-14，更晚）与 `topology.md:330` 把 R14 定义为 A( status 端点 ) / B( mirror·abort confirmedAt ) / C( label layout ) / D( G5/G8 )。两者措辞不同。
- 本设计**采信更晚的 r13_5b §3 + topology 接续行**为 A/B/C/D 定义；`decision.md` §9 的「A_main tail」在本文降级为 **R14 的观察项**（M3/S2 必须报告 A_main 尾部仍由谁构成），不单列为第五个工作项。若 R14 spec 另有裁决，以 spec 为准并登记变更。

### 0.2 四值语义（全文强制）

| 值 | 含义 | 禁止 |
|---|---|---|
| `PASS` | 前置门 PASS + 器械自检 PASS + 逐环判据满足 + identity 闭合 | 不得以「报告已写完」「F40 case 执行 PASS」替代 |
| `FAIL` | 前置/自检成立且判据**确实未满足**（判据已被红先证证明有区分力） | 不得把「无观测」写成 FAIL |
| `UNDECIDABLE` | 观测面不成立 / 无法结构性触发 / 样本不足 / 无法归因 | 不得写成 0、绿、或「默认通过」 |
| `BLOCKED` | 前置未满足（资源 / 端口 / 实例 / 配置 / 权限），未注入 | **不是产品红/绿**；不得计入 PASS/FAIL 分子分母 |

> **「未证明不是失败」声明（必须出现在 HTML 首屏与每节脚注）**：`UNDECIDABLE` / `BLOCKED` 只说明本轮没有取得可判定证据，**既不证明通过，也不证明失败**。图中不得把它们画成 0 ms 或省略；必须单列状态带/状态列。

### 0.3 数据来源纪律

- 每张图、每个数字必须能回溯到 `summary.json` / `per_sample.json` 的字段与原始证据路径；**禁止手写数字进 HTML**（见 §7.3）。
- `null` 与 `0` 严格区分：缺失 mark ⇒ `null` + `null_reason`（`r13_5c/metrics_schema.json:39`）；不得补 0、不得插值、不得用均值填充。
- live 数据与合成/静态/外推数据**不得同表混算**（A0 static 必须独立面板标注 `STATIC`）。

---

## 1. 汇报结构（章节骨架）

HTML 与 `report.md` 使用同一章序；每节固定四件套：**问题 → 数据来源 → 判定 → 禁止读法**。

| 节 | 标题 | 必须回答 | 主证据 |
|---|---|---|---|
| 首屏 | `S0 结论` | 达标了吗？尾在哪？R14 四项各到什么程度？哪些没判定？ | verdict register + M1/M7 |
| 方法 | `S1 方法与可比性` | 在哪个实例/offset/端口跑？几片几样本？顺序？和谁比？器械是否自检？ | environment / time_wall / instrument |
| B_render | `S2 B_render 分解` | 端到端多少？五个直接段各多少？p95 尾由谁构成？ | M2 + S1 |
| A_main | `S3 A_main 分解` | 五个子段各多少？preflight 的 status 端点腿多少？尾由谁构成？ | M3 + S2 |
| 统计 | `S4 统计与剔除` | 离群是谁？剔除后位移多少？结论是否依赖单个样本？ | S8 + stats_exclusion |
| 七类 | `S5 七类矩阵` | 七类各 n / p50 / p95？哪些 BLOCKED/UNDECIDABLE？ | M6 |
| R14 增量 | `S6 R14-A/B/C/D` | 每项：基线→实测→判定→机制证据；是否同构/是否真正被触发？ | M7 + S2..S5 |
| 残余 | `S7 残余与未判定` | 哪些 UNDECIDABLE/BLOCKED？补观测是什么？谁负责？ | gaps 索引 |
| 证据 | `S8 证据索引` | 每个结论对应哪个文件/命令/行号？ | evidence_index.json |
| 附录 | `S9 附录` | 口径词典、原始样本、事故/墙、GN-004、变更文档 | 全部 |

### 1.1 首屏结论模板（Q→A，最多 8 行）

| # | 问题 | 答案（运行叶填） | 判定 | 证据 |
|---|---|---|---|---|
| Q1 | `D_total` single p50 是否 <300 ms？ | 值 / n / 差多少 | PASS/FAIL | M1 |
| Q2 | B_render 尾在哪一段？ | `frame→stream` / `render_end→commit` / 其它 | —（描述） | M2 |
| Q3 | A_main 尾是核还是配套？ | `A_main_kernel` vs preflight/post_idle 占比 | — | M3 |
| Q4 | R14-A：preflight 是否 36→10–15 ms？ | 基线/实测/机制证据 | PASS/FAIL/UNDECIDABLE | S2 |
| Q5 | R14-B：post_idle p95 是否 ≤100 ms（在尾条件下）？ | 基线/实测/是否触发 fallback | 四值 | S3 |
| Q6 | R14-C：store→commit 是否 ≤80 ms 且布局同构？ | 基线/实测/layout_equiv | 四值 | S4 |
| Q7 | R14-D：G5/G8/D_DOM 是否变为可判定？ | 逐项四值 | 四值 | S5/S6 |
| Q8 | 本轮不宣称什么？ | 明确「未闭合项」一行 | — | §7 |

> 首屏固定追加一行：**「本轮未证明的不是失败；`UNDECIDABLE`/`BLOCKED` 见 §7」**。

### 1.2 方法与可比性（S1）必须写明的字段

- **实例**：offset、vite/cdp/api 端口、branch（B-old=旧核 / B-new=prokaryon）、bridge 端口、kernel base URL、是否独立栈。
- **共享面**：共享核/桥 owner（PID）前后、人类 Cherry 23333 是否触碰、是否重启共享面。
- **采样**：每臂 n、每片 case 数、片墙值、顺序（1→n 是否随机化）、跨几个栈生命周期、臂是否同实例切换。
- **器械**：F40 入口、探针版本、插桩开关（`EUREKA_F02R9B_SEQ` 等）、器械自检面（kernel/ui/clock/identity/guard）。
- **基线**：`baseline_id` + 数据集 + 样本 id 列表哈希（见 §8 输入 4）。
- **不可比声明**：跨核（F701 vs F34）、跨环境（不同 offset/机器负载）、跨语义（N++ 1-commit vs 2-commit）必须逐条列出，禁止相减。

---

## 2. 图目录

> 命名：主图 `M1..M7`；辅图 `S1..S8`。所有图必须由生成脚本从 `summary.json` / `per_sample.json` 出图，脚本入 `r14/analysis/`，图入 `r14/charts/`，manifest 入 `r14/charts/chart_manifest.json`。
> **通用禁则**：禁止把 p50 相加；禁止跨图混用不同 n 的分位数；禁止把 `null` 画成 0；禁止只画 p50 而隐藏 p95/tail；失败样本必须可见（状态带/空心点），不得静默剔除。

### 2.1 主图

| ID | 回答什么问题 | 类型 | x | y / 单位 | 样本 / n | 聚合 | 基线 / 对照 | 失败展示 |
|---|---|---|---|---|---|---|---|---|
| **M1** | `D_total` 的分布与 300 ms 门：达标率、双峰、尾 | 逐案 strip + 箱线 + 300 ms 门线 | case 序号（按 p50 排序）/ 臂 | `D_total`（ms） | 全部有效 case；n 标注 | 逐样本点 + p50/p95 线；**不聚合相加** | R13.5c `D_total` p50 352.1 / p95 532.7（n=21）；R11 single 317.8 | `UNDECIDABLE`/`BLOCKED` 画在独立状态带；失败点不置 0 |
| **M2** | B_render 的端点守恒与子段构成（p50 / p95 / max 三个真实样本） | 堆叠条（每个统计量取**同一样本栈**） | 段（frame→stream … commit→DOM） | ms；同时标 share% | n=有效样本；三栈分别注明 case id | 直接时间戳差；堆叠高度 = 该样本的 B_render 实际值；share = 逐样本均值 | R13.5c B_render 190.6 / 467.7；段定义见 `contract.md:31-42` | 缺失段画斜纹 + `null_reason`；不得用 0 补齐 |
| **M3** | A_main 子段构成与尾（含 R14-A 的 status/truth 腿） | 堆叠条 + 尾部 ladder | 子段（decide→kind / preflight / pre_dispatch / A_main_kernel / post_idle） | ms；share% | n=有效样本 | 同 M2（真实栈）；`busy ⊆ truth` 只作注释，不叠入高度 | R13.5c：11.5 / 36.0 / 4.2 / 29.1 / 39.0，A_main 118.9（n=21） | 同 M2；`A_main_kernel` 必须标注「严格子区间，非核总耗时」 |
| **M4** | case-level 瀑布 / 尾梯：最慢 5 案的时间都花在哪 | 水平瀑布（每案一行，段着色）+ 右侧总量 | 时间（ms，从 `t_decide` 起） | 段 | top-5 tail + 全量缩略条 | 逐案原始时间戳；不平均 | R13.5c top tail：#11 619.6 / #6 467.7 / #7 292.2 | 失败/未判定案单独列表，不混入 top-5 |
| **M5** | A/B 配对：R14 臂 vs 基线臂（或 ON vs OFF）净效应 | 配对 dumbbell / Δmean 柱 + 逐对线 | 指标（D_total / B_render / D_commit / A_main / post_idle） | Δ ms（ON−OFF，负=更快）；附 t / 胜场 | 配对数 n_pairs；每臂 n | **配对**均值差 + 配对 t + 胜/负场；不使用独立样本合并 | 基线见 §8 输入 4；R14-C 必须同输入同布局 | 无效对整对剔除并计数；不得只报 win |
| **M6** | 七类矩阵：七类场景的延迟与覆盖 | 热力矩阵（行=tier，列=指标） | tier | p50 / p95（ms）；格内 n + 判定徽标 | 每类 n≥20 | 每格独立统计；**禁止跨行相加/平均** | R11 七类矩阵（`R11_SUMMARY.json` + ROUND11 HTML §2）仅作 `BASELINE(R11)` | n<20 = 斜纹 `UNDECIDABLE(insufficient_n)`；未跑 = 灰 `NOT_RUN`；BLOCKED = 橙 |
| **M7** | R14 四项增量：目标 vs 实测（每个子项一个小图） | 4 联小图（target bullet / 基线→实测箭头） | 子项 | ms 或 bool（D 项） | 各子项自身 n | 点估计 + p50/p95；D 项用状态矩阵 | 基线：preflight 36.0 / post_idle 78.0（clean）或 1174（尾）/ D_commit 132.2 | 未触发目标条件 = `UNDECIDABLE(target_not_exercised)`，不得显示「已达标」 |

### 2.2 辅图

| ID | 回答什么问题 | 类型 | 关键编码 | 基线 / 对照 | 失败展示 |
|---|---|---|---|---|---|
| **S1** | B_render 各段 p50/p95 横条 + 尾部散点（哪段贡献 p95） | 横条 + 散点 | 段 / case；散点标 case id | R13.5c fig1/fig2（基线快照） | 缺失段标 `null`，不画 0 |
| **S2** | R14-A：preflight 内部（kind/gov/truth/busy）+ status 端点请求数 / 页数 / cacheHit / 端点耗时 | 分组条 + 表 | 腿；请求数；cache hit 布尔 | 36.0 / 31.0 / 4.0 / 3.0 / 30.0（p50，R13.5c） | 端点零观测 = `UNDECIDABLE(no_observation)` |
| **S3** | R14-B：post_idle 分布 + mirror 路径（fast/coalesced/fallback_1200/sse_idle）+ abort confirmedAt 拆分 | 分布 + 堆叠 + 散点 | `mirror_path`；`abort_confirmed→idle`；`idle→frame` | R13.5c post_idle p50 39.0 / p95 78.0；R13.5 尾 3/4≈1200 fallback（`r13_5b/report.md:14`） | 未触发 idle 缺失条件 ⇒ 标 `target_not_exercised` |
| **S4** | R14-C：label layout 相位拆分（render_end→label_end / label_end→label_layout / layout→iso / iso→commit）+ 布局同构证据 | 堆叠条 + 同位哈希/差分表 | 相位；`label_count`；`layout_hash`；`layout_equiv` | R13.5c 13.3 / 100.8 / 4.9 / 0.0；D_commit 132.2 | `layout_equiv=false` ⇒ 不得计入收益，单列 FAIL(equivalence) |
| **S5** | R14-D：D_DOM / commit→paint / commit_seq_len / longtask | 分布 + 事件标尺 | `commit_seq_len`；`longtask_max_ms`；`commit→observer`；`observer→paint` | R13.5c D_DOM 36.0 / 69.3；commit→paint 52.8 / 289.1 / max 308.5 | 无 seq/trace = `UNDECIDABLE`，不得 0 |
| **S6** | 观测面矩阵：G5（桥/核 × 三时点）、G8（truth/synth）、guard（native/old/not_applicable） | 状态矩阵 | 观测面 × 状态 | R13.5c：G5 桥零观测 / G8 synth `FAIL(truth_only_missing_finish)` / guard native 21/21 | 用四值单元格，不用颜色代替文字 |
| **S7** | 覆盖与来源：栈生命周期 × case 序号 × 臂 × 有效性 | 时间线 / 分组条 | offset、栈批次、顺序、有效/无效原因 | 无（来源图） | 无效 case 写明原因（timeout/blocked/null） |
| **S8** | 统计附录：SET-A vs SET-B 分布、Q-Q、离群诊断 | 直方/箱线/Q-Q/诊断 | 指标 × SET | R13.5c `stats_exclusion/` figS1–S8 | 检验不适用 = `UNDECIDABLE`，不伪造 p |

### 2.3 每图的固定注释块

每张图下方必须有 4 行，不允许省略：

```
怎么看：<x 是什么、y 是什么、单位、样本量、聚合方式>
说明什么：<一句话结论槽位（运行叶填）>
注意：<该图的已知偏差 / 不可比点 / 窗口常量>
判定：<该图支撑的 verdict id（来自 verdicts.json）或「描述性，不作判定」>
```

---

## 3. 指标口径

### 3.1 沿用 R13.5c 的段定义（R14 默认不变）

来源：`r13_5c/contract.md:30-51`；字段与 owner 见 `r13_5c/metrics_schema.json:7-38`。

```text
B_render = t_ui - t_frame_emit
  = frame→stream + stream→store_pre + store_pre→store_post + store_to_commit + commit→DOM
  frame→stream        = marks.stream     - frame_emit        # EurekaAgentService.ts:5583 → AgentSessionMessages.tsx:390
  stream→store_pre    = marks.store_pre  - marks.stream       # clusterTerminalFactsStore.ts:286
  store_pre→post      = marks.store_post - marks.store_pre    # clusterTerminalFactsStore.ts:293
  store_to_commit     = marks.commit     - marks.store_post   # ClusterTreeTrigger.tsx:1607
  commit→DOM (t_ui)   = t_ui             - marks.commit       # probe MutationObserver flip
  render_end→commit 子段：
    render_end→label_end / label_end→label_layout / label_layout→iso / iso→commit

A_main = t_frame_emit - t_decide
  = decide→kind + preflight + pre_dispatch + A_main_kernel + post_idle
    decide→kind   = per_sample.decide_to_kind
    preflight     = pf_done - pf_kind_start（子腿 kind / gov / truth / busy；busy ⊆ truth）
    pre_dispatch  = per_sample.pre_dispatch_est
    A_main_kernel = per_sample.A_main_kernel（桥 interrupt→idle；严格子区间，非核总耗时）
    post_idle     = per_sample.first_poll_to_frame（SSE idle 延迟 + confirm tick）
```

**恒等式与容差（强制）**：

- B_render 五段和 = B_render：是 **definitional/telescoping** 检查（首尾相消恒为 0），只证明「无缺 mark、端点对齐」，**不是语义正确性的独立证明**；语义由 mark 单调性 + 全段非负 + 逐 mark provenance 支撑（`contract.md:53-59`）。
- A_main 五段和 = A_main：容差 **≤1.5 ms**（R13.5c 实测 1.04 raw / 1.0 rounded）。
- 任何新段（R14 新增）必须同时给出：父段 = 子段和的残差（n / max），缺失 = `null` + `null_reason`，重叠（如 `busy ⊆ truth`）必须显式声明，不得重复计入父段高度。
- **p50/p95 不可相加**：堆叠图必须取**同一个真实样本**的段值；share 用逐样本均值；跨样本分位数相加一律视为反模式（§5-A1）。

### 3.2 R14 新增口径（临时冻结候选，待 R14 spec 确认）

#### R14-A — status 端点 / preflight

| 字段 | 单位 | 定义 | 聚合 | 用途 | 缺失 |
|---|---|---|---|---|---|
| `status_req_count` | 次/次 preflight | 一次 preflight 内对 `/session/status` 的请求数（桥 + 核分别计） | p50 / mean / max | 判断是否减少查询风暴 | `null + reason` |
| `status_pages` | 页 | 核全量分页页数（≤20×200 的分页） | p50 / max | 有界查询证据 | `null` |
| `status_cache_hit` | bool / share | 桥读合并缓存是否命中（TTL 500 ms，`u0_capacity_params.py:149`） | share | 机制证据（不是结果本身） | `null` |
| `status_kernel_ms` | ms | 核端点服务时长 | p50 / p95 | 区分「查询少」与「核快」 | `null` |
| `status_bridge_ms` | ms | 桥端点（含排队/合并）时长 | p50 / p95 | 同上 | `null` |
| `preflight_truth_ms` / `kind` / `gov` / `busy` | ms | 沿用 R13.5b 子腿 | p50 / p95 | 解释 preflight 变化 | `null` |
| `preflight_total_ms` | ms | `pf_done - pf_kind_start` | p50 / p95 | 目标对齐（36→10–15） | `null` |

**判据**：`preflight_total_ms` p50 落入 10–15 ms，**且** `status_req_count` 下降或 `status_cache_hit` 显著上升（二者至少一项），**且** A_main 恒等式仍闭合。只有数字下降而机制腿无对应变化 ⇒ 判 `UNDECIDABLE(unattributed_gain)`，不得记 PASS。

#### R14-B — mirror / abort confirmedAt / post_idle

| 字段 | 单位 | 定义 | 聚合 | 用途 | 缺失 |
|---|---|---|---|---|---|
| `abort_sent_at` | epoch ms | 主进程发出 abort 的时刻 | 原始 | 事件锚 | `null` |
| `abort_confirmed_at` | epoch ms | **abort 确认**时刻（桥/核确认，非 request 发出） | 原始 | 替代 SSE idle 的锚点 | `null` |
| `idle_event_at` | epoch ms | SSE `session.status idle` 到达时刻 | 原始 | 旧路径对照 | `null` |
| `mirror_path` | enum | `fast` / `coalesced` / `fallback_1200` / `sse_idle` | share | 判定尾机制 | `null` |
| `mirror_age_ms` | ms | mirror 快照年龄（probe `ageMs`） | p50 / p95 / max | 是否触 1200 上限 | `null` |
| `fallback_fired` | bool | 是否触发 `STOP_BUSY_MIRROR_MAX_AGE_MS=1200` 回退 | share | 尾的直接证据 | `null` |
| `post_idle_split.abort_confirmed→idle` | ms | abort 确认 → idle 可见 | p50 / p95 | 新机制收益 | `null` |
| `post_idle_split.idle→frame` | ms | idle → frame emit | p50 / p95 | 剩余常数项 | `null` |
| `post_idle_ms` | ms | `first_poll_to_frame` | p50 / p95 / max | 目标对齐（p95 ≤100） | `null` |

**判据（关键防呆）**：目标「p95 1.17 s → ≤100 ms」必须在**能复现 idle 缺失/SSE `kernel_eof` 的尾条件**下评估；若本轮样本没有触发任一尾条件（`fallback_fired=0` 且无 `kernel_eof`），即使 p95 很低，也判 `UNDECIDABLE(target_not_exercised)`，**不得宣布 B 达标**。反之，若尾条件存在且 p95 仍 >100 ms ⇒ `FAIL`。

#### R14-C — label layout（渲染增量 + 同构）

| 字段 | 单位 | 定义 | 聚合 | 用途 | 缺失 |
|---|---|---|---|---|---|
| `label_count` | 个 | 本 case 参与布局的 label 数 | 原始 | 工作量归一 | `null` |
| `label_solve_ms` | ms | `label_end → label_layout` | p50 / p95 | 主段 | `null` |
| `label_solve_per_label_ms` | ms/个 | `label_solve_ms / label_count` | p50 | 排除「样本变小」造成的假收益 | 分母 0 → `null` |
| `layout_hash` | hex | 对所有 label 最终坐标（含节点几何）做稳定哈希 | 每案 | 同构证据 | `null` |
| `layout_equiv` | bool | 同输入下 `layout_hash` 与基线臂一致 | share | 等价性门 | `null` |
| `visual_diff_px` | px / ratio | 可选像素差分（若渲染可比截图） | max | 辅助同构 | `null` |
| `render_end_to_commit_ms` | ms | 父段 | p50 / p95 | 目标对齐 | `null` |
| `D_commit_ms` | ms | `commit - store_post` | p50 / p95 | 目标对齐（132.2→≤80） | `null` |

**判据**：`D_commit` p50 ≤80 ms **且** `layout_equiv` 在所有可比 case 上为 true（`layout_hash` 逐案一致；若有 `visual_diff_px`，须为 0 或由 R14 spec 给出容差）**且** `label_count` 分布与基线可比（不得靠样本变小）。任一不满足 ⇒ 收益不成立；「更快但不等价」判 `FAIL(equivalence)`。**禁止**用 N++ 1-commit 语义漂移（`r13_5b/report.md:16`）充当加速。

#### R14-D — G5 / G8 / D_DOM / A0 commit 计数

| 字段 | 单位 | 定义 | 判据 |
|---|---|---|---|
| `g5_bridge_child_seen` | bool × 3 时点 | 桥 `/api/session/status` 在 busy / +0 s / +2 s 是否含 child（间隔 600 ms > 500 ms TTL） | 三时点桥/核都在 ⇒ PASS；任一端已定义时点缺失且另一端在场 ⇒ `FAIL(fork)`；不可采 ⇒ `BLOCKED` |
| `g5_kernel_child_seen` | bool × 3 时点 | 核端点同上 | 同上 |
| `g5_ids_len` / `cache_hits` | 个数 | 集合大小 / 读合并命中 | 机制证据 |
| `g8_synth_start_count` / `finish_count` | 次 | 同一 synthesizer 离线重放的 start / finish 数 | start≥1 且 finish≥1 且 finish 词表命中 ⇒ PASS；缺 finish ⇒ `FAIL(missing_finish)`（机制级） |
| `g8_finish_word_in_vocab` | bool | `terminal.reason` 是否落入冻结 finish 词表 | 词表未冻结 ⇒ `UNDECIDABLE(vocab_unfrozen)` |
| `commit_seq_len` | 个 | 每案 commit 序列长度（`EUREKA_F02R9B_SEQ=on`） | ≥2 且第二 commit 与 `t_ui` 距离 ≤ 观测窗 ⇒ 二次 commit 成立；==1 且 `commit→paint` 仍 >50 ms ⇒ 归因 post-commit 占用；无 seq ⇒ `UNDECIDABLE` |
| `longtask_max_ms` | ms | PerformanceObserver longtask 最大值 | 无采集 ⇒ `UNDECIDABLE` |
| `a0_commit_count` | 个 | A0 static 生产构建的 commit 计数（独立源） | 与 N++ 臂分开报告，不混表 |
| `guard_face` | enum | `native` / `old` / `not_applicable` | native PASS 须以 truth terminal event 为定义；old guard 0/21 ≠ 产品红 |

### 3.3 时间墙 / 资源 / 清理（沿用，不放松）

- F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`；case ≤120 s、whole ≤300 s、step ≤30 s、stall ≤30 s；>300 s 须人类事前授权。
- MDLT 单案 ≤120 s；动作后 10 s 无预期变化 = `step_timeout`；>5 min 单轮须人类显式授权。
- 资源：avail ≥6144 MB、本进程 RSS <1 GB；`finally` 只按本实例 PID 树清理，禁止按名/端口模糊杀。
- 任何超墙 = P0 事故：停手、保留 partial 证据、如实报告，不得报产品红/绿。

### 3.4 样本门槛

- single / 七类：每类 **n≥20**（R11/R12 口径）；小规模档 9/臂（R12）。
- R14-A/B/C/D 各自：**至少 21 个有效样本**或按 R14 spec 的预注册值；A/B 配对至少 3 对。
- n 不足 ⇒ `UNDECIDABLE(insufficient_n)`，不得用点估计下结论。

---

## 4. 判定、红先证与器械自检

### 4.1 每条判据的闭合顺序（缺一不可）

1. **前置门**：实例归属 / 端口三源对账 / agent API 200 / eureka 状态 / 路由 / provider/model / 输入口 / 资源。
2. **器械自检**：观测动作确实发生（reload=timeOrigin 变；DOM=锚点命中>0；注入=核侧可检索；进程=端口 owner 一致）。
3. **逐环判据**：锚 → 事件 → 账本 → DOM → 产物，逐环机判。
4. **identity**：B_render / A_main 端点一致性在容差内；缺失 mark 为 `null`。
5. **红先证**：判据必须能红；RED（反事实断言期望 `AssertionError`）+ GREEN（正向通过）两跑均成立。

任一步不成立 ⇒ 结论只能是 `UNDECIDABLE` / `BLOCKED`，不得 `PASS`/`FAIL`。

### 4.2 红先证登记（每案必填）

- `criterion_id`、RED 命令/输出、GREEN 命令/输出、`AssertionError` 原文、复算命令。
- 测试缺陷分类 `D-T1..D-T5`（判据恒真/器械/fixture/flake/契约漂移）必须逐项登记；**测试缺陷不得写成产品红/绿**。
- R14 重点红先证：
  - R14-A：伪造 `status_cache_hit=true`（无命中）必须被断言抛错；请求数不降时必须判未达成。
  - R14-B：注入「无 idle 事件」场景，若仍报 p95≤100 且未标 `target_not_exercised` ⇒ 判据恒真（RED 必须暴露）。
  - R14-C：微调一个 label 坐标 1 px ⇒ `layout_equiv=false` 必须触发；未触发 = 同构判据无效。
  - R14-D：移除 terminal 事件 ⇒ G8 finish 必须缺失；伪造 sid ⇒ G5 必须 FAIL。
  - D_DOM：注入确定性二次 commit ⇒ `commit_seq_len==2`；单次 ⇒ `==1`。

### 4.3 窗口常量标定

- `STOP_BUSY_MIRROR_MAX_AGE_MS=1200`、桥读合并 TTL `500 ms`、confirm tick `50 ms`、`longtask >50 ms` 均为**器件/环境常量**，不是判定阈值；引用时必须写明来源 file:line。
- 新的等待窗口（如 R14-B 的 abort→idle 观察窗、R14-D 的三时点间隔）必须给出「实测底噪 × 安全系数」的算式与测量出处；无标定依据的常量不得进绿。

---

## 5. 反模式（阻断清单）

| ID | 反模式 | 为什么错 | 本报告防呆 |
|---|---|---|---|
| A1 | **把 p50 相加**（p50(A)+p50(B)=p50(A+B)） | 分位数不可加；R13.5 的 22.4 ms 即伪影（`r13_5c/report.md:82-92`） | 堆叠图取同一真实样本；share 用逐样本均值；M2/M3 明确标注 |
| A2 | **跨环境绝对 ms 比较**（不同实例/机器/负载/核） | 环境项无法分离；F701 31.5 vs 409.0 已有 8 条不可比点（`r13_5b/report.md:18`） | S1 强制列实例/offset/端口/负载；跨栈只许方向参考 |
| A3 | **只报 p50，隐藏 p95/tail** | 本链的缺陷全在尾部（frame→stream p95 198.2、post_idle 1174） | 每主图必须同时给 p50/p95/max 与 n；M1/M2/M3/M4 |
| A4 | **改掉 full-tree commit 仍称等价** | 语义漂移不是优化（N++ 1-commit vs 2-commit） | R14-C 强制 `layout_hash` + `layout_equiv`；无同构证明不计收益 |
| A5 | **无同构证明的「等效实现」** | 行为可能变而指标变好 | 同上；`layout_equiv` 逐案；可选 pixel diff |
| A6 | **样本不足/单次结论** | 方差与尾不可估 | n 门槛 + 配对 + CI；n<20 ⇒ `UNDECIDABLE` |
| A7 | **live 与合成/静态/外推混表** | A0 static 与 live 语义不同 | A0 独立面板标 `STATIC`；不得同列平均 |
| A8 | **UI 点选代替行为链** | 点选通过 ≠ agent 行为通过 | 行为类结论必须「提示词注入 → 事件 → 账本 → DOM」逐环机判 |
| A9 | **把 F40 case PASS 当器械自检 PASS** | 执行状态 ≠ 观测动作发生 | S1 + §4.1 分列；guard 面单独判 |
| A10 | **把 `A_main_kernel` 当核总耗时** | 它是 A_main 的严格子区间 | 所有图表注释固定声明 |
| A11 | **把 `UNDECIDABLE`/`BLOCKED` 写成 0 或绿** | 无证据 ≠ 通过 | 状态带/状态列；§0.2 声明；图中不画 0 |
| A12 | **用目标条件未触发的低值宣布达标** | 目标未被行使 | R14-B 强制 `target_not_exercised`；M7 逐项 |
| A13 | **跨 campaign 拼基线**（R13.5c 118.9 vs P13 183.0 混用） | 样本/实例不同 | `baseline_id` + 数据集哈希；§9-O1 |

---

## 6. R14 与 R13.5 的增量关系

> 原则：**旧图不是 R14 结果**。旧图只以 `BASELINE(R13.5c)` 身份出现在附录/对照位；R14 的结论必须来自 R14 自身数据。

### 6.1 保留（baseline，不覆盖）

| 旧资产 | 处置 | 理由 |
|---|---|---|
| 段定义 / owner map / null 纪律（`contract.md`、`metrics_schema.json`） | **保留为口径正本**，R14 只做增量扩展 | 跨轮可比的前提 |
| `fig1_brender_stack` / `fig2_brender_share`（R13.5c） | 保留为 `BASELINE(R13.5c)` 对照，不替换 | 提供 R14 的 p50/p95 与 share 基线 |
| `fig3_amain_stack` / `fig4_amain_share` | 保留为基线；新 M3 在其上加 R14-A 腿 | 旧图无 status 端点腿 |
| `fig5_brender_persample` / `fig6_amain_persample` | 保留为基线；新 S1/S2 对应 | 逐样本形状仍可对照 |
| `fig8_commit_to_paint`、`stats_exclusion/figS1–S8` | 保留为基线 | 统计方法与分布形状可复用 |

### 6.2 替换（旧图不能回答 R14 的问题）

| 旧图 | 替换为 | 原因 |
|---|---|---|
| A_main 构成图（无端点腿） | **M3 + S2**（加 `status_*` 腿与 cache/页数） | R14-A 的问题在旧图里不存在 |
| post_idle 尾图（R13.5c closure fig7） | **S3**（mirror_path / abort_confirmed / fallback 拆分） | R14-B 的新锚点是 abort confirmedAt |
| D_commit / store→commit 图 | **S4**（label 相位 + layout_hash + per-label） | R14-C 需要同构证据 |
| D_DOM 单图 | **S5**（commit_seq_len / longtask / observer→paint） | R14-D 需要触发证据 |
| G8/guard 图（closure fig9） | **S6**（观测面矩阵，G5/G8/guard 三行） | 旧图只覆盖 G8/guard |

### 6.3 新增（R14 才有的问题）

| 新图 | 新问题 |
|---|---|
| **M1** | R14 后 `D_total` 是否跨过 300 ms；分布是否仍双峰 |
| **M5** | R14 的 A/B 净效应是否真实（配对、方向、胜场） |
| **M6** | 七类场景是否仍全面覆盖；哪些类 BLOCKED/不足 |
| **M7** | A/B/C/D 四项各自「目标—实测—机制证据」是否闭环 |
| **S7** | 本轮样本/栈/顺序是否支持跨案比较 |
| **S6** | G5/G8/guard 是否从 UNDECIDABLE 变为可判定 |

### 6.4 明确不做

- 不把 R13.5c 的 p50/p95 重新包装成 R14 数字。
- 不把 `A_main_kernel` 与 A_main 互换。
- 不用 N++ 的 commit 次数变化冒充 R14-C 收益。
- 不把 R11 的七类矩阵直接当 R14 矩阵（只能作为 `BASELINE(R11)` 同页对照，且分隔列组/水印）。

---

## 7. HTML 模板建议（本文不生成 HTML）

### 7.1 文件形态

- **单文件自包含**：CSS 内联；图片 base64 内嵌（沿用 `r13_5c/analysis/make_merged_html.py:28-38` 的做法）；无外部 CDN、无外链字体；离线可读。
- 目标文件名：`test_reports/f34/r14/R14_TERMINATION_REPORT.html`；生成脚本 `r14/analysis/make_r14_report.py`。
- 页面结构：`<header>`（标题 + 日期 + verdict chips + baseline_id）→ `<nav>` 目录 → `<main>` S0..S9 → `<footer>`（未闭合声明 + 生成时间 + 数据哈希）。

### 7.2 组件与样式

| 组件 | 规格 | 备注 |
|---|---|---|
| Verdict badge | `PASS` 绿 / `FAIL` 红 / `UNDECIDABLE` 灰 / `BLOCKED` 橙 | **颜色 + 文字双编码**，不得只靠颜色 |
| Chart card | 标题 + 4 行注释（怎么看/说明什么/注意/判定）+ 图 + 可选表 | 四行模板见 §2.3 |
| KV 块 | 左标签右值；值区等宽字体 | 环境/基线/实例 |
| Callout | 三类：中性（口径）、警告（偏差）、危险（P0/缺口） | 对应 round10 的 `callout/warn/bad` 语义 |
| 数字表 | 数值右对齐、首列左对齐、`null` 显示 `—` + tooltip `null_reason` | 禁止把 `null` 显示为 0 |
| 状态带 | 图下方一行，逐 case 的 PASS/FAIL/UNDECIDABLE/BLOCKED 方块 | 让失败样本可见 |
| 证据链接 | 相对路径，指向 `r14/...`；每行带 `EV-xx` 编号 | 与 §8 索引一致 |

### 7.3 数据绑定与构建断言

生成脚本必须：

1. 只从 `summary.json` / `per_sample.json` / `verdicts.json` / `baseline.json` 读数；**禁止手写数字**。
2. 构建时断言：HTML 表格中的每个指标值都能在 `summary.json` 找到同名字段与同值（容差 0.05 ms）；失败即 `sys.exit(1)`。
3. 断言每张图在 `chart_manifest.json` 有条目，且 `n` 与 summary 一致。
4. 断言 `verdicts.json` 覆盖 §1.1 的 Q1–Q7 与 R14-A/B/C/D 全部子判据；缺项即构建失败。
5. 断言首屏存在「未证明不是失败」声明字符串。
6. 断言 HTML 不含 `p50+` 式的和（可选静态扫描 `sum` 注释）。

### 7.4 首屏模板（文本骨架，运行叶填槽）

```text
<R14 终止链报告 · 日期 · 实例/臂>
判定条：D_total <300ms = PASS|FAIL|UNDECIDABLE ｜ R14-A = … ｜ R14-B = … ｜ R14-C = … ｜ R14-D = …
基线：<baseline_id>（来源 <dataset>，n=…，数据哈希 …）
本轮不宣称：<未闭合项列表>
声明：UNDECIDABLE / BLOCKED 未证明不是失败，详见 §7 与每图状态带。
```

### 7.5 页脚固定声明

```text
本报告由 R14 运行叶生成；口径与图目录遵循 r14/report_design/R14_REPORT_SPEC.md。
GN-004 复核 ≠ 产品闭合；所有 PASS 均限于本节声明的判据与样本范围。
```

---

## 8. 给运行叶的输入清单（交付契约）

> 缺任一必填输入 ⇒ 对应图/节标 `BLOCKED(missing_input)`，**不得用占位数字**。

| # | 输入 | 格式 / 路径 | 必填字段 | 消费者 | 缺失处理 |
|---|---|---|---|---|---|
| 1 | 汇总指标 | `r14/summary.json` | 每指标 `n / p50 / p95 / min / max / mean / std / null_count / null_reasons` | 全部表/图 | 缺指标 ⇒ 对应图 `BLOCKED` |
| 2 | 逐样本 | `r14/per_sample.json` | case id、臂、栈批次、原始时间戳、全部段值、`status`、`null_reason`、`route`、`child_id` | M2/M3/M4/S1..S5 | 缺原始时间戳 ⇒ 该案 `UNDECIDABLE` |
| 3 | 判定登记 | `r14/verdicts.json` | `item_id → {verdict, reason_code, n, evidence_refs[], criterion_id}` | 首屏/M7/S6 | 缺项 ⇒ 构建失败 |
| 4 | 基线常量 | `r14/baseline.json` | `baseline_id`、来源 campaign、每指标 p50/p95/n、数据集哈希、样本 id 列表 | M5/M7 | 缺 ⇒ `BLOCKED(baseline_undefined)` |
| 5 | 器械自检 | `r14/instrument.json` | 前置门布尔、锚点命中数、reload timeOrigin、注入可检索、PID/端口 owner、`D-T1..D-T5` 登记 | S1/§4 | 缺 ⇒ 全案 `UNDECIDABLE` |
| 6 | 红先证 | `r14/redfirst.json` | 每判据 RED/GREEN 命令与输出、退出码、`AssertionError` 原文 | §4.2 | 缺 ⇒ 该判据 `UNDECIDABLE` |
| 7 | 证据索引 | `r14/evidence_index.json` | `EV-id → relative_path → proves → used_in[]` | S8/所有图 | 缺 ⇒ 图不可引用 |
| 8 | 环境清单 | `r14/environment.json` | offset/ports/owners、共享核桥、人类 Cherry、cleanup verdict | S1/S7 | 缺 ⇒ 可比性 `UNDECIDABLE` |
| 9 | 墙/资源 | `r14/time_wall.json`、`r14/resources.json` | case/slice 墙、实际耗时、RSS、avail、stall、清理结果 | S1/§7 | 超墙 ⇒ P0，报告置顶 |
| 10 | 事故与偏差 | `r14/incidents.md` | 超墙、编码事故、复用栈、顺序非随机、smoke 失败等 | S1/§7 | 缺 ⇒ 结论等级降为 CAUTION |
| 11 | 变更文档 | `.trae/documents/YYYYMMDD_模块N_...md` | 问题/方案/文件/结果 | 附录 | 缺 ⇒ 不合流（rules-6） |
| 12 | 预注册假设 | `r14/hypotheses.json` | `H*`：可证伪 claim + 观察点 + 预注册判定 + 事后 verdict | S6/§7 | 缺 ⇒ 事后补 = 流程违规 |
| 13 | 图与清单 | `r14/charts/*.png` + `chart_manifest.json` | `chart_id → question → source → n → script` | HTML | 缺 ⇒ 图位 `BLOCKED` |
| 14 | GN-004 结果 | `r14/gn004.json` | 独立复核结论、`task_id`、findings | 附录 | 缺 ⇒ 标「未复核」，**不得自批** |

**输出清单**：`R14_TERMINATION_REPORT.html`、`r14/report.md`、`r14/contract.md`（R14 冻结口径）、`r14/metrics_schema.v2.json`（含 §3.2 新增字段）、`r14/hypotheses.json`、`r14/evidence_index.json`、`r14/analysis/{make_r14_report.py, …}`、`r14/charts/*`、`r14/gaps/*`。

**运行叶必须遵守的产出顺序**：

1. 先写 `contract.md` + `hypotheses.json`（预注册）→ 2. 跑测量与器械 → 3. 生成 summary/per_sample → 4. 生成图 → 5. 写 verdicts → 6. 生成 HTML（构建断言）→ 7. 写 gaps/incidents → 8. GN-004（不自批）。

---

## 9. 残余、未判定与设计待确认项

### 9.1 本设计自身的状态

- **未运行**：本文没有 R14 样本、没有 R14 图、没有 R14 verdict。
- **未独立复核**：需父层 / GN-004 复核本规格；本文不宣称设计「已闭合」。
- **R14 spec 未冻结**：A/B/C/D 定义与目标来自 `r13_5b/report.md:52-59` 与 `topology.md:330`；若 R14 四锚给出不同定义，以原文为准并更新本文。

### 9.2 设计待确认项（建议 R14 spec 逐条裁决）

| ID | 待确认 | 本设计默认 | 影响 |
|---|---|---|---|
| O-1 | **基线数据集**：R13.5c（r13_5b n=21，A_main 118.9） vs P13（r13_5 n=21，A_main 183.0） | 默认 R13.5c（含 B_render 全拆），但要求 `baseline_id` 显式声明 | 选错会让 R14-A/C 的「改善」失真 |
| O-2 | R14 第一优先：`decision.md §9` 的 A_main tail vs `r13_5b §3` 的 A/B/C/D | 采信更晚的 A/B/C/D；A_main tail 作为观察项 | 影响 M7 项数与首屏排序 |
| O-3 | 七类矩阵是否在 R14 重跑 | 未授权时不跑，只显示 `BASELINE(R11)` + `NOT_RUN` | 缺失会削弱跨场景外推 |
| O-4 | R14-B 尾条件是否必须结构性复现 | 必须；否则 `target_not_exercised` | 防止「目标未被行使却宣布达标」 |
| O-5 | R14-C 同构容差 | `layout_hash` 逐案完全一致；pixel diff 仅辅助 | 容差过宽会把语义漂移当收益 |
| O-6 | R14-A 目标带 10–15 ms 是否按 p50 单侧/双侧 | 默认 p50 落入带内 + 机制证据 | 判定口径 |
| O-7 | R14-D 的 finish 词表 | 未冻结前 `UNDECIDABLE(vocab_unfrozen)` | G8 判定 |
| O-8 | 是否允许复用 R13.5b raw 作为 R14 基线样本 | 允许「基线对照」，**不得**计入 R14 n | 防止样本重复计数 |

### 9.3 必须随结论一起读的已知边界（R14 报告 §7 应原样承接）

1. R13.5c 的 B_render 端点一致性是 **definitional**，不是语义独立的正确性证明（`contract.md:56-59`）。
2. `A_main_kernel` / `pre_dispatch` 在 R13.5c 是上游派生、回读未重算（`contract.md:62-63`）；若 R14 改变插桩，必须重新推导并声明。
3. `A_main_kernel` 是严格子区间，不是核总耗时；`A_main - A_main_kernel` 不是帧路径（`r13_5b/contract.md:28`）。
4. guard 面在 prokaryon 上旧定义不适用；native guard 21/21 PASS 不等于 D_proj 可判（`r13_5c/report.md:192-196`）。
5. F40 case PASS 是执行状态，不是器械自检 PASS（`r13_5c/report.md:49`、`r13_5c/gaps/g5_g8_guard.md:15-16`）。
6. 历史片墙 377/387/390/446 s 超 300 s 属过程违规，不是产品红/绿（`r13_5b/report.md:44`；`incidents/R13_5B_INCIDENTS.md`）。
7. 顺序未随机化、path 仅 iso、跨 4 个栈生命周期（`r13_5c/report.md:126`）：R14 若沿用，必须登记为方法学残余。
8. 七类矩阵的 tier 语义部分由探针行为区分（`probe_round11.py:925-992`：tool-in-flight 查在飞工具、chain 重复 abort、reload 重载），部分由 prompt 区分（parent/deep/long-tail/multi-session）；**报告必须引用原文，不得把「七个标签」当成「七种已证明独立负载」**。

### 9.4 证据（本设计读取过的原文）

| 文件 | 用途 |
|---|---|
| `r13_5c/contract.md` | 段定义、恒等式、ownership、acceptance、残余 |
| `r13_5c/metrics_schema.json` | 字段、null_reason、undecidable 清单 |
| `r13_5c/report.md` | R13.5c 全部基线数字、§7 方法、§9 残余、§12 closure、§13 统计 |
| `r13_5c/hypotheses.json` | Hc1–Hc15 判定范式 |
| `r13_5c/analysis/summary_r135c.json` | p50/p95/min/max/n 基线 |
| `r13_5c/analysis/segments_direct.json` | 逐样本字段结构 |
| `r13_5c/closure/README.md` | 缺口状态与证据 |
| `r13_5c/gaps/{ddom_second_commit,g5_g8_guard,o2_replay}.md` | 未判定项的补观测设计 |
| `r13_5c/stats_exclusion/README.md` | 统计口径与诚实注记 |
| `r13_5b/contract.md` / `report.md` | 度量定义、干净跑基线、R14-A/B/C/D 原文 |
| `r13_5/decision.md` §9 | R14 优先级的旧版表述（O-2 冲突来源） |
| `f02_report/F02_TERMINATION_REPORT_ROUND10.html` | 章节骨架、图注释四问、四值样式 |
| `f02_report/F02_TERMINATION_REPORT_ROUND11.html` | 七类矩阵列/口径 |
| `r11/R11_SUMMARY.json` | 七类 n/p50/p95 基线 |
| `r13/F02_TERMINATION_REPORT_ROUND13.html`、`r13/R13_SUMMARY.json` | R13 双峰/慢簇背景 |
| `r13_5c/R13_5_R13_5a_R13_5b_R13_5c_MERGED.html` | 合并报告结构（自包含图） |
| `r11/harness/probe_round11.py:925-992` | tier 行为差异的证据 |
| `.trae/specs/f34-subagent-hang-guard/topology.md:330` | R14 接续行（A/B/C/D） |

---

## 10. 返回给父层的自述（非闭合）

- **交付**：`test_reports/f34/r14/report_design/R14_REPORT_SPEC.md`（本文件）。
- **未做**：未运行任何 live / dev；未生成 HTML；未写 `public/`、`current-note.md`、产品代码；未伪造 R14 数据。
- **状态**：`未闭合（设计交付）`；待 R14 spec / 父层 / GN-004 复核。
- **最小复核请求**：① O-1/O-2/O-3 裁决；② R14-A/B/C/D 判据是否采纳；③ R14-C 同构容差；④ R14-B 尾条件结构性复现要求。
