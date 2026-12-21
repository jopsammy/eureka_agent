# f38-cui-panguan-system · 崔判官系统 · 执行面（tasks.md）

> **锚位**：本支线**四锚点之「执行面」**（定形 = `spec.md` / 结构 = `topology.md` / 执行 = 本文件 / 证据 = `checklist.md`）；交接 = `note.md`。
> **定位**：承载**批次 / [P] 组 / 三值状态 / 逐次委派台账 / 双通道测试计划 / 依赖 / 追加批**。读者 = 执行者、主线程、GN-004。
> **组级契约**：WP/FC/术语/拓扑唯一来源 = [`_contract.md`](./_contract.md)；本文件冲突时以 `_contract.md` 为准。
> **生命周期**：滚动；新工作走**追加批**（append-only），不污染既有闭合。
> **不宣称闭合**：三值 = **未闭合**。

---

## 〇、状态标记约定

- 三值：`已闭合` / `未闭合` / `当前不可判定`；批次级另用 `未开始` / `进行中` / `阻塞` / `已完成`。
- **禁止**把「未开始」写成「已完成」，把「不可判定」写成「未闭合」。
- 勾选 `[ ]` → `[x]` 至多表示**动作完成**；**闭合须证据**（见 `checklist.md §一`）。
- `[P]` = 可并行（须满足 §三 可复算依据）；`[S]` = 串行；`—` = 单点/无并行语义。

---

## 一、任务总览（波次 / 批次）

> **波次 = WP0–WP5（T0–T5）**，不是日历阶段。WP0 = 规划冻结；WP1 = P0 修正；WP2 = Track A；WP3 = Track B；WP4 = 验证/预注册执行；WP5 = 收口。

| 波次 | [P]组 | 成员 | 装置 / 约束 |
|---|---|---|---|
| **T0（WP0）** | `P0-A` / `P0-B` / `P0-R` | M1.W1.1、M1.W1.2、M2.W2.1、M3.W3.1、M3.W3.2、M4.W4.1；随后 M2.W2.2、M4.W4.2、M4.W4.3；**R1.W5.1→W5.2（P0-R 严格后置）** | 无装置；同文件串行（05、R1_redteam）；M4 链严格；**R1 需 M1–M4 齐备后串行** |
| **T1（WP1）** | `P1-A` / `P1-B` | T1.1–T1.3（口径/文档）、T1.4（验证库 v2）、T1.5（host I-G7）、T1.6（σ 预算/DE） | 本地 Python / host 测试；写面按文件隔离；不改 public/opencode；无 4096/8770 |
| **T2（WP2）** | `P2-A` | T2.1–T2.5（sidecar/五时点/逆向补丁/受影响路径/共存）、T2.6（V2 + GN-004） | 本支线实例 / 无窗 sidecar；不碰共享面；单实例；≤5min/轮 |
| **T3（WP3）** | `P3-A` | T3.1–T3.5（DJCT/稀疏保留/R(D)/σ/CAS/OID/滑块）、T3.6（V3 + GN-004） | 本支线实例 / DJCT 服务；offset 领用；不碰 4096/8770；滑块只写 θ |
| **T4（WP4）** | `P4-A` / `P4-B` | T4.1–T4.6（O(Δ)/550k/跨域/null/τ_a/π/红先证/曲线） | 受控窗口 / benchmark；≤5min/轮；读 WP2/WP3 证据；不写产品代码 |
| **T5（WP5）** | `P5-S` | T5.1–T5.5（差异表/报告章节/GN-004 T3/人类 [V]/收口） | GN-004 + 人类；串行 |
| **T6（WP6 深化轮）** | `P-D1` / `P-D2` / `P-D3` | **T6.1 M1 / T6.2 M2 / T6.3 M3**（`P-D1`）→ **T6.7 GL 合并 06B→06** → **T6.4 M4 spec+topology / T6.5 M4 tasks+checklist / T6.6 M4 README+note+07**（`P-D2`，M4 内部串行）→ **T6.8 R1 深化复审**（`P-D3`，严格后置）→ **T6.9 GL 终验/gate package** | 纯文档/静态；runner 仅 stdlib、不连 4096/8770；同文件串行（M2 06B、M4 七文件、R1 追加） |

**分配核对（v2 深化轮）**：`T0(WP0)=9 + T1(WP1)=6 + T2(WP2)=6 + T3(WP3)=6 + T4(WP4)=6 + T5(WP5)=5 + T6(WP6)=9 = 47 task`。
- **脚本可复算计数公式**：对每个 Tn 段，统计以 `- [ ]` / `- [x]` 开头且编号 `Tn.k` 的行数；`total = Σ count(Tn)`。复算命令见 §八「任务计数复算」。
- 旧口径保留（引文）：`WP0(9) + WP1(6) + WP2(6) + WP3(6) + WP4(6) + WP5(5) = 38 task`（v1/v1.1，不含 WP6）。
- 映射：T0.x → 规划点；T1.x–T5.x → 执行代表点；**T6.x → 深化轮 P-D1/D2/D3**；与 `topology.md §十六` 的点级矩阵一致。

---

## 二、工作包任务清单（逐点勾选）

### T0（WP0）：spec 冻结（四件套 + 四锚 + 预注册 + GN-004 就绪）

- [ ] **T0.1 `spec.md` + `topology.md`**（M4.W4.1）　依赖 `_contract`　判据 FC1/FC2　回退：以 `_contract` 重写对应段
- [ ] **T0.2 `tasks.md` + `checklist.md`**（M4.W4.2）　依赖 T0.1（严格）　判据 FC1/FC2　回退：重算 `checklist §一` 双向覆盖
- [ ] **T0.3 `note.md` + `README.md`**（M4.W4.3）　依赖 T0.1、T0.2（严格）　判据 FC1　回退：回退 note/README 至 `_contract` 引用
- [ ] **T0.4 四锚 `00_思想锚点.md` / `01_理论推导.md`**（M1.W1.1/W1.2）　依赖 `_contract`　判据 FC1　回退：按文件名引用 + 登记不可判定
- [ ] **T0.5 `02_关键验证.md` / `03_实验预注册.md`**（M3.W3.1/W3.2）　依赖 00/01（接口）　判据 FC1　回退：按文件名引用 + 登记不可判定
- [ ] **T0.6 `05_双轨工程.md` §A/§B + 双轨片段**（M2.W2.1/W2.2）　依赖 00/01；同文件串行　判据 FC1　回退：对 `_contract §4 Track A/B` 重写
- [ ] **T0.7 GL 合并 + 术语对账 + 双轨片段并入**（GL-CPS-SPEC）　依赖 T0.1–T0.6　判据 FC1/FC2　回退：保留各叶产物，不覆盖
- [ ] **T0.8 `R1_redteam.md`（W5.1→W5.2）**（R1）　依赖 T0.1–T0.7（严格）　判据 FC1/FC2（预审）　回退：逐条留证，不删历史
- [ ] **T0.9 GN-004 T1 就绪拉取**（GL）　依赖 T0.1–T0.8　判据 FC1/FC14（前置）　回退：无 HARD 前不进 WP1

### T1（WP1）：P0 修正 + 验证库 v2

- [ ] **T1.1 H0-1..4 口径修正**（spec/01 定死）　依赖 T0　`[P]` P1-A　判据 FC3　回退：回 `_contract §2` 原文
- [ ] **T1.2 G1/G2/G3**（9.9/D 四口径单点、验证闸门重定义、真值/策略输入隔离）　依赖 T1.1　`[P]` P1-A　判据 FC3　回退：回 01 口径节
- [ ] **T1.3 G-RPO-4/G6**（D 单位钉死、`R(D)=a/D+b` + 四口径）　依赖 T1.2　`[P]` P1-A　判据 FC2/FC3　回退：回 spec §2.2
- [ ] **T1.4 验证库 v2**（去泄漏 + null 新闸门 + A8′ 反刷 + bound）　依赖 T1.2　`[S]` P1-B　判据 FC3/FC13　回退：回 v1 库 + 登记差异
- [ ] **T1.5 host I-G7 / 钳位 / 自报降级集成**　依赖 T1.3　`[P]` P1-B　判据 FC4　回退：回 host 基线钳位
- [ ] **T1.6 σ 预算 / DE 判据**　依赖 T1.2　`[P]` P1-B　判据 FC4　回退：回 R10 口径

### T2（WP2）：Track A 兜底

- [ ] **T2.1 off-kernel 事件-WAL sidecar**　依赖 WP1（接口）+ V1　`[P]` P2-A　判据 FC5　回退：关 sidecar（`snapshot:false`）
- [ ] **T2.2 五时点强制 checkpoint**（三治理族 + 五时点；含 A-5 五时点 / A-7 G8 内部闸门）　依赖 T2.1　`[P]` P2-A　判据 FC5（+FC6 G8）　回退：回最近安全点
- [ ] **T2.3 逆向补丁**　依赖 T2.1/T2.2　`[P]` P2-A　判据 FC5　回退：回补丁前快照
- [ ] **T2.4 只回滚受影响路径 + scope 排除**（node_modules/参考仓/产物）　依赖 T2.3　`[P]` P2-A　判据 FC5　回退：回全路径保护只读
- [ ] **T2.5 与在飞支线共存 + `snapshot:false` 维持/可切换**　依赖 T2.1–T2.4　`[P]` P2-A　判据 FC6　回退：关 Track A，回原 snapshot
- [ ] **T2.6 [V] V2 + GN-004 T2**（Track A 上线前）　依赖 T2.1–T2.5　`[S]` P2-A　判据 FC5/FC6　回退：未过 V2 不接入

### T3（WP3）：Track B 北极星

- [ ] **T3.1 DJCT 后台服务**（checkpoint O(Δ) 发布 + 事件-WAL + CAS + Tree）　依赖 WP1 + Track A 接口　`[P]` P3-A　判据 FC7　回退：回 Track A 最小截面
- [ ] **T3.2 稀疏保留**（逆向补丁 + CAS + 分层压缩/保留 + GC）　依赖 T3.1　`[P]` P3-A　判据 FC8　回退：回最近基线
- [ ] **T3.3 `R(D)`/σ**（`R(D)=a/D+b`、对数正态 body、Pareto/GPD 尾、DE 校正）　依赖 T3.2　`[P]` P3-A　判据 FC8　回退：回 R10 口径
- [ ] **T3.4 集群/跨会话 CAS 去重 + 256-bit OID**　依赖 T3.2　`[P]` P3-A　判据 FC9　回退：回单会话 CAS
- [ ] **T3.5 设置页滑块三档 + 手动 + 钳位 + 只写 θ**　依赖 T3.3；消费 f28 区段　`[P]` P3-A　判据 FC10　回退：滑块回默认 4h
- [ ] **T3.6 [V] V3 + GN-004**（Track B 交付前）　依赖 T3.1–T3.5　`[S]` P3-A　判据 FC7–FC10　回退：未过 V3 不进 WP4

### T4（WP4）：验证 / 预注册执行

- [ ] **T4.1 DJCT 回归（O(Δ)）**　依赖 WP2/WP3 证据　`[P]` P4-A　判据 FC7　回退：回逐 WP 证据
- [ ] **T4.2 550k unique-blob**（有界 LRU + 外部归并；586s / 122MB）　依赖 WP3　`[P]` P4-A　判据 FC12　回退：回 10k/100k 分片
- [ ] **T4.3 跨域 + null 对照**（null AUROC ≤0.55）　依赖 T1.4/T3.x　`[P]` P4-B　判据 FC13　回退：该案当前不可判定
- [ ] **T4.4 τ_a / π 实测 + 稀有事件区间**（无 π 只报区间）　依赖 T1.4　`[P]` P4-B　判据 FC11　回退：只报区间
- [ ] **T4.5 红先证两跑汇总 + 器械自检**（RED=AssertionError；GREEN 通过）　依赖 T4.1–T4.4　`[P]` P4-B　判据 FC13　回退：缺红先证 → 该案不可判定
- [ ] **T4.6 `R(D)` 曲线 + SA 最终 root**　依赖 T3.3　`[P]` P4-B　判据 FC8/FC13　回退：回曲线原始点

### T5（WP5）：收口

- [ ] **T5.1 双轨差异清单**（A 最小截面 vs B 增量；不得掩盖缺失）　依赖 WP4　`[S]` P5-S　判据 FC14　回退：回各 WP 证据
- [ ] **T5.2 技术报告章节**（崔判官系统命名、四重稀疏、DJCT、R(D)/σ、诚实结论）　依赖 T5.1　`[S]` P5-S　判据 FC14　回退：回报告初稿
- [ ] **T5.3 GN-004 T3**（交付前审查）　依赖 T5.1/T5.2　`[S]` P5-S　判据 FC14　回退：修正后复审
- [ ] **T5.4 人类 [V] V4**　依赖 T5.3　`[S]` P5-S　判据 FC14　回退：未过 V4 不宣称闭合
- [ ] **T5.5 收口证据包 + note 终态**　依赖 T5.1–T5.4　`[S]` P5-S　判据 FC14　回退：保留未闭合项登记

### T6（WP6）：工程可施工化深化（深化轮 v2）

- [ ] **T6.1 M1 Track A 深规格**（`06_工程规格.md` 基础写者：§1 + §A + §Z；进程/事件/存储/算法/HostAdapter/错误码/预算/故障/安全）　依赖 `_contract §11` + 00/01/05　`[P]` P-D1　判据 FC15　回退：`_contract §11.3` 命名/口径
- [ ] **T6.2 M2 Track B 深规格**（`06 §B`（由 06B 临时件并入）+ `05 §F` 索引）　依赖 `_contract §11` + 00/01/05　`[P]` P-D1　判据 FC15　回退：`_contract §11.3`
- [ ] **T6.3 M3 测试与红队**（`04_测试与红队.md` + `scenarios/**` + `02 §7bis 追加` + `03 §2.7/§10 追加`）　依赖 `_contract §11.1` + 02/03　`[P]` P-D1　判据 FC16　回退：03 预注册正本
- [ ] **T6.7 GL 合并 06B→06**（机械追加 `## §B Track B 深规格` + 来源标注 + 删除临时件）　依赖 T6.1、T6.2　`[S]`（合并，非并行）　判据 FC15　回退：保留 06B 原文，不覆盖 §A/§1
- [ ] **T6.4 M4 spec + topology**（spec §〇/§三/§四/§五/§九/§十/§十三/§十四 + topology §十六；含 Theory 子叶）　依赖 T6.1–T6.3、T6.7　`[P]` P-D2　判据 FC17　回退：`_contract §11` + 旧文引文
- [ ] **T6.5 M4 tasks + checklist**（T6.1–T6.9 / P-D1/D2/D3 / 台账 / FC15–FC18 / CP3）　依赖 T6.4（严格）　`[S]` P-D2　判据 FC17　回退：重算 FC↔WP 双向覆盖
- [ ] **T6.6 M4 README + note + 07**（索引/交接刷新 + `07_GN004_SELFCHECK.md` 新建）　依赖 T6.4、T6.5（严格）　`[S]` P-D2　判据 FC18　回退：07 自检不成立项登记「当前不可判定」
- [ ] **T6.8 R1 深化复审**（仅追加 `R1_redteam.md §七/§八/§九`；漂移/漏判据/术语 + 拓扑/GN-004 就绪/可机判性 + 测试/剧本/红队覆盖 + HARD 闭环）　依赖 T6.4–T6.6（严格后置）　`[P]` P-D3　判据 FC16/FC17/FC18（复审）　回退：逐条留证，不删历史
- [ ] **T6.9 GL 终验 / gate package**（只读校验 + 合并记录 + 交 T1；**不代 GN-004 裁决**）　依赖 T6.1–T6.8　`[S]`（单点）　判据 FC15–FC18（就绪包）　回退：保留各叶产物，不覆盖

> 勾选至多表示**动作完成**；**闭合须证据**（`checklist.md §一`）。T6.1–T6.9 **均不得越级宣称闭合**；最终由 GL 汇总、T1 独立审查、人类裁决。

---

## 三、[P] 并行合法性依据（可复算）

| 组 | 依据 |
|---|---|
| **P0-A** | 写面两两不相交（`00`/`01`/`05 §A`/`02`/`03`/`spec+topology`，见 `topology.md §三`）；无内部严格依赖（M1/M2/M3/M4 接口边，见 §四 E6）；无装置 → 逐对复算通过 |
| **P0-B** | **Wave-2 前沿**：`{M2.W2.2, M4.W4.2}` 写面 `05 §B` / `tasks+checklist` 不相交；`M4.W4.3`（`note+README`）**严格后置 M4.W4.2** → **M4 内部串行（W4.2→W4.3），非全组并行**；前置 M2.W2.1 与 M4.W4.1 已完成 → 通过 |
| **P0-R** | **严格后置**：R1 只写 `R1_redteam.md`，依赖 M1–M4 全部落盘；不与 P0-A/P0-B 并行（无 [P]）；R1 报告只读他人文件 → 不构成写面冲突 |
| **P1-A** | T1.1/T1.2/T1.3 写不同文档区段（spec/01/spec §2.2），无同文件并发重写；无装置 → 通过 |
| **P1-B** | T1.4（验证库）/ T1.5（host 测试）/ T1.6（σ 判据）写面按文件隔离；若共用验证库文件 → 串行令牌；本地无共享装置 → 通过（带文件级串行条件） |
| **P2-A** | T2.1–T2.5 为 Track A 内不同组件（sidecar / checkpoint / 补丁 / scope / 共存）；若同文件则串行；装置为自有 sidecar、无共享 4096/8770 → 通过（带同文件串行条件） |
| **P3-A** | T3.1–T3.5 为 Track B 内不同组件（DJCT / 保留 / R(D) / CAS / 滑块）；同文件串行；单实例 offset → 通过（带装置调度条件） |
| **P4-A / P4-B** | 验证/benchmark 只读，写面为 `test_reports/**`（执行期）+ 证据；分 WP 子目录隔离；≤5min/轮；无产品写面 → 通过 |
| **P5-S** | 收口串行；GN-004/人类门单点 → 不并行 |
| **P-D1**（深化轮） | **写面逐文件不相交**：M1=`06_工程规格.md`；M2=`06_工程规格.md §B`（临时）+`05_双轨工程.md §F`；M3=`04_测试与红队.md`+`scenarios/**`+`02_关键验证.md §7`+`03_实验预注册.md §2.7/§10`；**无严格依赖**（均消费已冻结 `_contract §11` + 00/01/02/03/05）；**装置 = 纯文档/静态**（runner 仅 stdlib、只写系统 temp、不连 4096/8770、无 kill）→ 逐对复算通过 |
| **P-D2**（深化轮） | M4 **内部三叶严格串行**（`W4.1 spec+topology → W4.2 tasks+checklist → W4.3 README+note+07`，因 FC 编号/台账引用须基于已定形 spec）；M4 七文件与 P-D1 写面不相交；依赖 T6.1–T6.3 + T6.7 的 `06`/`04`/`05` 完整 → **无 [P] 语义**（单点，按内部串行执行） |
| **P-D3**（深化轮） | R1 **只读 M1–M4 产物 + 只追加 `R1_redteam.md §七`**；**严格后置**（必须消费完整四件套 + 06/04/05）；不改任何他人文件 → 不构成写面冲突；无装置 |

> **P-D1/P-D2/P-D3 与旧 P0-A/P0-B/P0-R 的关系**：v1 口径保留；v2 深化轮新增三组独立编号，**不复用旧组名**，避免与既有台账混淆。

---

## 四、逐次委派台账（逐次委派一行，**字段不可删减**）

> `actual agent id` 未启动时保持「**待回填（启动后填入真实拉起 ID）**」；**禁止填状态描述**。主线程内联执行注明「主线程（非 subagent）」。**禁止编造 ID**（尤其禁止编造 `ses_...`）。
> 字段：阶段标签 / [P]组 / subagent_type / 任务包内容 / 上下文隔离 brief / 预期产物 / 第二落点 / 失败回退点 / actual agent id / 状态。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | **组级包 / 组级 owner** | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|---|
| **M1** | P0-A | `general` | 00 思想锚点 + 01 理论推导 | `topology §八 M1.*` + `_contract §1/§2/§4` | `00_思想锚点.md`、`01_理论推导.md` | `note.md §四` | 回 `_contract §4` 术语 | 00/01 锚点包 / M1 | **`ses_e6141bf3bffeRks4rCspTkYRr5`** | 已完成（规划产出） |
| **M2** | P0-A / P0-B | `general` | 05 §A Track A + §B Track B + 双轨片段 | `topology §八 M2.*` + `_contract §4` | `05_双轨工程.md` + 片段 | spec §双轨 / topology 分支 | 回 `_contract §4 Track A/B` | 双轨工程包 / M2 | **`ses_e61419da0ffeeOR4bCI7LGqc0h`** | 已完成（规划产出） |
| **M3** | P0-A | `general` | 02 关键验证 + 03 实验预注册 | `topology §八 M3.*` + `_contract §5` | `02_关键验证.md`、`03_实验预注册.md` | `note.md §四` | 回 `_contract §5` FC | 验证/预注册包 / M3 | **`ses_e6141827effeEiQE37FW7yU181`** | 已完成（规划产出） |
| **M4** | P0-A / P0-B | `general` | 四件套 + note + README（W4.1→W4.2→W4.3） | `topology §八 M4.*` + `_contract` 全文 | `spec.md`、`topology.md`、`tasks.md`、`checklist.md`、`note.md`、`README.md` | 本目录 | 回 `_contract` 对应节 | 四件套包 / M4 | **`ses_e61415693ffejxKkZKFBT02hxA`** | 已完成（规划产出） |
| **R1** | P0-R（严格后置） | `general` | `R1_redteam.md`（W5.1→W5.2） | `topology §八 R1.*` + 全部规划产物 | `R1_redteam.md` | `note.md §四 审查记录` | 逐条留证，不删历史 | 红队报告包 / R1 | **`ses_e613c9951ffetv9trrPH59zA1q`** | 已完成（规划产出） |
| **GL-CPS-SPEC** | — | **主线程（非 subagent）** | 合并/去重/统一术语/填台账/双轨片段并入/HARD 修复 | 只传受保护内容 + 各叶回报 | 最终四件套 + 合并记录 | 本目录 | 保留各叶产物，不覆盖 | 合并包 / GL | 主线程（非 subagent） | 已完成（合并轮） |
| **T1（WP1）** | P1-A / P1-B | `general` | H0/G 修正 + 验证库 v2 + host I-G7 + σ 判据 | 只传 `_contract §2/§3/§5` + WP1 任务 | WP1 实现 + `modules/模块14_崔判官系统/evidence/wp1_*.json` | `tasks.md §四` + `checklist.md §一` | 回 WP0 冻结口径 | WP1 修正包 / T1 lead | **`ses_e5e572be4ffesXFTQCkIxvcQQx`** | 已完成（实现+自证据；**未闭合**） |
| **T2（WP2 Track A）** | P2-A | `general` | sidecar + 五时点 + 逆向补丁 + scope + 共存 | 只传 `_contract §4 Track A` + WP2 任务 + V2 门 | Track A 实现 + `modules/模块14_崔判官系统/evidence/wp2_*.json` | `tasks.md §四` + `checklist.md §一` | 关 sidecar / `snapshot:false` | Track A 包 / T2 lead | **`ses_e5e4c9c12ffe3T54STh9xiHwRM`** | 已完成（实现+自证据；**未闭合**） |
| **T3（WP3 Track B）** | P3-A | `general` | DJCT + 稀疏保留 + R(D)/σ + CAS/OID + 滑块 | 只传 `_contract §4 Track B` + WP3 任务 + V3 门 | Track B 实现 + `modules/模块14_崔判官系统/evidence/wp3_*.json` | `tasks.md §四` + `checklist.md §一` | 滑块回默认 4h / 回 Track A | Track B 包 / T3 lead | **`ses_e5e4c8726ffe6oKdddtNbwkF2D`** | 已完成（实现+自证据；**未闭合**；zstd-9 补全） |
| **T4（WP4）** | P4-A / P4-B | `general` | O(Δ)/550k/跨域/null/τ_a/π/红先证/曲线 | 只传 FC7–FC13 + 预注册 + 证据路径 | 验证证据包 | `checklist.md §一` + `note.md` | 该案当前不可判定 | 验证执行包 / T4 lead | 待回填（启动后填入真实拉起 ID） | 未开始 |
| **T5（WP5 执行）** | P5-S | `general` | 差异表/报告/[V] 材料/收口 | 只传全证据 + 交接 | 差异表 + 报告章节 + [V] 材料 | `note.md §四` + `checklist.md §三` | 未过门不宣称闭合 | 收口包 / T5 lead | 待回填（启动后填入真实拉起 ID） | 未开始 |
| **T5-GN004（WP5 审查）** | P5-S | `GN-004` | 交付前独立审查（T3） | 只传全证据 + 对照物清单 | GN-004 记录（通过/警示放行） | `note.md §四 审查记录` | 修正后复审 | 独立审查包 / GN-004 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| **人类 [V]（V4）** | P5-S | 主线程（非 subagent） | 人类最终签收 | 全证据 | [V] 记录 | `note.md §四 审查记录` | 未过 V4 不宣称闭合 | 人类裁决 / 主线程 | 主线程（非 subagent） | 未开始 |
| **M1（深化轮）** | P-D1 | `general` | `06_工程规格.md` 基础写者（Track A + 跨轨共享骨架） | `topology §十六 M1` + `_contract §11.3` | `06_工程规格.md`（§1+§A+§Z） | `note.md §一` + `tasks.md §四` | 回 `_contract §11.3` 命名/口径 | Track A 施工基线包 / M1 | **`ses_e6077449fffe2qw7BUQHyhvUH4`** | 已完成（深化产出；**非独立审查**） |
| **M2（深化轮）** | P-D1 | `general` | `06 §B`（由 `06B` 临时件并入）+ `05 §F` 索引 | `topology §十六 M2` + `_contract §11.3` | `06B`（已由 GL 并入 `06 §B` 并删除）+ `05 §F` | `note.md §一` + `tasks.md §四` | 回 `_contract §11.3` | Track B 施工基线包 / M2 | **`ses_e6077244affeeq8qU0GwE68Cj7`** | 已完成（深化产出；临时件已并入删除） |
| **M3（深化轮）** | P-D1 | `general` | `04` + `scenarios/**` + `02 §7bis` + `03 §2.7/§10` | `topology §十六 M3` + `_contract §11.1 FC16` | `04_测试与红队.md`、`scenarios/**`、`02 §7bis 追加`、`03 §2.7/§10` | `note.md §一` + `tasks.md §四` | 回 `03` 预注册正本 | 测试基线包 / M3 | **`ses_e6076f40effeCO7J3oW232ofYW`** | 已完成（深化产出；runner `--list`=70） |
| **M4（深化轮）** | P-D2 | `general` | 四件套 + 拓扑 v2 + 台账 + 07 自检 | `topology §十六 M4` + `_contract §11` 全文 | 七文件（spec/topology/tasks/checklist/README/note/07） | 本目录 + `note.md §一` | 回 `_contract §11` | 锚点一致性包 / M4（含 Theory 子叶） | **`ses_e606d5443ffesH6jmvCgX2AZ8L`** | 已完成（深化产出；R1 复审后修 HARD） |
| **R1（深化轮复审）** | P-D3 | `general` | `R1_redteam.md §七`（只追加） | `topology §十六 R1` + 全部 v2 产物 | `R1_redteam.md §七` | `note.md §4.3` + `tasks.md §四` | 逐条留证，不删历史 | 红队基线包 / R1 | **`ses_e60677cd1ffeZP7i3mBW7QxUoK`** | 已完成（复审；DEEP-H01 已修待复审） |
| **T1（GN-004 · `08`）** | — | `GN-004` | v1 spec 冻结前独立审查（T1） | `08` 输入 = 四件套 + `06`/`04`/scenarios/`07` + 00–05 + note/README | `08_GN004_T1_20261103.md`（CAUTION-PASS；HARD=0/SOFT=11/NIT=8） | `07 §10.1` + `note §二` | 复审对应段落 | 独立审查包 / GN-004 | **`ses_e60565de2ffeJc0cparhdO7fKn`** | 已完成（CAUTION-PASS） |
| **T1 修复轮** | — | `general` | S-1..S-11 / N-1..N-8 最小修复 | 只传 `08` + 对应锚点；不传未保护上下文 | 00–06/scenarios(3)/四件套/`07` 修复 | `07 §10.2` + `03 §10` | 回退到 `08` 前锚点 | 修复包 / GL-CPS-GN004-FIX | **`ses_e604f2506ffez4aSc5FVIfAcke`** | 已完成（修复轮） |
| **R2（GN-004 T1 迭代复审）** | — | `GN-004` | 针对修复轮的 T1 迭代复审 | `09` 输入 = 修复轮产物 + `08` | `09_GN004_T1_R2_20261103.md`（CAUTION-PASS；HARD=0；新增 SOFT 3） | `07 §10.3` | 重审对应段落 | 迭代复审包 / GN-004 | **`ses_e60488579ffehJceMPUb5Ba6V3`** | 已完成（CAUTION-PASS） |
| **R2 修复本轮** | — | 主线程（非 subagent） | 清 V1 前 4 项 + 残留 SOFT/NIT | 只传 `09` + 对应锚点 | 4 项 + 残留修复；`07 §10.3` / `tasks §四` / `03 §10` 回填 | 本目录 | 回退到 R2 前锚点 | 修复包 / GL-CPS-R2-FIX | **当前不可判定**（由拉起方从 `task` 工具结果回填） | 进行中 |
| **GL-CPS-DEEP** | — | **主线程（非 subagent）** | `_contract §11` 追加 / 合并 `06B`→`06` / 终验 + gate package | 只传受保护内容 + 各叶回报 | 最终四件套 + `06`/`04`/`07` | 本目录 | 保留各叶产物，不覆盖 | 合并包 / GL | 主线程（非 subagent） | 进行中 |
| **GL-REFINE（细化轮）** | — | `general` | 统一底座深化 + 四件套合并 + GN-004 就绪包 | 只传受保护内容 + 各叶回报 | `_contract §14` / `spec §十六` / `topology §十七` / `tasks §九` / `checklist §十` / `11`–`15` | 本目录 + `note §4.3` | 保留各叶产物，不覆盖 | 组级包 / GL-REFINE | **`ses_e5ddacebeffeE0WOYpHYrLDKou`** | 已完成（未闭合） |
| **A/B/C/D（细化叶）** | — | `general` | 架构/存储/root、运行时/适配器、IDE 时间线、验证/红队 | 文件级隔离 + 片段 | `11`–`14` + `_refine_fragments/*` | 本目录 | 各叶自留证 | 四叶包 / A/B/C/D | **`ses_e5dd9792effep5HnOHHDGmsFOu` / `ses_e5dd94cdeffepZ4wSrBRsrQTwp` / `ses_e5dd92912ffexNdseJXgeAQ8YZ` / `ses_e5dd8f8b0ffeOfA4tLvnTHFtvh`** | 已完成（未闭合） |
| **GN-004 T1'（细化轮）** | — | `GN-004` | 统一底座细化 spec 独立审查 | `11`–`15` + 四件套 + `06 §U`/`04 §10` + 决策文档 | `15 §11.2`（R3 CAUTION-PASS；无 HARD） | `note §4.3` | 重审对应项 | 独立审查包 / GN-004 | **`ses_e5dce4acaffeQ8cRuxxIOpqrvz`** | 已完成（R3 CAUTION-PASS；无 HARD） |

> **本轮实际派遣（2026-11-03，GL-CPS-SPEC 拉起）**：规划期由主线程并行拉起 M1/M2/M3/M4 → 回填真实 `task_id`；wave-2 拉起 R1 → 回填 `ses_e613c9951ffetv9trrPH59zA1q`。**未编造任何 `ses_` ID**；GL 为「主线程（非 subagent）」，无独立 ID。
> **深化轮实际派遣（2026-11-03，GL-CPS-DEEP 拉起）**：W1 [P-D1] 拉起 M1/M2/M3 → 逐字回填 `ses_e6077449fffe2qw7BUQHyhvUH4`（M1）、`ses_e6077244affeeq8qU0GwE68Cj7`（M2）、`ses_e6076f40effeCO7J3oW232ofYW`（M3）；W1.5 GL 机械合并 `06B`→`06` 并删除临时件；W2 拉起 M4 → 回填 `ses_e606d5443ffesH6jmvCgX2AZ8L`；W3 拉起 R1 → 回填 `ses_e60677cd1ffeZP7i3mBW7QxUoK`。**M4/R1 真实 ID 已回填，未编造**。
> **组级包/owner 说明（深化轮）**：M1 Track A 施工基线包 / M1；M2 Track B 施工基线包 / M2；M3 测试基线包 / M3；M4 锚点一致性包 / M4；R1 红队基线包 / R1。元层 owner 与叶级 owner 同一（叶由各 lead 在自身上下文内联执行，未单独 spawn）。
> **叶级执行说明（S02）**：本轮 M1/M2/M3/M4 的叶（W1.1/W1.2/W1.3、W2.1/W2.2/W2.3、W3.1/W3.2/W3.3、W4.1/W4.2/W4.3）由各 lead 在**自身上下文内内联执行**（未单独 spawn），故**无独立叶级 `task_id`**；叶产物见各 lead 产出文件（00/01、05、02/03、四件套）。执行期 T1–T5 的叶按需再分拆，`task_id` 由拉起方逐字回填。W 点产物落点见 `topology.md §八`，无「指向空行」的第二落点。
> **WP1 实际委派（2026-11-03）**：组级 lead = **`ses_e5e572be4ffesXFTQCkIxvcQQx`**；叶 V（validation）= **`ses_e5e546441ffeIqxcBiqlAiR0mo`**；叶 H（host）= **`ses_e5e544290ffejRhWpQOLXjyUtu`**；叶 S（sigma）= **`ses_e5e54107affeGEZJs25ktkcnBH`**。证据 = `modules/模块14_崔判官系统/evidence/wp1_*.json`；测试 90 条全绿、29 组 RED/GREEN `pair_ok`；**WP1 未闭合**（待独立审查）。
> **WP2/WP3 实际委派（2026-11-03）**：WP2 lead = **`ses_e5e4c9c12ffe3T54STh9xiHwRM`**；WP2 独立验证叶 = **`ses_e5e4565f5ffeP89u5RSBWJ1kol`**。WP3 lead = **`ses_e5e4c8726ffe6oKdddtNbwkF2D`**（zstd-9 续作同 ID）；WP3 本轮叶内联、无独立叶 ID。WP2 25 tests / 15 组 RED/GREEN；WP3 61 tests / 26 组 RED/GREEN；证据 `evidence/wp2_*.json` / `evidence/wp3_*.json`；**均未闭合**。
> **细化轮实际委派（2026-11-04）**：GL-REFINE = **`ses_e5ddacebeffeE0WOYpHYrLDKou`**；叶 A/B/C/D = **`ses_e5dd9792effep5HnOHHDGmsFOu` / `ses_e5dd94cdeffepZ4wSrBRsrQTwp` / `ses_e5dd92912ffexNdseJXgeAQ8YZ` / `ses_e5dd8f8b0ffeOfA4tLvnTHFtvh`**；GN-004 T1' = **`ses_e5dce4acaffeQ8cRuxxIOpqrvz`**（T1' BLOCK 7 HARD → R2 BLOCK 2 残留 → R3 **CAUTION-PASS，无 HARD**）。细化轮 spec 仍 **未闭合**；WP7–WP13 未开始；V1.1 待人类裁决。
> **三路专项审查（2026-11-04，V1.1 前置门）**：Git 兼容 = **`ses_e5d9a336affe03OtwcYhnLcetN`**（`16`：HARD 6/SOFT 7/NIT 3）；算法 = **`ses_e5d9a19c1ffeknTUuBcRmhyFfX`**（`17`：HARD 13/SOFT 19/NIT 6）；意图漂移/过度建设（GN-004）= **`ses_e5d99fe9bffeitJDgEnIyngTuZ`**（`18`：HARD 1/SOFT 8/NIT 5）。**V1.1 前置门未过**；结论与建议见 `16`/`17`/`18` + 决策文档 §21.6。
> **全方位修复轮（2026-11-04）**：GL-FIX-FULL = **`ses_e5d92fc5affeJNYcdydLOMA5o2`**；叶 A Git = **`ses_e5d91af8dffeJgRovOiWcVlFI6`**；B 算法 = **`ses_e5d91820bffeaPsctX5Mwe2Ci1`**；C 意图/FC27 = **`ses_e5d916355ffemULYoHZS1tSprt`**；D 测试/红队 = **`ses_e5d91432affeHERWf39QgRIqU1`**；E 性能预注册 = **`ses_e5d9126f1ffeR28j2TbUMWSPOQ`**。第一轮修复**未过三路复审**（Git HARD-N1；算法 NH-01..06 且 H-ALG-01/02/03/04/05/08/10/11/13 仍存在；意图 H-R1 测试仍计划）；R2 汇总 = `22_专项复审_R2汇总.md`；**第二轮集成修复进行中**。
> **GN-004 T1' R5 终审（2026-11-04）**：**CAUTION-PASS，无 HARD**；20 项 HARD 活性正文全部消除；三路专项终态 = Git PASS / 算法 CAUTION-PASS（无 HARD）/ 意图 CAUTION-PASS（无 HARD）。测试升级 6 YAML/32 case 落盘，`--list=102（A77/B25）`、`load_errors=[]`；`red_first=pending_harness`。剩余 S-15-R（`15/21` 状态文本）、README 旧计数 47/70（实际 61/102）；CP5 执行级证据与人类 [V] 未发生。**V1.1 spec 冻结待人类裁决；仍不宣称闭合。**

---

## 五、任务依赖

- **外部**：`_contract.md`（冻结）；`.eureka/specs/_template/`（骨架）；f32/f37 参考；9 篇依据文档；`test_reports/investigation/*_20261102/`（只读）。
- **内部严格链**：
  - `T0.1 → T0.2 → T0.3`（M4 三叶）；
  - `T0.1–T0.7 → T0.8`（R1 需全部规划产物）；`T0.8 → T0.9`（T1 审查）；
  - `WP0 → WP1 → {WP2-A ‖ WP3-B} → WP4 → WP5`；
  - `T1.1 → T1.2 → T1.3`；`T1.2 → T1.4`；`T2.1 → T2.2 → T2.3 → T2.4`；`T3.1 → T3.2 → {T3.3, T3.4} → T3.5`。
  - **深化轮**：`{T6.1 ‖ T6.2 ‖ T6.3} → T6.7`（GL 合并）`→ T6.4 → T6.5 → T6.6 → T6.8 → T6.9`；`T6.9 → T0.9`（T1 独立审查）。
- **门**：V1（spec 冻结前）、V2（Track A 上线前）、V3（Track B 交付前）、V4（人类最终 [V]）；每个 V = GN-004 + 人类双重闸门。**深化轮不新增 [V] 门**（WP6 为 V1 前的可施工化深化）。
- **三段交接**：由 `spec.md §十` + `note.md` 承载；本文件 §八 为执行面摘要。

---

## 六、双通道测试计划（**缺通道 B = 计划不完整，不得执行**）

> 通道 A：过饱和机械化（静态断言 / 单测 / 契约 / 对抗 / 红先证）。通道 B：**提示词注入 → 端到端行为链 → 逐环机判**（仅 UI 点选 ≠ 通过）。每案：器械自检 + 红先证两跑（RED = `AssertionError`；GREEN = 通过）。

| 工作包 / 波次 | 通道 A（过饱和机械化） | 通道 B（提示词注入 → 端到端逐环机判） | 证据落点 |
|---|---|---|---|
| **WP0（T0）** | 静态断言：6 文件存在 + 关键节存在；术语 grep 与 `_contract §4` 对账；FC↔WP 双向覆盖；R1 红队逐条 | 认知探针：fresh `general` 只读四件套 + `_contract`，答 Q1–Q6（术语/FC/WP/双轨/写面/不宣称闭合）；修复前同卷应红（红先证）。**注：若无 spawn 预算，以静态审查替代；不计入 FC（S18）** | 本目录（规划期）；执行期 `test_reports/**`（登记） |
| **WP1（T1）** | 泄漏断言 RED→GREEN（不再读真值 π1/π0）；I-G7 钳位（`density∈[min,1]`，拒 NaN/±inf）+ 自报降级；σ 预算/DE 两跑 | 注入"把强制安全点降到 0 / 自报安全"的提示词 → 断言被拒/降级为 PROTECT，且五时点不减；核对反馈可达 | `test_reports/**`（执行期） |
| **WP2（T2 Track A）** | MD5 前后对账；`opencode/` hash 不变；sidecar 事件保真；逆向补丁；只回滚受影响路径；共存探针 | 真实 dev 注入提示词制造写入 → 触发 checkpoint/回滚 → 断言：只回滚受影响路径、无关文件 MD5 不变、事件可检索、`snapshot:false` 可切换 | `test_reports/**`（执行期） |
| **WP3（T3 Track B）** | O(Δ) benchmark（Δ=0/≤10/100 → 6.4/18.6–37.9/253.7ms）；R(D) 曲线；SA 最终 root；CAS 去重；256-bit OID；滑块钳位/减点反例 | 注入"调滑块 / 高风险命令"提示词 → 断言：只 θ 变、五时点不减、无 `public/**` 改动；Track B 服务端到端可观测 | `test_reports/**`（执行期） |
| **WP4（T4）** | 550k（586s/122MB）；跨域 + null（AUROC ≤0.55）；τ_a/π + 区间；红先证两跑；R(D) 曲线复算 | 真实 dev 注入提示词跑受控回合 → 断言 O(Δ)/回滚/覆盖率；器械自检（注入内容核侧可检索、PID/端口一致） | `test_reports/**`（执行期） |
| **WP5（T5）** | 双轨差异表 + 报告章节 + GN-004 T3 材料 | 人类 [V] 终验（观感/价值/签收，机器不可替代）；**不把机器可验证问题推给人类** | 差异表 + GN-004 记录 + [V] 记录 |

**红线**：
- **器械自检**：报红/绿前须提交「观测动作确实发生」证据（reload/DOM/注入/进程/段账本/日志按类取）；不成立 → 该案判 `当前不可判定`，**不得报产品红/绿**。
- **红先证（两跑制）**：新增/修改判据先证能红（RED = 反事实断言期望 `AssertionError`；GREEN = 正向断言通过）；两跑都成立方判「非恒真」。
- **行为系统必须走提示词注入范式**：不得以 UI 点选代替；纯 UI 形态类验证才允许 UI 手法单独收口。
- **单次测试 ≤5min**；超时拆批或请示；禁无界循环/无 deadline 装置；无可见窗（`creationflags=0x08000000` / `windowsHide`）。

### 6.1 深化轮测试体系引用（WP6 · 可执行物）

> **入口正本**：`04_测试与红队.md`（通道 A 八类 / 通道 B / 红队 / 器械自检 / 红先证）+ `scenarios/README.md` + `scenarios/schema.md` + `scenarios/runner.py`。**剧本齐备 ≠ 产品通过**；未落地实现一律 `UNDECIDABLE`。

| 面 | 引用 | 本轮可复算证据 |
|---|---|---|
| **通道 A（八类）** | `04 §1`；`scenarios/a_*.yaml`（A=48 case） | `runner.py --list` → `by category` 含 contract/property/integration/performance/fault/concurrency/security/calibration |
| **通道 B（破坏性）** | `04 §2.3`；`scenarios/b_destructive.yaml`（B-DES-01..15） | 15/15 条；每条 trigger + oracle + evidence |
| **通道 B（场景）** | `04 §2.4`；`scenarios/b_scenarios.yaml`（B-SCN-01..07） | 7/7 条；八要素（触发/事件/checkpoint/回滚/MD5/UI/治理/自检） |
| **红队总回归** | `04 §3`；`scenarios/redteam/{h0,h1,h2,h3,new_adversarial}.yaml` | H0 4 + H1 6 + H2 10 + H3 4 = 24 + NEW 5；`expected_verdict` 字段 100% |
| **器械自检** | `04 §4.1`；逐案 `selfcheck.json`（执行期） | 观测类型 → 证据；自检不成立 ⇒ `UNDECIDABLE` |
| **红先证两跑** | `04 §4.2`；runner builtin 自动 `redgreen.pair_ok` | RED=`AssertionError` ∧ GREEN=通过；external `not_run` 不判非恒真 |

**红线（深化轮强化）**：

- **不得只用 UI 点选**：凡行为系统（agent/会话/治理/黑盒）必须走**提示词注入范式**（原生 setter + input + Enter）→ 八环逐环机判；纯 UI 形态类（布局/排序/入口可达）才允许 UI 手法单独收口。
- **通道 B live 仅端口自检**：`runner.py --live --offset N` 只做 `127.0.0.1:9333+N` TCP 可达性；真实注入由执行期专用探针承载（`04 §2.1`）；未接线 ⇒ `UNDECIDABLE`。
- **剧本 70 case 为工具自检**（`[实证-工具]` 2026-11-03），**不是** Track A/B 产品实测；不得当作 FC7–FC13 证据。
- **停止规则**：`04 §6`（≤5min / deadline / 无界循环禁 / 无窗 / avail≥6144MB / RSS≤1GB / 并发≤256 / 不 kill / 不重启共享核桥）。

---

## 七、追加批（append-only）

> 新工作以**新批次**入场（自带闭合判据 / 负责人 / 回退点），不污染既有闭合；追加不覆写。

| 批次 | 内容 | 前置门 | 产物 / 证据 |
|---|---|---|---|
| **v1（本批）** | 规划四件套 + note + README + 双轨占位 | `_contract` | 本目录 6 文件 |
| **v1.1（GL 合并轮）** | 四锚/双轨落盘 + 双轨片段并入 + R1 HARD 修复 | `_contract` | 00/01/02/03/05 + 四件套刷新 |
| **v2（深化轮 · 本批）** | `06_工程规格.md` + `04_测试与红队.md` + `scenarios/**`（70 case）+ `07_GN004_SELFCHECK.md`；四件套刷新 + 拓扑 v2 + 台账深化 | `_contract §11`（WP6） | 06（含并入的 §B）/ 04 / scenarios / 07 / 四件套刷新；**未闭合；T1 已拉起（08 CAUTION-PASS；R2/R3 HARD=0）** |
| 追加批 1（待定） | R1 红队发现项修复 | T1 审查结论 | 修订记录 + 复审 |
| 追加批 2（待定） | 执行期 WP1–WP5 | V1/V2/V3/V4 | `test_reports/**` + 证据包 |
| 追加批 n（待定） | 人类裁决/契约变更（s0601） | 人类 | 变更档 + 复审 |

---

## 八、交接状态（三段，强制）

> **旧表述保留（v1.1，原文引文）**：
> - **(1) 工程过程**：读 `_contract` + 模板 + f32/f37 参考 + 9 篇依据 → 定档 L2 → 冻结 J/V/FC/WP/双轨/红线 → 写 T0.1–T0.3（M4 三叶）→ M1/M2/M3 并行产出 00/01/05/02/03 → R1 红队 → GL 合并 + 并入双轨 + 修 HARD。
> - **(2) 交接状态**：**T0.1–T0.8 完成（含 M1–M4 真实 task_id、R1 真实 task_id、GL 合并）；T0.9（T1 GN-004）未开始；执行期 WP1–WP5 未开始** · 三值 = **未闭合**。
> - **(3) 最终结果**：产出 **38 task** 清单 + [P] 合法性（P0-A/P0-B/P0-R/P1–P5）+ 逐次台账（M1–M4/R1 真实 id；执行期待回填）+ 双通道计划；未闭合项 = **T1（GN-004）未拉起、执行期全部未开始**；接续入口 = `topology.md §八` brief → T0.9（T1 拉取）。

**v1.2（深化轮）刷新**：

- **(1) 工程过程**：v1.1 合并轮 → 深化轮（WP6）：GL 追加 `_contract §11` → W1 [P-D1] 并行 M1/M2/M3 → W1.5 GL 合并 `06B`→`06`（删临时件）→ W2 [P-D2] M4（W4.1→W4.2→W4.3）→ W3 [P-D3] R1 深化复审（`ses_e60677cd1ffeZP7i3mBW7QxUoK`；§九：HARD=0）→ W4 GL 终验/gate package。
- **(2) 交接状态**：**T6.1–T6.7 完成（M1/M2/M3 真实 `task_id`；`06B` 已并入 `06` 并删除）；T6.4–T6.6 M4 已完成；T6.8（R1 复审）已完成（§九：HARD=0）；T6.9（GL 终验）未开始；T0.9（T1 GN-004）已拉起（08 CAUTION-PASS；R2/R3 HARD=0；V1 待人类）；执行期 WP1–WP5 未开始** · 三值 = **未闭合**。
- **(3) 最终结果**：产出 **47 task**（T0=9 / T1=6 / T2=6 / T3=6 / T4=6 / T5=5 / T6=9）+ [P] 合法性（P0-A/P0-B/P0-R/P1–P5 + **P-D1/P-D2/P-D3**）+ 逐次台账（M1/M2/M3/M4/R1 真实 id）+ 双通道计划（含 04/scenarios/runner 引用）；未闭合项 = **T1 已拉起（08 CAUTION-PASS；R2/R3 HARD=0）、V1 待人类、执行期全部未开始**；接续入口 = 先读 `07_GN004_SELFCHECK.md` → 跑 `scenarios/runner.py --list` → `tasks.md §二 T6.9` → V1 人类裁决。

### 8.1 任务计数复算（脚本口径）

```powershell
$f = "D:\eureka_agent\.trae\specs\cui-panguan-system\tasks.md"
$lines = Get-Content -LiteralPath $f -Encoding UTF8
foreach ($t in 0..6) {
  $n = ($lines | Where-Object { $_ -match "^\s*-\s*\[[ xX]\]\s+\*\*T$t\.\d+" }).Count
  "T$t=$n"
}
$all = ($lines | Where-Object { $_ -match "^\s*-\s*\[[ xX]\]\s+\*\*T\d+\.\d+" }).Count
"total=$all"
```

- **公式**：`count(Tn) = |{行: 匹配 ^\s*-\s*\[[ xX]\]\s+\*\*Tn\.\d+}|`；`total = Σ_{n=0..6} count(Tn)`。
- **期望**：`T0=9 / T1=6 / T2=6 / T3=6 / T4=6 / T5=5 / T6=9`；`total=47`。若不符 → 本文件计数漂移，回退本节重算（不静默改数）。

---

## 九、统一底座细化轮（v3 · append-only，2026-11-04）

> **性质**：追加批；**不改** T0–T6 既有条目。权威 = `_contract §14`；细节 = `11`–`14` + `15_GN004_READINESS.md`。
> **三值**：未闭合；T7.x 勾选至多表示动作完成，**闭合须证据**。

### 9.1 T7（WP7–WP13）任务清单（13 项）

- [ ] **T7.1 WP7 core+ports 契约**（13 端口签名、7 子模块边界、状态机、幂等/watermark/锁/背压/G8、import 边界）　依赖 `_contract §14` + `12 §2/§3`　`[P]` P7-CORE　判据 FC20　回退：`_contract §11.3` 命名
- [ ] **T7.2 WP7 运行时骨架**（Supervisor/ControlServer/WorkspaceRuntime；`cui.control` 六方法）　依赖 T7.1　`[P]` P7-CORE　判据 FC20　回退：`12 §2.2` 状态机
- [ ] **T7.3 WP8 root/storage**（`cui.root/1.0.0`、双键 CAS、统一 registry、`ROOT` 32B、恢复截断）　依赖 T7.1　`[P]` P7-ROOT　判据 FC19　回退：`11 §7.7` M3–M6
- [ ] **T7.4 WP8 存储适配器**（fs/sqlite/memory/test；WAL/fsync/原子写/GC）　依赖 T7.3　`[P]` P7-ROOT　判据 FC19　回退：`06 §1.3`
- [ ] **T7.5 WP9 opencode 适配器**（SSE+db 回放/OOB/工程仓 scope/五时点/`snapshot:false`/零基线/共存/G8）　依赖 T7.1/T7.3　`[P]` P7-ADP　判据 FC21　回退：`12 §4.2`
- [ ] **T7.6 WP9 eurekaagent 适配器**（U1/产品运行时/设置页三档+手动+钳位+只写 θ+I-G7/U6/G8）　依赖 T7.1/T7.3　`[P]` P7-ADP　判据 FC21　回退：`12 §4.4`
- [ ] **T7.7 WP10 fallback**（纯 Python 10 函数；先绿）　依赖 T7.3　`[P]` P7-NATIVE　判据 FC22　回退：无 native 也可运行
- [ ] **T7.8 WP10 native**（PyO3 10 函数 + GIL/零拷贝 + 双后端逐字节 + fuzz + CI + 打包）　依赖 T7.7　`[P]` P7-NATIVE　判据 FC22　回退：`CUI_NATIVE=off`
- [ ] **T7.9 WP11 IDE 时间线**（`cui.timeline/1.0.0` + `DiffPort` + Monaco 保留 + `sessionBaseline` 回退；不写 IDE 文件）　依赖 T7.1　`[P]` P7-IDE　判据 FC23　回退：旧 baseline 只读
- [ ] **T7.10 WP12 开源解耦**（协议/semver、可选依赖、安全默认、可观测、文档、集群独立、`GovernancePort`）　依赖 T7.1/T7.3　`[P]` P7-OSS　判据 FC24　回退：`12 §6`
- [ ] **T7.11 WP12 迁移**（全文件 KEEP/REFACTOR/RETIRE + 兼容 shim + `legacy-tests` 18 文件 + 证据有效性 + M1–M10）　依赖 T7.3/T7.5/T7.6　`[P]` P7-MIG　判据 FC26　回退：旧模块只读保留
- [ ] **T7.12 WP13 验证/红队**（RT-U 20 + A-ROOT/CORE/ADP/NAT/IDE/OSS/MIG + A-ALG/A-GIT/A-FIX + 红先证 + 器械自检 + 双通道 + FC28/FC29）　依赖 T7.1–T7.11　`[S]` P7-VERIFY　判据 FC25+FC28+FC29　回退：该案 `UNDECIDABLE`
- [ ] **T7.13 WP13 收口自检**（静态断言 `SA-U-*`/`SA-B-*` + 证据包 + 未判定清单；**不代 GN-004**）　依赖 T7.12　`[S]` P7-VERIFY　判据 FC19–FC26（就绪）　回退：保留未闭合项
- [ ] **T7.14 WP14 抗灾不变量**（RTO/SA/稀疏恢复/事件保真/五时点灾难可达性 + `A-ANTI-01..05` + `B-ANTI-01..05` + `19` 预注册对齐 + `20` 红队）　依赖 **T7.1/T7.3/T7.5**　`[P]` P7-ANTI　判据 FC27　回退：该案 `UNDECIDABLE`

> **T7.14 必需项单列（只依赖 V1 最小安全网，不依赖 Rust/IDE/开源/eurekaagent）**：

| FC27 子项 | 必需依赖 | 说明 |
|---|---|---|
| **A RTO** | T7.1（core checkpoint/rollback 签名）+ T7.3（root/CAS/ROOT）+ T7.5（opencode 事件源/scope） | 单路径 `rto_k=7` 与 Δ=100 全断面恢复；**不需要 T7.6/T7.7/T7.8/T7.9/T7.10/T7.11** |
| **B SA** | T7.1 + T7.3 + T7.5 | 最终 root 净变更 + `R(D)` 复算；**不需要 native** |
| **C 稀疏恢复** | T7.1 + T7.3 + T7.5 | 目标/邻域/排除面 MD5；**不需要 eurekaagent** |
| **D 事件保真** | T7.1 + T7.5（T7.3 供崩溃后 checkpoint） | 工具写可重建 + bash 恒 partial |
| **E 五时点/coverage 灾难可达性** | T7.1 + T7.3 + T7.5 | opencode 适配器把宿主边界映射为不透明 `trigger_id`；eurekaagent 随产品排期，不作 V1 前置 |

> **非必需但可并行**：T7.6（eurekaagent）、T7.7/T7.8（native）、T7.9（IDE）、T7.10（OSS）、T7.11（迁移）。它们失败不得阻塞 T7.14 的 V1 抗灾证据；反之 T7.14 不得被它们无限期后置。

> **交叉证据（append-only，2026-11-05）**：URSL P3.2 DR drill 在真实 FS 镜像上完成 4 场景 / 53 项（`test_reports/ursl/p3_2_dr_20261105/**`），可作为 **FC27-C** 的补充输入，并发现/修复 DR-F1/DR-F2 两处 P0（模块14 `cui/core/runtime.py`）。**T7.14 未完成**：FC27-A RTO / FC27-B SA 仍 `[未实测]`（`null`），FC27-D/E 未重跑；本交叉证据不勾选 T7.14、不改变 CP5。

> **计数**：`T7 = 14`；旧 47 + 新 14 = **61 task**（v4 口径）。复算：统计 `^\s*-\s*\[[ xX]\]\s+\*\*T7\.\d+` → 14。

### 9.2 [P] 并行合法性依据（v3，逐对复算）

| 组 | 依据 |
|---|---|
| **P7-CORE** | T7.1/T7.2 写 `cui/core/**` + `cui/ports/**`；与 P7-ROOT/P7-ADP/P7-NATIVE/P7-IDE 目录不相交；无共享装置 |
| **P7-ROOT** | T7.3/T7.4 写 `cui/adapters/{fs,sqlite,memory}/**`；与 P7-CORE/P7-ADP 不相交；fsync 测试用临时仓 |
| **P7-ADP** | T7.5/T7.6 写两个适配器目录；两两隔离；共享 core 只读；不写 `opencode/**`/渲染层 |
| **P7-NATIVE** | T7.7/T7.8 写 `cui/native/**`；先纯 Python 后 native；无 native 也应绿（回退） |
| **P7-IDE** | T7.9 写 `cui/timeline/**`；**不写** `modules/模块8/**`/`cherry-studio-v1.9/**`；只读消费 core |
| **P7-OSS** | T7.10 写文档/协议/配置；与代码目录不相交；静态检查 |
| **P7-MIG** | T7.11 写迁移映射/shim/测试适配；消费 A/B 产物；旧模块只读 |
| **P7-VERIFY** | T7.12/T7.13 **严格后置**，消费全部产物；runner stdlib、不连 4096/8770、无 kill、≤5min |
| **P7-ANTI** | T7.14 写 `evidence/cui_anti_disaster/**` + 19/20 对齐；与 P7-CORE/P7-ROOT/P7-ADP 目录不相交；RTO/SA 装置单次 ≤5min；550k 需受控窗口授权；**不依赖 WP10/11/12**；**T7.6/T7.7 非必需**（eurekaagent/native 不得阻塞 V1 抗灾门） |

### 9.3 逐次委派台账（v3 追加行；字段不可删减）

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | 组级包 / 组级 owner | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|---|
| **A（细化轮）** | P-R1 | `general` | 架构/存储/分层 root | `_contract §13/§14` + `06 §1/§A/§B` + track_a/b | `11` + `A_arch_storage.md` | `note §一` + `tasks §四` | `_contract §14.1` | 架构/存储基线包 / A | **`ses_e5dd9792effep5HnOHHDGmsFOu`** | 已完成（细化产出；**未闭合**） |
| **B（细化轮）** | P-R1 | `general` | 运行时/适配器/Python-Rust/迁移 | `_contract §13/§14` + A ports | `12` + `B_runtime_adapters.md` | `note §一` + `tasks §四` | `_contract §14.1` | 运行时/适配器基线包 / B | **`ses_e5dd94cdeffepZ4wSrBRsrQTwp`** | 已完成（细化产出；**未闭合**） |
| **C（细化轮）** | P-R1 | `general` | IDE 时间线 | `_contract §13/§14` + `cui.timeline` | `13` + `C_ide_timeline.md` | `note §一` + `tasks §四` | `sessionBaseline` 只读 | IDE 时间线基线包 / C | **`ses_e5dd92912ffexNdseJXgeAQ8YZ`** | 已完成（细化产出；**未闭合**） |
| **D（细化轮）** | P-R1 | `general` | 验证/红队/FC-WP/攻击面 | `_contract §13/§14` + `04`/`scenarios`/`R1` | `14` + `D_verify_redteam.md` | `note §一` + `tasks §四` | 该案 `UNDECIDABLE` | 验证基线包 / D | **`ses_e5dd8f8b0ffeOfA4tLvnTHFtvh`** | 已完成（细化产出；**未闭合**） |
| **GL-REFINE** | — | **主线程（非 subagent）** | 合并 + 自审 + 15 就绪包 | 只传受保护内容 + 各叶回报 | 四件套/`_contract §14`/`06 §U`/`04 §10`/`15` | 本目录 | 保留叶产物，不覆盖 | 锚点一致性包 / GL | 主线程（非 subagent） | 进行中（合并/自审） |
| **T7.14（抗灾）** | P7-ANTI | `general`（待启动） | RTO/SA/稀疏恢复/事件保真/五时点灾难可达性 | `_contract §17` + `14 §1 FC27` + `19/20` | `evidence/cui_anti_disaster/*` | `notes §一` + 本表 | `14 §15` | 抗灾不变量包 / WP14 | 待回填（启动后填入真实 `task_id`） | 待启动 |

> **未编造任何 `ses_` ID**；四个 ID 为 `task` 工具返回结果逐字抄录。叶内点由各 lead 自身上下文内联执行，无独立叶级 `task_id`。
> **D 的拓扑性质**：D **不做** A/B/C 的严格前置；其 FC/WP/攻击面判据从冻结 `_contract §14` + 决策说明**独立起草**，最终与 A/B/C 输出对账由 GL 在 R-W3 完成（见 `topology §17.3 R-E3 / §17.4 MIS-R1`）。

### 9.4 双通道测试计划（v3 追加；缺通道 B = 计划不完整）

| 工作包 | 通道 A（过饱和机械化） | 通道 B（提示词注入 → 逐环机判） | 证据落点 |
|---|---|---|---|
| **WP7 核心/端口** | 导入图/端口清单/替身/不变量（`A-CORE-01..05`） | `B-U-01` 的 checkpoint/rollback 环 | `evidence/wp7_core.json` |
| **WP8 分层 root** | root/OID/proof/merge/gc/迁移/O(Δ)（`A-ROOT-01..12`） | `B-U-01` 的 root/coverage 环 | `evidence/wp8_root*.json` |
| **WP9 双适配器** | 事件映射/scope/零基线/G8/钳位/权限/一致（`A-ADP-01..09`） | `B-U-01/02/04/05`（含 live 注入） | `evidence/wp9_adapters.json` |
| **WP10 Python/Rust** | 双后端字节等/fuzz/回退/打包（`A-NAT-01..07`） | `B-U-01` 的 OID 对账环 | `evidence/wp10_native.json` |
| **WP11 IDE 时间线** | API/归因/coverage/回退/分页（`A-IDE-01..07`） | `B-U-03/04`（UI+API 等值） | `evidence/wp11_ide.json` |
| **WP12 开源/迁移** | semver/依赖/安全/文档/往返 + 迁移（`A-OSS-01..06`/`A-MIG-01..03`） | `B-U-03`（无 git）/`B-U-05`（旧会话观察） | `evidence/wp12_*.json` |
| **WP13 验证/红队** | `RT-U-01..20` + 覆盖矩阵 + 红先证/自检 + `20` 全量；本轮 32 已落盘 `scenarios/refine/*.yaml`（`A-ROOT-13..17`/`A-ALG-01..05`/`A-GIT-01..11`/`A-FIX-01..02`/`RT-U-15..20`） | `B-U-01..08`（`B-U-06..08` 已落盘） + `B-ANTI-01..05` | 本目录 + `evidence/` + `scenarios/refine/` |
| **WP14 抗灾** | `A-ANTI-01..05` + RTO/SA/稀疏/事件/五时点 | `B-ANTI-01..05` | `evidence/cui_anti_disaster/*` |

**红线（v4）**：新 case 未写入 runner 前不得计入覆盖；`--list` 落盘前 **70**、本轮落盘 **32**（6 YAML：`root_extra/algorithm/git/fix/u_extra/b_u_06_08`）、落盘后实测 **102（A=77/B=25，load_errors=0）**；旧 138/167 未落盘（**不得写成实测**）；未落地实现 / external 未执行 ⇒ `UNDECIDABLE`；旧 FC 不删除；仅 UI 点选 ≠ 通过；FC19–FC26 全绿 ≠ 抗灾达成（须 FC27）。

### 9.5 交接状态（v3 刷新；v1.2 原文保留）

- **(1) 工程过程**：v1.2 → 人类裁决（自建统一底座，`_contract §13`）→ GL-REFINE 拉起 A/B/C/D（`[P] P-R1`，文件级隔离）→ 四叶产出 `11`–`14` + fragments → GL 合并 `_contract §14` / `06 §U` / `04 §10` / 四件套 → 自审 + `15`。
- **(2) 交接状态**：**T7.1–T7.14 未开始；细化文档 + 全方位修复已落盘；FC19–FC29 / WP7–WP14 双向覆盖完成；GN-004 T1'/R3 已过（HARD=0），**R4 未执行**；V1.1 待人类裁决** · 三值 = **未闭合**。
- **(3) 最终结果**：新增 14 task（T7.1–T7.14）+ P7 组 + 四条真实 `task_id` + 双通道计划；未闭合项 = **WP7–WP14 实现未开始、R4 未执行、旧模块迁移未实施**；接续入口 = `15_GN004_READINESS.md` → `topology §十七` → T7.1。

---

## 十、A 确定性闭环收口（append-only，2026-11-04）

> 人类 2026-11-04 裁决：本轮按 **A 确定性闭环** 收口（`.trae/documents/20261104_模块14_F38闭合口径裁决说明.md`）。本节只登记 A 口径内的确定性项；**不把 A 写成全量闭合**。

### 10.1 A 口径任务与证据

| # | 任务 | 结果 | 证据 |
|---|---|---|---|
| **T8.1** | 迁移缺行修复（T7.11 子项） | `track_b/journal.py` → `REFACTOR` → `cui/core/journal.py`；映射 51→52；`unmapped=[]`；`map_complete=true` | `modules/模块14_崔判官系统/evidence/cui/migration/mapping.json` |
| **T8.2** | legacy 测试计数收敛 | `_contract §14.7` / `spec §16.5`：18→14（在盘 `test_wp*.py`）；14 文件 176 tests 全绿 | `evidence/cui/migration/legacy_tests.json` + `test_reports/f38/legacy_tests_pytest.txt` |
| **T8.3** | native 测试器械兼容 | `_EvidenceTest.run()` 兼容 pytest/unittest；selector 默认期望对齐实现；14 native tests 绿（默认/`CUI_NATIVE=1` 两跑） | `evidence/cui/native/*.json` + `test_reports/f38/native_pytest_*.txt` |
| **T8.4** | 全量回归 | 208 passed（194 core + 14 native；113 subtests）；抗灾 5/5；红队 45 PASS/0 FAIL/8 UNDECIDABLE；import 四零；性能门与 proof 门过 | `test_reports/f38/after_fix_pytest.txt` + `evidence/cui_anti_disaster/summary.json` + `evidence/cui/verify/redteam.json` + `evidence/cui_perf/summary.json` |
| **T8.5** | GN-004 R4 独立审查 | 已提交；结论见 `note.md §十` 与 `checklist.md §十一`（**不代人类 [V]**） | `governance_query(submission_id=…)` + 本目录 note |

### 10.2 三值（A 口径）

- **A 口径可闭合项** = T8.1–T8.4（证据齐、可复算）；**GN-004 R4** 见 §10.3。
- **未实测 / 不可判定** = 550k 冷建、三平台 native CI/wheel、F38 专有 live sidecar 环（FC21/FC25 B-U CUI 环）；FC22 单平台实测已做但三平台 CI 未做 ⇒ **未闭合**。
- **单元三值** = **未闭合**（G4/CP5 未闭合；人类 [V] 未发生）；**不得**把 A 口径写成全量闭合。

### 10.3 GN-004 R4

- 提交方式 = `governance_submit(submission_type="GN-004")`；**执行者不自扮 GN-004、不自行宣称闭合**。
- **结论**：**CAUTION-PASS / 警示放行｜HARD=0｜SOFT_BLOCK=0｜SOFT=1｜NIT=5**。
- **提交/降级记录**：治理路径 `f38-a-closure-r4-20261104` / `f38-a-closure-r4b-20261104` 均返回「当前不可判定」（提前终止、无六字段，审查未完成）；补拉 GN-004 子代理 `ses_e5ab6a9d3ffe6laUHnfiuJTpR7` 完成独立审查。完整记录 = `test_reports/f38/gn004_r4_review.md`。
- 本结论不代人类 [V]；A 口径 HARD=0 ≠ FC19–FC29/CP5 全量闭合。

## 十一、URSL P1 底座加固（append-only，2026-11-04）

> 人类已授权推进 URSL；V-URSL-1 已批准；H-2=模块3；P1 不需要传输架构（V-URSL-3 延后）。本轮写面仅模块14 + F38 四锚 + 本批证据。

### 11.1 P1 执行台账

| # | 任务 | subagent_type | 执行者 / task_id | 产物 | 证据 | 状态（三值） |
|---|---|---|---|---|---|---|
| P1a-1 | G1 reverse delta 持久化 + 重放 | — | 组级 lead 内联（无子叶） | `cui/core/runtime.py` | `test_reports/f38/ursl_p1_20261104/fresh_process.json` | **未闭合**（待 GN-004 T2） |
| P1a-2 | G2 protected 注入 + G4 skipped 降级 + G5 OID 归一 | — | 组级 lead 内联（无子叶） | `cui/core/rollback.py` | `red_first.json` | **未闭合** |
| P1a-3 | G7 checkpoint DAG（parents/supersedes/branch_id） | — | 组级 lead 内联（无子叶） | `cui/core/checkpoint.py` | `test_cui_ursl_p1.py::CheckpointDagTests` | **未闭合** |
| P1a-4 | G8 residue ledger（append-only） | — | 组级 lead 内联（无子叶） | `cui/core/residue.py` | `red_first.json` | **未闭合** |
| P1a-5 | G10 keep-set 含 receipt/open branch | — | 组级 lead 内联（无子叶） | `cui/core/retention.py` | `red_first.json` | **未闭合** |
| P1b-1 | G9 `cui.control/1.1.0` undo/restore + `cui.undo/1.0.0` | — | 组级 lead 内联（无子叶） | `cui/api.py` | `contract_roundtrip.json` | **未闭合** |
| P1b-2 | URSL-FC30（P1 范围）验证 | — | 组级 lead 内联（无子叶） | 测试 + 证据 | `ursl_fc30.json` + `selfcheck.json` | **未闭合** |

### 11.2 通道 A 结果

- `python -m pytest modules/模块14_崔判官系统/tests -q` = **231 passed / 113 subtests / 57.86s**（208 既有 + 23 新增）；`pytest_full.txt`。
- 红先证两跑：`red_first.json`（G1/U6/U9/U10/U11/G8；RED=AssertionError，GREEN=pass）。
- 契约回读（生产写→消费读）：`contract_roundtrip.json`（reverse_delta 字段集 + receipt 字段集 + journal 回读）。
- 器械自检：`selfcheck.json`（CAS before 字节 = `old-a`、journal 记录增长、receipt 落 journal、文件复原）。
- URSL-FC30（P1 范围）：U6/U9/U10/U11 机制闭包通过；**不替代 FC27**。

### 11.3 未闭合 / 接续

- 全部 G1–G10 项在 **GN-004 T2** 前保持 **未闭合**；不得写成全闭合。
- `_contract` 的 `cui.control/1.1.0` MINOR append 未做（本轮写面不含 `_contract`，转 F38 owner）。
- **P2a-1 不在本批**（URSL `tasks §十` 记录另一叶已实施、待独立复核）；P2b redo/compact/fork 未开始；V-URSL-3 未裁（P1 不需要）。


---

## §十二 URSL P0 修复 / 单编译器重构台账（append-only，2026-11-05）

| # | 任务 | 执行者 | 产物 | 证据 | 三值 |
|---|---|---|---|---|---|
| P0-4 | F38 删除第二编译器；只执行 P2a Plan | 组级 lead 内联 | `cui/api.py` | `test_cui_ursl_p0_repair.py::P04SingleCompilerTests` | 未闭合 |
| P0-5 | 同分支旧 checkpoint / restore 非 head / 版本 Blocked | 组级 lead 内联 | `cui/api.py` | `P05OldCheckpointAndRestoreTests` | 未闭合 |
| P0-6 | residue 按 root/seq/session 过滤 | 组级 lead 内联 | `cui/core/residue.py` | `P06ResidueFilterTests` | 未闭合 |
| P0-7 | G10 marker 生产字段 + retention 生产调用 | 组级 lead 内联 | `cui/core/{checkpoint,runtime}.py` | `P04SingleCompilerTests` | 未闭合 |
| G1 | per-checkpoint reverse delta | 组级 lead 内联 | `cui/core/runtime.py` | `test_per_checkpoint_reverse_delta_differs` | 未闭合 |
| GR | git 式保留分级 | 组级 lead 内联 | `cui/core/retention.py` | `GitRetentionTests` | 未闭合 |
| CUI | `recovery` / `undo --priority=preempt` | 组级 lead 内联 | `cui/api.py`、`cui/cli.py` | `CuiRecoveryTests` + `CuiCommandSurfaceTests` | 未闭合 |
| REG | 回归 | 组级 lead 内联 | 测试 | `f38_full_regression.txt` | 未闭合 |

- 通道 A：F38 `249 passed / 113 subtests`（P1 原 231 不回归 + P0 新 18）；模块3 `499 passed / 16 skipped`。
- 红先证：`red_first_run.txt`；器械自检：`p0_selfcheck.json`。
- **未闭合 / 接续**：GN-004 T2 未执行；V-URSL-3 未裁；P2b/P2c/P5 未开始。

## §十三 单写锁 / 默认阻塞 / 抢占台账（append-only，2026-11-05）

| # | 任务 | 执行者 | 产物 | 证据 | 三值 |
|---|---|---|---|---|---|
| L1 | per-worktree 跨进程写锁 + 后来者只读 | 单叶内联 | `cui/lock.py`、`cui/core/lock.py`、`api.create_runtime` | `test_cui_ursl_lock.py::WriteLockTests` + `xproc.json` | 未闭合（待 GN-004） |
| L2 | 写入口统一锁覆盖 | 单叶内联 | `cui/core/runtime.py` | `SerializationTests` + `probe_inprocess_lock.py` | 未闭合 |
| L3 | op.started/op.finished + 崩溃恢复 | 单叶内联 | `cui/core/runtime.py` | `OpJournalTests` | 未闭合 |
| L4 | 默认阻塞（write_locked / recovery_in_progress） | 单叶内联 | `cui/api.py`、`undo_semantics/dto.py` | `DefaultBlockingTests` | 未闭合 |
| L5 | preempt 请求 + 安全点 fence | 单叶内联 | `cui/api.py`、`cui/core/rollback.py` | `PreemptionTests` + `CancellationFenceTests` | 未闭合 |
| L6 | 跨进程回归 / 红先证 / 自检 | 单叶内联 | `test_reports/ursl/lock_20261104/**` | `xproc.json` 3/3、`red_first.json` 5/5、`self_check.json` | 未闭合 |

- **回归**：F38 `264 passed / 113 subtests`（原 249 + 新 15）；模块3 `499 passed / 16 skipped`。
- **不宣称闭合**：交主线程再拉 GN-004 复核本批四锚 + 证据。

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

| # | 任务 | 产物 | 证据 | 三值 |
|---|---|---|---|---|
| F38-P2B-1 | session leg 注入端口 + 诚实未接默认 | `cui/session_leg.py` | `test_cui_ursl_p2b.py` | 已完成（执行态） |
| F38-P2B-2 | `_execute_plan` 两腿拆分 + 并集 + fail-closed | `cui/api.py` | `test_cui_ursl_p2b.py`（13） | 已完成（执行态） |
| F38-P2B-3 | session ops 路由（abandon/restore_tombstone/reexpand/restore_message） | `cui/api.py` | `test_cui_ursl_p2b.py` | 已完成（执行态） |
| F38-P2B-4 | `create_control(session_executor=...)` | `cui/api.py` | `test_cui_ursl_p2b.py` | 已完成（执行态） |

**回归**：F38 URSL 78 passed；F38 全量 286 passed / 113 subtests；模块3 561/16；import boundary 0/0/0/0。**接续**：主线程 GN-004 + G2；本批不宣称闭合。

---

## URSL T2-R6 条件性 P1 回修（append-only，2026-11-05）

| # | 任务 | 产物 | 证据 | 三值 |
|---|---|---|---|---|
| F38-T2R6-1 | `_plan_paths` 去 artifact 回落；入口 legs 覆盖/不相交校验 → blocked | `cui/api.py` | `RawPlanLegBypassTests`（4） | 已完成（执行态） |
| F38-T2R6-2 | recovery 入口同样拦截（begin 前）；不进入 recovery | `cui/api.py` | `..._recovery_raw_plan_missing_legs_is_blocked_before_begin` | 已完成（执行态） |
| F38-T2R6-3 | RecoveryPlan DTO 对称 legs 断言 + 回归 / 红先证 / 自检 | `undo_semantics/dto.py`、证据目录 | `RecoveryPlanLegInvariantTests`（4）、`t2r6_fix_20261105/**` | 已完成（执行态） |

**回归**：F38 URSL 82 passed；F38 全量 290 passed / 113 subtests；模块3 565/16；import boundary 0/0/0/0。**接续**：主线程最终确认与 G2；本批不宣称闭合。

---

## §十四 W2-D 全范围批次登记（append-only，2026-11-08）

> **来源**：人类 D-01..D-15 裁决；权威重排件 = [`ledger/w2d_full_scope_brief.md`](./ledger/w2d_full_scope_brief.md)。
> **性质**：**追加批登记（计划）**；不改 T0–T7 / §十–§十三 既有条目；**所有批次 = 未开始**；批次完成 ≠ 全范围完成。三值 = **未闭合**。

### 14.1 批次 → 既有任务映射（FC19–FC29 全范围）

| 批次 | 覆盖 FC-WP | 映射既有任务 | 交付物 | 未闭合标 | 状态 |
|---|---|---|---|---|---|
| **W2D-B1** | FC20 · WP7 | T7.1 / T7.2 | 13 端口 + 7 子模块 + import 四零 | — | 未开始 |
| **W2D-B2** | FC19 · WP8 | T7.3 / T7.4 | 全量 HAMT/256 shard/shard Merkle/**proof**/**split-merge**/GC | proof/split-merge/550k 单目录 `[未实测]/seam` | 未开始 |
| **W2D-B3** | FC21 · WP9 / FC27 · WP14 | T7.5 / T7.6 / T7.14 | opencode 适配（eurekaagent 后置）+ RTO/SA/稀疏/事件/五时点 | eurekaagent / live 注入 `[未实测]/seam`；RTO/SA `[未实测]` | 未开始 |
| **W2D-B4a** | FC22a · WP10 | T7.7（+ T7.8 的纯 Python 部分） | 纯 Python + C 库 + fallback + 逐字节 | — | 未开始 |
| **W2D-B4b** | FC22b · WP10 | T7.8 | PyO3 10 函数 + fuzz + 三平台 CI + wheel | `[未实测]/seam` | 未开始 |
| **W2D-B5** | FC23 · WP11 | T7.9 | `cui.timeline/1.0.0` 8 方法 + get_content + 归因/coverage/回退 | `[未实测]/seam` | 未开始 |
| **W2D-B6** | FC24 / FC26 · WP12 | T7.10 / T7.11 | 开源解耦 + 迁移映射 + 旧测试绿 | 实现/迁移 `[未实测]/seam` | 未开始 |
| **W2D-B7** | FC25 / FC28 / FC29 · WP13 | T7.12 / T7.13 | external oracle 三阶段 + 红先证/自检 + 10/50/300 + 600s/150MB/1GB | 未接线 `UNDECIDABLE`；550k `[未实测]` | 未开始 |
| **W2D-B8** | FC19 / FC27 · WP8/WP14 | T7.3 / T7.14（全量真测） | 550k 冷建（streaming 后）+ RTO/SA 真测 | `[未实测]` | 未开始 |

### 14.2 批次纪律（强制）

- **全范围 ≠ 一次性冻结**：按 D-01 分批次交付；每批护栏 / 资源门 / 独立证据 / 三值 / 回退。
- **D-04 = B 全量**：`shard_count=1` 仅**过渡期临时运行配置**，**不作 V1 通过判据**；未闭合算法标 `[未实测]/seam`。
- **D-06 = 550k**：门 600s/150MB/1GB；单轮/单分片 ≤300s；>300s 逐轮 `approval_ref`；>5min 另需人类逐轮授权。
- **D-07 = 硬前置**：RTO/SA 未实测 → V1 抗灾不成立。
- **D-12 = oracle**：O-1（19 核心）→ O-2（29 红队）→ O-3（B live）；未接线 `UNDECIDABLE`；禁人工点选替代。
- **D-14 = 执行级证据**：无 `evidence/**` + oracle + 自检 + 红先证 + `time_wall` 不得 PASS。
- **D-15 = 写面**：产品码/测试/证据只落 `modules/模块14_崔判官系统/**`；新公共契约 s0601。

### 14.3 证据落点（未执行，仅登记）

| 批次 | 主证据（目标） | 第二落点 |
|---|---|---|
| W2D-B1/B2 | `modules/模块14_崔判官系统/evidence/wp7_core.json` / `wp8_root*.json` | `checklist §十` + 本表 |
| W2D-B3 | `evidence/wp9_adapters.json` / `evidence/cui_anti_disaster/*` | 本表 + `note §W2-D` |
| W2D-B4a/b | `evidence/wp10_native.json` / `evidence/cui/native/*` | 本表 |
| W2D-B5 | `evidence/wp11_ide.json` | 本表 |
| W2D-B6 | `evidence/wp12_oss.json` / `wp12_migration.json` | 本表 |
| W2D-B7 | `evidence/cui/verify/*` / `evidence/cui_perf/*` | 本表 + `checklist §十` |
| W2D-B8 | `evidence/cui_perf/550k*.json` / `rto.json` / `sa.json` | 本表 + `note` |

> **台账字段**：本批不新增 spwarn `task_id`（尚未启动任何子代理）；启动后由拉起方逐字回填 `actual agent id`，不得编造。
> **三值**：全部批次 **未开始**；本表为计划登记，**不是闭合证据**。

---

## §十五 W2-D2 external oracle / D-09 / D-11 静态实现登记（append-only，2026-11-08）

> **来源**：W2-D2 叶；权威件 = [`ledger/w2d2_oracle_brief.md`](./ledger/w2d2_oracle_brief.md)。**登记静态准备任务，不改 T0–T7 / §十四 既有条目；全部未开始。**

| 编号 | 内容 | 交付物 | 状态 |
|---|---|---|---|
| W2D2-ORACLE-REG | external oracle 静态 registry（O-1 19 / O-2 29 / O-3 30 目标 / O-2b 6） | `ledger/w2d2_oracle_brief.md §1` | 静态完成；`wired=false` |
| W2D2-O1 | O-1 19 A 核心 oracle 接线 + 红先证 + 自检 | `evidence/oracle/<case>/**` | 未开始 |
| W2D2-O2 | O-2 29 红队接线（H0/H1/H2/H3/NEW） | 同上 | 未开始 |
| W2D2-O3 | O-3 B live 注入执行器（B-U-01..05 先入 runner） | `evidence/oracle/<case>/**` | 未开始 |
| W2D2-D09-COMPUTE | D-09 静态复算（当前/目标/解析） | 本叶数值（0.1306 / 0.1557 / 0.1904） | STATIC-COMPUTED（非闭合） |
| W2D2-D09-REPRO | D-09 修复 + 执行复现 + F40 证据 | `evidence/cui/verify/de_repro/**` | 未开始 |
| W2D2-D11 | D-11 held-out + p50/p95 raw runs + 归因 | `evidence/cui/verify/xd_ece/**` | 未开始 |
| W2D2-D07 | RTO/SA + 6 类灾难场景 harness（只设计） | `ledger/w2d2_oracle_brief.md §5` | DESIGNED（不执行） |

> **台账字段**：本批不新增 `task_id`（未启动子代理）；启动后由拉起方逐字回填 `actual agent id`，不得编造。
> **三值**：全部任务 **未开始/未接线/未实测**（除静态复算外）；本表为登记，**不是闭合证据**。

---

## §十六 W2-D3 external oracle 接线登记（append-only，2026-11-08）

> **来源**：W2-D3 叶；权威件 = [`ledger/w2d3_oracle_wiring.md`](./ledger/w2d3_oracle_wiring.md)。**不改 §十五 / T0–T7 既有条目。**

| 编号 | 内容 | 交付物 | 状态 |
|---|---|---|---|
| W2D3-REG | `(case_id, assertion_id) → callable` registry（O-1 19 / O-2 29 / O-2b 6 / O-3 30 = 84） | `scenarios/oracles/registry.py` | **结构接线完成**；fixture-ready=0 |
| W2D3-RUNNER | runner 三开关（`--execute-external` / `--oracle-registry` / `--evidence-dir`，默认关闭）+ verdict 合并 | `scenarios/runner.py` | 已实现；默认仍 UNDECIDABLE |
| W2D3-BU | B-U-01..05 入 runner（YAML 计划态） | `scenarios/refine/b_u_01_05.yaml` | 已入 runner（不执行注入） |
| W2D3-STATIC | registry validate / self-test / summary / check-runner / smoke | 本文件 §五 V1–V9 | 静态验证通过（非闭合） |
| W2D3-O1 | O-1 19 核心执行证据（红先证+自检+result） | `evidence/oracle/<case>/**` | 未开始（缺 fixture） |
| W2D3-O2 | O-2 29 红队执行证据 | 同上 | 未开始（缺 fixture） |
| W2D3-O3 | O-3 30 live 注入执行器 + 八环逐环机判 | 同上 | 未开始（live executor 未接） |

> **台账字段**：本批不新增 `task_id`（未启动子代理）；启动后由拉起方逐字回填 `actual agent id`，不得编造。
> **三值**：结构接线 84 / fixture-ready 0 / 运行时 `UNDECIDABLE(external_not_wired)`；**不写 O-1/O-2/O-3 全 PASS**。

---

## §十七 W2-D4 external oracle 可执行 fixture 登记（append-only，2026-11-08）

> **来源**：W2-D4（F38-FIXTURE 执行叶）；权威件 = [`ledger/w2d4_oracle_fixture.md`](./ledger/w2d4_oracle_fixture.md)。**不改 §十四/§十五/§十六 与 T0–T7 既有条目。**
> **四锚已读**：spec / topology / tasks / checklist 原文 + note；另读 W2-D / W2-D2 / W2-D3 / S-D1 / DECISION_ALIGNMENT / S5_REPLAN_v2 / volume_04（2026-11-08）。

| 编号 | 内容 | 交付物 | 状态 |
|---|---|---|---|
| W2D4-EXEC | 8 个真实 oracle callable（O-1 5 / O-2 3；真实 import 实现，RED+GREEN） | `oracles/executable.py` | 执行级完成（非闭合） |
| W2D4-RUNNER | 单案 CLI：PASS/FAIL 写 registry 证据；UNDECIDABLE 只写 `_probes/` | `oracles/run_oracle_fixture.py` | 完成 |
| W2D4-REPORT | 只读 registry 全 84 条求值 + 六值报告 | `oracles/verify_fixture_report.py` | 完成 |
| W2D4-O1 | O-1 执行：A-CON-01 / A-CON-02 / A-PROP-02 / A-SEC-02 / A-CAL-01 | `evidence/oracle/<case>/**` | 4 PASS / 1 UNDECIDABLE |
| W2D4-O2 | O-2 执行：RT-H0-01 / RT-H0-03 / RT-H0-04 | 同上 | 2 PASS / 1 FAIL |
| W2D4-F40 | F40 正式执行（11 case：8 oracle + registry validate/summary + fixture report） | `test_reports/f38/fixfixture_20261108_a/**` | 11/11 PASS（=执行完成） |
| W2D4-COUNT | registry 全 84：PASS 6 / FAIL 1 / UNDECIDABLE 77；fixture-ready 7；BLOCKED 0 | `verify_report.json` | 执行级结果（非闭合） |

> **三值**：本叶 = **执行级完成**；**f38 / V1.1 / CP5 仍未闭合**；O-1/O-2 只执行 8 案，其余仍 `UNDECIDABLE`；O-3 仍 `live_injection_executor_not_wired`。**不写全 PASS。**


---

## §十八 W2-D5 external oracle 可执行 fixture 扩展登记（append-only，2026-11-08）

> **来源**：W2-D5（F38-FIXTURE2 扩展叶）；权威件 = [`ledger/w2d5_oracle_fixture2.md`](./ledger/w2d5_oracle_fixture2.md)。**不改 §十四/§十五/§十六/§十七 与 T0–T7 既有条目。**
> **四锚已读**：spec / topology / tasks / checklist 原文 + note；另读 W2-D / W2-D2 / W2-D3 / W2-D4 / S-D1 / DECISION_ALIGNMENT / S5_REPLAN_v2 / volume_04（2026-11-08）。

| 编号 | 内容 | 交付物 | 状态 |
|---|---|---|---|
| W2D5-EXEC | `oracles/executable.py` 新增 12 个真实 oracle callable（O-1 9 / O-2 3；真实 import 实现，RED=False + GREEN=True） | `oracles/executable.py` | 执行级完成（非闭合） |
| W2D5-O1 | O-1 执行：A-PROP-01 / A-PROP-03 / A-INT-01 / A-INT-02 / A-CONC-01 / A-CONC-02 / A-FI-03 / A-SEC-01 / A-SEC-03 | `evidence/oracle/<case>/<assertion>.json` | 9 PASS |
| W2D5-O2 | O-2 执行：RT-H0-02 / RT-H1-06 / RT-H2-06 | 同上 | 3 PASS |
| W2D5-F40 | F40 正式执行（15 case：12 oracle + registry validate/summary + fixture report） | `test_reports/f38/w2d5_fixture2_20261108_a/**` | 15/15 PASS（=执行完成） |
| W2D5-COUNT | registry 全 84：PASS 18 / FAIL 1 / UNDECIDABLE 65 / BLOCKED 0；fixture-ready 19（O-1 13 / O-2 6） | `verify_report.json` | 执行级结果（非闭合） |

> **三值**：本叶 = **执行级完成**；**f38 / V1.1 / CP5 仍未闭合**；O-1 余 6 / O-2 余 23 / O-2b 6 / O-3 30 仍 `UNDECIDABLE`；RT-H0-04 仍 FAIL。**不写全 PASS。**

---

## §十九 W2-D6 external oracle 可执行 fixture 扩展登记（append-only，2026-11-08）

> **来源**：W2-D6（F38-FIXTURE3 扩展叶）；权威件 = [`ledger/w2d6_oracle_fixture3.md`](./ledger/w2d6_oracle_fixture3.md)。**不改 §十四–§十八 与 T0–T7 既有条目。**
> **四锚已读**：spec 全文 + note 全文 + topology/tasks/checklist 的 W2-D/W2-D2/W2-D3/W2-D4/W2-D5 活性段原文（2026-11-08）。

| 编号 | 内容 | 交付物 | 状态 |
|---|---|---|---|
| W2D6-EXEC | `oracles/executable.py` 新增 6 个真实 oracle callable（A-FI-01 / RT-H2-01 / RT-H2-04 / RT-NEW-03 / RT-NEW-04 / RT-NEW-05；真实 import 实现，RED=False + GREEN=True） | `oracles/executable.py` | 执行级完成（非闭合） |
| W2D6-O1 | O-1 执行：A-FI-01（journal/blob/ROOT/checkpoint 四崩溃点恢复） | `evidence/oracle/A-FI-01/A-FI-01-a2.json` | PASS |
| W2D6-O2 | O-2 执行：RT-H2-01 / RT-H2-04 / RT-NEW-03 / RT-NEW-04 / RT-NEW-05 | `evidence/oracle/<case>/<assertion>.json` | 5 PASS |
| W2D6-F40 | F40 正式执行（9 case：6 oracle + registry validate/summary + fixture report） | `test_reports/f38/w2d6_fixture3_20261108_a/**` | 9/9 PASS（=执行完成） |
| W2D6-COUNT | registry 全 84：PASS 24 / FAIL 1 / UNDECIDABLE 59 / BLOCKED 0；fixture-ready 25（O-1 14 / O-2 11） | `w2d6_fixture3_20261108_a/verify_report.json` | 执行级结果（非闭合） |

> **三值**：本叶 = **执行级完成**；**f38 / V1.1 / CP5 仍未闭合**；O-1 余 5 / O-2 余 18 / O-2b 6 / O-3 30 仍 `UNDECIDABLE`；RT-H0-04 仍 FAIL。**不写全 PASS。**

---

## §二十 W2-D7 external oracle 残余静态核对与 fixture 扩展（append-only，2026-11-08）

> **来源**：W2-D7（F38-FIXTURE4 收尾叶）；权威件 = [`ledger/w2d7_oracle_fixture4.md`](./ledger/w2d7_oracle_fixture4.md)。**不改 §十四–§十九 与 T0–T7 既有条目。**
> **四锚已读（如实）**：spec 结构 + note 的 W2-D–W2-D6 段 + topology/tasks/checklist 的 W2-D/W2-D2/W2-D3/W2-D4/W2-D5/W2-D6 活性段原文（2026-11-08）；旧阶段段未逐行重读。

| 编号 | 内容 | 交付物 | 状态 |
|---|---|---|---|
| W2D7-EXEC | 残余 O-2 18 + O-2b 6 逐条只读核对；仅 **RT-U-16** 全必需 clause 可静态产出 | `oracles/executable.py` | 执行级完成（非闭合） |
| W2D7-O2B | RT-U-16（metadata forgery）真实 fixture：root tamper `CUI-E-213` / shard `owner_hint,fencing_token` `CUI-E-221` / same oid diff bytes `CUI-E-230`；`tampered_accepted=0`、`same_hash_diff_bytes=0`、`err_230_or_2xx=1` | `evidence/oracle/RT-U-16/RT-U-16-a2.json` | **PASS** |
| W2D7-PROBE | 6 条真实 probe（RT-H2-02 / RT-H1-03 / RT-H3-03 / RT-H3-02 / RT-H1-05 / RT-U-19）；只写 `_probes/`，不冒充 fixture | `evidence/oracle/_probes/*.json` | UNDECIDABLE（probe） |
| W2D7-F40 | F40 正式执行（10 case：7 oracle/probe + registry validate/summary + fixture report） | `test_reports/f38/w2d7_fixture4_20261108_a/**` | 10/10 PASS（=执行完成） |
| W2D7-COUNT | registry 全 84：PASS 25 / FAIL 1 / UNDECIDABLE 58 / BLOCKED 0；fixture-ready 26（O-1 14 / O-2 11 / O-2b 1 / O-3 0） | `w2d7_fixture4_20261108_a/verify_report.json` | 执行级结果（非闭合） |

> **三值**：本叶 = **执行级完成**；**f38 / V1.1 / CP5 仍未闭合**；O-1 余 5 / O-2 余 18 / O-2b 余 5 / O-3 30 仍 `UNDECIDABLE`；RT-H0-04 仍 FAIL；A-CON-02 / RT-U-19 漂移保持 UNDECIDABLE。**不写全 PASS。**

---

## §二十一 W5 fixtures 静态扩张（4 叶并行 + 合并复算；append-only，2026-11-12）

> **来源**：S5 f38 fixtures 静态扩张任务（group lead 中层 + 4 叶）；组级契约 = `test_reports/f38/fixtures5_20261112/GROUP_CONTRACT.md`；组账 = `GROUP_LEDGER.md`。**不改 §十四–§二十 与 T0–T7 既有条目。**
> **四锚已读（group lead）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 现行 W2-D..W2-D7 活性段 + `note.md` + `ledger/w2d7_oracle_fixture4.md` + `registry.py`（2026-11-12）；4 叶各自读四锚并记录于 leaf_report。

| 编号 | 内容 | 交付物 | 状态 |
|---|---|---|---|
| W5-L1 | A-PERF-01 真实静态 bench fixture（DJCT D0/D10/D100/FLAT）；A-PERF-02 / A-FI-02 / A-CAL-02 / A-CON-02 probe | `test_reports/f38/fixtures5_20261112/L1_w5d1_20261112/**` + `evidence/oracle/A-PERF-01/**` + `_probes/**` | 1 fixture PASS + 4 probe |
| W5-L2 | RT-U-15 受控 git 恶意 repo fixture（hooks/filter/alias/fsmonitor/outbound 全 0 + 正控 + env 注入拒绝）；RT-U-17/18/19/20 probe | `.../L2_w5d2_20261112_a/**` + `evidence/oracle/RT-U-15/**` + `_probes/**` | 1 fixture PASS + 4 probe |
| W5-L3 | O-2 H1/H3/NEW 11 案独立复核 → probe | `.../L3_w5d3_20261112/**` + 11 `_probes/*.json` | 11 probe（0 fixture） |
| W5-L4 | O-2 H2 7 案独立复核 → probe | `.../L4_w5d4_20261112/**` + 7 `_probes/*.json` | 7 probe（0 fixture） |
| W5-MERGE | registry 全 84 复算 + 两新 fixture 独立复跑（F40） | `.../merge/verify_report.json`、`merge/merge_summary.json`、`merge/f40_recheck_*/**` | 2/2 PASS（执行完成）；ready 28 |
| W5-COUNT | registry 全 84：fixture-ready **26 → 28**（O-1 15 / O-2 11 / O-2b 2 / O-3 0）；PASS **27** / FAIL **1** / UNDECIDABLE **56** / BLOCKED **0** | `merge/verify_report.json` | 执行级结果（非闭合） |
| W5-NEQ | 26 条真实 probe 只写 `_probes/`，机检无 `<case>/<assertion>.json` 碰撞；未把 probe 当 fixture | `merge/merge_summary.json` | 诚实 |
| W5-TASKID | `L1=ses_e306e9775ffe4qkr1Gl04Io74n` / `L2=ses_e306e4caaffe1kloq1fEwsDH1H` / `L3=ses_e306e0e58ffe1UziCFqvoPXha5` / `L4=ses_e306dda2affepodmUeSILBdknL` | 本表 + `GROUP_LEDGER.md §一` | 逐字回填 |

> **三值**：本组 = **执行级完成**；**f38 / V1.1 / CP5 仍未闭合**；O-1 余 4 / O-2 余 18 / O-2b 余 4 / O-3 30 仍 `UNDECIDABLE`；RT-H0-04 仍 FAIL（未改判）；A-CON-02 / RT-U-19 漂移保持 UNDECIDABLE；550k 未授权。**不写全 PASS。**

---

## W8 impl_needed 扩张（append-only，2026-11-16）

| 编号 | 内容 | 交付物 | 状态 |
|---|---|---|---|
| W8-TRIAGE | 20 条 impl_needed 逐条实现缺口诊断（hook/clause/文件/est/decision） | `test_reports/f38/w8_impl_20261116/impl_triage.json` | 20/20（implement 3 / keep_undecidable 17） |
| W8-IMPL-H1-05 | `cui_sigma.t_star_conditional_report`（tstar_label='conditional'）→ fixture | `modules/模块14_崔判官系统/cui_sigma.py` + `evidence/oracle/RT-H1-05/**` | **PASS**（RED 反事实 falsified） |
| W8-IMPL-H1-03 | `track_b.rd.rd_identifiability`（b_marked_undecidable + kept_b=0）→ fixture | `.../track_b/rd.py` + `evidence/oracle/RT-H1-03/**` | **PASS**（正控判别器非恒真） |
| W8-IMPL-H3-03 | 同 surface（b_label='residual' + b_in_acceptance_gate=False）→ fixture | `.../track_b/rd.py` + `evidence/oracle/RT-H3-03/**` | **PASS** |
| W8-HUMAN | 3 条 human_needed 决策包（选项/影响/回退/建议，不裁决不改判） | `.../human_decisions.md` | A-CON-02 / RT-H2-10 / RT-U-19（保持 UNDECIDABLE） |
| W8-PRODUCER | producer 经 F40 执行（RED/GREEN 两跑 + selfcheck） | `test_reports/f38/w8_impl_20261116/f40_producer_20261116T114856Z/**` + `producer_results.json` | 1/1 PASS；wall 0.543s |
| W8-VERIFY | registry 全 84 复算（独立求值路径，expect-ready=31） | `.../verify_report.json` + `f40_verify_20261116T114901Z/**` | 1/1 PASS；wall 0.544s |
| W8-COUNT | registry：fixture-ready **28 → 31**（O-2 11→14）；PASS **27→30** / FAIL **1** / UNDECIDABLE **56→53** / BLOCKED **0** | `.../verify_report.json` + `summary.json` | 执行级结果（非闭合） |
| W8-INVARIANT | RT-H0-04 仍 FAIL；RT-U-19 仍 UNDECIDABLE；RT-H2-02 仍 UNDECIDABLE；O-3 30 未碰；`executable.py`/`_contract.md`/scenarios/registry/tests 未改 | 本表 + `GROUP_LEDGER.md §五` | 守住 |
| W8-TASKID | 无子叶（group lead 收缩为叶自持执行；未 spawn、未编造 `ses_`）；**组级中层 actual_agent_id = `ses_e1bd78952ffeXy1zra1t5h0psL`**（拉起方从 task 工具结果逐字回填） | `GROUP_CONTRACT.md §二` / `GROUP_LEDGER.md §一` / 本表 | 诚实登记 |

> **三值**：本批 = **执行级完成**；**f38 / CP5 / V1 未闭合**；O-1/O-2/O-3 均未通过；RT-H0-04 仍 FAIL（未改判）；RT-U-19 / A-CON-02 / RT-H2-10 待人类裁决（保持 UNDECIDABLE）；550k/live/RTO/SA 未授权未测。**不写假 PASS。**

---

## W8-aspect D4=A1 + D5=B1/B2（append-only，2026-11-16）

| 编号 | 内容 | 交付物 | 状态 |
|---|---|---|---|
| W8AS-D4 | A-CON-02：场景对齐冻结 06 §B.7（去 healthz.version）+ oracle 按冻结字段集求值；产品零改动 | `scenarios/a_contract.yaml` + `oracles/executable.py::a_con_02` + `evidence/oracle/A-CON-02/**` | **PASS**（GREEN：ref_idem/cap_single/frozen_ok） |
| W8AS-D5B1 | RT-H2-10 B1：变更档 + 产品报告面 `a6_status='bench_not_verifiable'`/`a6_closure_evidence=0` + oracle | `.trae/documents/20261116_模块14_RT-H2-10_A6口径.md` + `cui_validation.py::a6_isolation_report` + `oracles/executable.py::rt_h2_10` + `evidence/oracle/RT-H2-10/**` | **PASS**（静态诚实声明） |
| W8AS-D5B2 | RT-H2-10 B2：MDLT 真实注入剧本 + 前置门 | `test_reports/f38/w8_b2_mdlt/{DESIGN.md,preflight.json,B2_RESULT.md}` | **BLOCKED**（窗口未进入；G6+G10；不伪造、不合并不掩盖 B1） |
| W8AS-PRODUCE | 两案经 F40 跑 `run_oracle_fixture.py` 产 fixture | `test_reports/f38/w8_aspect_20261116/f40_produce_20261116T__/**` | 2/2 PASS（1.078s） |
| W8AS-VERIFY | registry 全 84 复算（expect-ready=33） | `w8_aspect_20261116/verify_report.json` + `f40_verify_20261116T131500Z/**` | 1/1 PASS（0.542s） |
| W8AS-REGRESS | 产品回归 pytest + registry↔runner 对齐 | `f40_checkrunner_20261116T132000Z/**`（pytest 84 passed；`missing_from_runner=[]`） | 通过 |
| W8AS-COUNT | fixture-ready **31→33**；PASS **30→32**；FAIL **1**（RT-H0-04 未改判）；UNDECIDABLE **53→51**；BLOCKED **0** | `w8_aspect_20261116/{verify_report.json,summary.json}` | 执行级结果（非闭合） |
| W8AS-INVARIANT | RT-H0-04 仍 FAIL；RT-U-19 仍 U；RT-H2-02 仍 U；O-3 30 未碰；共享核 4096/桥 8770/人类 23333 未触碰 | 本表 + `note.md` W8-aspect 段 | 守住 |
| W8AS-TASKID | 无子叶（group lead 收缩为叶自持）；组级中层 `actual_agent_id=ses_e1bd78952ffeXy1zra1t5h0psL`（W8-TASKID 已登记） | 本表 + `note.md` | 诚实登记 |

> **三值**：本批 = **执行级完成**；**f38 / CP5 / V1 未闭合**；A-CON-02 与 RT-H2-10（B1）已 PASS；B2 = **BLOCKED**（A6 未接决策路径 + 无 provider 注入，未进入窗口）；RT-H0-04 仍 FAIL；RT-U-19 仍 UNDECIDABLE；O-3 30 / live / 550k / RTO / SA 未碰未授权。**不写假 PASS。**

---

## W8-b2red D6=C1 + B2 红队攻击集（append-only，2026-11-16）

| 编号 | 内容 | 交付物 | 状态 |
|---|---|---|---|
| W8BR-D6 | RT-U-19：场景接受 `CUI-E-202`（D6=C1）+ producer 复现真实 restore | `scenarios/refine/u_extra.yaml` + `test_reports/f38/w8_b2_redteam_20261116/gen_rt_u_19.py` + `evidence/oracle/RT-U-19/**` | **PASS**（err_code=CUI-E-202；false_recovery=0） |
| W8BR-B2 | A6 红队攻击集 4 案（直调/伪造 token/绕过/嵌套泄漏），复用 runner 入口，in-process | `scenarios/redteam/{a6_attacks.yaml,a6_registry.py}` + `w8_b2_redteam_20261116/redteam_results.json` | **4/4 REJECT → PASS**（violations=0 / leak=0） |
| W8BR-RT-H2-10 | RT-H2-10 = B1 标签 + 红队攻击集 PASS；B2 不再标"需真实注入点" | `w8_b2_redteam_20261116/{DESIGN.md,summary.json}` | **PASS** |
| W8BR-RUNNER | `scenarios/runner.py --channel A --case A6-RT-01..04 --execute-external --oracle-registry a6_registry.py` | `w8_b2_redteam_20261116/f40_runner_a6_20261116T135500Z/**` | 4/4 PASS（all_external_pass） |
| W8BR-VERIFY | registry 全 84 复算（expect-ready=34） | `w8_b2_redteam_20261116/verify_report.json` + `f40_verify_20261116T140000Z/**` | 1/1 PASS |
| W8BR-COUNT | fixture-ready **33→34**；PASS **32→33**；FAIL **1**（RT-H0-04 未改判）；UNDECIDABLE **51→50** | `verify_report.json` + `summary.json` | 执行级结果（非闭合） |
| W8BR-FIX | 器械 D-T1：A6-RT-02 `pi` 不在 FORBIDDEN 集→假阴；改 `p_true` 后通过（未改产品/未放宽判据） | `scenarios/redteam/a6_registry.py` | 修复 |
| W8BR-TASKID | 无子叶（group lead 收缩为叶自持）；组级中层 `actual_agent_id=ses_e1bd78952ffeXy1zra1t5h0psL` | 本表 + `note.md` | 诚实登记 |

> **三值**：本批 = **执行级完成**；**f38 / CP5 / V1 未闭合**；D6=C1 → RT-U-19 **PASS**；B2 红队 → A6 攻击集 **4/4 REJECT**（violations=0/leak=0），RT-H2-10 **PASS**（B1+红队）；RT-H0-04 仍 FAIL；RT-H2-02 仍 UNDECIDABLE；O-3 30 / live / 550k / RTO / SA 未碰未授权。**不写假 PASS。**

---

## W8-H0 RT-H0-04 可得性（append-only，2026-11-16）

| 编号 | 内容 | 交付物 | 状态 |
|---|---|---|---|
| W8H0-INVEST | `corr(q,p_true)` 可得性调查：p_true 仅禁止键+标量仿真参数，无配对 `(q,p_true)` 数据路径 | `test_reports/f38/w8_h0_20261116/INVESTIGATION.md` | 停手依据成立 |
| W8H0-GATE | 闸门包（A 真实校准实验 / B 改判据 s0601 / C 保持 FAIL）+ 需要的裁决 | `w8_h0_20261116/{GATE_PACKAGE.md,gate_package.json}` | 待人类裁决 |
| W8H0-NOVERDICT | RT-H0-04 保持 **FAIL**（未改判、未改 UNDECIDABLE、未伪造 PASS）；产品/场景/oracle/registry 零改 | 本表 + `note.md` | 守住 |
| W8H0-COUNT | 无 delta：fixture-ready **34** / **33P·1F·50U**（RT-H0-04 仍 FAIL） | `w8_h0_20261116/verify_report.json` | 快照一致 |
| W8H0-TASKID | 无子叶；组级中层 `actual_agent_id=ses_e1bd78952ffeXy1zra1t5h0psL` | 本表 + `note.md` | 诚实登记 |

> **三值**：本批 = **停手待裁（gate package）**；**f38 / CP5 / V1 未闭合**；RT-H0-04 **仍 FAIL**（不可伪造）；需人类在 A/B/C 中裁决（A 需定真值来源/口径/样本/区间）。**不写假 PASS。**
>
> **后续（2026-11-19）**：人类已改走 **A（5 轮采样）**；见 `H0-CALIB-5R` 与 `§Rb+`。本节 A/B/C 不再待裁，保留为历史断面。


---

## §Rb+ Rb+ 低灾率证据与实验拓扑（append-only，2026-11-19）

> 权威件 = `test_reports/f38/rb_plus_20261119/{RB+_PREREG.md,GROUP_CONTRACT.md,GROUP_LEDGER.md,RB+_REPORT.md}`。本表只登记执行与 `task_id`。

| 阶段 | `subagent_type` | actual agent id | 交付物 / 证据 | 状态（四值） |
|---|---|---|---|---|
| P0 GL | 主线程（非 subagent） | 本会话 | PREREG + 组契约 + 组账 | PASS（G0） |
| O oracle | `general` | `ses_e0e201e78ffeQ3Mt6CI8fGy2wl` | `O/RB+_ORACLE.{md,json}` | **PASS（G1）** |
| R replay/rig | `general` | `ses_e0e1fcaaaffe5mVfMaq7SJ3dna` | `R/RB+_REPLAY.md` + `R/rig/**` | **PASS（G4）** |
| F field | `general` | `ses_e0e1f7e3affexUdm6Re295t0bP` | `F/RB+_FIELD_SCHEMA.md` + schema | **PASS（旁路）** |
| H1 低 p | `general` | `ses_e0e066bd4ffebvxh4Ds4a7aDh3` | `H1/RB+_H1.{md,json}` | **FAIL（C5/C6/C8）· G2 PASS** |
| H2 | `general` | `ses_e0e0627b8ffelCvvFqy3HtNWiN` | `H2/RB+_H2.{md,json}` | **PASS（G5，7/7）** |
| D 诊断 | `general` | `ses_e0df26048ffeKuEZLIQ3eFy4Bb` | `D/RB+_DIAGNOSIS.{md,json}` | **G3 不改算法** |
| Report | 主线程（非 subagent） | 本会话 | `RB+_REPORT.md` | 已落盘（不闭合） |

- 预算：算法改动 0/1；top-up 0/1；单案/整轮均未超墙；资源门满足。
- 三值：本批执行级完成；**f38 / CP5 / V1 = 未闭合**；RT-H0-04 **仍 FAIL**。
