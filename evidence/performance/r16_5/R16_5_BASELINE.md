# R16.5 · Q1 基线（C0 clean 21 / storm 22）

> 角色：R16.5 **N5 叶**（交付/分析叶）。只读消费 N4 既有证据，**不补造任何数字**。
> 数据源：`arms/clean/aggregate.json`（35 attempted / 21 valid）、`arms/storm/aggregate.json`（33 attempted / 22 valid）、逐案 `arms/<pool>/cases/cNN/case.json`、`runs/n4/analysis/n4_analysis.json`（sessions@decide）。
> 逐样本原表：`R16_5_BASELINE.csv`（68 行 = 35 + 33；invalid 行保留并标 `valid=false` + `reason`）。
> 口径：`D_DOM_MO ≡ 原 D_DOM = t_ui − t_commit`；`D_DOM_paint = t_paint − t_commit`；`D_total = t_ui − t_decide`；`A_main = t_frame_emit − t_decide`；`B_render = t_ui − t_frame_emit`。

---

## 0. 结论先行

1. **clean（sessions 起于 0，instrument=0）valid n=21**：`D_total p50 481.8`、`D_DOM_MO p50 197.1`（p95 259.4）、`D_DOM_paint p50 421.8`、`A_main p50 114.6`、`B_render p50 369.3`、`D_commit p50 169.7`、`t_first_feedback_visible p50 6.1`；`post_idle` n=0（instrument=0，口径 null）。
2. **storm（sessions 起于 199，instrument=1）valid n=22**：`D_total p50 580.7`、`D_DOM_MO p50 199.75`（p95 257.08）、`D_DOM_paint p50 429.95`、`A_main p50 151.9`、`B_render p50 376.85`、`D_commit p50 160.85`、`post_idle p50 66.0 / p95 77.8`。
3. **恒等式器械自检通过**：两池逐样本 `|D_total − (A_main + B_render)|` 最大值 **0.0 ms**（容差 2 ms）；本轮独立重算亦为 0.0（浮点 1.1e-13）。
4. **预注册判据带未判 PASS**：按 `_harness/redfirst_r165.py` 的冻结判据，clean p50 197.1 ∈ (100,300) → `UNDECIDABLE_AMBIGUOUS_BAND`；storm p50 199.75 ∈ [100,300) → `PARTIAL_STORM`。**这两个是基线判据带结论，不是产品红/绿，也不是 R17 go/no-go。**
5. **分布不是清晰双峰**：`D_DOM_MO` 最大间隙只把 2/21（clean）与 1/22（storm）样本分到高侧；更像"单一主体 + 长尾/离群"。
6. **`t_first_feedback_visible` 与 `D_DOM` 相差约 190 ms**：用户首个可见反馈 ≈6 ms，`D_DOM_MO` ≈197 ms 是**集群树终态属性**可见时间，不是停止键/spinner 首反馈（与指导书 §0-U3 一致）。

---

## 1. 分布表（仅 valid 样本，单位 ms）

### clean（n=21）

| 指标 | p50 | p95 | min | max | mean |
|---|---:|---:|---:|---:|---:|
| `D_total` | 481.8 | 877.5 | 369.5 | 995.2 | 538.84 |
| `A_main` | 114.6 | 470.3 | 65.3 | 548.0 | 167.21 |
| `B_render` | 369.3 | 452.8 | 304.2 | 467.9 | 371.63 |
| `D_commit` | 169.7 | 204.0 | 132.1 | 236.3 | 167.38 |
| `D_DOM_MO` | 197.1 | 259.4 | 158.9 | 263.2 | 198.40 |
| `D_DOM_paint` | 421.8 | 512.9 | 307.4 | 543.2 | 418.12 |
| `t_first_feedback_visible` | 6.1 | 7.8 | 4.9 | 8.5 | 6.21 |
| `post_idle` | — | — | — | — | n=0（`f02r9b_instrument_off`） |

### storm（n=22）

| 指标 | p50 | p95 | min | max | mean |
|---|---:|---:|---:|---:|---:|
| `D_total` | 580.7 | 876.05 | 385.2 | 1126.2 | 626.22 |
| `A_main` | 151.9 | 493.66 | 84.2 | 776.2 | 245.01 |
| `B_render` | 376.85 | 498.77 | 301.0 | 542.3 | 381.21 |
| `D_commit` | 160.85 | 215.28 | 119.7 | 260.2 | 167.36 |
| `D_DOM_MO` | 199.75 | 257.08 | 137.7 | 313.9 | 204.88 |
| `D_DOM_paint` | 429.95 | 505.38 | 294.3 | 556.5 | 427.53 |
| `t_first_feedback_visible` | 6.2 | 7.69 | 4.7 | 9.2 | 6.35 |
| `post_idle` | 66.0 | 77.8 | 53.0 | 83.0 | 65.91 |

> 分位算法 = 线性插值（`(n−1)·q`），与 `n4_analysis.json` 逐项一致（复算见 §7 器械自检）。
> `surface` 在全部 valid 样本中均为 `stop_button`（两池 43/43），即本轮首反馈观测面**只有停止键**，不是彩色 spinner/消息区。

---

## 2. 恒等式与器械自检

| 项 | clean | storm |
|---|---|---|
| valid n | 21 | 22 |
| attempted / invalid | 35 / 14 | 33 / 11 |
| 逐样本 `abs_err` 最大值 | **0.0 ms** | **0.0 ms** |
| 独立重算 `\|D_total−(A_main+B_render)\|` 最大值 | 1.1e-13 ms | 1.1e-13 ms |
| 容差 | 2 ms（文档化） | 2 ms（文档化） |
| `c3_selfcheck` 通过 | 21/21 PASS | 22/22 PASS |
| DOM 终态翻转命中 | 21/21 = 1 次 | 22/22 = 1 次 |

invalid 构成（详见 CSV `reason` 列）：

| 池 | TIMEOUT | BLOCKED | STALL | UNDECIDABLE |
|---|---:|---:|---:|---:|
| clean | 3（c06/c09/c13，`sample_wall_55.0s`） | 3（c10/c11/c12，`resource_avail_low`） | 0 | 8（face 早退 2；`ui_anchor_zero` 4；`route_mismatch` 2） |
| storm | 2（c10/c11） | 1（c25） | 1（c16，`stall_no_heartbeat:30.0s`） | 7（face 早退 1；`route_mismatch` 4；`ui_anchor_zero` 2） |

> face 早退 = N4_OBSERVATIONS §「观测到的器械/环境异常」#1 的 `kernel_face_mismatch:prokaryon`：probe 在 measure_start 后约 2.6–2.9 s fail-closed 退出，`instrument.injection.ok=false` / `dom.hits=null`。**不是产品红**。

---

## 3. 双峰判定

### `D_DOM_MO` 排序主表

| 池 | sorted（ms） | 最大间隙 | 高侧样本 |
|---|---|---|---|
| clean | 158.9, 159.8, 159.8, 173.4, 178.8, 180.7, 181.0, 186.0, 187.3, 189.0, 197.1, 200.8, 203.1, 203.7, 205.7, 209.4, 219.3, 223.6, 226.5, **259.4, 263.2** | 32.9（226.5→259.4） | 2/21（c19 259.4、c15 263.2） |
| storm | 137.7, 147.5, 170.0, 179.6, 179.8, 182.4, 190.0, 192.1, 197.9, 198.8, 199.5, 200.0, 201.5, 203.9, 204.7, 218.0, 218.5, 230.9, 237.7, 245.3, 257.7, **313.9** | 56.2（257.7→313.9） | 1/22（c04 313.9） |

**判读：不构成平衡双峰。** 高侧只有 2/21 与 1/22，主体集中在 137.7–263.2（clean）/137.7–313.9（storm）。称"双峰"会把长尾误读成第二条主轴；本轮在 `D_DOM_MO` 上更准确的描述是**单峰 + 右长尾**。

### `D_total` 间隙（辅助）

| 池 | 最大间隙 | 高侧样本 |
|---|---|---|
| clean | 153.3（620.5→773.8） | c33 773.8、c07 877.5、c19 995.2 |
| storm | 246.4（879.8→1126.2） | c21 1126.2 |

`D_total` 的高侧与 `A_main` 高侧一致（c07/c19/c33；storm c21），说明 `D_total` 尾部主要由 `A_main` 承担，而不是 `D_DOM_MO`。

---

## 4. 离群（Tukey IQR ×1.5，仅 valid）

| 池 | 指标 | IQR 围栏 | 离群样本 |
|---|---|---|---|
| clean | `D_DOM_MO` | (137.6, 252.5) | c15 263.2、c19 259.4 |
| clean | `D_total` | (262.2, 738.5) | c07 877.5、c19 995.2、c33 773.8 |
| clean | `A_main` | (28.8, 216.0) | c07 470.3、c19 548.0、c33 401.5 |
| clean | `D_DOM_paint` | (276.1, 545.7) | 无 |
| clean | `D_commit` | (96.2, 233.8) | c28 236.3（贴线） |
| storm | `D_DOM_MO` | (133.2, 269.5) | c04 313.9 |
| storm | `D_total` | (152.1, 1097.5) | c21 1126.2 |
| storm | `A_main` | (−239.7, 744.3) | c21 776.2 |
| storm | `D_DOM_paint` | (271.2, 589.8) | 无 |
| storm | `D_commit` | (100.3, 227.2) | c13 260.2 |

### c08 含 / 不含 双报

| 指标 | clean 含 c08 | clean 不含 | storm 含 c08 | storm 不含 |
|---|---:|---:|---:|---:|
| `D_DOM_MO p50` | 197.1 | 194.9 | 199.75 | 199.5 |
| `D_total p50` | 481.8 | 487.1 | 580.7 | 556.1 |
| `B_render p50` | 369.3 | 364.6 | 376.85 | 372.5 |
| `A_main p50` | 114.6 | 117.3 | 151.9 | 144.5 |

**c08 在 R16.5 不是离群**：clean c08 `D_DOM_MO=197.1`（围栏内）、`A_main=108.6`（远低于 216 围栏）。这与 R15.5g 的 clean c08（`A_main 367.6`）不同——**c08 的 A_main 离群在 R16.5 未复现**；该差异本轮无因果解释，只作事实登记。

---

## 5. 执行序 early / mid / late 敏感性

按每池 valid 样本的执行序三等分（clean 7/7/7；storm 7/7/8）：

| 池 | 段 | cases | `D_DOM_MO p50` | `D_total p50` | `A_main p50` | sessions@decide |
|---|---|---|---:|---:|---:|---|
| clean | early | c01–c05,c07,c08 | 180.7 | 445.2 | 106.6 | 5–33 |
| clean | mid | c15,c16,c18,c19,c21,c22,c25 | 203.7 | 533.0 | 144.3 | 49–81 |
| clean | late | c26,c27,c28,c32,c33,c34,c35 | 203.1 | 531.0 | 124.0 | 85–121 |
| storm | early | c01–c07 | 182.4 | 686.8 | 144.5 | 203–227 |
| storm | mid | c08,c09,c12,c13,c14,c15,c17 | 218.0 | 605.3 | 159.3 | 231–265 |
| storm | late | c19,c21,c26,c27,c28,c31,c32,c33 | 202.7 | 548.1 | 189.6 | 269–324 |

**观察（非因果）**：clean 从 early 到 mid 上升约 +23 ms，随后 mid→late 持平（203.7→203.1）。`sessions@decide` 与 `D_DOM_MO` 的线性相关：clean r≈0.10、storm r≈0.02。**不能据此断言"会话数导致变慢"**；至少三种混杂并存：仪器/warm-up 阶段、前批次负载、会话累积。storm 的 mid 抬升后回落，也不支持单调漂移。

---

## 6. 跨栈参考（**明确：不可作因果**）

> 三组数据来自**不同 round、不同 harness、不同样本量、不同 workload**。下表只作方向参照；**禁止**把差值当因果加法，**禁止**据此宣称"回到/未回到 R13.5"。

| 指标 | R13.5 参考 | R15.5g clean (n=7) | R15.5g storm (n=5) | **R16.5 clean (n=21)** | **R16.5 storm (n=22)** |
|---|---:|---:|---:|---:|---:|
| `D_total p50` | 352.1 | 424.7 | 419.9 | **481.8** | **580.7** |
| `A_main p50` | 118.9 | 121.5 | 152.5 | **114.6** | **151.9** |
| `B_render p50` | 190.6 | 259.5 | 269.4 | **369.3** | **376.85** |
| `D_commit p50` | 132.2 | 127.8 | 140.8 | **169.7** | **160.85** |
| `D_DOM p50` | 36.0 | 131.2 | 140.8 | **197.1** | **199.75** |
| `post_idle p50/p95` | n/a | null（instrument=0） | 65.0 / 70.4 | null | **66.0 / 77.8** |

无因果解释的跨轮差异（只登记，不归因）：

- `A_main` 在 R16.5 clean 与 R15.5g clean 基本持平（114.6 vs 121.5），但 `B_render` +109.8、`D_commit` +41.9、`D_DOM` +65.9。
- R16.5 的 clean 池在 C3 观测器（MO/paint/feedback）开启下采样，且会话从 5 涨到 121；R15.5g n=7 且 instrument 构型不同。**这些差别与"同栈 paired"要求不满足**，因此不能把差异归给产品、build 或测量。
- R13.5 的 36 ms 与 R16.5 的 197.1 ms 之间**不存在同栈可比性**（F1/U2 冻结结论）。

---

## 7. 器械自检与限制

| # | 项 | 事实 | 处理 |
|---|---|---|---|
| 1 | 分布复算 | N5 用 `aggregate.json` 逐样本独立重算（线性插值），8 个指标 × 2 池全部与 `n4_analysis.json` 一致（差 ≤0.06，来自四舍五入） | 采信 |
| 2 | 恒等式 | 逐样本 `abs_err` 全 0.0；独立重算 1.1e-13 | 采信 |
| 3 | `commit_seq` | **null**，`null_reason=f02seq_not_captured__eureka_f02r9b_seq_not_honored_in_renderer`（D-T2） | **不写成 0、不作 PASS 证据**；见 GATE H-5 |
| 4 | `runId` / `terminalId` | **null**（`no_runId_source_for_prokaryon_truth_db` / `no_terminalId_source_...`） | 不写成 0；逐样本链表中标 `null[N1]/null[N2]` |
| 5 | `root_commit_count` / `subtree_commit_count` | **null**（`no_product_root_commit_instrumentation_R16_5` / `...subtree...`） | 不写成 0；归因链缺这一环 |
| 6 | `post_idle`（clean） | n=0，`f02r9b_instrument_off` | 标口径 null，不补值 |
| 7 | invalid 率 | clean 14/35（40%）、storm 11/33（33%） | 不进分母；不 retry 同号（N4 已按 `--case-start` 续号） |
| 8 | 交错顺序 | **未执行**：只有 C0 单臂，`order_index` 是**臂内执行序**，不是 §2.2 的 C0→C1→C2 交错 | 因果门不能据此成立（见 CAUSAL） |
| 9 | storm 池构成 | 只有 **C0**；§2.2 的"storm 最终候选"臂未运行（C2 UNDECIDABLE） | storm 仅作 C0 压力复验，不是"候选臂"数据 |
| 10 | storm 启动瞬态 | 首次 `--start` 因 ownership 三源不一致 `BLOCKED`（`arms/storm/blocked.json`，08:22:14），复用已起桥/核重试后 `READY`（`arms/storm/gate/launch_dev68.json`，08:23:14）；最终 preflight `PASS` | 记为启动期瞬态，非采样期 owner 漂移；不影响有效样本，但计入环境噪声 |
| 11 | `arms/<pool>/preflight.json` 时序 | clean `ts=08:18:19` 晚于 launch `07:35:11`；storm `ts=09:01:08` 晚于 launch `08:23:14` —— 该文件为采样末段记录，非注入前快照 | **不得把它当"注入前"证据**；注入前资源门以逐案 `f40/*/summary.json` 的 `preflight.avail_mb` 与 `runs/n4/logs/04\|23_*_preflight.log` 为准 |

---

## 8. Q1 的答案（限定表述）

- **post-R15 可信基线（R16.5 构型）**：clean `D_total p50 = 481.8`、`D_DOM_MO p50 = 197.1`、`D_DOM_paint p50 = 421.8`；storm `580.7 / 199.75 / 429.95`。
- **与"95 ms 因果门 / ≤60 ms 目标"的关系**：本轮 clean/storm 的 `D_DOM_MO` 都落在 100–300 判据带的**中间**，既未复现 36 ms，也未达 ≤60 ms；预注册判据带给出 `UNDECIDABLE_AMBIGUOUS_BAND` / `PARTIAL_STORM`，**不是 PASS**。
- **基线可用性边界**：数值可复算、恒等式成立、invalid 已排除；但 `commit_seq`/`runId`/`terminalId`/root-subtree 计数缺失，且基线是在 C3 观测器与长会话 ramp 下测得的——**作为 R17 起点时必须与 R15.5g 先做器械/口径对账**，否则跨轮差值不可解释。
