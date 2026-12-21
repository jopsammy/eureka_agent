# f38-cui-panguan-system · 崔判官系统 · 定形面（spec.md）

> **锚位**：本支线**四锚点之「定形面」**（定形 = 本文件 / 结构 = `topology.md` / 执行 = `tasks.md` / 证据 = `checklist.md`）；交接 = `note.md`；索引 = `README.md`。
> **定位**：承载本支线的**目的 / 不变量 / 闭合判据 / 输入输出契约 / 相邻接口 / 双轨边界 / 红线 / 风险 / 回退 / 证据落点**。读者 = 验证者、人类、GN-004、后续 agent。
> **组级契约**：术语、冻结裁决、FC、WP、拓扑、红线的**唯一来源** = [`_contract.md`](./_contract.md)。本文件与之冲突时以 `_contract.md` 为准；本文件只做**引用与投影**，不另立术语定义（满足 FC1）。
> **生命周期**：基线（少变）；新工作走**追加批**（append-only），不覆写已闭合结论。
> **不宣称闭合**：本文件为规划产物；三值 = **未闭合**。

---

## 〇、元信息

| 字段 | 值 |
|---|---|
| 任务标识 | `f38-cui-panguan-system` |
| 支线编号 | **F38** |
| 系统名 | 崔判官系统（cui-panguan-system） |
| 中文名 | 崔判官系统 |
| 分级 | **L2**（跨域 / 不可逆 / 多分支） |
| 版本 | `v1.2`（2026-11-03，深化轮 WP6；旧值引文：`v1` → `v1.1` → **`v1.2`**） |
| 建立日期 | 2026-11-03 |
| 三值状态 | **未闭合**（深化轮不改变） |
| 规划执行者 | `GL-CPS-DEEP` / M4 Integration + Theory lead（深化轮）；旧：`GL-CPS-SPEC`（M4 中层，四件套/拓扑） |
| 独立审查 | **已拉起：`08_GN004_T1_20261103.md`（CAUTION-PASS；HARD=0/SOFT=11/NIT=8）**；状态仍 = 未闭合，V1 待人类裁决；R1 红队 ≠ GN-004 |
| 定位 | S5 独立支线；**历史定位**：双轨 Track A + Track B；**2026-11-04 起 = 统一底座 `cui.core` + 双适配**（Track A/B 仅历史/迁移术语，见 §十六） |
| 组级契约 | [`_contract.md`](./_contract.md)（§1–§10 冻结；§11 深化轮追加） |
| 规划产物 | `00_思想锚点.md` / `01_理论推导.md` / `02_关键验证.md` / `03_实验预注册.md` / `05_双轨工程.md` / **`06_工程规格.md`（深化轮）** / **`04_测试与红队.md`（深化轮）** / **`scenarios/**`（深化轮）** / **`07_GN004_SELFCHECK.md`（深化轮，新建）** / `R1_redteam.md` + 四件套 + `note.md` + `README.md` |

---

## 一、Why（目的与价值判据）

### 1.1 目的

在 Madoka 抽象层下建立**后台机械化的记录-判定-稀疏回滚-保留/空间子系统**（崔判官系统），使 eureka 的长程实践在「大灾难面前可止损」这一核心语境下，具备**可审计、可恢复、可验证**的安全网与最终产物；同时在不改 `opencode/` 基线、不改 `public/**` 的前提下，先以 **Track A 最低兜底**落地，再以 **Track B 北极星**形成最终形态。**（2026-11-04 裁决后：本段为历史设计意图；活性架构 = 统一底座 `cui.core` + 双适配，见 §十六。）**

### 1.2 价值判据（可验收，不写形容词）

1. **能止损**：Track A 在**三治理族 + 五时点**强制 checkpoint，灾难后能只回滚受影响路径，目标文件 MD5 前后对账一致（FC5）；`opencode/` 基线 hash 不变、与在飞支线共存（FC6）。
2. **说法可复算**：`9.9` 以**口径命名常数 `NINE_NINE=9.912`**（`R%·D_exp = α_ret·H·100/2`，H=90d；`α_ret` = 单断面保留字节/工作集，与 Pareto 尾指数 α 不同符号）表述；历史称“模型恒等式”，**仅在独立测 `α_ret` 并给区间时可讨论**；非 `[拟合]`、非普适定律；`D` 单位钉死（D=小时、R=%、`D = D_exp = gap/2`）；四口径 `D_rpo / D_gap / D_q / D_exp` 单点定义（FC2 / FC3）。
3. **北极星可验收**：Track B 的 DJCT checkpoint O(Δ)（Δ=0/≤10/100 → 6.4 / 18.6–37.9 / 253.7ms 口径）、`R(D)=a/D+b` 曲线可复算、集群/跨会话 CAS 去重 + 256-bit OID、设置页三档滑块 + 钳位且只写 θ（FC7–FC10）。
4. **诚实**：无 π 不点估计、不 SKIP；稀有事件只报区间；null 对照 AUROC ≤0.55；红先证两跑（RED = `AssertionError`）；[样本]/[推导] 不冒充一般常数（FC11–FC13）。

> **历史注（2026-11-04）**：上列第 1 条（Track A）与第 3 条（Track B）为**历史价值判据**；裁决后活性价值判据 = **统一底座 `cui.core` + 双适配**（见 §十六 / `_contract §14`）。旧文保留，不删除。
> **2026-11-04 全方位修复（FC27）**：CUI 的 **first-class 目标 = 灾难安全网**；平台/IDE/开源是支撑而非替代。价值判据补 **FC27 抗灾不变量**（RTO / SA / 稀疏恢复 / 事件保真 / 五时点灾难可达性）；**FC19–FC26 全绿 = 平台机制正确 ≠ 抗灾达成**，抗灾达成须 FC27 + 人类 [V]。`_contract §17` / `14 §1 FC27`。

### 1.3 不可接受状态

- 把 9.9 写成定律或 `[拟合]`；把 `p*` / `λ` / `T*` / `π` / `a,b` / `D*` 当普适常数；
- 四锚与四件套互相矛盾（术语/口径出现第二定义）；
- Track A 被做成「先糊一个简版」（降级交付）；
- 无 π 却给点估计、`verify=none ∧ watcher=full` 被允许 SKIP、性能旋钮能减少强制安全点；
- 越级宣称闭合、调用 `question`、写面越界、同文件后写覆盖先写。

---

## 二、不变量（基线，少变）

| # | 不变量 | 理由（为什么不能被便利性侵蚀） |
|---|---|---|
| **J1** | **不改 `opencode/` 基线**（任何内核源码改动须人类显式授权并留痕） | 核是透传层；改基线会让治理判断与能力实现混同，破坏「执行者不是自己裁判」 |
| **J2** | **不改 `public/**`**（契约变更一律走 s0601） | public/ 是契约物理载体；直接编辑会造成跨模块双源漂移 |
| **J3** | **9.9 是口径命名常数 `NINE_NINE=9.912`**（`R%·D_exp = α_ret·H·100/2`，H=90d）；历史称“模型恒等式”，**仅在独立测 `α_ret` 并给区间时可讨论**；**非 `[拟合]`、非普适定律** | 若漂成「拟合/定律」或未测 α_ret 就称恒等式，后续预算与验收会被错误外推 |
| **J4** | **D 单位钉死**：D = 小时、R = 百分比、`D = D_exp = gap/2`；四口径单点定义，混用可差 2–6× | 单位/口径漂移会让 RPO、滑块、预算全部失真 |
| **J5** | **I-G7 不变量**：`mandatory_checkpoints(θ) ⊇ mandatory_checkpoints(baseline)`；宿主钳位 `density∈[min,1]`、拒 NaN/±inf；θ 只能增删**投机点** | 性能旋钮不得把强制安全点清零，否则灾难时无安全点 |
| **J6** | **Track A 非降级（历史）**：Track A 是最小安全网，不是「先糊一个简版」；2026-11-04 后由 FC20/FC21（core+opencode 适配）承接 | 「降级交付」会让最低兜底变成下一次重构的债务 |
| **J7** | **术语单点**：术语唯一来源 = `_contract §4`；其余文件只引用，不另立定义 | 多定义 = 四锚互相矛盾，FC1 直接失败 |
| **J8** | **共享锚点（历史）**：Track A / Track B 共享 `00/01` 与 `03`；2026-11-04 后统一共享 `cui.core` 语义与 `00/01/03` | 各说各话会让底座/适配器漂移成两套语义 |
| **J9** | **证据等级纪律**：`[实证]/[推导]/[拟合]/[样本]` 必随引用；[推导] 随假设、[样本] 不外推 | 无等级 = 用样本冒充普适，复审无法复算 |
| **J10** | **写面白名单**：`.trae/specs/f38-cui-panguan-system/**`；其余路径只读引用 | 越界写会污染他支线与核心资产 |
| **J11** | **不越级宣称闭合 / 不调用 `question` / 同文件后写不覆盖先写** | 违反即流程事故；子代理遇闸门返回闸门包，由上级裁决 |

### 2.1 [V] 价值判断节点（双重闸门：GN-004 独立审查 + 人类裁决）

| # | [V] 节点 | 触发时机 | 说明 |
|---|---|---|---|
| **V1** | **spec 冻结前**（四件套 + 四锚 + 预注册齐备） | WP0 收口、WP1 开工前 | 冻结术语/口径/FC/WP/双轨边界；GN-004 无 HARD + 人类裁决后方可进入 WP1 |
| **V2** | **Track A 上线前** | WP2 收口、执行期首次接入前 | 验证 sidecar 事件保真、逆向补丁、只回滚受影响路径、零基线改动、共存；人类确认「最低兜底可接受」 |
| **V3** | **Track B 交付前** | WP3 收口、WP4 执行前 | 验证 DJCT O(Δ)、R(D)/σ、CAS 去重、OID、滑块 + 钳位 + I-G7；人类确认北极星截面 |
| **V4** | **人类最终 [V]** | WP5 收口、交付前 | 双轨差异清单 + 技术报告章节 + GN-004 T3 通过/警示放行后，人类最终签收 |

> `[V]` 不因 GN-004 通过而免于人类裁决；子代理在自身委派范围内可自行发起并闭环 GN-004，**不得越级自行宣称闭合**；越级/人类裁决点返回闸门包（证据 + 选项 + 待决问题 + 当前产物路径 + `parent_task_id`）→ 逐级向上 → 同一 `task_id` 续接。

### 2.2 冻结裁决 R1–R10（逐条落入，**不得重开**；权威 = `_contract §2`）

| # | 冻结裁决（引用） |
|---|---|
| R1 | **默认运行模式 = safe + 预算熔断**（不确定 → PROTECT；判定/保护率超预算退回「三治理族 + 五时点」保底） |
| R2 | **`r_hi = 0.70`**；**`verify=none ∧ watcher=full` 不允许 SKIP** |
| R3 | **I-G7（θ 不得减少强制安全点）+ 自报字段降级为非安全证据**：两条都采纳 |
| R4 | **稀有事件 = 有界审计/探索预算 + 部分识别回退**；**无 π 不点估计、不 SKIP** |
| R5 | **550k = 有界 LRU + 外部归并**（586s / 122MB）；**SA 按最终 root**（净变更）口径 |
| R6 | **D 默认 4h**（`T_review ~ LogNormal(μ≈7.20, σ≈1.90)`，p90≈4.27h + cap 4h，覆盖 88.2%）；**三档滑块 1h/4h/1d + 手动**；钳位 **`[15min, 7d]`**；**滑块只写 θ**；**I-G7 强制五时点不可减** |
| R7 | **9.9 = 口径命名常数 `NINE_NINE=9.912`**（`R%·D_exp = α_ret·H·100/2`）；历史称“模型恒等式”，**仅在独立测 `α_ret` 并给区间时可讨论**；**不是拟合**；`R(D) = a/D + b`；**D 单位钉死** |
| R8 | **灾难两层定义**：`Y_phys = ¬Recoverable ∨ External ∨ ScopeBreach`；`Y_proxy` = 审计信号 |
| R9 | **无普适最优 D**；给定参数有 `D*`；**局部盆地平坦**（±10% <0.07%），**跨尺度不坦**（D* 跨 5.35 阶） |
| R10 | **σ 使用**：`T_review`/body 用**对数正态**；**尾部用 Pareto/GPD**；小样本 `p` 用 Beta/Clopper–Pearson、`λ` 用 Gamma/Garwood；**2σ 升级须除设计效应 DE**；**尾部禁用正态** |

### 2.3 修复点归属（引用 `_contract §3`；口径在 spec 冻结时定死，工程修复作为任务）

- **口径/定义类（WP0 / 本文件 + `01`，不写代码）**：H0-1 删错误 regret 式（改用精确比 `J(kT*)/J(T*)`）；H0-2 改 RPO 方向（高 λ ⇒ T*↓ ⇒ 风险驱动）；H0-3 9.9 命名常数定位（历史/条件式“恒等式”仅在独立测 `α_ret` 并给区间时）；H0-4 泄漏口径；G1（9.9/D 四口径单点）、G2（验证闸门重定义：null 新闸门 + A8′ 反刷 + bound 字段）、G3（真值/策略输入接口层隔离）、G-RPO-4（D 单位钉死）、G6（`R(D)=a/D+b` + 四口径）。
- **代码/验证类（支线任务，可追溯）**：验证库 v2（去泄漏 + 新 null 闸门 + A8′ 反刷 + bound）→ WP1；host I-G7 / 钳位 / 滑块 / 五时点集成测试 → WP1/WP3；σ 预算 / DE 校正 → WP1（判据）/ WP4（执行）；550k unique-blob → WP4；τ_a / π 实测 → WP4；Track A 兜底改造 → WP2。

---

## 三、闭合判据 FC1–FC14（摘要，以 `_contract §5` 为准；含承载 WP、证据形态）

| # | 闭合判据（可机判/可复算） | 承载 WP | 证据形态 |
|---|---|---|---|
| FC1 | 四件套 + 四锚（00/01/02/03）**+ `05_双轨工程.md`** 齐备；术语与 `_contract §4` 一致（无第二定义） | WP0 | 静态断言（文件存在 + 关键节存在 + 术语 grep 对账） |
| FC2 | 冻结裁决 R1–R10 逐条落入 spec 且无冲突；修复点归属（§3）入 spec | WP0 | 对账表（10 行 + 归属表） |
| FC3 | 口径修正 H0-1..4 / G1/G2/G3 / G-RPO-4 / G6 在 spec/01 定死；验证库 v2 不再读真值 π1/π0（泄漏检测断言 RED→GREEN） | WP1 | 两跑记录 + 泄漏断言输出 |
| FC4 | I-G7 钳位（`density∈[min,1]`，拒 NaN/±inf）+ 自报降级 + σ 预算/DE host 级集成两跑 | WP1 | host 集成测试 RED/GREEN 记录 |
| FC5 | Track A **五时点强制 checkpoint（I-G7 不可减）** + sidecar 事件保真 + 逆向补丁 + 只回滚受影响路径；目标文件 MD5 前后对账 | WP2 | MD5 对账表 + 回滚后快照 + 减点反例 |
| FC6 | Track A 零基线改动（`opencode/` hash 不变）+ 与在飞支线共存（§4.15）+ snapshot:false 维持/可切换 + **G8 失败回退** | WP2 | git/hash 断言 + 共存探针 + G8 回退日志 |
| FC7 | Track B DJCT checkpoint O(Δ) 实测（Δ=0/≤10/100）落阈值内（6.4 / 18.6–37.9 / 253.7ms 口径） | WP3 | benchmark JSON |
| FC8 | Track B `R(D)=a/D+b` 曲线可复算；SA 按最终 root（净变更） | WP3 | 曲线 + 计数脚本 |
| FC9 | 集群/跨会话 CAS 去重 + **256-bit OID**（对抗生日） | WP3 | 去重率 + OID 长度断言 |
| FC10 | 设置页滑块三档（1h/4h/1d）+ 手动 + 钳位 [15min,7d]；只写 θ；I-G7 五时点不可减 | WP3 | host 集成 + 钳位/减点反例 |
| FC11 | τ_a / π 实测；稀有事件有界审计/部分识别（无 π 只报区间） | WP4 | 实测记录 + 区间输出 |
| FC12 | 550k unique-blob：有界 LRU + 外部归并（586s / 122MB 口径）可复现 | WP4 | benchmark JSON |
| FC13 | 跨域 + null 对照（null AUROC ≤0.55）+ 红先证两跑（RED=AssertionError）+ R(D) 曲线 | WP4 | 两跑记录 + 跨域表 |
| FC14 | 双轨差异清单 + 技术报告章节 + GN-004 通过/警示放行 + 人类 [V] | WP5 | 差异表 + GN-004 记录 + [V] 记录 |

> **细化轮吸收注（2026-11-04，append-only）**：FC5–FC10 行**原文保留**；其活性判据**部分/已被**新 FC 吸收——**FC5 部分吸收**（机制→FC20+FC21；抗灾面→FC27-C）；FC6→FC21；FC7→FC19；**FC8 部分吸收**（机制→FC19+FC20；SA/R(D)→FC27-B）；FC9→FC19；FC10→FC20+FC21。详见 §十六 / `_contract §14.4`；旧证据降为历史基线/迁移输入。

> **跨点判据**：FC13 横切 WP1（验证库）/ WP3（实现）/ WP4（执行）；FC1 横切全部。
> **判据粒度**：每条判据至少映射一个工作包；每个工作包至少承载一条判据——双向覆盖见 `checklist.md §一`（无漏无余）。

### 3.1 追加闭合判据 FC15–FC18（深化轮 v2，**追加判据，不替代 FC1–FC14**）

> **来源**：逐字抄 `_contract §11.1`；承载 WP6（工程可施工化深化）。**不重开/不改写** FC1–FC14。双向覆盖以两表呈现：FC1–FC14（§三上文）+ FC15–FC18（本表）。

| # | 追加闭合判据（可机判/可复算） | 承载 WP | 证据形态 |
|---|---|---|---|
| **FC15** | **工程规格可施工性**：`06_工程规格.md` 同时含 Track A / Track B 的：①进程/部署模型；②事件源与 schema；③存储布局（含 fsync/原子写/GC）；④算法伪代码（ingest/checkpoint/rollback/verify/gc/scope/dedup/CDC）；⑤HostAdapter（五时点/Cap 8 位三态/非法值）；⑥错误码表；⑦预算（延迟/保护率/内存/磁盘/70k·550k）；⑧故障模式表（崩溃点/半写/静默丢/磁盘满/权限/时钟/多写者/服务不可用/G8）；⑨并发/恢复/安全（路径穿越/symlink/UNC/ADS/θ=0·NaN/OID 256）。**每项均有签名/字段/阈值/触发-行为-日志**，静态断言可机判；缺任一 → 不成立 | WP6 | 静态断言（节存在 + 关键字段 grep + 表行数 ≥ 下限）+ 逐项 checklist |
| **FC16** | **测试/剧本/红队可执行**：`04_测试与红队.md` + `scenarios/**` 存在；通道 A 覆盖契约/属性/集成/性能/故障/并发/安全/校准八类且每类有 case 矩阵+阈值；通道 B 有提示词注入范式 + 破坏性/对抗剧本；`runner.py` 有 `--channel A\|B`、`--case`、`--deadline`、`--json`；红队回归基线 `case_id → expected verdict → evidence` 完整；**每条新/改判据有红先证两跑 + 器械自检**；覆盖矩阵无未登记空白 | WP6 | 文件存在 + schema 校验 + runner `--list` 输出 + 红先证台账 + 覆盖矩阵 |
| **FC17** | **拓扑/委派可复算**：`topology.md` 新工作图 / 点级矩阵 / 冲突图 / MIS+宽度 / 波次 / 组级契约 / owner 齐备；`tasks.md §四` 台账含「组级包 / 组级 owner」与 `task_id` 列；每波 `[P]` 依据可逐对复算；**无固定级数、无压平中层、无「人为缩宽」**；动态复核记录在案 | WP6 | 矩阵逐对复算 + MIS 重算 + 台账字段断言 + 拓扑自检 A–F |
| **FC18** | **GN-004 无硬阻断就绪**：`07_GN004_SELFCHECK.md` 对照模板逐项自检（§三 FC 覆盖 / §五 对照物 / §六 双通道 / §七 交付前 / 术语 / 证据等级 / 写面 / 未判定项）；**HARD=0**；未判定 Top 5 显式登记；不伪装通过（T1 仍由独立 GN-004 拉起） | WP6 | 自检表 + 术语 grep + 未判定清单 + 「未代 GN-004 裁决」声明 |

> **WP6 定义**：`WP6 = 工程可施工化深化`（对应本轮，不替代 WP0–WP5；V1 冻结门之前完成）。**双向覆盖**：FC15–FC18 均挂 WP6；WP6 至少承载 FC15–FC18 四条（无余）；FC1–FC14 仍按 §5 原映射（无漏）。新增 T6.x 任务见 `tasks.md` 追加批。
> **跨点判据（追加）**：FC15 横切 WP2（Track A 施工）/ WP3（Track B 施工）；FC16 横切 WP2/WP3/WP4（执行期用例）；FC17 横切 WP0（规划拓扑）/ 全部 WP（委派）；FC18 横切全部（就绪自检）。

---

## 四、输入契约（我接收什么）

| # | 输入 | 来源 | 稳定性 | 不可用降级 |
|---|---|---|---|---|
| 1 | **组级契约**（术语/裁决/FC/WP/拓扑/红线） | `_contract.md` | 稳定（冻结） | 阻断：不得开工 |
| 2 | **思想/理论锚点** `00_思想锚点.md` / `01_理论推导.md` | M1 并行支线 | 已落盘（规划期草稿） | 按文件名引用；内容不符则回 M1 重写，不臆造内容 |
| 3 | **验证/预注册** `02_关键验证.md` / `03_实验预注册.md` | M3 并行支线 | 波动 | 同上；判据以 `_contract §5` 为准 |
| 4 | **双轨工程** `05_双轨工程.md`（含 §A Track A / §B Track B） | M2 并行支线 | 波动 | 同上；双轨边界以本文件 §双轨 占位段 + GL 合并为准 |
| 5 | **裁决与依据文档**（9 篇） | `.trae/documents/20261102_模块0_崔判官系统*.md` | 稳定（只读） | 缺失 → 阻断对应 FC 取证，登记不可判定 |
| 6 | **证据目录** | `test_reports/investigation/*_20261102/` | 只读 | 只引用，不写；缺失 → 该证据项不可判定 |
| 7 | **源码只读** | `opencode/packages/**`、`packages/core/src/**` | 稳定（只读） | 不改；仅供接口/口径核对 |
| 8 | **相邻支线产物** | f28 / f37 / 模块8 / U6 等 | 波动 | 只经接口/弱边引用；未就绪 → 本支线不阻塞项先行 |
| 9 | **工程规格** `06_工程规格.md`（§0/§1/§A/§B） | M1/M2 + GL 机械合并（深化轮） | 已落盘（未闭合） | 按节引用；缺节 → 该 FC15 项不可判定 |
| 10 | **测试与红队** `04_测试与红队.md` | M3（深化轮） | 已落盘（未闭合） | 按节引用；缺节 → FC16 不成立 |
| 11 | **剧本库与 runner** `scenarios/**` | M3（深化轮） | 已落盘；runner 可跑 | `--list` 可复算；不可跑 → FC16 当前不可判定 |
| 12 | **GN-004 自检** `07_GN004_SELFCHECK.md` | M4（深化轮，新建） | 自检（非独立审查） | 自检不成立 → FC18 不成立；**不代 GN-004 裁决** |

---

## 五、输出契约（我产出什么）

| # | 产出 | 消费方 | 闭合判据 | 载体 |
|---|---|---|---|---|
| 1 | 四件套（spec/topology/tasks/checklist） | GL、GN-004、人类、执行者 | FC1 | `.trae/specs/f38-cui-panguan-system/**` |
| 2 | 四锚（00/01/02/03）引用与一致性 | 四件套、执行期 | FC1、FC2 | `00_思想锚点.md` / `01_理论推导.md` / `02_关键验证.md` / `03_实验预注册.md` |
| 3 | 双轨工程说明 | Track A/B 执行者 | FC5–FC10 | `05_双轨工程.md`（+ 本文件 §双轨 / `topology.md` 双轨分支） |
| 4 | 交接 note | 后续 agent、GN-004 | FC14 | `note.md` |
| 5 | 索引 README | 人类、接续者 | FC1 | `README.md` |
| 6 | 红队报告 | GL、GN-004 | FC14 | `R1_redteam.md` |
| 7 | 执行期证据（未来） | WP4/WP5 | FC3–FC13 | `test_reports/**`（只引用/登记，规划期不写） |
| 8 | **工程规格（深化轮）** | WP2/WP3 施工者、M3、GN-004 | FC15 | `06_工程规格.md`（§0/§1/§A/§B） |
| 9 | **测试体系 + 剧本 + 红队回归（深化轮）** | WP1–WP4 执行者、GN-004 | FC16 | `04_测试与红队.md` + `scenarios/**` |
| 10 | **拓扑/台账刷新（深化轮）** | GL、接续者、GN-004 | FC17 | `topology.md §十六` + `tasks.md §一/§四` |
| 11 | **GN-004 就绪自检（深化轮）** | GL、GN-004（T1） | FC18 | `07_GN004_SELFCHECK.md` |

---

## 六、与相邻单元的接口

| 相邻单元 | 我依赖 | 我产出 | 共享面 | 边型 |
|---|---|---|---|---|
| **f28（能力融汇 UI）** | 渲染层 `useTopicState` / MessageMenubar / Topics 状态透传 | 设置页滑块/锚点状态显示需求（Track B UI 消费） | 渲染层状态区段（只读）；写权归 f28 | **弱边** |
| **f37（B7 / Homura-s-gun 对账）** | 锚点本体、证据协议、水位/healthz 四元 | 稀疏回滚/保留对锚点与证据的读取契约 | `.anchors` / 账本（只读）、healthz 字段语义 | **接口边** |
| **模块8（IDE 协同面）** | IDE 面板挂点与状态展示 | 回滚/安全点状态的可视化需求 | ide-panel IPC 契约（消费方） | **弱边** |
| **U6（人机信号网关）** | EC-6/EC-7 信号出口 | 回滚为 L3 动作时的升级/请示信号 | 人机信号协议 | **接口边** |
| **U1（治理事件日志）** | 事件流当 WAL（只读） | sidecar 事件保真消费契约 | 事件账本（只读） | **接口边** |
| **U2（状态投影引擎）** | 语义状态投影 | 安全点/覆盖率状态输入 | 投影状态（只读） | **弱边** |
| **U3（控制面闸门）** | 闸门裁决 | 回滚触发前置（L3） | 控制面闸门 | **接口边** |
| **模块5p（Subagent 治理域）** | 三族治理配置 | 五时点 checkpoint 边界 | 治理配置（只读） | **接口边** |
| **GL-CPS-SPEC（合并方）** | 各叶产物 | 四件套 + 双轨片段 | 本目录写面 | **严格（合并）** |

---

## 双轨（Track A / Track B）

> **本段已由 GL 并入 M2（`05_双轨工程.md` §D.1）双轨契约要点**（2026-11-03）。详细工程面（选型/接口/数据模型/启动停止/失败回退/开源接口锚点）以 `05_双轨工程.md §A/§B` 为准；本段只做**定形层投影**，不复制第二定义。

#### D.0 双轨工程契约要点（并入自 M2 §D.1）

- **Track A（当前工程最低兜底，非降级）**：off-kernel 事件-WAL sidecar（只读补采 processor/watcher/file-mutation/patch/git 语义）+ 五时点强制 checkpoint（Geass 始/末、Homura 始/末、GN-004 始；I-G7 不可减）+ 逆向补丁 + 只回滚受影响路径；排除 `node_modules/`/参考仓/产物；**不改 `opencode/` 基线**；`snapshot:false` 维持或按需切换。
- **Track A 边界**：只覆盖工作区写；外部副作用 `X=1` 交治理；只承诺**逻辑写集完整**，physical tear 用哈希核对，**不冒充 `complete`**。
- **Track A 回退（G8）**：sidecar 不可用 ⇒ 退回「三治理族 + 五时点」保底并留痕；不 kill 进程、不重启共享核 4096 / 桥 8770。
- **Track B（北极星）**：DJCT（Delta Journal + CAS + Tree）后台服务；事件流当 WAL；checkpoint O(1) 发布；守卫式逐路径逆向；keep-set 决定 SA（近密远疏、P5：60s/N=90/K=7/zstd-9/三层/EC off）；**SA 按最终 root**；发射密度 ≠ 留存密度。
- **Track B R(D)/σ**：9.9 命名常数（历史称恒等式；仅独立测 `α_ret` 后）；`R(D)=a/D+b`；D 默认 4h；滑块只写 θ；σ 预算 p90/p95 + DE；尾部 Pareto/GPD。
- **Track B 集群/跨会话**：CAS 去重 + **256-bit OID**（对抗生日）+ 分布式 GC（设计级）；550k unique-blob 有界 LRU + 外部归并（586s/122MB）。
- **Track B 接口**：`cui.signals/1.0.0` 五类事件；Cap 8 位三态；`risk.pre`/`audit.post`；三值 `r_lower/r_hat/r_upper`，`abstain ⇒ ≥PROTECT`。
- **与 f28 对齐**：只声明 `checkpoint_ref` + 反向补丁 capability 边界，**不改 f28 文件**；与会话级回滚冲突时按 expected post-image 判 `undecidable`。
- **投机**：只买灾难保险——S1 灾前点默认开（`p*=3.1e-4 @ΔL=60s`，**条件值/[样本]**）、S4 热备永久关（`p*=59.2>1`，**条件值/[样本]**）；正确性隔离 I-S1..I-S6，投机层**无** `promote/set_conf/advance_watermark/sweep`。
- **共同判据**：Track A 的 MD5 对账/事件保真/零基线改动是 Track B 的**子集/前哨**；两轨均不宣称闭合，须 GN-004 + 人类 [V]。

### D.1 两轨定义（引用 `_contract §4`）

- **Track A**：eureka **当前工程**最低兜底式改造——off-kernel 事件-WAL sidecar + 五时点强制 checkpoint + 逆向补丁 + 只回滚受影响路径；排除 `node_modules/`、参考仓、产物；**不改 `opencode/` 基线**。
- **Track B**：eureka **最终产物**——DJCT 后台服务、稀疏保留、`R(D)`/σ、集群/跨会话去重、产品设置页滑块。

### D.2 边界与关系

| 维度 | Track A | Track B |
|---|---|---|
| 定位 | 最小安全网（**非降级交付**） | 北极星最终产物 |
| 基线 | 零 `opencode/` 改动；sidecar 独立进程 | DJCT 后台服务；可选内核集成（须人类授权） |
| 触发 | 三治理族 + 五时点强制 checkpoint | 同左 + 风险自适应投机点（θ 只增不减强制点） |
| 存储 | 逆向补丁 + 稀疏捕获 + scope 排除 | CAS + 分层压缩/保留 + 集群去重 + 256-bit OID |
| 策略 | 保守、可审计、可切换 `snapshot:false` | `R(D)=a/D+b`、σ 预算/DE、滑块只写 θ |
| 共享锚点 | `00/01`（思想/理论）+ `03`（预注册） | 同左 |
| 交付门 | V2（人类确认最低兜底） | V3（人类确认北极星截面） |

### D.3 施工顺序（依赖门，非日历）

```
WP0 冻结（四件套 + 四锚 + 预注册 + T1）
  → WP1 P0 修正 + 验证库 v2
      → { WP2 Track A ‖ WP3 Track B }   （共享 00/01/03；写面分离、装置错峰）
          → WP4 验证/预注册执行
              → WP5 收口（双轨差异 + 技术报告 + GN-004 T3 + 人类 [V]）
```

- **Track A 先形成最低安全网**；Track B 在共享锚点与已验证口径上推进，二者可并行但**共享写面/装置须调度**（见 `topology.md §六`）。
- **共同点**：同一套术语（`_contract §4`）、同一套 9.9/D 口径、同一套灾难两层定义、同一套证据等级纪律、同一套五时点强制点；Track A 的最小截面必须是 Track B 的**可验证子集**，不得另起一套语义。

### D.4 双轨不降级纪律

- 不得把 Track A 写成「先糊一个简版」；Track A 的每个交付项必须有独立闭合判据与证据（FC5/FC6）。
- 不得以「Track B 以后再做」为由跳过 Track A 的安全网价值判据；也不得以「Track A 已够」为由降低 Track B 的北极星验收（FC7–FC10）。
- 双轨差异必须显式登记（FC14）；差异表须说明「哪一项是 A 的最小截面、哪一项是 B 的增量」，不得用差异掩盖缺失。

---

## 七、红线（写边界与禁止操作；摘要（含更严一条），以 `_contract §7` 为准）

- **写面白名单**：`.trae/specs/f38-cui-panguan-system/**`。
- **禁止写入**：`test_reports/**`（引用即可）、`.trae/documents/**`、`modules/**`、`opencode/**`、`public/**`、`.eureka/**`、根 `AGENTS.md`。
- **禁止动作**：调用 `question`；kill 进程；重启共享核 4096 / 桥 8770；改 `opencode/` 基线；删/改 `public/**`；越级宣称闭合；同文件多人写后写覆盖先写。
- **同文件不同区段**：须先取令牌（本规划阶段按文件切分，见 `_contract §10`）。
- **不得写** 00/01/02/03/05（由 M1/M3/M2 产出）、`R1_redteam.md`（由 R1 产出）。

---

## 八、风险与降级

| 风险 | 缓解 |
|---|---|
| 四锚/四件套术语漂移 | J7 + FC1 术语 grep 对账；冲突以 `_contract` 为准 |
| 9.9/D 口径被误读为拟合/普适 | J3/J4 + 证据等级纪律；spec/01 单点定义；复审抽查 |
| Track A 被降级为简版 | J6 + FC5/FC6 + V2 人类确认；Track A 独立闭合判据 |
| Track B 验收口径不清（RPO/RTO/磁盘/开销） | FC7–FC10 明确阈值/口径；`R(D)`/SA 按最终 root；滑块 + 钳位反例 |
| 稀有事件无 π 却点估计 | R4/J9 + FC11；只报区间；样本不足 → ABSTAIN/PROTECT |
| 与在飞支线/共享装置冲突 | §4.15 默认并行 + offset 领用；Track A 共存探针（FC6）；共享面协同通告 |
| GN-004 不可用 | 按降级声明（`note.md §五`）：如实登记「当前不可判定」，不以静态断言冒充实测 |
| 规划期四锚内容与契约不符 | 回 M1/M2/M3 重写；不以猜测内容补位 |

---

## 九、独立审查记录

- **R1 红队（规划期自审，非 GN-004）**：2026-11-03 已跑，结论 **HARD=6 / SOFT=12 / NIT=6**（见 `R1_redteam.md`）；HARD S01–S06 已在 GL 合并轮修复（状态面刷新、台账字段/粒度、FC5/FC6 覆盖 A-5/A-7、FC4 补自报降级+σ/DE、跨域网格算术、预注册放宽通道）。**R1 红队 ≠ GN-004 独立审查**。
- **T1（GN-004）**：**未拉起**（规划四件套完成后由 GL 拉起）。通过标准：无 HARD、术语/FC/WP/双轨边界一致、闭合判据可机判/可复算。
- T2（Track A 前 GN-004）/ T3（交付前 GN-004）：**未开始**。
- **GN-004 现状**：**未执行 ⇒ 独立审查当前不可判定**（未伪装通过）。

**深化轮（v1.2，2026-11-03）追加记录**：

- **M1 Track A lead**（`ses_e6077449fffe2qw7BUQHyhvUH4`）：`06_工程规格.md` 基础写者（Track A + 跨轨共享骨架）；产出已由 GL 机械并入。**非独立审查**。
- **M2 Track B lead**（`ses_e6077244affeeq8qU0GwE68Cj7`）：`06B_TrackB_深规格.md`（临时件，已由 GL 并入 `06_工程规格.md §B` 并删除）+ `05_双轨工程.md §F` 深规格索引。**非独立审查**。
- **M3 Test & Redteam lead**（`ses_e6076f40effeCO7J3oW232ofYW`）：`04_测试与红队.md` + `scenarios/**`（70 case）+ `02 §7bis 追加` + `03 §2.7/§10 追加`。**非独立审查**。
- **M4 Integration + Theory lead**（本轮；`task_id` 待 GL 回填）：四件套 + 拓扑 v2 + 台账 + `07_GN004_SELFCHECK.md`；**只做就绪自检，不代裁决**。
- **R1 红队复审**（W3 待 GL 拉起；`task_id` 待回填）：仅追加 `R1_redteam.md §七`；**R1 红队 ≠ GN-004**。
- **T1（GN-004）**：**本深化轮仍未拉起**。自检 HARD=0 仅自检口径，**不得写成「GN-004 通过」**；T1 必须独立拉起。
- **状态面更正（2026-11-03，T1 修复轮 append）**：**M4/R1 深化轮 `task_id` 已回填**（值见 `tasks.md §四`）；**T1（GN-004）已拉起并出报告 `08_GN004_T1_20261103.md`（CAUTION-PASS；HARD=0/SOFT=11/NIT=8）**；上文「`task_id` 待回填 / 未产生」「T1 未拉起」为历史引文，保留不改；**状态仍 = 未闭合，V1 待人类裁决**。

---

## 十、交接状态（三段，强制）

> **旧表述保留（v1.1，原文引文）**：
> - **(1) 工程过程**：读 `_contract` + 模板 + f32/f37 参考 + 9 篇依据 → 定档 L2 → 冻结不变量/FC/WP/双轨边界/红线 → M4 产出四件套 + note + README → M1/M2/M3 并行产出 00/01/05/02/03 → R1 红队（HARD 6）→ **GL 合并、双轨片段并入、术语对账、修复 HARD**。
> - **(2) 交接状态**：**规划产物齐备（四件套 + 四锚 + 05 + R1），GL 合并完成；T1（GN-004）未拉起** · 三值 = **未闭合**。
> - **(3) 最终结果**：产出 11 文件（`_contract` + 四件套 + 00/01/02/03/05 + note + README + `R1_redteam.md`）；FC1–FC14 / WP0–WP5 双向覆盖（`checklist.md §一`）；R1 HARD 已修；未闭合项 = **T1（GN-004）未拉起、全部执行期 WP1–WP5 未开始**；接续入口 = `topology.md §八` 逐点 brief → `tasks.md §二 T0.9`（T1 拉取）。

**v1.2（深化轮）刷新**：

- **(1) 工程过程**：v1.1 合并轮 → 深化轮（WP6）：GL 追加 `_contract §11` → W1 [P-D1] 并行 M1/M2/M3（M1 写 `06`；M2 写 `06B` 临时件 + `05 §F`；M3 写 `04`+`scenarios`+`02 §7bis`+`03 §2.7`）→ W1.5 GL 机械合并 `06B`→`06` 并删除临时件 → W2 M4 产出四件套刷新 + 拓扑 v2 + `07` 自检 → W3 R1 深化复审（`ses_e60677cd1ffeZP7i3mBW7QxUoK`；§九：HARD=0）→ W4 GL 终验/gate package。
- **(2) 交接状态**：**深化轮规划产物已落盘（06/04/scenarios/07 + 四件套刷新 + 拓扑 v2）；`06B` 临时件已并入 `06` 并删除；T1（GN-004）未拉起；WP1–WP5 未开始** · 三值 = **未闭合**。
- **(3) 最终结果**：新增/刷新产物 = `06_工程规格.md`（§0/§1/§A/§B）、`04_测试与红队.md` + `scenarios/**`（70 case，`--list` 可复算）、`02 §7bis 追加`、`03 §2.7/§10 追加`、四件套 + `README`/`note` 刷新、`07_GN004_SELFCHECK.md`（HARD=0 仅自检口径）；FC1–FC14 原映射不变 + FC15–FC18 挂 WP6（两表双向覆盖）；未闭合项 = **T1（GN-004）未拉起、R1 深化复审已完成（§九：HARD=0）、WP1–WP6 未闭合**；接续入口 = 先读 `07_GN004_SELFCHECK.md` → 跑 `scenarios/runner.py --list` → GL 拉起 T1。

---

## 十一、失败回退点

| 触发 | 回退到 |
|---|---|
| 术语与 `_contract §4` 冲突 | 回退本文件对应段落，以 `_contract` 重写，不另立定义 |
| FC 与 WP 覆盖出现漏/余 | 回退 `checklist.md §一` 双向覆盖表重算 |
| 双轨边界被推翻 | 回退 `_contract §2/§4` 与 V1 冻结结论；不自行改判 R1–R10 |
| 00/01/02/03/05 内容矛盾 | 回 M1/M2/M3 重写；不臆造 |
| T1 阻断 | 按 GN-004 指出的位置修正后复审；不跳过 |
| 执行期 Track A/B 判据不达标 | 回退至该 WP 的上一绿检查点（见 `topology.md §十` / `tasks.md §二`） |

---

## 十二、证据落点

| 判据 / 工作包 | 主落点 | 第二落点 |
|---|---|---|
| FC1（四件套/四锚齐备） | 本目录文件 + 术语 grep 输出 | `note.md §七` |
| FC2（R1–R10 / 归属） | 本文件 §2.2/§2.3 | `_contract §2/§3`（引用） |
| FC3/FC4（WP1） | 执行期 `test_reports/**`（登记） | `tasks.md §四` 台账 |
| FC5/FC6（WP2 Track A） | 执行期 `test_reports/**` + MD5 对账 | `tasks.md §四` + `note.md` |
| FC7–FC10（WP3 Track B） | 执行期 benchmark/去重/滑块证据 | `tasks.md §四` + `note.md` |
| FC11–FC13（WP4） | 执行期实测/预注册/两跑记录 | `checklist.md §一` |
| FC14（WP5） | 双轨差异表 + GN-004 记录 + [V] 记录 | `note.md §四 审查记录` |
| FC15（WP6） | `06_工程规格.md` + `SA-15-*` | `checklist.md §一/§八` |
| FC16（WP6） | `04_测试与红队.md` + `scenarios/runner.py --list` | `checklist.md §一/§六` |
| FC17（WP6） | `topology.md §十六` + `tasks.md §四` | `checklist.md §一` |
| FC18（WP6） | `07_GN004_SELFCHECK.md` | `checklist.md §一/§七` |

---

## 十三、变更区（append-only）

> **v1（2026-11-03）**：初版——定档 L2；J1–J11；V1–V4；FC1–FC14（抄 `_contract §5`）；R1–R10 落入；修复点归属；输入/输出契约；相邻接口；双轨边界（初版留双轨占位标记）；红线；风险；三段交接。**未宣称闭合。**
> **v1.1（2026-11-03，GL 合并轮）**：M1/M2/M3 四锚/双轨落盘；`§D.0` 并入 M2 双轨契约要点（删除占位）；R1 红队（HARD 6）后修：状态面刷新、FC1 纳入 05、FC5/FC6 扩含五时点/G8、FC4 补自报降级+σ/DE、`α_ret` 符号定义、D.0 `p*` 标条件值；补齐来源引文。**仍未宣称闭合；T1（GN-004）未拉起。**
> **v1.2（2026-11-03，深化轮 WP6 · M4 Integration + Theory lead）**：版本 `v1.1`→`v1.2`；规划产物增 `06_工程规格.md` / `04_测试与红队.md` / `scenarios/**` / `07_GN004_SELFCHECK.md`；§三追加 FC15–FC18（**不替代 FC1–FC14**，两表双向覆盖）；§四/§五输入输出契约增 06/04/scenarios/07；新增 §十四 工程规格入口（06 结构索引 + 四个命名空间 + 错误码分段 + 预算/故障/并发/安全入口 + 04 通道 A/B/红队入口）；§九追加 M1–M4 深化 + R1 复审记录（**T1 未拉起**，不写 GN-004 通过）；§十三段交接刷新（旧表述以引文保留）；本次追加 §十四。**仍未宣称闭合；T1（GN-004）未拉起；M4/R1 `task_id` 未产生 → 待 GL 回填。**
> **v1.2 状态更正（2026-11-03，T1 修复轮 append）**：M4/R1 深化轮 `task_id` 已由 GL 回填（值见 `tasks.md §四`）；上段「待回填/未产生」为历史引文，保留不改。**T1（GN-004）已拉起并出报告 `08_GN004_T1_20261103.md`（CAUTION-PASS；HARD=0/SOFT=11/NIT=8）**；**仍未宣称闭合；V1 待人类裁决**。
> 后续一律追加，不覆写。

---

## 十四、工程规格入口（深化轮 v2）

> **性质**：**入口索引**，不复制 `06`/`04` 全文（避免第二定义漂移）。术语/命名/FC 唯一来源 = `_contract §4` + §11.3 + §11.1；冲突时以 `_contract` 为准。
> **状态**：06/04/scenarios/07 均已落盘；三值 = **未闭合**；GN-004 未执行 ⇒ 独立审查**当前不可判定**。

### 14.1 `06_工程规格.md` 结构索引（不复制正文）

| 节 | 内容 | 承载 FC |
|---|---|---|
| `§0` | 文档定位（状态/读者/边界）、术语与证据等级、FC15–FC18 承载关系、命名空间、施工顺序 | FC15/FC17/FC18（供给） |
| `§1` | **跨轨共享**：1.1 进程/部署、1.2 事件源与 schema、1.3 存储布局（fsync/原子写/GC）、1.4 错误码表、1.5 预算、1.6 安全、1.7 FC15 静态断言锚 | FC15（主） |
| `§A` | **Track A 深规格**：A.1 进程/部署、A.2 事件源、A.3 存储、A.4 算法伪代码、A.5 HostAdapter、A.6 故障、A.7 预算、A.8 并发/恢复/安全、A.9 验收映射（A-1..A-9→FC5/FC6） | FC15 / FC5 / FC6 |
| `§Z` | Track A 未判定/推断（不冒充闭合） | FC18（输入） |
| `§B` | **Track B 深规格**（M2，GL 机械并入）：B.0 范围、B.1 服务分解、B.2 数据模型、B.3 算法、B.4 集群、B.5 设置页、B.6 产品/dev、B.7 接口/错误码/版本、B.8 预算、B.9 故障/并发/恢复/安全、B.10 验收映射；`§B.Z` 未判定 | FC15 / FC7–FC10 |
| 附录 | `05 §F` 深规格索引（一跳指向 06 §B） | FC17（引用） |

### 14.2 跨轨接口（摘要；方法签名以 `_contract §11.3` 为准）

| 命名空间 | 方法/字段（最小面） | 归属 |
|---|---|---|
| `cui.trackA/1.0.0` | `checkpoint(seq,trigger)` / `rollback(paths,expected_post_image)` / `verify(paths)` / `gc(policy)` / `status()` / `scope_filter(path)` / `health()` | Track A |
| `cui.signals/1.0.0` | `action.started` / `action.settled` / `action.failed` / `fs.changed` / `checkpoint.safe_point`（五类事件） | Track B |
| `cui.djct/1.0.0` | `capture` / `checkpoint` / `rollback` / `verify` / `gc` / `status` / `calibrate` / `retention` | Track B |
| `cui.control/1.0.0`（薄） | `checkpoint_ref()` / `issue_capability(req)` / `verify_capability(cap)` / `healthz()` / `get_settings()` / `put_settings(req)`（单次、可校验） | 跨轨 |

### 14.3 错误码分段（逐字引用，不另立）

| 段 | 域 |
|---|---|
| `CUI-E-1xx` | 输入 / 路径 |
| `CUI-E-2xx` | 存储 / CAS |
| `CUI-E-3xx` | journal / 恢复 |
| `CUI-E-4xx` | 权限 / 安全 |
| `CUI-E-5xx` | 预算 / 资源 |
| `CUI-E-9xx` | 未判定 / 不可判定（`partial`/`undecidable` 是合法三值，不是失败） |

### 14.4 预算 / 故障 / 并发 / 安全入口

- **预算**：`06 §1.5`（共享）+ `§A.7`（Track A）+ `§B.8`（Track B）——70k 与 550k 口径分开；550k 属 Track B `[实证]`，**不得读成 Track A**。
- **故障**：`06 §1.4` 错误码 + `§A.6` + `§B.9`——崩溃点/半写/静默丢/磁盘满/权限/时钟/多写者/服务不可用/G8。
- **并发/恢复/安全**：`06 §1.6` 共享安全 + `§A.8` + `§B.9`——路径穿越/symlink/UNC/ADS/θ=0·NaN/OID 256/多写者。
- **未判定**：`06 §Z` / `§B.Z`；登记 07 §7。

### 14.5 `04_测试与红队.md` + `scenarios/**` 入口

| 面 | 入口 | 可复算 |
|---|---|---|
| 通道 A（八类） | `04 §1`（contract/property/integration/performance/fault/concurrency/security/calibration） | 每类 case 矩阵 + 阈值 + 证据路径 |
| 通道 B（MDLT） | `04 §2`（提示词注入范式 + 破坏性 15 + 场景 7） | 八环逐环机判；**仅 UI 点选 ≠ 通过** |
| 红队总回归 | `04 §3`（H0 4 + H1 6 + H2 10 + H3 4 = 24 + NEW 5） | `case_id → expected → baseline → evidence` |
| 器械自检 / 红先证 | `04 §4` | 逐案 selfcheck + RED/GREEN 两跑 |
| 剧本库 / runner | `scenarios/README.md` + `schema.md` + `runner.py` | `python .trae\specs\cui-panguan-system\scenarios\runner.py --list` → total **102**（A=77/B=25）、redteam **35**（2026-11-03 历史基线为 70/29） |

> **纪律**：本节只给**入口**；一切阈值/口径以 `03_实验预注册.md §2`（+ §2.7 追加）为预注册正本，`04` 复述冲突时以 03 为准。**剧本齐备 ≠ 产品通过**；Track A/B 未落地 ⇒ 执行期 verdict = `UNDECIDABLE`。

---

## 十五、V1 冻结记录（2026-11-03，人类裁决；append-only）

> **权威登记 = `_contract §12`**；本节只做投影，冲突以 `_contract §12` 为准。

- **V1 = 已批准（2026-11-03）**；`v1.2` 冻结；T1（`08`）**CAUTION-PASS / HARD=0**；R2/R3 HARD=0；剩余 SOFT/NIT 非阻断。
- **执行写面**：唯一产品写面 = **`modules/模块14_崔判官系统/**`**；**不写** `modules/模块0_核适配层/**`、`test_reports/**`、`opencode/**`、`public/**`、`.eureka/**`、根 `AGENTS.md`、`.trae/documents/**`。证据落点 = `modules/模块14_崔判官系统/evidence/**`。
- **550k**：不接受单轮 >5min 豁免；目标单轮 ≤5min（目标 ≤300s），组提交 / 有界内存 / 外部归并；若仍超时，分片执行并双口径报告，不得静默改阈值。
- **模块编号** = `模块14_崔判官系统`（现有 0–13 已占用）。
- 上文所有「V1 待人类裁决」为历史引文；**现状 = V1 已批准，WP1 可开工**；仍不宣称闭合。
- **决策文档锚点**：WP2 Track A `root` 后端（manifest-root vs git tree OID）的完整背景/原理/权衡见 `.trae/documents/20261103_模块14_WP2_root后端决策说明.md`（人类决策说明，非 spec 正文）；`06` 的最终注记以人类裁决后 `_contract §12` 追加为准。

---

## 十六、统一底座细化轮（v1.3 · 2026-11-04 · append-only）

> **来源**：人类 2026-11-03 裁决（`_contract §13`；决策说明 §21）。本节为**追加**，**不重开/不改写** §一–§十五 与 FC1–FC18；旧「Track A/B 双轨」表述一律按**历史引文**处理，活性语义 = **统一底座 `cui.core` + 双适配**。
> **三值**：**未闭合**；本节完成 ≠ 任何 FC 闭合；GN-004 T1' 未执行 ⇒ 独立审查**当前不可判定**。
> **权威**：术语/命名/FC/WP = `_contract §4` + §11.3 + **§14**；本节只做定形层投影。

### 16.1 方向（六项裁决逐条落地）

| # | 裁决 | spec 落地 |
|---|---|---|
| 1 | 取消 Track A/B 活性双轨 | 统一底座 `cui.core`；`06 §A/§B` 降为历史设计输入；旧 FC5–FC10 标「部分/已被新 FC 吸收」（FC5/FC8 部分；§14.4） |
| 2 | 分层 root + HAMT/Merkle + 分片 | `06 §U.1–§U.12` + `11_统一底座_架构与存储.md`：5 类节点、`FANOUT=32`/`MAX_DEPTH=13`、6 域分离哈希、canonical CBOR、proof、shard、GC、并发、版本化 |
| 3 | Python 核心 + Rust 热路径 + 纯 Python 回退 | `06 §U.13` + `12_统一底座_运行时与适配器.md`：热路径 6 项、PyO3 10 函数、fallback 同名、逐字节对拍、`cui[native]` 可选 |
| 4 | IDE 按 CUI 时间线 + 保留 Monaco | `06 §U.14` + `13_统一底座_IDE时间线.md`：`cui.timeline/1.0.0` 8 方法+`get_content`、hunk 归因、coverage 三值、`sessionBaseline` 回退、不做 git diff |
| 5 | 统一底座 + 双适配 | `cui.adapters.opencode`（工程仓）+ `cui.adapters.eurekaagent`（产物）；共享 `cui.core`；差异仅在事件源/scope/生命周期/设置/治理边界 |
| 6 | 深化 + GN-004 T1' | 本节 + `11`–`14` + `15_GN004_READINESS.md`；T1' 无 HARD 后人类裁决（V1.1/深化冻结） |

### 16.2 新 FC19–FC26（**追加判据，不替代 FC1–FC18**）

| # | 闭合判据（摘要；细则 = `14 §1`） | 承载 WP | 证据形态 |
|---|---|---|---|
| **FC19** | 分层 root/存储：节点/哈希/序列化/路径/rename/算法/proof/分片/GC/并发/版本化/迁移可施工且 `SA-U-*` 可机判 | **WP8** | `11` + `06 §U` + `evidence/cui_root/*` |
| **FC20** | 统一底座核心与端口：7 子模块 + 13 端口（9 必需）+ 依赖规则；`check_imports` 四项全 0 | **WP7** | `11 §2–§3` + `evidence/cui/core/import_boundary.json` |
| **FC21** | 双适配器：opencode/eurekaagent 事件/scope/生命周期/设置/五时点/治理/G8/共存/零基线；差异表行齐；共享判据同结果 | **WP9** | `12` + `evidence/cui/adapters/**` + `diff_matrix.json` |
| **FC22** | Python/Rust：热路径 + PyO3 + 纯 Python 回退 + `root/OID/proof` 逐字节对拍 + fuzz + 三平台 CI + 打包 | **WP10** | `evidence/cui/native/*` |
| **FC23** | IDE 时间线：`cui.timeline/1.0.0` 8 方法+`get_content`、hunk 归因确定性、coverage 三值、Monaco 保留、旧 baseline 回退 12 行 | **WP11** | `13` + `evidence/cui/ide/timeline.json` |
| **FC24** | 开源解耦：核心纯/适配器薄/协议稳/可选依赖/安全默认/可观测/文档/许可证/集群独立/`GovernancePort` | **WP12** | `12 §6` + `evidence/cui/opensource/*` |
| **FC25** | 验证/红队：14 项新攻击面 + 通道 A/B + 红先证 + 器械自检；覆盖无未登记空白 | **WP13** | `14` + `04 §10` + `scenarios` |
| **FC26** | 迁移映射：旧 WP1/WP2/WP3 全文件 KEEP/REFACTOR/RETIRE + 旧测试保持绿 + 旧证据仅迁移输入 | **WP12** | `11 §9` + `12 §7` + `evidence/cui/migration/*` |
| **FC27** | **抗灾不变量**（结果级）：RTO（单路径 K=7 p95≤10ms / 整断面 Δ=100 p50≤500ms）+ SA（`R(D)=a/D+b` 可复算 + 最终 root 实测）+ 稀疏恢复（目标 MD5 复原 + 邻域/排除面不变 + 只回滚 affected）+ 事件保真（工具写≥99.9%；bash partial）+ 五时点/coverage 灾难可达性（分类完整、`false_complete==0`） | **WP14** | `14 §1 FC27` + `evidence/cui_anti_disaster/*` |
| **FC28** | 测试与红队升级可执行：通道 A 新 surface + 通道 B `B-U-01..08` + 红队 `RT-U-01..20` + 器械自检/红先证 + 覆盖无未登记空白 | **WP13** | `20` + `04 §10.8` + `scenarios/**` |
| **FC29** | 性能预注册可复算：假设/指标/阈值/样本量/warmup/重复/环境/null/红先证/停止规则/时间戳/防 p-hacking；阈值单点（10/50/300；600s/150MB/1GB） | **WP13** | `19` + `03 §2.8/§10` + `evidence/cui_perf/*` |

> **双向覆盖**：FC19→WP8；FC20→WP7；FC21→WP9；FC22→WP10；FC23→WP11；FC24→WP12；FC25→WP13；FC26→WP12；**FC27→WP14；FC28→WP13；FC29→WP13**。反向：WP7→FC20；WP8→FC19；WP9→FC21；WP10→FC22；WP11→FC23；WP12→FC24+FC26；WP13→FC25+FC28+FC29；**WP14→FC27**。**无漏无余**。
> **旧 FC 吸收**：FC5 = **部分吸收**（机制 FC20+FC21；抗灾面 FC27-C）；FC6→FC21；FC7→FC19；FC8 = **部分吸收**（机制 FC19+FC20；SA/R(D) FC27-B）；FC9→FC19；FC10→FC20+FC21。旧 FC 行**不删除**；禁止再写旧式「FC19+FC20 全吸收 FC8」「FC20+FC21 全吸收 FC5」。

### 16.3 双适配差异（定形层；细则 = `12 §4`）

| 维度 | 共享 `cui.core` | `adapters.opencode` | `adapters.eurekaagent` |
|---|---|---|---|
| 事件源 | `cui.signals/1.0.0` | opencode SSE `/api/event` + sqlite `part` 回放 | U1 治理事件日志 + 核事件流 |
| OOB | `in_band/out_of_band/unknown` | 直连核注入无渲染映射 = `out_of_band` | 核外直写 = `out_of_band` |
| scope | `FsPort` + `ScopePolicy` | 工程仓；排除 `node_modules/`/`opencode/`/`cherry-studio-v1.9/`/`vscode/`/产物 | 产品 workspace；构建/缓存排除；保护面同左 |
| 生命周期 | 同状态机 | off-kernel sidecar；不 kill 宿主 | 随客户端/工作区自启；后台 |
| 设置/UI | `SettingsPort` | 配置/CLI | 设置页三档 1h/4h/1d + 手动 + 钳位 `[0.25h,168h]` + 只写 θ + I-G7 |
| 治理 | `GovernancePort` | 只读事件流；无内置治理 | U6 EC-6/EC-7；capability；人类 [V] |
| 五时点 | `HostPort` | Geass 始/末、Homura 始/末、GN-004 始 | U1 事件/agent 字段 |
| G8 | 停 rollback；五时点仍运行 | `down/degraded`；不重启核 | 停 revert；U6 通知 |

### 16.4 IDE 时间线（定形层；细则 = `13`）

- **数据源**：`cui.timeline/1.0.0` = action / round / session 三级；action 记录 `before_oid/after_oid`、`checkpoint_seq`、`root_before/root_after`、`coverage`、`out_of_scope`、`concurrent`。
- **API**：`list_actions` / `diff_action` / `diff_round` / `diff_session` / `blame_hunk` / `coverage` / `subtree_root` / `action_before_after` + `get_content`（CAS 懒加载分块）。
- **hunk 归因**：Myers（≤1 MiB）/ Patience（>1 MiB）；按 `seq` 重放 before→after；歧义（并发/rename 未连/二进制/大文件未计算/CAS miss）→ `undecidable`，**禁止猜测**。
- **coverage**：`complete | partial | undecidable`；UI 只展示，不推断；`legacy ⇒ partial`。
- **Monaco**：保留 `createDiffEditor`（只读）；model URI 使用 `sha256(path)[0:16]`；大文件 lazy/分页；内容不可用 → `ContentUnavailable`，不伪造 diff。
- **旧 baseline 回退**：`sessionBaseline` 保留不重命名；12 行穷举矩阵；开关 `EUREKA_IDE_TIMELINE_SOURCE=auto|timeline|legacy`；**禁止静默升降级**。
- **f28/模块8**：f38 拥有 timeline 数据源/归因/coverage；模块8 拥有 IDE 组件；f28 拥有 Topics 状态；新增 IPC 公共契约走 s0601；f38 不写 f28/模块8 文件。

### 16.5 开源解耦与迁移（定形层；细则 = `11 §2/§8.3`、`12 §6/§7`）

- **六边形**：`cui.core` 只依赖 `cui.ports`；`cui.adapters.*` 实现端口；`cui.cli`/`cui.api` 组合根；禁止循环/全局单例/隐藏配置/domain 直接 IO/硬编码 Windows 路径。
- **协议/semver**：`cui.core`/`cui.root`/`cui.signals`/`cui.timeline`/`cui.control`/两个适配器各自 1.x；删方法/改语义 = MAJOR；新增可选 = MINOR；未知版本 `CUI-E-108`。
- **可选依赖**：`pip install cui` = 纯 Python；`cui[native]`/`cui[git]`/`cui[zstd]`/`cui[cluster]` 可选；核心只依赖标准库。
- **迁移图谱（摘要；逐文件 = `11 §9` + `12 §7`）**：
  - Track A：`tree.py` RETIRE（compat 只读）；`cas/checkpoints/journal/runtime/patches/five_tp/events/lock` REFACTOR；`crc32c/util` KEEP。
  - Track B：`tree/manifest/cas/oid/cbor/retention/djct/cluster/rd/settings` REFACTOR；`aggregate` KEEP。
  - `cui_*`/WP1 验证库：`cui_sigma`/`cui_validation`/`wp1_aggregate` KEEP；`cui_contract`/`cui_host`/`wp1_evidence` REFACTOR。
  - 旧测试保持绿：兼容 shim + `legacy-tests` 14 文件（在盘 `test_wp*.py` 实测；历史规格 18，2026-11-04 A 口径收敛见 `_contract §19`）100%；旧证据仅作迁移输入。

### 16.6 三段交接（v1.3 刷新；v1.2 原文保留为历史）

- **(1) 工程过程**：v1.2 深化轮 → 人类 2026-11-03 裁决（自建统一底座，`_contract §13`）→ GL-REFINE 拉起四叶（A 架构/存储、B 运行时/适配器、C IDE 时间线、D 验证/红队；文件级隔离）→ 四叶产出 `11`–`14` + `_refine_fragments/*` → GL 合并 `_contract §14` + `06 §U` + `04 §10` + 四件套 + `15`。
- **(2) 交接状态**：**细化轮产物已落盘；旧 FC5–FC10 吸收标注完成；新 FC19–FC26 / WP7–WP13 双向覆盖完成；GN-004 T1' 未执行；V1.1 待人类裁决** · 三值 = **未闭合**。
- **(3) 最终结果**：新增 `11`–`14` + `15_GN004_READINESS.md` + `04 §10` + `06 §U` + `_contract §14` + 四件套 §16/§十七/§九/§十；未闭合项 = **WP7–WP13 未开始、T1' 未执行、旧模块迁移未实施**；接续入口 = `15_GN004_READINESS.md` → `topology §十七` → `tasks §九 T7.x` → GN-004 T1'。

**16.6.1 A 口径状态（2026-11-04，append-only）**：

- **A 确定性闭环**：迁移、legacy 计数、native 器械、全量回归、抗灾 5/5、红队 45-0-8、import 四零、性能/proof 门均已证据化（`checklist §11.1`）。
- **GN-004 R4**：CAUTION-PASS / 警示放行｜HARD=0｜SOFT_BLOCK=0｜SOFT=1｜NIT=5（完整记录 `test_reports/f38/gn004_r4_review.md`）。
- **未实测 / 不可判定**：550k 冷建、三平台 native CI/wheel、F38 专有 live sidecar 环、FC22 三平台（`checklist §11.2`）。
- **三值**：**单元 / CP4 / CP5 仍为未闭合**；人类 V1.1 [V] 未发生；**A 口径 ≠ 全量闭合**（`checklist §11.3`）。

### 16.7 变更区（append-only）

> **v1.3（2026-11-04，GL-REFINE 细化轮）**：人类批准「自建统一底座」；取消活性 Track A/B 双轨；新增 `cui.core` + 双适配 + 分层 root + Python/Rust + IDE 时间线 + 开源解耦 + 迁移映射；追加 FC19–FC26（挂 WP7–WP13）；旧 FC5–FC10 标「已被新 FC 吸收」（不删除）；新增 `11`–`14` 深化文档 + `15_GN004_READINESS.md`。**仍未宣称闭合；T1' 未执行；不代 GN-004 裁决。**
> **v1.4（2026-11-04，GL-FIX-FULL 全方位修复）**：人类裁决「全范围修完 20 HARD（Git 6 / 算法 13 / 意图 1）」；新增 `_contract §15`（Git 契约）+ `§16`（算法修复）+ `§17`（FC27–FC29）+ `§18`（测试/性能登记）；追加 **FC27 抗灾不变量 → WP14**、**FC28 测试/红队升级 → WP13**、**FC29 性能预注册 → WP13**；修正 FC5/FC8 假吸收（部分吸收，指向 FC27）；core 下移五时点/P5/risk；新增 `19_性能预注册专项.md`、`20_测试与红队升级.md`、`16A/17A/18A` 修复方案、`21_全方位修复记录.md`。**仍未宣称闭合；待 Git/算法专项复审 + GN-004 R4 + 人类 [V]。**
> **v1.5（2026-11-04，A 确定性闭环收口）**：§16.5「legacy-tests 18 文件」按在盘实测收敛为 **14**（`test_wp*.py`；历史 18 原文保留于 `_contract §19` 引文）；`track_b/journal.py` 迁移缺行已补（映射 51→52）。**仅收敛确定性事实，不改变 FC19–FC29 / CP5 三值；环境限制项仍 `[未实测]` / `UNDECIDABLE`。**
> 旧文（§一–§十五、v1.2 变更区）**原文保留**，不覆写。

### 16.8 URSL P1 底座加固（append-only，2026-11-04）

> 来源：URSL P1a/P1b（`.trae/specs/ursl-undo-semantics/`；人类已授权推进 URSL，V-URSL-1 已批准，H-2=模块3，P1 不需要传输架构）。本轮写面仅 `modules/模块14_崔判官系统/**` + F38 四锚 + `test_reports/f38/ursl_p1_20261104/**`；**未改 f28 / 模块0 / 模块3 / cherry / public**。

| 项 | 实现（P1 范围） | 证据 | 三值 |
|---|---|---|---|
| **G1** | `before` 字节写入 CAS，reverse delta 写入 journal `kind=reverse_delta`；`attach()` 重放 journal 恢复 `_reverse_deltas`；真子进程撤销用例 | `test_cui_ursl_p1.py::ReverseDeltaPersistenceTests` + `fresh_process.json` | **未闭合**（待 GN-004 T2） |
| **G2** | `RollbackExecutor(protected_prefixes=...)` 可注入；`public/` 始终受保护；`create_runtime(protected_prefixes=...)` 透传 | `RollbackHardeningTests::test_g2_*` | **未闭合** |
| **G4** | `coverage=complete` 仅当 `applied==requested ∧ conflict==0 ∧ skipped==0`；全 skipped → `partial` | `test_g4_*` + `red_first.json` | **未闭合** |
| **G5** | `normalize_hash` 统一 `sha256:<hex>` / `md5:<hex>`；守卫/verify/result_hash 同口径 | `test_g5_*` | **未闭合** |
| **G7** | checkpoint record 增 `parents` / `supersedes` / `branch_id`；`dag()/node()/parents_of()/children_of()/heads()`；同 seq 异 root 需显式 `allow_same_seq_branch=True`，默认仍 `CUI-E-303` | `CheckpointDagTests` | **未闭合** |
| **G8** | 新增 `cui/core/residue.py`：`Residual` + `ResidualLedger` append-only；`residuals`（IN_SCOPE_UNRESOLVED）与 `out_of_scope`（OUT_OF_SCOPE）分列；AUDIT 只能 OUT_OF_SCOPE | `ResidueLedgerTests` + `red_first.json` | **未闭合** |
| **G9** | `cui/api.py` `ControlServer.undo/restore` + `cui.control/1.1.0`；产 `eureka.undo.receipt/1` / `eureka.restore.receipt/1`；**不接 UI/传输** | `ControlUndoRestoreTests` + `ursl_fc30.json` | **未闭合** |
| **G10** | `RetentionScheduler` keep-set 固定保留 `receipt_id` / `open_branch` / `keep_class∈{receipt,open_branch}`；version_drop 不删 pinned | `RetentionKeepSetTests` + `red_first.json` | **未闭合** |

- **通道 A**：`python -m pytest modules/模块14_崔判官系统/tests -q` = **231 passed / 113 subtests / 57.86s**（208 既有 + 23 新增）；`pytest_full.txt`。
- **URSL-FC30（P1 范围）**：U6（capability 单次 / guard / verify / 幂等）、U9（append-only + 旧分支保留）、U10（complete/partial/undecidable 三态）、U11（receipt/open branch keep-set + redo_ref）机制闭包通过；`ursl_fc30.json`。
- **红先证**：`red_first.json`（G1/U6/U9/U10/U11/G8 六案 RED=AssertionError + GREEN=pass）；**器械自检**：`selfcheck.json`（CAS before 字节可读、journal 记录增长、receipt 落 journal、文件复原）。
- **未闭合 / 接续**：① 全部 G 项在 **GN-004 T2** 前保持 `未闭合`，不得写成全闭合；② `_contract` 的 `cui.control/1.1.0` MINOR 登记尚未 append（本轮写面不含 `_contract`，转 F38 owner）；③ **P2a-1 不在本批**（URSL `tasks §十` 记录另一叶已实施、待独立复核）；P2b redo/compact/fork 未开始；④ 跨模块传输 V-URSL-3 未裁（P1 不需要）。

---

## §十七 URSL P0 修复 / 单编译器重构（append-only，2026-11-05）

> **状态：未闭合。** 待主线程再拉 GN-004 T2。

- **P0-4**：`ControlServer.undo` 删除 `intent → target → key → receipt` 语义编译；F38 只执行 P2a 的 `UndoPlan`/`RecoveryPlan`（`to_execution_request()` 信封）。raw `UndoIntent` → `BlockedOutcome(control_version_unsupported)`。
- **P0-5**：同分支判断改为 DAG 祖先关系（同 root 且更早 seq 也算同线）；`restore` 支持非 head 安全点（τ 之后累计 reverse delta）；版本不支持 → `BlockedOutcome`。
- **P0-6**：`ResidualLedger.summary_for(root, seq, session_id)`；执行结果不混全局残留。
- **P0-7**：checkpoint marker 写 `receipt_id/open_branch/keep_class/quarantine/undo_key`；`runtime.retention_plan()` 生产调用。
- **G1**：`reverse_deltas_for(root,seq)` + `reverse_deltas_at_target`（旧 target 用 τ 后累计最早 delta，不复用最新）。
- **git 式保留分级**：`classify_git_retention`（linear / cold / drop；receipt/open branch 永不 drop；阈值单点可配）。
- **CUI**：`ControlServer.recovery`；`undo(priority="normal"|"preempt")`；Recovery 中默认 `BlockedOutcome(recovery_in_progress)`，preempt 抢占。
- **调用链**：P2a 编译 → F38 执行 → P2a 收据（`apply_plan_result` / `apply_recovery_result`）。
- **证据**：`test_reports/ursl/p0_repair_20261104/**`；F38 `249 passed / 113 subtests`（P1 231 不回归）；模块3 `499 passed / 16 skipped`。
- **三值**：实现 + 本批证据 = `已闭合（本批执行态）`；P0/G1/G10/URSL = **未闭合**（待 GN-004 T2）。

## 二十、单写锁 / 默认阻塞 / 抢占补录（append-only，2026-11-05）

- **单写者**：`<data-dir>/lock.json` per-worktree 跨进程锁；`lease_ttl_ms` 续租；仅「pid 死 + mtime > 2×lease」`takeover_stale`；后来者只读，不抢锁、不 kill。
- **同进程第二实例也只读**：每 runtime 自带 journal head；进程内写操作再用 `RLock` 串行。
- **锁覆盖**：`ingest / checkpoint / rollback / undo / restore / publish_checkpoint_marker / record_residual`。
- **op 账本**：复合写操作 `op.started` / `op.finished`（`op_id/kind/owner/lease`）；`attach` 补 `op.recovered`。
- **默认阻塞**：`undo/restore/recovery` 副作用前检查 `write_locked` / `recovery_in_progress`；命中返回 `BlockedOutcome`，不产 receipt、不写副作用。
- **preempt**：请求取消 + 有界等待安全点；取消仅在路径边界 / marker 发布前；不在原子写/verify 中间硬杀；超时 fail-closed。
- **证据**：`test_reports/ursl/lock_20261104/**`；F38 `264 passed / 113 subtests`；模块3 `499 passed / 16 skipped`。
- **三值**：本批执行态完成；F38/URSL 整体 **未闭合**。

---

## URSL T2 阻断回修（append-only，2026-11-05）

- **范围**：`cui/api.py`、`cui/cli.py`、`cui/lock.py`、`cui/compat.py`、`cui/core/{runtime,residue,retention,lock}.py`；不发散到其它 F38 行为。
- **取消/抢占收据**：F38 执行结果保持 `status=partial` + `cancelled` + `coverage=partial`；P2a 收据映射为 `status=applied + verdict=partial`，不抛 `ReceiptError`、不假 complete。
- **residue 窗口**：`ResidualLedger.summary_for(..., until_seq=head.seq)` 按 session + `(target.seq, head.seq]` 返回本次操作切片；不再只精确 root/seq。
- **priority**：execution envelope 的 `priority` 由 `_plan_and_meta` 读取；`ControlServer.undo(priority=None)` / CLI default None 时使用 envelope 值。
- **RTO/SA**：FC27 实测前 `rto_ms=null` / `sa=null`，不写 0/1.0。
- **retention**：git 式分级 small/medium 改为 OR（≤8 或 ≤16MB；≤32 或 ≤128MB）；仍只分级，不实际删除。
- **P2**：`TrackARuntime.read_only` 反映 runtime；`put_settings` 受写锁；`core/lock.py` 去静态 re-export（`check_imports` core_io 盲区）；`pid_alive` ACCESS_DENIED 视为存活；CLI bare plan 提升 P2a keys；`_load_executions` 重放 cancelled/partial。
- **回归**：F38 `273 passed / 113 subtests`；模块3 `508 passed / 16 skipped`；import boundary `cycle=0 adapter_to_core=0 host_leak=0 core_io=0`。
- **证据**：`test_reports/ursl/t2_repair_20261104/**`。
- **三值**：本批执行态完成；F38/URSL 整体 **未闭合**（待 GN-004 T2）。

---

## URSL T2-R3 回修批（append-only，2026-11-05）

- **范围**：URSL `undo_semantics/{receipt}.py` + 模块3 测试 + URSL `contract/**` + URSL/F38 锚点；F38 行为不变（本批不改 `cui/**`）。
- **P0**：`confirm_receipt` 传入 `pending.cancelled` + `_has_partial_evidence`（`preempted`/`coverage=partial`/leg 非 ok），`undecidable` 优先；verify 失败以 `OBS/verify_all` IN_SCOPE_UNRESOLVED residual 持久化，confirm 不可抹除。
- **P1/P2**：spec 状态口径与 §13 交叉引用；14→15 reason；`preempted` 口径「bool，默认 false」；新增 `write_locked` 正样例；42 passed 命令补录。
- **回归**：模块3 `512 passed / 16 skipped`；F38 `273 passed / 113 subtests`；F38 P0+lock `42 passed`；validator 正 23/23、反 44/44。
- **证据**：`test_reports/ursl/t2r4_repair_20261104/**`。
- **三值**：本批执行态完成；F38/URSL 整体 **未闭合**（待 GN-004 T2-R4 复审轮）。

---

## URSL T2-R5 终修批（append-only，2026-11-05）

- **范围**：URSL `undo_semantics/receipt.py` + 模块3 测试 + URSL `contract/**` + URSL/F38 锚点；F38 行为不变（本批不改 `cui/**`）。
- **P1-1**：`status=partial` 持久化为 receipt `coverage=partial`；`confirm(accept)` 不得翻 `complete`。
- **P1-2**：`preempted` 为审计属性（非 partial 证据）；成功抢占 + 全部 applied + `accept` → `complete`；`coverage=partial|undecidable` 为 partial 证据，apply/confirm/schema 同源。
- **回归**：模块3 `521 passed / 16 skipped`；F38 `273 passed / 113 subtests`；F38 P0+lock `42 passed`；validator 正 25/25、反 45/45；red_first 7/7；self_check PASS。
- **证据**：`test_reports/ursl/t2r5_repair_20261104/**`。
- **三值**：本批执行态完成；F38/URSL 整体 **未闭合**（待主线程最终 GN-004 确认与 G2）。

---

## URSL P2b + V-URSL-3（append-only，2026-11-05）

- **范围**：F38 双腿接线 `cui/{api,session_leg}.py` + F38 测试；F38 仍只执行 P2a 计划，不编译 intent。
- **双腿**：artifact 腿走 `cui.core.rollback`；session 腿走注入的 `SessionLegExecutor`。未注入时 `UnwiredSessionLegExecutor` 诚实报 `partial`（`session_leg_unwired`），不得伪报 applied。
- **能力操作**：`abandon`（fork/branch）/ `restore_tombstone`（terminal）/ `reexpand`（compact）/ `restore_message`（revert session 腿）由 P2a 在 envelope `session_ops` 声明，F38 只执行。
- **fail-closed**：session 腿 `status=ok` 仅在 conflict/skipped 为空且 declared refs 全部 applied（set 比较）时成立；执行器异常 → failed → 整体 partial。
- **传输边界**：F38 不 import `undo_semantics`；`cui/tools/check_imports.py` 四零。
- **回归**：F38 全量 `286 passed / 113 subtests`；URSL P2b 定向 52 passed；模块3 561/16。
- **证据**：`test_reports/ursl/p2b_20261105/**`（含 3 个独立复核叶）。
- **三值**：本批执行态完成；F38/URSL 整体 **未闭合**（待主线程 GN-004 + G2）。

---

## URSL T2-R6 条件性 P1 回修（append-only，2026-11-05）

- **范围**：`cui/api.py`（`_plan_paths` + `_plan_legs_violation` + `undo()`/`recovery()` 入口校验）+ `tests/test_cui_ursl_p2b.py`；模块3 `undo_semantics/dto.py`（RecoveryPlan）。
- **P1**：未列入 `legs.session`/`legs.artifact` 的 `reversible`/`dependencies` **不再回落 artifact**；入口校验 `legs == R ∪ D(R)` 且两腿不相交，违规 `blocked`（`reason=control_version_unsupported`，`evidence.reason=plan_legs_invalid`，含 `missing/extra/overlap`）。
- **RecoveryPlan**：DTO 补 legs 覆盖/不相交断言；`orchestrator.execute_recovery` 不再绕过。
- **回归**：F38 URSL 82 passed（+4）；F38 全量 290 passed / 113 subtests；模块3 565/16；red_first 7/7 + 7/7；self_check PASS；import boundary 0/0/0/0。
- **证据**：`test_reports/ursl/t2r6_fix_20261105/**`。
- **三值**：本批执行态完成；F38/URSL 整体 **未闭合**（待主线程最终确认与 G2）。

---

## W2-D 全范围重规划对齐（append-only，2026-11-08）

> **来源**：人类 D-01..D-15 裁决（`s5-finalization/ledger/decision_reconciliation/volume_04_alignment.md`）。**权威重排件** = [`ledger/w2d_full_scope_brief.md`](./ledger/w2d_full_scope_brief.md)。本节只做**定形层投影**，不重写 §一–§二十 与 FC1–FC29；不发生任何闭合。
> **三值**：**未闭合**；本节 = 计划/重排，**不是执行结果**；`未开始 / 未实测 / UNDECIDABLE / seam` 一律如实标注。

- **D-01/D-04（全范围）**：抗灾取 **FC19–FC29 全科**，以「分批次 + 护栏 + 资源门 + 独立证据」交付；**不按最小安全网缩范围**。D-04 取 **B 全量 shard/proof**；`shard_count=1` 降为**过渡期临时运行配置**，**不再作 V1 收窄判据**；未闭合算法（split/merge、全 shard proof、550k 单目录最坏）标 `[未实测]/seam`。
- **D-02（FC22 拆分）**：V1 门 = **FC22a（纯 Python + C 库）**；**FC22b（native 对拍/fuzz/三平台）后置**，后置 ≠ 删除。
- **D-03（root 单源）**：`global_root_hash`/分层 Merkle 为**唯一 root**；git tree OID **只读导出**、不作 checkpoint 身份；`manifest_oid` 仅迁移输入。
- **D-05（Git 原设计，已召回）**：`cui.adapters.git/1.0.0` = **可选只读导出、默认关闭、非 root 权威、`GitExportPort` 不计 core 13 端口、`root_to_git` 为 deprecated 等价别名、不做 import/回写/commit**（原文 = `16A §15.1–15.12`）。分歧清单空 → **不升 R**；仅「V1 必须 import/export」冲突时才独立 md 呈裁。
- **D-06（550k 记录，已召回）**：验收门 **600s/150MB/1GB**；单轮/单分片 **≤300s**；**>300s 逐轮人类授权 + `approval_ref`**；`10min/10G` = 一次性受控窗口、不替代门；550k 真测前标 `[未实测]`；「由 subagent 执行」未见逐字 → 身份当前不可判定。
- **D-07（RTO/SA 硬前置）**：RTO/SA 为 V1 `[V]` **硬前置**；先构造合理灾备场景/数据模拟，再真测；未测 → V1 抗灾**不成立**；模拟 ≠ 实测。
- **D-08（阈值单点）**：`10/50/300ms` 为**唯一门**；`20/100/500ms` 仅**告警线（非门）**。
- **D-09（复现 18.55%）**：以**复现 18.55%** 为验收要求（不接受只标 `[未复现]` 即过）；同时追「接近 19% 未复现」的系统性线索（口径差 + 实现缺陷：`n_eff` 抽样 + `n` 作 SE）；主判据 `corrected ≤0.05` 不删。
- **D-10（9.9 记录）**：二次确认记录**未定位（记录缺失）**，不假装坐实；保持「口径命名常数」为唯一实现身份；「经验拟合恒等式」可并列但须拟合统计/区间、非定律；**不替代 `α_ret` 独立测量**。
- **D-11（0.06 不放宽）**：阈值 **0.06 不放宽**；0.061 域 **held-out 重测**；仍 >0.06 → 该域 `UNDECIDABLE`；追 p50/p95 与「刚好超」系统性/噪音归因。
- **D-12（external oracle 三阶段）**：O-1 19 核心 → O-2 29 红队 → O-3 B live；**未接线保持 `UNDECIDABLE`**；禁人工点选替代。
- **D-13（术语）**：Track A/B **冻结为历史**；活性只写 **`cui.core` + 双适配**。
- **D-14（证据等级）**：V1.1 **只认执行级证据**；文档齐备只判「就绪」。
- **D-15（写面）**：产品码/测试/证据只落 **`modules/模块14_崔判官系统/**`**；相邻面只经接口；新公共契约走 **s0601**。

> **不宣称**：本节不宣称 f38/V1.1/FC/CP5 闭合；不代 GN-004、不代人类 `[V]`；未跑 live/未起 dev/未测资源/未启动 550k。

---

## W2-D2 external oracle / D-09 / D-11 静态实现（append-only，2026-11-08）

> **来源**：W2-D2 叶；权威件 = [`ledger/w2d2_oracle_brief.md`](./ledger/w2d2_oracle_brief.md)。本节只做定形层投影，**不重写** §一–§二十 与 FC1–FC29；**未发生任何闭合**。

- **D-12（external oracle 静态 registry）**：O-1（19 A 核心）/ O-2（29 红队）/ O-3（B live 30 目标，B-U-01..05 未入 runner）/ O-2b 扩展（RT-U-15..20）；registry 只给**静态路由数据**，`wired=false`；未接线一律 `UNDECIDABLE(external_not_wired)`，禁人工点选替代。
- **D-09（18.55% 复现 / 19% 归因；静态复算）**：当前实现 `uncorrected=0.1306`（缺陷版）；H-ALG-13 目标（同一 `p_hat`）`uncorrected=0.1557`，95% CI [0.1508,0.1608] **不覆盖 0.1855**；解析 `1−Φ(1.96/√5)=0.1904`。⇒ **18.55% 仍未复现**；19% 系过散解析预测；系统性（方差模型/口径差），非噪音。主判据 `corrected≤0.05` 不删。
- **D-11（0.061 / held-out / p50/p95）**：阈值 0.06 **不放宽**；`unknown_tool` clean ECE 0.0612（超阈 +0.0012）；held-out 与 p50/p95（raw runs）**未执行**；量级 sanity ≈0.33×SE 更像边界抖动，但须执行归因。
- **D-10（记录缺失 / 双层标签）**：引用链 = `w2d §9.1/§R` → `01 §2.2` W3-H 勘误 → `checklist D-10` → `note §W2-D`；**记录仍缺失，不造记录**；α_ret 独立测量仍为未来项。
- **D-07（RTO/SA + 灾难场景）**：RTO/SA + 6 类灾难场景（+FC27-E 五时点）harness **只设计不执行**；`rto_ms=null`/`sa=null`；FC27 未闭合。
- **D-01/D-04**：全范围批次 B1–B8 全 `未开始`；D-04=B 全量 shard/proof，split/merge、全 256 shard proof、550k 单目录均标 `[未实测]/seam`；`shard_count=1` 仅临时运行配置。

> **不宣称**：本节不宣称 f38/V1.1/FC/CP5/FC27 闭合；`STATIC-COMPUTED` ≠ PASS；不代 GN-004、不代人类 `[V]`。

---

## §W2-D3 external oracle 接线定形投影（append-only，2026-11-08）

> **来源**：W2-D3 叶；权威件 = [`ledger/w2d3_oracle_wiring.md`](./ledger/w2d3_oracle_wiring.md)。本节只做定形层投影，**不重开** §一–§二 的 FC1–FC29；**未发生任何闭合**。

- **D-12（external oracle 接线）**：`(case_id, assertion_id) → callable` registry 已落 `scenarios/oracles/registry.py`（O-1 19 / O-2 29 / O-2b 6 / O-3 30 = 84）；runner 三开关（`--execute-external`/`--oracle-registry`/`--evidence-dir`）默认关闭；B-U-01..05 入 runner（`--list` 107，A77/B30）。
- **判定**：全 pass + `pair_ok` + 自检 pass → PASS；断言失败/red 恒真 → FAIL；超时/自检失败/未接线/缺 fixture → `UNDECIDABLE`；**禁人工点选替代**。
- **三值**：**结构接线 84 / fixture-ready 0 / 运行时 `UNDECIDABLE(external_not_wired)`**；**O-1/O-2/O-3 均未通过**（无产品证据）；正式执行经 F40 适配器。
- **不宣称**：不把接线写成 O-1/O-2/O-3 全 PASS；f38/V1.1/FC/CP5 仍**未闭合**。

