---
timestamp: "2026-11-18 10:24:00"
issue_id: "模块0-20261118-02"
status: "进行中"
related_files:
  - "d:/eureka_agent/.trae/specs/r15-stop-scope-identity/spec.md"
  - "d:/eureka_agent/.trae/specs/r15-stop-scope-identity/tasks.md"
affected_modules: ["模块0", "模块8", "模块12"]
---

# R15 · checklist（证据面：闭合判据 → 独立证据 / 双通道 / 硬闸门 / 停手条件）

> 用法：每条判据必须映射到**可独立复核**的证据；「自述 / 已跑过 / 应该是」不算证据。
> `BLOCKED` / `UNDECIDABLE` 是合法结论，**不得**写成 PASS。

## 一、硬闸门（任一不满足 ⇒ 该批不得推进）

- [ ] G-01 `public/**` 零写入（`git status` / 文件 fingerprint 前后）
- [ ] G-02 共享核 4096 / 桥 8770 / 23333 **未重启、未写**（owner 前后同）
- [ ] G-03 无按名杀进程；只按精确 PID / 自起 PID 树清理
- [ ] G-04 单命令 ≤30s；单测试 ≤5min；无 `sleep` 长循环 / 无界等待
- [ ] G-05 测试唯一入口 = `test_reports/_harness/test_entry_adapter.py`；每案证据九件齐（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans）
- [ ] G-06 新增判据有红先证（RED=反事实 `AssertionError`；GREEN=正向通过；两者同存）
- [ ] G-07 无 F-1..F-8（spec §4）；未调小 mirror max-age 当主修复；未伪造 idle；无 session 级 tombstone；usage 不建节点；`unknown` ≠ stopped
- [ ] G-08 每批先更新 `tasks.md` / `checklist.md` / `note.md` 再动代码（rules-6）
- [ ] G-09 写面命中授权（cherry 区段令牌 / 模块12 f27 令牌）；未获令牌 ⇒ 不写
- [ ] G-10 W3 未在 W1/W2 闭合前开始；未用 R14 W21 / R14.5 数据代替 paired A/B

## 二、W0（语义冻结）

| 判据 | 证据 | 状态 |
|---|---|---|
| 五锚存在且互引 | 本目录 5 文件 | 已闭合 |
| 指导书 §0 C-1..C-12 逐条引用（不解释） | `spec.md §0` | 已闭合 |
| canonical `SessionStatus` + legacy view 规则冻结 | `spec.md §2.1/§2.3` | 已闭合 |
| UI 四态 + 原因枚举冻结 | `spec.md §2.4` | 已闭合 |
| R14 A/B 指标与判据冻结 | `spec.md §6` | 已闭合 |
| G1-G4 + A/B/C/D 矩阵 | `spec.md §1/§5` | 已闭合 |
| 闸门项 Q-1..Q-3 登记 | `tasks.md §六` / `note.md` | 已闭合（待人类裁决） |

## 三、W1 判据（A-1..A-4）

| ID | 判据（可判） | 证据（独立） | 通道 A | 通道 B | 状态 |
|---|---|---|---|---|---|
| A-1 | terminal 按 run 生效；旧 run 不封新 run | ① 桥/适配契约测试（`(sessionId, runId)` 键；旧 run `_terminated` 不抑制新 run 事件）；② 两回合复用实验逐帧 trace（run1 terminal → run2 `session.status(busy)` 必须到达 mirror）；③ `bridge.post_terminal_event` 只在同 run 内出现 | 契约/单测（E1/E4，**E1 已闭合**：13/13 + 红 3/3） | MDLT 两回合 | 契约层已闭合；机测未进行 |
| A-2 | mirror 不依赖过期即可清 busy | stop chain timeline：`t_kernel` → mirror 清 busy 的 Δ；**不得**出现 `branch=fallback, ageMs≥1200` 作为唯一解锁；`post_idle` 分簇不得以 mirror-1200 簇为主 | 主进程单测（E2） | MDLT stop chain（E5R 专用桥 8771） | **FAIL**（canonical 计数达标但 8/8 结算非 canonical/terminal 驱动；≥1200 占 2/8） |
| A-3 | `post_idle p95 ≤100ms`（尾条件行使） | 逐样本 `t_frame_emit − first_confirm_poll_end`；p50/p95 + 尾样本清单（≥100ms 的样本必须逐例归因段） | 探针 | MDLT（n≥21 或预注册） | **UNDECIDABLE(n=8) + 方向性 FAIL**（p50 1017.5 / p95 1479.6；8/8 ≥100ms） |
| A-4 | 停止链无 `unknown→stopped` 假停止 | 三值状态记录 + 负向用例：`pollBusy='unknown'` 时不得 `transition(stopped)`；`unknown` 保持可重试 | 单测（E4） | MDLT 断连注入 | 未进行 |

**A-3 窗口标定**：`post_idle` 判据 100ms 的来源 = 指导书 §4 W1「R14-B 预注册目标 ≤100ms」；底噪依据 = R14.5 `D_abort` p50 21.5ms + 核 busy 清除 p50 96.6ms（`ANSWER.md` §4）。若实测分布与底噪冲突，**先归因段**再判，不得调判据。

## 四、W2 判据（B-1..B-5）

| ID | 判据 | 证据 | 状态 |
|---|---|---|---|
| B-1 | 一个 child 一个节点 | `节点数 === distinct(childSessionId)`；渲染层 DOM 节点 id 集合 | 未进行 |
| B-2 | 跨回合可见；停了可复活；在动可停 | 两回合 live + browser：同 child 跨两回合仍为 1 节点；状态 `running↔stopped` 合法转移 | 未进行 |
| B-3 | 点击永远真实 child | 点击事件 → 导航目标 `childSessionId` 与节点 id 相等；ghost 节点 `pointer-events` 不可点 / 无 handler | 未进行 |
| B-4 | 无重复节点 | usage 实例增多不改变节点计数；origin/reuse 实例合并到同一节点 | 未进行 |
| B-5 | 并发复用拒绝；fork 新 session | 负向用例：同 session 并发 start ⇒ 显式拒绝（typed error / 状态不变）；fork 路径产生新 `childSessionId` | 未进行 |

## 五、W3 判据（C-1..C-5）

| ID | 判据 | 证据 | 状态 |
|---|---|---|---|
| C-1 | `D_commit` p50 ≤80ms（B 臂） | 逐样本 paired 表（A/B 同序） | 未进行 |
| C-2 | `layout_hash` 逐样本一致 | 逐样本 hash 对照（不等价 ⇒ FAIL(equivalence)） | 未进行 |
| C-3 | `label_count` 分布可比 | 分布表（禁止 B 臂样本变小） | 未进行 |
| C-4 | `B_render` / `D_DOM` 不显著劣化 | 配对差表 + 显著性口径 | 未进行 |
| C-5 | 无 paired / 无 `layout_hash` ⇒ UNDECIDABLE | 判定登记（不得 PASS） | 未进行 |

**W3 附加硬门**：同实例、同输入、同 viewport、同 label 集合、同 provider/model（`deepseek-flash`）；不 retry、不换 owner、不混轮；paired 逐样本；禁止 p50 相加。

## 六、W4 判据（D-1..D-2）

| ID | 判据 | 证据 | 状态 |
|---|---|---|---|
| D-1 | 人读报告可复述 | 一页结论（结论先行）+ 图（stop chain timeline / A-B 配对）+ 问题→修复→证据 + 决策登记 | 未进行 |
| D-2 | 机器证据可复算 | manifest（样本 id → 文件 → 指标 → 复算命令）+ F40 证据目录 | 未进行 |

## 七、独立证据映射（闭合唯一依据）

| 判据类 | 独立证据源 | 采集方式 |
|---|---|---|
| 契约行为 | 桥 `/healthz` counters、`bridge.post_terminal_event` 帧、truth DB `event` 表 | 只读 GET / SQLite `mode=ro` |
| 停止链时序 | dev stdout `F20-MIRROR-DIAG evt/probe/seed`、`F20 terminal frame emitted`、`trace/*/kernel_status.jsonl` | 只读文件解析 |
| 集群树 | renderer DOM（节点 id 集合）+ IPC payload + `agents.db` 登记簿 | 探针 / DOM 查询 |
| A/B 指标 | 逐样本 `timeline.json`（marks / longtask / metrics） | 探针（F40） |
| 器械自检 | reload：`timeOrigin` + `nav_type=reload`；DOM：锚点 `querySelector` 命中 >0；注入：核侧可检索；进程：PID/端口 owner 双栈去重 | 每案前置 |

## 八、盲审 / 独立复核

- 每个闭合声明前，独立复核（GN-004 或独立叶）**不得**只看执行者摘要；必须读 `spec.md` / `checklist.md` / 变更档 / 原始证据。
- 红归因锚三件套（缺陷栈 / 日志行 / 状态快照 + 归因论证）齐备；缺一不得进绿。
- 归因二次验证：由独立视角复核「红是否来自目标缺陷」。

## 九、停手条件（任一命中 ⇒ 立即停手上报，不报产品红/绿）

1. `avail < 6144MB` 或本进程 RSS > 1GB，且无法通过降载恢复。
2. 单轮 > 5min（未获人类该轮授权）；单案 > 120s。
3. 目标实例端口段被占 / 本实例自管槽位冲突且无法隔离。
4. 共享核/桥需重启或替换（跨支线影响）——必须走协同（`cross-branch-coordination`）。
5. 观测动作未发生（器械自检不成立）⇒ `UNDECIDABLE`。
6. 写面授权未获（Q-1/Q-2）而需要写 cherry / 模块12。
7. 发现 F-1..F-8 任一被采用。
8. 同一失败类别出现 2 次 ⇒ 第三次前换手 / 重派（不重复同做法）。

## 十、已发生事故登记（纪律）

- **P0 时间墙违规（2026-11-18，W1-E5R）**：批 c16–c18 实测 **316.7s > 300s** 且未获该轮授权（该批全 invalid）。按 §4.13 v46：第一等工程事故；**该批不得作为证据**；后续复测须**跑前**取得该特定轮次授权（目标/上限/理由/清理）；不自动重试。
- 器械误用（D-T2）登记：E5 首跑 `--out` 误传（脚本不接受）；W2-E1/E2 首跑 runner 未带 `--rss-limit-mb` 触发默认 1024 `BLOCKED`；W2-E3 `--log-dir` 置于 `--` 后 → vitest 未知参数。均已按正确口径复跑，未计产品红。

## 十一、R15.5（新中层，2026-11-18；无新跑取证）

| 判据 | 证据 | 状态 |
|---|---|---|
| 全分量（`D_total`/`A_main`/`B_render`/`D_commit`/`D_DOM`/`D_abort`/`post_idle`）n=21 可复算 | `test_reports/r15_5/components_n21.{json,md}` + `analyze_e14_components.py` | **已闭合（复算）** |
| 「E14 未采全分量」前提更正 | `probe_r15_e14.py:115` + `run_e14.py:903-904` vs `aggregate():991-1058` | **已闭合（更正）** |
| `post_idle ≡ wake tick + poll2`（21/21） | `frames.jsonl` 的 `frame_emit.atMs == confirm_poll#2.t` | **已闭合** |
| T1（c03）代码级归因 | `EurekaAgentService.ts:4699-4708` + `:234-237`；`kernel_clear=62.2` vs `poll1_end=64.2` | **已闭合** |
| T2（c07）代码级归因 + 唤醒失效事实 | `:164`/`:4301-4329`/`:4500`/`:4649-4669`；`sse_idle_delay_ms` 0.04–7.2s | **已闭合** |
| T3（c16/c18）机制 | 热点 `:4419-4443`；窗内事件 24/27 vs 其余 0；相关系数 0.995 | **UNDECIDABLE（待 1 轮消融）** |
| 独立盲复算 | — | **未闭合（资源/预算；自审不算独立复核）** |
| R16 n≥21 全分量 | — | **未启动（待 Q-C）** |

**R15.5 停手判据**：人类裁决 5（复杂/不明确/≥3 轮 → 停手）。本轮 1 轮无跑取证后，T3 仍需 1 轮消融且复现条件（~20 会话风暴）风险高 ⇒ 停手汇报，不自行烧轮次。

**R15.5 写面合规**：本轮零产品代码写入、零 `public/` 写入、零共享面重启；只写 `test_reports/r15_5/**` + 本 spec 目录三件（tasks/checklist/note）。

**登记缺口（留痕，非阻塞）**：`cherry-write-surface.md` 无 R15 行；E11 实际落点 `EurekaAgentService.ts:4630-4735`（`probeKernelBusyForStop`）超出 `tasks.md §零.1` 令牌 ②/③/④ 字面范围 → 须补登记，否则后续支线按「未列名 = 不可写」判违规。

## 十二、R15.5c（新中层，2026-11-18；同栈 A/B + D_DOM 机制）

> 人类批 Q-L1 / Q-L2。**不自闭合、R16 未启动**。报告 = `test_reports/r15_5c/R15_5C_REPORT.md`。

| 判据 | 证据（独立） | 通道 | 状态 |
|---|---|---|---|
| A_clean `D_DOM p50 ≥300` ⇒ 产品路径 | `r15_5c/ab_clean_summary.*`（n=6，p50 **415.5**） | live/F40 | **已闭合（判读 PRODUCT_PATH）** |
| B_storm 复现 | `r15_5c/ab_storm_summary.*`（n=5，p50 **430.4**；Δ +14.9） | live/F40 | **已闭合（STORM_REPRODUCED）** |
| A/B 同栈可比（同 harness/输入/viewport/provider） | 两臂 `provision.json` + `case.json` + `CONTRACT.md` | live | **已闭合（comparable=true）** |
| 红先证两跑制 | `_harness/redfirst.json`（5 RED / 5 GREEN，ok=true） | 静态 | **已闭合** |
| 器械自检 4 项 | 两臂逐案 `instrument.json` / `case.json` | live | **已闭合（valid 案全 1；invalid 已列）** |
| D_DOM 机制 ≠ 二次 commit | `ddom_ablation.md §2`：`attr_seen_at_commit` 2/2 `seen`；X1/X2 无收益 | live + 插桩 | **已闭合（H1/H2 证伪）** |
| D_DOM = 同任务剩余段 + observer 投递 | `t_ui` = LT_end **20/20**，最坏 1.0ms；恒等式 `LT_dur=(commit−LT_start)+D_DOM` | live + 插桩 | **已闭合（H4 成立）** |
| 承重 file:line | `ClusterTreeTrigger.tsx:1520`、`:1590-1596`；label 布局 ~105ms（module12） | 静态 + 插桩 | **已闭合（结构）/ 逐组件占比未闭合** |
| 最小修复 + 红绿 | `fix/README.md`（F1/F2/F3 设计） | — | **未闭合（未实施）** |
| R16 门槛冻结 | `R15_5C_REPORT.md §4`（n≥21、分臂、≤6 例/实例、seq/attr 分落盘、HTML） | — | **已登记（未启动）** |

**R15.5c 写面合规**：零 `public/` 写入；共享面未重启；两臂 cleanup PASS；插桩 +29 行已还原（sha256 一致）；rules-6 变更档 `.trae/documents/20261118_模块12_DDOM二次更新探针.md` 已建。

**GN-004 观察（SOFT_BLOCK 5 项）**：已按观察逐项改口径（见 `ddom_ablation.md §9`），未宣称闭合；两处「红先证替换」已登记。

**停手**：机制已定位，但最小修复跨产品默认值/跨文件行为/module12 重建，预计再 1 轮 ⇒ 按 CONTRACT §7 停手上报；R16 不启动。

## 十三、R15.5d F2 终态扇出合并（修复中层，2026-11-18；人类批 Q-L2）

> **不自闭合、R16 未启动**。报告 = `test_reports/r15_5d/R15_5D_REPORT.md`；契约 = `test_reports/r15_5d/CONTRACT.md`；独立复核 = `test_reports/r15_5d/review/gn004.md`。

| 判据 | 证据（独立） | 通道 | 状态 |
|---|---|---|---|
| 写面登记（逐文件，s0401 判定） | `cherry-write-surface.md` R 组行；`ClusterTreeTrigger.tsx` 未改 | 静态 | **已闭合（ALLOWED）** |
| 红：`D_DOM p50 > 300`（n≥6） | `r15_5d/red/summary.*`（n=7，p50 **339.2**；双峰全保留、无 retry 同号） | live/F40 | **已闭合（RED_CONFIRMED）** |
| F2 实施：单批 setFacts / 单次 notify / 同步收敛段 | `subagentTerminal.ts:278-423`、`terminalFacts.ts:167-202`、`useClusterTerminalFacts.ts:578-626`；备份 sha256 | 静态 | **已闭合（3 文件）** |
| 绿①：`D_DOM p50 ≤ 100` | `r15_5d/green/summary.*`（n=6，p50 **199.7**，−41.1%） | live/F40 | **未闭合（199.7>100）** |
| 绿②：`D_commit` 不劣化 | red 132.8 → green 189.9；GN-004 判 **`CONFOUNDED`**（avail 6147–6385 / 6 例 resource 阻断 / 未改段 `A_main` +39% / 窗口位移） | live + 复核 | **`UNDECIDABLE(CONFOUNDED)`**（不写 PASS，不写 FAIL） |
| 绿③：语义红线（completed/unknown 不合并、过期不调小、run 门、禁降级） | 读码 + 动态 `ui_flips` 6/6 + 静态 diff | 静态 + live | **已闭合（6/6 通过）** |
| 绿④：器械自检 4 项 + null 语义 | 绿 6/6 全真；`D_DOM` 缺失 = null+reason；`post_idle` = `f02r9b_instrument_off` | live | **已闭合** |
| 回归：hook / terminal facts / ClusterTreeTrigger + typecheck | 75 + 29 + 22 = **126 tests PASS**；`typecheck:web` 仅 module12 `TS6133`（非本轮引入） | 通道 A | **已闭合（含 1 项非本轮遗留）** |
| 红先证（新判据） | `backup/red_terminalFacts_batch.log`、`backup/red_subagentTerminal_batch.log` | 通道 A | **已闭合（2 份；hook 用例为回归钉）** |
| 独立复核 | `review/gn004.md`（`CAUTION`，无 HARD_BLOCK；C 项 = `CONFOUNDED`） | 独立观察 | **已闭合（观察项 8 条已分级）** |
| 停手 / R16 | F2 未达 ≤100；继续需 F1 默认值或 F3 module12 dist（超写面） | — | **停手；R16 不启动** |

**R15.5d 写面合规**：零 `public/` 写入；主进程 / module12 / dist / `ClusterTreeTrigger.tsx` / 产品默认开关值均未改；共享面未重启；两段 live 均 cleanup PASS（五口 free、共享面 owner 不变）；`current-note.md` 未写。

**GN-004 观察处置**：CAUTION（无 HARD_BLOCK）。C 项混淆已改判 `UNDECIDABLE`；静态度量行数错误与「3 文件红先证」表述已在 `CORRECTIONS.md` 更正；契约偏差已改 `CONTRACT.md`。

**停手依据**：F2 为有界有效（−41.1%）但不充分（199.7 > 100）；进一步下降需产品默认值（F1）或 module12 dist 重建（F3），超出 Q-L2 与本轮写面 ⇒ 停手上报，R16 不启动。

## 十四、R15.5e F3（module12 label/canvas）· write-surface gate（2026-11-18）

> **F3 未实施**；报告 = `test_reports/r15_5e/R15_5E_REPORT.md`；契约 = `test_reports/r15_5e/CONTRACT.md`；独立复核 = `test_reports/r15_5e/review/gn004.md`。**不自闭合，R16 不启动。**

| 判据 | 证据（独立） | 通道 | 状态 |
|---|---|---|---|
| 写面前置：F3 承重文件 ∈ Q-2 清单？ | `topology.md §4.1` 清单不含 `view/LabelLayer.tsx` / `view/ClusterTreeCanvas.tsx` | 静态 | **GATE_REQUIRED（阻塞）** |
| 清单内是否存在等价降本？ | D1 `analysis/f3_cost.md` + GN-004 复核：Panel/CardModel 逐条评估收益≈0；未发现遗漏 | 静态 + 复核 | **已闭合（不可行）** |
| 红基线：A_clean n≥6，四值可复算 | `r15_5e/red/summary.json`（n=6；`D_DOM p50 165.65` / p95 227.22；`D_commit p50 134.0`；`D_total p50 422.65`；`post_idle=null+reason`） | live/F40 | **已闭合（红成立：165.65>100）** |
| 红基线有效性（器械/资源） | 器械 6/6；c06/c10 `BLOCKED(resource_avail_low)` 未读 0；cleanup PASS；共享面 owner 不变 | live | **已闭合（含 D-T4 限定）** |
| F3 对 `D_DOM` 的作用前提 | 本轮 6/6 label 布局落在 `D_commit`（`label_end→label_layout` 88.4–168.3ms < `commit`）；无 `commit1..4` 证据 | live + 静态 | **当前不可判定** |
| 独立复核 | `review/gn004.md`：`CAUTION`，无 HARD_BLOCK；gate 判定正确；dist 事实/口径冲突/D-T4 三项送达人类 | 独立观察 | **已闭合（观察登记）** |
| F3 实施 / 绿 / 回归 | — | — | **未进行（gate）** |
| 停手 / R16 | 双理由停手（写面 + 前提未证） | — | **停手；R16 不启动** |

**R15.5e 写面合规**：零产品代码写入（module12 src/dist、cherry、主进程均未改）；零 `public/` 写入；共享面未重启；证据只写 `test_reports/r15_5e/**`；`current-note.md` 未写。

**停手依据**：① F3 承重文件不在 Q-2 清单（checklist §九-6 / G-09）；② 现有证据不支持「label/canvas 降本 ⇒ `D_DOM` 下降」（成本落在 `D_commit`；多 commit 前提未证）。⇒ 停手上报，不叠加 F1/F4，不启动 R16。


---

## 十五、R15.5f D_DOM 追平 R13.5（2026-11-19；**停手上报**）
> 报告 = `test_reports/r15_5f/R15_5F_REPORT.md`。不自闭合；R16 未启动。

| 判据 | 证据（独立） | 通道 | 状态 |
|---|---|---|---|
| 逐项基线表（R13.5 vs R15.5e vs 本轮） | `r15_5f/CONTRACT.md §1.1`；R15.5e 分量由 `r15_5e/arms/clean/aggregate.json` 逐样本复算（A_main 125.2 / B_render 294.2） | 静态 | **已闭合** |
| P2 opt-in 分段探针（commit1..N / MO / facts / DOM / longtask） | `_harness/probe_r155c.py`（`--r155f-seg` / `--r155f-prof`）；`selftest_r155f_seg.json`（RED 6 / GREEN 2，`all_ok`） | 通道 A | **已闭合（探针）** |
| A_clean ≥5 valid 分段样本 | RUN1 6 valid（seg）；RUN3 5 valid（seg+prof）；RUN4 3+4；RUN5 4（instance3） | live/F40 | **已闭合（样本）** |
| 红归因锚（每段 file:line/log/状态） | `analysis/run3_ancestry.md`：**75.8–99.3% 在窗口内一次 React render（`runWithFiberInDEV → beginWork`）**；入口 c01=`performWorkUntilDeadline` 79.8%、其余 4 例 `PRSIM` 53.6–62.0%（GN-004 复核）；`analysis/seg_run1.md`：终态属性写早于 commit **5/6**（c01 无） | live + raw profile | **部分闭合（二次 render 主体）+ 入口 UNDECIDABLE** |
| 修复：最小、先红后绿、A_clean 同输入复测 | `20261119_模块12_相机bailout实验开关.md`；RUN4 A/B `D_DOM` 186.5→140.9 | live/F40 | **部分有效（未绿）** |
| G-D 总门 `D_total p50 < 352.1` | RUN5 无离群样本 342.3 / 358.4；n=4 p50 483.4（A_main 离群） | live/F40 | **未达成** |
| 分量不异常（D_DOM/A_main/B_render/D_commit） | RUN4/RUN5 表；`t_ui→paint` 未掩盖（RUN4 ON 反升 298.1） | live | **D_DOM 仍 >100；A_main 离群** |
| 写面合规 | `public/` 0；共享面只读；`ClusterTreeCanvas.tsx` 1 文件（默认 OFF，**清单外，已上报**）；证据只写 `r15_5f/**` | 静态 + live | **偏离已登记（待人类批准）** |
| R16 门槛 | 未满足（D_DOM>100、n<21、未全分量分臂） | — | **R16 不启动** |
| 独立复核 | `r15_5f/review/gn004.md`：`SOFT_BLOCK`，无 HARD_BLOCK；数值复算一致；已吸收 5 项更正（归因具名链降级 / 5-6 属性写 / accounted 效力 / current-note / 写面偏离） | 独立观察 | **已回填（观察为输入，非闭合前提）** |

---

## 十六、R15.5g 收口 + R16（2026-11-19；A 通知去重 / B nplus 默认 ON；**R16 BLOCKED**）
> 报告 = `test_reports/r15_5g/R15_5G_REPORT.md`（+ HTML）；契约 = `test_reports/r15_5g/CONTRACT.md`。不自闭合；`current-note.md` 未写。

| 判据 | 证据（独立） | 通道 | 状态 |
|---|---|---|---|
| 写面追认 `ClusterTreeCanvas.tsx` | `r15-topology §4.1/§4.1a`；`cherry-write-surface` 行 S | 静态 | **已闭合（人类裁决落实）** |
| A 红先证（投影同态不 notify） | `r15_5g/redfirst/A/r155g-A-red/`（FAIL 2/52；received 含 running/settling） | 通道 A | **已闭合（RED 可归因）** |
| A 绿 | `r15_5g/green/A2/r155g-A-green2/`（PASS 52/52） | 通道 A | **已闭合（GREEN）** |
| B 红先证（缺省 ON） | `r15_5g/redfirst/B/r155g-B-red/`（FAIL 2/4；`expected false to be true`） | 通道 A | **已闭合（RED 可归因）** |
| B 绿 | `r15_5g/green/B/r155g-B-green/`（PASS 4/4） | 通道 A | **已闭合（GREEN）** |
| 回归 / 类型 | `green/m12_b1/`、`green/m12_b2/`、`green/m12_typecheck/` | 通道 A | **已闭合（PASS）** |
| C 红先证（订阅选择器化） | `r15_5g/redfirst/C/r155g-C-red/`（FAIL：无关通知 renders 1→2） | 通道 A | **已闭合（RED 可归因）** |
| C 绿 | `r15_5g/green/C/r155g-C-green/`（PASS 15/15） | 通道 A | **已闭合（GREEN）** |
| live A/B（RUN6）· clean | offset 67；A+B+C n=7：`D_DOM p50 131.2` / `D_commit 127.8` / `A_main 121.5` / `B_render 259.5` / `D_total p50 424.7` | live/F40 | **D_DOM≤60 未达；D_total<352.1 未达** |
| live A/B（RUN6）· storm | A+B+C n=5，仪器 ON：`D_DOM p50 140.8` / `D_commit 140.8` / `A_main 152.5` / `B_render 269.4` / `D_total p50 419.9` / `post_idle p95 70.4` | live/F40 | **D_DOM≤60 未达；D_total<352.1 未达；post_idle PASS** |
| 逐级效果 | clean：A+B 强制 OFF `D_DOM 160.6` → A+B 默认 ON `147.25`（B −13.35）→ A+B+C `131.2`（C −16.05） | live/F40 | **有界有效，不充分** |
| 资源清场 | clean / storm cleanup 均 PASS；五口 free；共享 owner 不变；residue=[] | live | **已闭合（清场）** |
| G-D `D_total p50 < 352.1` | clean 424.7 / storm 419.9；clean 2/7 例达标（325.2/339.3） | live/F40 | **未达成** |
| C（订阅收窄） | 条件（A+B 后 D_DOM>60）已满足；已实施并复测 | live/F40 | **已实施** |
| R16（n≥21 / 7 分量 / 分臂 / ≤6 例/实例 / post_idle p95≤100） | 未启动（A+B+C 未达 D_total 门槛） | — | **未启动（门槛）** |
| 独立复核 | 未拉起（资源/时序）；A/B/C 证据可供后续 GN-004 | 独立观察 | **未进行（显式）** |
