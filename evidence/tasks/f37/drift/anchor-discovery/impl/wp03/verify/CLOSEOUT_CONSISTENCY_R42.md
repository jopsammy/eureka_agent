# Gate R4.2 / Stage 2 收口一致性独立复核（只读 + 复算）

- 角色：GL-B/WP-03 独立核验叶（不采信 GL-B 自述）。
- 日期：2026-11-15；**未跑任何新 1e6 / 重活**，只读 artifacts + 复算。
- 范围：Gate R4.2 权威值 → 8 跑复算 → Gate 输入复算 → OPEN/COMPACT/LOAD → 收口文档/组契约/ledger 一致性。
- 结论（先行）：**数值 / 门输入 / Stage 1-2 判定 / 禁止语 —— 全部一致；文档一致性 —— FAIL（4 项残留，见 §5）。**

---

## 1. 8 跑复算（`gate_stage2_quiet2_runs.json`）

| # | build_s | CPU pre→post | run median | run min |
|---:|---:|---|---:|---:|
| 1 | 52.81 | 17.3 → **24.7** | 5.748 | 5.02 |
| 2 | 59.91 | 16.8 → 16.4 | 7.312 | 4.46 |
| 3 | 53.56 | 19.0 → 12.0 | 5.368 | 4.39 |
| 4 | 55.60 | 15.8 → 9.2 | 5.426 | 4.10 |
| 5 | 63.76 | 13.9 → 15.7 | 6.701 | 5.69 |
| 6 | 54.71 | 12.5 → 11.1 | 5.253 | 4.10 |
| 7 | 60.18 | 16.0 → 12.5 | 5.914 | 4.72 |
| 8 | 68.78 | 15.8 → 18.5 | 7.062 | 4.98 |

独立复算：

| 聚合 | 复算值 | 权威值 | 一致 |
|---|---:|---:|---|
| median-of-medians（8 跑） | **5.831** | 5.831 | ✅ |
| run-median max | **7.312** | 7.312 | ✅ |
| 单样本 max | **8.33** | 8.33 | ✅ |
| 7 跑（excl r1，严格 M15） median | **5.914** | 5.914 | ✅ |
| 全样本 min | 4.10 | 4.10 | ✅ |

- **Stage 2（≤8.0）**：`median 5.831 ≤8` **且** `run-max 7.312 ≤8` ⇒ **两种协议聚合均过**。单样本 8.33 >8，但按 `delta` 协议为尾刺、不作门（D-T1；该值不是可复算 p90）。
- **Stage 1（≤5）**：5.831 >5 ⇒ **历史 FAIL**（8/8 run median >5；最小单样本 4.10 <5 但非聚合）。
- 备注：r1 `cpu_post=24.7%` 不满足字面 `<20%` ⇒ 严格集 7 跑；两集判定不变（OPEN-15）。

> **p90 字段不可复算（artifact 级）**：用存档样本按 nearest-rank 复算，r1 6.31 vs 报 6.804、r6 5.71 vs 6.42，与 max 也不总一致。**不用于判门**；不影响 median。

## 2. Gate 输入复算（逐文件 / 逐跑，不采信摘要）

从 `impl/wp03/artifacts/perf_1e6.json` 的 `metrics.gate.G9.files`（27 文件）独立求和：

| 项 | 复算 | artifact 摘要 | 一致 |
|---|---:|---:|---|
| D1（8 片 db+wal+shm） | **207.211 MB**（217,276,416 B） | 207.211 | ✅ |
| D2（27 文件全部） | **289.98 MB**（304,066,560 B） | 289.98 | ✅ |
| router family（db+wal+shm） | **82.77 MB** | —（D2−D1=82.77） | ✅ |
| per-shard max（shard_3） | **25.992 MB** | 25.992 | ✅ |
| G-9 | **27 文件全 present、Σ==walk_sum、diff 0.0%、absent=[]**（同跑 D2 配对） | 同 | ✅ |

8 跑横截面（确定性构建，8 跑一致）：raw hot **206.60–207.54**（门输入取 max **207.54**）、cold **48.77–49.72**（max **49.72**）、query **25.65–33.0µs**（max **33.0**）、segment **0.375–0.635ms**（max **0.635≈0.64**）。

**2% 余量规则（G-1..G-4，quiet 输入）**：D1 **3.76%**、D2 **3.46%**、per-shard **3.88%**、raw **13.23%**、cold **302.25%** ⇒ **全 ≥2% PASS**。
**cross-check（Leaf-3 载入跑，非 M17 门输入）**：D1 208.02 / D2 **294.30（余量 1.94% <2%，OPEN-13）** / per-shard 26.09 / raw 214.46 / cold 56.25 / G-9 0.0%。

## 3. OPEN / COMPACT / LOAD 核对

| 项 | 权威陈述 | 复核 | 判定 |
|---|---|---|---|
| **OPEN-13** | quiet D2 289.98（+3.46%）；载入 294.30（1.94%）仅敏感性；2% 规则对 quiet 输入 | 289.98：余量 (300−289.98)/289.98=**3.46%**；294.30：**1.94%** | ✅ 一致 |
| **OPEN-15** | r1 post 24.7%；严格 7 跑 median 5.914、run-max 7.312 仍过 | 复算 5.914 / 7.312 | ✅ 一致 |
| **OPEN-16** | D2 −2.94MB（vs 292.92）未归因 | 292.92−289.98=**2.94** | ✅ 一致 |
| **COMPACT** | 墓碑 2,510；D1/D2 余量 7.79/10.02MB | 215−207.211=**7.789**；300−289.98=**10.02**；墓碑 2,510（§12 artifact） | ✅ 一致 |
| **LOAD** | 争用窗 8.300/8.864 >8.0 | `contention_batch_soft_on`：7.334/**8.300**/**8.864**（median 8.300；soft-off 11.948；delete-only 4.874/7.108/7.104 vs 15.479） | ✅ 一致；包线限定正确 |

## 4. 收口文档 / 契约 / ledger 一致性

### 4.1 通过项

| 检查 | 结果 |
|---|---|
| 禁止语「Δ5ms 达标」 | **未出现**；全部为「不得写 / 历史 FAIL」上下文（RESULTS:400、CLOSEOUT:15/153/160） |
| 禁止语「RSS<200 达标 / storage 200MB 达标 / 已达成」 | **未出现** |
| **Stage 1 5ms = 历史 FAIL 明确** | RESULTS §12.2、CLOSEOUT §0/§2.5/§3、ledger.stage.stage1、CONTRACT §1 line 22、addendum §1.1/§1.3 —— 全部明写 |
| **artifact `BLOCKED(load_window)` 不得读成 PASS** | RESULTS §12.3 明写"旧门判定、不得读成 artifact PASS"；CLOSEOUT §0/§2.5 同；addendum §1.3/§6 同；`gate_proposal.quiet2_8run_soft_on.why_verdict_differs` 同 |
| **quiet 门 R4.2** | CONTRACT §4 line 190 含 `CPU pre/post <20% ∧ build ≤70s ∧ 磁盘≥500MB/s ∧ 无其他重活` + 旧 `build<35s` 历史 + **M17**；RESULTS §12.4、ledger.protocol、addendum §1.2、proposal.quiet_gate 一致 |
| **ledger** | `status=closed_stage2`、stage1 `FAIL (historical)`、stage2 `PASS`（5.831/7.312/8.33 单列）、20 条 residuals、gate_inputs_quiet8、wp07_gate.allowed_to_start=true |
| **RESULTS §12** | 门输入表、Stage2 判定、运行包线、残差（COMPACT/LOAD/OPEN-13/15/16/通道B/历史门）、artifact 说明、R4.2 quiet 门——齐 |
| **CLOSEOUT §0/§2.5/§3/§4/§5/§6** | 闭合三值、Stage2 表、残差齐全、WP-07 可进入（带包线/残差）、task_id 台账、写面自证 |
| **GN-004 round 7** | `PASS`（S4 N1–N9 all closed；非阻断编辑标签已补） |

### 4.2 差异清单（文档残留）

| # | 位置 | 问题 | 严重度 |
|---|---|---|---|
| **F1** | `landing/GL_B/WP03/stage2_evidence.md` §4 + §7.4（文件末） | 该文件（被 addendum §1.3 引用为 `stage2_evidence`）仍以 **「Stage 2 borderline / Stage 3」**（§4）与 **「`BLOCKED(load_window)` — Stage 2 不判定；WP-03 不闭合」**（§7.4）收尾，**没有 R4.2 覆盖注记**；与 CLOSEOUT「已闭合（Stage 2）」直接矛盾 | **实质** |
| **F2** | `GL_B_WP03_GROUP_CONTRACT.md` §7（line 256–261） | 表头仍写「**残差登记（本波次不闭合；不得写成已闭合）**」；`R-WP03-Δ（结果回填）`「**红**」、`R-WP03-RSS（结果回填）`「**红**」；与 `ledger.status=closed_stage2` / CLOSEOUT §0/§3 矛盾 | **实质** |
| **F3** | `GL_B_WP03_GROUP_CONTRACT.md` §2.2 line 60、§2.3.7 line 118、§4 line 190 | 仍以**现行门口吻**写 `RSS 必须 <200MB` / `1e6 case 必须守 RSS<200MB` / `RSS … 门 <200MB`，**未加历史/被取代注记**；addendum `supersedes.occurrences` 明确要求 line 22/60/190 加注（仅 line 22 完成） | **实质**（按 addendum 自身要求） |
| **F4** | `ledger.json` `independent_verification.recomputed_8run_median=5.832`；`stage2_evidence.md` §7.2 同 | 权威值 **5.831**（由 8 个 run-median 复算）；5.832 为 0.001 舍入/精度差 | 轻微 |
| **F5** | 本轮任务/摘要措辞「8 跑 CPU-quiet」 | 严格 M15 为 **7/8**（r1 post 24.7%）；两集判定不变（OPEN-15 已登记）。建议措辞为「8 跑接受集（7 严格 quiet）」 | 轻微（表述） |

## 5. 四值：收口一致性

**FAIL（文档一致性）**
- **数值 / Gate 输入 / Stage 1-2 判定 / 禁止语 / quiet 门 R4.2 / ledger 状态 —— 全部一致**（§4.1）。
- **4 项文档残留**（F1–F3 实质、F4 轻微）需修；F1 与 F2 会与「已闭合（Stage 2）」直接冲突，是本项判 FAIL 的主因。
- 修复建议（最小改动，不涉及数值/门）：
  1. `stage2_evidence.md` 末尾加 R4.2 覆盖注记（Stage 2 = PASS，依据 quiet2 8 跑；§4/§7.4 标注为 R4.2 前历史）；
  2. `CONTRACT §7` 表头改为「残差（W3 历史；Stage 2 闭合见 CLOSEOUT §2.5）」，两行红改为「Stage 1 历史 FAIL / RSS 由 Gate 新口径全 PASS」并指向 §2.5；
  3. `CONTRACT` line 60/118/190 的 `RSS<200MB` 加〔改写留旧引文〕历史注记（raw≤235 / cold≤200 取代）；
  4. ledger/§7.2 的 5.832 → 5.831。
- 修完 F1–F3 后本项可转 PASS（F4/F5 不影响）。

## 6. 写面自证

**新增（仅 `impl/wp03/verify/**`）**：`CLOSEOUT_CONSISTENCY_R42.md`（本文件）、`VERIFY_WP03.md §14`（指针）。
**零写**：产品、探针、`public/**`、`.anchors/**`、`.eureka/**`、CUI、桥、`.trae/**`（含 tasks/checklist/spec/topology）、`landing/GL_B/WP03/**`、根 `AGENTS.md`、`current-note.md`。**未跑新 1e6/1e7/dev/live；未改门。**

---

## 7. 复检（F1–F5 最小修复后；只读 + 复算，不跑重活）

> 复检日期：2026-11-15。**未改任何 `landing/**` 文件、未改产品、未跑 1e6/1e7/dev-live。** 本节只核对 GL-B 的最小修复是否闭合上一轮 F1–F5。

| # | 项 | 复检位置 | 结果 |
|---|---|---|---|
| **F1** | `stage2_evidence.md` 顶部 R4.2 覆盖注记 | 文件第 3–4 行 | **闭合** |
| **F2** | 组契约 §7 表头 + 两红行 | `GL_B_WP03_GROUP_CONTRACT.md` §7（256–263） | **闭合** |
| **F3** | 组契约 line 60/118/190 的 `RSS<200MB` 加注 | 同上 | **闭合** |
| **F4** | ledger/文内 `5.832 → 5.831`（保留早期舍入注） | ledger / RESULTS / CLOSEOUT / stage2_evidence | **闭合（权威层）**；1 观察 |
| **F5** | quiet 8 跑标「严格 7/8，r1 post 24.7% → OPEN-15」 | RESULTS §12.1 / CLOSEOUT §2.5 | **闭合**；1 措辞观察 |

### 7.1 F1 复核（stage2_evidence）
- 顶部存在 **`⚠️ R4.2 覆盖注记`**，逐字含：**Stage 2（Δ≤8.0ms）= PASS**（median **5.831** / run-max **7.312**；D1 207.211 / D2 289.98 / per-shard 25.992 / raw 207.54 / cold 49.72 / G-9 PASS）；**Stage 1 Δ5ms = 历史 FAIL**；**「旧 artifact `BLOCKED` 不得读成 PASS」**；并明确「本文件 **§1–§7** 的『borderline / Stage 3 / BLOCKED(load_window) / 不判定 / 不闭合』是 R4.2 之前的旧门记录，保留为历史」。
- §4（Stage 3 呈裁）与 §7.4（`BLOCKED(load_window)` / WP-03 不闭合）**仍在原文**，但已被顶部注记**按节号显式**标为 R4.2 前历史，不再与「已闭合（Stage 2）」矛盾。

### 7.2 F2 复核（组契约 §7）
- 表头：**「残差登记（W3 历史；闭合见 `GL_B_WP03_CLOSEOUT.md §2.5`）」**；其下附〔改写留旧引文〕原表头「本波次不闭合；不得写成已闭合」。
- `R-WP03-Δ（历史，Stage 1）`：Stage 1 **5.831 >5 = 历史 FAIL**；Stage 2 **5.831 / run-max 7.312 ≤8.0（PASS）**。
- `R-WP03-RSS（历史，旧口径）`：**由 Gate 新口径取代** —— D1 207.211 / D2 289.98 / per-shard 25.992 / raw 207.54 / cold 49.72 **全 PASS**。

### 7.3 F3 复核（组契约 RSS<200 注记）
| 行 | 是否含〔改写留旧引文〕 | 旧文 | 取代说明 |
|---|---|---|---|
| 60 | ✅ | 「RSS 必须/须守 <200MB（130–140MB）」 | R4.2 Gate 新口径 D1/D2/per-shard/raw/cold |
| 118 | ✅ | 「1e6 case 必须守 RSS<200MB（127–132MB）」 | 同上 |
| 190 | ✅ | 「RSS 门 <200MB」 | 同上 |
| 263（R-WP03-RSS 行） | 历史标签「旧口径」 | 旧「RSS<200MB」时代 203.7–215MB | Gate 新口径全 PASS |

### 7.4 F4 复核（5.832 → 5.831）
- **ledger**：`recomputed_8run_median = 5.831`；`recomputed_note = "early recompute rounded 5.832; authoritative (Gate R4.2 + Leaf-3) is 5.831"`。
- **RESULTS:372 / CLOSEOUT:133**：「median-of-medians **5.831**（早期复算舍入 5.832；权威 5.831；min 4.10 / max 8.33）」。
- **观察（1 项）**：`stage2_evidence.md` §7.2（第 92 行）与 §7.4（第 110/112 行）历史段仍写 **5.832**，无「早期舍入」括注；该文件顶部注记已给权威 5.831，故**不与权威值冲突**，仅为历史段措辞。**不影响任何判定。**

### 7.5 F5 复核（严格 7/8）
- **RESULTS §12.1** 标题：「门输入（quiet 8 跑；**严格 7/8，r1 post 24.7% → OPEN-15**；非 quiet 仅 cross-check）」。
- **CLOSEOUT §2.5** 表头：「实测（quiet 8 跑；**严格 7/8，r1 post 24.7% → OPEN-15**）」。
- **观察（1 项）**：`stage2_evidence.md` §7.4 仍写「**8 个** CPU-quiet 跑」（§7.2 已列 post 24.7%）；顶部注记未重复「7/8」。属历史段措辞，不影响判定。

### 7.6 数值一致性（复核）
| 值 | RESULTS | CLOSEOUT | ledger | CONTRACT | 判定 |
|---|---:|---:|---:|---:|---|
| 5.831（权威） | 6 处 | 10 处 | 6 处 | 2 处 | ✅ 无 5.832 作权威（仅「早期舍入」注） |
| D1 207.211 / D2 289.98 / per-shard 25.992 | 4 / 5 / 4 | 5 / 7 / 5 | 1 / 2 / 1 | 1 / 1 / 1 | ✅ |
| raw 207.54 / cold 49.72 / G-9 PASS | 1 / 1 / 7 | 3 / 3 / 11 | 1 / 1 / 1 | 1 / 1 / 2 | ✅ |

**禁止语复核**：`达标` 仅出现在禁止/FAIL 语境（RESULTS:400「不得写『5ms 达标』」；CLOSEOUT:15/153/160 同）；**无**「Δ5ms / RSS<200 / storage 200MB 达标」声明；Stage 1 历史 FAIL 明写；artifact `BLOCKED` 不得读成 PASS 明写；quiet 门 R4.2 + M17 在组契约 §4 与 addendum/ledger 一致。

## 8. 复检结论（四值）

**PASS（收口一致性）**
- **F1 / F2 / F3 / F5 闭合**；**F4 在权威层闭合**（ledger + RESULTS + CLOSEOUT 均 5.831 + 早期注）。
- **残留（2 项轻微观察，均不影响数值/门/闭合）**：
  1. `stage2_evidence.md` §7.2/§7.4 历史段仍写 5.832（无「早期舍入」括注；顶部注记已给 5.831）；
  2. 同文件 §7.4 仍写「8 个 CPU-quiet 跑」（RESULTS/CLOSEOUT 已改「严格 7/8」）。
- 修复建议（可选，非阻断）：在 §7.2/§7.4 两处 5.832 后加「（早期舍入；权威 5.831）」，把「8 个 CPU-quiet」改为「8 跑接受集 / 7 严格 quiet」。
