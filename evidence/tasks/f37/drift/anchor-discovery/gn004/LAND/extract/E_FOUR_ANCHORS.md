# E · 只读四锚核验（f37-anchor-discovery）

- 角色：LAND-GN004 下【只读四锚核验叶 E】（叶；不宣称闭合、不越级）
- 日期：2026-11-16
- 元纪律：已加载 `G0-zero-mask-meta-discipline-ritual`（lelouch / Zero），按**叶**读 `references/leaf.md`；本任务为独立核对（不采信实现叶自述），故由本叶亲自逐份读原文，不再下派。
- 读面：`.trae/specs/f37-anchor-discovery/{spec,topology,tasks,checklist,note}.md` **全文**（601 / 547 / 339 / 267 / 358 行，全部读到末行）；对照 `test_reports/f37/drift/anchor-discovery/land/verify/{LAND_VERIFY_REPORT.md,LAND_VERIFY_UPDATE.md}` 全文；另对组包做**定点只读抽查**（WP-02 CLOSEOUT、WP-04 ledger、WP-08 ledger、WP-03 gate artifact）。
- 边界：**只读**。未改任何文件（除本文件）；未跑测试/dev/live/F40/探针；未启停进程；未 pip；未弹窗。
- 诚实声明：本文件只做**原文抄录 + 交叉比对**；一切 PASS/数字均为**引用**，未独立复跑（见 §9.3）。

---

## 0. 三条前置纠错（读原文后的事实）

1. **`checklist.md §11` 不含 H-14f / C-HSG-6 / C-HSG-12 / 人类签收。** f37-anchor-discovery 的 §11 是「**LAND 状态（2026-11-16，现行；§1 为 PRE 基线）**」（`checklist.md:254`），正文 10 行全是 C-AD 状态表（`:258-267`）。H-14f / C-HSG-6 / C-HSG-12 / 人类签收属**另一支线** `f37-homura-s-gun`：`f37-homura-s-gun/checklist.md:318`（`### 11.1 三值`）`:323`「**F37 最终闭合 = 未闭合**（H-14f / C-HSG-6 / C-HSG-12 / 人类签收）」。全仓检索：`H-14f|C-HSG-6|C-HSG-12` 在 `.trae/specs/f37-anchor-discovery/**` 与 `test_reports/f37/drift/anchor-discovery/**` **零命中**（唯一 `C-HSG` 命中为 `spec.md:144` 的 `C-HSG-14` 引用）。→ 要求项 2 的括号内容**跨支线串号**，本文件按实际内容核对并给出映射。
2. **`tasks.md §7` 存在**（`tasks.md:326` `## 7. LAND 状态（2026-11-16）`），但**缺 §6**（§5 在 `:308`，直接跳到 §7）。实际章节结构见 §3.0。
3. **`note.md §14` 存在**（`note.md:353` `## 14. LAND 状态（2026-11-16）`），但 §2 七字段首屏仍停在「14:20 结项快照」（`note.md:53`「最新状态见 §13（2026-11-13 L0 与裁决）」），**未指向 §14**。

---

## 1. C-AD 清单（checklist §1 逐行原文 + 状态标注）

> 来源表：`checklist.md:23` 表头；行号即文件行号。E 判定 = 以「§1 行 + §11 行 + LAND 证据」三方合成，取值限于：已闭合 / 未闭合 / 当前不可判定 / 未测 / PARTIAL。

| # | 判据（原文摘录） | §1 状态（原文） | 证据/复算（原文摘录） | E 判定 |
|---|---|---|---|---|
| 1 | `checklist.md:32` 任意路径（非注册前缀、非 `.md`、`.eureka/` 类）声明锚点可发现；5 份 F701 回归 | **未测（未开始）** | 「WP-03/04 证据目录 + 语料对照」/「recall 表 + 前后对照」 | 已闭合（§11：`C-AD-1..7 | PASS`）——但**证据形不符**：LAND 给的是 recall 42/42（1e4/1e5），未见「5 份 F701 前后对照」 |
| 2 | `:33` 稳态检测 O(1)；范围诊断 O(log A+k)；1e5 无 O(N) 热路径 | **未测** | 「WP-03 `result.json` + `EXPLAIN` 输出」 | 已闭合（§11 PASS；WP-03 Stage 2） |
| 3 | `:34` 改一个文件只处理 Δ（可观测计数） | **未测** | 「WP-03 Δ 计数」 | 已闭合（§11 PASS） |
| 4 | `:35` 回绕/降级/失联显式四值；无静默 FRESH | **未测** | 「WP-05 四值矩阵」 | 已闭合（§11 `C-AD-8/9/11/12` 段不含 4；但 `C-AD-1..7` 覆盖 4） |
| 5 | `:36` 发现只产候选；无 Homura 正式化不影响闭合 | **未测** | 「WP-04/08 pending→preflight」 | 已闭合（§11 1..7 PASS；通道 A 面） |
| 6 | `:37` MMR 追加 O(log A)；1e3 不再 6s 级 | **未测（原型实验已 PASS，产品未落）** | 「WP-03 MMR 对照」/「5000 叶 ms 级 + 旧 Merkle 对照」 | 已闭合（§11 1..7 声称）——**证据指针缺失**：四锚/LAND 文档无 `mmr_5000.json` 结果 |
| 7 | `:38` 索引可删重建；O(N) 且断点续读 | **未测** | 「WP-06 resume 证据」 | 已闭合（§11 PASS；WP-06 resume 3/3、9/9） |
| 8 | `:39` Homura 停摆时 A2/A3 仍发现，标 DEGRADED | **未测** | 「WP-05/08 停摆注入」 | 已闭合（§11 PASS（状态层）） |
| 9 | `:40` 8 态 + 40 合法 / 16 非法；表外拒绝且不写状态 | **未测** | 「WP-01/05 迁移执行器单测」 | 已闭合（§11 PASS；WP-05 strict 40/40） |
| 10 | `:41` `not_ready` 五值契约：半片 ≠ 完整；超时 ≠ 空 | **未测** | 「WP-03/06 三对照（红先证）」 | 已闭合（§11 PASS） |
| 11 | `:42` watcher-only 永不 FRESH；停机窗口 STALE/DEGRADED | **未测** | 「WP-05 四值矩阵」 | 已闭合（§11 PASS） |
| 12 | `:43` D1–D8 每类闭环；PRE-F1..F4 销号 | **未测** | 「WP-05/08 8 案 + PRE 证据」 | 已闭合（§11 PASS（状态层））——检测/恢复主体在 WP-08，WP-08 仍残差（G-7/GC/R4） |
| 13 | `:44` 非 Homura 的 `.anchors` 写 = 0；三条直写路径退役 | **未测（现状 FAIL，见 `VERIFY_LIFE` B5）** | 「WP-04/08 审计」 | **PARTIAL**（§11 PARTIAL：「D2 `.anchors`=0；三条直写路径未全证」） |
| **14** | `:45` 让路四项同时成立（preempt p95≤50ms、注入 ratio≤2.0、slice≤20s、RSS<1GB） | **PASS（product I/O；preempt 0.62–0.69ms/slice 24–27ms/RSS 82–102MB/ratio 0.93–1.07；CPU-spin 2.06–2.64 残差）** | 「WP-08 四指标探针」/「四项同时成立才可声明」 | **已闭合（判据，口径受人类 2026-11-15 裁决限定）**；见 §6 的三处旧口径 |
| 15 | `:46` 多写者零静默丢写（**单写者/CAS 调用方；非无条件**）：`accepted==applied+explicitly_rejected` | **PASS（判据；GN-004 R4）** | 「WP-07 两写者 + naive RMW 反例」 | 已闭合（判据；判据文本相对 spec 被**限缩**，见 §7-B9） |
| **16** | `:47` 可观测 8 态全覆盖（含 INITIALIZING/DRAINING）；healthz O(1) | **未测** | 「WP-08 状态表 + healthz 耗时」 | **PARTIAL**（§11 PARTIAL（4/8）；仅 FRESH/STALE/DEGRADED/UNKNOWN 有 producer） |
| 17 | `:48` 1e6 硬 / 1e7 best-effort / 1e8 本机不可达；标注诚实 | **未测** | 「WP-03/06 实测/外推分列」 | **PARTIAL**（§11 PARTIAL：1e6 仅 WP-03；06/08/09 未跑） |
| 19 | `:49` 顺序两实例+锁关闭反事实（W-VERIFY-1）：GREEN=开锁+reload、A close 后 B open，持久 `mmr_state.leaf_count`==并集（空库 **40** / seed **41**）…RED=lock off+reload off…seed=**21**…CONTROL=仅 reload 开=**41**…第二写者 busy（`IDX-E-BUSY`/`CUI-E-206`…）；不承诺真实并发多写者；R4 跨片 2PC 残差 | **PASS（判据；GN-004 R4 CAUTION-PASS；待人类 [V]）** | 「WP-07/08」/「两实例 RED/GREEN + CONTROL + busy + 独立核验（`impl/wp07/cad19/**`）」 | **已闭合（判据；闭合待 [V]）**；见 §5 |
| **18** | `:50` ROOT↔journal digest 不一致 ⇒ 非 ready / 显式 `stale`；未实现前不得宣称「registry 缺失 + ROOT 篡改」组合 fail-closed | **未测（G-7 未验证）** | 「WP-08 注入 case（G-7）+ `root_pointer.stale` + 消融」 | **PARTIAL**（§11 写「PASS（非 ready）」；但证据形三件中 `root_pointer.stale` 仍 null、消融未见 → 按 §1 自身证据形不足） |

**读表即见的两类硬问题**：
- **§1 与 §11 大面积互相矛盾**：§1 中 C-AD-1..13、16、17、18 写「未测」，§11 写 PASS/PARTIAL（`checklist.md:32-50` vs `:258-267`）。同一文件内部两套口径并存，未加注「§11 取代 §1」的替换标记（仅 §11 表头说明「§1 为 PRE 基线」，`:254`）。
- **C-AD-6 / C-AD-1 的证据形与状态不匹配**：状态已 PASS，但 `mmr_5000`、`5 份 F701 前后对照` 在两份 LAND 核验报告中均未出现（详见 §7-C7/C8）。

---

## 2. checklist §11 全文摘要 + 与 note 的对应

### 2.1 §11 原文（`checklist.md:254-267`）

- 表头：`:254`「## 11. LAND 状态（2026-11-16，现行；§1 为 PRE 基线）」
- `:258`「C-AD-1..7 | PASS | WP-04/03/02/06；WP-02 持久化口径」
- `:259`「C-AD-8/9/11/12 | PASS（状态层） | WP-05 strict；D1–D8 真实检测/恢复 → WP-08」
- `:260`「C-AD-10 | PASS | WP-03/06 not_ready」
- `:261`「C-AD-13 | PARTIAL | D2 `.anchors`=0；三条直写路径未全证」
- `:262`「C-AD-14 | PASS（product I/O） | CPU-spin 2.06–2.64 残差」
- `:263`「C-AD-15 | PASS（单写者/CAS） | 非无条件多写者」
- `:264`「C-AD-16 | PARTIAL（4/8） | WP-08」
- `:265`「C-AD-17 | PARTIAL | 1e6 仅 WP-03；06/08/09 未跑」
- `:266`「C-AD-18 | PASS（非 ready） | `stale=null` 残差」
- `:267`「C-AD-19 | PASS | 顺序两实例+锁关闭」

**§11 缺项**：无 WP 级「人类签收/人类门」行；无「通道 B」行（通道 B 只在 §3/§7，且仍写 BLOCKED，见 §7-A5）；无 G2 行（G2 只在 §4 `G-G2`，`:131`）。

### 2.2 与 note 的对应

- note **没有**与 §11 等价的 C-AD 状态表；对应关系只能借 `note.md:353-358`（§14）四条 bullet：
  - `:355`「全包可交 LAND-GN004/[V] 作落地包审查；**不可宣称全包闭合**」
  - `:356`「已收口：BLK-8（当前 bridge `15C12BD5`）、BLK-9（f38 103/37 全绿；D-T4）；MDLT PASS（v4-flash waiver 仅本轮）；P0 **20/0/1**」
  - `:357`「残余：A-B07；WP-08 8态/G-7/GC/R4；WP-09 0.40/1e5；通道 B 全 UI 后置；1e6/1e8」
  - `:358`「`.trae/specs` 现行状态见 `checklist.md §11` / `tasks.md §7`；BLK-6 group package 已同步」
- 对应缺口：§11 的 **C-AD-13 PARTIAL（三条直写路径未全证）、C-AD-14 CPU-spin 残差、C-AD-15 单写者限缩、C-AD-17 PARTIAL、C-AD-19 待 [V]** 在 note §14 **全未出现**；note §14 的「WP-09 0.40/1e5」也漏掉 checklist `:247` 记录的「rerun 47.5483（1/6 >50）」。
- 「人类签收」在 f37-anchor-discovery 全五件中唯一出现处是 `tasks.md:215`「### 2.19 2026-11-15 最终签收条件（用户裁决）」，其内容为「C-AD-14 during = 产品 I/O … 最终 = 文档同步 + LAND-GN004 + 人类 [V]」（`:217-219`）；**checklist §11 与 note §14 均无人类签收行** → 「人类门」在本支线四锚中**无独立证据行**。

---

## 3. tasks §7 与 §3.2 落地台账

### 3.0 实际章节结构（`tasks.md`）

`§0`（`:11`）→ `§1` / `§1.1`（`:26/:41`）→ `§2`（`:50`）+ `§2.1..§2.26`（`:70..:255`）→ `§3` / `§3.1` / `§3.2` / `§3.3`（`:262/:267/:278/:292`）→ `§4`（`:299`）→ `§5`（`:308`）→ **`§7`（`:326`，无 §6）**。

### 3.1 `tasks.md §7`（`:326-339`）原文要点

- 标题：`:326`「## 7. LAND 状态（2026-11-16）」，表头 `:328`「| WP | 状态 | 残余 |」
- `:330` WP-02「持久化口径闭合 | 端到端 Δ 转 WP-09」
- `:331` WP-03「Stage 2 闭合 | Δ8.0/quiet；1e5 61.28」
- `:332` WP-04「桥接线 BLK-8 PASS（消费函数体级） | U1 stub/SSE 静态；全 UI 后置」
- `:333` WP-05「R5 CAUTION-PASS；O-1 PASS | 待 LAND-GN004/[V]」
- `:334` WP-06「生产接线 PASS | 无专属 MDLT/1e6」
- `:335` WP-07「C-AD-19 PASS；R4 | 不承诺真实多写者/R4 2PC」
- `:336` WP-08「P0 20/0/1；MDLT PASS | A-B07；8态/G-7/GC/R4」
- `:337` WP-09「1e4 5/5 ≤50 | 0.40ms/1e5 61.28」
- `:338`「通道 B | 最小 MDLT PASS | 全 UI 组后置」
- `:339`「1e6/1e8 | WP-03 1e6；06/08/09 未跑；1e8 不可达 | 残差」

**与 §11 / §14 的一致性**：WP 级结论与 checklist §11 大体一致；差异为 ① §11 有 C-AD 粒度、§7 有 WP 粒度，**C-AD-13/14/15/17/19 的 PARTIAL/口径限定在 §7 不可见**；② §7 `:337` WP-09 只写「1e4 5/5 ≤50」，未写「rerun 1/6 >50（max 51.8917）」——与 `checklist.md:247`、`LAND_VERIFY_UPDATE.md:35` 不一致（残差记漏）。

### 3.2 `tasks.md §3.2` 落地段台账（`:278-290`）

- `:278` 标题「### 3.2 落地段（未启动）」——**标题本身已过时**（落地已跑到 W6）。
- `:282` WP-01 行：已回填 6 个 ID（GL-L0 `ses_e2b0613f5ffe…`、L0-A `ses_e2b039f25ffe…`、L0-B `ses_e2b034f86ffe…`、L0-B3 `ses_e2ab5e649ffe…`、GN-004 `ses_e2af571b0ffe…`、Geass `ses_e2a5a40bcffe…`）。
- `:283-285` GL-A / GL-B / GL-C lead 行：`actual_agent_id` = 「**待回填（WP-01 后）**」/「（A/B 后）」；状态「**未开始**」——**与落地实际（groups 已调度）冲突**。
- `:286` 「WP-02..08」合并行：仅回填 GL-A / GL-B 两个 lead ID + **WP-02**（L1/L2/L3/L4 四个 ID）+ **WP-04**（Leaf-1/Leaf-2 两个 ID）；**WP-03、WP-06、WP-07、WP-08 的 actual_agent_id 未回填**。
- `:287` WP-05 行：回填 6 个 ID（B-1 L1 / V / strict L1 / L3 / 基线 / L4），状态「GN-004 R3 CAUTION-PASS；B-1 fixed；待 R4/人类」——滞后于 R5（`:204-207`）。
- `:288` WP-09 行：回填 7 个 ID，状态「**未闭合（待 GN-004 汇总/人类 [V]）**」——滞后于 R3 CAUTION-PASS（`:179`）。
- `:289` LAND-VERIFY 行：`actual_agent_id`「**待回填**」、状态「**未开始**」——**与 LAND-VERIFY 已两次产出（`land/verify/*`）冲突**。
- `:290` LAND-GN004 行：「**待回填**」/「**未开始**」——本轮即 LAND-GN004，仍未登记。

**结论（要求项 3）**：**仅 WP-02 / WP-04 / WP-05 / WP-09（及 WP-01 的 6 个）回填；WP-03 / WP-06 / WP-07 / WP-08 未回填；GL-A/B/C lead 未开始；LAND-VERIFY / LAND-GN004 待回填/未开始。** WP-06 行（`:61`）「生产接线完成…MDLT 未跑；整体未闭合」与 WP-07 行（`:62`）「A-C02 fixed…P0 重跑待」均**滞后**于 `:241`（P0 20 PASS/0 FAIL/1 UNDECIDABLE）、`:257-258`（BLK-8/9 PASS）。违反 `rules-7-a §四` 回填纪律（LAND_VERIFY_UPDATE §2.3 已判 BLK-6）。

---

## 4. note §14、七字段、G2

### 4.1 note §14 原文（`note.md:353-358`）

见 §2.2 引文。**判定**：§14 是**最新**节，但只有 4 条 bullet，无三值表、无 C-AD 表、无「人类门」、无 C-AD-14 口径、无 C-AD-13/16/17 的 PARTIAL。

### 4.2 七字段首屏（`note.md:55-63`）

- `:57` 做到哪了：「四锚结项收口完成；PRE-T2/T3/T4/T5/T6 已闭合…**待人类 [V]**；落地 WP-01..08 未开始」——**同时**落后两处：① 人类 [V] 实际已在 2026-11-13 给（`tasks.md:312`、`note.md:292`）② 落地 WP 已执行到 W6（`tasks.md §2`/`§7`）。
- `:59` 未闭合项 ①「**人类 [V] 未给**」——同上矛盾。
- `:60` 接续入口：「下一步 = 人类 [V] → WP-01 → WP-02+」——**滞后**（LAND 已到「文档同步 + LAND-GN004 + [V]」，`tasks.md:248`/`note.md:333`）。
- `:53` 表头「最新状态见 §13」——§14 更新后未改指向。
- **七字段未同步**：结论 = **首屏七字段仍为 2026-11-13 14:20 快照**，与 LAND_VERIFY_UPDATE §2.3-4（`:78`）一致。

### 4.3 G2

- `tasks.md:39`「**PRE-G2-CLOSEOUT** … **N/A**」+ `:41-46` 理由（禁写 `current-note.md`、`rules-5 §1.4`）。
- `tasks.md:316` R-5「G2 全局同步 | N/A（本批）」，`:68`「**LAND-G2** … **未开始** | current-note 七字段同步」。
- `note.md:68`「**G2 = N/A（本批；任务 ID = `PRE-G2-CLOSEOUT`）**」；`checklist.md:131`「G-G2 | 主线程 G2 closeout（允许断面） | …本批 N/A」。
- **G2 判定：PRE 段 N/A 表述四处一致；但 LAND 段已执行到交付前，`LAND-G2` 仍「未开始」，且 note §14 未提 G2 → 全局闭合前置未落实（与「不可宣称全包闭合」自洽，但需人类 [V] 时显式登记）。**

---

## 5. C-AD-19 四锚一致（要求项 5）

| 锚 | 行号 | 判据原文（逐字摘录） |
|---|---|---|
| spec | `spec.md:487` | 「顺序两实例+锁关闭反事实（W-VERIFY-1）：开锁+reload（A close 后 B open）持久 MMR 叶数==并集（空库 40 / seed 41）、root/行真值一致；lock off+reload off（A/B 均先 open）seed=21（RED）；仅 reload 开=41（CONTROL，GREEN 承重）；开锁第二写者 busy；不承诺真实并发多写者；R4 跨片 2PC 残差」 |
| topology | `topology.md:487` | 「顺序两实例（A close 后 B open）+ 锁关闭反事实：并集 40/41；RED_OLD 21；CONTROL_RELOAD 41；第二写者 busy；不承诺真实多写者；R4 残差。」 |
| topology | `topology.md:503` | 「顺序两实例+锁关闭反事实：GREEN 承重 = RED↔CONTROL（仅 reload 开关）；不承诺真实并发多写者；证据 `impl/wp07/cad19/**`。」 |
| tasks | `tasks.md:62`（WP-07 行末） | 「C-AD-19 顺序两实例+锁关闭」 |
| tasks | `tasks.md:186`（§2.13） | 「**WP-07 C-AD-19**：顺序两实例+锁关闭；空库 **40** / seed **41**；关锁旧覆盖 **21** red；开锁 reload **40/41**；第二写者 busy；不承诺真实多写者。」 |
| tasks | `tasks.md:191`（§2.14） | 「**WP-07 C-AD-19**：RED **21** / GREEN **40**（seed **41**）/ busy；…注册文本；不承诺真实多写者；R4 残差；待 GN-004 R3/人类。」 |
| checklist | `checklist.md:49` | 见 §1 第 19 行原文（含 `mmr_state.leaf_count`、`IDX-E-BUSY`/`CUI-E-206`、`impl/wp07/cad19/**`、状态「PASS（判据；GN-004 R4 CAUTION-PASS；待人类 [V]）」） |

**一致性结论：语义一致，无实质冲突。** 数值（空库 40 / seed 41 / RED 21 / CONTROL 41 / busy）四锚全部对齐；「不承诺真实并发多写者」「R4 跨片 2PC 残差」四锚均载。差异仅**表达粒度**：
- topology `:487` 用「并集 40/41」「RED_OLD 21」，未写「空库/seed」字样（语义等价，不构成矛盾）；
- tasks `:62` 只有判据名、无数值（数值在 `:186`/`:191`，可回链）；
- checklist `:49` 比 spec 多两处实现级限定（`mmr_state.leaf_count` 字段名、`IDX-E-BUSY`/`CUI-E-206`），属**加细**而非改判；
- 证据列仍为**缩写**（`WP-07/08` + 「`impl/wp07/cad19/**`」），相对 `LAND_VERIFY_REPORT.md:105` 的 O-R4-1 观察项仍未改（可机读路径未给全）。
- 唯一「口径外挂」：spec 写「持久 **MMR 叶数**==并集」，checklist 写「持久 **`mmr_state.leaf_count`**==并集」——同一对象，字段名更具体，不矛盾。

---

## 6. C-AD-14：四锚口径是否统一为「产品 I/O PASS；CPU-spin 残差」

| 位置 | 原文 | 口径 |
|---|---|---|
| `spec.md:482` | 「C-AD-14 | 对账让路四项同时成立（preempt p95≤50ms、注入 ratio≤2.0、slice≤20s、RSS<1GB） | WP-08 | 探针四指标 | PASS/FAIL/UNDECIDABLE」 | **无状态**（仅判据 + 允许判定）；`:489`「本四锚本身不产生任何 PASS」 |
| `topology.md:502` | 「C-AD-14」（列于 WP-08 验收判据清单，四项文字） | **无状态**（设计/执行卡面） |
| `tasks.md:63` | 「**C-AD-14 product I/O PASS**；…（preempt 0.62–0.69/slice 24–27ms/RSS 82–102；ratio I/O 0.93–1.07）」 | **新口径**（product I/O PASS） |
| `tasks.md:217`（§2.19） | 「**C-AD-14 during = 产品 I/O**（confirmed；CPU-spin 2.06–2.64 残差）」 | **新口径** |
| `tasks.md:160`（§2.9） | 「ratio **I/O 0.93–1.07**（≤2.0），**CPU-spin 2.06–2.64**（>2.0）；**during 定义待裁**」 | **旧口径**（待裁） |
| `tasks.md:168`（§2.10 GN-004 R2） | 「**C-AD-14 during 未冻结**」 | **旧口径** |
| `checklist.md:45` | 「PASS（product I/O；…CPU-spin 2.06–2.64 残差）」；`:262` 同 | **已统一为新口径** |
| `note.md:321` | 「C-AD-14 = **`UNDECIDABLE(proxy_scope)`**」 | **旧口径** |
| `note.md:322` | 「产品无 reconcile/preempt 接线 ⇒ **`UNDECIDABLE(product_wiring)`**」 | **旧口径** |
| `note.md:333` | 「**C-AD-14 during = 产品 I/O**」 | **新口径** |
| `note.md:341` | 「ratio I/O 0.93–1.07、CPU-spin 2.06–2.64；**during 待裁**」 | **旧口径** |
| `note.md:347` | 「C-AD-14 产品 I/O **暂记 provisional**」 | **半新半旧**（provisional） |
| `note.md:353-358`（§14） | 未提 C-AD-14 | **缺** |

**判定：未统一。**
- spec / topology：**中性**（不载状态），不构成矛盾，但也**没有**承载人类 2026-11-15 的裁决口径；
- checklist：**统一为新口径**（`:45`、`:262`），但 `:45` 复算方式仍写「**四项同时成立才可声明**」，与「CPU-spin >2.0 仍判 PASS」字面冲突（需靠人类裁决补一条豁免说明，现文未加）；
- tasks：**新（`:63`/`:217`）与旧（`:160`/`:168`）并存**，无「旧态引文」标记；
- note：**四行旧口径（`:321`/`:322`/`:341`/`:347`）+ 一行新口径（`:333`）并存，§14 完全不提** —— 是四锚中漂移最重处。

**仍写旧口径的行（清单）**：`tasks.md:160`、`tasks.md:168`、`note.md:321`、`note.md:322`、`note.md:341`、`note.md:347`（provisional）。**仍写接线前数值/旧标签**：`note.md:321`（`UNDECIDABLE(proxy_scope)`）、`note.md:322`（`UNDECIDABLE(product_wiring)`）；`checklist.md:45` 已改，**不再是**旧标签（相对 `LAND_VERIFY_REPORT.md:109` 的说法已过期）。

---

## 7. 文档漂移清单（四锚/note ↔ 组包/证据）

### A. 四锚/note **滞后于**组包/证据（组包已同步、四锚未同步）

- **A1 人类 [V] 状态相反（最重）**：`tasks.md:312`「R-1 | 人类 [V] | **已给（2026-11-13）** | 正式启动落地 + 四决策 1B/2A/3A/4A」、`note.md:292`「**人类 [V]**：正式启动 Homura's Gun 落地」 vs `spec.md:3`「待人类裁决；不启动 Homura's Gun 落地」、`spec.md:236`「**人类 [V] 未给、WP-01 契约门未开**」、`spec.md:575`「WP-02..08 一律「未开始」」、`checklist.md:124`「人类 [V]/WP-01 契约门未开」、`checklist.md:186`「人类 [V] / WP-01 契约门未开」、`checklist.md:197`「[ ] 人类判定…（**未开**）」。
- **A2 落地段状态相反**：`topology.md:5`「全部 WP 落地节点状态 = 未开始」、`:63`「落地段，全部「未开始」」、`:357`「未启动落地」、`:363`「落地段：全部 **未开始**；本批**不启动**」 vs `tasks.md:57-64`（WP-01 已闭合契约门 / WP-02 已闭合持久化口径 / WP-03 Stage 2 闭合 / WP-04 BLK-8 PASS / WP-05 R5 / WP-06 生产接线 / WP-07 C-AD-19 / WP-08 P0 20/0/1 / WP-09 1e4 5/5）。
- **A3 WP-09 在 spec/topology 缺席**：`tasks.md:64`/`:73`/`:288`/`:337` 与 `note.md:298` 均把 WP-09 当正式节点（并入 W3）；`spec.md`、`topology.md` **零次**出现「WP-09」（全文检索 0 命中），`checklist.md` 仅 `:243` §9.3 出现。→ 9 节点现实 vs 8 节点四锚。
- **A4 通道 B 状态相反**：`checklist.md:89`「通道 B 状态 = `BLOCKED(no_dev_live_boundary)`」、`:163`「通道 B（MDLT） | `BLOCKED(no_dev_live_boundary)`」、`tasks.md:317` R-6 同 vs `tasks.md:246`「**MDLT PASS**」、`:338`「通道 B | 最小 MDLT PASS」、`note.md:338`「**MDLT PASS（2026-11-16）**」。
- **A5 WP-06 行滞后**：`tasks.md:61`「**MDLT 未跑**；整体未闭合」 vs `tasks.md:224`「WP-06：生产接线完成…MDLT blocked」→ `:338` 最小 MDLT PASS（WP-06 专属仍缺，`LAND_VERIFY_UPDATE.md:32` 判「无 WP-06 专属 MDLT / 1e6」）——表述未区分「专属 vs 全局最小」。
- **A6 WP-07 行滞后**：`tasks.md:62`「A-C02 fixed…**P0 重跑待**」 vs `tasks.md:241`「P0 21：20 PASS / 0 FAIL / 1 UNDECIDABLE（A-B07）」、`:257`「BLK-8 PASS」。
- **A7 台账未回填**：`tasks.md:278` 标题「落地段（未启动）」、`:283-285` GL lead「待回填/未开始」、`:289-290` LAND-VERIFY/LAND-GN004「待回填/未开始」 vs 实际已产出 `land/verify/**`（`LAND_VERIFY_REPORT.md:1`、`LAND_VERIFY_UPDATE.md:1`）。
- **A8 组包已同步、四锚未同步（对 `LAND_VERIFY_UPDATE §2.3-5/6/7` 的更正）**：亲自只读核对显示三处组包**已完成口径更正并保留旧表述引文**——
  - `landing/GL_A/WP02/CLOSEOUT.md:2-3`：「**现行口径（2026-11-16 同步）**：**持久化口径闭合**…不宣称「端到端闭合 / WP-02 整体闭合」」+「**旧表述引文（保留为历史）**：…」；
  - `landing/GL_B/WP04/ledger.json:153-155`（`sha256` 现 `58ED069B…`、`sha256_prior A8F3ADD3…` + prior 说明）、`:194`（`R-WP04-V6 … "status": "closed_candidate_channel_A"`，旧「needs main-thread token」为历史）、`:232`（`write_surface_note` 解释旧矛盾）；
  - `landing/GL_C/WP08/ledger.json:132`（`c_ad_14: PASS(product_io)` + `prior: BLOCKED(pending_WP06) (history)`）、`:134`（`fs_retirement: done` + prior）、`:186-192`（`did_not_write` 已剔除 runtime/tree/nodes/fs 并加 `did_not_write_note` 说明）。
  → 故 `note.md:358`「BLK-6 group package 已同步」**成立**；`LAND_VERIFY_REPORT.md:49`/`:118-121` 与 `LAND_VERIFY_UPDATE.md:79-81` 的相关条目**自身已过期**（把「保留的旧表述引文」读成「未回填」）。**真正的 BLK-6 现存面 = 四锚侧**（A1–A7），不是组包侧。

### B. 四锚**内部**互相矛盾

- **B1 人类 [V]**：见 A1（spec/checklist 未给 vs tasks/note 已给）。
- **B2 落地段**：见 A2（topology 未开始 vs tasks 已闭合多节点）。
- **B3 通道 B**：见 A4（checklist §3/§7/tasks §5R-6 vs tasks §2.24/§7/note §13-14）。
- **B4 宽度口径**：`topology.md:371`「落地段 L1 宽度 3、L2 实际 2」 vs 同文 `:202-203`「WIDTH_PER_WAVE = 1,2,1,2,1,1 / WIDTH_MAX = 2」、`:232-237`（W1..W6 表）；同文 `:543` 自认「§8.1 第 2/4 项 **未同步（超写面）** 仍写「L1 宽度 3」」。
- **B5 WP-03 验收判据**：`topology.md:71`「1e6 query ≤100µs、segment k100 ≤5ms、**Δ100 ≤5ms**、RSS<200MB」 vs `tasks.md:58`「**Stage 2: Δ≤8.0ms 让步**」+ `checklist.md:218`「Stage 1 ≤5 / Stage 2 ≤8.0 … Stage 1 FAIL（历史）；Stage 2 PASS」→ topology 未更新。
- **B6 G-PRE 门与事实**：`checklist.md:124`「技术+治理门已过；人类 [V]/WP-01 契约门未开」 vs `checklist.md:125` G-CONTRACT 描述「启动前补齐 F-7/F-8」已被 `topology.md:76`「已于 2026-11-13 补齐」满足、且 `tasks.md:313` R-2「WP-01 契约门 **已闭合**」。
- **B7 public/ 契约状态**：`tasks.md:315` R-4「`public/schema` 契约 | **未开始** | WP-01；本批禁写」 vs `tasks.md:313` R-2「五类落位 `public/schema/anchor/`」+ `LAND_VERIFY_UPDATE.md:109`（12 文件存在）→ tasks 同文件内 R-2 与 R-4 互斥。
- **B8 C-AD-14**：见 §6（tasks `:160`/`:168` vs `:63`/`:217`；note `:321`/`:322`/`:341`/`:347` vs `:333`）。
- **B9 C-AD-15 判据被限缩**：`spec.md:483`「多写者零静默丢写：`accepted==applied+explicitly_rejected`（幂等重复单列）」 vs `checklist.md:46`「多写者零静默丢写（**单写者/CAS 调用方；非无条件**）」→ 限缩只落在 checklist，未回写 spec/topology（topology `:486` 也无该限定）。
- **B10 C-AD-18 状态与证据形不符**：`checklist.md:50` §1「**未测（G-7 未验证）**」、`:486`…（spec 要求「注入 case（G-7）+ `root_pointer.stale` 观测 + 消融」）vs `checklist.md:266` §11「PASS（非 ready）」——`root_pointer.stale` 仍 null（`landing/GL_C/WP08/ledger.json:118`「status().root_pointer.stale field is null」），三件证据缺一 → §11 的 PASS 越过了 spec 自身证据形。
- **B11 三段交接状态自相矛盾**：`note.md:33`「spec/topology/tasks/checklist/note 五件 | **未闭合** | …待人类 [V]」 vs `tasks.md:312`「[V] 已给」；`note.md:40`「落地 WP-01..08 | **未开始**」 vs `tasks.md §7`。
- **B12 日期头**：`checklist.md:3`「日期：2026-11-13」但文内含 §9（2026-11-15，`:206`）/ §11（2026-11-16，`:254`）；`tasks.md:3` 同（含 `:250`「2026-11-16」）；`topology.md:3` 同；`note.md:3` 同（含 `:353` §14 2026-11-16）。

### C. 数字 / 证据漂移（四锚 ↔ 证据）

- **C1 WP-03 cold working set**：`tasks.md:58`「cold 49.72」、`:120`「cold **49–56**」、`checklist.md:217`「**49.72**」 vs `impl/wp03/artifacts/gate_stage2_quiet2_runs.json:39`「"cold": 48.801」（同文件另两跑 `:97` 48.77、`:155` 49.43）；`LAND_VERIFY_REPORT.md:28/76` 亦写 **48.801**。→ 四锚/摘要用 49.72，最终 artifact 是 48.801，**非同源**。
- **C2 C-AD-14 CPU-spin 上界**：`tasks.md:63/160`、`checklist.md:45/262`、`note.md:341` 均写「2.06–**2.64**」 vs `LAND_VERIFY_REPORT.md:33` 写「CPU-spin **2.06–3.84**」；`LAND_VERIFY_UPDATE.md:34` 又写 2.64。→ 证据文档间 3.84 vs 2.64 未对齐（四锚用 2.64）。
- **C3 WP-02 Δ100 字面**：`tasks.md:57`「端到端 322–532ms」 vs `LAND_VERIFY_REPORT.md:74`「F **531.6346ms**」、`LAND_VERIFY_UPDATE.md:28`「F median **322.5397ms**」；`landing/GL_A/WP02/CLOSEOUT.md` 表内「Δ100 字面（F）| **387.0ms**（5 轮中位；322.5ms 复核）/ **531.6ms**（带 before）」。→ 三个数值并存，四锚用区间规避。
- **C4 WP-03 Stage 2 中位**：`note.md:313`「median **5.832**」 vs `:315`「median **5.831**」 vs `checklist.md:218/236`「5.831」；`LAND_VERIFY_REPORT.md:77`「5.831 为权威（5.832 仅早期舍入）」。→ 四锚内 5.832/5.831 并存未加注。
- **C5 WP-09 rerun**：`checklist.md:247`「rerun **47.5483**（**1/6 >50**，max 51.8917）」 vs `tasks.md:288`「rerun 47.5483」（无 1/6）vs `tasks.md:337`/`note.md:357`「0.40ms/1e5」（无 1/6）→ 残差记漏。
- **C6 C-AD-1 证据形**：checklist 判据要求「5 份 F701 回归」(`:32`)、spec `:469` 同；LAND 证据给 recall 42/42、1e4/1e5 10000/100000（`LAND_VERIFY_UPDATE.md:30`）→ **5 份 F701 前后对照未见**。
- **C7 C-AD-6 证据形**：判据要求「5000 叶 ms 级 + 旧 Merkle 对照」(`checklist.md:37`)、spec `:474` 同；`topology.md:431` 列 WP-03 证据 `mmr_5000.json`，但 LAND 两份核验报告与 tasks/note **均无 `mmr_5000` 结果** → 状态 PASS 无对应证据指针。
- **C8 WP-08「MDLT PASS」归属**：`tasks.md:63` 把「MDLT PASS」写进 WP-08 状态单元格；`tasks.md:338` 把「最小 MDLT PASS」写在全局「通道 B」行；`LAND_VERIFY_UPDATE.md:34` 又把 MDLT 记在全局 → WP-08 专属/全局未分层（同 A5 类）。
- **C9 G-7 表述**：`checklist.md:266`「C-AD-18 | PASS（非 ready） | `stale=null` 残差」 vs `tasks.md:336`/`note.md:357` 把「G-7」直接列 WP-08 残余；`spec.md:523` 残留表 G-7 仍写「**未注入验证**」——三处对「G-7 是否已有注入证据」说法不一。
- **C10 日期**：见 B12。

### D. 证据文档（LAND_VERIFY_*）自身相对现行组包的滞后

- `LAND_VERIFY_REPORT.md:49/118-121`、`LAND_VERIFY_UPDATE.md:79-81` 关于 WP-02 CLOSEOUT、WP-04 ledger、WP-08 ledger 的漂移指控，**已被组包 2026-11-16 同步推翻**（见 A8）。→ 引用这两份报告做签收依据时，需以组包现文为准。
- `LAND_VERIFY_REPORT.md:109` 称 checklist:45 仍 `UNDECIDABLE(product_wiring)`——**已过期**（现文为 PASS(product I/O)）。

---

## 8. 三段交接 / 三值 / 未闭合项

- **三段交接结构**：**形式完整、内容滞后**。`note.md §1.1`（工程过程，`:13-27`）、`§1.2`（交接状态，`:31-41`）、`§1.3`（最终结果，`:45-47`）三段齐备；但 §1.2/§1.3 停在 2026-11-13，未纳入 W2–W6/LAND（见 B11）。spec/topology/tasks/checklist 无独立三段，仅 note 承载——符合 `rules-5 §二`。
- **三值标注**：
  - 合规面：`tasks.md:6` 声明三值 + `:13-19` 图例；WP-05/06/07/09 用「未闭合」；WP-01/02/03 用「已闭合（…口径）」；LAND-HUMAN/G2 用「未开始」；C-AD 用「未测/BLOCKED/UNDECIDABLE」。
  - 越界面：① `tasks.md:57-64` 混用非三值标签（「BLK-8 PASS」「R5 CAUTION-PASS」「生产接线完成」「Stage 2 闭合」）；② `checklist.md:258-267` §11 用 **PASS/PARTIAL** 而非三值（与本支线自身 `tasks.md:6` 纪律不一致）；③ `checklist.md:45/49` 把「判据 PASS」与「任务未闭合（待 [V]）」压在一格，易被读成闭合。
- **未闭合项显式性**：
  - tasks 充分：`§5` R-1..R-11（`:310-322`，含 G-7/F-2/G-1/G-4/G-5/U-1/G-3 余量）、`§7` 残余列、`§2.x` 各 W 残差。
  - checklist 部分：§6 停手条件、§7 不得写成 PASS 清单（`:158-169`）在位；但 §11 无「未闭合/待人类」列。
  - note **不足**：§14 残余列漏 **C-AD-13 PARTIAL（三条直写路径）**、**C-AD-14 CPU-spin**、**WP-04 GAP-D1/D2 + U1 stub**、**WP-05 待 [V]**、**WP-06 无专属 MDLT/1e6**、**WP-09 1/6 >50**、**通道 B 全 UI 组未跑**；且 `§14` 未提 `人类 [V]` 议程（只在 `:333` 的历史 bullet 里）。
  - spec：`§13.6` 残留表（`:516-525`）仍只覆盖 PRE 残留（G-1/G-4/G-5/G-7/U-1/G-3 余量），**未含 W2–W6 任何残差**（因 spec 冻在 11-13）。

---

## 9. 读面 / 未读到 / 未独立验证

### 9.1 已读（逐份，全文）

| 对象 | 行数/说明 |
|---|---|
| `.trae/specs/f37-anchor-discovery/spec.md` | 1–601（读两段：1–551 + 552–601） |
| `.trae/specs/f37-anchor-discovery/topology.md` | 1–547（单次全文） |
| `.trae/specs/f37-anchor-discovery/tasks.md` | 1–339（单次全文） |
| `.trae/specs/f37-anchor-discovery/checklist.md` | 1–267（单次全文） |
| `.trae/specs/f37-anchor-discovery/note.md` | 1–358（单次全文） |
| `land/verify/LAND_VERIFY_REPORT.md` | 1–171 |
| `land/verify/LAND_VERIFY_UPDATE.md` | 1–167 |

定点只读抽查（非全文）：`landing/GL_A/WP02/CLOSEOUT.md`（前 40 行）、`landing/GL_B/WP04/ledger.json`（关键字段）、`landing/GL_C/WP08/ledger.json`（`:118`/`:132-134`/`:160-198`）、`impl/wp03/artifacts/gate_stage2_quiet2_runs.json`（cold 三跑）、`f37-homura-s-gun/checklist.md:318-324`（H-14f 归属核对）、`land/verify/LAND_VERIFY_{SUMMARY,UPDATE}.json`（verdict 段）。

### 9.2 未读（有意识跳过，附理由）

- `gap-plan.md` / `lifecycle-plan.md` / `decision.md` / `experiments.md` / `exp3-*` / `wp01-decision-forks.md`：属 spec §10–§12 的上游基线，不是四锚原文；本轮判据只需核对四锚是否自洽与其对基线的引用是否一致（引用行号已在 spec 中标）。
- `gn004/WP05..WP09/*REVIEW.md`（15 份）：属各 WP 治理审查原始件，非四锚；四锚对它们的引用（CAUTION-PASS）已在 §7 逐条对账。
- `gn004/LAND/extract/A_WP02_WP05.md`、`B_WP03_WP04.md`、`C_WP06_WP07.md`：兄弟叶的提取件，与本叶交付面重叠但非必读；未采信其结论。
- `landing/GL_*/**` 全量组包：只读抽查三处关键漂移断言（A8）。

### 9.3 未独立验证（引用而非复算）

- 所有 PASS/数字（WP-02 13.15s、WP-03 Stage 2 5.831、WP-04 recall 1.0、WP-05 40/40、WP-06 1e5 1.73s、WP-07 21/40/41、WP-08 P0 20/0/1、WP-09 47.5483、MDLT session `ses_e1c4c84a7ffeqpslt3t3LpdYFO`）——**未复跑、未开证据文件比对原始日志**，仅核对「四锚文字 / 核验报告文字 / 少量 artifact 字段」三方是否一致。
- 所有 `task_id`（`ses_…`）——无法验证真实性，仅核对逐字一致性与落点存在性。
- 产品指纹（`15C12BD5…` / `58ED069B…` / `A8F3ADD3…` / `C056AE61…`）——未重算哈希，仅读 ledger 与核验报告。
- 器械自检（本叶）：每条引文均来自本次 `read` 输出，行号可复算；**引文与原文一致性**可用 `read <file> offset=<line>` 单点复核；**未做**原文外的观测动作，故不存在器械假红/假绿问题；本文件**不产生任何 PASS**。

### 9.4 本叶判定（不越级）

- **四锚可用性**：可作为「落地包审查」的**设计/判据基线**（spec §13 判据面完整、C-AD-19 四锚一致、note 三段形式齐备）。
- **四锚现行性**：**不可**作为「落地现状」的真相源——A1/A2/A3/A4/A7 属状态级相反，B4/B5/B7 属判据级滞后，§11 vs §1 属证据面双轨。
- **闭合**：**不成立**（本叶不宣称；且 `LAND-VERIFY` 自身结论为「不可宣称全包闭合」，`LAND_VERIFY_UPDATE.md:14`）。
- **交上级处置建议（非裁决）**：① 先做**纯文档同步**（不改判据/数字）：A1（[V] 口径统一为「已给 2026-11-13，仍不得写整体闭合」）、A2/A3（topology 落地段与 WP-09 入拓扑或显式声明「超 F-7 范围」）、A4/A5/A6（通道 B 与 WP-06/07 行）、A7（§3.2 台账 + LAND 行）、B12（日期）、C5（1/6 >50）；② C-AD-14 需补一句「四项同时成立」与人类 I/O 裁决的关系，否则 §1 复算方式与 PASS 字面冲突；③ C-AD-18 要么补 `root_pointer.stale` + 消融，要么把 §11 降为 PARTIAL；④ C-AD-13/16/17 的 PARTIAL 必须进 note §14 与 tasks §7。
