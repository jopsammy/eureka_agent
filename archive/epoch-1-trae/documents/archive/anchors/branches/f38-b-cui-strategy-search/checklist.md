# f38-b · checklist（证据面：闭合判据→独立证据映射 / 双通道 / 硬闸门 / 盲审 / 停手条件）

> **🔴 终态验收（2026-12-02，权威；本文以下为历史段）**
> - 通道 A：**28/28 PASS**（`E15/CA_RT_B4_W82.md`）；红队：**24/24 PASS**（`E15/REDTEAM_V2_W78.md`）
> - MDLT：P0–P3 **PASS**（`E15/MDLT_PERF_B4_W83.md`）；性能：p99 中位 1.08× / 合并 1.11× 原生
> - 稀疏：`E[p]≈2%`；长稳：4 PASS + 1 `UNDECIDABLE(env)`（`E15/SOAK_W93.md`、`E15/P99_CLEAN_W95.md`）
> - 运行面：**无阻断缺口**（`E15/RUN_GAP_W99.md`、`E15/PRODUCER_WATCHDOG_W100.md`）
> - 值：真实 O5 +0.71%/+9.93%（CI 跨 0，人类裁决不追）（`E15/O5_EVAL_FIX_W98.md`）
> - GUI/TUI 撤销：**均走 cui、语义逐字段一致**（`E15/CHERRY_PATCH_W91.md`、`E15/TUI_PTY_W102.md`）
> **权威 = `execution/E15/CLOSEOUT_W100.md` + `note §六十–§七十三`。**


> **层**：任务四锚之证据面。**本文件把"闭合判据"逐条映射到"独立证据"**；判据见 `spec.md`，结构见 `topology.md`，执行见 `tasks.md`。
> **纪律**：证据须可独立复核（非自证）；四值 `PASS/FAIL/BLOCKED/UNDECIDABLE` 不压扁；缺证据不得 `PASS`。

---

## §1 规划闭合判据 → 独立证据映射（本轮）

| # | 闭合判据（PLAN 验收十条） | 独立证据（可复核落点） | 三值 |
|---|---|---|---|
| C1 | f38-b 与 f38 父子映射、继承锚点、边界写清 | `PLAN §2`；`README §1` | **PASS** |
| C2 | 阶段 1 是独立数学理论强化阶段，分 **1A/1B/1C/1D 四子部分**（非文献综述） | `PLAN §5 阶段1`；`L1`（1A–1D：THEORY_ENHANCEMENT/BACKPRESSURE_MAP/SUFFICIENCY_MATRIX/INTENT_ALIGNMENT + P1–P11） | **PASS**（**S3 口径：PASS = 规划层分节/规格齐备；四件实际产物归 E1 执行期产出**） |
| C3 | 阶段 2 同时预注册工程策略 + 理论探针，并定义回滚阶段 1（**1A–1D**）触发 | `PLAN §5 阶段2`；`L2 §2/§3/§4`（探针挂 1A–1D） | **PASS** |
| C4 | 阶段 3→4→5 是迭代闭环，不是单向线性 | `PLAN §6` 回滚边（3→1A/1B/1C/1D、4→1A/1B/1C、5→1A–1D 等）；`L2 §4.1`；`L3 §8` | **PASS** |
| C5 | 阶段 6 冻结策略卡 + 一致性契约 | `PLAN §7`；`L4 §2/§3`（五件 + 无漂移矩阵 M1–M10） | **PASS** |
| C6 | 阶段 7 完整产品化接线 + 一致性测试 + 通道 A + 红队双通道 | `PLAN §8`；`L5 §2–§7` | **PASS** |
| C7 | 假/拟似数据 + 真实 API/核 + 真假一致性对齐 = 第一等证据机制 | `PLAN §9`；`L3 §2`；`L2 §2.3` | **PASS** |
| C8 | 每阶段回挂产品价值/人类意图 | `PLAN §5`（每阶段"产品价值"行）；`L6 §2` | **PASS** |
| C9 | GN-004 无硬阻断或明确返回闸门包 | `note.md §四`（审查记录 **R1–R5**） | **PASS**（五轮（R1–R5）0 硬阻断；残余软阻断/偏差已登记；≠ 人类批准/产品可用） |
| C10 | 人类能在一页内复述"为什么做/怎么做/何时停/要批什么" | `PLAN §0`；`L6 §4` | **PASS** |

> C9 已填 **PASS**：GN-004 五轮（R1–R5）0 硬阻断；残余软阻断/偏差已登记于 `note.md §四`。**GN-004 无硬阻断 ≠ 人类批准/产品可用。**

### §1.1 阶段 1 1A/1D 可勾选子门（D-f；执行态 E1 用）

**1A（每条核心推导有"工程决策/搜索维度"行）**：
- [ ] P1–P11 每条入核心推导在**实践钩子表**中有一行"改变哪个工程决策 / 哪个搜索维度"。
- [ ] 无实践钩子的推导已标"**形式化（不入核心）**"（显式隔离，非沉默保留）。

**1D（每条核心结论有"产品价值"行、形式化项已标删除）**：
- [ ] 每条核心理论结论在 `INTENT_ALIGNMENT` 中有"固定 RPO / 人感九成 / 成本可接受 / 有限算力"对应行。
- [ ] 不服务产品决策的推导已标"**形式化/删除**"（显式，非默默保留）。

---

## §2 硬闸门（执行态，逐门判据）

| 门 | 判据（可判） | 证据落点 | 不过处置 |
|---|---|---|---|
| **G1** 阶段 1 四子部分 | 1A–1D **四件齐备**（THEORY_ENHANCEMENT/BACKPRESSURE_MAP/SUFFICIENCY_MATRIX/INTENT_ALIGNMENT）+ 对象/映射推荐（H1 批准） | `PLAN §5 阶段1`；`L1`（1A–1D） | `BLOCKED`/`当前不可判定`；不进阶段 2 |
| **G2** 双预注册 | 工程+理论两份齐 + 回滚触发 + `J` 冻结（SHA256） | `L2 §2–§5`；**已冻结证据**：`execution/E2/J_FROZEN.md`（body SHA256 `sha256:4d78a70f3cd79650f33ee750df5792a13cfcae83f4cb6c25f2ca9f4dd27de571`，2026-11-24T13:54:53Z）+ `PREREG_ENGINEERING.md` + `PREREG_THEORY.md` | 补预注册；不得开工实验 |
| **G3** 真假一致性 + 有效性 | 四维对齐 + oracle 严格优于 random/S0 | **当前四值 = UNDECIDABLE**（W7-D：fake v4 × real holdout × {S0,S2,S3}，红先证 4/4，`...f38b_w7_consistency_20261124T165017Z/` + 独立复跑 `...T165053Z/`）：①分布 UNDECIDABLE（holdout n=4<n_min=5）；②排序/③效应 UNDECIDABLE（real 仅 S0，S2/S3 `BLOCKED(real_arm_not_wired)`，W7-A）；④失败模式 UNDECIDABLE（W7-B 真注入未对齐 holdout）；oracle/random/S0 有效性 UNDECIDABLE（缺 real 对照）。**关键**：W7-C 证 W6 real 0/12 无成功写窗 ⇒ W4/v3 headroom 来自夹具结构、真实 ≥2 窗/会话无 headroom | G3 未过：需 real S2/S3 接线（改 u0_cui_producer+cui/producer，授权+回归）＋W7-B 对齐 holdout＋扩 holdout≥5＋口径统一；**不得把合成 headroom 当 G3 通过** |

> **§2 纠偏（W8 前置，2026-11-24；以 note §十七 为准）**：G3 的"real S0 饱和/无 headroom"表述**作废**——`f38b_indep_verify_w7_.../REPORT.md` 复算：**W6 real=1 窗/会话，S0 coverage=0.0000（69 试验 A=0），oracle=0.8116 ⇒ oracle>S0 在真实上成立**；W7-D 从未算 coverage（`outcome ablation=NOT_RUN`）。**判据不放宽**；G3 真阻塞 = ① real S2/S3 未接线 ② 注入未对齐 holdout ③ holdout n=4<5 ④ real 无 oracle/random。W8 授权改模块0 producer + 注册 recipe 以推进。

> **§2 G3 状态更新（W8，2026-11-25）**：**G3 = FAIL（分布维）**——W8-D fake v5 × real holdout × {S0,S2,S3}：bytes/窗 KS **D=0.2386>0.10**（根因=**字节口径混合**：W6 `write.bytes_logical` 中位~16k vs W8-A `disk_sizes` 中位~8k，**非策略**）；tools D=0.083、coverage TVD 0.0。排序/效应/失败模式 **UNDECIDABLE**（W8-A 无 step-level trace/coverage@loss；对齐注入 6/6 BLOCKED 无注入 recipe）；有效性 UNDECIDABLE。红先证 4/4。**新增已闭合前置**：recipe `f38b_trace_acq` v0.2.0 注册（validation ok）；模块0 producer arm 化（S0 无漂移 PASS）；real S2k1/S2k3/S3 各 8 窗 PASS；holdout=11≥5（v5 先冻后跑）。**缺**：字节口径统一 + W8-A step-level trace + real 注入（真 file-tearing）+ real oracle/random 对照。

> **§2 G3 状态更新（W9，2026-11-25）**：**G3 = FAIL**——W9-D（经 mdlt hard，`...f38b_w9_consistency_20261125T065057Z/` + 独立复跑 `...T065137Z/`）：**①分布 FAIL**（window_cost KS D=0.4583；fake v5 仍含 W6-2×/tools=n_writes+1）；**②排序 PASS**（real {S2k1>S3>S2k3>S0} vs fake，Kendall τ≈0.91，Top-1 一致）；**③效应 FAIL**；**④失败模式 FAIL**（silent_corruption：fake=fail_closed vs **real=silent_undetected**，size-verify 不检内容腐化=fail-open，**真实安全发现**）；**有效性 UNDECIDABLE**（oracle−random Δ=0.0556 CI[-0.202,0.313] 含 0，n=18）。红先证 4/4；两 recipe `mdlt_gate=hard ok`。**W9 已闭合前置**：§4.2 字节口径 + W6 重算（累计伪差）；B real step-trace 12 窗；C 注入 recipe v0.1.0 + 6/6 对齐 holdout 真注入经 mdlt hard。**缺**：fake v5 纯 logical 重校准；silent_corruption 内容哈希 verify；扩 n；多窗使 d 网格有效。

> **§2 G3 状态更新（W16，2026-11-25；按补样方案 B1→B3→B2→重读，以 note §二十七 为准）**：**G3 = FAIL**。**①分布 FAIL（阈值歧义）**：v6.1 tools KS D=0.1356 p=0.6745（主因已修），成本 KS p=0.6745；但 G3 §2.5 D≤0.10&TVD≤0.10 下 cost/tools D=0.1356、TVD 0.2521 均超（而 v6.1 P4 p≥0.05 判 PASS）——**两口径并列，G3 取 §2.5 ⇒ FAIL**；**②排序 PASS（已升级真 coverage@loss，非 density）**：real S2 .8298>S3 .5714>S0 0 vs fake S2 .917>S3 .889>S0 .667，τ=1，Top-1 S2（S0 n=0 标注）；**③效应 UNDECIDABLE(n_limited S0 n=0)**；**④失败模式 FAIL**（real fail-closed{crash,write_interrupt,storage_window,silent_corruption} vs fake recover/degrade ⇒ 3 类不一致）；**有效性 UNDECIDABLE**（oracle>random 严格 CI[0.0426,0.1596]；oracle>S0 n=0）。红先证 4/4；阈值 `R0-PLACEHOLDER-2`。**剩余=阈值决策 ①／S0 估计器 ③有效性／fake 注入模型对齐 ④（非更多采集）**。④fail-open 已修、窗号连续性已修、空窗机制成立、v6.1 分布 tools 修。

> **§2 G3 结项（W44，2026-11-27，人类裁决 A：接受 S3 −2 收口）—— G3 通过（限定）**：
> - 划分 = SPLIT_V9（可复现自证 100%）
> - ① 分布 = **弱认证**：n=47，p=.5830，点 TVD=.0563；**95% 上界 .1840**（>0.18，功效 .312<0.8）——逐字登记
> - ② 排序 = PASS（决策依赖臂）
> - ③ 效应 = **S2k3 PASS**（v6.12 短窗 emit 修正后同画布 \|Δ\|=0.0000）；**S3 = n_limited 28/30**，\|Δ\|=.0449 在带内，**差 2 为功效目标未达而非不一致**（旁证：V8 语料 n=54 时 \|Δ\|=.0211）
> - ④ 失败模式 = PASS（6/6）
> - validity = PASS（CB-4 嵌套阶梯，斜率 CI[.019,.033]>0）
> - dense 臂 = `NOT_APPLICABLE(canvas_determined)`
> - **fake 自阶段 4 起仅用于故障注入/冒烟，不得用于效应/覆盖结论**
> - **≠ 产品可用 / 真实九成 / causal；claim 仍 `model-conditional`**
> **三值：G3 = 已闭合（限定）；阶段 4-7 = 未开始。未闭合/弱证据项：① 弱认证 95%上界 .1840；③ S3 28/30（−2）；② 仅决策依赖臂 + dense NOT_APPLICABLE；fake 仅筛查；S1 BLOCKED(producer T7)/S4 条件外。**

> **§2 进度更新（W43，2026-11-27；ext4 S3 两例 + G3 终判）**：ext4（1–2 S3 ≤480s，ref ext4，配置 turns=5+关重试）→ **f3a FAIL（turns=4 窗号差一）、g5a PASS 但 V9 floor(0.45×2)=0 → holdout +0**；**S3 仍 28（差−2，ext4 用尽，结构性）**。**G3 = UNDECIDABLE（仅 S3 n_limited 28/30）**：① **PASS(weak)**（n=47 TVD .0563/p .5830/95%上界 .1840/功效 .312）；② UNDECIDABLE；③ **S2k3 v6.12 PASS（\|Δ\|0）/ S3 28 n_limited**；④ PASS；validity CB-4 PASS。快照=原件。**结构诊断：S3 k3 每案非空窗少 → V9 层 floor(0.45N)=0 → 常规补采难增 holdout。需人类裁：(A) 接受 S3 −2 structural /(B) SPLIT_V10 重划 /(C) 大量补 S3。**

> **§2 进度更新（W42，2026-11-27；v6.12 短窗 emit + ext3 + G3 终判）**：**A v6.12 只改 fake S2@k3 短窗 emit**（max(1,ceil(n/3))、短窗首步；FIXTURE_V6.12 SHA `96513427…`）→ **S2k3 同画布 \|Δ\| .6471→.0000 PASS**（real .7059=fake .7059，复算确证）；S2/S3/故障密度/估计器逐位未变。**B ext3 1 S3 case e4a TIMEOUT 471s（turn5 重试叠加）→ S3 仍 28**。**C G3=UNDECIDABLE（仅 S3）**：① **PASS(weak)**（n=47 TVD .0563/p .5830/95%上界 .1840/功效 .312）；② UNDECIDABLE；③ **S2k3 v6.12 PASS / S3 28 n_limited（差−2）**；④ PASS；validity PASS。快照=原件。**唯一缺口=S3 差−2。prokaryon lease 交叉引用（r17 已修 env；长阻塞不续租为既定设计，不动码）。需人类裁：(A) ext4 补 1–2 S3（减turn/关重试）/(B) 接受 S3 −2 structural。**

> **§2 进度更新（W41，2026-11-27；S3补足+S2k3权威口径+G3终判）**：第 2 次豁免(ext2) +2 S3 case（≤480s，ref ext2，仅2case）。**A**：S3 26→**28（差−2，e3a TIMEOUT/e3b PASS）**。**B**：S2k3 权威口径冻结（V9+完整语料）→holdout **33窗/36灾点≥30**；fake \|Δ\| 离线算。**C：G3=FAIL**：① **PASS(weak)**（n=47 TVD .0563/p .5830/95%上界 .1840）；② UNDECIDABLE；③ **S3 28 n_limited（−2）**、**S2k3 同画布 \|Δ\|=.6471 FAIL**（fake 短窗<3 不 emit→cov .06 vs real .71〔结构〕；cross-canvas emergent \|Δ\|.0374 近 PASS）；④+validity PASS。快照=原件。**S3 单臂不足。需人类裁：(1) 修 fake S2k3 短窗 emit（1批不采）/(2) caliber 以 cross-canvas 判 PASS(weak)/(3) S3 新豁免 1 case 或接受 −2 structural。**

> **§2 进度更新（W40，2026-11-26；租约根因坐实 + 驱动修复 + ③补采 + G3 终判）**：**★根因更正**——空窗 = prokaryon 租约 `lease TTL=30s` 到期 reclaim（**非模型不写**；`EUREKA_LEASE_TTL_MS=300000` env 验证 lease_expired=0）。驱动修复达标（空窗 25%、lease=0、墙≤480s）。**S2k3 补至 32≥30✓；S3 26（差−4，豁免 12/12 满）**。**G3 = UNDECIDABLE**：① **CB-7 弱认证 PASS**（n=47 TVD .0563/p .5830；登记 95%上界 .1840/功效 .312<.8）；② UNDECIDABLE；③ S3 n_limited 26/30、S2k3 权威 32 但 V9-holdout 重建 \|Δ\|.151 倾向 FAIL（caliber 敏感需权威 32 定）；④ PASS；validity CB-4 PASS。快照 `72878383…`=原件。**跨模块待修：prokaryon `_maybe_renew_locked` 续租/TTL（模块i，另行授权）。需人类裁：(A) 新豁免补 S3 1–2 case + 权威 S2k3 定 \|Δ\|；(B) 接受 S3 结构 n_limited。**

> **§2 进度更新（W39，2026-11-26；§4.16 8min 墙特批 + 质量修正失败 + G3 终判；进度非终判）**：`§4.4.9` CB-7 已冻结（① 弱认证 + fake 降级）。**A 质量修正失败（结构性：模型高频只回文字不调 write；calB2 空窗 76.9%>30%）⇒ B 未执行**。**G3 = UNDECIDABLE**：**① 边界歧义**（n=47：点 TVD .0563≤.10、MC p .5830≥.05〔主判据满足〕；但 95%上界 单侧 .1840/双侧 .2052 >.18〔若为门则边际不过；注 n=40 口径 .0365 与实 n=47 .0563 有差〕）；② UNDECIDABLE；③ S3 14/30·S2k3 22/30 n_limited（采集结构性受阻）；④ PASS；validity CB-4 PASS（.0253 CI[.0192,.0325]）。快照 `72878383…`=原件。**§4.16 8min 墙仅本批已登记 EXEMPTION.txt。需人类裁：① 弱认证主判据 vs 95%上界；③ structural 接受/换模型/豁免。**

> **§2 进度更新（W38，2026-11-26；增turn降本否决 + 回退 turns=5+并行≤2 放量；进度非终判）**：**turn↑(8–10) 降本被实测否决**（turns 10/7 均 300s TIMEOUT，~40–50s/turn）。回退 turns=5+并行≤2（并行安全 avail 12.5–17.6GB）10 case 9 有效 → **S2 V9-holdout 40→47（+7）**；**S3 14/S2k3 22 +0（新 holdout 窗多空窗=0 灾点）**。**未达标**（S2 47<150、③ 14/22<30）。ETA：S2→150 ~86 case/并行 **~3.1h(>3h)**；③需修采集质量（非空窗占比低）。快照 `72878383…`=原件。

> **§2 进度更新（W37，2026-11-26；补采 BLOCKED(资源) + ETA；进度非终判）**：桥账本修复、通道恢复，但**采集 BLOCKED(resource_avail_low：6026/5672/5999<6144)**，0 采集；S2=40/S3=14/S2k3=22 未变 ⇒ 四维同 W36（① CB-6 n_limited 40/150；②③ n_limited；④PASS；validity CB-4 PASS）。**ETA（实测基准）**：S2 40→150 ≈60 case/6 批/**串行 3.9h(>3h)**；S3+16≈8 case；S2k3+8≈4 case；全能 ≈4.6h。**降本（增 turn/并行≤2/合并）可 ~1.2h，但受 avail≥6144 硬门约束 ⇒ 需 TSL 跨支线协同内存窗口。**

> **§2 进度更新（W36，2026-11-26；CB-6 GOF p 值 + ③补样 BLOCKED + 重判；进度非终判）**：`§4.4.8` CB-6 跑前冻结（单样本 GOF MC p 值；n_power 功效模拟；**CB-5 规格 bug 诚实登记=主线程错误**）。**G3 进度 = UNDECIDABLE**：**① CB-6 `UNDECIDABLE(n_limited 40/150)`**——real S2 n=40 **点 TVD .0365、MC p .8345（优秀 real≈gen）**、但 **n_power=150**（power .843@150）⇒ n=40 功效不足；② UNDECIDABLE；③ S3 n_limited 14/30、S2k3 n_limited 22/30（**W36-B BLOCKED 于共享桥/模块3 账本 `gn004-f702-faceE-20261126-02`**）；④ PASS 6/6；validity CB-4 PASS（.0259 CI[.0189,.0337]）。快照=原件。**双阻塞：①需 S2→150（~+110 窗）；③ S3+16/S2k3+8；采集 BLOCKED 于 F702/模块3 账本（须 owner/人类 + TSL）。**

> **§2 进度更新（W35，2026-11-26；CB-5 单样本 GOF + S2 扩样 40 + V9 重判；进度非终判）**：`§4.4.7` CB-5 跑前冻结（单样本 GOF real vs gen 理论；n_min=38=噪声地板；gate CI上界≤0.10；CB-1 两样本 superseded）。**G3 进度 = UNDECIDABLE**：**① UNDECIDABLE(CI 跨 0.10)**——real S2 n=40 **点 TVD .0365（优）**、bootstrap CI[.0115,.1808] 上界>0.10（1-2 bin 稀疏）；② UNDECIDABLE；③ S3 n_limited 14/30 / S2k3 n_limited 22/30；④ **PASS 6/6**；validity **CB-4 PASS**（斜率 .0259 CI[.0189,.0337]）。快照 `72878383…`=原件。**CB-5 张力：n_min=38（噪声地板）不足满足 CI 上界门 ⇒ 需 ~+60 窗 或 裁口径（看点 TVD+噪声地板）**；③ S3 +16、S2k3 ≤4 子 case。

> **§2 进度更新（W34，2026-11-26；SPLIT_V9 可复现 + V9 四维；进度非终判）**：**SPLIT_V9 独立自证 110/110 一致**（分层 `(arm,empty_class)` 层内 `sha256(salt|key)` 排序取前 45%→holdout；body SHA `c6d18c52…`；110→holdout 47/calib 63；S2 holdout 24/S3 15/S0 8；V8 标 `DEFECT(irreproducible_rule)`）。**G3 进度 = UNDECIDABLE**：① `UNDECIDABLE(n_limited 24/82)`、② `UNDECIDABLE`、③ S3 `UNDECIDABLE(14/30,.0449)`/S2k3 `UNDECIDABLE(未纳入 V9)`、④ **PASS 6/6**（B2 注入按 V8，未逐窗 V9）、**validity CB-4 PASS**（slope .0221 CI[.0151,.0301]>0，随机前缀）。快照 `72878383…`。**剩余成本大：① 需 ~129 S2 窗（~11–16 批）；②③ S2k3 纳入 V9+~67 窗（~6 批）；合计 ~17–22 批 → 呈人类裁（或调整 ① 目标/接受 model-conditional）。**

> **§2 进度更新（W33，2026-11-26；CB-4 嵌套阶梯 + S2 holdout 扩样 + 四维 fresh；进度非终判）**：`§4.4.6` CB-4 跑前冻结（① n≥82；validity 嵌套阶梯 slope>0 CI>0，CB-3 预选档 superseded）。**G3 进度 = UNDECIDABLE**：① `UNDECIDABLE(n_limited 11/82)`（**SPLIT_V8 冻结 79 窗、新窗归属不可判定 ⇒ 需 SPLIT_V9 人类裁**）；② `UNDECIDABLE(S2k3 holdout=0)`；③ S3 **PASS .0211** / S2k3 UNDECIDABLE；④ **PASS 6/6**；**validity CB-4 PASS**（slope .027 CI[.020,.035]>0 + S0 分离）。快照 `72878383…`。**需 SPLIT_V9 + 续派 ~2–3 批（S2 holdout→82 / S2k3 holdout）→ 终判。** 注：CB-4 嵌套须每窗随机排列前缀（sorted-first 会饱和 slope=0）。

> **§2 G3 状态更新（W32，2026-11-26；CB-3 同臂参照 + 密度响应 validity）—— G3 通过（限定）**：`§4.4.5` CB-3 跑前冻结（①分布参照改**同臂**：gen S2 臂 vs holdout S2 臂窗；validity 改**密度响应**，旧 `oracle>random` 标 superseded〔2.47× 密度混淆〕）。**G3 = PASS（限定）**：①同臂 **PASS**（n_writes 3-bin TVD .0853；holdout S2 臂 n=11；全臂 .2279 仅诊断）、②**PASS**、③**PASS**（S3 \|Δ\|.0211 / S2k3 \|Δ\|.0556；dense NOT_APPLICABLE）、④**PASS**（6/6）、**validity CB-3 PASS**（S0 Wilson[.0588,.1849]<oracle[.7413,.8924] 分离；random 密度 {1,2,3,4,满}[.553,.734,.755,.819,.830] 单调、ρ=1.0≥0.8、最低 UB .6496<最高 LB .7413 不重叠）。**G3 通过（限定）：① 同臂（S2 臂）；②③ 仅决策依赖臂（dense NOT_APPLICABLE）；④ 6/6；validity=CB-3 密度响应。≠产品可用/真实九成/causal；claim model-conditional。** 快照 sha `72878383…`=原件（未改）。**产品级"稀疏非免费"（90%需64%密度/95%需85%/21%密度仅67%）→ 阶段5/6 Go-No-Go 输入（非 G3）。**

> **§2 附：W31 密度审计（只读，判据决策事实基础，2026-11-26）**：**判定 C1（密度混淆）**——random 密度 **1.90/窗 ≈ 40% oracle（4.70/窗，2.47×）**；oracle>random gap .096 主要由密度差解释（同密度 random==oracle gap0）。coverage 密度强敏感（k1 .553→满 .830）；**达 oracle 90% 需 64% 密度、95% 需 85%**。⇒ `oracle>random` 非公平判据（密度混淆）；稀疏非免费。证据 `f38b_w31_density_20261126T124444Z/` + `E3/DENSITY_AUDIT_W31.md`。**本审计不改任何估计器/夹具/判据/阈值。**

> **§2 G3 状态更新（W30，2026-11-26；v6.11 只对齐窗长 + validity 先算后采 + 终判）—— ③ 全 PASS、① 打坏**：**G3 = FAIL（失败维 = ①分布）**：**① FAIL**（v6.11 gen 偶数窗 vs holdout38 全臂 nw KS .2113/3-bin .2279）、②**PASS**、**③ PASS（首次全 PASS）**（S3 holdout n=54 \|Δ\|=.0211；S2k3 \|Δ\|=.0556；dense NOT_APPLICABLE）、④**PASS**、有效性 **UNDECIDABLE**（oracle .667>random .595，Δ CI[0,.1296] 下界≤0）。**候选通过=False**。快照 sha `72878383…`=W29。**权衡：v6.11 只改窗长（calib S2 臂）修好 ③-S2k3、打坏 ①分布（偶数窗 vs 全臂）**。validity 盲补稀释 Δ、n_req 50→66 停。**接续：① 口径/ v6.12 恢复全臂 n_writes（风险 S2k3）/ 结构性；validity 定向 discordant / 以 oracle>S0 为准 / 结构性。**

> **§2 G3 状态更新（W29，2026-11-25/26；补齐三缺口 + 严格终判）—— S3 holdout PASS，S2k3 结构 FAIL**：**G3 = FAIL**（唯一 ③ S2k3）：①分布 **PASS**（KS .0964/3-bin .0741）、②排序 **PASS**、**③效应 FAIL**（**S3 holdout n=42 \|Δ\|=.0204 ≤0.10 ⇒ PASS（真突破）**；**S2k3 \|Δ\|=.3621 ⇒ FAIL 结构**〔fake canvas 短窗×k=3 vs real 长窗〕；dense NOT_APPLICABLE）、④失败模式 **PASS**、有效性 **UNDECIDABLE**（holdout oracle .6667 vs random .5952 strict False）。**候选通过=False**。估计器快照 sha `72878383…`=W28（原件未改）。**需人类改判据**：S2k3 结构差属夹具能力边界？⇒ 是则标 NOT_MODELABLE、③ 以 S3 为准 ⇒ G3 可判 PASS（限定）；否则 v6.11 长窗承载 k=3。另 validity holdout oracle-random 不严格。

> **§2 G3 状态更新（W28，2026-11-25/26；严格 holdout-limited ③ + 快照隔离）—— W27 S3 PASS 不稳健**：**G3 = UNDECIDABLE**：①分布 **PASS**、②排序 **UNDECIDABLE**（strict S3 n=14）、**③效应 UNDECIDABLE**（**S3 holdout n=14/30〔差16〕⇒ n_limited，点估计 .116 反超 CB-1**；**S2k3 fake v6.9 未产出 sparse k ⇒ UNDECIDABLE**；dense S2k1 NOT_APPLICABLE）、④失败模式 **PASS**、有效性 **UNDECIDABLE**（holdout real n 不足）。**候选通过=False**。**关键诚实：W27 的 S3 PASS 用全语料 n=55，严格 holdout-limited 下 n=14 且点估计反超 ⇒ S3 未证**。估计器快照 sha `72878383…` 与 W27 一致（原件未改、快照隔离）。**缺口：S3 holdout +8 窗 / fixture 增 S2@k3 / holdout validity ⇒ ~2–3 批；或人类放宽 holdout 限定（接受 .116 反超风险）。**

> **§2 G3 状态更新（W27，2026-11-25；real 故障密度 + v6.9 只对齐故障密度 + 终判）—— S3 突破**：real 故障规则=每写步 1 disaster（步级/全相位）；v6.9 只改 fake 故障密度（窗级→步级）、S3 机制 v6.8、coverage 涌现、未 holdout 拟合。**③ S3 = PASS（\|Δ\|=0.0026 ≤0.10，holdout 非退化）**；S2k3 = `UNDECIDABLE(holdout_real=0)`；dense S2k1 = `NOT_APPLICABLE`（不计 ③）。**G3 = UNDECIDABLE**：①PASS ②PASS ③UNDECIDABLE ④PASS；有效性 PASS。**根因=fault-density（链 .518→.536→.687）**。**候选通过=False**。**选项：A ≤1 批补采 S2k3 holdout 窗 → 再判；B 人类接受 ③ 以 S3 为准 ⇒ G3 通过（限定）。**

> **§2 G3 状态更新（W26，2026-11-25；S3 机制诊断 + v6.8 机制对齐 + 重判）—— 停止迭代**：**G3 = FAIL**：①分布 **PASS**、②排序 **PASS**、**③效应 FAIL**（CB-1：**S3 \|Δ\|=0.155>0.10**；S2k3 `UNDECIDABLE(holdout_real=0)`；dense S2k1 NOT_APPLICABLE）、④失败模式 **PASS**、有效性 **PASS**。**候选通过=False**。**诊断根因=落点不同（calib）；v6.8 只对齐 S3 机制（cp/落点/propensity）、coverage 涌现生成、未 holdout 拟合；emergent 仅 +0.018 ⇒ 边缘收缩不足**。**"夹具对齐机制后仍不达 CB-1"⇒ 根因不在/不止 S3 机制，候选=canvas/estimator 或 fault-density⇒ 停止迭代，待人类裁（canvas 对齐 / fault 对齐 / 接受 model-conditional FAIL）。**

> **§2 G3 状态更新（W25，2026-11-25；补采集 + 离线补算 + 重判）**：**G3 = FAIL**：①分布 **PASS**（holdout38 nw KS .0964/3-bin .0741）、②排序 **PASS**（real S2k1 .875>S3 .691≥S2k3 .632>S0 .154）、**③效应 FAIL**（CB-1：**S3 \|Δ\|=0.173>0.10**；S2k3 \|Δ\|=.060 PASS 但 holdout_real=0；dense S2k1 NOT_APPLICABLE）、④失败模式 **PASS**、有效性 **PASS**（oracle .824>random .714、>.S0 .154）。**候选通过=False**。**唯一失败=③ S3 = fixture 保真缺口（非采集；real_n=55 足、fake v6.7 .518<real .691）**。**选项：v6.8 提升 fake S3 采样覆盖（需人类批）or 接受 model-conditional FAIL；或补采 S2k3 holdout 窗专证。** 非 W23 假 PASS。

> **§2 G3 状态更新（W24，2026-11-25；CB-2 决策依赖臂 + 同口径重判）—— W23 PASS 已撤回**：W23「G3 PASS」经主线程（note §三十五）+ W23 复核撤回（退化：real/fake 同 safe 对象、S2≡oracle、n 66/84/94 混用、§4.4.4 事后冻结）。`§4.4.2 CB-2`（跑前冻结）：③ 仅决策依赖臂（S3/S2@k3），dense S2/oracle=`NOT_APPLICABLE(canvas_determined)`。**G3 = UNDECIDABLE**：①分布 **PASS**（holdout38 nw KS .0964/3-bin .0741）、②排序 **UNDECIDABLE**、③效应 **UNDECIDABLE**（S3 |Δ|=0 但 n=14/30 缺 10/17 窗；S2@k3 无 real 臂）、④失败模式 **PASS**、有效性 **UNDECIDABLE**。**候选通过=False**。防退化已修（real/fake 独立 checkpoint、③ 限决策依赖臂、①④有效性同一 holdout38 重算）。**剩余=补采集**（S3 real 缺窗 + real S2@k3 臂 + validity holdout real oracle/random）后再重判。**禁止再用「G3 PASS / gen-vs-real 全臂一致」。**

> **§2 G3 状态更新（W23，2026-11-25；共同画布 re-eval + 终判）—— G3 候选通过**：`§4.4.4` CC-1 共同画布 = real S2 写步稠密 canvas（同灾点/同相位/同 §4.1/同 d 网格；只动估计器、臂参数不改）。**G3 = PASS**：①分布 **PASS**（nw KS .0964/3-bin TVD .0741）、②排序 **PASS**、**③效应 PASS**（CB-1：**S2 |Δ|=0.0000；S3 |Δ|=0.0606 ≤0.10**）、④失败模式 **PASS**（6/6）、有效性 **PASS**（oracle>random Δ.0957 CI[.0426,.1596]、>S0 Δ.7234 CI[.638,.808]）。**G3 候选通过 = True**（**≠产品可用/九成；claim 仍 model-conditional**）。阶段4就绪=True（S4 条件外/UNDECIDABLE；下一步=阶段4，需人类确认 H4 前置）。红先证两跑。

> **§2 G3 状态更新（W22，2026-11-25；协议归属 + SPLIT_V8 + v6.7 + 终判）**：参照总体 = 当前协议语料（`§4.4.3`，W14+W18，79 窗；W11/12/13=`OTHER_PROTOCOL`）。**G3 = FAIL**：①分布 **PASS**（holdout38 nw KS D=0.0964/3-bin TVD=0.0741）、②排序 **PASS**、**③效应 FAIL**（CB-1：S2 |Δ|=0.3205、S3 |Δ|=0.1708 均>0.10）、④失败模式 **PASS**、有效性 **PASS**。**候选通过=False**。**判定=参照总体定义仍有问题**：双向 fidelity PASS（fit .0083/泛化 .0166）⇒ 排除生成器能力/数据不足；根因=**coverage 估计器 canvas/灾点结构未对齐**（real 在 S2 写步稠密 canvas 测 vs fake 参数化小窗/uniform-step）。**接续=3 选项含成本（离线对齐灾点 canvas / 统一估计算子 / 采集稠密写步窗），需人类裁。**

> **§2 G3 状态更新（W21，2026-11-25；分层重划分 + v6.6 + 终判）**：**G3 = FAIL**：**①分布 FAIL**（新 holdout n_writes KS D=0.187、3-bin TVD=0.183>0.10）、②排序 **PASS**、**③效应 FAIL**（CB-1：S2 |Δ|=0.2359 FAIL；**S3 |Δ|=0.0817 PASS**）、④失败模式 **PASS**（6/6）、有效性 **PASS**。**候选通过=False**。**判定=数据不足（非生成器能力不足）**：fit gen≈calib PASS（0.0034）、gen≈holdout FAIL（0.183）、calib/holdout 空窗率 .565/.378 不齐 ⇒ 划分仍部分混淆。**接续=划分细化（wave,arm,empty-class 或扩样，需人类裁）+ v6.7 重估，非为过门调参。** 旧 W15 划分标 `DEFECT(confounded_split)`。

> **§2 G3 状态更新（W20，2026-11-25；参数化 canvas + 终判 + 阶段4清单）**：**G3 = FAIL**：①分布 **PASS**（KS D=0.0928/3-bin TVD=0.0928）、②排序 **PASS**、**③效应 FAIL**（CB-1：**S2 |Δ|=0.3406 / S3 |Δ|=0.1759 均>0.10**）、④失败模式 **PASS**（6/6）、有效性 **PASS**。**候选通过=False**。**③ 判定=泛化不足（非参数化不足）**：fit fidelity gen≈calib=0.046（参数化忠实），但 **calib 源 W15 ≠ real 评测源 W18/19 语料**（v6.4 overshoot/v6.5 undershoot 两侧夹住 real）；未调参。阶段4就绪=False（S4 条件外/UNDECIDABLE；清单已列）。**③ 泛化修二选一（v6.6 同源 calib / ③ real 改 W15-holdout 口径，需人类裁）。**

> **§2 G3 状态更新（W19，2026-11-25；③带值冻结 + v6.4 机制校准 + S3 补样 + 终读）**：③门 = §4.4.2 **CB-1 `|Δ_fake−Δ_real|≤δ_abs=0.10`（跑前冻结）**。**G3 = FAIL**：①分布 **PASS**（KS D=0.0959/3-bin TVD=0.0959）、②排序 **PASS**（真 coverage real S0=.1064/S2=.8929/S3=.6897 vs fake v6.4 S0=.1054/S2=.8627/S3=.8431）、**③效应 FAIL**（S2 |Δ|=0.0292≤0.10 PASS；**S3 |Δ|=0.1544>0.10 FAIL**）、④失败模式 **PASS**（6/6）、有效性 **PASS**（oracle>random Δ=.0957 CI[.0426,.1596]、>S0 Δ=.7234 CI[.638,.808]）。**候选通过=False**（③ S3 唯一 = canvas 结构，`mechanism_un_alignable=False`；v6.5 以 real 逐窗结构作 canvas 可对齐）。

> **§2 G3 状态更新（W18，2026-11-25；3-bin 门 + 零噪声 + S0 校准 + real 85 窗 + 终读）**：分布门 = **KS D≤0.10（cost,tools）+ 3-bin TVD≤0.10**（§4.4.1；exact 12 类仅诊断 n_insufficient）。**G3 = FAIL**：**①分布 PASS**（cost/tools KS D=0.0959、3-bin TVD=0.0959；Cochran n=85 有效）；**②排序 PASS**（真 coverage：real S0=.1064/S2=.8929/S3=.6897 vs fake S0=.1054/S2=.9167/S3=.8889，S2>S3>S0）；**③效应 FAIL**（fake S2−S0=.8113/S3−S0=.7835 vs real .7865/.5833，S3 幅度超带：fake S3 .889≫real .690）；**④失败模式 PASS**（6/6）；**有效性 PASS**（oracle>random Δ=.0957 CI[.0426,.1596]、>S0 Δ=.7234 CI[.638,.808]，n=94）。**候选通过=False**（③ S3 唯一卡点，需 v6.4 校准 S3 密度，人类批）。

> **§2 G3 状态更新（W17，2026-11-25；阈值取严 + S0 修 + fake fail-closed + 重读，以 note §二十八 为准）**：阈值 = **效应量门（§4.4，取严）**。**G3 = FAIL**：**①分布 FAIL**（cost/tools KS D=0.1356>0.10；TVD exact 0.2521 / 3-bin 0.1356 >0.10；旧 p≥0.05 = SUPERSEDED-BY-CALIBER）；**②排序 PASS**（真 coverage：real S0=.106/S2=.830/S3=.734 vs fake S0=.667/S2=.917/S3=.889，S2>S3>S0，Top-1 S2）；**③效应 FAIL**（real S2−S0=0.7234/S3−S0=0.6276 vs fake 0.25/0.222，方向同、幅度超带〔fake S0 .667≫real .106〕）；**④失败模式 PASS**（v6.2 fail-closed 6/6 对齐 real；`_derive_mode` 改读 v6.2 fake 模型、判据不变）；**有效性 PASS**（oracle>random 严格 Δ=0.0957 CI[0.0426,0.1596]；oracle>S0 严格 Δ=0.7234 CI[0.638,0.808]；n=94）。红先证 4/4。④fail-open、窗号连续性、空窗机制、S0 估计器、fake fail-closed、阈值取严 均已完成。**剩余 ①分布口径/采样 + ③ fake S0 覆盖校准（fixture 校准，非采集）。**

> **§2 G3 阈值口径落盘（W17-A，2026-11-25；人类裁决"取严"）**：一致性四维阈值 = **效应量门（不放宽）**：①分布 `D≤0.10 且 TVD≤0.10`、②排序 `Kendall τ≥0.8`、③效应幅度差 ≤ 约定带、④失败模式同类一致。**分布维取效应量门（非 p≥0.05 显著性门）**；理由 n=31 时 p≥0.05 对 D=0.1356 无分辨力。**两口径并列；旧读数（p≥0.05 PASS）标 `SUPERSEDED-BY-CALIBER`；生效 2026-11-25；出结果后不得再改（改须新 episode+人类批+新旧并列）。** 落点：`GROUP_CONTRACT §4.4`。

> **§2 G3 状态更新（W15，2026-11-25；首次完整四维读数，以 note §二十六 为准）**：**G3 = FAIL**——①分布 **FAIL**（window_cost KS D=0.194>0.10；tools KS D=0.472〔fake 空窗 tools=1 vs real=0；fake 空 16 vs real 34〕）；②排序 **PASS**（**density 代理** τ≈0.82，pooled 无 coverage@loss，已标注）；③效应 **FAIL**（density 代理幅/向不符）；④失败模式 **UNDECIDABLE(alignment_scope)**（对齐 W9-B 12窗非 v6 pooled 31窗）；有效性 **UNDECIDABLE(n_limited 0/≥1)**（pooled 无 real oracle/random）。红先证 4/4；阈值 `R0-PLACEHOLDER-2`。**v6 pooled**：72去重窗/calib41/holdout31/SHA `715aca45…`（matches_prereg=False 因 TVD 0.2521 临界）。④fail-open 已修、窗号连续性已修、空窗机制成立。**C 补样建议已出（不执行）**。

> **§2 G3 状态更新（W14，2026-11-25；以 note §二十五 为准）**：**拒绝写空窗机制成立**（向治理拒绝路径写入被拒 → 该 turn checkpoints=0/write_ok=0/write_rejected>0；**I6 空窗 A=0**；`WINDOW_SEMANTICS §8`；6/6 子 case）；**窗号连续 1..T（多批 0 跳号）**、单写 ≤1416B（≤1500）。**规模仍差**（累计 S2 18/42·S3 14/9·S0 16；差 S2 −2/−18、S3 −6/−51、S0 −4，S3 灾点 −51 硬）⇒ 需再 ≥3 批；**C(v6)/D 全量 pending per-arm 规模**（C 可由 pooled 48 窗满足 holdout≥15，宜与 D 对齐一并做）。G3 仍按 W9=FAIL（②排序 PASS）。④fail-open 已修、窗号连续性已修、空窗机制成立、窗口语义已严。

> **§2 G3 状态更新（W13，2026-11-25；以 note §二十四 为准）**：**窗口状态机形式化 + 属性测试（RED162/GREEN0）+ producer 边界去重修复（sha `6b61d411…`，回归19/S0无漂移）**；**规模批1：6 子 case 每会话窗号连续 1..T（无 `{1,3,5}` 跳号，raw_replay 落盘）⇒ 跳号修复现场成立**；d 连续可算（S2 d1/2=0.7727<d5/10=0.8636）。**读-only 硬化失败（deepseek-flash 仍写，6/6 不可用）**；**累积未达规模**（S2 14/22·S3 10/3·S0 5）。**C(v6)/D 全量待规模**；G3 仍按 W9=FAIL（②排序 PASS）。④fail-open 已修、窗号连续性已修、窗口语义已严。

> **§2 G3 状态更新（W12，2026-11-25；以 note §二十三 为准）**：**A 窗口语义严格化完成**——producer `turn_counter` 每 turn 边界推进（含读-only；`turn_had_activity` 门控；死变量 `turn_step_emitted` 删除）；异构 `[写,读-only,写]` RED 旧 `{1,2}`/GREEN 新 写turn`{1,3}`（窗2 检查点=0 ⇒ A=0 不虚高）；S0 无漂移；producer sha `12c264b8…`。**B 本批 2 子 case，未达规模**（S2k1 3窗/18灾点；余 0）；**新可靠性残余**：模型不守"只读轮"、**窗号跳号 {1,3,5} 疑 producer 双重推进边沿（须每 turn 边界去重）**、吞吐 ~46-52s/turn。**C/D `BLOCKED(pending scale+去重)`**；G3 仍按 W9=FAIL（②排序 PASS）。④fail-open 已修、窗口语义已严。

> **§2 G3 状态更新（W11 前置纠偏，2026-11-25；以 note §二十一 为准）**：W10-B "多窗不可产/需改内核/BLOCKED 结构性"**已纠偏**——边界在 prokaryon 帧；真因 `cui/producer.py:857` 无条件清 `buf.changes={}` + S2k1 step 提前 flush ⇒ turn skip ⇒ `window_index=1`（仅测 S2k1）。**W11-A 已修 producer 多窗 turn 核算**（S2k1 `[1,2,3]`、S0 `turn:1,2,3`；RED 旧恒1/GREEN 新1,2,3；S0 无漂移；回归 PASS）。P1 fail-open 修复成立（fs 闭环）。G3 全量待 W11 B(多窗采集)→C(fixture v6)→D 重跑。

> **§2 G3 状态更新（W10，2026-11-25）**：**④失败模式的根因（silent_corruption fail-open）已在产品层修复并经复验闭环**——`cui/core/runtime.py::_content_reachable` fs 分支改走 `FsCas.get` 内容哈希（`GROUP_CONTRACT §4.3`）；红先证 RED旧码 ok=True(AssertionError)/GREEN新码 ok=False；误判 0/50、检出 1.0、回归 201 全过；D-partial 复验 6/6 类各 5/5、silent_corruption 现 fail-closed（`size_only_would_detect=False`+`real_verify_detected=True`）、fs 无 fail-open。**但 G3 四维全量未重跑**：B **`BLOCKED(real_multi_window_not_producible)`**（prokaryon 单窗/会话 ⇒ d 退化、≥60/holdout≥15 未达）⇒ C/D 全量 `BLOCKED(pending B)`。G3 仍按 W9 = **FAIL**（②排序 PASS，①③FAIL）直到多窗+C+D。**未做多窗产品改动（需人类授权 prokaryon/bridge 暴露 per-turn window 边界）**。
| **G4** 校准 + 候选 | 校准可判（Brier/ECE/AUC）+ Pareto 候选可算 | `L3 §5/§6` | `UNDECIDABLE`；回滚 |
| **G5** 目标函数 | `J` 字典序达标（CI 支持） | `L2 §5.2`；`L3 §7` | 未达标→回具体节点；不得进 G6 |
| **G6** 冻结 | 策略卡 8 字段 + 一致性契约五件 + 无漂移矩阵 | `L4 §2/§3` | 未冻结→不进阶段 7 |
| **G7** 产品化 | 一致性 + 通道A + 红队(+MDLT) 全过 + 接线前置 W1–W6 | `L5 §7` | 不得宣称产品可用/九成；一致性失败→回 G6 |

---

## §3 双通道证据纪律

### 通道 A（过饱和机械化）
- 分层 L0–L5；三硬约束：每边界契约最低层钉一次 + 每用户可见流程一条黄金路径 + 每类故障一个注入用例。
- **红先证**：任何判据判绿前须证明能红（RED=期望 `AssertionError`；GREEN=期望通过）；两跑同时成立。
- **唯一入口**：`test_reports/_harness/test_entry_adapter.py`；直跑探针/vitest/playwright 不构成证据；`rc ≠ 产品结论`。

### 通道 B（MDLT，真实路径）
- 四阶段 P0–P3 冻结标识；recipe_id `f38b-stage7-consistency`/`-redteam`；manifest hard。
- 时间墙：单案 ≤120s / 整轮 ≤300s / 单步 ≤30s / stall 30s；资源门 `avail≥6144MB`、RSS≤1GB。
- 判定值四值归并；适配器 `STALL/TIMEOUT` 是过程态，终态归四值之一。

### 红队（对抗验证）
- 8 类（R1–R8），每类**阳对照**（应 FAIL/检出）+ **阴对照**（应 PASS 不误报）双跑。
- 阳不 FAIL 或阴不 PASS = 剧本无效（器械红不转产品红），先修剧本。

---

## §4 盲审（GN-004 独立审查）

- 入口：`task(subagent_type='GN-004')`，独立读取 `PLAN.md` + 四锚 + 关键叶 + 关键证据原文，不得仅接收摘要。
- 要求：指出**硬阻断 / 软阻断 / 偏差**；不发放"通过"；反馈是输入，不是闭合前提。
- 记录：`note.md §四`（轮次、task_id、结论、处置）。
- 处置：硬阻断 → 修订对应产物 → 再审；无法解决 → 闸门包返回主线程（证据+选项+待决问题）。**GN-004 无硬阻断 ≠ 人类批准/产品可用。**

---

## §5 停手条件（命中即停，不得无界调参）

1. **停止规则**（阶段 2 冻结 S-R1..S-R6）命中 → 停并如实登记。
2. **G1 结构性不可对齐**（生产规模 trace 后仍 `NOT_ALIGNABLE`）→ 封顶 `model-conditional` 停调参（须人类 H7 确认）。
3. **资源门**：`avail < 6144MB` 或本进程 RSS > 1GB → 停手不叠加负载。
4. **共享核/桥不可用** → `BLOCKED`，不单方重启共享面（跨线协同）。
5. **同一失败出现 2 次** → 第三次前换手/重派，不重复同一种做法。
6. **单次测试 > 5min** → 禁（须人类显式授权特定轮次）。
7. **证据缺失** → 不得 `PASS`；超时不得写空/PASS/False/空数组。

---

## §6 执行前自检（执行组启动前）

- [ ] **H1（阶段 1 四子部分验收 + 对象/映射批准）已在 E1 产出后裁决？未裁 → 不进阶段 2（E1 入口不依赖 H1）**。
- [ ] 四锚原文已逐份读（spec/topology/tasks/checklist）？未读 → `未进入执行`。
- [ ] `J` 已冻结（SHA256）？未冻结 → 不得跑实验。
- [ ] 一致性契约五件齐备？缺一 → 阶段 7 不得开工。
- [ ] 通道 A 入口/红队剧本/资源护栏就绪？未就绪 → `BLOCKED`。
- [ ] claim 上限已声明（`model-conditional`）？未声明 → 不得出报告。
