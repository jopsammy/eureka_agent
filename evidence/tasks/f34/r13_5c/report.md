# R13.5c · B_render 彻底拆分 + A_main 全段复核 + 合并报告

> 2026-11-14 · 全新独立中层（R13.5c group lead；不复用 R13.5/R13.5a/R13.5b 旧中层）。
> 纪律：`popper-sword` → `popper-sword-coding` → `G0-zero-mask-meta-discipline-ritual`（lelouch）。
> **判定：`DIRECT_DECOMPOSITION`（B_render/A_main 全段直接时间戳；逐样本端点一致性（definitional/telescoping）闭合）；整体 `NOT CLOSED`（D_DOM 二次 commit / G5 桥端点 / O2 delta = UNDECIDABLE）；GN-004 = **PASS**（独立复核，`ses_e29ae0350ffe0MdbjIzCHgzRw5`；此处 PASS 指 §1–§11 分析轮，closure 复核见 §12.7；非产品闭合，不自批）。**
> **R13.5c closure（§12，无新 live）**：G8 truth-only synth replay = `FAIL(truth_only_missing_finish)`（机制已钉死）；guard native face = **21/21 PASS**；post_idle case20 = SSE `kernel_eof` 重连（579.5/185/2 ms）；commit→paint = observer 53.6 (17.4%) + paint 254.9 (82.6%)；D_DOM/O2/G5 仍 UNDECIDABLE（可执行缺口）。
> **不进入 R14；不改 N++ 默认；不写 `public/`。**

## 0. 一页结论

| 问 | 答 |
|---|---|
| B_render 还能拆吗？ | **已拆干净**。frame→stream / stream→store_pre / store_pre→post / store_post→render_start / render_start→end / render_end→commit / commit→DOM 全部为直接时间戳差；逐样本端点一致性 **n=21，max abs err 0.0 ms**（definitional/telescoping）；语义由 **mark 单调性 21/21 + 全段非负 + 逐 mark provenance** 支撑。 |
| 22.4ms 是什么？ | **p50 加法伪影**，不是段。`B_render p50 190.6 − D_commit p50 132.2 − D_DOM p50 36.0 = 22.4`（三个 p50 来自不同样本）；直接 p50(frame→stream)+p50(stream→store_pre)=**3.7 ms**；逐样本未归属 = **0.0 ms**。 |
| B_render 的 p95 尾在哪？ | **split 两段**：`frame→stream p95 198.2 / max 237.6`（transport + renderer 事件循环；主进程仅 emit 一次，已核）；`render_end→commit p95 230.3 / max 324.4`（label layout 主导，label_end→label_layout p50 100.8）。 |
| A_main 全段？ | decide→kind 11.5 / preflight 36.0（kind4/gov3/truth31/busy30）/ pre_dispatch 4.2 / A_main_kernel 29.1 / post_idle 39.0；A_main p50 118.9；端点一致性 **n=21，max err 1.04 ms（raw）/ 1.0（rounded）** |
| A_main 尾在哪？ | companion：#4 A_main 221.4 = A_main_kernel 99.4 + post_idle 62；#2 preflight 85（gov 59 / truth 78）；#14/#21 post_idle 91/78。非核。 |
| D_DOM 二次 commit？ | **UNDECIDABLE**。commit 序号 `seq=null`（`EUREKA_F02R9B_SEQ` 未开）、chrome trace **未采集**（无 instrumentation）、long task **未采集**、无 post-commit observer；D_DOM 本批 max 95.2（无 R13 慢簇）。 |
| O2？ | **未重放**；O3 保留。O2 的树枚举（`EurekaAgentService.ts:6595`）在 abort（`:6621`）之前，落在 `decide_to_kind` 内；对 A_main 的 delta **UNDECIDABLE**。 |
| G5 / G8 / guard？ | G5 桥端点零观测 = UNDECIDABLE；G5 作为 A_main 成因 = FAIL；G8 truth start+finish PASS / synth replay UNDECIDABLE；guard = 结构性不适用（prokaryon 无 terminal_record 表），F40 PASS ≠ 器械自检。 |
| 未解释 ms | **时间戳级 0**（B_render 0.0 / A_main 1.04 为整毫秒取整）。因果级 UNDECIDABLE 见 §6。 |

## 1. B_render 全段直接插桩（n=21）

时间基准：renderer `performance.timeOrigin + performance.now()`；主进程 `Date.now()`；逐样本 clock skew 范围 **[−1.4, +0.8] ms、median 0.1**（−0.4 仅为 sample #1 的值）。
主进程 emit 源：`EurekaAgentService.ts:5583 F20 terminal frame emitted {atMs}`；renderer 接收源：`AgentSessionMessages.tsx:390 f02Mark('stream')`。

| 段 | p50 | p95 | min | max | 归属 | 语义 |
|---|---:|---:|---:|---:|---|---|
| frame→stream | 2.9 | 198.2 | 1.2 | 237.6 | 配套+渲染 | 主进程 emit → renderer chunk handler（IPC/SSE transport + renderer 事件循环） |
| stream→store_pre | 0.8 | 1.0 | 0.5 | 1.0 | 渲染 | stream handler → facts store 写起点 |
| store_pre→store_post | 0.0 | 0.0 | 0.0 | 0.1 | 渲染 | `useClusterTerminalFacts` setFacts 体 |
| store_post→render_start | 9.0 | 17.1 | 1.9 | 18.0 | 渲染 | React 调度等待（render_wait） |
| render_start→render_end | 0.5 | 0.8 | 0.3 | 0.8 | 渲染 | render 体 |
| render_end→commit | 121.1 | 230.3 | 97.8 | 324.4 | 渲染 | subtree render + label layout + React commit/layout |
| ├ render_end→label_end | 13.3 | 116.3 | 9.4 | 143.6 | 渲染 | subtree render（canvas/Cube/label mount） |
| ├ label_end→label_layout | 100.8 | 150.1 | 79.3 | 170.9 | 渲染 | label layout solve（**主导**） |
| ├ label_layout→iso | 4.9 | 31.3 | 3.5 | 32.6 | 渲染 | iso/canvas layout |
| └ iso→commit | 0.0 | 0.1 | 0.0 | 0.1 | 渲染 | layout effects → commit |
| commit→DOM (t_ui) | 36.0 | 69.3 | 27.2 | 95.2 | 渲染+测量 | commit → probe MutationObserver flip（D_DOM） |
| commit→paint | 52.8 | 289.1 | 35.2 | 308.5 | 渲染 | commit → 下一帧 rAF paint |
| **D_commit** | 132.2 | 233.6 | 100.0 | 327.4 | 渲染 | store_post → commit（聚合） |
| **B_render** | 190.6 | 467.7 | 139.0 | 619.6 | 渲染+配套 | frame_emit → t_ui |

**端点一致性**：`frame→stream + stream→store_pre + store_pre→post + store_to_commit + commit→DOM = B_render`，
逐样本 **max abs err 0.0 ms**（n=21）。⚠ 这是 **definitional/telescoping** 检查（首尾相消恒等于 0），证明「无缺 mark、端点对齐」，**不是**分解语义正确的独立证明；语义正确性另由 **mark 单调性 21/21 + 全段非负 + 逐 mark provenance（file:line）** 支撑。红先证：+40 ms 漂移必抛 `AssertionError`；非单调 mark / 负段必抛；缺失 mark 必为 `null`（`analysis/redfirst.json` 8/8）。

**B_render 尾部分解（top 5）**

| case | B_render | frame→stream | sched wait | render→commit | label layout | commit→DOM | commit→paint |
|---|---:|---:|---:|---:|---:|---:|---:|
| #11 | 619.6 | **237.6** | 2.7 | **324.4** | 149.5 | 53.6 | 308.5 |
| #6 | 467.7 | **198.2** | 2.8 | **230.3** | 81.4 | 35.0 | 243.6 |
| #7 | 292.2 | **154.8** | 1.9 | 97.8 | 79.3 | 36.9 | 266.0 |
| #9 | 263.2 | 9.0 | 17.1 | 196.8 | 170.9 | 38.6 | 53.2 |
| #18 | 253.2 | 1.6 | 9.5 | 145.7 | 123.6 | 95.2 | 107.7 |

> #6/#7/#11 的 `frame→stream` 尾部是**真实 transport/renderer 分发延迟**：每个 child 的 `F20 terminal frame emitted` 只有 **1 条**（已复核 dev log），排除重复帧/错配。这是 R13.5c 新暴露的隐藏段。

## 2. A_main 全段复核（n=21）

| 段 | p50 | p95 | min | max | 归属 | 语义 |
|---|---:|---:|---:|---:|---|---|
| decide→kind_start | 11.5 | 21.9 | 9.4 | 23.2 | 测量+配套 | confirm → main 进入 + resolve + 前置（含 subtree 枚举/activity 快照） |
| preflight | 36.0 | 64.0 | 8.0 | 85.0 | 配套 | 治理 preflight 总段（kind_start→pf_done） |
| ├ kind | 4.0 | 5.0 | 2.0 | 5.0 | 配套 | `readChildOriginKind`（本地 DB 读，2 次） |
| ├ gov | 3.0 | 5.0 | 2.0 | 59.0 | 配套 | 桥治理腿 |
| ├ truth | 31.0 | 59.0 | 3.0 | 78.0 | 配套 | prokaryon 全量 `/session/status` |
| └ busy（⊆ truth） | 30.0 | 58.0 | 2.0 | 75.0 | 配套 | busy settle ∩ status |
| pre_dispatch | 4.2 | 6.2 | 2.9 | 8.3 | 配套 | abort 发送 |
| A_main_kernel | 29.1 | 47.7 | 13.2 | 99.4 | 核+配套 | 桥 interrupt request → idle 确认（**A_main 的严格子区间，非核总耗时**） |
| post_idle（first_poll→frame） | 39.0 | 78.0 | 0.0 | 91.0 | 配套 | SSI idle 延迟 + 50 ms confirm tick |
| **A_main** | 118.9 | 196.1 | 65.0 | 221.4 | 主进程端到端 | decide → frame emit |

**端点一致性**：`decide→kind + preflight + pre_dispatch + A_main_kernel + post_idle = A_main`，逐样本 **n=21，max abs err 1.04 ms**（原始未取整；落盘 per-sample sum 取整到 0.1 后为 1.0）。
来源说明：`A_main_kernel` / `pre_dispatch_est` 为 R13.5b 上游派生值（`per_sample_r135b.json`），R13.5c **回读**但未重新推导；`decide_to_kind` / `post_idle` 可由原始时间戳复算。
注意：`busy ⊆ truth`；preflight 不是 kind+gov+truth+busy 的简单和（sub-span 重叠），表中各腿独立统计。

**A_main 尾（top 5）**：#4 221.4（A_main_kernel 99.4 + post_idle 62）→ 桥 idle 确认；#2 196.1（preflight 85：gov 59 / truth 78）→ 治理/truth；#14 184.1 / #21 183.8（post_idle 91/78）；#5 166.3（A_main_kernel 46 + post_idle 53）。
⇒ 尾部由 **companion**（preflight truth/gov、post_idle、桥 idle）构成，**不是核**。

## 3. 22.4ms「未拆段」的更正

| 说法 | 实测 |
|---|---|
| `B_render 190.6 − D_commit 132.2 − D_DOM 36.0 = 22.4`（旧表述） | 这是三个**不同样本**的 p50 相减 ⇒ 百分位加法伪影 |
| 直接 p50(frame→stream) + p50(stream→store_pre) | **3.7 ms**（仍是 p50 相加，仅作方向参考） |
| 未拆段 `frame_emit→store_post` 的**逐样本**统计 | **p50 3.8 / mean 33.1 / p95 199.1 / max 238.6**（尾驱动；这才是正确口径） |
| 逐样本端点一致性残差 | **0.0 ms（n=21；definitional，非语义独立证明）** |
| 真实尾部 | frame→stream p95 **198.2**（transport）+ render_end→commit p95 **230.3**（label layout） |

⇒ 「22.4 ms 未直接插桩」**不再成立**；R13.5c 已用直接时间戳替代，且证明它不是真实段。

## 4. D_DOM 二次 commit（精确触发）

- 直接测得：D_DOM（commit→t_ui）p50 36.0 / p95 69.3 / max 95.2；commit→paint p50 52.8 / p95 289.1 / max 308.5。
- R13.5b **无** R13 的 D_DOM 慢簇（R13 ON 9/21 >200 ms）。
- 「二次 commit 精确触发」= **UNDECIDABLE**：`seq=null`（`EUREKA_F02R9B_SEQ` 未开；真采到 null）、chrome trace **未采集**（无 instrumentation）、long task **未采集**、无 post-commit observer。
- 详见 `gaps/ddom_second_commit.md`（含最小补观测与红先证设计）。**不写 0 / 绿。**

## 5. O2 / O3

- **O3 = 保留**：`kernelConfirmedCancelled`（`EurekaAgentService.ts:6638 / 7520 / 7592`）。
- **O2 = NOT_REPLAYED**：`kernelTreeDescendants`（`:6595`）串行 await 早于 `stopGovernanceChild`（`:6621`）；产品路径 `node→subtree`（`useClusterTreeActions.ts:424`）使单 tier 也走该块。
- **对 A_main 绝对值影响**：O2 的树枚举落在 `decide_to_kind`（p50 11.5 / p95 21.9）内；重放会把枚举与 abort 并发 ⇒ `decide_to_kind` 应下降、A_main 同向下降。**但枚举耗时未单独插桩 ⇒ delta = UNDECIDABLE**。R13.5b 的 `A_main 118.9` 是 **pre-O2 口径**，不得与 post-O2 混算。
- 详见 `gaps/o2_replay.md`（含重放计划与红先证）。

## 6. G5 / G8 / guard 与因果 UNDECIDABLE

| 项 | 判定 | 说明 |
|---|---|---|
| guard（probe judge） | `UNDECIDABLE(face_not_applicable_on_prokaryon)` | guard=`t_record`；prokaryon truth DB 无 terminal_record 表；合法自检面 kernel/ui/clock/identity = 4/4 true；**native guard（truth terminal event）21/21 PASS（§12.4）**；**F40 执行 PASS ≠ 器械自检 PASS** |
| G5 桥 `/api/session/status` | `UNDECIDABLE(零观测)` | 只观测了核端点；桥端点带 500 ms 读合并 TTL |
| G5 核端点 | `UNDECIDABLE(矛盾观测)` | P10 smoke n=1 false / R13.5b n=21 busy_pre true |
| G5 作为 A_main 不可测成因 | **FAIL** | A_main 21/21 可观测 |
| G8 truth start+finish | **PASS** | child created + terminal present |
| G8 synth replay | **CLOSED(mechanism) / FAIL(truth_only_missing_finish)** | §12.3：truth-only start 1 / finish 0；+idle finish 1；触发=idle |
| D_DOM 二次 commit | `UNDECIDABLE` | 见 §4 |
| post_idle 766.5 ms case | **CLOSED(mechanism)** | §12.2：SSE `kernel_eof` 重连 579.5 + 185 + 2 ms；1200 fallback 未触发 |

详见 `gaps/g5_g8_guard.md`。

## 7. 方法、顺序、实例与可对照性

- **本轮为既有直接插桩 raw 的再分析**（`r13_5b/out/*/timeline.json` + `per_sample_r135b.json`），**未运行新的 live case**；因此无新墙值。直接证据强度：每段 = 两个直接时间戳之差；B_render 端点一致性为 **definitional/telescoping**（非语义独立证明），语义由 mark 单调性 21/21 + 全段非负 + 逐 mark provenance 支撑；A_main 的 `A_main_kernel`/`pre_dispatch_est` 为上游派生、本轮回读未重算。
- **顺序/实例**：R13.5b 21 样本顺序 1→21，跨 **4 个独立 dev 栈**（5+5+5+6），**无同实例切臂**；path 全部 `iso`（21/21，无 fallback-large / empty / archive）。**顺序未随机化** → 登记为本轮方法学残余。
- **旧/新核对照**：B-old（R13.5 P6 独立栈）A_main 131.9 / B_render 260.2；B-new（prokaryon）A_main 118.9 / B_render 190.6 —— 跨栈仅方向参考，不作配对结论。
- **F701 不可比点保留**：F701 fixed(prokaryon) 31.5 vs baseline(opencode) 409.0 是另一套事件语义/负载/n 与中断窗，**不得与 F34 A_main 相减/混算**（`r13_5b/analysis/f701_matrix.md` 8 条不可比点保留）。

## 8. 事故记录

`test_reports/f34/incidents/R13_5B_INCIDENTS.md` —— 片墙 377/387/390/446 s（>300 s）、`EurekaAgentService.ts` 编码 mojibake、O2 未重放、smoke `script_not_found`、guard 口径、`public/schema/anchor/*` 已授权改动；逐项根因 + 防线。**R13.5c 未新增超墙**（本轮 0 live case）。

## 9. 残余（不隐藏）

1. 本轮无新 live 采样；顺序未随机化、path 仅 iso → 方法学残余。
2. O2 未重放；A_main 口径 = pre-O2；O2 delta UNDECIDABLE。
3. D_DOM 二次 commit / G5 桥端点 / O2 delta = UNDECIDABLE；G8 synth replay = FAIL(truth_only_missing_finish)（§12.3）；guard native face = 21/21 PASS（§12.4）；post_idle / commit→paint 已闭合（§12.2/§12.5）。
4. `post_idle` 使用 `first_poll_to_frame`（n=21）；`post_idle_est2` 有 2 个 null。
5. `commit→paint` 尾部可达 308.5 ms（post-commit 主线程占用），未纳入 D_DOM 语义。
6. GN-004 尚未复核（见 §11）。

## 10. 文件

- `analysis/recompute_direct.py`、`analysis/segments_direct.{json,csv}`、`analysis/amain_direct.json`
- `analysis/summary_r135c.json`、`analysis/redfirst.json`、`metrics_schema.json`、`hypotheses.json`
- `analysis/charts/fig1..fig6_*.png`（Python/matplotlib；stacked 用实际 median/p95/max 样本，share 用逐样本均值）
- `gaps/ddom_second_commit.md`、`gaps/o2_replay.md`、`gaps/g5_g8_guard.md`
- `R13_5_R13_5a_R13_5b_R13_5c_MERGED.html`（合并报告，自包含图）
- `../incidents/R13_5B_INCIDENTS.md`

## 11. GN-004

R13.5c 产出已提交 GN-004 独立复核（不自批）。最终 `verdict = PASS`（`task_id = ses_e29ae0350ffe0MdbjIzCHgzRw5`；两轮审查：首轮 CAUTION-PASS → F1–F7 修正 → 终审 PASS，HARD/SOFT/INFO = 0）。
**注意**：GN-004 PASS 仅表示「直接插桩再分析」范围内审查通过，**不等于产品闭合**；整体仍 `NOT CLOSED`（O2 未重放、多项合法 UNDECIDABLE 边界）。

## 12. R13.5c closure（缺口补齐；无新 live）

> 目标：只补残余缺口，不重跑已闭合段。所有数值为持久化 raw 的直接再读或**同一 synthesizer** 的离线重放。
> 本轮 **0 live case**；墙值/资源见 `closure/README.md`。证据：`closure/*.json`、`closure/*.md`、`closure/charts/*.png`。

### 12.1 缺口状态

| # | 缺口 | 状态 | 关键证据 |
|---|---|---|---|
| 1 | D_DOM 二次 commit | **UNDECIDABLE** | `seq=null`（`EUREKA_F02R9B_SEQ` 未开）、无 trace/longtask/observer；插桩已就绪（`f02Probe.ts:55` / `ClusterTreeTrigger.tsx:1608`） |
| 2 | O2 重放 | **NOT_REPLAYED / UNDECIDABLE** | `kernelTreeDescendants:6595` 串行早于 `stopGovernanceChild:6621`；O3 保留（`:6638/7520/7592`） |
| 3 | G5 桥端点 | **UNDECIDABLE(零观测)** | 桥日志只有 200、无 body；核端点矛盾；500 ms 读合并 |
| 4 | G8 truth→synth replay | **CLOSED(mechanism-level): FAIL(truth_only_missing_finish)** | truth-only 5 事件 → start 1 / finish 0；+idle → finish 1 |
| 5 | guard face | **CLOSED(definition): 21/21 PASS** | old guard 0/21；native guard（truth terminal event）21/21 |
| 6 | post_idle case20 | **CLOSED(mechanism-level)** | 766.5 = 579.5 + 185 + 2 ms；SSE `kernel_eof` 重连 |
| 7 | commit→paint | **CLOSED(segment-level)** | 308.5 = observer 53.6 (17.4%) + paint 254.9 (82.6%) |

### 12.2 post_idle 4 尾案例

| case | post_idle | 分类 |
|---|---:|---|
| #7 | 1235.8 | 1200 ms fallback（+35.8） |
| #13 | 1176.8 | 1200 ms fallback（−23.2） |
| #18 | 1173.0 | 1200 ms fallback（−27.0） |
| #20 | **766.5** | **SSE `kernel_eof` 重连**：579.5（75.6%）+ 185（24.1%）+ 2（0.3%） |

case20 直接证据：桥日志 `15:37:47,514 SSE 断流（kernel_eof），1.00 后重连`；`GET /event` 实际 `15:37:48,547`；child idle `evt` `48.732`；probe `ageMs` 最大 793 < 1200 → **fallback 未触发**。

### 12.3 G8（同一 synthesizer，离线）

truth child `ses_viufi6m3udju5iem3gsd2fbf`（5 事件）→ `subagent-start=1`、`subagent-finish=0` ⇒ **FAIL(truth_only_missing_finish)**。
加 `session.status idle`（live-SSE 等价）→ finish=1（`status=completed`）；去掉 terminal + idle 仍 finish ⇒ 触发源是 **idle**，不是 terminal。
**第二发现**：truth `terminal.reason=interrupted`，但 finish `status=completed` ⇒ 终止语义未消费 `reason`（UNDECIDABLE/FAIL）。
最小修复：truth 持久化 idle，或 synthesizer 增 `session.terminal` fallback + 冻结 finish 词表。

### 12.4 guard

old guard（`t_record`）**0/21**（prokaryon 无 terminal_record 表）→ `UNDECIDABLE(face_not_applicable_on_prokaryon)`；
native guard（`t_kernel` + `kernel_src.source=truth.event.session.terminal`）**21/21 PASS**；`reason` 唯一值 `interrupted`。
`D_proj` 仍需 terminal_record 投影 → 保持 `UNDECIDABLE`。**F40 执行 PASS ≠ 器械自检 PASS**。

### 12.5 D_DOM / O2 / G5（可执行缺口）

- **D_DOM**：`f02Seq('commit')` 已接线（`ClusterTreeTrigger.tsx:1608`），只需 `EUREKA_F02R9B_SEQ=on` + 1 片（≤3 case）即可逐样本判 `len(commit_seq)`；另需 longtask/trace/post-commit mark 解释 254.9 ms。
- **O2**：重放计划（abort 先发 + 树枚举并发 + abortK 空守卫；typecheck/43 单测/红先证/A-B）见 `closure/o2_replay.md`；A_main 口径 = pre-O2。
- **G5**：三点采样（busy / +0s / +2s，间隔 600 ms）+ 桥/核双端点 + readCoalesceCacheHits；红先证伪造 sid 见 `closure/g5_bridge_kernel.md`。

### 12.6 未解释 ms

- 时间戳级：**0**（B_render 端点 0.0；A_main ≤1.04）。
- 因果级 UNDECIDABLE：D_DOM 二次 commit / commit→paint 254.9 ms 主线程占用 / G5 桥端点 / O2 delta / post_idle 3/4 无 idle 事件的原因。

### 12.7 GN-004 closure 复核

- 首轮 closure 复核 = **CAUTION-PASS**（S1：§6 未同步 §12；S2：`guard_face.py` 的红先证为常量恒真）。
- 修正：S1 —— §6/§9/HTML 三处同步指向 §12；S2 —— `guard_face.py` 改为真实数据变异（移除 `t_kernel` / 改 `source` → native 21→20，落 `red_first`）；I1/I3/I5/I6/I7 已修。
- 终审 = **PASS**（同一 `task_id = ses_e29ae0350ffe0MdbjIzCHgzRw5`；HARD=0 / SOFT=0；仅剩 INFO：§12.7 本段待填、P13 同源披露、native guard 重定义 scope）。
- **注意**：GN-004 PASS 仅限「直接插桩 + closure 缺口补全」范围，**不等于产品闭合**；整体仍 `NOT CLOSED`。closure 无新 live，历史片墙仍以 incidents 为准。

## 13. Statistical sensitivity: excluding #6/#11

> 纯本地再分析（无 live / 不改 raw / 不改 public / 不改原图）。本节为**追加附录**，§0–§12 与旧图逐字节保留。SET-A = 全量 21（原样）；SET-B = 剔除 #6/#11 后 19（数据原样，不插值）。统计量只作证据，**不作因果断言**。

### 13.1 #6 / #11 标识（逐字）

| tag | case | sample | child_kernel | 明细行 | 分段行 |
|---|---|---|---|---|---|
| #6 | `p10_b_new_r135b_6` | `p10_b_new_r135b_6:0` | `ses_z6wemcpbqcyxptiawjt5xlet` | per_sample L19 | segments_direct L19 |
| #11 | `p10_b_new_r135b_11` | `p10_b_new_r135b_11:0` | `ses_ywh2jfgn7hlp5cxx6r2ppmgs` | per_sample L4 | segments_direct L3 |

### 13.2 关键指标 SET-A vs SET-B（n / mean / p50 / p95）

| metric | A.n | A.mean | A.p50 | A.p95 | B.n | B.mean | B.p50 | B.p95 | Δp50 | Δmean | Δp95 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| A_main | 21 | 127.9 | 118.9 | 196.1 | 19 | 134.2 | 122.3 | 198.6 | +3.4 | +6.3 | +2.5 |
| B_render | 21 | 227.6 | 190.6 | 467.7 | 19 | 194.3 | 178.3 | 266.1 | -12.3 | -33.3 | -201.6 |
| D_total | 21 | 355.5 | 352.1 | 532.7 | 19 | 328.5 | 344.3 | 385.6 | -7.8 | -27.0 | -147.1 |
| D_commit | 21 | 152.2 | 132.2 | 233.6 | 19 | 138.7 | 130.2 | 207.9 | -2.0 | -13.5 | -25.7 |
| D_DOM | 21 | 42.3 | 36.0 | 69.3 | 19 | 42.1 | 36.0 | 71.9 | +0.0 | -0.2 | +2.6 |
| commit_to_paint | 21 | 98.2 | 52.8 | 289.1 | 19 | 79.5 | 51.6 | 268.3 | -1.2 | -18.7 | -20.8 |
| frame_to_stream | 21 | 32.3 | 2.9 | 198.2 | 19 | 12.8 | 2.7 | 47.2 | -0.2 | -19.5 | -150.9 |
| render_end_to_commit | 21 | 142.5 | 121.1 | 230.3 | 19 | 128.3 | 120.9 | 189.2 | -0.2 | -14.2 | -41.1 |
| label_end_to_label_layout | 21 | 110.0 | 100.8 | 150.1 | 19 | 109.4 | 100.8 | 152.2 | +0.0 | -0.6 | +2.1 |
| post_idle | 21 | 40.5 | 39.0 | 78.0 | 19 | 44.7 | 47.0 | 79.3 | +8.0 | +4.3 | +1.3 |

> 方法校验：SET-A 重算 p50/p95 与 `summary_r135c.json` 一致 25/26 项。

全部分段（含 B_render 子段与 A_main 子段）的 n/mean/p50/p95/min/max/std/CV 见 `stats_exclusion/stats_setA.csv` 与 `stats_exclusion/stats_setB.csv`。

### 13.3 正态性检验（SET-A / SET-B）

| set | metric | n | SW p | K2 p | AD A2 | AD p | JB p |
|---|--:|--:|--:|--:|--:|--:|--:|
| SET-A | A_main | 21 | 0.2840 | 0.4230 | 0.451 | 0.2486 | 0.4788 |
| SET-A | B_render | 21 | 0.0000 | 0.0000 | 2.485 | 0.0000 | 0.0000 |
| SET-A | D_total | 21 | 0.0003 | 0.0000 | 1.417 | 0.0008 | 0.0000 |
| SET-A | D_commit | 21 | 0.0001 | 0.0000 | 1.949 | 0.0000 | 0.0000 |
| SET-A | D_DOM | 21 | 0.0001 | 0.0001 | 1.929 | 0.0000 | 0.0000 |
| SET-A | commit_to_paint | 21 | 0.0000 | 0.0097 | 3.174 | 0.0000 | 0.0220 |
| SET-A | frame_to_stream | 21 | 0.0000 | 0.0000 | 5.094 | 0.0000 | 0.0000 |
| SET-A | render_end_to_commit | 21 | 0.0000 | 0.0000 | 2.101 | 0.0000 | 0.0000 |
| SET-A | label_end_to_label_layout | 21 | 0.0375 | 0.0595 | 0.762 | 0.0398 | 0.1520 |
| SET-A | preflight | 21 | 0.3274 | 0.6367 | 0.332 | 0.4841 | 0.6445 |
| SET-A | A_main_kernel | 21 | 0.0002 | 0.0000 | 1.302 | 0.0016 | 0.0000 |
| SET-A | post_idle | 21 | 0.5104 | 0.6165 | 0.275 | 0.6237 | 0.6866 |
| SET-B | A_main | 19 | 0.1514 | 0.3712 | 0.551 | 0.1341 | 0.4451 |
| SET-B | B_render | 19 | 0.0753 | 0.2309 | 0.673 | 0.0664 | 0.3268 |
| SET-B | D_total | 19 | 0.0550 | 0.1004 | 0.669 | 0.0676 | 0.4047 |
| SET-B | D_commit | 19 | 0.0043 | 0.0036 | 1.126 | 0.0045 | 0.0145 |
| SET-B | D_DOM | 19 | 0.0001 | 0.0001 | 1.985 | 0.0000 | 0.0001 |
| SET-B | commit_to_paint | 19 | 0.0000 | 0.0000 | 3.265 | 0.0000 | 0.0000 |
| SET-B | frame_to_stream | 19 | 0.0000 | 0.0000 | 5.204 | 0.0000 | 0.0000 |
| SET-B | render_end_to_commit | 19 | 0.0052 | 0.0056 | 1.021 | 0.0084 | 0.0229 |
| SET-B | label_end_to_label_layout | 19 | 0.0242 | 0.0094 | 0.805 | 0.0303 | 0.0392 |
| SET-B | preflight | 19 | 0.6456 | 0.8305 | 0.225 | 0.7911 | 0.7885 |
| SET-B | A_main_kernel | 19 | 0.0002 | 0.0000 | 1.317 | 0.0015 | 0.0000 |
| SET-B | post_idle | 19 | 0.9548 | 0.9088 | 0.182 | 0.8988 | 0.8202 |

p 是「正态零假设下观测到该统计量或更极端」的概率，**不是正常概率**；Holm 校正 p 见 `stats_exclusion/normality_tests.csv`。Q-Q 图见 `stats_exclusion/charts/figS6_qq_setA.png` / `figS7_qq_setB.png`。

### 13.4 异常值检验：#6 / #11（相对 SET-A 21）

| cand | metric | value | Grubbs G | Gcrit | p | p_holm | @.05 | Dixon r22 | mod z | IQR |
|---|---|--:|--:|--:|--:|--:|---|---|--:|---|
| #6 | A_main | 65.0 | 1.434 | 2.734 | n/a(非极值) | - | 不拒绝 | Q=0.131 p=0.7766 | -1.16 | 内 |
| #11 | A_main | 71.6 | 1.284 | 2.734 | n/a(非极值) | - | 不拒绝 | n/a（非极值） | -1.02 | 内 |
| #6 | B_render | 467.7 | 2.081 | 2.734 | n/a(非极值) | - | 不拒绝 | n/a（非极值） | 6.44 | 外 |
| #11 | B_render | 619.6 | 3.398 | 2.734 | 0.0007 | 0.0041 | 拒绝 | Q=0.697 p=0.0000 | 9.98 | 外 |
| #6 | D_total | 532.7 | 1.768 | 2.734 | n/a(非极值) | - | 不拒绝 | n/a（非极值） | 3.65 | 外 |
| #11 | D_total | 691.2 | 3.350 | 2.734 | 0.0010 | 0.0041 | 拒绝 | Q=0.710 p=0.0000 | 6.85 | 外 |
| #6 | D_commit | 233.6 | 1.532 | 2.734 | n/a(非极值) | - | 不拒绝 | n/a（非极值） | 4.47 | 外 |
| #11 | D_commit | 327.4 | 3.299 | 2.734 | 0.0016 | 0.0047 | 拒绝 | Q=0.527 p=0.0101 | 8.61 | 外 |
| #6 | D_DOM | 35.0 | 0.445 | 2.734 | n/a(非极值) | - | 不拒绝 | n/a（非极值） | -0.17 | 内 |
| #11 | D_DOM | 53.6 | 0.683 | 2.734 | n/a(非极值) | - | 不拒绝 | n/a（非极值） | 2.97 | 内 |
| #6 | commit_to_paint | 243.6 | 1.585 | 2.734 | n/a(非极值) | - | 不拒绝 | n/a（非极值） | 10.64 | 外 |
| #11 | commit_to_paint | 308.5 | 2.292 | 2.734 | 0.3043 | 0.3043 | 不拒绝 | Q=0.159 p=0.6899 | 14.25 | 外 |
| #6 | frame_to_stream | 198.2 | 2.355 | 2.734 | n/a(非极值) | - | 不拒绝 | n/a（非极值） | 101.33 | 外 |
| #11 | frame_to_stream | 237.6 | 2.914 | 2.734 | 0.0198 | 0.0396 | 拒绝 | Q=0.351 p=0.1606 | 121.77 | 外 |
| #6 | render_end_to_commit | 230.3 | 1.639 | 2.734 | n/a(非极值) | - | 不拒绝 | n/a（非极值） | 4.52 | 外 |
| #11 | render_end_to_commit | 324.4 | 3.396 | 2.734 | 0.0007 | 0.0041 | 拒绝 | Q=0.580 p=0.0028 | 8.41 | 外 |
| #6 | label_end_to_label_layout | 81.4 | 1.197 | 2.734 | n/a(非极值) | - | 不拒绝 | n/a（非极值） | -0.85 | 内 |
| #11 | label_end_to_label_layout | 149.5 | 1.657 | 2.734 | n/a(非极值) | - | 不拒绝 | n/a（非极值） | 2.13 | 内 |
| #6 | post_idle | 0.0 | 1.524 | 2.734 | n/a(非极值) | - | 不拒绝 | Q=0.014 p=0.9968 | -1.38 | 内 |
| #11 | post_idle | 0.0 | 1.524 | 2.734 | n/a(非极值) | - | 不拒绝 | Q=0.014 p=0.9968 | -1.38 | 内 |

### 13.5 多变量异常：Mahalanobis（参照 SET-B 19）

特征 = [A_main, D_commit, commit_to_paint, frame_to_stream, label_end_to_label_layout]（避免 B_render 的定义性共线）。

> **χ² p 只作 nominal，不是异常概率，本节不采信其绝对值**：渲染族特征共线 → 协方差近奇异（min eig=8.422 vs max eig=6268.2，cond≈744），候选恰在该方向极端；且多元正态被单变量检验拒绝、协方差由 n=19 估计。**只采信 D² 的排名 + 断层**。

| variant | case | D² | χ² p (nominal) | cond(S) | rank |
|---|---|--:|--:|--:|--:|
| raw | `p10_b_new_r135b_6` | 742.96 | 2.51e-158 | 744.3 | 5 |
| raw | `p10_b_new_r135b_11` | 834.95 | 3.17e-178 | 744.3 | 5 |
| log1p | `p10_b_new_r135b_6` | 809.99 | 7.99e-173 | 3218.7 | 5 |
| log1p | `p10_b_new_r135b_11` | 385.16 | 4.68e-81 | 3218.7 | 5 |

### 13.6 解释与边界

- **单变量**：#6 在 A_main 是最低值（65.0），#11 在 B_render / D_total / D_commit / render_end→commit 上是最高值。两者是「A_main 偏低 + B_render 偏高」的相反极值组合，而非整体偏慢。
- **方法分歧**：#11 在 B_render / D_total / D_commit / render_end→commit 上 Grubbs 与 Dixon 同时显著；但 commit→paint 上 Grubbs 不拒绝（#20 289.1 与 #11 308.5 同为高位、抬高方差 → Grubbs 单离群前提失效），modified-z / IQR 仍标记。#6 多为同侧第二大值，Grubbs/Dixon 多不拒绝，但 modified-z / IQR 标记。「#6 是否异常」依赖方法选择，不作单一判决。
- **多变量**：以干净 SET-B 为参照，二者稳定占据 D² 前二且与第 3 名有明显断层（见 13.5）；χ² p 绝对值不可采信（近奇异方向放大 + 正态假设被拒 + n=19），只采信排名/断层。
- **剔除后位移**：见 13.2 的 Δp50 / Δmean / Δp95；B_render / D_total 明显下降并向主体靠拢，A_main 因剔除两个偏低值而上升；各指标离散度（std/CV）普遍收窄，但尾部仍存在（见箱线图与 Q-Q）。
- **统计 vs 机制**：B_render 膨胀已在 R13.5c 中机制归因到 frame→stream 尾部与 label layout / render_end→commit；**统计异常只描述相对位置，机制归因来自直接时间戳分段**。统计显著不证明因果，机制归因不代表统计显著。

### 13.7 图与文件

- 图1 SET-B 分布直方图：`stats_exclusion/charts/figS1_setB_hist.png`（另有 .svg）
- 图2 SET-A vs SET-B 箱线图：`stats_exclusion/charts/figS2_AB_box.png`（另有 .svg）
- 图3 SET-B 分段堆叠：`stats_exclusion/charts/figS3_setB_stack.png`（另有 .svg）
- 图4 SET-B 占比：`stats_exclusion/charts/figS4_setB_share.png`（另有 .svg）
- 图5 A_main/B_render/D_total A-B 对比：`stats_exclusion/charts/figS5_AB_compare.png`（另有 .svg）
- 图6 Q-Q SET-A：`stats_exclusion/charts/figS6_qq_setA.png`（另有 .svg）
- 图7 Q-Q SET-B：`stats_exclusion/charts/figS7_qq_setB.png`（另有 .svg）
- 图8 异常诊断（mod z / Grubbs G）：`stats_exclusion/charts/figS8_outlier_diag.png`（另有 .svg）
- 表格/脚本：`stats_exclusion/stats_setA.csv`、`stats_setB.csv`、`normality_tests.{csv,json}`、`outlier_tests.{csv,json}`、`mahalanobis.{csv,json}`、`identification_6_11.json`、`method_check_SET-A_vs_summary.json`、`run_stats_exclusion.py`、`time_wall.json`。

### 13.8 残余

- 小样本（21 / 19）+ 非正态尾部 → 检验功效有限；p 只作证据强度。
- Dixon r22 只测极值；候选非极值的指标判 `UNDECIDABLE`，未伪造。
- Mahalanobis 假设多元正态、协方差由 19 估计；条件数见 13.5。
- modified z 在 MAD 极小（如 frame_to_stream）时放大到 100+，只用于 flag，不作效应量。
- 本节不引入新 live、不改 raw/public、不重绘旧图；旧 §0–§12 原样保留。
