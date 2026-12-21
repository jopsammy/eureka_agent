# f38-cui-panguan-system · 组级契约（_contract.md）

> **性质**：规划阶段 M1–M4 + R1 全体 subagent 的**共同约束（组级契约）**。所有产出必须与本文件一致；冲突时以「本文件 + §2 冻结裁决」为准。术语**单点定义**见 §4——其余文件引用，不得另立定义。
> **写面**：仅 `.trae/specs/f38-cui-panguan-system/**`。**禁止**写 `test_reports/**`（只引用）、`.trae/documents/**`、`modules/**`、`opencode/**`、`public/**`、`.eureka/**`。
> **纪律**：不得调用 question；不得越级宣称闭合；不 kill 进程；不重启共享核 4096 / 桥 8770；不改 `opencode/` 基线（需人类授权）；不改 `public/**`（s0601）。

---

## §1 任务标识与定位

| 字段 | 值 |
|---|---|
| 任务标识 | `f38-cui-panguan-system` |
| 支线编号 | **F38** |
| 系统名 | 崔判官系统（cui-panguan-system） |
| 分级 | **L2**（跨域/不可逆/多分支） |
| 定位 | **S5 独立支线**；**历史定位（2026-11-03 前）**：双轨 Track A（当前工程最低兜底安全网）+ Track B（北极星崔判官系统），共享 `00/01`/`03`。**2026-11-04 裁决后**：统一底座 `cui.core` + 双适配；Track A/B 仅作**历史/迁移术语**（活性见 `§14`）。 |
| 三值状态（初始） | **未闭合** |

---

## §2 冻结裁决（10 条，写入 spec，**不得重开**）

| # | 裁决 |
|---|---|
| R1 | **默认运行模式 = safe + 预算熔断**（不确定 → PROTECT；判定/保护率超预算退回「三治理族 + 五时点」保底）。 |
| R2 | **`r_hi = 0.70`**；**`verify=none ∧ watcher=full` 不允许 SKIP**。 |
| R3 | **I-G7（θ 不得减少强制安全点）+ 自报字段降级为非安全证据**：两条都采纳。 |
| R4 | **稀有事件 = 有界审计/探索预算 + 部分识别回退**；**无 π 不点估计、不 SKIP**。 |
| R5 | **550k = 有界 LRU + 外部归并**（586s / 122MB）；**SA 按最终 root**（净变更）口径。 |
| R6 | **D 默认 4h**（`T_review ~ LogNormal(μ≈7.20, σ≈1.90)`，p90≈4.27h + cap 4h，覆盖 88.2%）；**三档滑块 1h/4h/1d + 手动**；钳位 **`[15min, 7d]`**；**滑块只写 θ**；**I-G7 强制五时点不可减**。 |
| R7 | **9.9 = 口径命名常数 `NINE_NINE=9.912`**（`R%·D_exp = α_ret·H·100/2`）；历史称“模型恒等式”，**仅在独立测得 `α_ret` 并给区间时才可讨论**；**不是拟合**；`R(D) = a/D + b`；**D 单位钉死**（D=小时、R=%、`D = D_exp = gap/2`）。 |
| R8 | **灾难两层定义**：`Y_phys = ¬Recoverable ∨ External ∨ ScopeBreach`；`Y_proxy` = 审计信号。 |
| R9 | **无普适最优 D**；给定参数有 `D*`；**局部盆地平坦**（±10% <0.07%），**跨尺度不坦**（D* 跨 5.35 阶）。 |
| R10 | **σ 使用**：`T_review`/body 用**对数正态**；**尾部用 Pareto/GPD**；小样本 `p` 用 Beta/Clopper–Pearson、`λ` 用 Gamma/Garwood；**2σ 升级须除设计效应 DE**；**尾部禁用正态**。 |

---

## §3 修复点归属（**口径在 spec 冻结时定死，工程修复作为任务**）

### 3.1 口径/定义类（**spec 冻结前置条件，不写代码**；落 WP0 / `spec §三` + `01`）
- H0-1 删错误 regret 式（改用精确比 `J(kT*)/J(T*)`）；H0-2 改 RPO 方向（高 λ ⇒ T*↓ ⇒ 风险驱动；RPO 驱动 ⇐ 低 λ/紧 RPO）；
- H0-3 9.9 命名常数定位（历史/条件式“恒等式”仅在独立测 `α_ret` 并给区间时）；H0-4 泄漏口径（模拟器真值 vs 策略输入分离）；
- G1（9.9/D 四口径单点）、G2（验证闸门重定义：null 新闸门 + A8′ 反刷 + bound 字段）、G3（真值/策略输入接口层隔离）；
- G-RPO-4（D 单位钉死）、G6（`R(D)=a/D+b` + 四口径）。

### 3.2 代码/验证类（**支线任务**，可追溯）
- 验证库 v2（去泄漏 + 新 null 闸门 + A8′ 反刷 + bound）→ WP1；
- host I-G7 / 钳位 / 滑块 / 五时点集成测试 → WP1/WP3；
- σ 预算 / DE 校正 → WP1（判据）/ WP4（执行）；
- 550k unique-blob（有界 LRU + 外部归并）→ WP4；
- τ_a / π 实测 → WP4；
- Track A 兜底改造 → WP2。

---

## §4 术语单点定义（**冻结，全文唯一来源**）

| 术语 | 冻结定义 |
|---|---|
| **崔判官系统**（cui-panguan-system） | Madoka 抽象层的后台机械化子部分：记录写、判定锚点、执行稀疏回滚、管理保留与空间。 |
| **三治理族 + 五时点** | 三族 = Geass（契约）/ Homura（状态）/ GN-004（评测）；五时点 = Geass 始、Geass 末、Homura 始、Homura 末、GN-004 始。**统称「三治理族 + 五时点」**，不得写「五族五点」。 |
| **稀疏回滚（四重）** | 稀疏锚点（治理边界打点）/ 稀疏捕获（只记写 + 脏集）/ 稀疏存储（逆向补丁 + CAS + 分层压缩/保留）/ 稀疏恢复（只回滚受影响路径，守卫式）。 |
| **DJCT** | Delta Journal + CAS + Tree；事件流当 WAL；永不扫全树；checkpoint O(1) 发布；守卫式逐路径逆向。 |
| **三维谓词** | `q_event` / `q_write` / `q_effect`（三 watermark）→ `complete / partial / undecidable`。 |
| **D（RPO）** | D 单位 = **小时**；R = **百分比**；**`D = D_exp = gap/2`**；四口径 `D_rpo / D_gap / D_q / D_exp` 混用可差 2–6×。 |
| **9.9** | **口径命名常数 `NINE_NINE=9.912`**（`R%·D_exp = α_ret·H·100/2`，H=90d）；历史称“模型恒等式”，**仅在独立测 `α_ret` 并给区间时可讨论**；**非 [拟合]**、非普适定律。 |
| **`α_ret`（9.9 的 α）** | 9.9 命名常数右端（历史称恒等式）的 `α` = **单断面保留字节 / 工作集**（无量纲；`α_ret≈0.0022` 时 `9.912` 成立）。**与灾难 Pareto 尾指数 `α`（`α∈(1,2)`）同名冲突，正文一律用 `α_ret` 指前者、`α` 专指 Pareto 尾指数。** |
| **`R(D)`** | `R(D) = a/D + b`（一般 `aD^{-p}+b`）；`R·D≈const` 仅当 `bD≪a`。 |
| **`Y_phys` / `Y_proxy`** | `Y_phys = ¬Recoverable ∨ External ∨ ScopeBreach`（真灾难）；`Y_proxy` = 审计信号（回滚/verify_fail/hash_mismatch/错误率跳变/人工标记/上交拒绝/loss_detected）。 |
| **Track A** | eureka **当前工程**最低兜底式改造（off-kernel 事件-WAL sidecar + 五时点强制 checkpoint + 逆向补丁 + 只回滚受影响路径；排除 node_modules/参考仓/产物；不改 opencode 基线）。 |
| **Track B** | eureka **最终产物**（DJCT 后台服务、稀疏保留、R(D)/σ、集群/跨会话去重、产品设置页滑块）。 |
| **证据等级** | `[实证]` 本机实测 / `[推导]` 由假设推出 / `[拟合]` 经验关系 / `[样本]` 本工程样本不具一般性。 |
| **条件值** | `p*` / `λ` / `T*` / `π` / `a,b` / `D*` 均为**条件值**（依赖参数与样本），**不得当普适常数**。 |

---

## §5 工作包与闭合判据（**FC1–FC14 ↔ WP0–WP5，双向覆盖**）

| 工作包 | Task | 内容 |
|---|---|---|
| **WP0** | T0 | spec 冻结（四件套 + 四锚 + 预注册）+ T1 GN-004 就绪 |
| **WP1** | T1 | P0 修正（H0-1..4、G1/G2/G3、G-RPO-4/6、G6）+ 验证库 v2 |
| **WP2** | T2 | Track A 兜底（sidecar + 五时点 + 逆向补丁 + scope 排除 + 共存） |
| **WP3** | T3 | Track B 北极星（DJCT 服务、稀疏保留、R(D)/σ、集群/跨会话、设置页滑块） |
| **WP4** | T4 | 验证/预注册执行（DJCT 回归、550k unique-blob、跨域、null/红先证、R(D) 曲线） |
| **WP5** | T5 | 收口（双轨差异、技术报告章节、GN-004、人类 [V]） |

| # | 闭合判据（可机判/可复算） | 承载 WP | 证据形态 |
|---|---|---|---|
| FC1 | 四件套 + 四锚（00/01/02/03）**+ 双轨文档 `05_双轨工程.md`** 齐备；术语与 `_contract §4` 一致（无第二定义） | WP0 | 静态断言（文件存在 + 关键节存在 + 术语 grep 对账） |
| FC2 | 冻结裁决 R1–R10 逐条落入 spec 且无冲突；修复点归属（§3）入 spec | WP0 | 对账表（10 行 + 归属表） |
| FC3 | 口径修正 H0-1..4 / G1/G2/G3 / G-RPO-4 / G6 在 spec/01 定死；验证库 v2 不再读真值 π1/π0（泄漏检测断言 RED→GREEN） | WP1 | 两跑记录 + 泄漏断言输出 |
| FC4 | I-G7 钳位（`density∈[min,1]`，拒 NaN/±inf）+ 自报降级 + σ 预算/DE host 级集成两跑 | WP1 | host 集成测试 RED/GREEN 记录 |
| FC5 | Track A **五时点强制 checkpoint（I-G7 不可减）** + sidecar 事件保真 + 逆向补丁 + 只回滚受影响路径；目标文件 MD5 前后对账（含 A-1..A-4/A-6 内部闸门） | WP2 | MD5 对账表 + 回滚后快照 + 减点反例 |
| FC6 | Track A 零基线改动（`opencode/` hash 不变）+ 与在飞支线共存（§4.15）+ snapshot:false 维持/可切换 + **G8 失败回退（三治理族 + 五时点；A-5/A-7 内部闸门）** | WP2 | git/hash 断言 + 共存探针 + G8 回退日志 |
| FC7 | Track B DJCT checkpoint O(Δ) 实测（Δ=0/≤10/100）落阈值内（6.4 / 18.6–37.9 / 253.7ms 口径） | WP3 | benchmark JSON |
| FC8 | Track B `R(D)=a/D+b` 曲线可复算；SA 按最终 root（净变更） | WP3 | 曲线 + 计数脚本 |
| FC9 | 集群/跨会话 CAS 去重 + **256-bit OID**（对抗生日） | WP3 | 去重率 + OID 长度断言 |
| FC10 | 设置页滑块三档（1h/4h/1d）+ 手动 + 钳位 [15min,7d]；只写 θ；I-G7 五时点不可减 | WP3 | host 集成 + 钳位/减点反例 |
| FC11 | τ_a / π 实测；稀有事件有界审计/部分识别（无 π 只报区间） | WP4 | 实测记录 + 区间输出 |
| FC12 | 550k unique-blob：有界 LRU + 外部归并（586s / 122MB 口径）可复现 | WP4 | benchmark JSON |
| FC13 | 跨域 + null 对照（null AUROC ≤0.55）+ 红先证两跑（RED=AssertionError）+ R(D) 曲线 | WP4 | 两跑记录 + 跨域表 |
| FC14 | 双轨差异清单 + 技术报告章节 + GN-004 通过/警示放行 + 人类 [V] | WP5 | 差异表 + GN-004 记录 + [V] 记录 |

> **跨点判据**：FC13 横切 WP1（验证库）/WP3（实现）/WP4（执行）；FC1 横切全部。

---

## §6 证据等级纪律

- 凡引用 **9.9** 必标「**口径命名常数 `NINE_NINE=9.912`**」；历史/条件式“恒等式”**仅在独立测 `α_ret` 并给区间时**使用；不得标 [拟合]/定律；
- 凡引用 **`p*` / `λ` / `T*` / `π` / `a,b` / `D*`** 必标「**条件值**」或 [样本]/[推导]；
- 凡 [推导] 结论**必须随假设一起引用**；凡 [样本] **不得外推为一般常数**；
- 凡「普适」表述禁止，除非有跨域证据。

---

## §7 红线（写边界与禁止操作）

- **写面白名单**：`.trae/specs/f38-cui-panguan-system/**`。
- **禁止写入**：`test_reports/**`（引用即可）、`.trae/documents/**`、`modules/**`、`opencode/**`、`public/**`、`.eureka/**`、根 `AGENTS.md`。
- **禁止动作**：调用 question；kill 进程；重启共享核 4096 / 桥 8770；改 `opencode/` 基线；删/改 `public/**`；越级宣称闭合；同文件多人写后写覆盖先写。
- **同文件不同区段**：须先取令牌（本规划阶段按文件切分，见 §10）。

---

## §8 反模式（出现即返工）

1. 把 spec 写成「又一份报告」（无闭合判据/证据/回退）。
2. 把 Track A 写成「先糊一个简版」（它是最小安全网，不是降级交付）。
3. 把 9.9 写成定律、把 `p*/T*` 当普适常数。
4. 四锚与四件套互相矛盾（术语/口径必须单点定义）。
5. 同文件多人写后写覆盖先写。
6. 越级宣称闭合 / 调用 question。
7. 闭合判据写形容词（须可机判/可复算）。

---

## §9 证据与源码路径（只读引用）

**依据文档**（`.trae/documents/`；**9 篇依据 + 1 索引〔文档地图〕**）：
- `20261102_模块0_崔判官系统裁决与北极星方向.md`（9 裁决 + 通用风险本体）
- `20261102_模块0_崔判官系统待修与待裁决登记.md`（活页：P0/P1/P2/P3 + 裁决）
- `20261102_模块0_崔判官系统理论复核摘要.md`（11 问 + H0 硬缺陷）
- `20261102_模块0_崔判官系统RPO与σ摘要.md`（D-1~D-4 + G-RPO）
- `20261102_模块0_崔判官系统北极星设计摘要.md`（Pareto/P5 + 投机矩阵 + 三非 IT 直觉）
- `20261102_模块0_崔判官系统投机泛化摘要.md`（六维/IPW-Beta-UCB/跨域诚实结论）
- `20261102_模块0_崔判官系统数学基础.md`（复杂度/R(D)/T*/指纹/信息论/校准）
- `20261102_模块0_崔判官系统五个裁决点说明.md`（五裁决澄清）
- `20261102_模块0_崔判官系统六维特征工程化说明.md`（E/R/B/O/X/P + Cap + 三值）

**证据目录**（`test_reports/investigation/`）：`snapshot_algo_20261102/`、`cui_panguan_northstar_20261102/`、`cui_spec_generalization_20261102/`、`cui_theory_20261102/`、`cui_rpo_20261102/`。

**源码（只读）**：`opencode/packages/opencode/src/snapshot/index.ts`、`opencode/packages/opencode/src/session/processor.ts`、`opencode/packages/core/src/{git.ts,event.ts,file-mutation.ts,patch.ts}`、`opencode/packages/core/src/filesystem/watcher.ts`。

---

## §10 委派拓扑（规划阶段，按文件切分避免冲突）

```
GL-CPS-SPEC（根 = 主线程/合并者）
├─ M1 思想/理论锚点   写面：00_思想锚点.md、01_理论推导.md
│   ├─ W1.1 思想锚点（稀疏回滚/抗灾止损/事件-WAL/解耦/无 MVP/D=策略变量/防漂移/反模式）
│   └─ W1.2 理论推导（复杂度/R(D)/T*,λ/灾难两层/自指可识别性/σ 对数正态/H0 修正）
├─ M2 双轨工程        写面：05_双轨工程.md（+ 向 GL 交 spec/topology 双轨片段）
│   ├─ W2.1 Track A（sidecar/五时点/逆向补丁/scope/启动停止/失败回退/共存）
│   └─ W2.2 Track B（DJCT/稀疏保留/R(D)/σ/集群去重/设置页滑块/架构/接口/数据模型/部署/f28 对齐）
├─ M3 验证/预注册      写面：02_关键验证.md、03_实验预注册.md
│   ├─ W3.1 关键验证（DJCT 实测/事件保真/550k/验证库/跨域/红队：判据+阈值+证据路径）
│   └─ W3.2 实验预注册（假设/指标/阈值/样本量/null/红先证两跑/停止规则/时间戳/防 p-hacking）
├─ M4 四件套/拓扑      写面：spec.md、topology.md、tasks.md、checklist.md、note.md、README.md
│   ├─ W4.1 spec.md + topology.md
│   ├─ W4.2 tasks.md + checklist.md
│   └─ W4.3 note.md + README.md
└─ R1 spec 红队        写面：R1_redteam.md（只写此文件并回报）
    ├─ W5.1 漂移/漏判据/术语矛盾
    └─ W5.2 委派拓扑/GN-004 就绪/闭合判据可机判性
```

- **每层 2–3 叶；允许再分拆；深度自定。**
- **同文件不同区段须先取令牌；禁止后写覆盖先写**——故按文件切分：M1→00/01，M3→02/03，M2→05，M4→四件套+README，R1→R1_redteam。
- 最终由 **GL-CPS-SPEC 合并、去重、统一术语、填 `tasks.md §四` 台账（含各叶 task_id 逐字）**。
- **内联叶台账口径**：由 lead 在自身上下文内联执行的叶**不单独 spawn，无独立 `task_id`，须在台账显式说明**（以 `tasks.md §四`「叶级执行说明」为准），不得留空冒充「已逐字回填」。

---

## §11 深化轮（v2 · 2026-11-03）——工程可施工化 + 测试可回归 + 拓扑进度最大化

> **性质**：本节的**追加约束**（append-only），**不重开** §2 冻结裁决 R1–R10、§4 术语、§5 既有 FC1–FC14 / WP0–WP5。冲突时：**既有冻结条款优先，本节只在其内深化**。
> **触发**：人类指出四缺口——①工程规格/算法落地太粗；②测试不足（需通道 A + 通道 B + 红队总回归 + 破坏性剧本）；③拓扑不够优；④GN-004 无硬阻断。
> **目标**：把「方向正确」深化为**可施工、可测试、可回归、可审查**；产出 `06_工程规格.md` / `04_测试与红队.md` / `scenarios/**` / `07_GN004_SELFCHECK.md`，并刷新四件套与 02/03/05。

### 11.1 追加闭合判据 FC15–FC18（**不替代 FC1–FC14**；与 WP6 双向覆盖）

| # | 追加闭合判据（可机判/可复算） | 承载 WP | 证据形态 |
|---|---|---|---|
| **FC15** | **工程规格可施工性**：`06_工程规格.md` 同时含 Track A / Track B 的：①进程/部署模型；②事件源与 schema；③存储布局（含 fsync/原子写/GC）；④算法伪代码（ingest/checkpoint/rollback/verify/gc/scope/dedup/CDC）；⑤HostAdapter（五时点/Cap 8 位三态/非法值）；⑥错误码表；⑦预算（延迟/保护率/内存/磁盘/70k·550k）；⑧故障模式表（崩溃点/半写/静默丢/磁盘满/权限/时钟/多写者/服务不可用/G8）；⑨并发/恢复/安全（路径穿越/symlink/UNC/ADS/θ=0·NaN/OID 256）。**每项均有签名/字段/阈值/触发-行为-日志**，静态断言可机判；缺任一 → 不成立 | WP6 | 静态断言（节存在 + 关键字段 grep + 表行数 ≥ 下限）+ 逐项 checklist |
| **FC16** | **测试/剧本/红队可执行**：`04_测试与红队.md` + `scenarios/**` 存在；通道 A 覆盖契约/属性/集成/性能/故障/并发/安全/校准八类且每类有 case 矩阵+阈值；通道 B 有提示词注入范式 + 破坏性/对抗剧本；`runner.py` 有 `--channel A|B`、`--case`、`--deadline`、`--json`；红队回归基线 `case_id → expected verdict → evidence` 完整；**每条新/改判据有红先证两跑 + 器械自检**；覆盖矩阵无未登记空白 | WP6 | 文件存在 + schema 校验 + runner `--list` 输出 + 红先证台账 + 覆盖矩阵 |
| **FC17** | **拓扑/委派可复算**：`topology.md` 新工作图 / 点级矩阵 / 冲突图 / MIS+宽度 / 波次 / 组级契约 / owner 齐备；`tasks.md §四` 台账含「组级包 / 组级 owner」与 `task_id` 列；每波 `[P]` 依据可逐对复算；**无固定级数、无压平中层、无「人为缩宽」**；动态复核记录在案 | WP6 | 矩阵逐对复算 + MIS 重算 + 台账字段断言 + 拓扑自检 A–F |
| **FC18** | **GN-004 无硬阻断就绪**：`07_GN004_SELFCHECK.md` 对照模板逐项自检（§三 FC 覆盖 / §五 对照物 / §六 双通道 / §七 交付前 / 术语 / 证据等级 / 写面 / 未判定项）；**HARD=0**；未判定 Top 5 显式登记；不伪装通过（T1 仍由独立 GN-004 拉起） | WP6 | 自检表 + 术语 grep + 未判定清单 + 「未代 GN-004 裁决」声明 |

> **WP6 定义**：`WP6 = 工程可施工化深化`（对应本轮，不替代 WP0–WP5；V1 冻结门之前完成）。**双向覆盖**：FC15–FC18 均挂 WP6；WP6 至少承载 FC15–FC18 四条（无余）；FC1–FC14 仍按 §5 原映射（无漏）。新增 T6.x 任务见 `tasks.md` 追加批。

### 11.2 本轮写面分区（**逐文件列名；同文件后写覆盖先写 = 违规**）

| 写者 | 精确写面 | 说明 |
|---|---|---|
| **GL-CPS-DEEP**（主线程/合并者） | `_contract.md`（仅追加 §11）、最终合并/校验 | 不改 §1–§10 既有条文；不做叶级撰写 |
| **M1 Track A lead** | `06_工程规格.md`（**基础写者**：Track A + 跨轨共享接口/数据模型/错误码/预算骨架） | 只写 06；不写 04/05/spec/tasks/checklist |
| **M2 Track B lead** | `06B_TrackB_深规格.md`（**临时件**，交付后由 GL 并入 06 并删除）、`05_双轨工程.md`（仅追加 §F 深规格索引，不改 §A–§E） | 不写 06 本体（避免与 M1 同文件并发）；不写 04 |
| **M3 Test & Redteam lead** | `04_测试与红队.md`（新）、`scenarios/**`（新）、`02_关键验证.md`（追加/更新）、`03_实验预注册.md`（追加指标/阈值/剧本/停止规则） | 不写 06/05/四件套 |
| **M4 Integration lead** | `spec.md`、`topology.md`、`tasks.md`、`checklist.md`、`README.md`、`note.md`、`07_GN004_SELFCHECK.md`（新） | 只写七文件；四件套内部串行（spec/topology → tasks/checklist → README/note/07） |
| **R1 red team** | `R1_redteam.md`（仅追加 §七 深化轮复审，不改 §一–§六） | 只写此文件；不改任何规划产物 |

**合并协议**：M2 临时件 `06B_TrackB_深规格.md` → 由 GL 在 M1 完成后**机械追加**至 `06_工程规格.md` 的 `## §B Track B 深规格` 段（保留原文、加来源标注），随后删除临时件；M2 对 `05` 只追加，不覆盖既有 §A–§E。

### 11.3 跨轨规范命名（单点，避免 M1/M2 漂移）

> 下列为**规范接口名/命名空间**；M1/M2/M3 产出必须使用同一拼写，不得另立别名。详细字段由 `06` 定义，本节只钉名。

| 命名空间 | 归属 | 最小方法/字段 | 版本 |
|---|---|---|---|
| `cui.trackA/1.0.0` | Track A | `checkpoint(seq,trigger)` / `rollback(paths,expected_post_image)` / `verify(paths)` / `gc(policy)` / `status()` / `scope_filter(path)` / `health()` | 1.0.0 |
| `cui.signals/1.0.0` | Track B | 五类事件：`action.started` / `action.settled` / `action.failed` / `fs.changed` / `checkpoint.safe_point` | 1.0.0 |
| `cui.djct/1.0.0` | Track B | `capture` / `checkpoint` / `rollback` / `verify` / `gc` / `status` / `calibrate` / `retention` | 1.0.0 |
| `cui.control/1.0.0` | 跨轨统一控制面（薄） | `checkpoint_ref()` / `issue_capability(req)` / `verify_capability(cap)` / `healthz()` / `get_settings()` / `put_settings(req)` | 1.0.0 |
| 错误码 | 跨轨 | `CUI-E-1xx` 输入/路径；`CUI-E-2xx` 存储/CAS；`CUI-E-3xx` journal/恢复；`CUI-E-4xx` 权限/安全；`CUI-E-5xx` 预算/资源；`CUI-E-9xx` 未判定/不可判定 | — |

> **cui.control 方法签名（单点）**：A/B 逐字使用 `checkpoint_ref()` / `issue_capability(req)` / `verify_capability(cap)` / `healthz()` / `get_settings()` / `put_settings(req)`；**不得**再写 `capability_issue` / `capability_verify` / `issue_capability(scope,ttl)` 等别名。
> **`checkpoint_ref()` 载荷（单点）**：完整载荷 = `{root, seq, manifest_oid, coverage}`（本句为唯一权威定义；`06` 方法表/伪代码只引用、不另立载荷）。Track A 控制面与 f28/f37 **仅暴露 `{root, seq}`，显式标注为投影**（完整载荷见本句）；其余处不得并存第三套载荷。
> **错误码单点**：`CUI-E-*` 的编号/名称/返回/可重试/动作**唯一权威 = `06 §1.4`**；`06 §B.7.7` 仅为 Track B 场景映射，**不重定义同号**。为覆盖两轨新增码：`108/109/110`（输入/路径）、`209/210`（树/OID）、`308`（journal）、`406/407`（权限/I-G7）、`506/507/508`（服务/队列/GC）、`905/906/907`（分区/平台/π 区间）。

> **共享口径**：`coverage ∈ {complete,partial,undecidable}`；`Cap ∈ {full,partial,none}`（8 位）；三值 `r_lower ≤ r_hat ≤ r_upper`；`abstain ⇒ ≥PROTECT`；`r_hi=0.70`；D 单位 = 小时、`D=D_exp=gap/2`；9.9 = **口径命名常数**（历史称恒等式；仅在独立测 `α_ret` 并给区间时可讨论）；`α_ret` 与 Pareto `α` 分符号。**任何产出引用这些口径必须逐字一致。**

### 11.4 组级契约与组级包（owner）

| 中层 | 组级包（下游消费） | owner | 组内叶（2–3；可再分拆） |
|---|---|---|---|
| **M1 Track A lead** | **Track A 施工基线包**：`cui.trackA/1.0.0` + 数据模型 + 伪代码 + 错误码 + 预算 + 故障表 | M1 | W1.1 进程/部署/事件源/存储；W1.2 算法/HostAdapter/错误码；W1.3 故障/预算/并发/恢复/安全 |
| **M2 Track B lead** | **Track B 施工基线包**：`cui.signals/1.0.0` + `cui.djct/1.0.0` + 数据模型 + 保留/GC/集群/设置页 | M2 | W2.1 服务分解/数据模型/算法；W2.2 集群/GC/设置页/产品差异/f28；W2.3 接口/版本/幂等/错误码 |
| **M3 Test & Redteam lead** | **测试基线包**：场景 schema + runner CLI + verdict schema + 覆盖矩阵 + 红队回归集 | M3 | W3.1 通道 A；W3.2 通道 B + 破坏性剧本；W3.3 红队总回归 |
| **M4 Integration + Theory lead** | **锚点一致性包**：四件套 + 拓扑 + 台账 + 07 自检；**Theory 子叶** = 理论/预算一致性（00/01 ↔ 06 的 R(D)/σ/9.9/D/预算） | M4 | W4.1 spec+topology（含 Theory 子叶）；W4.2 tasks+checklist；W4.3 README+note+07 |
| **R1 red team** | **红队基线包**：`case_id → expected verdict → evidence` + HARD/SOFT/NIT | R1 | W5.1 漂移/漏判据/术语；W5.2 拓扑/GN-004/可机判性；W5.3 测试/剧本/红队覆盖 |

> **Theory lead 说明**：本轮不新造理论文件（00/01 已落盘）；Theory 职责作为 **M4.W4.1 的子叶** 执行——核对 `06` 的预算/σ/R(D)/9.9/D 与 00/01 一致，产出 `07` 的「理论一致性」节。这样既满足 4 个中层（M1–M4）约束，又不压平 Theory 职能。

### 11.5 拓扑重排（工作图 / 冲突图 / MIS / 波次）

```
GL-CPS-DEEP（根 / 合并者；本线程）
├─ M1 Track A lead ── W1.1 ─ W1.2 ─ W1.3     写面：06
├─ M2 Track B lead ── W2.1 ─ W2.2 ─ W2.3     写面：06B（temp）+ 05 §F
├─ M3 Test lead ───── W3.1 ─ W3.2 ─ W3.3     写面：04 + scenarios/** + 02 + 03
├─ M4 Integ lead ──── W4.1 ─ W4.2 ─ W4.3     写面：spec/topology/tasks/checklist/README/note/07
└─ R1 red team ────── W5.1 ─ W5.2 ─ W5.3     写面：R1_redteam.md（追加）
```

**波次（依赖门，非日历）**：

| 波次 | [P] 组 | 成员 | [P] 可复算依据 |
|---|---|---|---|
| **W1** | `P-D1` | M1、M2、M3 | 写面**两两不相交**：`06`（M1） / `06B`+`05 §F`（M2） / `04`+`scenarios`+`02`+`03`（M3）；无严格依赖（均消费已冻结 `_contract` + 00/01/02/03/05）；装置 = 纯文档/静态，无共享实例 |
| **W1.5** | — | GL 合并 `06B` → `06` | 机械追加（非并行；合并后 06 完整） |
| **W2** | `P-D2` | M4 | M4 只写四件套 + README/note/07，与 W1 写面不相交；依赖 W1/W1.5 产物（读 06/04/05） |
| **W3** | `P-D3` | R1 | 只读 M1–M4 产物 + 只追加 `R1_redteam.md`；与 M4 严格后置（必须消费完整四件套） |
| **W4** | — | GL 终验 + gate package | 只读校验 + 合并记录 |

**MIS（本轮）**：`MIS-D1 = {M1, M2, M3}`（3 点，写面三不相交）；`MIS-D2 = {M4}`（1 点，依赖 D1）；`MIS-D3 = {R1}`（1 点，依赖 D2）。**未人为缩宽**：D1 的 3 路已是当前写面隔离下的最大独立集；M4 内部 3 叶按同文件串行，不与 D1 并行。

**动态复核触发**：每波开始/结束、关键检查点（W1.5 合并后、M4 完成后）、资源变化（avail <6144MB）、M1/M2 接口命名冲突、M3 剧本 schema 变更 → 必须显式回答「串并行/深度/宽度/装置通道是否仍最优」，结论写入 `topology.md §十四` 追加区；不得以「规划没写」拒绝调优。

### 11.6 资源与装置纪律（本轮不变）

- 纯文档/静态为主；若跑小实验：**单次 ≤5min + deadline + 无界循环禁止 + 无窗旗标**（py `creationflags=0x08000000` / node `windowsHide`）。
- live 用**独立 cwd/offset 实例**（不碰共享核 4096 / 桥 8770）；benchmark 用**临时仓**；不 kill 进程；不改 `opencode/` / `public/` / `.eureka/`。
- 资源门：`avail ≥ 6144MB` 决定宽度；资源紧张减宽度/串行/缩分片，**不删除语义层**。

### 11.7 本轮纪律（强化）

1. **不越级宣称闭合**：M1–M4/R1 只在自身委派范围产出；最终闭合由 GL 汇总，GN-004 独立审查后人类裁决。
2. **不调用 question**：遇裁决点返回闸门包（证据 + 选项 + 待决 + 产物路径 + parent_task_id），由 GL 处理。
3. **术语/口径单点**：一切引用 `_contract §4` + 本节 §11.3；新增术语若确需，先在本节登记再使用。
4. **测试判据不得形容词**：阈值/计数/等值/区间/MD5/结构断言；每判据红先证两跑 + 器械自检。
5. **GN-004 自检不代裁决**：`07` 只做就绪自检；T1 仍须独立拉起，**未执行 = 当前不可判定**。
6. **旧表述保留**：四件套/02/03/05 更新走 append-only；被改写的旧表述以引文保留在变更区，不静默覆盖。

### 11.8 三值状态

- 本轮（WP6）初始 = **未闭合**；执行后仍 **未闭合**（仅规划深化完成，T1 与执行期 WP1–WP5 未开始）。
- 不得把「文档齐备」写成「已闭合」；不得把「R1 红队通过」写成「GN-004 通过」。

---

## §12 V1 冻结人类裁决（2026-11-03，append-only）

> **性质**：人类 V1 裁决的**权威登记**（append-only；不重开 §2 R1–R10 / §4 术语 / §5 FC 语义）。人类原话摘要：「批准 V1 冻结」；「不。直接在 modules 独立一个新的模块来放 cui-panguan-system」；「550k 不接受超时，想办法处理」；「T1 剩余 SOFT/NIT 不要求全清，按 CAUTION-PASS 放行」。

### 12.1 V1 状态

- **V1 = 已批准（2026-11-03）**；`spec.md v1.2` 冻结；T1（`08_GN004_T1_20261103.md`）**CAUTION-PASS / HARD=0** 作为冻结前独立审查记录；R2/R3 HARD=0；剩余 SOFT=11 / NIT=8 **登记为非阻断**。
- WP1–WP5 可开工；**仍不宣称闭合**——闭合须各 WP 证据 + V2/V3/V4 + GN-004 T3 + 人类 [V]。

### 12.2 执行写面（覆盖 §7 规划期白名单，仅执行期生效）

- **执行期唯一产品写面 = `modules/模块14_崔判官系统/**`**（新建独立模块；代码 / 测试 / 证据 / 报告 / 基准均落此模块内）。
- **不写**：`modules/模块0_核适配层/**`、`test_reports/**`、`opencode/**`、`public/**`、`.eureka/**`、根 `AGENTS.md`、`.trae/documents/**`。
- **人类单次例外（2026-11-03）**：WP2 root 后端决策说明文档已按人类指令移至 `.trae/documents/20261103_模块14_WP2_root后端决策说明.md`；本支线 spec 内只保留锚点。该文档为人类决策说明，不是产品代码/证据写面；不改变其余 `.trae/documents/**` 禁写。
- 规格 / 锚点写面仍为 `.trae/specs/f38-cui-panguan-system/**`（仅四件套 + V1 记录 + note + 决策锚点）。
- **证据落点 = `modules/模块14_崔判官系统/evidence/**`**（替代 `test_reports/**`）；旧 `test_reports/investigation/*_20261102/` 只读引用。
- 不碰共享核 4096 / 桥 8770；不 kill 进程；主线程是人类信号唯一出口（子代理不得调用 `question`）。

### 12.3 550k 处理（人类裁决：不接受超时）

- **不接受**单轮 >5min 豁免；**不接受**仅靠「拆片」冒充全量。
- 实现目标：550k unique-blob 冷建 / 去重**单轮 ≤5min**（目标 ≤300s），采用：①批量 / 组提交，避免逐 blob fsync；②有界内存（≤1GB，目标 ≤256MB）；③外部归并 / 分片可恢复；④若仍超时，按 ≤5min 分片执行，并同时报告「分片执行」与「规范化全量」两口径，**不得静默改阈值**。
- 证据 = `modules/模块14_崔判官系统/evidence/wp4_550k.json`（墙钟、RSS、分片、去重率、OID 长度）。

### 12.4 模块编号与模块边界

- 新模块 = **`模块14_崔判官系统`**（现有 0–13 已占用；按 rules-2 `模块N_中文名`）。
- 模块级 `AGENTS.md` 不在本批手写（按 §4.6 由 s0301 生成）；本批只建 `README.md` + 代码 + 测试 + 证据。
- 模块内不得 `import` 其他模块的内部实现；跨模块只经 `public/` 契约（本模块当前不新增公共契约，故零跨模块实现依赖）。

---

## §13 深化方向裁决（2026-11-03，append-only）

> **性质**：人类对“自建 / git”讨论的**最终裁决 + 深化轮授权**。本节为权威登记；与 §12 冲突时，以本节新方向为准（§12 的 V1 写面、模块编号、550k 仍有效）。
> **主要关键信息节点**：`.trae/documents/20261103_模块14_WP2_root后端决策说明.md`（含裁决记录 §二十一；深化 spec 以该文档的设计意图为准）。

### 13.1 六项裁决

1. **整体推荐批准，进入细化**；不再停留在 A/B 辩论。
2. **分层 root + HAMT/Merkle + 分片**：`root` 从平铺 manifest 升级为分层 Merkle 根；支持 O(Δ)、子树复用、Merkle proof、分片/集群。
3. **Python 核心 + Rust 热路径 + 纯 Python 回退**：核心语义用 Python；HAMT/Merkle/diff/CAS/550k 等热路径可选 Rust（PyO3/maturin）；纯 Python 后端必须存在并与 Rust 后端逐字节对拍。
4. **IDE 按 CUI 时间线 + 保留 Monaco**：IDE diff 数据源从 `sessionBaseline` 升级为 CUI 的 action/round/session timeline；Monaco DiffEditor 保留；**不做 git diff**。
5. **双轨不区分，统一底座 + 双适配**：**取消 Track A/B 活性双轨**；统一底座 `cui.core`；两个适配器 = `adapters/opencode`（opencode 工程仓）+ `adapters/eurekaagent`（eurekaagent 产物）；相当于做两套适配，不是两套底座。
6. **委派 subagent 深化 spec；GN-004 无硬阻断后提呈裁决**：进入细化轮；深化四件套 + `06`/`04`/scenarios；自审 + GN-004 T1'；HARD=0 后人类裁决。

### 13.2 统一底座 + 双适配（取代旧 Track A/B）

| 层 | 内容 | 说明 |
|---|---|---|
| **cui.core** | journal / checkpoint / root / rollback / coverage / retention / policy | 一套语义；不分 Track A/B |
| **cui.ports** | Storage / Hash / Compression / Clock / Fs / EventSource / Host / Settings / Telemetry | 六边形端口；核心不依赖宿主 |
| **adapters/opencode** | opencode 工程仓宿主适配 | off-kernel、五时点、repo 路径/scope、事件源（SSE/db） |
| **adapters/eurekaagent** | eurekaagent 产物宿主适配 | 产品运行时、设置页/滑块、生命周期、治理/人机信号 |
| **cui.native** | 可选 Rust 热路径 | HAMT/Merkle/diff/CAS/550k；纯 Python 回退 |
| **cui.cli / cui.api** | 人类/LLM 入口 | 受约束回滚、dry-run、verify、审计 |

- **旧 `06 §A`（Track A）/ `§B`（Track B）**：降级为**历史设计输入/迁移参考**，不再是两个并行交付物；其能力由 `cui.core` + 两个适配器吸收。
- **旧 `05_双轨工程.md`**：其 §A 的 `root = git tree OID` 与 §B 的 git plumbing 段落 = **历史设计输入（已被吸收）**；文件头与 §A/§B 前已加历史 banner。活性以 `06 §U` + `11`/`12` 为准；**不得**据此实现 git tree OID root；实际旧数据 = `manifest_oid`，迁移只走 `manifest-v0 → hamt-merkle-v1`（§15.11）。
- **旧 FC5–FC10**：保留为**历史判据引用**；新 FC 按“统一底座 + 双适配”重写；不得删除旧 FC，只能标注“已被新 FC 吸收”。
- **旧 WP1/WP2/WP3 代码与证据**：作为迁移输入；细化 spec 必须给出“保留/重构/废弃”映射。

### 13.3 细化轮写面与委派纪律

- **细化轮唯一写面 = `.trae/specs/f38-cui-panguan-system/**`**（四件套 + `06`/`04`/scenarios + 新增深化文档 + `_contract` 追加）。
- **决策文档** = `.trae/documents/20261103_模块14_WP2_root后端决策说明.md`（只读主信息节点；细化轮不写）。
- **不写**：`modules/**`（细化轮不写产品代码）、`test_reports/**`、`opencode/**`、`public/**`、`.eureka/**`、根 `AGENTS.md`、`.trae/documents/**`（决策文档只读）。
- **委派拓扑**：组级 lead（GL-REFINE）→ 架构/根、运行时/适配器、IDE 时间线、验证/红队 四个中层或叶；文件级隔离；同文件串行；GL 负责四件套合并。
- **审查**：GL 自审 → 主线程拉起 **GN-004 T1'** 独立审查 → HARD=0 → 人类裁决（V1.1/深化冻结）。
- **不越级**：子代理在自身委派范围内可发起 GN-004；越级/人类裁决点返回闸门包；主线程是人类信号唯一出口。

### 13.4 细化轮必须交付

1. 更新后的 `_contract` / `spec` / `topology` / `tasks` / `checklist`（统一底座 + 双适配 + 分层 root + Python/Rust + IDE 时间线）；
2. 深化文档（建议）：`11_统一底座_架构与存储.md`、`12_统一底座_运行时与适配器.md`、`13_统一底座_IDE时间线.md`、`14_统一底座_验证与红队.md`；
3. 新 FC/WP 双向覆盖；旧 FC 迁移标注；
4. GN-004 T1' 就绪包（自检 + 未判定清单）；
5. 迁移映射（旧 WP1/WP2/WP3 → 新底座/适配器）；
6. GN-004 HARD=0 后，主线程向人类提呈裁决。

> **本节之后，所有“Track A/B 双轨”表述均按历史引文处理；活性语义以“统一底座 + 双适配”为准。**

---

## §14 统一底座 + 双适配（细化轮 · append-only，2026-11-04）

> **性质**：人类裁决 §13 的**活性登记 + 细化轮命名/FC/WP 单点**。**不重开** §2 R1–R10、§4 术语、§5 FC1–FC18、§11 深化轮、§12 V1、§13 方向裁决；冲突时 §2/§4/§13 优先，本节只在其内细化。
> **主要关键信息节点**：`.trae/documents/20261103_模块14_WP2_root后端决策说明.md`（§20 讨论 / §21 裁决）。
> **三值**：未闭合；本节完成 ≠ 任何 FC 闭合；须 GN-004 T1' 独立审查 + 人类裁决。

### 14.1 活性命名（逐字；不得另立别名）

| 层 | 规范名 |
|---|---|
| 统一底座 | `cui.core`（`cui.core.journal` / `cui.core.checkpoint` / `cui.core.root` / `cui.core.rollback` / `cui.core.coverage` / `cui.core.retention` / `cui.core.policy`；运行时 `cui.core.runtime`） |
| 端口 | `cui.ports`：`StoragePort` / `HashPort` / `CompressionPort` / `ClockPort` / `FsPort` / `EventSourcePort` / `HostPort` / `SettingsPort` / `TelemetryPort` / `GovernancePort` / `TreePort` / `DiffPort` / `CasPort`（共 13） |
| 适配器 | `cui.adapters.opencode` / `cui.adapters.eurekaagent` / `cui.adapters.fs` / `cui.adapters.sqlite` / `cui.adapters.git`（可选；**完整契约 = §15**；默认关闭；`GitExportPort` 为适配器本地接口，**不计入 core 13 端口**） / `cui.adapters.memory` / `cui.adapters.test` / `cui.adapters.cluster`（可选集群协调；发行包别名 `cui[cluster]`） |
| 原生 | `cui.native`（可选 Rust，PyO3/maturin；纯 Python 回退必须存在） |
| 入口 | `cui.cli` / `cui.api` |
| 活性协议 | `cui.core/1.0.0` / `cui.root/1.0.0` / `cui.signals/1.0.0` / `cui.timeline/1.0.0` / `cui.control/1.0.0` / `cui.adapters.opencode/1.0.0` / `cui.adapters.eurekaagent/1.0.0` / `cui.adapters.git/1.0.0`（可选，§15） / `cui.native/1.0.0` |
| 历史/被吸收 | `cui.trackA/1.0.0` / `cui.djct/1.0.0` / WP3 内部 `cui.tree/1.0.0`（只读兼容；新写入一律走 `cui.core/1.0.0` + `cui.root/1.0.0`） |

### 14.2 端口与依赖规则（单点）

- **13 端口总表**；**9 个 core-必需**：`StoragePort` / `HashPort` / `CompressionPort` / `ClockPort` / `FsPort` / `EventSourcePort` / `HostPort` / `TreePort` / `CasPort`；`SettingsPort` 对 `adapters.eurekaagent` 必需、对 `adapters.opencode` 可选；`TelemetryPort` / `GovernancePort` / `DiffPort` 可选（缺省为安全空实现）。
- **依赖规则**：`cui.core.*` 只依赖 `cui.ports.*` + Python 标准库；**不得** import `cui.adapters.*` / electron / cherry / opencode / eurekaagent 专有模块；不得模块级可变全局、`os.environ`、直接 IO。`cui.adapters.*` 可依赖对应宿主，但**不得反向 import `cui.core`**。**组合根例外 = `cui.api` / `cui.cli` / `cui.compat`**（可 import core + adapters）；**兼容门面（如 `TrackARuntime`）必须放组合根 `cui.compat`/`cui.api`，不得放 `cui.adapters`**。
- **机检**：`tools/check_imports.py` 输出 `cycle=0 / adapter_to_core=0 / host_leak=0 / core_io=0`；任一非 0 → FC20 不成立。

### 14.3 新 FC ←→ 新 WP（追加；**不替代 FC1–FC18 / WP0–WP6**）

| # | 闭合判据（摘要；细则 = `14_统一底座_验证与红队.md` §1） | 承载 WP | 证据形态 |
|---|---|---|---|
| **FC19** | **分层 root/存储**：5 类节点字段、`FANOUT=32`/`MAX_DEPTH=13`、6 个域分离哈希、canonical CBOR、路径规范化 12 类拒绝、rename=删除+新增、9 个算法签名、Merkle proof 二进制+9 步验证、shard key=首组件、并发/GC/版本化/迁移；`SA-U-*` 可机判 | **WP8** | `11` + `06 §U` + `SA-U-*` + `evidence/cui_root/*` |
| **FC20** | **统一底座核心与端口**：7 core 子模块边界（职责/不做什么/输入/输出/状态机/错误码/不变量/证据/消费者）+ 13 端口（9 必需）+ 导入依赖规则；`check_imports` 四项全 0 | **WP7** | `11 §2–§3` + `12 §2/§3` + `evidence/cui/core/import_boundary.json` |
| **FC21** | **双适配器**：`adapters.opencode`（SSE+db 回放 / OOB / 工程仓 scope / 五时点 / `snapshot:false` / 零基线 / 共存 / G8）与 `adapters.eurekaagent`（U1 / 产品运行时 / 设置页三档+手动+钳位 `[0.25h,168h]`+只写 θ+I-G7 / U6 / G8）；差异表行齐；共享判据两适配器同结果；无反向 import | **WP9** | `12` + `evidence/cui/adapters/**` + `diff_matrix.json` |
| **FC22** | **Python 核心 + Rust 热路径 + 纯 Python 回退**：热路径 6 项 + PyO3 10 函数 + fallback 同名 10 函数 + `root/OID/proof` 逐字节相等 + hypothesis ≥1000 + fuzz + 三平台 CI + `pip install cui` 纯 Python / `cui[native]` wheel | **WP10** | `evidence/cui/native/{equivalence,fuzz,packaging}.json` |
| **FC23** | **IDE 时间线**：`cui.timeline/1.0.0` **8 方法 + `get_content` 辅助** + `DiffPort` + hunk 归因确定性 + coverage 三值 + Monaco 保留 + `sessionBaseline` 回退矩阵 12 行；f38 不写 IDE 文件 | **WP11** | `13` + `evidence/cui/ide/timeline.json` |
| **FC24** | **开源解耦**：核心纯（无宿主名/IO/全局/隐式配置）、适配器薄、协议稳（semver + 版本字段）、可选依赖（`cui[git]`/`cui[native]`/`cui[zstd]`/`cui[cluster]`）、安全默认、可观测、文档/许可证；集群为独立可选适配器；`GovernancePort` 注入 | **WP12** | `11 §2/§8.3` + `12 §6` + `evidence/cui/opensource/*` |
| **FC25** | **验证/红队新攻击面 + 双通道**：14 项攻击面（root collision / path traversal / partial write / GC wrong-delete / adapter privilege / IDE misattribution / legacy fallback / proof forgery / shard split-brain / rename confusion / canonical ambiguity / native-Python divergence / config-theta tamper / out-of-band attribution）+ 通道 A/B + 红先证两跑 + 器械自检；覆盖无未登记空白 | **WP13** | `14` + `04 §10` + `scenarios` + `evidence/cui/verify/*` |
| **FC26** | **迁移映射**：旧 WP1/WP2/WP3 全文件 KEEP/REFACTOR/RETIRE + 旧测试保持绿 + 旧证据只作迁移输入 + 冲突 M1–M10 逐条消解 | **WP12** | `11 §9` + `12 §7` + `evidence/cui/migration/{mapping,legacy_tests}.json` |
| **FC27** | **抗灾不变量**（结果级）：RTO（单路径 K=7 p95≤10ms / 整断面 Δ=100 p50≤500ms）+ SA（`R(D)=a/D+b` 可复算 + 最终 root 实测）+ 稀疏恢复（目标 MD5 复原 + 邻域/排除面不变 + 只回滚 affected）+ 事件保真（工具写≥99.9%；bash partial）+ 五时点/coverage 灾难可达性（分类完整、`false_complete==0`） | **WP14** | `14 §1 FC27` + `14 §15` + `evidence/cui_anti_disaster/*` |
| **FC28** | **测试与红队升级可执行**：通道 A 新 surface 矩阵 + 通道 B `B-U-01..08` 接线 + 红队 `RT-U-01..20` + 器械自检/红先证 + 覆盖矩阵无未登记空白 | **WP13** | `20` + `04 §10.8` + `scenarios/**` |
| **FC29** | **性能预注册可复算**：假设/指标/阈值/样本量/warmup/重复/环境/null/红先证/停止规则/时间戳/防 p-hacking；阈值单点（10/50/300；550k 600s/150MB/1GB）；未实测标 `[未实测]` | **WP13** | `19` + `03 §2.8/§10` + `evidence/cui_perf/*` |

**新 WP 定义**：`WP7 统一底座核心与端口` · `WP8 分层 root 与存储` · `WP9 双适配器` · `WP10 Python+Rust+回退` · `WP11 IDE 时间线` · `WP12 开源解耦+迁移` · `WP13 验证/红队新攻击面+双通道` · `WP14 抗灾不变量`。

**双向覆盖（无漏无余）**：FC19→WP8；FC20→WP7；FC21→WP9；FC22→WP10；FC23→WP11；FC24→WP12；FC25→WP13；FC26→WP12；**FC27→WP14；FC28→WP13；FC29→WP13**。反向：WP7→FC20；WP8→FC19；WP9→FC21；WP10→FC22；WP11→FC23；WP12→FC24+FC26；WP13→FC25+FC28+FC29；**WP14→FC27**。

### 14.4 旧 FC 吸收映射（**不删除旧 FC，只追加状态列**）

| 旧 FC | 状态 | 新承载 |
|---|---|---|
| FC5 | **部分吸收** | 机制 → FC20 + FC21；抗灾面（只回滚受影响路径 + 邻域/排除面不变）→ **FC27-C**（§17） |
| FC6 | **已被新 FC 吸收** | FC21 |
| FC7 | **已被新 FC 吸收** | FC19 |
| FC8 | **部分吸收** | 机制 → FC19 + FC20；SA/R(D) → **FC27-B**（§17） |
| FC9 | **已被新 FC 吸收** | FC19 |
| FC10 | **已被新 FC 吸收** | FC20 + FC21 |

> **2026-11-04 假吸收更正（append-only）**：FC19/FC20 **不含 SA**，FC20/FC21 **不含“邻域不变”**；因此 FC8 的 SA 与 FC5 的稀疏恢复**不得**再写“已被 FC19+FC20 / FC20+FC21 完整吸收”，一律指向 **FC27**（§17.1）。旧 FC 行与旧证据保留，不删除。

- FC1–FC4、FC11–FC14 **原语义不变**；FC15–FC18 **保留并扩展**（FC15 的 `06` 新增 `§U`；FC16 的 `04` 新增 §10；FC17 的 `topology` 新增 §十七；FC18 由 `15_GN004_READINESS.md` 承载）。
- 旧 FC5–FC10 证据**保留为历史基线/迁移输入**；**不得**当作 FC19–FC26 的新证据；新证据落 `modules/模块14_崔判官系统/evidence/cui_*`。

### 14.5 错误码增量（只登记；`06 §1.4` 为唯一权威表）

- `CUI-E-1xx` 新增：`111 path_too_long` / `112 segment_too_long` / `113 invalid_unicode` / `114 trailing_slash` / `115 drive_relative` / `116 nul_or_control` / `117 normalization_version_unsupported`。
- `CUI-E-2xx` 新增：`211 shard_not_found` / `212 shard_root_mismatch` / `213 root_hash_mismatch` / `214 collision_bucket_overflow` / `215 proof_size_or_verify` / `216 lock_timeout` / `217 lock_stale_takeover` / `218 root_struct_version_unsupported` / `219 serialization_unsupported` / `220 node_decode_error` / `221 unknown_field` / `222 canonicalization_failed` / `223 path_hash_collision` / `224 shard_merge_conflict` / `225 shard_split_conflict` / `226 gc_aborted` / `227 keep_set_unresolved` / `228 refcount_underflow` / `229 fsync_root_failed` / `230 immutable_overwrite` / `231 generation_regression` / `232 shard_ownership_conflict` / `233 proof_path_mismatch` / `234 bucket_membership_mismatch`。
- `CUI-E-9xx` 新增：`908 root_undecidable_shard` / `909 proof_undecidable_serialization` / `910 gc_undecidable_keep_set` / `911 migration_undecidable_flat_root` / `912 schema_version_unknown` / `913 hash_alg_unavailable` / **`914 git_export_unsupported` / `915 git_tree_root_undecidable` / `916 git_export_hardening_abort`**（§15.8）。
- 既有 `100–110 / 200–210 / 300–308 / 400–407 / 500–508 / 900–907` **不重定义**。

### 14.6 双适配 / 双后端 / IDE / 开源（活性摘要；细则 = `12`/`13`）

- **共享**：`cui.core` 全部 7 模块、13 端口、CAS/root/registry/rollback/coverage/retention/policy 语义、`cui.control` 六方法（逐字：`checkpoint_ref()` / `issue_capability(req)` / `verify_capability(cap)` / `healthz()` / `get_settings()` / `put_settings(req)`；`checkpoint_ref()` 载荷 = `{root, seq, manifest_oid, coverage}`）。
- **差异**：仅事件源、路径/scope、生命周期、设置/UI、治理/权限边界、装置/部署、错误码映射、证据落点由适配器承载；**不得**在适配器内重实现 core 语义。
- **Python/Rust**：热路径 = HAMT/Merkle、批量哈希、tree diff、CAS 批量写/去重、550k 外部归并；PyO3 10 函数；纯 Python 回退必须存在；`root/OID/proof` 逐字节对拍；`pip install cui` 默认纯 Python，`cui[native]` 可选。
- **IDE**：`cui.timeline/1.0.0` = action/round/session 三级；数据源从 `sessionBaseline` 升级；Monaco `createDiffEditor` 保留；**不做 git diff**；无 CUI 会话回退旧 baseline（`legacy ⇒ partial`，禁止静默升降级）。
- **开源**：六边形/端口-适配器；核心不出现 eureka/cherry/opencode/崔判官专名；协议 semver；未知版本 `CUI-E-108`；安全默认（不执行 hooks/filters、路径校验、capability 单次、审计、不默认联网/删除/提权）；集群独立可选；`GovernancePort` 注入。

### 14.7 迁移纪律

- 旧 `cui.trackA/1.0.0` / `cui.djct/1.0.0` / `cui.tree/1.0.0` **只读兼容**；新写入一律 `cui.core/1.0.0` / `cui.root/1.0.0`。
- 旧 `06 §A/§B` 保留为历史设计输入；活性施工语义 = `06 §U` + `11`/`12`/`13`。
- 旧模块保留 **1 个 MINOR 兼容 shim**（放组合根 `cui.compat`/`cui.api`，**不得**放 `cui.adapters` 反向 import core）；`legacy-tests` 车道 **14 个测试文件（在盘 `test_wp*.py` 实测；历史规格写 18，2026-11-04 A 口径收敛见 §19）必须 100% 通过（仅改 import target，不改断言）**；补充测试**只能新增、不能替代**；新代码不得 import 旧模块。
- 旧证据只作迁移输入，**不作** FC19–FC26 新证据。

### 14.8 三值

- 本节 = **未闭合**；WP7–WP14 未开始；GN-004 T1'/R3 已过、**R4 未执行** ⇒ 独立审查 **当前不可判定**；不得把「文档齐备」写成「已闭合」。**20 HARD 修复见 §15–§18 + `21`；不得写 HARD=0。**

---

## §15 Git 适配器契约（cui.adapters.git/1.0.0 · append-only，2026-11-04）

> **性质**：人类 2026-11-04 裁决「Git 6 HARD 全范围修完、不 Defer/Narrow」后的**活性契约**；对 §14.1/§14.2/§14.6 的补充，不重开既有裁决。
> **前提不变**：git 不参与 root 身份、不是 IDE 主源、不是 checkpoint 关键路径；`cui.adapters.git` 默认关闭、可选实现。
> **三值**：本节 = **未闭合 / 当前不可判定**；无实现、无实测；不得计入 FC24 证据。

### 15.1 定位与端口归属

- `cui.adapters.git` = **可选只读导出适配器**；协议 = `cui.adapters.git/1.0.0`（**适配器本地协议**，不是 core 协议）。
- `GitExportPort` = **适配器本地协作接口**（方法见 §15.2）；**不计入 core 13 端口**，不是第 14 个 core port；`cui.core` 不依赖它，`cui.ports` 不新增端口。
- 组合根 `cui.cli` / `cui.api` 可消费 `GitExportPort`；`cui.adapters.git` 不得反向 import `cui.core` 语义实现（仅可依赖 `cui.ports` 契约与标准库/宿主）。
- 默认关闭：`cui[git]` 只声明可选依赖；**安装 `cui[git]` ≠ 系统存在 `git` 二进制**；缺失时适配器 `unavailable`，核心不受影响。

### 15.2 协议版本与方法签名

**协议版本**：`cui.adapters.git/1.0.0`。删方法/改签名/改语义 = MAJOR；新增可选方法/字段 = MINOR；未知版本 → `CUI-E-108`。

```python
class GitExportPort(Protocol):
    def export(self, root_hash: str, scope: "GitExportScope",
               object_format: Literal["sha1", "sha256"], *,
               options: "ExportOptions | None" = None) -> "ExportResult": ...
    def root_to_git(self, root_hash: str, scope: "GitExportScope",
                    object_format: Literal["sha1", "sha256"], *,
                    options: "ExportOptions | None" = None) -> "ExportResult": ...
    def verify_export(self, export_ref: str) -> "VerifyReport": ...
    def list_exports(self, *, root_hash: str | None = None) -> list["ExportIndexRow"]: ...
    def gc_exports(self, *, older_than_s: int = 86400, dry_run: bool = True) -> "GcExportReport": ...
    def capabilities(self) -> "GitCapabilities": ...
```

- `root_to_git` = `export` 的**派生别名**；语义、确定性、丢失矩阵、错误码完全一致；返回 `authoritative=false`；**不构成第二真相源**；**deprecated（兼容命名；v1 保留，未来 MAJOR 移除）**；推荐不使用，仅为兼容历史命名。
- `export` 的输入 `root_hash` 必须是 CUI `global_root_hash`（64 hex SHA-256）；**不得**传 git tree OID。

**CLI（组合根）**：

```text
cui export-git --root <root_hash> --scope <path>... --object-format sha1|sha256 [--out <dir>] [--verify] [--capability <cap>]
cui root-to-git --root <root_hash> --scope <path>... --object-format sha1|sha256
cui show <root_hash>
```

- `cui show` 输出 CUI 清单/树（不是 git）；`cui export-git` 输出 `ExportResult`；`cui root-to-git` 输出派生结果并打印 `authoritative=false` 警告。

### 15.3 数据模型

```jsonc
// GitExportScope
{
  "paths": ["src/", "docs/a.md"],        // CUI canonical 相对路径；文件或目录前缀
  "mode": "explicit",                    // v1 只允许 explicit；不按 .gitignore 过滤
  "exclude_hard": [".git/**", "public/**", ".eureka/**", "**/*.pem", "**/id_rsa*", "**/.env*", "**/credentials*", "**/*.key"]
}

// ExportOptions
{
  "allow_linked_worktree": false,        // 默认 false → linked worktree undecidable
  "verify_after": true,                  // 导出后只读 fsck
  "max_files": 550000,
  "max_bytes": null,                     // 由环境配置；null = 使用默认
  "deadline_ms": 300000                  // 单次 export ≤300s；单次 git 调用 ≤120s
}

// ExportResult
{
  "git_tree_oid": "<40|64 hex|null>",    // 部分导出可为 null
  "git_object_format": "sha1|sha256",
  "loss_matrix": [ {"path":"...", "kind":"file|symlink|dir|unknown", "reason":"lfs_pointer|submodule_gitlink|empty_dir|mode_unsupported|nfd_collision|non_utf8|long_path|junction|deadline|budget|unsupported|alternative_store|shallow_missing|dirty_worktree|other", "disposition":"dropped|degraded|undecidable"} ],
  "export_schema_version": "cui.adapters.git/1.0.0",
  "export_ref": "<export_id>",
  "export_index_key": {"root_hash":"...", "scope_hash":"...", "object_format":"sha1|sha256", "export_schema_version":"cui.adapters.git/1.0.0"},
  "coverage": "complete|partial|undecidable",
  "authoritative": false,
  "warnings": ["..."]
}

// ExportIndexRow（派生索引；可重建）
{
  "export_id": "sha256(\"cui.git.export\\0\" || root_hash || scope_hash || object_format || export_schema_version)",
  "root_hash": "...", "scope_hash": "...",
  "object_format": "sha1|sha256",
  "export_schema_version": "cui.adapters.git/1.0.0",
  "git_tree_oid": "...|null",
  "exported_at": "RFC3339",
  "tool_version": "...",
  "loss_count": 0,
  "coverage": "complete|partial|undecidable",
  "status": "temp|verified|failed",
  "temp_dir_hint": "<relative; non-authoritative>"
}

// VerifyReport
{
  "ok": true, "fsck_exit": 0,
  "checked_tree_oid": "...",
  "git_object_format": "sha1|sha256",
  "missing_objects": [], "dangling_ignored": 0,
  "readonly": true
}

// GcExportReport
{ "dry_run": true, "candidates": ["<export_id>"], "deleted": [], "skipped": [] }

// GitCapabilities
{ "git_binary": "present|absent", "git_version": "...|null",
  "object_formats": ["sha1","sha256"], "plumbing": ["hash-object","mktree","update-index","write-tree","cat-file","ls-tree","fsck"],
  "linked_worktree": false, "lfs": false, "submodule": false }
```

**`scope_hash`** = `sha256(canonical(sorted(normalized paths) || exclude_policy_version))`；`exclude_policy_version` 是硬排除清单的版本号（清单变更 → 新版本 → 新 hash）。

**journal 导出事件**（审计）：

```jsonc
{
  "event": "git.export",
  "root": "<global_root_hash>",
  "git_tree_oid": "<...|null>",
  "git_object_format": "sha1|sha256",
  "scope_hash": "...",
  "export_schema_version": "cui.adapters.git/1.0.0",
  "cmd_digest": "sha256(normalized_cmd_args)[:32]",
  "exit_code": 0,
  "operator": "human|agent|system"
}
```

- **不记录**文件内容、绝对路径、密钥；路径只记 `path_hash`。

### 15.4 确定性、映射与可逆性

- **两套承诺**：`global_root_hash`（64 hex SHA-256、域分离 HAMT/Merkle，见 `11 §4.2`）与 git tree OID（SHA-1 40 / SHA-256 64、git 对象格式）是**不同 Merkle 承诺**；**禁止** `sha256(git_tree_oid)`、**禁止**仅凭 64 hex 判等、**禁止**把 git tree OID 当 `global_root_hash`。
- **唯一映射**：`export(root_hash, scope, object_format)` 从 CUI CAS 重物化 blob/tree 后 `write-tree`；同一输入必须同输出。
- **确定性条件**：CUI canonical path（UTF-8 NFC、`/`、保留大小写）；git tree 排序（目录按 `name/`）；mode 归一（100644/100755/120000）；内容为 CAS 原始字节；`--no-filters`；`core.autocrlf=false`；`core.quotePath=false`；`-z`/raw；固定 `object_format`；不写入时间/作者/commit。
- **可逆性边界**：`git_tree_oid → global_root_hash` 只能重新 ingest 回 CUI CAS 后重算；**当前不实现 import**，故不承诺 round-trip。仅当路径集/mode/kind/内容完整且无丢失维度时才可能相等；否则 `undecidable`。
- **不落权威表**：`export_index` 是**可重建派生索引**；键 `(root_hash, scope_hash, object_format, export_schema_version)`；`global_root_hash` 唯一权威；索引缺失/损坏 → 重新导出重建，**不得**用索引行反推 root。
- `git_tree_oid` **不入** `checkpoint_ref.root`、`ROOT`、rollback 依据、迁移主键。
- `root_format` 活性 = `{manifest-v0, hamt-merkle-v1}`；**保留值 `git-tree-oid` = never-produced**；迁移只走 `manifest-v0 → hamt-merkle-v1`；外部 git-tree 形态 → `CUI-E-915`（若兼旧 flat root → `CUI-E-911`）。

### 15.5 生命周期、并发与锁

状态机：`unavailable → ready → exporting → verified|degraded → closed`。

- `unavailable`：`git` 二进制缺失或版本不支持；`capabilities()` 返回 `git_binary=absent`；调用 `export` → `CUI-E-506`；核心不受影响。
- `ready`：探测到 `git` 与所需 plumbing；未开始导出。
- `exporting`：每个 `export_id` 独立临时目录 `<cui-data>/exports/<export_id>/`；`<export_id>/export.lock` 串行同一键；不同键可并行（受资源门约束）。
- `verified`：`verify_export` 通过（read-only `fsck`）。
- `degraded`：失败/超时/不支持面；保留 `ExportResult` + `loss_matrix`；不自动重试无限循环。
- `closed`：释放临时资源；临时仓按 `gc_exports` 清理。

**隔离目录**：`GIT_DIR=<export_id>/repo.git`；`GIT_WORK_TREE=<export_id>/work`（或 none）；`GIT_INDEX_FILE=<export_id>/index`。**不碰用户 `.git`/index/lock**。

**并发规则**：同 `export_id` 串行；不同 `export_id` 并行度受 `§4.15/§4.16` 资源门约束；不争用户 index；`GIT_OPTIONAL_LOCKS=0`。

### 15.6 安全硬化与互操作政策

**只 invoke plumbing**：`hash-object --no-filters`、`mktree`、`update-index --add --cacheinfo`、`write-tree`、`cat-file`、`ls-tree`、`fsck`（只读）。禁 `add -A`/`commit`/`checkout`/`restore`/`reset`/`clean`/`gc`/`prune`/`push`。

**执行级环境**：

```text
GIT_CONFIG_NOSYSTEM=1
GIT_CONFIG_GLOBAL=<空文件>
GIT_TERMINAL_PROMPT=0
GIT_ASKPASS=
GIT_OPTIONAL_LOCKS=0
GIT_DIR=<temp>/repo.git
GIT_WORK_TREE=<temp>/work
GIT_INDEX_FILE=<temp>/index
```

**执行级配置**：`core.hooksPath=<空目录>`、`core.fsmonitor=false`、`core.autocrlf=false`、`core.quotePath=false`、`core.longpaths` 显式、`core.symlinks` 显式、`protocol.*.allow=never`、`filter.*` 不定义、`alias.*` 不定义。拒绝环境覆盖；检测到注入/逃逸 → `CUI-E-916`。

**deadline/无窗**：单次 git 调用 ≤120s；单次 export ≤300s（≤5min）；无可见窗；超时杀进程树；失败不阻断 checkpoint（`CUI-E-504/506/914`）。

**互操作政策（CUI 为主、git 只读为辅）**：

- 主入口：`cui status` / `cui show <root>` / `cui rollback --dry-run|--apply` / `cui verify`；恢复一律 `cui rollback`。
- git 只读：仅在 `cui export-git` 的隔离临时仓内 `cat-file -t|-p`、`ls-tree -r`、`show <tree_oid>:<path>`、`fsck`。
- `git log` **不适用**（CUI checkpoint 无 commit；导出仓无 commit 历史）；`git restore` **不得作回滚**；`git reflog` 不作真相源。
- **禁止**：`reset --hard`、`clean -fdx`、`checkout .`、`restore .`、`push --force`、`add -A`、无确认 `gc/prune`、对用户仓 `gc/prune`。LLM 不得自由拼 git；如暴露工具，只给只读 allowlist schema。

### 15.7 capability / scope / audit

- **capability**：`export-git` 需**单次** capability，绑定 `{root, paths, ttl}`；过期/已用/越界 → `CUI-E-401/406`。
- **scope**：路径必须在 CUI scope 内且非保护面；**硬排除** `.git/**`、`public/**`、`.eureka/**`、密钥/凭据（`*.pem`/`id_rsa*`/`.env*`/`credentials*`/`*.key` 等，清单可配置）；越界 → `CUI-E-403`（scope_breach）/`CUI-E-404`（protected_path）。
- **audit**：落 journal 事件 `git.export`，字段见 §15.3；**不记录内容/绝对路径**；审计失败 → `partial`，不得 `complete`。
- **导入**：v1 **不实现 import/回写 worktree**；未来若启用，必须只写 CUI CAS、不写 worktree，并另行契约化。

### 15.8 错误码映射（新增 914/915/916；其余复用既有）

| 场景 | 码 |
|---|---|
| 参数/schema/版本无效 | `CUI-E-100` / `CUI-E-108` / `CUI-E-912` |
| CUI OID 长度/格式无效 | `CUI-E-109`（**注意**：git tree OID 不走此校验；40/64 hex 合法） |
| scope 越界 | `CUI-E-403` |
| 保护面/密钥 | `CUI-E-404` |
| capability 无效/过期/越界 | `CUI-E-401` / `CUI-E-406` |
| 磁盘/内存/队列/服务 | `CUI-E-208` / `CUI-E-500` / `CUI-E-501` / `CUI-E-505` / `CUI-E-506` |
| deadline | `CUI-E-504` |
| 对象格式/仓库能力/特性不支持 | **`CUI-E-914 git_export_unsupported`** |
| 外部/历史 root 呈 git-tree 形态、不可映射 | **`CUI-E-915 git_tree_root_undecidable`** |
| 硬化违规/不可信仓库 | **`CUI-E-916 git_export_hardening_abort`** |

> `914/915/916` 为 A 叶保留编号；GL 合并时若与 17/18 号修复冲突，优先保留本节定义并让冲突方换号。

### 15.9 兼容矩阵（三值；完整 33 行 = `16A §三`）

> **规范地位**：完整兼容矩阵 = `16A_Git兼容修复方案.md §三`（33 行，编号 1–33；**规范性附录**）。本表为压缩视图；压缩合并项包括 bare/non-bare/worktree（3→1）、hooks/filters/aliases/fsmonitor（4→1）等；如与本表冲突，**以 `16A §三` 为准**。本表不构成第二权威。

| 维度 | 判定 | 错误码/丢失项 |
|---|---|---|
| SHA-1 仓（40 hex） | 支持 | — |
| SHA-256 仓（64 hex） | 支持；禁止与 `global_root_hash` 判等 | — |
| bare / non-bare / worktree | 支持（只读） | — |
| linked worktree | 不可判定（默认） | `CUI-E-914` |
| submodule（gitlink） | 不可判定 | `loss: submodule_gitlink` |
| LFS | 不可判定（原始 pointer 可按文件导出；解析内容不承诺） | `loss: lfs_pointer` |
| `.gitignore`/ignored/untracked | 支持（CUI 树为准；禁 `add -A`） | — |
| packfile / loose | 支持 | — |
| `index.lock` | 支持（隔离 `GIT_INDEX_FILE`） | — |
| `gc` / `prune` | 拒绝（用户仓）；仅临时导出仓可清 | 策略拒绝 |
| reflog | 拒绝作真相源 | — |
| hooks / filters / aliases / fsmonitor | 拒绝执行 | `CUI-E-916`（若触发） |
| `GIT_DIR`/`GIT_WORK_TREE`/`GIT_INDEX_FILE` | 支持（隔离）；拒覆盖 | `CUI-E-916` |
| `GIT_CONFIG_SYSTEM`/`GLOBAL` | 拒绝读取 | — |
| `safe.directory` | 支持（隔离）/不可判定 | `CUI-E-914` |
| shallow / partial | 不可判定 | `CUI-E-914` |
| alternates / replace / grafts | 不可判定 | `CUI-E-914` |
| 空目录 | 不可判定 | `loss: empty_dir` |
| mode（exec/symlink/gitlink） | exec/symlink 支持；gitlink/特殊 不可判定 | `CUI-E-914` |
| 并发 / 多 worktree | 支持（只读隔离；不同 export_id 可并行） | — |
| CRLF/autocrlf/eol | 拒绝配置影响；原始字节支持 | `CUI-E-916`（配置注入） |
| quotePath | 拒绝（`-z`/raw） | — |
| precomposeunicode / NFD | 拒绝重写；NFD 不可判定 | `CUI-E-914` |
| ignorecase | 拒绝重写；碰撞 `CUI-E-106` | `CUI-E-106` |
| longpaths | 支持（可用时）/不可判定（不截断） | `CUI-E-111/112/914` |
| symlink / junction | symlink 支持；junction 不可判定 | `CUI-E-103/914` |
| UNC / ADS | 拒绝 | `CUI-E-104/105` |
| 路径排序 | 支持（git 规则，不影响 CUI root） | — |

### 15.10 性能与降级

- export **异步/离线**，**不进入 checkpoint 关键路径**。
- 单次 git 调用 deadline ≤120s；单次 export 总 deadline ≤300s；超时杀进程树。
- 预算：`MAX_EXPORT_FILES=550000`、`EXPORT_BATCH_FILES=10000`、`MAX_EXPORT_BYTES` 按环境；超限 → `partial` + `loss_matrix` + 原因。
- 内存目标 ≤256MB、硬 ≤1GB（`CUI-E-505`）；磁盘 `CUI-E-208/500`。
- 部分导出：`coverage=partial/undecidable`；`git_tree_oid` 可为 null；**不得**标 `complete`。
- 不承诺“与文件数无关”；复杂度 `O(N)` + git 对象库性能。

### 15.11 迁移与 root_format

- 旧 Track A 的 `root = git tree OID` = **设计文本，不是实际落盘数据**；实际落盘 = `manifest_oid`（CAS JSON）。
- 迁移只走 `manifest-v0 → hamt-merkle-v1`（M6）；`root_format` 增 `git-tree-oid` **保留值（never-produced）**。
- 外部/历史证据呈 git-tree 形态 → `CUI-E-915`；兼旧 flat root → `CUI-E-911`；**禁止**当 `global_root_hash` 迁移。
- 旧 `05_双轨工程.md`/`06 §A/§B` = 历史设计输入；活性以 `06 §U` + `11`/`12` 为准。

### 15.12 三值

- 本节 = **未闭合 / 当前不可判定**；无实现、无实测；`A-GIT-01..11` 全部 `[计划]`；不得计入 FC24 证据；不代 GN-004、不代人类 [V]。

---

## §16 算法 HARD 活性修复（append-only，2026-11-04）

> **来源**：`17_算法专项审查.md` H-ALG-01..13；人类 2026-11-04 裁决「全范围修完」。本节为**活性权威**；`11 §4`/`12 §5`/`13 §5`/`06 §U` 中与本节冲突的旧表述以本节为准，旧文保留为历史引文（`17A` 为详细 patch 源）。
> **三值**：本节 = **未闭合**；`[未实测]/[未复现]` 标注不得当作通过判据。

### 16.1 发布 O(1)/O(Δ)（H-ALG-01/12）

- v1 `shard_scheme_version=1` = **固定 256 片 hash-range**：`shard_key = sha256(canonical_path)[0]`（uint8，0..255）；`SHARD_COUNT_FIXED=256`。
- `RootNode` **不再含平铺 `shards[]`**；只含 `shard_count=256` + `shard_merkle_root` + `total_entry_count/total_bytes`；shard descriptor 进持久化 `ShardTreeNode`（depth 8，固定完全二叉树）。
- publish = 更新 1 个 shard 叶 + 8 个祖先 + RootNode 的 O(1) 字段；复杂度 `O(Δ·D + log₂256) = O(Δ·D)`（**发布复杂度与 F 无关**；`global_root_hash` 值仍承诺全部内容）。
- `SHARD_MAX_ENTRIES=65536`；超限 `CUI-E-225`（拒绝，不 OOM）；550k 必测「单目录 550k」最坏 fixture。
- 旧首组件分片降为 `shard_tree_format_version=2`（只读，不产新 root）。

### 16.2 哈希闭合（H-ALG-02/03）

- **`INV-NODE-1`**：进入节点 canonical bytes 的字段必须进入对应 `H_*`；不进入 `H_*` 的字段不得作为 CAS 节点序列化字段。
- `H_internal` 纳入 `u64le(subtree_count) || u64le(subtree_bytes)`；`H_shard` 纳入 `entry_count/subtree_bytes/shard_struct_version`。
- `ShardRoot` 只保留 `{shard_key, shard_root_hash, entry_count, subtree_bytes, shard_struct_version}`；`owner_hint/fencing_token` 移入 `ShardLease`（协调记录，不进 CAS）。
- `put_node` 校验字节逐字段等于 `H_*` 前像字段集；同 hash 异字节 → `CUI-E-230`。

### 16.3 proof 信任与绑定（H-ALG-04/05）

- `expected_root_hash` **唯一权威 = 调用方**（可信 `CURRENT`/`checkpoint`）；proof 内嵌副本必须逐字节相等，否则 `CUI-E-213`。
- 步骤 2：`normalize(proof.path) == normalize(expected_path) == path_utf8`，否则 `CUI-E-233`。
- 步骤 2b：`shard_leaf_count == shard_count == 256`，否则 `CUI-E-218/213`。
- `expected_entry_hash` 必须来自可信 `Leaf`/`Bucket` 点查；不得只信 proof 内 `entry_hash`。
- `Leaf.path` = **完整归一化 worktree 相对路径**；`shard_key` 只选片、不裁剪路径；HAMT 键 = `sha256(full canonical path)`。

### 16.4 keep-set 与 GC（H-ALG-06/07）

- `keep_last_n_roots=256`（root 可达集）与 `keep_versions_per_path=7`（每路径版本）**分列**；禁止再用单义 `K=7` 指代两者。
- keep-set = `keep_last_n_roots` 个 root 可达集 ∪ 五时点 horizon ∪ 未过期 lease。
- GC mark 对「对象不存在 / 解码失败 / 哈希不符」**立即 abort**（`CUI-E-226/910`，返回 `{deferred:true,reason}`），不进入 tombstone；只在「存在且可验证」时继续；证明前提「mark 完备性」显式化。

### 16.5 blame provenance（H-ALG-08）

- 每行 provenance = 有序 `action_id` 链；`introduced_by` = 各链首中 seq 最小者；`tuned_by` = 其余；`touched` = 查询区间所有链并集。
- 链长上限 `PROVENANCE_CHAIN_MAX=64`；超限 → `undecidable`；`line_provenance` 可折叠为最新，但归因 API 必须暴露链或全量 `candidate_action_ids`。

### 16.6 阈值与统计诚实（H-ALG-09/10/13）

- **验收门 = `03 §2.1` 的 10/50/300ms**；`11 §4.13` / `06 §U.4.13` 的 20/100/500ms 仅为内部软预算/告警线，**不得作 FC19 通过判据**。
- 550k 验收门 = `03 §2.3` 的 **`T_norm` ≤600s / 150MB 归并 / 1GB 停手**（`T_norm = Σ分片物理跑 + t_merge + t_verify`）；**单次物理跑 ≤300s（S-1）**；300s/256MB 为设计目标（非门）；>300s 单跑须停手拆片或人类受控窗口豁免。
- 9.9 = **口径命名常数**（`NINE_NINE=9.912`）；`ID-99` 只作常数回归，不作模型证据；若要称恒等式，必须独立测 `α_ret` 并给区间。
- DE=5 未校正 18.55% 标 `[未复现]`，不得作事实；判据改 `corrected ≤ 0.05`；`de_false_escalation_rate` 的 corrected/uncorrected 只差 SE 的 DE 因子（同一 `p_hat` 分布）。

### 16.7 Python/Rust 字节口径（H-ALG-11）

- **必须逐字节相等**：`content_oid`、canonical node bytes、`global_root_hash`、proof 结构字节。
- **必须解压后相等**：payload/`Leaf.entry`。
- **仅同 codec 同库内可比**：`object_oid`；跨实现对拍用 `codec="raw"` 或只比 `content_oid`。
- 删除无条件 `test_oid_bytes_equal`；改 `test_content_oid_bytes_equal` + `test_object_oid_equal_when_raw`。
- PyO3 热路径函数 = **10**（不含 `native_version` 元函数）；fallback 同名 10 + 元函数 1。

### 16.8 三值

- 本节 = **未闭合**；上述任一未实测项标 `[未实测]`；不得宣称算法闭合。

---

## §17 意图 / FC27–FC29（append-only，2026-11-04）

> **来源**：`18_意图漂移与过度建设审查.md` H-01 + 人类 2026-11-04 裁决。**CUI 的 first-class 目标 = 灾难安全网**；平台/IDE/开源是支撑，不是替代。FC19–FC26 全绿 = 机制正确 ≠ 抗灾达成。

### 17.1 FC27 抗灾不变量（承载 WP14）

> **结果级判据**：不是「机制存在」，而是「灾难发生时确实能止损、能恢复、能解释」。与 FC19–FC26 并列且不同靶心；FC19–FC26 全绿不自动推出 FC27。

1. **FC27-A RTO**：单路径 `rto_k=7`（每路径 7 版本，**不是** G8 的 3 次失败、**不是** GC 的 `keep_last_n_roots`），**n≥20**，`p95(wall)≤10ms`；整断面 `Δ=100`，**n≥20**，`p50(wall)≤500ms`；热缓存口径；冷缓存不在本阈值内；**p95 若只能 n<20 ⇒ 只报 p50 并标 `[小样本]`，不得判 p95 门**；未测标 `[未实测]`。证据 `evidence/cui_anti_disaster/rto.json`。
2. **FC27-B SA**：`R(D)=a/D+b` 可由证据 `(D_i,R_i)` 复算（`a=(R1-R2)/(1/D1-1/D2)`，`b=R1-a/D1`；残差 ≤ε 显式登记）；SA 按**最终 root 净变更** `retained_bytes(reachable(final_root))/working_set_bytes` 实测并与 100% 对账；不得用发射量/中间态冒充；**不得声称已由 FC19+FC20 吸收**。证据 `sa.json`。
3. **FC27-C 稀疏恢复**：目标 `MD5_after==MD5_before`；邻域集合 `N` 逐项 MD5 不变（`set(N_changed)==∅`）；排除/保护集合 `E` 逐项 MD5 不变；`applied_paths==affected_paths`（或显式子集+原因）；`applied_paths ∩ (N∪E)==∅`；`unexpected_writes==0`；**不得声称已由 FC20+FC21 完整吸收**。证据 `sparse_recovery.json`。
4. **FC27-D 事件保真**：工具写 `reconstructable/actual ≥ 99.9%`；bash `count(bash ∧ coverage==complete)==0`（恒 partial）；记录 `actual_writes/reconstructable/bash_total/bash_complete/bash_partial`。证据 `event_fidelity.json`。
5. **FC27-E 五时点/coverage 灾难可达性**：五个宿主触发点（由适配器映射为不透明 `trigger_id`，core 不枚举）各注入一次崩溃/截断；恢复后 `checkpoint_ref`/`ROOT` 可解释：每个动作 ∈ `protected ∪ unprotected(reason)`，`unclassified_actions==0`；`coverage∈{complete,partial,undecidable}`，`false_complete==0`；`triggers_seen` 与 `triggers_expected` 差集显式归因，`unattributed_missing==0`。证据 `five_timepoint_coverage.json`。

**fails_if**：RTO 超阈值且无诚实标注；SA 不可复算或按中间态计；回滚波及邻域/排除面；`applied_paths` 含未受影响路径；工具写保真<99.9%；bash 被判 complete；存在未分类动作或 `false_complete>0`；五时点缺失未归因；任一证据缺失。

### 17.2 FC28 / FC29

- **FC28 测试与红队升级可执行**（→ WP13）：通道 A 新 surface 矩阵 + 通道 B `B-U-01..08` 接线 + 红队 `RT-U-01..20` + 器械自检/红先证 + 覆盖矩阵无未登记空白。证据 = `20` + `04 §10.8` + `scenarios/**`。
- **FC29 性能预注册可复算**（→ WP13）：假设/指标/阈值/样本量/warmup/重复/环境/null/红先证/停止规则/时间戳/防 p-hacking；阈值单点（10/50/300；550k 600s/150MB/1GB）；未实测标 `[未实测]`。证据 = `19` + `03 §2.8/§10` + `evidence/cui_perf/*`。

### 17.3 core 下移（eureka 产品策略不进 core）

- `cui.core.checkpoint` 只保留「mandatory checkpoint 集合不可减（I-G7）」不变量；五时点枚举移出 core，改由 `HostPort.trigger_id(event) -> str | None` 注入；core 只收不透明 `trigger_id`，不出现宿主专名。
- P5（60s/90d/N=90/K=7）、risk 权重/`r_hi`/`R(D)`/σ → `SettingsPort` / 适配器默认 / `GovernancePort`；core 只收参数化输入。
- `K=7` 三义拆名：`rto_k`（FC27-A）/ `keep_last_n_roots`（GC）/ `keep_versions_per_path`（保留）/ `g8_fail_threshold`（G8）——各自单点，不再共享符号。

### 17.4 三值

- 本节 = **未闭合**；FC27/FC28/FC29 初始三值均为 `未闭合`；RTO/SA/性能未重测前标 `[未实测]`。

---

## §18 测试 / 红队 / 性能升级登记（append-only，2026-11-04）

- **`20_测试与红队升级.md`**：通道 A 新 surface（root/O(1)/O(Δ)/哈希覆盖/proof/GC/shard split-brain/metadata/Python-Rust/git/IDE/性能）+ 通道 B `B-U-01..08` + 红队 `RT-U-01..20` + 器械自检/红先证 + 覆盖矩阵。
- **`19_性能预注册专项.md`**：假设/指标/阈值/样本量/warmup/重复/环境/null/红先证/停止规则/时间戳/防 p-hacking；覆盖 root/550k/RTO/SA/稀疏恢复/事件保真/IDE/native/git/GC。
- **计数口径**：当前 `runner.py --list` 实测 **70（A=48/B=22）**；本轮新增 **29（A=26/B=3）**；新投影 **167（A=135/B=32）**；累计新增 **97（A=87/B=10）**。**本轮不写 YAML**；29 项全部 `[计划]`；167 为投影，`--list` 仍 70。
- **红线**：未写入 runner 的 case 不得计入 `uncovered==[]`；未接 live 执行器 = `UNDECIDABLE`；仅 UI 点选 ≠ 通过；不得以剧本齐备宣称产品通过。

---

## §19 A 口径收口登记（append-only，2026-11-04）

- **迁移缺行修复**：`cui/migration.py::_TRACK_B` 补 `journal.py -> REFACTOR -> cui/core/journal.py`；映射 51 -> 52；`track_b/journal.py` 不再登记为 known gap。
- **legacy 测试计数收敛**：§14.7 原文「18 个测试文件」为规格期估计；在盘 `test_wp*.py` 实测 **14**。原文保留于本节下方引文，活性表述改为 14（证据 = `evidence/cui/migration/legacy_tests.json`）。
- **原文（保真，逐字节引文）**：「`legacy-tests` 车道 **18 个测试文件必须 100% 通过（仅改 import target，不改断言）**」。
- **三值**：本节只登记 A 口径的事实收敛，**不构成** FC19–FC29 / CP5 的闭合声明；环境限制项仍按 [未实测] / UNDECIDABLE 登记。
- **GN-004 R4（2026-11-04）**：独立审查 = **CAUTION-PASS / 警示放行｜HARD=0｜SOFT_BLOCK=0｜SOFT=1｜NIT=5**；完整记录 = `test_reports/f38/gn004_r4_review.md`。治理路径两次返回「当前不可判定」（审查未完成）已登记；补拉 GN-004 子代理完成。**HARD=0 不等于 FC19–FC29 / CP5 / 单元全量闭合；不代人类 [V]。**