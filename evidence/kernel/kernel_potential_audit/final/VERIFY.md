# 独立复核意见与处置（VERIFY）

> 复核叶：`ses_e112c9d57ffeKpcCH2WduCJRGB`（`general`，只读、离线复算、无 live、未改产品与汇总文件）。
> 复核原文：`final/VERIFY_leaf.md`（逐项复算、错误清单、复算命令）。
> 复核对象：`final/metrics.json`、`final/gaps.json`（以及其引用的 wave1/wave2 原始证据）。
> 结论：首轮 **FAIL 6 项 / PASS 1 项**；发现 1 条明确数值错误、1 条协同声明自相矛盾、若干选择性呈现。**未发现核心数字无法溯源**。

---

## 1. 复核范围与方法

- 复核叶未采信汇总表结论，回到 `summary.json`、`raw/B3_*.jsonl`、`B8_*.jsonl`、A1 `probe4.json`、A2 `run_baseline2/run_globalfan50/result.json`、`b1/b2/b4*/c1/c1b/c2/b3_offline` 等原始文件逐项复算。
- 时间墙：单步 ≤30s、整轮 ≤300s；全部一次性读取 + 本地统计，无长轮询、无 spawn。
- 其自述的未闭合项：G09/G05 的部分证据不在其必读输入内；G07 与 R15 E7b 是否同契约文件族；`near_zero` 阈值未声明。

---

## 2. 逐项判定与处置

| 复核项 | 首轮判定 | 复核发现 | 处置 | 状态 |
|---|---|---|---|---|
| A · T1 数值一致性 | **FAIL** | 9 格中 8 格可逐字复现；B7 行用 `by_op.create` 子集，却引用 `summary#cells.B7` 聚合 evidence | `metrics.json` B7 改为聚合值（118.617/213.649 → 58.663/139.782，Δ−59.95/−73.87），并新增 `by_op` 给 create/prompt 子集；报告注明 | 已修正 |
| B · 首 token / 账本 | **PASS**（1 处口径瑕疵） | 927.41 / 0.04 可复现；`160/160`、`53/53 max 8167ms` 均支持；`near_zero=21` 与 ≤1ms 实测 20 不符、阈值未声明 | 阈值改为 ≤1.0ms，`near_zero=20`，并写入 `near_zero_threshold_ms` | 已修正 |
| C · T3 逐数字溯源 | **FAIL** | ① 默认 arm 中 s2 是 `UNDECIDABLE/stall_no_progress`，不是「3/3 截断」；② 定向体 N=103 是 **374B**（373 来自 n=1/10）；③ 读模型区间 0.098–0.809ms（0.809 冷样本被剔除）；④ rebuild_all 有 241.5 与 304.6 两跑 | ① 改为「live 2/3 直接观测 + 1/3 仅账本可判（账本口径 3/3）」，并写明依据；② 374B；③ 给全区间并注明冷/热；④ 两跑并列。其余数字（424.5/1906.6/2248、566–628、1.47–3.17、8.429/4842、16.22、6.33、220.92、3617.6、46/59.4/67.0）判 PASS | 已修正 |
| D · 缺口台账 | **FAIL** | 计数自洽、32 卡全覆盖；G02 的量化依据有 1/3 错误；G18 同时计入 `product_gaps_total` 与 `U02`，属双计 | G02 依据修正并保留 P0（理由 = 任务必败；env 落点列为 U06 未决）；G18 移出产品缺口，单列 `undecidable_gaps`；product_gaps_total 改为 **18**（P0 3 / P1 8 / P2 7） | 已修正 |
| E · R15 冲突声明 | **FAIL** | 「除 G02/G05 外全部重叠」无法用 §零.1 令牌表支撑；若以 W1 叶级写面（E7 的 `session/**`）为准，则 G02 也重叠，例外只剩 G05；builtin_tools 的三条 gap 与汇总组表结论相反 | 重写 `r15_coordination_summary`：明确以 W1 任务表叶级写面为准；例外名单改为**仅 G05**；G02/G08/G11/G17 的冲突表述统一为 `session/**` 串行；G07 与 E7b 同族性标 UNDECIDABLE | 已修正 |
| F · 可回溯性 | **FAIL** | G09「231 行」与 G05「10–14 条流」的证据不在复核必读清单；G01 impact 的 0.58s 与 7.58s 存在文本歧义 | 补精确证据路径（`ledger_report.json#aep_lease_state_hist`、`prod_shared_snapshot.json`）；G01 改为「t=0→7.58s 内累计 123 个去重端口（16.22/s）」 | 已修正 |
| G · 方法论 | **FAIL** | UNDECIDABLE 被写成红（G02）；B3 标「不可比」却仍展示 Δ；G14「200×」用热样本 + 单次 rebuild | G02 修正；B3 行加 `delta_suppressed=true`，报告不展示其 Δ 结论；G14 给区间、冷/热与两跑，并把「≈200×」标明为上界式口径 | 已修正 |

---

## 3. 复核错误清单（E1–E10）与去向

| # | 严重度 | 错误 | 处置 | 状态 |
|---|---|---|---|---|
| E1 | 高 | G02/T3-G2 称默认 arm「3/3 截断」 | 改为「live 2/3 + 账本 1/3」；保留账本口径 0% 达成 | 已修正 |
| E2 | 高 | R15 冲突声明夸大 / 自相矛盾 | 重写为「仅 G05 不重叠」；统一 `session/**` 表述 | 已修正 |
| E3 | 高 | G01「0.58s → 123 端口」歧义 | 改为 7.58s（与 raw 的 t=0→7.58s 一致） | 已修正 |
| E4 | 中 | B7 聚合 vs create 子集 | 聚合为主 + `by_op` 子集 | 已修正 |
| E5 | 中 | G18 双计 | 移出产品缺口，单列 UNDECIDABLE | 已修正 |
| E6 | 低 | T3-B02「373B」 | 改 374B（N=103） | 已修正 |
| E7 | 低 | G14 区间剔除冷样本、rebuild 单次 | 给 0.098–0.809ms、冷/热中位、两次 rebuild | 已修正 |
| E8 | 低 | `near_zero` 阈值未声明 | 阈值 ≤1ms，值 20 | 已修正 |
| E9 | 低 | 不可比行仍展示 Δ | B3 `delta_suppressed=true`，报告不展示其 Δ 结论 | 已修正 |
| E10 | 低 | 两个 `findings.json` 共用 A-01..A-11 | 汇总用 ES-/CR- 前缀；在 `gaps.json.meta.naming_note` 登记；建议源头加命名空间 | 已登记（源头未改，属 wave2 证据域） |

---

## 4. 保留意见（复核与本报告仍存的分歧）

1. **G02 仍为 P0。** 复核建议「保留 P0 但改理由，或明确 env 注入落点后维持」。本报告采纳前者：P0 的理由是**任务必败 + 账本 0% 达成**，而非「无未决前置」；env 注入唯一落点仍列 U06。若按严格「P0 必须无未决前置」口径，G02 可降为 P1-0（最先做的 P1），但这不改变路线顺序。
2. **G06/G07 不合并。** 复核同意「代码 vs 契约」分属两层；本报告保留两条，并在 G06 前提写死「G07 未解除不得实施」。
3. **G18 不再计入 18 条。** 复核认为 UNDECIDABLE 不应与已判定缺口同计；本报告采纳，单列为 `undecidable_gaps`，并在 T3 中「不计入合计」。
4. **G14 的「≈200×」仍是上界式口径。** 已加注「热中位 0.144ms、冷样本 0.809ms、体积 11.5×」；若要对内做主结论，建议改用「≈200×（热）/ ≈130×（含冷）」或直接给区间。
5. **B7 的「已兑现」应按 op 读。** 聚合 −50.5%，create −38.7%、prompt −72.3%；桥建会话残差 46ms 未归因，不能把聚合差全算作桥的进步。

---

## 5. 复核后仍未闭合的事项

- G09 的 231 行与 G05 的 10–14 条流：本报告已补精确路径（`ledger_report.json`、`prod_shared_snapshot.json`）；**复核叶当时未读**，不等于数据不成立。
- G07 与 R15 E7b 是否同契约文件族：UNDECIDABLE（`tasks.md` 只列 `truth_hot_contract` / `execution_contract`，未列 `architecture_contract@1`）。
- `near_zero` 的物理阈值（1ms 还是 15ms）没有产品定义；本报告采用 1ms 作为「几乎同刻」的保守阈值，并显式记录。
- 复核叶未做 live、未启动实例；凡需运行产品才能判定的项（前端增量渲染、端到端 ttft、桥 delta 落点）仍为 UNDECIDABLE，未写成红绿。

---

## 6. 结论

- 复核**没有推翻**报告的三条主结论（兑现集中在终态/主链路；剩余潜力集中在可靠性/能力/读面；缺陷以 G01/G02/G03 为 P0）。
- 复核**修正了** 1 条数值依据（G02）、1 条协同声明（R15 写面）、1 条双计（G18）与若干口径/区间问题。
- 复核**未发现**核心数字无法溯源；所有对外数字现在都能落到具体文件与字段（见 `REPORT.md §6`、`final/metrics.json`、`final/gaps.json`）。
- 本报告对复核意见的处置即本节；**保留分歧**已在 §4 明示，未静默吸收。

---

## 7. 第二轮复核（同一复核叶，仅看修正）

复核叶：`ses_e112c9d57ffeKpcCH2WduCJRGB`（续接，未新建）。原文：`final/VERIFY_leaf_round2.md`。
结果：**E1–E10 = 10 PASS / 0 FAIL**；未发现新增的不可溯源数字，未发现把 UNDECIDABLE 写绿或把估算写实的新句子；判定「修正到位，可签」。

### 7.1 四条表述级问题与处置

| # | 问题 | 处置 | 状态 |
|---|---|---|---|
| R1 | 「已兑现」口径把 B9（部分可比 21/30、9 例投递丢失）并入主结论 | 改为「完全可比的 4 格（B1/B4/B6/B7）+ B9（部分可比）」；主结论仍只列终态/建会话/消息读 | 已修正 |
| R2 | T3-G3 公式 597−2≈595 未标 597 的来源 | 补「597=桥 4 样本 565.9/584.2/610.4/628.5 中位」 | 已修正 |
| R3 | §5 称 G02「依赖已解除」，与 §7.3 的 U06（env 落点未决）有张力 | 改为「逻辑依赖已解除；env 注入落点仍待定（U06），可先改默认值」 | 已修正 |
| R4 | G09 在 gaps 写「两库 4/3」、报告写「4/4、3/3」 | 统一为「两库分别 4/4、3/3（active/total），0 released」 | 已修正 |

### 7.2 复核叶的自我更正

首轮 F2「`ledger_report.json` 无 active 计数」为复核方假阴性（打印截断）。第二轮已核 `aep_lease_state_hist={"active":231}`，该条撤回。⇒ G09 的「231/231」证据成立。

### 7.3 第二轮结论

- E1–E10 全部 PASS；v1.0 时 18 条 / P0 3 / P1 8 / P2 7 / G18 单列 / 仅 G05 例外，在 MD 与 HTML 双向一致；32 卡覆盖自洽。v1.1 已扩为 28 条（P0 3/P1 10/P2 15），见 §9。
- 新数字（597/374/0.098–0.809/241.5–304.6/7.58/2/3+1/3）均可溯源。
- **可签「修正到位」**。保留分歧仍以 §4 为准（G02 的 P0 理由、G14 的 200× 上界式口径）。

---

## 8. GN-004 独立复核（CAUTION + 局部 HARD 1 条）与逐条处置

> GN-004 返回：**CAUTION；局部 HARD 1 条**（H1：A-2/A-3 事实与 E14 证据矛盾）。以下为改前/改后指针；未改产品代码、未跑 live。

| 项 | 级别 | 改前 | 改后 | 落点 |
|---|---|---|---|---|
| **H1** | HARD | 多处把 A-2/A-3 写成『待补跑』并把 G01 写成前置（改前） | 「A-2/A-3 已于 **16:28** 以独立栈复测 **n=21** 并 **FAIL**（A-2 `branch=fast` 0/21、canonical 累计 42、21/21 镜像清 busy、`historicalSuppressed=0`；A-3 p95 **196ms**）；G01 影响观测稳定性，但不是该次复测的阻塞项」；并加「R15 `tasks.md:114` 残留旧文案，建议邻居更正」 | `REPORT.md` P0-2/§8；`README.md §6`；`REPORT.html` P0-2/§7.4；`gaps.json.r15_coordination_summary.a2a3_e14` |
| **C1** | CAUTION | B4 结论未标样本选择 | B4 行加「仅基于已送达的 **21/53** 样本（存活样本选择）」；结论行同步 | `REPORT.md §2`；`REPORT.html` T1 表；`metrics.json` B4 note |
| **C2** | CAUTION | `comparable_rows` 含 B2；B9 归类不清 | `comparable_rows=[B1,B4,B6,B7]`；`partial_comparable_rows=[B9]`；`noise_rows=[B2]`；`non_comparable_rows=[B3,B5,B8]`；B2 标「噪声级，不计入已兑现头条」 | `metrics.json.t1`；`build_metrics.py` |
| **C3** | CAUTION | B5/B8 仅有 Δ 无抑制标记 | B5/B8 加 `delta_suppressed: true`（与 B3 一致），防机器消费者误用 | `metrics.json.t1.rows`；`build_metrics.py` |
| **C4** | CAUTION | G6 旧写法用单一『约等于首 token』值 | 并列两值：**回收后 2232.5ms（p50 差口径 2657−424.5）**；**理论下界 1873.5ms（p50 ttft）**；删除单一『约等于首 token』表述 | `metrics.json T3-G6`；`REPORT.md §4`；`REPORT.html` T3 表 + 瀑布图 |
| **C5** | CAUTION | 旧写法把两个 160 并列，易被读成事件行相等 | 改为「被 prompt 的 **160** 个会话全部有 terminal（事件行 **180:180**、**0 孤儿**）」 | `metrics.json.corrections`；`REPORT.md`；`REPORT.html`；`gaps.json G01/N2`；`README.md` |
| **C6** | CAUTION | 「产品零改动：modules/** 20:00 后无写入」过宽 | 限定为「**审计对象源码（`模块i/session/`、`模块0` 适配层）零改动**」；说明 `modules/` 下运行时 `data/` 与他支线（模块12/13）有活动，不属本审计改动 | `REPORT.md §1`；`REPORT.html` 副标题/页脚；`README.md` 性质 |
| **C7** | CAUTION | 图例「空心=UNDECIDABLE」无实例；图 1 斜纹与「斜纹=估算」冲突 | 去掉空心图例（G18 单列不给条形）；图 1 的 R15 写面改为**浅色实底 + 虚线框**，并注明「不是估算斜纹」 | `REPORT.html` 顶部图例 / 架构图 / T3 图注；`README.md §4` |
| **O1** | 观察 | `redfirst.json` 18 条 RED 同模板 | 已在 `REPORT.md §6` 登记：「18 条 RED 共用 `negative latency` 断言模板，只能证明探针能红；区分力来自 selfcheck 与波 2 专项红先证」 | `REPORT.md §6` |
| **O2** | 观察 | VERIFY 缺 GN-004 处置 | 本节即处置；H1/C1–C7 均有改前/改后指针 | 本文件 |

### 8.1 验收自查

- 全文检索：除「R15 `tasks.md:114` 残留」这一条**引述邻居旧文案**外，本包不再出现与 E14 相反的断言（H1 已改）。
- `metrics.json` / `gaps.json`：UTF-8 JSON 合法；v1.0 时 `gaps` 18 条（P0 3 / P1 8 / P2 7）、`coverage.missing=[]`；v1.1 为 28 条（P0 3/P1 10/P2 15）、42 卡。
- `REPORT.html`：单文件、无外链、无 CDN、无外部字体；禁用 JS 时表格仍完整可读。
- 未改产品代码、未跑 live；R15 文件未改。

---

## 9. v1.1 增量合并说明（波 4 + D1–D5）

- **范围**：v1.1 = v1.0 + 第 4 波静态覆盖补齐（12 张 W4 卡（新增 10 / 并入 2）+ D1–D5）。
- **证据来源**：`wave4_coverage/ADDENDUM.md` + `addendum_gaps.json` + `REPORT_DELTA.md`；其中 12 张卡由波 4 中层与 2 叶（`ses_e10c51d96ffeLG3bVdjxmkJUNa` / `ses_e10be4168ffe0z7KG2SzpbWomM`）只读静态定位，并由该中层独立回读源码复核关键判据。
- **本文件 §1–§8 的效力**：仍是 **v1.0 的独立复核记录**（含首轮 FAIL 6 / 第二轮 10 PASS），不因 v1.1 合并而改写。
- **未重跑**：v1.1 未新增本复核叶的独立复算，也未跑 live；W4-12 仍为 UNDECIDABLE，W4-01/05 的量级仍有 UNKNOWN。
- **一致性处理**：v1.1 已在 `REPORT.md` / `REPORT.html` / `metrics.json` / `gaps.json` / `README.md` 统一为 28 条（P0 3 / P1 10 / P2 15）、覆盖 6/1/1、D1 删除 G02 固定上限、G08 改为「已裁决，需能力面设计」。
- **残留**：R15 `tasks.md:114/:119` 的旧状态文案仍未由本包改动（提示邻居更正）；`current-note` 已有 2026-11-18 段（D5 已落盘），但其审计计数仍为 v1.0 的 18 条，建议 closeout 同步为 v1.1 的 28 条。

---

## 10. v1.2 口径更正说明（B4/B8/D_total）

- **触发**：人类质疑「旧核终止 2.2s / 工具 14s」；复核后确认是**标注与口径错误**，不是新测量推翻旧测量。
- **B4**：B4 是**自然回合完成**（prompt→idle，含模型生成），不是终止/停止。2239.7ms 是 **2026-11-18 18:32 窗口**历史值；同臂 11-19 复测 **0.92–1.18s**（四格真实/最小 config × 有/无 warmup，无一落在 2239.7±10%），provider 同窗 TTFT 715ms / total 742ms。**跨窗 −65.7% 撤回**；同窗内核侧旧核 0.92s vs 新核 0.69s ≈25%（待 UI 确认）。
- **B8**：B8 是**5 轮串行工具任务总时长**，不是单次工具调用：旧核 eureka 14.6–19.3s / bare 8.2–11.3s / 新核 8.4s；单轮中位 eureka ~3s / 新核 ~0.95s。
- **D_total**：终止必须按 F34 `D_total`（点击停止→渲染层 settled）；当前没有人类轴心 D_total，**UNDECIDABLE(pending wave5b)**；wave5b S1 `BLOCKED(resource_avail_low; 6049.6MB<6144)`、S2 未尝试、0/189。**不得用 B9（abort→terminal）冒充。**
- **证据**：`wave5a_clock/reconcile/README.md`、`wave5a_clock/raw/leafB.json`、`wave5a_clock/raw/_leafA/samples_tools-*.jsonl`、`wave5b_humanaxis/SUMMARY.md`。
- **性质**：本更正为口径/标注修正，未新增 live；§1–§9 的 v1.0 复核记录与 v1.1 增量说明保持不变。

---

## 11. v1.3 合并说明（人类轴心 + G20）

- **新增人类轴心 UI 测量**：S1 旧核 H1 1914.4 / H2 2165.0 / H4 1602.0；S2 新核 H4 1068.9（−533.1ms）；S2 H1/H2 `BLOCKED(renderer_event_contract_mismatch)`，n=0（不得写 0）。
- **新增 P0 G20（契约错配）**：prokaryon `part.text`/`message.assistant` 未被桥 `DELTA_EVENT_TYPES`（`u0_http_bridge.py:2843-2848`）与主进程 `TYPE_MAPPERS`（`EurekaAgentService.ts:785-813`）识别 → assistant block `unknown`、`.message-assistant=0`；核侧 user+1/assistant+1 已完成；`session.idle` 后不重取 GetHistory。
- **F34 对照**：S1 H4 1.6s vs F34 ~0.35s = `UNDECIDABLE(instance/predicate差异，待分解)`，不得说谁错。
- **计数**：29 条（P0 4 / P1 10 / P2 15）；类型 8/3/8/4/5/1；未判定项 21（declared == length）。
- **证据**：`wave5b_humanaxis/s1_scale/summary.json`、`s2_scale/summary.json`、`s2_scale_fixed/{summary.json,binding_fix.md}`。
- **性质**：静态合并 + 既有 live 证据引用；本复核叶未重跑 S1/S2。§1–§10 为历史记录，保留不改写。

