# 快照「单次算法」策略报告（GL-SNAP-ALGO · 2026-11-02）

> **性质**：只读研究 + 算法原型实测 + 方案设计。**不构成闭合**；结论供主线程汇总与人类裁决。
> **写面**：仅 `test_reports/investigation/snapshot_algo_20261102/`（本文件 + 四叶报告 + `raw/**`）。未改 `opencode/` 基线、未改 `.trae/documents/`、未改任何锚点、未写 `public/`、未启停 dev/核/桥、未 kill 进程、未触碰共享影子仓。
> **证据等级**：**[实证]** 直接观测/实测｜**[源码]** 源码读取｜**[推断]** 由证据推理未直接观测｜**[不可判定]** 现有证据不足。
> **组级契约（四叶共用，防漂移）**：F=文件数｜D=目录数｜Δ=每 checkpoint 变更文件数｜CAS=内容寻址存储｜manifest=path→content-id｜root=持久树根｜journal=append-only 变更日志｜uncertain=可能未被日志覆盖的路径集。基线数字仅引用不自造；所有新判据先红后绿；单轮 ≤5min；探针无窗；node 经 Python subprocess。

---

## 〇、一页结论（给决策用）

### 0.1 推荐方案（一句话）

> **把 durable 事件流当作文件系统的 WAL：写入时增量摄取（intent + settle + 已有 diff），CAS 存内容、逆向补丁链存历史，checkpoint 只发布一个 O(1) 的 root/jseq；回滚 = 带「当前内容==after 哈希」守卫的逐路径逆向应用。永不扫全树。**
> 这条线的本质是：**快照不是"给工作区录影"，而是"给写操作记账"**；文件系统只承担「核对」职责，不承担「发现」职责。

### 0.2 关键数字（全部本机实测，详见 §9）

| 指标 | 实测 | 来源 |
|---|---:|---|
| 自定义 CAS+持久树 checkpoint（70k，Δ=0/1/3/10/100） | **6.4 / 18.6 / 21.6 / 37.9 / 253.7 ms** | L-CORE |
| 同树 2k vs 70k 的 Δ≤10 checkpoint | 几乎持平（最大差 2.8ms）⇒ **不随 F 增长** | L-CORE |
| 树 diff（Δ=1/10/100） | 0.54 / 1.02 / 8.35 ms | L-CORE |
| 单文件 restore（200KB） | 3.58 ms | L-CORE |
| 100 版×200KB 磁盘放大 | **0.064（N=50）/ 0.016（N=200）** | L-CORE |
| 现状 git 四段（add+write-tree+commit-tree+update-ref）70k | **1.02–1.09 s** | L-GIT |
| git fast-import **full-tree** 70k / 550k 窄 / 550k 宽 | **0.75–0.86s / 8.6–9.0s / 17.6–20.2s** | L-GIT |
| git fast-import **增量** 冷进程（70k / 550k） | **0.36–0.41s / 0.24–0.31s** | L-GIT |
| git 常驻侧车增量（70k / 550k） | **0.115–0.216s / 0.132–0.217s**（地板 ~100ms） | L-GIT |
| 工具写 intent 在 durable 事件中的保真率 | **99.97%（3,747/3,748；唯一例外无副作用）** | L-EVENT + 组 lead 复核 |
| `edit` input 含 old/new；metadata 含 diff | old/new **100%（3,546/3,546）**；diff 点名核验 **244/244 非空**，3,000 条长度 p50 **987B** / p99 6,957B，`truncated=true` 0 | L-EVENT + 组 lead 复核 |
| `write` input 含完整 content | **100%（1,171/1,171）**；但 **无 diff**（0/156） | 组 lead 复核 |
| 每聚合 seq 连续 0..counter（1,564 聚合 / 1.735M 事件） | **0 例外** | L-EVENT + 组 lead 复核 |
| watcher 延迟（70k 树） | p50 **56–60ms**、p95 61–65ms、max 74ms | L-WATCH |
| watcher 突发（≤50k 路径、≈2.2k/s） | **路径级缺失 0**，无 error/ENOBUFS | L-WATCH |
| watcher 静默阈值 | **150ms**（涉内容哈希 200ms + 两次一致） | L-WATCH |
| bash 真写比例（7,928 抽样 / 40 人工抽检） | **4.4%–6.4%**（中值 5.4%），全库投影 2,690–3,912 条 | L-EVENT |
| 事件流对"写效果"的覆盖率 | 上界 **88.5%–91.8%**；自包含内容 **≈25%**；下界不可判定 | L-EVENT |

### 0.3 两档交付

| | **最小可行版（MVP）** | **北极星版（North Star）** |
|---|---|---|
| 目标 | 断面可撤销、工具写 100% 覆盖、O(Δ)、零 bootstrap | 可验证全树承诺、任意两断面 diff、跨实例、可 GC |
| 组成 | journal + 逆向补丁链 + CAS（仅大对象/兜底）+ checkpoint 注册表 + watcher 不确定集 | MVP + 持久 Merkle/radix 树 + 全 manifest + 周期校验 + root CAS |
| checkpoint 成本 | **O(1) 发布（≈6ms）+ 摄取积压 O(Δ)** | 同左（树已在摄取时增量维护） |
| 70k 目标 | Δ≤10：**≤40ms**（实测 18.6–37.9）；Δ=100：**≤300ms**（实测 253.7） | Δ≤10：≤100ms（已达）；Δ=100：≤100ms（需 native + group-commit，未测） |
| 550k 目标 | 预期 ≤300ms（O(Δ)，**未实测**） | 550k Δ≤100 ≤300ms（**未实测**） |
| bootstrap | **0**（overlay；首写无 before 时标 partial） | O(F) 一次（产品可从 git index/tree 种子化） |
| 崩溃恢复 | journal CRC 尾扫 + 悬挂 intent 哈希判定 | 同左 + 全树 root 校验 |

### 0.4 必须人类裁决的点（≤5 条，详见 §11）

1. **回滚单位**：采「**按会话的路径写集 + 守卫式逆向应用**」（推荐），还是「工作区全树时间旅行」？（后者在多 agent 同仓会抹掉他人已接受断面。）
2. **是否授权最小核内改动**：`write.ts` 把已算出的 diff 放进返回 metadata（**≈1–5 行**，与 `edit` 对齐），使工具写 100% 自带逆向补丁；**不改 `snapshot/index.ts`**。这是 §4.2 红线例外，但面积极小。
3. **out-of-band 完整性政策**：接受「watcher + 周期校验 + `partial` 标记」的**尽力覆盖**，还是要求「封闭世界」（bash 沙箱化 / 统一写通道）以换取可证明完整？
4. **快照作用域**：是否把 `node_modules/dist/.git/test_reports/.eureka-self-iteration/sandbox` 与三个参考仓排除出快照面？（本仓 F 从 42,847 降到约 13,016 / 8,542 / ~1.7k，取决于是否含文档面；直接决定 bootstrap 与逐路径成本。）
5. **保留与空间预算**：保留 N 个断面 / T 天？磁盘放大按实测 ≈Δ/N，需定 N、GC 策略与压缩档位。

### 0.5 不可判定（Top 5）

1. 550k 规模的自定义 CAS/树 checkpoint（cold build 70k 已 191s，550k 超 5min 纪律，未测）。
2. 真实掉电下 root/目录项的持久性（未做 power-cut；Windows 目录项 fsync 语义未验证）。
3. watcher 在 >2.2k 事件/s 或跨卷/网络盘下的静默丢弃（本机物理达不到该速率）。
4. bash 写的目标、内容、成败（事件流 0% 可知；只能 watcher + 周期校验）。
5. 多写者/多实例并发（仅设计论证，未实现未测）。

---

## 一、拓扑复核与组级契约（rules-7 §十一）

### 1.1 为什么是「1 组级语义层 + 4 叶」

本任务的核心风险不是"少测一个数"，而是**四个证据面互相污染**：算法原型的 blob I/O 与 git 的进程底噪混在一起、事件保真与 watcher 延迟混在一起、dev 仓规模与产品规模混在一起。因此按证据面切叶，**组 lead 持有术语/基线/更正/收敛**，叶只交证据与数据结论，不各自下战略结论。

| 叶 | 证据面（互不重叠） | task_id（逐字，由本 lead 从 task 工具结果捕获） | 第二落点 | 状态 |
|---|---|---|---|---|
| L-CORE | CAS + 持久树原型；70k checkpoint/diff/restore/放大/CDC | `ses_e65ff3201ffek2E5cZfhfyLHUB` | `L-CORE.md` + `raw/core/*` | 已完成（调查） |
| L-GIT | git 工具链基线；70k/550k 窄宽根；fast-import/侧车/逆向补丁 | `ses_e65ff183affe59EmytkDjjotUF` | `L-GIT.md` + `raw/git/*` | 已完成（调查） |
| L-EVENT | durable 事件保真、seq/watermark、bash 倾向、崩溃悬挂 | `ses_e65afcfcdffeKqoy7D5aorfM1K` | `L-EVENT.md` + `raw/event/*` | 已完成（调查） |
| L-WATCH | parcel-watcher 可用性/延迟/突发丢失/静默/半写/成本 | `ses_e65afb614ffenwR9jsRFYKkUgq` | `L-WATCH.md` + `raw/watch/*` | 已完成（调查） |
| GL-SNAP-ALGO（本线程） | 拓扑复核 / 组级契约 / 独立复核 / 算法收敛 / 本报告 | —（非 subagent） | 本文件 | 已完成（调查） |

> 各叶未自报 task_id（正确）；上表由本 lead 逐字抄录。状态为「已完成（调查）」，**非「已闭合」**。

### 1.2 组 lead 的独立复核（不采信叶的自述）

| 复核项 | 方法 | 结果 |
|---|---|---|
| seq 连续性 | 只读 sqlite，按 aggregate 分组统计 `COUNT/MAX/MIN` | 全库 **1,735,999 事件 / 0 异常** |
| `edit` 是否真带 old/new | 抽样 2,923 条 completed edit part | **2,923/2,923 = 100%** |
| `edit` 是否真带可用 diff | 抽样 3,000 条，检查 `state.metadata.diff` 与 `filediff.patch` 的**长度分布**；另抽 244 条点名核验非空 | 长度 **p50 987B / p99 6,957B / max 15,633B**；点名核验 **244/244 非空**；`truncated=true` **0/3,000** |
| `write` 是否带 diff | 抽样 156 条 | **0/156** ⇒ 结构性缺口 |
| `patch` part 停写 | `MAX(time_created)` | 1,097 条，最后 `2026-10-26`（与 `snapshot:false` 吻合） |
| 工具执行时长（intent→settle 窗口） | part `state.time.start/end` 差 | edit p50 **5ms** / p90 34ms / p99 98ms；write p50 **10ms** / p90 30ms / p99 86ms |
| 写内容尺寸 | 抽样 6,000 条 completed part | write p50 **3.9KB** / mean 7.75KB；edit old p50 **183B** / new p50 **330B** |
| dev 仓真实 F（非 git 候选口径） | 文件系统 walk（排除 node_modules/.git/test_reports/SI/sandbox） | **42,847 文件 / 8,224 目录 / 2.28GB / walk 3.7s** |

> **为什么 42,847 与基线 §2.2 的 72,412 不矛盾**：git 的 `ls-files --others` 把三个**嵌套 git 仓**折叠成 3 个条目，并把 `.eureka-self-iteration/`、`sandbox/` 按 ignore 排除；文件系统 walk 则逐文件计数。两者测的是不同面。**这同时暴露一个既有事实：现快照机制本来就没在逐文件记录三个参考仓的内容**（折叠成 3 条），所以"丢失参考仓回滚能力"不成立，但"新系统若直接走文件系统、会看到 42,847 个文件"成立。

### 1.3 器械自检与红先证汇总（四叶）

| 叶 | 器械自检（观测动作确实发生） | 红先证（反事实必须 AssertionError） |
|---|---|---|
| L-CORE | 规模 70,000/70,000；blob 69,979；节点 1,855,505；3 次 cold root 相同；跨进程读回 50/50 | **8/8 判据 + 4 个崩溃点**全部红→绿 |
| L-GIT | 三棵树文件/目录/`ls-tree` 精确核对；全部测量 rc=0；树规格与预期一致 | **7/7 组**红→绿（含"增量 ≤300ms"与"full import 随规模增长"） |
| L-EVENT | v2 called 109、v1 工具 part 134,308、bash 样本 7,928；样本 session 可反查；**发现并消除读取偏斜**（两语句扫描 153≠174 → 单快照 317/316/316） | **4/4 组**红→绿 |
| L-WATCH | 每探针订阅=1、事件>0（21.4 万+）、路径归属正确、CPU 对照 1,954ms/2,000ms | **5/5** 红→绿（含"延迟 <5ms 不可能"与"半写哈希==完整"反事实） |

> **本组唯一一次器械假红**：L-EVENT 首轮逐聚合两语句扫描出现 1 例 `counter=153 / count=174`，改用 `BEGIN…ROLLBACK` 单快照后一致 ⇒ 归因为**在飞写入会话的读偏斜**，不是产品缺陷。已按「器械自检不成立 ⇒ 该结论判当前不可判定」处理并复测。

---

## 二、四条认知纠偏的重述（附本轮证据）

### 2.1 「5 个治理时点 = checkpoint/提交边界，不是数据捕获边界」

**本轮证据支持，并给出了它成立的条件。** 捕获成本发生在**写发生时**（ingest），不在 checkpoint 时：

- ingest 一条写 ≈ blob 写 + 树更新（O(depth)）；checkpoint = 发布 root/jseq（**Δ=0 实测 6.39ms**）。
- 因此"在哪些点 checkpoint"只决定**可回滚的锚点网格**，不决定"哪些写被记录"。
- 原结论"5 点只覆盖三族、漏 71.9% step"在"同步全树捕获"假设下成立；换成 ingest 模型后，那 71.9% 的写**照样在 journal 里**——只是没有 checkpoint 锚点。
- **代价转移**：你仍然需要为"没有锚点的区间"付出一次**回滚粒度**的代价（只能回到最近的锚点）。所以 5 点不是"够不够记录"，而是"锚点够不够密"。建议策略：治理边界必 checkpoint + **写突发自适应 checkpoint**（Δ>0 且距上次 >T 秒时补一个，成本 ≈20ms）。

### 2.2 「snapshot 与治理族执行可以解耦，而且应该解耦」

**成立，且解耦点已经存在。** 现状 `processor.ts:111/434/445/467` 把 `track()` 同步 await 在关键路径；而 durable 事件（v1 的 `message.part.updated.1` 快照 / v2 的 `session.next.tool.*`）在**写执行之前**就已落盘（v1 `running` 状态 2,721/2,721 带完整 input）。因此后台服务完全可以在**不阻塞会话流**的前提下摄取写；会话流只需在边界发 `checkpoint(session, seq)`，带 barrier（§6）。

- 观测证据：工具执行本身 p50 5–10ms，而现状快照 p50 3,301ms ⇒ 99.7% 的时间花在"与写无关的全树扫描"上。
- 解耦后的目标形态：**一个 Madoka 层后台服务持有捕获/存储；会话流只发 checkpoint 请求。**

### 2.3 「agent 自己的写是已知的」

**强成立，比预期更强。** 不只是 `oldString/newString`：

- `edit` 的 durable part 里带 **完整 unified diff**（`metadata.diff` / `filediff.patch`），且是**格式化之后**重新计算的（`edit.ts:191-206`：`contentNew = yield* Bom.syncFile(...)` 后才算 diff）⇒ **这是自足的逆向补丁**（给定磁盘上的 after 文件即可精确还原 before）。
- `write` 的 input 带**完整 content**（100%），但 **不返回 diff**（本轮实测 0/156）⇒ 只缺 before。
- `patch/apply_patch`（v2）带结构化 hunk（`packages/core/src/patch.ts`），本身可逆。
- **但**：formatter 是**外部进程直接写文件**（`format/index.ts:85` spawn），绕过工具与 `FileMutation`；bash 与用户手改也不在事件流。⇒ "已知"的边界是**工具写**，不是"所有写"。

### 2.4 「不要假设 snapshot 必须是 git `write-tree`」

**成立，且本轮把 git 路线的天花板量出来了。**

- 自定义 CAS+树：70k Δ≤10 **18.6–37.9ms**；Δ=100 **253.7ms**。
- git full-tree fast-import：70k **0.75–0.86s**；550k **8.6–20.2s**。
- git 增量 + 常驻侧车：**0.115–0.217s**（地板 ~100ms），能 ≤300ms，但**不可能 ≤100ms**。
- ⇒ git 可以当**可选后端**（对象库即 CAS、tree 即 Merkle），但不是问题定义；**问题定义是「写日志 + 内容寻址 + 提交点」**。

---

## 三、方案全表（10 个方向）→ 评分 → 收敛

### 3.1 全表（复杂度 / 空间 / 难度 / 风险 / 适配 / 证据）

| # | 方案 | 单次复杂度 | 空间放大 | 实现难度 | 正确性风险 | dev/产品适配 | 证据等级 |
|---|---|---|---|---|---|---|---|
| 1 | **逻辑日志快照**（工具事件→逆向补丁/WAL，免扫盘） | **O(Δ)**（摄取）+ O(1) 发布 | 极低（patch p50 987B） | 中（需 baseline/悬挂处理） | 中（首写 before 未知；bash 不可见） | dev 极好；产品需事件 API | **实证（保真 100%）+ 源码** |
| 2 | **CAS + 持久 Merkle/HAMT** | O(Δ·(depth+log16 w)) / O(1) | 低（实测 0.016–0.064） | 中高（树/GC/原子提交） | 低（内容哈希可验证） | 两者均可 | **实证（原型）** |
| 3 | **脏集 + watcher（RDCW/parcel）** | O(事件) + 溢出 O(F) 重扫 | 低 | 中 | **高**（静默丢事件不可检测） | Windows 可用（实测） | **实证** |
| 4 | **逆向补丁链 + 周期基线** | O(Δ)（补丁 p50 987B） | **最低**（比 CDC 还小 1–2 个量级） | 中（逆应用失败回退） | 中（上下文/格式化脆弱） | 两者均可 | **实证（edit diff 100%）** |
| 5 | **CDC + 去重**（大文件/二进制） | O(Δ·bytes) CPU（Python 68.7ms/版） | **0.109 vs 1.0**（9.15×↓） | 中 | 低 | 仅大文件有意义（代码写 p50 3.9KB） | **实证** |
| 6 | **工作区即视图（ProjFS/overlay）** | O(dirty 物化) / **O(1) 丢弃** | 低 | **极高** | 中（半写残留） | **不可用**：需管理员 + 启用功能；且与治理"真实路径求值"冲突 | 文档 + [不可判定]（本机非管理员） |
| 7 | **断面树 DAG**（每 checkpoint 一个不可变根） | O(1) 指针 / 分支 | 低（结构共享） | 中 | 低 | 两者均可 | 设计 + 原型（root 链） |
| 8 | **混合：日志 + CAS/树 + watcher + 周期校验** | **O(Δ)+O(uncertain)** / O(1) 发布 | 低 | 中高 | **低–中（可显式标 partial）** | 两者均可 | **实证组合** |
| 9 | **git fast-import 常驻侧车** | 增量 O(Δ)+~100ms 地板 | 中（git 对象库） | 中（进程/流/同步） | 中（不更新 index ⇒ diff 基准要改） | 需改基线/旁路；550k 增量可达标 | **实证** |
| 10 | **NTFS USN / RDCW 原生** | O(事件) | 低 | 高 | 中（USN 需管理员；wrap 需全量） | 本机不可用（非管理员） | 文档 + [不可判定] |

### 3.2 评分矩阵（设计评分，非实测；权重和为 100）

| # | O(Δ) 25 | 写保真 20 | 崩溃安全 15 | 空间 10 | 实现成本 15 | dev/产品 15 | **总分** |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 逻辑日志 | 24 | 15 | 11 | 10 | 11 | 12 | **83** |
| 2 CAS+树 | 24 | 14 | 14 | 8 | 9 | 12 | **81** |
| 3 脏集+watcher | 14 | 10 | 8 | 9 | 12 | 8 | **61** |
| 4 逆向补丁链 | 24 | 14 | 10 | 10 | 10 | 13 | **81** |
| 5 CDC 层 | 6 | 3 | 2 | 9 | 7 | 8 | **35**（单用不合格，只作层） |
| 6 工作区即视图 | 25 | 6 | 8 | 8 | 2 | 2 | **51**（本机不可达） |
| 7 断面树 DAG | 22 | 8 | 13 | 8 | 9 | 12 | **72** |
| **8 混合（日志+CAS/树+watcher+校验）** | **24** | **18** | **14** | **8** | **8** | **13** | **85** |
| 9 git 侧车 | 16 | 8 | 12 | 6 | 8 | 8 | **58** |
| 10 USN/RDCW | 24 | 12 | 9 | 9 | 3 | 3 | **60**（本机不可行） |

> 评分的两条硬约束：① **单用 watcher 不可作正确性依据**（L-WATCH 实证：静默性）；② **单用 CAS+树需要 bootstrap O(F)**（L-CORE 191s），单用补丁链不需要但脆弱。**8 取两者之长**：补丁链保证低成本与历史，CAS/树只在"需要可验证承诺/需要兜底"时启用。

### 3.3 收敛：为什么是 8，而不是 1/2/9

- **不选 1 单用**：补丁链对 edit 完美，但 write 无 diff（0/156）⇒ 首写 before 未知；且逆应用遇到格式化/上下文漂移会失败，无兜底。
- **不选 2 单用**：全树 bootstrap 在 dev 是 191s（Python）/估计 5–10s（native），产品虽可从 git index 种子化，但"每个会话启动都建全树"是浪费；且全树 root 在 out-of-band 写漏检时会**静默错误**。
- **不选 9**：full-tree 慢两个数量级；增量侧车虽 0.12–0.22s，但 git 不更新 index ⇒ 必须同步改 diff 基准；而且它拿不到 before 内容（除非另建基线）。
- **选 8 的理由**：它把「**写保真**」放在事件流（已有、100%）、把「**内容**」放在 CAS（去重）、把「**历史/回滚**」放在逆向补丁（最小空间）、把「**完整性**」显式降级为 `partial` + 周期校验（诚实）。**没有任何一环需要全树扫描在关键路径上。**

---

## 四、单次算法（DJCT：Delta Journal + CAS + Tree）

> 命名仅用于本报告，避免与既有 `Snapshot` 混淆。

### 4.1 数据结构

```
Blob      := { oid = H(content), size, codec = raw|zstd|cdc }
Entry     := { oid, mode }                          # 文件
DirNode   := sorted[(name, kind ∈ {file,dir}, ref)] # ref = oid | nodeID
NodeID    := H(serialize(DirNode))                  # 内容寻址的树节点（结构共享）
Manifest  := 以路径分量为 key 的持久 16 叉 radix trie（每目录一棵；深度 O(depth + log16 width)）

Record    := { jseq:u64, ts, writer:sessionID, callID, path,
               op: write|edit|patch|observed|delete|rollback,
               before: Ref|ABSENT|UNKNOWN, after: Ref|ABSENT,
               patch?: {old,new,replaceAll} | unifiedDiff,
               confidence: exact|derived|observed|unknown }
Checkpoint:= { id, parent[], root, jseq_lo, jseq_hi, session,
               writes:[path], q_event, q_write, q_effect,
               uncertain:[path], confidence: complete|partial|undecidable }
```

存储落点（原型已验证）：

- blobs：`blobs/<oid[0:2]>/<oid>`，两阶段原子写（`tmp → fsync → os.replace`），同内容去重。
- 节点：sqlite `nodes(oid BLOB PRIMARY KEY, data BLOB)`（L-CORE 实测）；也可换 LMDB/redb。
- journal：`journal.jsonl`（每行带 `len + crc32`），批量 fsync（group commit）。
- checkpoint 注册表：`checkpoints.jsonl` 或 sqlite 单事务；root 用 `ROOT` 32B 文件原子替换。

### 4.2 两条不变量（整个正确性靠它们）

- **I1（写序）**：先 `put_blob(after)` 落盘 → 再 append journal → 才允许被任何 checkpoint 引用。
- **I2（提交序）**：先 journal fsync → 再发布 root/checkpoint；root 是唯一提交点。
- 推论：root 可见 ⇒ 它引用的所有 blob 与 journal 记录都已持久；崩溃只会留下**孤儿**（可 GC），不会留下**悬空引用**。

### 4.3 ingest（写发生时，后台，不阻塞会话）

```
def on_event(e):
  case e is tool.called(callID, tool, input):          # v1: part 首次带 input 的 running 快照
    if tool in {write, edit, apply_patch}:
       pending[callID] = Intent(path=input.filePath(s), spec=input, seq=e.seq, ts=e.ts)
  case e is tool.success/failed(callID):               # v1: completed/error 快照
    it = pending.pop(callID)
    if e.success: ingest(it, settle=e)
    else:
       if maybe_effect(it): uncertain.add(it.paths)    # 可能已写但未确认
  case e is watcher.updated(path, kind):
    dirty.add(path)                                    # 只入脏集，不立即读
  advance(applied_seq) after journal fsync

def ingest(it, settle):
  after = settle.exact_bytes ?? read_file(it.path)      # 工具写：input/output 即精确内容；观测写：读盘
  before = it.before                                    # Route A 钩子：工具内存里的 contentOld
        ?? chain.state(it.path).oid                     # 已知状态缓存（上一版的 after）
        ?? reverse_from_metadata_diff(it.path, after)   # edit：durable diff 的逆向（自足）
        ?? UNKNOWN
  if before == UNKNOWN: uncertain.add(it.path)
  oid = put_blob(after)                                  # 去重；大文件可 zstd / CDC
  append Record(jseq++, it.writer, it.callID, it.path, op, before, oid,
                patch=或 it.diff, confidence=…)
  tree.put(it.path, Entry(oid))                          # O(depth + log16 width)
```

要点：

- **edit 的逆向补丁来自 durable metadata.diff**（实测 3,000/3,000 非空，p50 987B）；这是「不建基线也能回滚 edit」的关键。
- **write 的 before 走链上已知状态**；若链断（首写/外部改），标 `UNKNOWN` 并进入不确定集，checkpoint 降级为 `partial`。
- 同一路径多个写按 `jseq` 串行应用；不同路径可并行 blob 写（16 线程）。

### 4.4 checkpoint（提交时，O(1) 发布）

```
def checkpoint(session, seq, policy="strict", deadline_ms=250):
  # 1) 等摄取追平（不是等全树扫描）
  wait_until(applied_seq >= seq, timeout=deadline_ms)     # 追平成本 = 该窗口的 O(Δ)
  # 2) 写安全 watermark
  open = [i for i in pending if i.seq <= seq]
  q_write = (min(i.seq for i in open) - 1) if open else seq
  # 3) 把 watcher 脏集落成 observed 记录（只处理 dirty，不碰全树）
  ingest_dirty()                                          # O(|dirty|)
  conf = "complete" if (not open and not uncertain) else "partial"
  # 4) 发布（唯一提交点）
  flush_journal(fsync=True)
  cp = Checkpoint(id=next_id(), parent=[last_root(session)], root=tree.root,
                  jseq_lo=last_hi, jseq_hi=jseq, session=session,
                  writes=records_of(session, last_hi, jseq),
                  q_event=seq, q_write=q_write, q_effect=effect_watermark(),
                  uncertain=sorted(uncertain), confidence=conf)
  append_registry(cp); fsync
  return cp
```

**关键点**：`checkpoint` 的额外成本 = **摄取积压（O(Δ)）+ fsync（≈6ms）**，与 F 无关。实测 Δ=0 为 6.39ms；Δ=10 为 37.86ms（这 37.86 主要是摄取 10 个 blob/节点的成本，不是发布成本）。

### 4.5 rollback（带守卫的逐路径逆向）

```
def rollback(cp):
  conflicts = []
  for rec in reversed(cp.writes):                        # 逆序，保证同路径多写
    cur = hash_file(rec.path)                            # 只哈希被回滚的路径，O(Δ)
    if cur == rec.before: continue                       # 已经是目标态（幂等）
    if cur != rec.after:                                 # 别人在我之后写过
        conflicts.append(rec.path); continue             # 不覆盖，报告冲突
    if rec.before == ABSENT: remove(rec.path)
    elif rec.before is blob:  atomic_write(rec.path, blob(rec.before))
    else:                                                 # 仅有 patch
        ok = reverse_apply(rec.path, rec.patch)           # 逆应用 + 逐 hunk 校验
        if not ok: conflicts.append(rec.path)             # 无法安全逆应用
  append Record(op=rollback, of=cp.id, conflicts=conflicts)   # 回滚本身也是一条记录
  return conflicts
```

三条安全性质：

1. **不抹他人**：`cur != after` 即判冲突，绝不覆盖（解决 `restore` 全工作区覆盖的致命缺陷）。
2. **幂等**：`cur == before` 直接跳过；重放安全。
3. **可审计**：回滚是 append-only 记录，不是"消失"。

### 4.6 复杂度（与实测对照）

| 操作 | 理论 | 70k 实测 | 说明 |
|---|---|---|---|
| ingest 1 写（~4KB） | O(bytes + depth) | ~5–19ms（Δ=1 含 fsync） | 大头是 blob fsync，不是树 |
| ingest 100 写 | O(Σbytes + 100·depth) | 253.7ms（Δ=100） | blob 写 72.6% / 节点 18.9% |
| checkpoint 发布 | **O(1)** | 6.39ms（Δ=0） | fsync + registry |
| checkpoint 含积压 Δ | O(Δ) | 18.6 / 21.6 / 37.9ms（Δ=1/3/10） | 与 F 无关（2k vs 70k 持平） |
| 两 checkpoint diff | O(Δ·depth) | 0.54 / 1.02 / 8.35ms | 树按 node-id 剪枝 |
| 单文件 restore | O(bytes) | 3.58ms（200KB） | |
| rollback | O(Δ) 哈希 + O(Δ) 写 | 与 restore 同量级（推断） | 每路径一次哈希 + 一次写 |
| verify(dirty) | O(|dirty|) | stat ~0.047ms/路径（L-CX） | 只在不确定集上做 |
| 周期全量 verify | O(F) stat | 70k ≈3.3s（外推） | 后台、摊销，不在关键路径 |
| bootstrap（北极端） | O(F·(1+depth)) | 191s（Python）/ 估计 5–10s（native） | 仅一次；产品可由 git seed |

### 4.7 正确性论证

- **引理 1（全序）**：journal 单写者 + 单调 `jseq` ⇒ 同一工作区的写有全序。
- **引理 2（确定性）**：node-id = H(节点内容)，root 是 journal 前缀的函数 ⇒ 相同前缀必得相同 root（L-CORE 三次 cold build root 相同，实证）。
- **引理 3（区间性）**：`cp.writes` 恰为 `(上次 jseq_hi, 本次 jseq_hi]` 内该会话的写；对同一路径逆序应用即回到区间起点。
- **定理 1（安全回滚）**：若对 `cp.writes` 中每条路径 `cur == after`，则 rollback 后这些路径精确等于 `before`；未被写的路径不变（恒等）。证据：逐条构造。
- **定理 2（不破坏并发）**：若 `cur != after`，rollback 不改该路径，只报告冲突 ⇒ 不会撤销他人已接受写。
- **定理 3（覆盖边界）**：工具写（write/edit/apply_patch）的 intent 在 durable 事件中 100%（实测），故**其回滚覆盖率为 100%**；bash/外部写的覆盖率 = watcher+校验能证实的部分，且**必然**被标为 `partial`，不静默冒充 complete。

### 4.8 崩溃一致性

| 崩溃点 | 盘上状态 | 恢复动作 | 是否需要 GC |
|---|---|---|---|
| blob tmp 写一半 | `tmp/*` 半文件 | 启动删 `tmp/*` | 否 |
| blob 已 rename、未 append journal | 孤儿 blob | 旧 root 可用；mark/sweep 回收 | 是 |
| journal 记录写一半 | 尾部 CRC 失败 | 截断到上一条完整记录 | 否（尾部丢弃） |
| 节点已写、未发布 root | 不可达节点 | 旧 root 可用；标记不可达 | 是 |
| root 已 replace | 新 root | 直接可用 | 视保留策略 |
| intent 已落盘、settle 缺失（实测 41 条，其中 4 条写类） | 磁盘可能已写 | 按 `after` 哈希判定：==after 则采纳；==before 则丢弃；都不等 ⇒ `unknown_effect`，标 partial | 否 |

> L-CORE 已用构造式复现 4 个崩溃点（未 kill 进程），root 原子性/孤儿/未提交 journal 的行为与上表一致；**真实掉电未测**（见 §10）。

### 4.9 多写者并发

| 场景 | 方案 | 代价 |
|---|---|---|
| 同进程多会话（产品常态） | 单写者 journal 服务 + 按路径串行；不同路径并行 blob | 无锁竞争；checkpoint 按会话切分 |
| 多进程同工作区（dev 常态，实测 5 进程） | **一个机器级 sidecar**（Route B 优势）持有唯一 journal；各核通过事件流/文件锁接入 | 需要跨进程归属与去重（同一写可能被两个核各报一次 → 用 `callID/oid` 幂等） |
| 多写者同时改同一路径 | 按路径锁 + 版本 CAS；rollback 守卫 | 冲突显式返回，不静默覆盖 |
| 多写者并发发布 root | root CAS（`UPDATE meta SET root=? WHERE version=?`）+ rebase 重试 | 冲突时 O(Δ·depth) 重放；不阻塞读 |

**未实现/未测**：多写者真实并发（L-CORE 仅设计论证）。这是 §10 的未判定项。

### 4.10 与 5 个治理时点的关系（checkpoint 网格策略）

```
必 checkpoint：submission 终态 / task 返回 / GN-004 审查点（治理边界）
补 checkpoint：Δ>0 且距上次 >T（建议 T=30–60s），或 Δ≥K（建议 K=20）
不 checkpoint ：纯只读 step（off；成本为 0）
```

- 由于发布是 O(1)，"多打几个 checkpoint"不再昂贵；昂贵的是**保留**（GC 要保持 root 可达）。
- 因此档位从「off / submission / task / step」变成「**锚点密度 + 保留策略**」两维，而不再是"每 step 要不要扫全树"。

---

## 五、空间换时间（量化预算）

### 5.1 内存

| 项 | 预算 | 依据 |
|---|---|---|
| dirty set | 8–64B/路径（哈希集） | 只在 watcher 事件后短暂存在 |
| pending intents | ~1–10KB/条（含 input） | 并发工具数 ≤ 十几个 |
| 树节点缓存 | 64–256MB（LRU 上限） | 70k 全树 1.86M 节点 / 313MB 落盘；热路径只需 O(depth) 节点 |
| journal 缓冲 | 1–16MB（group commit） | 批量 fsync |
| **常态 RSS 估计** | **50–150MB** | watcher 实测 38MB；树缓存 + 缓冲另加 |

### 5.2 磁盘（CAS / dedup / 压缩 / CDC / GC / retention）

| 项 | 数值 | 依据 |
|---|---|---|
| 每写 blob（代码） | p50 **3.9KB**（write）/ patch **987B**（edit） | 组 lead 抽样 |
| 历史存储（edit 走 patch） | ≈ Σpatch bytes；100 次 1 行改 200KB 文件 ⇒ **~0.05MB**（对比全 blob 20.7MB / CDC 2.26MB） | L-CORE + patch 尺寸推算 [推断] |
| 全 blob 放大（Δ=3×100，200KB） | **0.064（N=50）/ 0.016（N=200）** | L-CORE |
| CDC 放大 | **0.109 vs 1.000**（9.15×↓），但 Python CPU 68.7ms/版 | L-CORE |
| 压缩 | 文本 2–4×（zstd，推断） | [推断] |
| GC | 以保留 root 为根 mark/sweep；孤儿只来自崩溃前未提交写 | L-CORE 崩溃模拟 |
| retention | 建议：保留 N=50 断面或 T=7 天（与实测放大 ≈Δ/N 对齐）；超期只保留"接受过的断面" | 设计 |

### 5.3 CPU（哈希选择 / 并行 / 只哈希变更字节）

- **只哈希变更字节**：内容来自事件（write content / diff）；不需要为未变文件重算哈希（manifest 已有 oid）。
- **哈希算法**：sha256 在 Python 实测 200KB/0.18ms ≈ **1.1GB/s**；Node `crypto` 同量级；blake3 可再快 2–4×（需三方库）。
- **并行**：按文件并行（L-CORE 16 线程把 28.9ms/文件降到 2.25ms/文件，12.8×）。
- **瓶颈不是哈希，是每文件 fsync**：Δ=100 的 184ms 里主要是写 blob 的元数据/刷盘。**group commit（每批一次 fsync）是 Δ 大时的第一优化项**。

### 5.4 树策略对比

| 策略 | 更新 | diff | 回滚 | 空间 | 结论 |
|---|---|---|---|---|---|
| **持久 Merkle/HAMT（16 叉 radix）** | O(depth·log16 w) | O(Δ·depth)（节点剪枝） | O(1) 换根 + O(Δ) 物化 | 结构共享，低 | **推荐**（L-CORE 已验证） |
| 持久 B-tree | O(log F) | O(Δ log F) | O(1) 换根 | 低 | 可行，但实现/页管理更重 |
| 路径压缩 trie | O(路径长度) | O(Δ) | O(1) | 低 | 可行；与 radix 同族 |
| 逆向补丁链 | O(1) append | O(#patches) | O(#patches) 逆应用 | **最低** | **MVP 首选**，但需基线兜底 |
| 全量 manifest 快照 | O(F) | O(F) | O(F) | 高 | 只作冷备份/校验 |

### 5.5 三档预算表

| 规模 | F / D | MVP（日志+补丁+CAS） | 北极星（+全树） |
|---|---|---|---|
| 本仓 dev（含参考仓） | 42,847 / 8,224 / 2.28GB | 0 bootstrap；首写 partial 兜底 | bootstrap ≈5–10s（native，估计）；Python 191s/70k 外推 ~117s |
| **MVP：日志+补丁+CAS** | 0 bootstrap；首写 partial 兜底 | bootstrap ≈5–10s（native，估计）；Python 191s/70k 外推 ~117s |
| 本仓 dev（排除参考仓与产物） | ≈13,016 / ≈2.5k | 0 bootstrap | bootstrap ≈1–3s（native） |
| 本仓 dev（再排除 `.trae/` 文档面） | ≈8,542 | 0 bootstrap | ≈1–2s（native） |
| 本仓 dev（仅代码/治理写面：modules+public+.opencode+.eureka+tests） | ≈1,100–1,700 | 0 bootstrap | <1s（native） |
| 产品小仓 | 10²–10⁴ | 0 bootstrap（git seed 可选） | ≈0.1–0.5s（git index/tree 种子化） |
| 产品大仓 | 70k | 0 bootstrap | 5–10s 一次 + Δ 增量 |
| 产品超大仓 | 550k | 0 bootstrap | 未实测；cold ≤5min 不可达（191s@70k × 7.9 ≈25min 外推） |

---

## 六、barrier 语义

### 6.1 三种 watermark（缺一不可）

| watermark | 含义 | 判据 |
|---|---|---|
| `q_event` | 所有 durable 事件 `seq ≤ q` 已摄取且 journal fsync | 每聚合 seq 连续（实测 0 例外） |
| `q_write` | 所有 `seq ≤ q` 的工具写都已结算（无 open intent） | `q_write = min(open intent seq) − 1`（无 open 则 = q） |
| `q_effect` | 所有 `seq ≤ q` 的 effect-unknown 调用都已用外部证据核对 | bash/外部写经 watcher + 哈希确认 |

**checkpoint 的置信度由三者决定**：`q_event` 总是可推进；`q_write` 在悬挂 intent 处停；`q_effect` 在 bash 窗口停。三值映射到 AC 的三值状态：

- `complete` ↔ 已闭合（工具写全覆盖，无悬挂）
- `partial` ↔ 未闭合（有悬挂/bash 未核对，但已记录写集）
- `undecidable` ↔ 当前不可判定（事件流中断/DB 不可读/违反 I1-I2）

### 6.2 工具写（事件精确）

- intent 在**执行之前** durable（v1 `running` 快照 2,721/2,721 带完整 input；v2 `tool.called` 109/109）⇒ 即使进程崩溃，也能知道"它想写什么"。
- settle 缺失（实测 41 条 / 其中写类 4 条）是唯一反例：**必须按"可能已写"处理**（write 用 after 覆盖幂等；edit 用 old/new 锚串判定），并进入不确定集。
- **结论**：工具写的 barrier 可以做到**不阻塞**：checkpoint 记录 open intents 并标 `partial`，不需要等它们结束；等结束只是提升置信度。

**「不漏写 / 不含半写」的准确边界（必须分清）**：

- **不漏写（逻辑层）**：对工具写成立——intent 在副作用之前 durable（v1 `running` 快照 / v2 `tool.called`）⇒ 即使进程在写途中崩溃，也知道"应该写什么"。
- **不含半写（物理层）**：**不由 journal 保证**。工具是原地写（`fs.writeWithDirs`），L-WATCH 实测 kill 在中途会留下"干净前缀"——journal 记录的 `after` 是完整内容，磁盘却可能是前缀。处置：**回滚/校验时用 `hash(disk) == after` 判定**；不等即视为半写或被外部改，按冲突处理，并可用 CAS 中的完整 `after` 修复。因此 checkpoint 的 `complete` 表示"逻辑写集完整且已核对"，不表示"磁盘无撕裂"；后者由哈希核对给出证据。
- **bash/外部写**：两层都不保证（intent 只有命令文本，effect 未知）；只能 watcher 触发 + 读盘哈希，并标 `partial`。

### 6.3 bash / 外部写（watcher + 静默窗口）

```
on bash.started(callID):
  w0 = watcher.max_seq_or_time()
on bash.settled(callID):
  record bash 的命令文本（只是为了审计，不当作写集）
  wait_quiescence(150ms)                 # 实测尾延迟 ≈60ms，150ms 留 2× 余量
  for p in watcher.paths_since(w0):
     st = stat(p); if st changed: h = hash_file(p)
     append Record(op=observed, path=p, before=manifest.oid(p), after=h, confidence=observed)
  if watcher_gap_suspected: uncertain.add_all(recent_paths); confidence=partial
```

- **bash 的 effect 不可从事件流得知**（L-EVENT：命令文本 100% 可见，效果 0% 可知）；只能靠 watcher 触发 + 读盘确认。
- **watcher 不能作唯一依据**（L-WATCH）：事件会聚合/重复、无溢出告警、`update` 与内容完整性无关。因此它只作**触发器**，内容由读盘哈希确认。
- **关键安全信号**：tmp+rename 的原子写下，目标路径**不产生事件**、半写只污染 tmp（L-WATCH 实证）⇒ "目标路径无事件" 比 "收到 update" 更强。

### 6.4 watcher 溢出怎么办

- 本机实测：≤50k 路径、≈2.2k 事件/s，**路径级 0 缺失、无 error/ENOBUFS**；但**没有溢出告警** ⇒ 一旦丢，形态是静默的。
- 因此不能"检测溢出后重扫"，只能：
  1. **周期性全量 stat 校验**（O(F)，后台摊销；70k ≈3.3s）；
  2. **不确定性窗口标记**（自上次校验以来的 checkpoint 标 `partial`，直到校验通过）；
  3. **写路径白名单**（治理已知的写面优先核对）。
- 结论：**watcher 只降延迟，不保正确性；正确性来自周期校验 + 显式置信度。**

### 6.5 崩溃后恢复

```
recover():
  reg = 最后一个 CRC 通过且 root 存在的 checkpoint
  tail = scan_journal(after=reg.jseq_hi)          # 逐条 CRC，遇坏即停
  replay(tail) → tree                             # 确定性
  for it in open_intents:                         # intent 已 durable，settle 缺失
     h = hash_file(it.path) if exists else ABSENT
     if h == it.after: 确认
     elif h == it.before: 丢弃
     else: 记录 unknown_effect（partial）
  dirty = uncertain ∪ 所有 confidence != exact 的路径
  schedule verify(dirty); schedule full_stat_verify()   # 后台
```

### 6.6 与治理的接口（关键设计约束）

- checkpoint 返回 `(id, confidence, uncertain[], conflicts[])`；`partial` **必须**作为结构化拒绝理由/风险信号进入治理层（EC-6 L2），不得静默。
- 回滚是 L3（不可逆）动作，**只能由人类/闸门包触发**，不得自动化（与既有 rules 一致）。

---

## 七、Route A / Route B 逐条差异

### 7.1 差异表

| 维度 | **Route A（in-kernel）** | **Route B（off-kernel sidecar）** |
|---|---|---|
| 改动面 | `snapshot/index.ts` + `processor.ts` + `core/git.ts`（§4.2 红线） | 零基线改动；消费 `/api/event`（SSE）+ `/sync/history` + watcher + 独立 CAS |
| 事件保真 | 与 B 相同（都能拿到完整 input/diff） | 与 A 相同（实测 v1 100%、v2 100%） |
| **before 内容** | **免费**：edit/write 工具内存里已有 `contentOld`，钩子直接拿 | **需推**：edit 可从 durable diff 逆推；write 只能靠链上已知状态/基线；首写可能 UNKNOWN |
| 写后精确内容 | 钩子拿到工具写入的 bytes；**但 formatter 外部写仍绕过** | 从 settle 后读盘 / input content 得到；同样受 formatter 影响 |
| bash 覆盖 | 需 watcher（或未来 bash 沙箱钩子） | 需 watcher（同） |
| 启动时序 | 随核启动，无 attach 竞态 | 必须"先 attach 再跑会话"或首 checkpoint 标 partial；漏 attach 期间的写不可补（除非 DB 回放） |
| 多实例 | 每进程一套，跨进程写互不可见（需 watcher） | **一个机器级 sidecar 可跨实例**（dev 5 进程优势明显） |
| 延迟 | 钩子可同步（阻塞工具）或异步（需缓冲）；同步有卡顿风险 | 全异步，绝不阻塞会话；barrier 有事件投递延迟 |
| 崩溃恢复 | 与核同生共死；journal 在盘上，可恢复 | **进程独立**，核崩溃后仍能落完已收事件（更强） |
| 产品打包 | 需维护 fork、升级冲突、§4.2 例外 | 独立进程/服务，随包分发；依赖事件 API 稳定性 |
| 权限/拒绝联动 | 可在写前基于快照状态拒绝（A 独有） | 只能事后观测，不能事前阻止 |
| 证据 | 源码 + 实测（事件/diff/时长） | 源码 + 实测（同上） |

### 7.2 「不在核上」会失去什么、能补什么

**会失去（A 独有）**：

1. **首写 pre-image**（write 无 diff；edit 有 diff 可补）。→ 补法：① 最小核内改动（write 返回 diff，≈1–5 行）；② 链上已知状态；③ 一次性 baseline；④ 标 `partial`。
2. **写前拒绝能力**（基于快照状态做 gate）。→ 补法：治理已有 A3 deny 通道，不依赖快照。
3. **同步 barrier**（无事件投递延迟）。→ 补法：checkpoint 带 deadline，超时标 partial；或用 `/sync/history` 回放到 `q_event` 再发布。

**不会失去（B 也能拿到）**：

- 工具 input 全量（v1 part 快照 / v2 tool.called）；
- edit 的**完整可逆 diff**（durable metadata，3,000/3,000 非空）；
- write 的完整 after content；
- 每聚合连续 seq（可回放）。

**B 额外得到**：跨实例单一 journal（dev 5 进程同 worktree 的天然解）、与核升级解耦、崩溃后仍可落账。

### 7.3 推荐：B 为主，A-lite 为可选增强

- **主路线 = B**：零基线改动、可立即在 dev 落地验证、跨实例。
- **A-lite（需授权，面积极小）**：`write.ts` 在返回 metadata 里带上已算出的 `diff`（并在 format 后重读校准），使 **30,162 条写类调用 100% 自带逆向补丁**；**不碰 `snapshot/index.ts`**。这一步把 B 的唯一结构性缺口（write before）补上，且远小于"重写 snapshot"。
- **完整 Route A（改 snapshot/index.ts + fast-import）不推荐作为第一步**：收益（省 ~6ms 发布 / 免 attach）远小于代价（红线、升级债、`patch()` diff 基准要改）。

---

## 八、dev 与产品：哪些结论可搬、哪些不可搬

### 8.1 参数差异

| 维度 | 本工程 dev | 产品 eureka | 影响 |
|---|---|---|---|
| git 历史 | **无 commit**（`seed()` 恒失效） | 真实仓，有 HEAD/index | 产品可从 git 种子化 bootstrap；dev 不能 |
| 真实 F（文件系统口径） | **42,847 / 8,224 目录 / 2.28GB**（含三参考仓） | 10²–10⁵（视用户仓） | 决定 bootstrap 与 scope 策略 |
| git 候选 U | 72,412（node_modules 65,432；非 node_modules 6,980；嵌套仓折叠成 3 条） | 由 `.gitignore` 决定 | **现快照本来就没逐文件记录三参考仓** |
| 实例拓扑 | **多进程同 worktree**（实测 5 个） | 单实例多会话 + 三族 | dev 需跨进程 journal（B 优势） |
| 配置面 | `.opencode/opencode.json`（当前 `snapshot:false`） | 随包默认 + 用户项目配置 | dev 可立即关；产品要改默认值需裁决 |
| 回滚消费者 | 现在无（f28 未接线） | **f28 在建** | 产品不能"默认关" |
| 事件通道 | v1：`message.part.updated.1`（含 input，running 状态） | 可升级 v2：`session.next.tool.*` | **B 的实现要按 v1/v2 双适配** |
| 写保真 | edit 带 diff；write 不带 diff；apply_patch 0 条 | 同构（v2 有 apply_patch） | write 缺口是共性问题 |
| DB | 16.5GB / 单连接 | 小 | 事件回放/查询成本 dev 更高 |
| watcher | 可用但 flag 默认 **false** | 可随包开启 | 产品可开；dev 需配置或旁路 |

### 8.2 可搬 / 不可搬

**可搬**：O(Δ) 复杂度结论、journal 保真结论（100%）、edit 逆向补丁可用性、CAS/树原型数据、barrier 三 watermark、守卫式回滚语义、watcher 延迟/静默性、"git full-tree 不可作每断面"的裁决。

**不可搬**：绝对毫秒数（dev 小文件 I/O 28.9ms/文件、DB 16GB、5 进程）；bootstrap 191s（Python/70k，产品可用 git seed）；"产品默认关快照"（与 f28 冲突）；"5 点频率"（含开发期直派）；"72k 未跟踪"（git 候选口径，非文件系统口径）。

### 8.3 dev 的 scope 建议（决定 F 与 bootstrap）

| Scope | F | 说明 |
|---|---:|---|
| 全工作区（含参考仓/产物） | 42,847 | 不值得：参考仓是 §4.2 零改动基线，不是回滚目标 |
| 排除 `node_modules/dist/.git/test_reports/.eureka-self-iteration/sandbox` | ≈13,016 | 含三参考仓源码 |
| 再排除 `opencode/`、`cherry-studio-v1.9/`、`vscode/`（零改动基线） | **≈8,542**（若再排除 `.trae/` 文档面） | 推荐 dev 默认上限 |
| 仅代码/治理写面（`modules/` + `public/` + `.opencode/` + `.eureka/` + `tests/`） | **≈1,100–1,700** | 最省；但会失去文档/证据的回滚 |
| 产品 | 按 `.gitignore` + 用户配置 | 默认排除构建产物/依赖 |

> 数字来源：组 lead 文件系统 walk（`%TEMP%\opencode\xcheck4.py`，排除 `node_modules/.git/test_reports/.eureka-self-iteration/sandbox`）；顶层计数：vscode 16,552 / cherry-studio-v1.9 6,939 / opencode 6,340 / .trae 4,474 / `工程预思考` 6,812 / modules 634 / evidence 398。

---

## 九、性能目标与实测（含对既有基线的更正）

### 9.1 两档目标

| 目标 | 最小可行版 | 北极星版 | 实测支撑 |
|---|---|---|---|
| 70k checkpoint（Δ≤10） | **≤40ms** | ≤20ms | 18.6–37.9ms（L-CORE） |
| 70k checkpoint（Δ=100） | **≤300ms** | ≤100ms | 253.7ms（L-CORE）；≤100ms 需 native+group-commit（未测） |
| 550k checkpoint（Δ≤10） | ≤300ms（推断） | ≤300ms（推断） | **未实测**（O(Δ) 预期平坦） |
| 单次发布（Δ=0） | ≤10ms | ≤5ms | 6.39ms |
| diff 两断面 | ≤10ms | ≤5ms | 0.54–8.35ms |
| rollback（Δ≤10） | ≤50ms | ≤20ms | 推断（restore 3.58ms/文件量级） |
| 覆盖率 | 工具写 100% | 工具写 100% + out-of-band 有置信度 | L-EVENT |

### 9.2 实测汇总（关键表）

**自定义 CAS+树（L-CORE，70k / D=7,000）**

| 场景 | 中位 |
|---|---:|
| cold build | 191,424.7ms（RSS 965MB；1,855,505 节点；DB 312.7MB） |
| checkpoint Δ=0/1/3/10/100 | 6.39 / 18.56 / 21.63 / 37.86 / 253.74ms |
| diff Δ=1/10/100 | 0.54 / 1.02 / 8.35ms |
| restore 200KB | 3.58ms |
| 磁盘放大（Δ=3×100） | 0.064（N=50）/ 0.016（N=200） |
| CDC 写放大 / CPU | 0.109 vs 1.000；68.7ms/版 vs 0.18ms/版（Python） |

**git 工具链（L-GIT）**

| 操作 | T70 | T550 窄 | T550 宽 |
|---|---:|---:|---:|
| A 四段合计（add+wt+ct+ur） | 1.02–1.09s | 2.09–2.32s | 1.17–1.29s |
| B full-tree fast-import | 0.75–0.86s | 8.58–9.04s | 17.64–20.20s |
| C 增量 fast-import（冷进程） | 0.36–0.41s | 0.26–0.31s | 0.24–0.26s |
| 常驻侧车增量（F≤100） | 0.115–0.216s | 0.139–0.217s | 0.132s |
| diff name-only | 0.16–0.19s | 0.14–0.19s | 0.11–0.12s |
| 单文件 checkout / cat-file | 0.29 / 0.17s | 0.71 / 0.16s | 0.48 / 0.13s |
| 逆向补丁生成/应用（F=100） | 0.32 / 1.33s | 0.25 / 1.03s | 0.16 / 0.33s |
| fast-import 空启动 | **107.8ms**（102–153ms） | — | — |

### 9.3 对既有基线的更正（必须回填总基线 §十）

| # | 旧结论 | 本轮实测 | 影响 |
|---|---|---|---|
| **C-6** | 「fast-import 70k = 217–233ms，<0.3s 可达」 | **full-tree 70k = 0.75–0.86s**；增量冷进程 0.36–0.41s；只有**常驻侧车增量** 0.115–0.216s | 旧数字把"增量+warm repo"当成"单次快照"；`<0.3s` 只在增量暖态成立，且不可 ≤100ms |
| **C-7** | 「write-tree 70k = 1.43–1.54s」 | 暖态 **0.27–0.38s**；冷 cache-tree 全量重建才是 1.43s | 两个工况不可混用；A 四段合计 1.02s 是暖态 |
| **C-8** | 任务书假设 v2 `session.next.tool.called` 是主通道 | **当前运行核走 v1**：`opencode.db` 1,733,026 条 durable 事件里 `session.next.*` = **0**；工具 input 在 `part`/`message.part.updated.1`（running 状态） | Route B 必须双适配 v1/v2；v2 仅 109 条历史样本 |
| **C-9** | 「每步有 patch part 记录改动文件清单」 | patch part **1,097 条，最后 2026-10-26**；`snapshot:false` 后停写 | **当前没有任何"改了哪些文件"的 durable 文件集证据**；只能靠 intent |
| **C-10** | dev F ≈72k（含 node_modules） | git 候选 72,412；**文件系统真实 F = 42,847**（三参考仓被 git 折叠成 3 条，实际有 29,831 个文件） | scope 决策直接改变 F 与 bootstrap |

> C-6 与旧基线的 3.3–3.9× gap 成因**不可判定**（Defender/深树/环境未隔离）；本报告以本轮实测为准，旧值只作对照。

### 9.4 回答 F（性能目标）

- **O(Δ) 成立**：自定义 CAS/树在 2k vs 70k 上 Δ≤10 持平；git 增量在 70k vs 550k 持平。**"O(D+F+U)" 只在 full-tree/write-tree 路线成立。**
- **70k ≤0.3s**：自定义路线的 Δ≤100 已达（253.7ms）；git full-tree 不可达（0.75s+）；git 侧车增量可达（0.12–0.22s）。
- **550k ≤0.3s**：自定义路线**预期**可达（O(Δ) 平坦），但**未实测**；git 只有"增量+常驻"可达（0.13–0.22s），full-tree 差 23–67×。
- **70k ≤100ms**：自定义 Δ≤10 已达（18.6–37.9ms）；Δ=100 差 153.7ms（瓶颈：小文件 fsync/元数据，非算法）；native + group-commit 的估计下界 50–150ms（**未实测**）。git 路线**不可达**（进程地板 107.8ms）。

---

## 十、未判定（不得当作已知）

| # | 项 | 缺什么 |
|---|---|---|
| U-1 | 550k 规模的自定义 CAS/树 checkpoint | cold build 70k 已 191s（Python），550k 超 5min 纪律 ⇒ 未测；只有 O(Δ) 的平坦性证据 |
| U-2 | 真实掉电下 root/目录项持久性 | 未做 power-cut；Windows 目录句柄 fsync 语义未验证（L-CORE 仅文件内容 fsync + 原子替换） |
| U-3 | 多写者/多实例并发 | 仅设计论证；未实现 per-path 锁、root CAS、rebase |
| U-4 | watcher >2.2k 事件/s、跨卷、网络盘 | 本机物理速率封顶，无法构造；未观察告警 ≠ 不会丢 |
| U-5 | bash 写的目标/内容/成败 | 事件流 0% 可知；抽样 4.4–6.4% 是区间估计，25% 命令截断不可判定 |
| U-6 | formatter 写盘的实际影响 | 代码路径确认（外部进程直接写），但未测其对 diff/内容的影响量级 |
| U-7 | Route B 的 prefetch 窗口 | 工具执行 p50 5–10ms（intent 落盘到 settle），但"sidecar 收到事件到写发生"的窗口未直接测；**不应依赖 prefetch** |
| U-8 | v2 `outputPaths` 恒空（0/80）是设计占位还是投影缺陷 | 未定位 |
| U-9 | 产品真实并发画像（多 tab / 三族并行度） | 需产品活测 |
| U-10 | 用户手动编辑/外部进程写量 | DB 0 记录 ⇒ 覆盖率下界不可判定 |
| U-11 | CDC 在 native（C/Rust）下的 CPU 下界 | 只测 Python（~3MB/s） |
| U-12 | 小文件 28.9ms/文件的归因（AV/NTFS/磁盘） | 未隔离；换机口径可能剧变 |

---

## 十一、风险与人类裁决点

### 11.1 风险

| 风险 | 等级 | 缓解 |
|---|---|---|
| 事件通道 v1/v2 漂移（当前 v1；v2 仅 109 条） | 高 | 双适配层；以 DB 为真值源，SSE 为加速 |
| write 无 diff ⇒ 首写 before 未知 | 高 | A-lite（write 返回 diff）或 baseline/partial |
| watcher 静默丢事件 | 高 | 只作触发器；周期全量 stat 校验；`partial` 显式 |
| 多 agent 同仓回滚冲突 | 中 | 守卫式回滚（cur==after）；冲突列表交治理 |
| 存储增长/GC | 中 | 保留 N 断面；patch 优先；zstd；mark/sweep |
| formatter/外部进程写绕过 | 中 | settle 后读盘 + watcher 确认；标 observed |
| `snapshot:false` 遗留导致无文件集证据 | 中 | 新系统落地前保持现状；落地后由 journal 取代 |
| 改 `opencode/` 基线（A-lite） | 中 | 最小面（1–5 行）+ 独立支线 + GN-004 + 回滚补丁 |

### 11.2 裁决点（≤5）

1. **回滚单位**：按会话路径写集（推荐）vs 全树时间旅行。
2. **A-lite 授权**：是否允许 `write.ts` 返回 diff（≈1–5 行，不改 snapshot/index.ts）。
3. **out-of-band 政策**：尽力覆盖 + partial 标记 vs 封闭世界（bash 沙箱/统一写通道）。
4. **scope**：排除参考仓/产物（dev F 42,847→13,016 / 8,542 / ~1.7k）是否批准。
5. **retention/空间预算**：N=50 断面 / T=7 天 / 压缩档位。

---

## 十二、证据索引

| 类别 | 路径 |
|---|---|
| 本报告 | `test_reports/investigation/snapshot_algo_20261102/REPORT.md` |
| L-CORE | `L-CORE.md` + `raw/core/{cas_store.py,bench_core.py,test_red.py,crash_sim.py,verify_main.py,*.json}` |
| L-GIT | `L-GIT.md` + `raw/git/{*.py,results/result_*.json}` |
| L-EVENT | `L-EVENT.md` + `raw/event/{summary.json,v1_toolparts_sample.jsonl,bash_write_like_all.tsv,bash_write_like_40.txt,v2_events_raw.tsv}` |
| L-WATCH | `L-WATCH.md` + `raw/watch/{*.js,run_node.py,res_*.json}` |
| 源码锚点 | `opencode/packages/opencode/src/snapshot/index.ts`、`.../session/processor.ts:111/434/445/467`、`.../tool/edit.ts:191-206`、`.../tool/write.ts`、`opencode/packages/core/src/{event.ts,file-mutation.ts,patch.ts,snapshot.ts,git.ts}`、`.../filesystem/watcher.ts`、`opencode/packages/schema/src/session-event.ts` |
| 组 lead 独立复核脚本 | `%TEMP%\opencode\xcheck*.py`（只读；未入库） |

### 叶台账（rules-7 §四）

| 叶 | task_id（逐字） | 第二落点 | 状态 |
|---|---|---|---|
| L-CORE | `ses_e65ff3201ffek2E5cZfhfyLHUB` | `L-CORE.md` | 已完成（调查） |
| L-GIT | `ses_e65ff183affe59EmytkDjjotUF` | `L-GIT.md` | 已完成（调查） |
| L-EVENT | `ses_e65afcfcdffeKqoy7D5aorfM1K` | `L-EVENT.md` | 已完成（调查） |
| L-WATCH | `ses_e65afb614ffenwR9jsRFYKkUgq` | `L-WATCH.md` | 已完成（调查） |
| GL-SNAP-ALGO | —（非 subagent） | 本文件 | 已完成（调查） |

> **不宣称闭合**：本报告是调查与设计，不是实施；§十 12 项未判定，§十一 5 项待人类裁决。
