# R15.5b · 全局杠杆定位报告（先定位，不修尾）

> 角色：**R15.5b 新中层**（group lead）。本文件**不自闭合、不改产品/public/current-note、不宣称 R15 闭合**。
> 纪律：G0（Zero/lelouch，中层参照）→ `popper-sword` → `popper-sword-coding`；先布探针后判定；红归因锚三件套；探测候选不写成结论。
> 数据：**只读 + 既有证据复算**（`test_reports/r15/w1/e14/cases/*/case.json`、`test_reports/f34/r13_5c/**`、`test_reports/f34/r14_5/forensics/ANSWER.md`）。**未跑新 live、未启 dev、未跑 E4b、未按名杀进程。**
> 复算：`python test_reports/r15_5b/analyze_leverage.py` → `test_reports/r15_5b/leverage_ledger.json`

---

## 0. 结论先行（一句话）

**B_render/D_DOM 的 300ms 不是主进程停止链（A_main 已平）、不是测量定义（分量口径一致且逐样本恒等成立）、也不是被 E14 污染凭空放大出来的 —— 它是渲染器侧 `commit→DOM`（D_DOM）的系统性延迟：D_total 的 p50 回归里 D_DOM 单项贡献 ≈ +323ms，D_commit 持平、A_main 仅 +22ms。因此最该先动的唯一杠杆 = D_DOM（commit→DOM 的“二次更新/terminal 属性落地”路径），而不是 post_idle 的 4 个尾。**

但“360 是产品回归还是 E14 污染/仪器放大”的**精确切分**用现有数据**不能干净判定** = `UNDECIDABLE`：R14.5（较干净的近代栈）已有 D_DOM 260，说明**大头是真实的渲染器侧成本**；E14 的 29 会话风暴/仪器把 260→359 再抬 ≈ +99ms。R13.5 的 36→260 这一段需要“同栈干净臂拉 A/B”，本轮**不跑**（止损 + 不烧轮次），见 §3 最小实验。

---

## 1. 可比性审计（R13.5 / R14.5 / R15 E14）

### 1.1 分量定义：**同口径（不是数字来源纠结点）**

| 分量 | 定义（三 campaign 一致） | 出处 |
|---|---|---|
| D_total | `t_ui − t_decide` | R13.5c `contract.md`；R14.5 `ANSWER §5.3`；R15 `probe_r15_e5/e14` |
| A_main | `t_frame_emit − t_decide` | 同上 |
| B_render | `t_ui − t_frame_emit` | 同上 |
| D_commit | `t_commit − t_store_post` | 同上 |
| D_DOM | `t_ui − t_commit` | 同上 |
| D_abort | `t_kernel − t_decide` | 同上 |

- **逐样本 telescoping 恒等在本轮复算成立**：`D_total = A_main + B_render`（E14 21/21 `identity_resid ≈ 0`；R14.5 自报 18/18 `abs_err=0`）。
- ⇒ “口径/测量本身造出 300ms”**不成立**。D_DOM 是真实时间戳差，不是 p50 相加伪影（不把不同样本的 p50 相加）。

### 1.2 不可比项（必须显式列出，禁止跨轮相减当结论）

| 维度 | R13.5c | R14.5 | R15 E14 | 可比性 |
|---|---|---|---|---|
| 实例/栈 | dev-51 | dev-61 | dev-64（测试核 23334 / 桥 8772） | **不同栈** |
| 共享核 owner | 旧 | 23336 oid 24320 | 23336 oid 24320（只读 attach） | 跨轮 owner 曾漂移（R14 dev-60=29576） |
| 实例洁净度 | **干净**（少会话） | 较干净（资源 11.8–12.5GB；但 474×kernel_eof） | **29 会话 + SSE≈52 evt/s + `EUREKA_F02R9B_INSTRUMENT=1`** | **不可混算**（D-T3/D-T2） |
| 仪器 | 无 longtask 采集（“long task 未采集”） | 有 longtask（127–448ms） | 有 longtask（全 21 案 n≥16，max 422–814ms）+ 新 trace/aggregate | 器械不同代 |
| UI 代码 | R13.5 版 | R14.5 版 | R15 W2（身份/状态/**terminal facts**） | **UI 版本不同** |
| 样本臂/轮次 | n=21 SET-A | n=18 valid（21 attempted, 3 invalid D-T2） | n=21 valid（**53 attempted / 32 invalid**） | 有效性筛选不同 |
| 是否可配对 | — | — | — | **跨 campaign 只作方向对照** |

> 结论：**分量数“是什么”可比（定义+恒等成立）；但“为什么这么大”的幅度归因跨轮不可直接相减**。

---

## 2. 全局杠杆矩阵（用现有 trace 做阶段账本，不靠猜）

### 2.1 阶段账本（E14 n=21，逐样本 telescoping）

| 层 | p50 (ms) | 占 D_total p50 | 出处 |
|---|---:|:--:|---|
| **D_total** | 646.5 | 100% | `leverage_ledger.json` |
| └ A_main | 141.2 | 21.8% | 同上 |
| └ B_render | 492.1 | 76.1% | 同上 |
| 　　└ D_commit | 129.6 | 20.0% | 同上 |
| 　　└ **D_DOM** | **359.5** | **55.6%** | 同上 |
| 　　└ (B_render − D_commit − D_DOM) | **3.4** | 0.5% | 复算（frame→store 余量） |
| post_idle（A_main 内子段） | 65.0 | 10.1% | `components_n21` |

> **B_render ≈ D_commit + D_DOM(+3.4ms)**：B_render 的构成几乎全在 D_commit 与 D_DOM 两项。

### 2.2 回归增量分解（vs R13.5c，逐分量方向）

| 分量 | R13.5c | R14.5 | R15 E14 | R13.5→R15 增量 | 读法 |
|---|---:|---:|---:|---:|---|
| D_total | 352.1 | 1192.4 | 646.5 | — | p50 相加有伪影，看方向 |
| A_main | 118.9 | 887.3 | 141.2 | **+22.3** | 平（R14.5 的大头已被 R15 修掉） |
| B_render | 190.6 | 357.8 | 492.1 | **+301.5** | 恶化主体 |
| └ D_commit | 132.2 | 99.4 | 129.6 | **−2.6** | **持平** |
| └ **D_DOM** | 36.0 | 260.0 | 359.5 | **+323.5** | **几乎 = 全部回归** |

**判定（高置信）**：`B_render/D_DOM` 的 300ms ≈ D_DOM 单项 36→359；D_commit 持平；A_main 已接近基线。**故“继续修 post_idle 4 尾”是在 65/646.5≈10% 的子项里打转。**

### 2.3 六面量化（对“D_total 回归”的贡献；口径 = 以现有证据可界定者计入，否则标 UNDECIDABLE）

| # | 面 | 现有证据 | 对 D_total p50 回归的贡献 | 判定 |
|---|---|---|---:|---|
| 1 | **测量/夹具** | 定义一致 + 逐样本恒等 0 + commit mark 语义一致（R13.5c 与 E14 的 commit 均在 render_end/label_layout 之后） | **≈0**（非伪影） | 排除“测量造出 300ms” |
| 2 | **实例污染** | 29 会话 / SSE 52/s / instrument=1；R14.5（较干净近代栈）D_DOM=260 vs E14=359 | **≈ +99 属污染/仪器可解释量**（260→359）；36→260 不可由本面解释 | 部分可归因（D-T3/D-T2） |
| 3 | **R15 UI/W2（terminal facts）** | R14.5（**W2 之前**）已 D_DOM=260 ⇒ W2 非起源；W2 改 terminal facts 可能调制“commit→DOM 二次更新” | **UNDECIDABLE**（可能调制，非起源） | 候选，待消融 |
| 4 | **桥/事件风暴** | 15 影响 A_main（post_idle/mirror），R15 已把 post_idle 852→65 | **≤ +22（A_main 残差）** | 对 D_DOM≈0（渲染器侧） |
| 5 | **核/适配** | kernel_clear 只推高 A_main 的 p95 尾（c07 444.5 / c26 356.5 / c11 446.5）；D_abort 平 | **p50≈0；p95 尾贡献** | 只影响 p95 尾 |
| 6 | **样本选择** | R13.5 n=21 干净；R14.5 n=18 valid；R15 n=21 valid（32/53 invalid 被排除） | **UNKNOWN（低—中）** | 不能排除偏置 |

> 一句话矩阵：**D_DOM 是真账（面 1 排除伪影；面 4/5 对 D_DOM≈0）；它的绝对量分为“真实渲染器侧成本”与“E14 污染/仪器放大 +99”两块，其中 R13.5 的 36 vs 近代栈 260 的差额无干净臂可判 = UNDECIDABLE。**

### 2.4 D_DOM 的关键结构事实（决定“这是不是产品常数”）

- **同实例内并非恒定**：同一 E14 污染实例里，**19/21 案 D_DOM∈[268,562]，但 c03=36.3、c20=71.2**（≈R13.5 水平）。⇒ **D_DOM=360 不是硬常数**，是可回落到 ~36–71 的**时序/调度量**。
- **与 E14 全样本 longtask 聚合不线性相关**：`D_DOM~lt_max r=0.38、~lt_sum r=0.07、~lt_n r=−0.16`（`leverage_ledger.json.correlations_valid`）。⇒ **不能**把 D_DOM 简化为“被任意一个大 long task 卡住”；且全样本 longtask 统计覆盖整段 66s（非仅停止窗），故不能用它做精确窗内归因。
- **真实成因的已证锚**：R14.5 在自身干净条件已证“**覆盖 commit→flip 的 renderer long task（127–448ms）**”；R13.5c 早已把“**D_DOM 二次 commit 精确触发**”标为 `UNDECIDABLE(seq=null 无 trace/longtask/observer)`。⇒ 与“**commit 后有一次延迟的 terminal 属性落地（二次更新）**”一致，但**精确机制仍 UNDECIDABLE**（不得写成结论）。

---

## 3. 最关键的 A/B

### 3.1 同栈回放 R13.5 旧 UI/旧桥：`UNDECIDABLE`（不伪归因）

- **不可行**：回放 R13.5 旧 UI 需要回退产品代码（`cherry`/模块12 的 R14/R15 改动）——被“不改产品”与 §4.2.1 逐文件写面禁止；且 R13.5/R14.5/R15 属不同栈/不同 owner（跨轮不可配对）。
- ⇒ **“R13.5→R14.5 的 36→260 是否产品回归”本轮判 `UNDECIDABLE`**，不装作能回答。

### 3.2 可用的**方向性** A/B（既有数据：较干净近代栈 R14.5 vs 污染栈 R15 E14）

| 指标 | R14.5（较干净近代栈） | R15 E14（29 会话+仪器） | Δ | 读法 |
|---|---:|---:|---:|---|
| D_DOM | 260.0 | 359.5 | **+99.5（+38%）** | 污染/仪器可解释的放大 |
| B_render | 357.8 | 492.1 | +134.3 | 同上 |
| A_main | 887.3 | 141.2 | **−746（R15 修好）** | 停止链已改善 |
| D_commit | 99.4 | 129.6 | +30 | 基本持平 |

- **回答**：D_DOM 的“大”在**较干净**的 R14.5 已存在（260）⇒ **≥大头是真实渲染器侧成本，不是 E14 凭空造的**；E14 污染/仪器**再抬 +99（260→359）**。**产品回归 vs 夹具放大 = 两者皆有，比例只能给区间，精确切分 UNDECIDABLE。**

### 3.3 最小替代实验（**本轮不跑**，待人类批准；红先证已设计）

> 同一 R15 当前栈、同一输入、同一 E14/F40 harness；只变**渲染器负载**这一个量。

| 臂 | 条件（仅 env / 预置，不改产品） | 机判判据（红先证两跑制） |
|---|---|---|
| **A_clean** | 单/双会话，不预置风暴，`EUREKA_F02R9B_INSTRUMENT=0` | RED：断言 `D_DOM(A_clean) > 350`（反事实，期望 AssertionError）；GREEN：实测 |
| **B_storm** | 预置 ~20 idle 会话 + instrument=1（复刻 E14） | 断言能复现 `D_DOM(B_storm) ≈ 359` 且 `lt_n ≥ 16` |
| **A_clean2**（可选消融） | A_clean + 打开 `seq`（`EUREKA_F02R9B_SEQ=on`）与窗内 longtask 对齐 | 数 `commit→t_ui` 之间是否出现第 2 次 commit（区分“二次更新延迟”vs“单次 commit 后被长任务压住”） |

- **判读**：若 `D_DOM(A_clean) ≪ 350`（落在 ~36–150）⇒ **污染/渲染器负载放大主导**，产品干净态本就接近 R13.5；若 `D_DOM(A_clean) ≈ 350` ⇒ **真实产品回归**（commit→DOM 固定延迟）。两者任一成立都直接指向同一杠杆 D_DOM，只是修复语义不同（降载 vs 提前 flush）。
- **墙/纪律**：单案 ≤120s、整轮 ≤300s、step ≤30s、stall ≤30s、F40 唯一入口适配器、资源门 avail≥6144、只按自起 PID 树清理、不按名杀。

---

## 4. 策略结论：最该先动的一个杠杆

**唯一杠杆 = D_DOM（`commit → DOM 属性落地` 的渲染器侧路径，疑为 commit 后的“二次更新/terminal 属性落地”延迟）。**

理由（量化）：
1. D_DOM 占 D_total p50 **55.6%**（359.5/646.5），B_render 占 76.1%；A_main 仅 21.8%，post_idle 仅 10.1%。
2. 回归增量几乎全在 D_DOM（**+323.5**），D_commit 持平（−2.6），A_main 仅 +22.3。
3. 同实例内 c03/c20 能到 36/71 ⇒ **该延迟是可压缩的调度量，不是不可动的常数**；回到 R13.5 水平（≈36）即可把 D_total 拉回 ~350 量级。
4. 面 1 已排除“测量伪影”；面 4/5 对 D_DOM≈0 ⇒ 不是桥/核/停止链。

**继续修 post_idle 4 尾 = 本末倒置**：那 4 尾（c03/c07/c16/c18 的 100/109/196/234ms）是 A_main 子段，post_idle p50 仅 65ms（10%）。即便全清零，p50 D_total 仍 ≈580ms；而 D_DOM 不动则 646.5 恒定。**先修尾再修 D_DOM 属于在 10% 的子项里优化，等于用 R15.5 的旧路径继续打地鼠。**

> 修复方向（**本轮不落地，待批准**）：优先查 `commit→DOM` 之间的“terminal 属性/状态落地”是否为**延迟的二次更新**（`seq`/trace 证据）；若是，改为**在 commit 同一批次 flush**（或让 MutationObserver 锚点直接挂首次 commit 的属性）。若不是二次更新而是长任务压住，则降渲染器负载（会话数/重渲染）。两者都需先跑 §3.3 消融区分，**不先改**。

---

## 5. 止损与停手

**本轮按“定位干净即停手汇报、不先改”执行，停手。**

| 停手理由 | 依据 |
|---|---|
| ① 已把**分量杠杆**定位干净（D_DOM，占 55.6%，回归 +323.5，D_commit 平/A_main 平） | §2.1–2.2；独立脚本 `components_n21.json` 与本次复算**逐值一致** |
| ② D_DOM 的**精确因果切分**（真实 vs 污染/仪器、二次更新 vs 长任务）需 1 轮受控 live A/B；本轮**不跑**（不烧轮次、需批准窗口） | §3.3 |
| ③ 同栈回放 R13.5 不可行（禁忌回退产品） | §3.1 |
| ④ 修复方向涉“是否改 commit/flush 语义”= 契约/奠基性判断，按 §4.11 须人类裁 | README Q（下方） |

**未做（不冒充完成）**：§3.3 live A/B、独立盲复算（见残余 R15.5b-2）、精确窗内 longtask 对齐（timeOrigin 未持久化）。

---

## 6. 需人类裁决（选择题）

- **Q-L1 是否批准 §3.3 最小 A/B（A_clean vs B_storm，可选 seq 窗口对齐）**？
  - A 批准（推荐；1 实例优先，2 臂各 ≤300s，F40，红先证）
  - B 不跑，直接按“D_DOM 真实回归”方向修（风险：可能把污染放大当产品缺陷修）
  - C 只交本报告，A/B 由主线另排
- **Q-L2 若 A_clean 也 ≈350（真实回归），是否允许查/改 `commit→DOM` 的“二次更新 flush”路径（cherry/模块12 写面需令牌）**？
  - A 先只出红先证 + 补丁包，由写面 owner 落地
  - B 授 R15.5b 单次区段写权（逐文件列名）
  - C 暂不动，仅登记

---

## 7. 残余（显式未闭合，不沉默）

| # | 项 | 性质 |
|---|---|---|
| R15.5b-1 | D_DOM 真实 vs 污染/仪器的**精确比例** | `UNDECIDABLE`，待 §3.3 A/B |
| R15.5b-2 | 本轮无**独立盲复算**（分量数已由独立脚本 `components_n21.json` 交叉一致；新增长 task 相关性为自算） | 自审不计独立复核 |
| R15.5b-3 | 精确 `longtask↔epoch` 窗内对齐未复算（`timeOrigin` 未持久化） | 器械缺口（D-T2） |
| R15.5b-4 | D_DOM 机制（二次 commit vs 长任务阻塞） | `UNDECIDABLE`（沿用 R13.5c 同结论） |
| R15.5b-5 | p95 D_total 1173 含 A_main 尾（c07/c26/c11 的慢 kernel_clear 356–446ms），非 D_DOM | 独立尾，R16 须带 |
| R15.5b-6 | 未改产品/public/current-note；未跑 live/E4b；未宣称 R15 闭合 | 边界遵守 |

---

## 8. 证据索引

| 内容 | 路径 |
|---|---|
| 分量账本 + 相关性（脚本/数据） | `test_reports/r15_5b/{analyze_leverage.py,leverage_ledger.json}` |
| E14 逐样本原始 | `test_reports/r15/w1/e14/cases/c*/case.json`（`metrics`+`longtask`） |
| 全分量独立复算（另一脚本，逐值一致） | `test_reports/r15_5/components_n21.{json,md}` |
| R14.5 干净条件取证（D_DOM=260/long task 覆盖 flip） | `test_reports/f34/r14_5/forensics/ANSWER.md` §4/§5.3/§7 |
| R13.5c 全段（D_DOM=36 / 二次 commit UNDECIDABLE） | `test_reports/f34/r13_5c/report.md`、`gaps/ddom_second_commit.md` |
| R15 报告（A-2/A-3） | `test_reports/r15/report/R15_REPORT.md` |

---

## 9. task_id / 委派台账

| 节点 | 角色 | subagent_type | task_id | 状态 |
|---|---|---|---|---|
| R15.5b 定位审计 | **中层（本会话，未派叶）** | 主线程（非 subagent） | 无（未下发下级） | 停手汇报 |

> 本轮无委派：只读复算（`analyze_leverage.py`，单次 ~1s）已完成；无 dev 实例/无可并行的独立闭合，派叶只会重复读取。**若后续批准 §3.3 live A/B，将按纪律向下委派并逐字携带 G0 + 波普尔召回块。**
