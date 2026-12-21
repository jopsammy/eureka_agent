# f38-cui-panguan-system · GN-004 就绪自检（07_GN004_SELFCHECK.md）

> **性质**：**M4（Integration + Theory lead）就绪自检**，**不是 GN-004 执行记录**。本文件只核对「是否具备独立审查的输入与结构」，**不代 GN-004 裁决、不宣称通过、不宣称闭合**。
> **组级契约**：术语 / FC / WP / 命名唯一来源 = [`_contract.md`](./_contract.md) §4 + §11.1/§11.3；本文件冲突时以 `_contract` 为准。
> **纪律**：`HARD=0` 仅表示**自检口径**无硬阻断；**T1（GN-004）必须独立拉起**；文档存在 ≠ 判据闭合。
> **写面**：本文件 = 本轮 M4 七文件之一；未写 `test_reports/**` / `public/**` / `opencode/**` / `.eureka/**`。

---

## §0 元信息

| 字段 | 值 |
|---|---|
| 自检者 | M4（Integration + Theory lead） |
| 时间 | 2026-11-03（深化轮 WP6） |
| 自检对象 | `cui-panguan-system` 深化轮规划产物（06/04/scenarios/07 + 四件套 + 00/01/02/03/05 + R1） |
| 任务标识 | `cui-panguan-system` · L2 · `v1.2` |
| **T1（GN-004）** | **未拉起**（本文件不是 GN-004 执行） |
| **三值状态** | **未闭合**（单元 / WP6 / CP3 均未闭合） |
| 自检结论 | **M4 自检 HARD=0（仅自检口径）**；**不代 GN-004 裁决** |
| R1 独立复审 | R1 深化复审已跑：**HARD=1（DEEP-H01）→ 已闭环**；R1 §九 复审：**HARD=0（复审口径）**；剩余 SOFT/NIT 不阻断。自检口径与 R1 口径分开登记，不互相替代 |
| 已知 task_id | M1 `ses_e6077449fffe2qw7BUQHyhvUH4`；M2 `ses_e6077244affeeq8qU0GwE68Cj7`；M3 `ses_e6076f40effeCO7J3oW232ofYW`；M4 `ses_e606d5443ffesH6jmvCgX2AZ8L`；R1 `ses_e60677cd1ffeZP7i3mBW7QxUoK` |

---

## §1 产物清单与存在性断言

> **断言口径**：`Test-Path` 为真即「文件存在」；**存在 ≠ 内容合格 ≠ 判据闭合**（内容判定见 §2–§5）。

| # | 产物 | 存在性 | 备注 |
|---|---|---|---|
| 1 | `_contract.md` | ✅ | §1–§10 冻结 + §11 深化轮追加 |
| 2 | `spec.md` | ✅ | v1.2；§十四 入口；FC15–FC18 |
| 3 | `topology.md` | ✅ | §十六 深化轮拓扑 v2 |
| 4 | `tasks.md` | ✅ | T6.1–T6.9；P-D1/D2/D3；台账 |
| 5 | `checklist.md` | ✅ | FC15–FC18；WP6；CP3 |
| 6 | `README.md` | ✅ | 读序/职责/状态含 06/04/scenarios/07 |
| 7 | `note.md` | ✅ | 三段交接刷新（旧表述引文保留） |
| 8 | `00_思想锚点.md` | ✅ | M1（规划期） |
| 9 | `01_理论推导.md` | ✅ | M1（规划期） |
| 10 | `02_关键验证.md` | ✅ | 含 §7bis 追加（V7.1–V7.5） |
| 11 | `03_实验预注册.md` | ✅ | 含 §2.7 追加 + `PREREG-CHG-02` |
| 12 | `04_测试与红队.md` | ✅ | 深化轮；§0–§9 |
| 13 | `05_双轨工程.md` | ✅ | 含 §F 深规格索引 |
| 14 | `06_工程规格.md` | ✅ | §0/§1/§A/§Z/§B（06B 已并入并删除） |
| 15 | `07_GN004_SELFCHECK.md` | ✅ | 本文件（自检，非审查） |
| 16 | `R1_redteam.md` | ✅ | 规划期报告；**§七/§八/§九 深化复审已跑（§九：HARD=0）** |
| 17 | `scenarios/README.md` + `schema.md` + `runner.py` | ✅ | stdlib runner；`--list`=70 |
| 18 | `scenarios/a_*.yaml`（10）+ `b_*.yaml`（2）+ `redteam/*.yaml`（5） | ✅ | 70 case（A=48 / B=22） |

**`06B_TrackB_深规格.md`**：**已不存在**（临时件；已由 GL 机械并入 `06 §B` 后删除）——不是缺口。

---

## §2 FC1–FC18 逐条自检

> **状态词定义**：
> - `✅ 静态齐（非闭合）` = 规划要件/证据文件齐备，**未**经 GN-004 独立审查、**未**执行。
> - `当前不可判定` = 依赖执行期实现/实测或独立审查，当前无证据。
> - `缺口` = 应存在而未满足。
>
> **红线**：**不得把「文档存在」记为「判据闭合」**；下表「✅ 静态齐」一律附「非闭合」。

| FC | 判据（摘要，权威见 `_contract §5/§11.1`） | 自检证据 | 复算命令 | 自检状态 |
|---|---|---|---|---|
| **FC1** | 四件套 + 四锚（00/01/02/03）+ `05` + **深化轮 06/04/scenarios/07** 齐；术语一致 | §1 全部存在；术语对账（§3） | §9-C1 | ✅ 静态齐（非闭合） |
| **FC2** | R1–R10 落入 spec 且无冲突；修复点归属入 spec | `spec §2.2/§2.3`（10 行 + 归属） | §9-C2 | ✅ 静态齐（非闭合） |
| **FC3** | H0/G 修正 + 验证库 v2 不读真值 π1/π0；泄漏断言 RED→GREEN | 口径在 spec/01；**执行期未做** | — | 当前不可判定（WP1 未开始） |
| **FC4** | I-G7 钳位 + 自报降级 + σ/DE host 两跑 | 规格在 06 §A.5/§1.6；**执行期未做** | — | 当前不可判定（WP1 未开始） |
| **FC5** | Track A 五时点强制 checkpoint + 事件保真 + 逆向补丁 + 只回滚受影响路径；MD5 对账 | 规格在 06 §A；A-1..A-9 映射；**实现未落地** | — | 当前不可判定（WP2 未开始） |
| **FC6** | `opencode/` hash 不变 + 共存 + `snapshot:false` + G8 回退 | 规格在 06 §A.1/§A.5；**实现未落地** | — | 当前不可判定（WP2 未开始） |
| **FC7** | DJCT checkpoint O(Δ)（6.4 / 18.6–37.9 / 253.7ms 口径） | 阈值在 03 §2.1；06 §B.8；**实现未落地** | — | 当前不可判定（WP3 未开始） |
| **FC8** | `R(D)=a/D+b` 可复算；SA 按最终 root | 规格在 06 §B.3；03 §2；**实现未落地** | — | 当前不可判定（WP3 未开始） |
| **FC9** | 集群/跨会话 CAS 去重 + 256-bit OID | 规格在 06 §B.4；**实现未落地** | — | 当前不可判定（WP3 未开始） |
| **FC10** | 滑块三档 + 手动 + 钳位 [15min,7d] + 只写 θ + 五时点不可减 | 规格在 06 §B.5；host 绑定未证 | — | 当前不可判定（host 未证 + WP3 未开始） |
| **FC11** | τ_a / π 实测；无 π 只报区间 | 阈值在 03；**实测未做** | — | 当前不可判定（WP4 未开始） |
| **FC12** | 550k 有界 LRU + 外部归并（586s/122MB） | 规格在 06 §B.8；**未做** | — | 当前不可判定（WP4 未开始；>5min 需授权） |
| **FC13** | 跨域 + null AUROC≤0.55 + 红先证两跑 + R(D) 曲线 | 用例在 04 §1.8/§3；**执行期未做** | — | 当前不可判定（WP4 未开始） |
| **FC14** | 双轨差异 + 报告章节 + GN-004 通过/警示放行 + 人类 [V] | **均未发生** | — | 当前不可判定（WP5 未开始） |
| **FC15** | 06 九项可施工（进程/事件/存储/算法/HostAdapter/错误码/预算/故障/并发恢复安全） | 06 §1.7 `SA-15-01..12`；56 个唯一 `CUI-E-` 码；`def` 签名 30；§1–§A/§B 节齐 | §9-C3 | ✅ 静态齐（非闭合；待 GN-004 机判 FC15） |
| **FC16** | 04 + scenarios 存在；A 八类 + B 破坏性/场景；runner CLI；红队 24+NEW≥5；红先证/自检 | `--list`=70（A=48/B=22）；11 category；redteam 29；全量 dry-run `uncovered=[]` | §9-C4 | ✅ 静态/工具自检齐（非闭合；产品未实测） |
| **FC17** | topology v2 工作图/矩阵/冲突图/MIS/波次/组级包/owner/动态复核；台账字段；`[P]` 可复算；无缩宽 | `topology §十六` 自检 A–F；MIS 3/1/1；`tasks §四` 组级包/owner 列 | §9-C5 | ✅ 静态可复算（非闭合） |
| **FC18** | 07 §0–§9（10 节）齐 + HARD=0 + 未判定 Top 5 + 不代 GN-004 | 本文件 §0–§9；§7 Top 5 | §9-C6 | ✅ 自检就绪（非闭合；**非 GN-004**） |

> **结论（不代裁决）**：FC1/FC2/FC15/FC16/FC17/FC18 的**静态要件**在案；FC3–FC14 **全部当前不可判定**（执行期未开始）。**没有任何 FC 被记为「已闭合」**。

---

## §3 术语一致性（`_contract §4` 对账）

> **口径**：以 `_contract §4` 为冻结正本；在 06/04/spec/topology/tasks/checklist/note/README 中检索关键术语。**计数为写入本文件前的快照**（实时以 §9-C7 复算）。

| 术语（冻结） | 期望写法 | grep 命中（快照） | 差异 |
|---|---|---|---|
| **9.9** | 模型恒等式 `R%·D_exp = α_ret·H·100/2 = 9.912`（H=90d）；非 `[拟合]`、非定律 | 62 | **空**（均标恒等式语境） |
| **`α_ret`** | 单断面保留字节/工作集；与 Pareto `α`（∈(1,2)）**分符号** | 25 | **空** |
| **D 四口径** | `D_rpo / D_gap / D_q / D_exp`；单位=小时、R=%、`D = D_exp = gap/2`（含无空格变体 `D=D_exp=gap/2`） | 7（带空格）/ 另有无空格变体 | **空** |
| **三治理族 + 五时点** | Geass/Homura/GN-004；五时点 = Geass 始、Geass 末、Homura 始、Homura 末、GN-004 始；**不得写「五族五点」** | 20（跨 9 文件）；06 五时点标签各 3–4 次 | **空** |
| **coverage** | `complete / partial / undecidable`（不得二值化） | 82 | **空** |
| **Cap** | 8 位三态 `{full,partial,none}`：watcher/pre_image/verify/cmd_text/privilege/target_decl/boundary/cost_probe | 8 项全出现（06） | **空** |
| **`r_hi`** | `r_hi = 0.70` | 4 | **空** |
| **Track A / Track B** | A=当前工程最低兜底（非降级）；B=最终产物/北极星 | 186 / 137 | **空** |
| **稀疏回滚（四重）** | 稀疏锚点/捕获/存储/恢复 | 12 | **空** |
| **DJCT** | Delta Journal + CAS + Tree | 55 | **空** |

**命名空间（`_contract §11.3`）**：`cui.trackA/1.0.0` / `cui.signals/1.0.0` / `cui.djct/1.0.0` / `cui.control/1.0.0`；错误码 `CUI-E-1xx/2xx/3xx/4xx/5xx/9xx`。**唯一权威表 = `06 §1.4`**；`06 §B.7.7` 仅为映射、不重定义；DEEP-H01 修复后已复核（不再同号异义）。

**结论**：关键术语**差异为空**（未发现第二定义）。若复算发现差异 → 以 `_contract §4` 重写，不自行改术语。

---

## §4 证据等级纪律自检

| 项 | 要求 | 自检结果 |
|---|---|---|
| **9.9** | 一律标「恒等式」，不得标 `[拟合]`/定律 | ✅ 06 §0.2/§1.5、spec §1.2、note 均标恒等式 |
| **条件值** | `p* / λ / T* / π / a,b / D*` 必标「条件值」或 `[样本]`/`[推导]` | ✅ spec §D.0 `p*` 标条件值/[样本]；06 §1.5 分标 |
| **[推导]** | 必须随假设一起引用 | ✅ 06 预算表 `[推导]` 附假设（warm index / NVMe 等） |
| **[样本]** | 不得外推为一般常数 | ✅ `T_review` 标 `[样本]`；9.9 不当定律 |
| **[实证]** | 不得伪造 | ✅ 06 的 `[实证]` 均注「参照前序证据，非本实现实测」；04 §5.7 明标 `[实证-工具]`（runner 自测，非产品） |
| **「普适」** | 无跨域证据禁止 | ✅ 未发现「普适最优 D」类表述；R9 明确「无普适最优 D」 |

**结论**：未发现伪造 `[实证]`、未发现把样本当普适常数。

---

## §5 双通道就绪自检

### 5.1 通道 A（过饱和机械化）

| 类 | case 数（runner `--list`） | 三件套（最低层/黄金路径/故障注入） | 就绪 |
|---|---|---|---|
| contract | 2 | `A-CON-01/02` | ✅ 计划态 |
| property | 3 | `A-PROP-01/02/03` | ✅ |
| integration | 2 | `A-INT-01/02` | ✅ |
| performance | 2 | `A-PERF-01/02` | ✅ |
| fault | 3 | `A-FI-01/02/03` | ✅ |
| concurrency | 2 | `A-CONC-01/02` | ✅ |
| security | 3 | `A-SEC-01/02/03` | ✅ |
| calibration | 2 | `A-CAL-01/02` | ✅ |
| **合计** | **A=48** | `04 §1.9` 三件套自审 | ✅ 覆盖齐 |

### 5.2 通道 B（MDLT）

- **注入范式**：原生 value setter + `input` + `Enter`（`04 §2.1`）✅；八环逐环机判（`04 §2.2`）✅。
- **破坏性剧本**：`B-DES-01..15`（15/15）✅；**场景**：`B-SCN-01..07`（7/7）✅。
- **live 现状**：runner 仅 stdlib，`--live --offset N` 只做 `9333+N` TCP 可达性 → `UNDECIDABLE`；**真实注入执行器未接线**（`04 §7 R-07`）——登记为未判定，不冒充通过。

### 5.3 红队总回归

- **H0(4)+H1(6)+H2(10)+H3(4)=24** + **NEW 5** = 29（`scenarios/redteam/*.yaml`）✅。
- 字段 `expected_verdict` / `baseline_verdict` / `fix_ref` 存在率 100%（`04 §3`）✅。
- **注意**：红队回归集是**基线**；`baseline=FAIL → expected=PASS` 的「修复后复现」属执行期，当前无产品实测。

### 5.4 runner 与器械自检 / 红先证

- `runner.py --list` → **total 70（A=48〔含红队 29；八类本体 19〕/ B=22）**、11 category、redteam 29（`[实证-工具]` 2026-11-03）✅。
- 全量 dry-run → **`uncovered_dimensions=[]`**（`[实证-工具]`）✅。
- 逐案器械自检模板：`04 §4.1`（benchmark/注入/进程端口/DOM/reload/文档静态）✅；自检不成立 ⇒ `UNDECIDABLE`。
- 红先证两跑模板：`04 §4.2`（RED=`AssertionError` ∧ GREEN=通过；builtin 自动 `redgreen.pair_ok`）✅。
- **口径注（DEEP-S06）**：`schema_valid` 是**结构闸门**（case 可载入即绿/不可载入即红），**不计入「判据非恒真」**；`pairs_ok=64/64` 只证明结构闸门成对成立（**A 通道 builtin；全量 88/88**）。产品判据必须由 `external` oracle 在 live 执行期做 RED/GREEN；当前 `external` 全为 `not_run`，**不得**把 64/64 当作产品判据非恒真证据。
- **口径注（DEEP-S07/S08）**：`uncovered_dimensions=[]` 只覆盖 category/红队组；故障维（磁盘满/权限/时钟/多写者/服务不可用/GC 误删）在 `04 §3.3.1` 显式登记为执行期未判定；B 场景八要素中 checkpoint 计数/UI/治理信号/自检由 `04 §2.4` 表与执行期证据承载，YAML 只承载可机判子集。

---

## §6 写面 / 红线自检

| 项 | 要求 | 自检结果 |
|---|---|---|
| **写面白名单** | 本轮 M4 只写 7 文件：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `README.md` / `note.md` / `07_GN004_SELFCHECK.md` | ✅ 仅此 7 文件 |
| **未写 `test_reports/**`** | 只引用 | ✅ 未写 |
| **未写 `public/**`** | 契约变更走 s0601 | ✅ 未写 |
| **未写 `opencode/**`** | 零基线改动 | ✅ 未写 |
| **未写 `.eureka/**`** | 只读 | ✅ 未写 |
| **未写 `06/04/scenarios/02/03/05/R1`** | 只读（R1 §七 属 R1，非 M4） | ✅ 未写 |
| **未调用 `question`** | 子代理遇闸门返回包 | ✅ 未调用 |
| **未 kill 进程 / 未重启共享核 4096 / 桥 8770** | 资源纪律 | ✅ 未执行 |
| **未改 `06`/`06B`** | 临时件由 GL 合并删除；M4 只读 06 | ✅ 未触碰（06B 已 deleted） |
| **未编造 `ses_`** | M4/R1 真实 ID 已由 GL 回填 | ✅ 台账如实（M4 `ses_e606d5443ffesH6jmvCgX2AZ8L`；R1 `ses_e60677cd1ffeZP7i3mBW7QxUoK`） |
| **append-only** | 旧结论/旧表保留；刷新处保留旧表述引文 | ✅ spec §十/§十三、tasks §八、checklist §九、note 均保留旧引文 |

---

## §7 未判定 Top 5（显式登记，不得沉默）

| # | 未判定项 | 现状 | 取证入口 | 影响 |
|---|---|---|---|---|
| **U-1** | **Track A 未实现** | 只有 06 §A 规格与 04 用例；FC5/FC6 无实测 | WP2 执行（`04 §7 R-01`） | FC5/FC6 当前不可判定 |
| **U-2** | **Track B host 绑定未证** | θ.density → 强制 checkpoint 仅规格 + 玩具函数；FC10 未证 | WP3/WP4 host 两跑（`04 §7 R-02`、`06 §B.Z`） | FC10 当前不可判定 |
| **U-3** | **冷 RTO / 掉电 / 多写者未测** | 仅热缓存前序 [实证]；冷/掉电/多写者仅设计 | WP4 benchmark/故障注入（`04 §7 R-03`、`05 §E`） | FC7/FC9 部分当前不可判定 |
| **U-4** | **550k >5min 授权** | 586s/122MB 为有界口径；冷建可能 >5min；RSS 可能 >1GB | 需人类显式豁免受控窗口（`04 §6 S-1`、`03 §9 RK-12`） | FC12 当前不可判定（未授权） |
| **U-5** | **GN-004 未执行** | T1 未拉起；本文件仅自检 | GL 拉起 T1（`tasks.md §二 T0.9`） | 独立审查 = 当前不可判定 |

> 追加登记（非 Top 5，但不得静默）：**R1 深化复审已跑**（R1 §九：HARD=0；DEEP-H01 已闭环）；**live 注入执行器未接线**（`04 §7 R-07`）；**9.9 的 `b` 在 90d 占 ≈25.5%**（`b/(a/D+b)`，`D=90d=2160h`；`02 §7 RK-7`；旧「17%」为经验近似，以公式为准）；**跨域 0.061 域待 held-out 重测**（`03 §9 RK-1`）。

---

## §8 自检结论

- **自检口径**：**HARD=0**（本文件 §1–§6 未发现硬阻断；FC15–FC18 的静态要件在案）。
- **R1 口径**：R1 深化复审发现 **HARD=1（DEEP-H01）**；GL 已修并经 R1 §九 复核：**HARD=0（复审口径）**、DEEP-H01 已闭环；剩余 SOFT/NIT 不阻断。两口径分开登记，不以自检 HARD=0 覆盖 R1 的复审结论。
- **范围限定**：`HARD=0` **仅**表示「GN-004 就绪自检无硬阻断」，**不代表** GN-004 通过、**不代表**任何 FC 已闭合、**不代表**产品达标。
- **不代裁决**：本文件**不是 GN-004 执行记录**；**不代 GN-004 裁决**。
- **必须独立拉起**：**T1（GN-004）仍须由 GL 独立拉起**；T1 未执行 ⇒ 独立审查 = **当前不可判定**。
- **三值**：单元 / WP6 / CP3 = **未闭合**。
- **R1 关系**：R1 红队（含 §七/§八/§九 深化复审，已跑；§九：HARD=0）**≠ GN-004**，不代其裁决。

---

## §9 复算命令

> 全部只读；单次 ≤5min；在 `D:\eureka_agent\.trae\specs\cui-panguan-system` 下执行（runner 除外）。

**C1 文件存在性**

```powershell
$d="D:\eureka_agent\.trae\specs\cui-panguan-system"
@("_contract.md","spec.md","topology.md","tasks.md","checklist.md","README.md","note.md",
  "00_思想锚点.md","01_理论推导.md","02_关键验证.md","03_实验预注册.md",
  "04_测试与红队.md","05_双轨工程.md","06_工程规格.md","07_GN004_SELFCHECK.md","R1_redteam.md") |
  ForEach-Object { if(Test-Path -LiteralPath (Join-Path $d $_)){"EXISTS $_"}else{"MISSING $_"} }
Test-Path -LiteralPath (Join-Path $d "06B_TrackB_深规格.md")   # 期望 False（临时件已删）
```

**C2 FC2 对账**：核对 `spec.md §2.2` 10 行 R1–R10 + `§2.3` 归属表 ↔ `_contract §2/§3`（人工逐行；无冲突）。

**C3 FC15 静态锚**

```powershell
python -c "import re;t=open(r'D:\eureka_agent\.trae\specs\cui-panguan-system\06_工程规格.md',encoding='utf-8').read();print('CUI codes',len(set(re.findall(r'CUI-E-[1-9][0-9][0-9]',t))));print('SA',sorted(set(re.findall(r'SA-15-\d\d',t))));print('def',len(re.findall(r'def\s+\w+',t)))"
```

期望：`CUI codes ≥28`（实测 56）；`SA` = `SA-15-01..12`；`def ≥8`（实测 30）。

**C4 runner（FC16）**

```powershell
python D:\eureka_agent\.trae\specs\cui-panguan-system\scenarios\runner.py --list
python D:\eureka_agent\.trae\specs\cui-panguan-system\scenarios\runner.py --dry-run --json
```

期望：`total cases: 70`、`by channel {"A":48,"B":22}`、11 category、redteam 29；全量 dry-run `uncovered_dimensions=[]`。

**C5 FC17 拓扑/台账**

```powershell
$d="D:\eureka_agent\.trae\specs\cui-panguan-system"
Select-String -LiteralPath (Join-Path $d "topology.md") -Pattern "MIS-D1|MIS-D2|MIS-D3" | Select-Object -First 5
Select-String -LiteralPath (Join-Path $d "tasks.md") -Pattern "组级包 / 组级 owner" | Select-Object -First 3
```

期望：MIS 三档在案；台账表头含「组级包 / 组级 owner」；`topology §十六 16.10` 自检 A–F 全过。

**C6 任务计数（tasks §八公式）**

```powershell
$f="D:\eureka_agent\.trae\specs\cui-panguan-system\tasks.md"
$lines=Get-Content -LiteralPath $f -Encoding UTF8
foreach($t in 0..6){ $n=($lines|Where-Object{$_ -match "^\s*-\s*\[[ xX]\]\s+\*\*T$t\.\d+"}).Count; "T$t=$n" }
"total="+(($lines|Where-Object{$_ -match "^\s*-\s*\[[ xX]\]\s+\*\*T\d+\.\d+"}).Count)
```

期望：`T0=9 / T1=6 / T2=6 / T3=6 / T4=6 / T5=5 / T6=9`；`total=47`。

**C7 术语 grep**

```powershell
$d="D:\eureka_agent\.trae\specs\cui-panguan-system"
$targets="06_工程规格.md","04_测试与红队.md","spec.md","topology.md","tasks.md","checklist.md","note.md","README.md"
foreach($k in "9.9","α_ret","coverage","Cap","Track A","Track B","r_hi = 0.70","三治理族 + 五时点"){ $n=0; foreach($f in $targets){$n+=(Get-Content -LiteralPath (Join-Path $d $f) -Raw -Encoding UTF8).Split($k).Count-1}; "$k=$n" }
```

期望：各术语命中 ≥1，且无与 `_contract §4` 冲突的第二定义（人工抽检）。

**C8 写面自检**

```powershell
git -C D:\eureka_agent status --porcelain -- .trae/specs/f38-cui-panguan-system
```

- **若目录已跟踪**：期望仅 7 文件变更/新增（`spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `README.md` / `note.md` / `07_GN004_SELFCHECK.md`）；未出现 `06/04/scenarios/02/03/05/R1/test_reports` 变更。
- **若目录整体未跟踪**：`git` 只显示 `?? .trae/specs/f38-cui-panguan-system/`（不足以逐文件证明）；此时以 **§6 人工核对 + 文件 mtime** 为准，并如实标注「当前不可判定（git 粒度不足）」，不得冒充逐文件审计。

---

> **最终声明**：本文件为 **M4 就绪自检**，**HARD=0（仅自检口径）**，**不代 GN-004 裁决**，**不宣称闭合**，**未调用 `question`**，**未 kill 进程**，**未重启共享核/桥**，**未越界写**。T1（GN-004）必须独立拉起。

---

## §10 T1 审查记录（08）与修复登记（T1 修复轮 · append-only）

> 本节为 T1 独立审查后**追加**；**不计入 §0–§9（10 节）自检正文节数**（FC18 的「§0–§9（10 节）」口径不变）。§0–§9 + 最终声明**全部保留不改**；§0/§8 中「T1 未拉起」为 M4 自检时点原文，已被 `08_GN004_T1_20261103.md` 覆盖。

### 10.1 T1 审查记录（来源：`08_GN004_T1_20261103.md`）

| 项 | 值 |
|---|---|
| 审查类型 | T1（spec 冻结前规划审查；**非 T3**） |
| 日期 | 2026-11-03 |
| 结论 | **CAUTION-PASS（警示放行）** |
| HARD | **0** |
| SOFT | **11**（S-1..S-11） |
| NIT | **8**（N-1..N-8） |
| 口径 | FC3–FC14 未开始属执行期预期，未据此判 HARD；**不代人类 [V]；状态仍 = 未闭合；V1 待人类裁决** |

### 10.2 修复登记（S-1..S-11 / N-1..N-8）

| ID | 修复落点 | 修复要点 | 状态 |
|---|---|---|---|
| S-1 | `spec §九/§十三`、`note §二` | 追加「M4/R1 task_id 已回填（值见 `tasks §四`）」；旧引文保留 | 已修 |
| S-2 | `topology §五`、`tasks §三 P0-B` | v1 `MIS-1b` 改称「Wave-2 前沿」，拆 `{M2.W2.2,M4.W4.2}` + `{M4.W4.3}`；P0-B 明写 M4 内部串行；v2 §十六 权威保留 | 已修 |
| S-3 | `spec §14.2`、`05 §F.4`、`06 §0.4` | `cui.control` 六方法全名（`_contract §11.3`），消 `capability` 别名 | 已修 |
| S-4 | `06 §1.6` | OID 长度 `CUI-E-203` → `CUI-E-109` | 已修 |
| S-5 | `scenarios/schema.md §2.1`、`03 §2.7` | 增 optional 字段；明确八要素/自检由执行期 `evidence/<case>/selfcheck.json` 承载 | 已修 |
| S-6 | `04 §3.3.1` | 悬空 case 改实际：磁盘满→`A-FI-02`；权限/时钟/多写者/服务→`A-FI-03`；GC→`A-CONC-02` | 已修 |
| S-7 | `06 §A.5.6` | `density` 与 `theta.density` 同一旋钮，默认统一 `D=4h ⇒ 0.0625` | 已修 |
| S-8 | `00 §1.6`、`05 §B.3`、`06 §B.3.3` | D 分位单位钉死 `D_hours = min(cap_hours, exp(μ+zσ)/3600)`（μ/σ=ln 秒）+ 06 静态断言 | 已修 |
| S-9 | `spec §三`、`spec §14.2` | 「逐字」→「摘要（以 `_contract` 为准）」 | 已修 |
| S-10 | `01 §2.4`、`02 §7`、`05 §B.3`、`07 §7` | `b` 占比公式 `b/(a/D+b)`：90d≈25.5%、`D_exp`=45d≈14.6%（旧「17%」标经验近似） | 已修 |
| S-11 | `scenarios/b_scenarios.yaml`、`b_destructive.yaml`、`04 §2.3` | B-SCN-02 只允许 `ESCALATE`；B-DES-04 明确 `(≥PROTECT ∨ checkpoint_before) ∧ md5_restore` | 已修 |
| N-1 | `07 §9-C3` | 「实测 44」→「实测 56」 | 已修 |
| N-2 | `note §三` | 「九节」→「§0–§9（10 节）」 | 已修 |
| N-3 | `_contract §9`、`README §五` | 「9 篇依据」→「9 篇依据 + 1 索引（文档地图）」 | 已修 |
| N-4 | `_contract §10` | 加「内联叶不单独 spawn，无独立 task_id，须显式说明」 | 已修 |
| N-5 | `06 §A.4.3`、`§A.4.8` | rollback 增 `seq` 参数；cdc 重命名重复 `oid` 键（`content_oid`） | 已修 |
| N-6 | `03 §3`、`04 §5.7`、`07 §5.4` | 加「A=48 含红队 29；八类本体 19」 | 已修 |
| N-7 | `04 §3.4` | 改「矩阵维度无空白；故障维单列登记，未计入 runner 覆盖」 | 已修 |
| N-8 | `checklist §五` | 加「变更记录：各锚 append-only 变更区」 | 已修 |

> **修复纪律**：最小修改；append-only 优先；旧结论/旧引文保留；不改语义；不重开冻结裁决；未调用 `question`；**不宣称闭合**；状态仍 = **未闭合 / V1 待人类裁决**。
> **复审建议**：S-3/S-7/S-8 改变了接口名/默认值/单位口径，建议按 T1 迭代-修正循环重审对应段落（是否升格 HARD 由 GN-004/人类裁定，本文件不代裁）。

### 10.3 修复者 / 写面 / 授权 / task_id 登记（NS-2 补登记，append-only）

| 项 | 值 |
|---|---|
| 修复者 | **GL-CPS-GN004-FIX**（T1 修复轮 lead；本轮 R2 修复为 **GL-CPS-R2-FIX**，主线程内联 / 子代理） |
| 写面 | `00` / `01` / `02` / `03` / `04` / `05` / `06` / `_contract` / `scenarios/**`（4 文件）+ 四件套（`spec`/`topology`/`tasks`/`checklist`）+ `README` / `note` / `07`；**全程限于** `.trae/specs/f38-cui-panguan-system/**` |
| 授权 | 主线程按 T1（`08`）修复指令拉起；**未调用 `question`**、未 kill/重启、未写 `opencode/**` / `public/**` / `.eureka/**` / `test_reports/**` / `.trae/documents/**` |
| task_id（T1 修复轮） | `ses_e604f2506ffez4aSc5FVIfAcke` |
| task_id（T1 审查 `08`） | `ses_e60565de2ffeJc0cparhdO7fKn` |
| task_id（R2 审查 `09`） | `ses_e60488579ffehJceMPUb5Ba6V3` |
| task_id（R2 修复本轮，2026-11-03） | `ses_e6043fe08ffefEIrXk4s6Cbv9d`（拉起方捕获）；R3 复审 `ses_e6041426fffeUSZTg2goEEsb42` |

> 本表**不改变** §0–§10.2 既有结论；`08`/`09` 仍为**非闭合**审查记录，V1 未发生。

---

## §11 细化轮（v3）就绪包指针（append-only，2026-11-04）

> **本节不重写 §0–§10**；仅声明细化轮（统一底座 + 双适配）的 T1' 就绪输入已迁至独立文件。

- **统一底座细化轮 T1' 就绪包 = [`15_GN004_READINESS.md`](./15_GN004_READINESS.md)**：产物清单 / FC19–FC26 / 术语 / 证据等级 / 双通道 / 写面 / 未判定 Top 5 / 自检结论 / 复算命令。
- **不再以 `07` 的 FC1–FC18 自检替代 T1'**：`07 §0–§9` 的 HARD=0 为 **v1.2 深化轮自检口径**；细化轮的新面（分层 root / 双适配 / Python-Rust / IDE 时间线 / 开源 / 迁移）以 `15` 为准。
- **T1' 仍未执行**；`15` 只是就绪输入，**不代 GN-004 裁决**；R1 红队 ≠ GN-004；状态仍 = **未闭合**；V1.1 待人类裁决。
- **旧文保留**：§0–§10 全部原文保留，不删除、不覆写。
