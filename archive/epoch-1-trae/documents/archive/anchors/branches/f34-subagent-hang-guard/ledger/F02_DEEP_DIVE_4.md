# F02-DEEP4 · F-02 终止链第四轮「极致优化」：post-O1 live 实测 + 瓶颈搬家 + N5

> **主阅读入口（2026-11-09 重构）**：`test_reports/f34/f02_report/F02_TERMINATION_REPORT.html`（整体图景）+ `ledger/F02_ROUND4_BRIEF.md`（文本同叙事版）。**本文 = 技术附录（本轮原始方法 / 样本 / 统计 / 交接）**；整体叙事以主入口为准，本文数字与主入口一致。注意：本文 §〇-7 的 reload「≈9.0s」为粗略记法，按 `post_r*` 样本复算为 9.29s（渲染窗）/9.60s（含记录前间隙），主入口已按复算值陈述。**技术附录链**：本文（DEEP4，本轮）↔ `F02_DEEP_DIVE_3.md`（前轮）。

> **身份**：F02-EXTREME（极端优化组 lead，主线程）｜2026-11-09｜dev-45（offset 45：vite 5218 / cdp 9378 / api 23378；共享核 4096(pid 21340) / 共享桥 8770(pid 7544) **只读 attach**；人类 Cherry 23333(pid 6656) **未触碰**）。
> **性质**：继承 DEEP1/2/3；**首次跑 live post-O1**（DEEP3 只有 ESTIMATE），实现安全项 N5（完成 O4），对 N2 做独立复算后**撤回**，输出 HTML 追加报告 + 独立分叉卷。**不写** `public/**`、`current-note.md`、`DECISION_SHEET`、23333；**未重启共享核/桥**；**不宣称 f34 完全闭合**。
> **四锚已读**：f34 `spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`；`ledger/{F02_DEEP_DIVE,F02_DEEP_DIVE_2,F02_DEEP_DIVE_3,MATRIX?}`（MATRIX 在证据域）、`n13_fix_brief` / `w5l5c_live_brief` / `w3i_measurement_design` / `second_decision_f34_t3_5`；f39/f27 终端链；U0/桥/核 abort；F40 `README`。读取时间 2026-11-09。
> **唯一测试入口**：`test_reports/_harness/test_entry_adapter.py`（F40）。墙：case ≤120s / whole ≤300s（`--approved-overrun --approval-ref F02-EXTREME-dev45`）/ stall 30s / 子进程无窗。
> **六值**：PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT（脚本层另记四值）。
> **强制 skill**：`G0-zero-mask-meta-discipline-ritual`（lelouch，已显式加载）+ `performance-lowering-meta`（已显式加载）。

---

## 〇、首屏结论（先给数字，全部 live 实测）

1. **O1 的 live 效果远好于 DEEP3 建模**：`A_pre`（停止前枚举）p50 **1129.8 → 24.7 ms（−97.8%，≈46×）**；`D_abort` p50 **1583.3 → 350.6 ms（−77.9%）**。DEEP3 的 ESTIMATE（845–925ms）**作废**——它高估约 2.4×（O1 还消除了并发放大与串行叠加）。
2. **瓶颈搬家**：pre-O1 `D_abort` = `A_pre 72.3% + A_guard 1.6% + A_stop 26.4% + A_persist −0.3%`；post-O1 = **`A_pre 9.5% + A_guard 1.3% + A_stop 89.2%`**。**软件枚举侧已被榨干**，剩余是核中止（含 `processor.ts` 250ms tool settle）+ 跨进程。
3. **各场景 D_abort p50（pre-O1 → post-O1）**：single 1195→327；parent 2030→678；deep 1477→391；chain 1753→346；reload 1137→326/(post-N 356)。
4. **D_total_click（确认→UI，非 reload，post-N）**：single 636 / parent 1120 / deep 932 / chain 674 ms。**single/chain 已接近 <1s**（但非全部 <300ms）；parent/deep 仍 ≥0.9–1.1s。
5. **N5（完成 O4）实测量**：`pollKernelSessionIdle` 改走 push mirror 后，**parent `A_cascade` 139.5 → 102.0 ms（−37.5ms）**；单/深/链在 ±20ms 噪声内；**目标链 D_abort/D_proj 无显著变化（符合预期）**。N5 是真实但小幅收益，不夸大为全链加速。
6. **N2 独立复算后撤回**：活动路径 `/children` BFS 是 O(后代) 次请求；大子树（如查询根活动）可能慢于「2s TTL 缓存的一次全表扫描 830ms」→ 有回归风险。**本轮未落码、已从快照回滚**，登记为「大小分档 + 层并行 + 上限」后再评估。
7. **reload 恢复**：post 10 样本 **10/10 在锚点命中时已是 terminal**（本轮无「2/11 running」回退）；恢复 ≈9.0s = boot 0.21s + 应用 re-anchor/hydrate 8.76s + flip 0.23s。**长尾是重载后重新可用，不是终止语义缺陷**。
8. **物理下限重述**：`A_stop p50 325ms ≈ 桥 RTT(~40) + 核 tool settle 250ms + 回包尾`（渲染层不可压，唯一杠杆 = 核侧 O5）；`D_proj` 非 reload 下界 ~577ms。**<300ms 只能靠 O8 预终止体感**。

---

## 一、方法（可复算、诚实边界）

- **dev-45 冷启**（本轮从 FREE 起，非复用）：`launch_dev45b.py`（detached/no-window）；`preflight_f02b.py` 经 F40 **PASS ×2**（首次基线前、N5 重启后；实例归属/端口三源/owner/agent API/kernel health/eureka 真实 UI 开关/路由/provider/输入口/资源全过）。**不依赖/不触碰 23333**。
- **探针**：`probe_f02_deep2.py`（f02deep4 副本，新增 `--tag`），复用 DEEP2 的全链时刻定义（`t_action/t_decide/t_kernel/t_record/t_ui`、`D_*`、子树 `t_stop_last`）。
- **采样**：pre-N 与 post-N 各 50（single/parent/deep/chain/reload 各 10），每 case 1 sample、经 F40；whole ≤300s（approved-overrun）。**全部 case PASS**。
- **D_abort 分解**：`analyze_abort.py`（外置主进程日志 `P2/C1-3/cascade` + 桥 wire + 核 DB，按 kernelSessionId + 时间窗对齐；沿用 DEEP2 口径）。本轮按 `source=f02deep4:*` 过滤出 post-O1 样本 49（pre-N）+ 50（post-N）。
- **器械纪律**：探针内建 red-first + 四面自检（kernel/guard/ui/clock；`clock_skew` p50 约 −1ms，<1.5ms）；零 renderer crash；**未伪造任何 PASS**；UNDECIDABLE（如 chain 1 例）如实计。
- **诚实边界**：provider 黑洞 / SSE 断连 / 机器负载 / deep>3 层 **未测（UNDECIDABLE）**（依纪律不扰动共享面）；`A_stop` 内部未再细拆（核侧），精确下限由 250ms settle 代码常量 + 实测吻合推定。

---

## 二、pre-O1 vs post-O1（头条前后对比）

| 段（p50 ms） | pre-O1（DEEP2, n=52） | post-O1（DEEP4 pre-N, n=49） | Δ |
|---|---|---|---|
| **A_pre** | **1129.8** | **24.7** | **−1105.1（−97.8%）** |
| A_guard | 17.5 | 5.0 | −12.5 |
| A_stop | 358.5 | 325.0 | −33.5（−9%） |
| A_persist | −4.0 | ≈ −4 | ~0 |
| **D_abort** | **1583.3** | **350.6** | **−1232.7（−77.9%）** |
| D_record | −383.0 | −324.0 | — |
| D_proj（pooled，含 reload） | 905.4（非 reload） | 817.1（pooled 含 reload） | 见下 |
| D_total_click（pooled，含 reload） | 2080.1（非 reload） | 870.9（pooled） | 见下 |

**瓶颈份额**：pre-O1 `A_pre 72.3% / A_guard 1.6% / A_stop 26.4%` → post-O1 **`A_pre 9.5% / A_guard 1.3% / A_stop 89.2%`**。

> 该表是「现有测量（pre-O1）」与「本轮 post-O1 live」的直接对比，回答 DEEP3 遗留的最大缺口。

---

## 三、场景统计（post-O1 当前 head；pre-N）

| 场景 | n | D_abort p50 | A_pre p50 | A_stop p50 | D_proj p50 | D_total_click p50 |
|---|---|---|---|---|---|---|
| single | 10 | 327.1 | 15.0 | 307.0 | 576.5 | 596.5 |
| parent | 10 | 677.6 | 51.6 | 623.0 | 978.8 | 1050.2 |
| deep | 10 | 391.3 | 32.0 | 332.0 | 801.9 | 857.3 |
| chain | 9（1 UNDECIDABLE） | 347.1 | 20.8 | 333.0 | 643.2 | 668.0 |
| reload | 10 | 326（A_stop 304） | 19.6 | 304.0 | ~9396（含重载窗） | ~9415 |

- **tool-in-flight**：全部 50 样本天然覆盖（每次终止都打断在跑的 `ping` bash；`A_stop` 含工具中断）。
- **幂等**：探针内建 `frame_stable`；chain 覆盖重复 abort。
- **重尾覆盖**：reload 10、repeat/chain 覆盖；provider/SSE/负载/deep>3 层 = UNDECIDABLE（未测）。

---

## 四、D_abort 四段分解（post-O1，pre-N n=49）

| 子段 | 公式 | p50 | 份额 |
|---|---|---|---|
| A_pre | `P2 − t_decide` | **24.7** | 9.5% |
| A_guard | `C1-3 − P2` | 5.0 | 1.3% |
| A_stop | `kernel_abort_resp − C1-3` | **325.0** | **89.2%** |
| A_persist | `t_kernel − kernel_abort_resp` | −4.0 | −0.3% |

- Bootstrap 95% CI / 相关（`A_stop~D_abort` 上升为主导）见 `abort_decomposition.json`。
- **A_stop 的物理构成**：桥 interrupt RTT（~40ms）+ 核 `processor.ts:582` 的 `250 millis` tool settle + 回包尾 ≈ 325ms。与实测 p50 吻合。

---

## 五、N5 实现与影响（完成 O4）

- **改动**：`EurekaAgentService.pollKernelSessionIdle` 每轮由 `getKernelBusySessionIdsCoalesced`（HTTP）改为 `probeKernelBusyNearRealTime(sid)`（in-process push mirror；未就绪/过期内部回退 HTTP；不可达 'unknown' 保持 T-13）。`typecheck:node` **EXIT 0**。
- **实测**（post-N vs pre-N）：
  - `A_cascade`：parent **139.5 → 102.0（−37.5ms）**；deep 115.5→134.0（+18.5，噪声）；chain 33.0→45.0（+12，噪声）。
  - 目标链 `D_abort` / `A_stop` / `D_proj`：356.7 / 331.0 / 837.8(pooled) —— 与 pre-N 在噪声内（N5 只影响核停后的级联确认）。
- **结论**：N5 是**真实但小幅**、语义保持的收益；不宣称「全链加速」。

---

## 六、N2 审计后撤回（独立复算的关键教训）

- DEEP3 的 MATRIX 审计建议把活动路径 `buildSubtreeActivityForSession`（`sessionStreamIpc.ts:231`）从全表分页改为 `/children` BFS，预期省 ~700–800ms。
- **本轮我先实现，后独立复算发现反例**：`/children` 是 **O(后代数) 次串行请求**。对叶子/小树远快（O1 65 目标 p50 32ms），但对**大子树**（活动查询常以根为起点）会退化为 N 次请求，可能**慢于**「2s TTL 缓存的一次全表扫描（830ms）」，且逼近 4s deadline ⇒ `activityUnknown` 回归风险。
- **处置**：**未落码、已从 `pre_edit_snapshot/` 回滚**；登记为需「按子树大小分档选择全表 vs children + 层并行 + 节点上限」后再评估。**这正是 G0 元纪律「自建结论须独立核对」的价值**：子代理的 leaf/小树微基准不能外推到根查询。

---

## 七、方差 / 统计（η²，含 reload 离群点；仅供量级）

| 段 | pre-N η² | post-N η² |
|---|---|---|
| D_abort | 0.680 | 0.801 |
| A_pre | 0.253 | 0.451 |
| A_stop | 0.633 | 0.783 |

- reload 是离线离群点（`D_proj` ~9.4–9.6s），会把 `D_proj/D_total` 的 η² 抬到 ~0.999 与 std 抬到 ~3500ms；**不得并入稳态方差**。
- 非 reload 组内 std：single `D_abort` 28–94ms、parent ~142ms、deep 54–87ms、chain 25–30ms。A_pre 绝对量小且方差小 ⇒ 不再是可优化对象。

---

## 八、物理下限 & 「还能不能再调」

| 段 | post-O1 下界/区间 | 可调性 | 结论 |
|---|---|---|---|
| A_pre | p50 24.7ms | 软件侧已近 0 | O1 已榨干枚举；N1/N3/N4/N6 均在噪声内 |
| A_stop | p50 325ms（min ~293） | **渲染层不可调** | 核 settle 250ms + 桥 RTT 结构性下限；唯一杠杆 O5（核侧） |
| D_record | −324ms（恒负） | 戳记约定 | 非瓶颈 |
| D_proj（非 reload） | 576–1076ms | N13 已压，下界 ~577ms | <300ms 不可达（除非改 confirmedAt 语义 = 分叉） |
| D_total_click | single 636 / chain 674 / deep 932 / parent 1120 | 由 A_stop + D_proj 决定 | single/chain 近 <1s；<300ms 只能靠 O8 |
| D_stop_spread | ≈ −4ms | 级联同刻 | 无传播可压 |

**一句话**：**post-O1 的软件极限已经到达**——枚举 25ms、核中止 325ms、投影 ~600ms。要再显著下降，只剩「核 settle（O5）」或「契约/感知语义分叉（O2/O3/预终止升格）」，均须人类/核裁决。

---

## 九、全矩阵再审视（O1 / 节点#7 / O2–O7，结论）

| 项 | 位置 | 本轮结论 |
|---|---|---|
| **O1** | `EAS:7129` children BFS | **已实现 + live 确认**（A_pre −97.8%）；保留全表回退 fail-safe |
| 7b descendant pairs | `EAS:5720` | 已 `Promise.all`；pre-N A_pre 证明其非瓶颈 |
| 7c target mapping | `EAS:6364` | 必要；重复解析可省（N7，几 ms，噪声） |
| 7d busy snapshot | `EAS:4209` | 已 single-flight + TTL；~0（命中缓存） |
| 7e kernel tree | `EAS:7129` | **O1**；二次枚举见 N1（噪声级，不改） |
| 7f activity | `EAS:6409` | 纯计算；O2 后置属分叉 |
| 7g stopGovernanceChild | `EAS:5451` | 安全门；保留 |
| 7h/7j interrupt | `EAS:4758` / U0 | 跨进程下限 |
| 7k kernel abort | `processor.ts:582` | **O5：250ms settle = 最大剩余杠杆（核侧）** |
| 7l cherry cascade | `EAS:7227` | **N5 已优化轮询通道**（−37.5ms parent）；进一步削减 = O3 分叉 |
| 7m record/frame | `EAS:6552` | 单一事实源；抢先帧 = 分叉（否决） |
| **O2** | 停止前枚举后置 | 分叉（affected）→ 独立卷；且 A_pre 已 25ms，收益小 |
| **O3** | 削减级联确认 | 分叉（affected 精度）→ 独立卷；N5 已取安全部分 |
| **O4** | busy push mirror | **本轮 N5 补齐**（cascade idle-poll 走 mirror） |
| **O5** | 核 tool settle | 核侧；取证已足，呈裁 |
| **O6** | 桥固定开销 | 物理下限 |
| **O7** | 投影 commit | 近 577ms 下界；N2 撤回 |

---

## 十、产物 / 证据索引

| 证据 | 路径 | 内容 |
|---|---|---|
| 矩阵审计 | `test_reports/f34/w3i/f02deep4/MATRIX_AUDIT.md` | 14 节点全矩阵 + O1–O7 复审 + N1–N11 |
| pre-N 样本 | `f02deep4/pre_{s,p,d,c,r}*/timeline.json` + `pre_*_f40/**` | 50 样本 + F40 九件 |
| post-N 样本 | `f02deep4/post_*` | 50 样本 + F40 九件 |
| D_abort 分解 | `f02deep4/abort_decomposition.json` | 164 样本（含历史）四段 + 相关 |
| 前后统计 | `f02deep4/f02deep4_pre_stats.json` / `f02deep4_post_stats.json` / `before_after.json` | p50/p95/p99/std/η² |
| reload 子相位 | `f02deep4/post_r0*/timeline.json` | boot/reanchor/flip/state_at_anchor |
| 分析脚本 | `f02deep4/{analyze_abort,analyze_deep4,compare_deep4,append_report_deep4}.py` | 可复算 |
| HTML 报告 | `test_reports/f34/f02_report/F02_TERMINATION_REPORT.html` | 追加 §14 + 7 图（base64 离线） |
| 独立分叉卷 | `.trae/specs/f34-subagent-hang-guard/ledger/F02_DEEP_DIVE_4_FORKS.md` | O2/O3/O5/terminating/confirmedAt |
| 变更档 | `.trae/documents/20261109_模块0_F02终止链第四轮极致优化.md` | rules-6 |
| 改前快照 | `f02deep4/pre_edit_snapshot/` | 两文件 `.pre` |

---

## 十一、Subagent 调度台账（rules-0 §四-11 / rules-7-a）

| 阶段 | **[P]组** | subagent_type | 预期产物 | actual_agent_id（task_id） | 第二落点 | 组级包/owner | 失败回退 | 状态 |
|---|---|---|---|---|---|---|---|---|
| 全链矩阵审计 | P1 | explore | `MATRIX_AUDIT.md` | `ses_e4319596cffeL5qQdPTqDuPKn6` | `test_reports/f34/w3i/f02deep4/MATRIX_AUDIT.md` | —（只读分析） | 主线自读补齐 | 已完成（read-only） |
| f02deep4 harness | P1 | general | 复制+改路径脚本集 | `ses_e43193ef1ffeZ61slEaqgIu87S` | `test_reports/f34/w3i/f02deep4/` | — | 手写脚本 | 已完成 |

> 两子代理均只在其授权范围写入（explore 只写 MATRIX_AUDIT.md；general 只写 f02deep4/）；主线程负责 live 执行、集成、复算与收口。

---

## 十二、三段交接（rules-5；不宣称 f34 完全闭合）

### (1) 工程过程
读齐四锚 + DEEP1/2/3 + f39/f27 + U0/桥/核 + F40 → 显式加载 G0/lelouch + performance-lowering-meta → 派 2 个并行子流（矩阵审计 / harness 构建，task_id 已登记）→ 主线程起 dev-45（F40 preflight PASS）→ **pre-N 基线 50 样本** → `analyze_abort` 得 A_pre 24.7ms（推翻 DEEP3 ESTIMATE）→ 实现 N5 + 短暂实现 N2 → typecheck 0 → 独立复算发现 N2 大子树回归风险 → 从快照回滚 N2、仅留 N5 → 重启 dev-45（preflight PASS）→ **post-N 50 样本** → 前后对比（N5 parent A_cascade −37.5ms）→ 生成 7 图 + 追加 HTML + 独立分叉卷 → 本简报。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| pre-O1 → post-O1 live 前后对比 | **已闭合（实测）** |
| D_abort 四段分解（post-O1，49 样本） | **已闭合（A_pre 24.7 / A_stop 325）** |
| N5 实现 + live | **已闭合（typecheck 0；parent A_cascade −37.5ms）** |
| N2 审计/复算/撤回 | **已闭合（未落码，快照回滚）** |
| reload ≥10 | **已取得（10/10 terminal at anchor）** |
| tool-in-flight | **已覆盖（50 样本）** |
| provider/SSE/负载/deep>3 层 | **UNDECIDABLE（未测，依纪律）** |
| O2/O3/O5/跨进程 terminating | **未实施（分叉，呈裁）** |
| HTML 追加 / 图表 | **已闭合（§14 + 7 图，离线）** |
| f34 完全闭合 | **未宣称** |

### (3) 最终结果 / 接续入口
- **产物**：本文件；`F02_DEEP_DIVE_4_FORKS.md`；`test_reports/f34/w3i/f02deep4/**`；HTML `§14`；变更档。
- **接续**：① 若人类要下探 <350ms → 裁 O5（核 settle）并走核侧变更；② 若要 affected 精度取舍 → 裁 O2/O3（s0601）；③ 活动路径优化 → 先做「大小分档 + 层并行」再评 N2；④ provider/SSE/负载/深>3 层 → 受控扰动另批。
- **不得**把 N5 夸大为全链加速；**不得**把 reload ~9s 当终止语义缺陷；**不得**据本卷宣称 f34 完全闭合。

---

*F02-DEEP4｜2026-11-09｜dev-45 offset45（共享核4096/桥8770 只读；23333 未触）｜pre-N 50 + post-N 50，F40 全 PASS｜A_pre 1129.8→24.7ms（−97.8%）｜D_abort 1583.3→350.6ms（−77.9%）｜瓶颈 A_pre→A_stop(89.2%,325ms)｜N5 parent A_cascade −37.5ms｜N2 撤回未落码｜reload 10/10 terminal｜不宣称 f34 闭合*
