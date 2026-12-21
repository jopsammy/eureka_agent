# R16.5 · 终止因果门与基线校准 · 交付报告

> **性质声明（置顶）**：本报告是 **R16.5** 的交付物。**R16.5 不是产品闭合**，**不是 R16 数据**，**不是 R17**。它只回答三问：post-R15 基线（Q1）、95 ms 因果门（Q2）、R17 go/no-go（Q3）。
> 角色：R16.5 **N5 叶**（交付/分析叶）。召回：G0（lelouch）叶卡；popper-sword → popper-sword-coding（探针先于判定、红归因锚、四值）；TSL = cross-branch-coordination（本节点单线，无跨线请求，记"不适用"）；M4-ringofamphoreus = 不适用（单线执行，无跨线修复/权威代表）。
> 证据根：`test_reports/r16_5/**`；写面仅本目录交付物 + `.trae/documents/20261119_模块0_R16_5实施记录.md`。未写 `public/` / 主进程 / 桥 / 核 / `current-note.md` / `modules/` / `.trae/specs/`。

---

## 0. 结论先行

| 问 | 结论 | 一句话 |
|---|---|---|
| **Q1 基线** | **已产出（有边界）** | clean `D_total p50 481.8` / `D_DOM_MO p50 197.1`；storm `580.7 / 199.75`；恒等式逐样本 0.0 ms；预注册判据带= `UNDECIDABLE_AMBIGUOUS_BAND`（clean）/ `PARTIAL_STORM`（storm），**不是 PASS** |
| **Q2 因果** | **`undecidable`** | C0 单臂已测；C1 `UNDECIDABLE(needs_main_process_write)`、C2 `UNDECIDABLE(needs_unauthorized_write)`；C4 已跑（n=9，**非 paired**，218.9 ms）→ **排除终态事件词汇**，余下 build/label/render-boundary 未分离 |
| **Q3 闸门** | **`UNDECIDABLE`** | 95 ms 因果门既未开启、也未关闭；R17 启动与否须人类裁决（H-1…H-7） |

**三条不得改写的事实**：

1. 本轮**没有**把 `D_DOM` 归因到终态扇出、build/label 或测量构造——任何这样的结论都缺 C1/C2 的配对数据。唯一可说的**排除性**结论：C4 replay（n=9）`D_DOM_MO` p50 218.9 ms ≈ C0（197.1，+21.8 ms）且远高于 60 ms ⇒ **终态事件词汇不是主因**。
2. 本轮**没有**把 `BLOCKED` / `UNDECIDABLE` 写成 PASS；invalid 不计入分母，未 retry 同号。
3. 本轮按人类授权**启动**了此前 DOWN 的共享核 23336 / 桥 8770，**启动后全程只读**；臂采样另有专属 bridge **8778** + 隔离 kernel **23340**（offset 68）。共享 owner 采样前后不变（23336=9568 / 8770=19076）；cleanup 两池 `verdict=PASS`、`residue=[]`。

---

## 1. 交付物索引

| # | 文件 | 内容 |
|---|---|---|
| 1 | `test_reports/r16_5/R16_5_BASELINE.csv` | 68 行逐样本（clean 35 + storm 33），invalid 保留 + `reason` |
| 2 | `test_reports/r16_5/R16_5_BASELINE.md` | 分布/双峰/离群/c08 双报/early-mid-late/跨栈参考 |
| 3 | `test_reports/r16_5/R16_5_CAUSAL.md` | 逐样本终态链（68 行）+ 三臂状态 + 归因边界 |
| 4 | `test_reports/r16_5/R16_5_GATE.json` | §3.3 schema；`attribution=undecidable` / `gate=UNDECIDABLE` |
| 5 | `test_reports/r16_5/R16_5_REPORT.md` / `.html` | 本报告 |
| 6 | `test_reports/r16_5/LEDGER.md` | subagent 台账（N2/N3/N4/中层回填） |
| 7 | `.trae/documents/20261119_模块0_R16_5实施记录.md` | rules-6 实施记录（frontmatter + 四章） |

---

## 2. Q1 · 基线（C0 clean 21 / storm 22）

### 2.1 主表（ms，仅 valid）

| 指标 | clean p50 | clean p95 | storm p50 | storm p95 |
|---|---:|---:|---:|---:|
| `D_total` | **481.8** | 877.5 | **580.7** | 876.05 |
| `A_main` | 114.6 | 470.3 | 151.9 | 493.66 |
| `B_render` | 369.3 | 452.8 | 376.85 | 498.77 |
| `D_commit` | 169.7 | 204.0 | 160.85 | 215.28 |
| `D_DOM_MO` | **197.1** | 259.4 | **199.75** | 257.08 |
| `D_DOM_paint` | 421.8 | 512.9 | 429.95 | 505.38 |
| `t_first_feedback_visible` | 6.1 | 7.8 | 6.2 | 7.69 |
| `post_idle` | n=0（instrument=0） | — | 66.0 | 77.8 |

### 2.2 可采信边界

| 项 | 结果 |
|---|---|
| 逐样本 `D_total = A_main + B_render` | abs_err max **0.0 ms**（容差 2 ms；独立重算 1.1e-13） |
| invalid 处理 | clean 14/35、storm 11/33；不进分母、不 retry 同号 |
| c08 含/不含 | `D_DOM_MO` 197.1 / 194.9；**c08 本轮非离群** |
| 双峰 | **不成立**：`D_DOM_MO` 最大间隙只分出 2/21（clean）与 1/22（storm）高侧样本 |
| early/mid/late | clean 180.7→203.7→203.1（+23 ms 后持平）；storm 182.4→218.0→202.7 |
| 会话数相关 | clean r≈0.10、storm r≈0.02（不足以断言会话数驱动） |
| 用户首反馈 | `surface=stop_button` 43/43；≈6 ms，远小于 `D_DOM_MO` ≈197 ms |

> 完整分布/离群/双报见 `R16_5_BASELINE.md`；逐样本见 CSV。

---

## 3. Q2 · 三臂（为什么是 undecidable）

| 臂 | 状态 | 阻塞事实 | 裁决 |
|---|---|---|---|
| C0 | 已测 | — | clean 21 / storm 22 |
| C1 | `UNDECIDABLE(needs_main_process_write)` | run 级 terminal（`EurekaAgentService.ts:6893-7115/7124/7194`）与 E3 idle fresh read（`:4695-4698`）**无 env 门**；改主进程=禁写 | H-1 / H-4 |
| C2 | `UNDECIDABLE(needs_unauthorized_write)` | root 无条件订阅：`useSubagentRunning.ts:95/97`、`AgentChat.tsx:289`；`subagentState.ts` 新区段未列名 | H-2 |
| C4 | **measured（n=9，非 paired）** | `arms/C4/**`：注入 `eureka:cluster-terminal` → `useClusterTerminalFacts.ts:532-626`；`D_DOM_MO` p50 218.9 / `D_DOM_paint` p50 226.3；redfirst 5R/6G all_ok；9/9 自检 PASS；`terminal_channel=off` 限定 | H-3（待追认） |
| C5 | 不做 | 人类 G4 | — |

**链上可观测量（非因果）**：

| 观察 | 两池 valid 样本 |
|---|---|
| `truth_terminal` | 恒为 1 |
| `notify` | 恒为 5（3 cluster + 2 session） |
| DOM 终态翻转 | 恒为 1 |
| `layout_hash` / `label_count` / `node_count` | `e0d1c181` / 1 / 2（全样本一致） |
| `commit_seq` / `runId` / `terminalId` / root-subtree 计数 | **null + reason**（见 §5） |

**§3.1 六条因果条件**：1 同栈 paired（不满足）、2 目标段下降（无数据）、3 不变量（部分可判）、4 红先证（器械侧已满足）、5 无测量点后移（无对照）、6 样本充分（C0 满足，C1/C2 无样本）。→ **无法在 §3.2 决策树里选任何分支**。

---

## 4. Q3 · 闸门终值

| 字段 | 值 |
|---|---|
| `attribution` | **`undecidable`** |
| `gate` | **`UNDECIDABLE`** |
| `reason` | 缺同栈 paired 臂（C1/C2 受写授权阻塞），95 ms 因果门既未开启也未关闭；C4（n=9）已排除终态事件词汇主因 |
| `human_decisions_required` | **H-1**（C1 消融代理 vs 判不可判定）、**H-2**（C2 逐文件授权）、**H-3**（C4 双源+边界重放）、**H-4**（`EUREKA_TERMINAL_FRAME=off` 臂）、**H-5**（器械偏差 `commit_seq=null` 等是否接受）、**H-6**（storm 仅 C0 是否接受）、**H-7**（R16.5 基线 vs R15.5g 差异是否先对账） |

> schema 与逐项选项见 `R16_5_GATE.json`。

---

## 5. 器械限制与偏差（必须随基线一起读）

| # | 项 | 事实 | 影响 |
|---|---|---|---|
| 1 | `commit_seq` | **null**，`f02seq_not_captured__eureka_f02r9b_seq_not_honored_in_renderer`（**D-T2**） | 无法把 commit 与长任务逐一对齐 |
| 2 | `runId` / `terminalId` | **null**，`no_runId/terminalId_source_for_prokaryon_truth_db` | terminal fact 身份不可逐字校验 |
| 3 | root / subtree commit 计数 | **null**，`no_product_*_commit_instrumentation_R16_5` | "一次终态几次 commit"本轮不可答 |
| 4 | `post_idle`（clean） | n=0，`f02r9b_instrument_off` | 不补值、不并入统计 |
| 5 | 交错顺序 | **未执行**（只有 C0 单臂） | 因果门不能成立 |
| 6 | storm 池构成 | 只有 C0；"storm 最终候选"臂未运行 | storm 仅作 C0 压力复验 |
| 7 | 首反馈观测面 | 仅 `stop_button` | spinner/消息区首反馈未区分 |
| 8 | invalid 率 | clean 40%、storm 33% | 分母已扣除；不影响 valid 分位，但降低有效吞吐 |
| 9 | face 预检早退 | clean c17/c20、storm c18（≈2.6–2.9 s） | 器械候选（D-T2/D-T4），已计 invalid |
| 10 | storm 启动瞬态 | 首次 `--start` `BLOCKED(ownership_three_source_mismatch)`（`arms/storm/blocked.json` 08:22:14），重试后 `READY`（08:23:14）、preflight `PASS` | 启动期瞬态，非采样期 owner 漂移 |
| 11 | `arms/<pool>/preflight.json` 时序 | clean ts 08:18:19（launch 07:35:11）、storm ts 09:01:08（launch 08:23:14）——采样末段记录，非注入前快照 | 不当"注入前"证据；注入前资源门看逐案 `f40/*/summary.json` 与 `logs/04\|23_*_preflight.log` |

---

## 6. 跨栈参考（**不可作因果**）

| 指标 | R13.5 参考 | R15.5g clean (7) | R15.5g storm (5) | R16.5 clean (21) | R16.5 storm (22) |
|---|---:|---:|---:|---:|---:|
| `D_total p50` | 352.1 | 424.7 | 419.9 | 481.8 | 580.7 |
| `A_main p50` | 118.9 | 121.5 | 152.5 | 114.6 | 151.9 |
| `B_render p50` | 190.6 | 259.5 | 269.4 | 369.3 | 376.85 |
| `D_commit p50` | 132.2 | 127.8 | 140.8 | 169.7 | 160.85 |
| `D_DOM p50` | 36.0 | 131.2 | 140.8 | 197.1 | 199.75 |
| `post_idle p95` | n/a | null | 70.4 | null | 77.8 |

**读法**：R16.5 clean 的 `A_main`（114.6）与 R15.5g（121.5）基本持平，但 `B_render` +109.8、`D_commit` +41.9、`D_DOM` +65.9。两者 harness/观测器/样本量/会话 ramp 均不同（R16.5 开 C3 观测器、会话 5→121），**不满足同栈 paired**，因此不得把差距归给产品、build 或测量；这是 H-7 呈裁的事项。

---

## 7. 未闭合项（显式）

1. `attribution` 未定（任一分支都缺配对证据）。
2. C1/C2 未运行（授权门禁）；C4 已跑 n=9（非 paired，仅排除事件词汇）。
3. `commit_seq` / `runId` / `terminalId` / root-subtree 计数缺失。
4. storm 无"最终候选"臂；两池均无跨臂交错序。
5. R16.5 基线与 R15.5g 的 +65.9 ms `D_DOM` 差无解释。
6. GN-004 独立观察（N6）未拉起（本交付物接受其后续观察，不作为闭合前提）。

---

## 8. R17 建议（范围 / 预算 / 裁决项）

### 8.1 建议范围（三选一，需人类裁决）

| 方案 | 内容 | 前提 | 风险 |
|---|---|---|---|
| **A（推荐）** | 先解 H-1/H-2，再跑 **同栈 paired C0/C1/C2**（clean 各 21 + storm 各 21），C4 n=9 并行/串行配套 | H-1/H-2/H-3 授权 | 需 renderer 逐文件授权；`EUREKA_TERMINAL_FRAME=off` 臂须不变量门 |
| **B** | 不授权 → 只做 **C4 replay + build/label 观测**（trace/static + n=9） | H-3 接受双源 | 仍不能回答 root-wake 因果 |
| **C** | 暂停因果门，先做 **器械对账**（R16.5 vs R15.5g harness），再决定 | H-7 | 多一轮成本，但消除基线不可比 |

### 8.2 预算（按指导书 §2.2，不设天数）

| 项 | 量 | 说明 |
|---|---|---|
| 决定性样本 | 3 臂 × 21 + 2 × 21 = **105** | 单案 ≈60–70 s；分 ≤300 s/批、≤5 min/轮 |
| 采样墙 | ≈2 h 纯采样 + provision/start 开销 | 共享核/桥授权启动后只读；臂用专属 8778/23340；单实例串行 |
| 器械 | 1 个新 harness 批次（`commit_seq`/root-subtree 插桩若获批） | 逐文件登记、default-OFF、单行回滚 |
| 资源 | avail ≥6144 MB/次 spawn；本进程 RSS <1 GB | 超限即 `BLOCKED`，不叠加负载 |

### 8.3 进入 R17 前必须先裁决

1. **H-1 / H-2 / H-3 / H-4**：决定 C1/C2/C4 是否能跑。
2. **H-5**：`commit_seq=null` 等器械偏差是否接受为 R16.5 证据边界；若不接受，插桩归 R17。
3. **H-6**：storm 是否只作 C0 压力复验。
4. **H-7**：R16.5 基线是否直接作为 R17 基线，或先做 harness 对账。

> 未通过上述裁决前，**不得**以本报告的数字启动 R17，也不得把 `UNDECIDABLE` 读成"性能变好/变坏"。
