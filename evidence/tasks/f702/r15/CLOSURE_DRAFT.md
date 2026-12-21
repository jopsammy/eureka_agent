# R15 · CLOSURE_DRAFT（闭合**候选**，非闭合）

> ⚠️ **本文件为候选草稿**：闭合由**主张者 + 人类裁决**，且**待独立复核（GN-004）**。本中层**不宣称 R15 闭合**。
> 视角：R15 四锚（spec 定形 / topology 结构 / tasks 执行 / checklist 证据）。证据根：`test_reports/f702/r15/round8/**`。数据：n=22 valid（本批，单隔离实例 offset64：kernel 23334 / bridge 8782(custom) / dev 5237/9397/23397，未碰共享面/他路）。

## 逐条（判据原文 → 实测值 → 三值 → 证据）

### A-1 「terminal 按 run 生效；旧 run 不封新 run；live 送达」
- **判据原文（spec §5 A-1 / checklist §三）**：`(sessionId, runId)` 键；旧 run `_terminated` 不抑制新 run；两回合复用逐帧 trace（run1 terminal → run2 `session.status(busy)` 必须到达 mirror）。
- **本批实测（送达面）**：n=22 valid 中 —— `needle_found>0` **22/22**（核 truth 落账 `session.terminal`）、live `F20 terminal frame emitted` **22/22**、`terminalCanonicalEmitted>0` **22/22**、`dom_hits>0` **22/22**；**`durable_but_no_live=[]`（无“durable 有 / live 无”案例）**。
- **三值**：**送达面 = 已证（本批）**；**整体 A-1 = 未闭合**（“两回合 run 级复用”本批未单测——本批为单停用例；run 级复活契约既有 E7 闭合在案，但本批未重跑该实验）。
- **证据**：`round8/RESULT.json`.A1（needle_found_gt0/live_frame_emit/canonical_gt0/dom_hits_gt0/durable_but_no_live）；逐案 `round8/…/cases/cNN/{case.json,truth.json,frames.jsonl}`。

### A-2 「mirror 不依赖过期即可清 busy（停解锁不来自 ageMs≥1200）」
- **判据原文（spec §5 A-2 / checklist §三）**：不得以 `branch=fallback, ageMs≥1200` 作为唯一解锁。
- **本批实测**：**branch 分布 = fresh-confirm 22/22**；**age min 21 / max 85 / n(age≥1200)=0**；**expired/fallback 案例 = 0**。
- **三值**：**PASS（本批 n=22）**——停解锁全部经 fresh-confirm（非过期）。
- **证据**：`round8/RESULT.json`.A2 / .branch_dist / .age；逐案 case.json `parsed.branch`/`parsed.age_ms`。

### A-3 「post_idle p95 ≤100ms（阈值不动）」
- **判据原文（spec §5 A-3）**：逐样本 `t_frame_emit − first_confirm_poll_end`；p95≤100ms。
- **本批实测（n=22）**：**p50 = 29.0 / p95 = 55.8 / max = 62.0 / min = 11.0 ms**（全 <100）；**starvation(=wait−50) p50 −21 / p95 +4.8**（fresh-confirm 不走难饿死的 50ms 拍）。
- **三值**：**PASS（本批 n=22 ≥21）**。（grep：`--aggregate` 的 n=22/p95 191 为 E14 遗留 state 污染，**不采信**；此处为逐案 frames 复算。）
- **证据**：`round8/RESULT.json`.post_idle/.starvation / `.A3_verdict_n21=PASS`；`round8/mine.py`（逐案复算）。

### R16 「n≥21 / 干净臂+风暴臂分报 / ≤6 例每实例 / seq·attr 分落 / HTML」
- **门槛原文（note §2.5c §4 / checklist §十六）**：n≥21、**clean 与 storm 分臂不得混算**、≤6 例/实例、`seq`/`attr` 分落盘、HTML 报告。
- **本批实测**：n=22 valid，但**单实例、单一状态（无 clean/storm 分臂）、28 attempts 于同一实例（>6/instance）、无 HTML**。
- **三值**：**R16 = 未达 / 未闭合**（本批不满足 R16 口径；A-3 的 n=22 是“单臂正式 n≥21”，不等于 R16 的“分臂 n≥21”）。
- **证据**：本报告 §B 汇总法说明 + `round8/STATUS_REPORT.md`。

### A1（instrument OFF，instrument 污染对照）
- **三值**：**PENDING**（F02R9B=0 → 无 confirm_poll → post_idle 不可算；c30 needle=2/frame 在但 confirm_poll=0）。需 event-loop-lag 探针（design §1.1）。

## 汇总三值（候选，不闭合）
| 项 | 三值 | 关键数 |
|---|---|---|
| A-1 | **送达面已证 / 整体未闭合** | durable+live 22/22，durable_but_no_live=0；两回合复用未重测 |
| A-2 | **PASS（本批）** | fresh-confirm 22/22，age≥1200=0 |
| A-3 | **PASS（本批 n=22）** | p50 29 / p95 55.8 / max 62 |
| R16 | **未达 / 未闭合** | 无分臂/无HTML/>6例每实例 |
| A1(off) | **PENDING** | post_idle 不可算 |

> **结论**：A-2/A-3 本批**具备 PASS 证据（n≥21 单臂）**；A-1 送达面消除、整体（两回合复用）待补；R16 未达；A1 PENDING。**R15 整体 = 未闭合**；本文件仅为**闭合候选**，须 GN-004 独立复核 + 主张者/人类裁决后方可定论。**不得据本文件自称 R15 闭合。**

---
## 附录（round9 追加，append-only）：R16 干净臂 = 具备证据（storm/seq-attr 仍缺）
- **clean arm 已跑**：4 实例 × ≤6 例 = **n=24 valid**（fresh kernel DB sessions=0/实例；串行；offset64 ports 复用、dev-64 userData 共享为局限）。证据 
ound9/r16/RESULT.json + REPORT.html。
- **clean arm 实测**：post_idle **p50 34.5 / p95 67.1 / max 70.0**（<100）；branch fresh-confirm 24/24；age max84 (n≥1200=0)；A-1 送达 24/24（durable_but_no_live=[]）。
- **R16 三值更新**：clean-arm 分：n≥21/HTML = 具备；**≤6 子门 = 违反**（inst1 实 16 attempted/8 valid，见 CORRECTION.md）；**storm arm = PENDING**；**seq/attr 分落盘 = 未做**；**GN-004 独立复核 = 未做** ⇒ **R16 整体 = 未闭合（clean 臂候选达标，storm/seq-attr/复核欠）**。
- A-1/A-2/A-3 本 clean 臂同向支持（见上）。**整体 R15 仍未闭合**（候选，待人类裁决 + 独立复核）。

---
## 附录2（round9 storm 追加）：双臂齐
- **clean arm**（inst1-4，fresh kernel DB sessions=0）：n=24，post_idle p50 34.5/p95 67.1/max 70；A-1 24/24；A-2 PASS（age max84）。
- **storm arm**（预置 151 kernel sessions）：n=6，p50 34.5/p95 51.0/max 52；A-1 6/6；A-2 PASS（age max59）。注：idle SSE delta 0/5s（历史会话无活动广播）→ storm 压力弱。
- **seq/attr 分落盘**：seq_non_null=**0**（全 null，与历史一致，已分写 seq/*.json）；attr_seen=**30/30**（attr/*.json）。
- **R16 三值**：clean n≥21/HTML = 具备；**≤6 子门 违反**（inst1，见 CORRECTION.md）；storm 臂已跑(n=6, preseed151)；**seq 全 null 是既存事实（非本轮可解）**；**仍缺 GN-004 独立复核**。⇒ R16 = **数据齐（clean+storm+HTML+seq/attr 分落）但待独立复核**；R15 整体仍**未闭合**（候选）。
- **局限（如实）**：ports offset64 复用（串行+fresh DB+全清，不构成污染）；dev userData 共享 457 cherry sessions（harness_hardcoded_userdata，登记为污染风险）；storm idle SSE 0；seq 全 null；无 GN-004。
