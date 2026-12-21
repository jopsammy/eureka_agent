# R17-A3 交付报告（修正版）— lease 接线 / commit mark 可测 / n≥21 仍被 R-PANEL 阻断（W13 续接）

> ## ⚠️ R17-RERUN 增补（2026-11-20，新中层独立）— 见文末「R17-RERUN」段与 `test_reports/r17_rerun/`
> **FIX 独立复核 = PASS**：R-PANEL / R-ROOT-NOOP 源码 file:line 真实生效（`EurekaAgentService.ts:9679/9708/9748`、`:7849-7886`/`:7926-7933`）；经 F40 adapter 复跑 **8 files / 129 tests PASS** + HB-1 守卫 PASS（默认 285/112/30；拒绝 301/118/31）。
> **LIVE 重跑 = `BLOCKED(dev_bringup)`**：隔离 offset-70 dev 三次均未在 240s 内就绪（cache port 23404→23403 已修；随后 `dev_not_ready NOT_READY` 0/3 口、无 electron-vite）；他路 offset-59 实例在场 + 2026-11-20 start_dev 幂等/detached + D: ≈3.17GB。
> ⇒ **`D_total` / `n≥21` / `<300ms` 全为 `UNDECIDABLE`（未获得 live 样本；非产品 PASS，非产品 FAIL）**。本 A3 报告的历史结论不变，RERUN 未覆盖之。

> 叶：**W13（交付修正，R17-A3 同一叶续接）**。拉起方 = R17-A group lead。
> 修正依据：`test_reports/r17/independent_review_a3.md`（GN-004 A3 独立观察，**输入，非通过凭据**）。
> 四锚已读原文（2026-11-20）：`.trae/specs/r17-dtotal-under-300/{spec.md §9 / topology.md §11-12 / tasks.md §9-10 / checklist.md §8} + note.md §8`。
> 纪律：G0（lelouch/Zero）→ popper-sword → popper-sword-coding；**先布探针后判定**；红归因锚三件套；四值（`PASS / FAIL / BLOCKED / UNDECIDABLE`）；探测候选不写成结论。
> 写面：`test_reports/r17/{REPORT.md,REPORT.html,GATE.json}`、`test_reports/r17/_harness/**`、`test_reports/r17/arms/ARMS.md`（A3 索引追加）；其余只读。**禁写** `.trae/specs/**`、产品、`public/**`、核、桥、`current-note.md`。
> **G2 = N/A（execution thread；主线程 closeout 写 `current-note.md`）。**

> **本版（修正版）核心变化**（回应 GN-004 A3）：① n 口径**三列分列**（`valid_full` / `valid_d_total_only` / `operationalised`），D_total-only pair=1 与 full pair=0 并列；② 新增 **HB-1 批级时间墙事故**登记（W16 驱动 1180s、实际 chunk 359.2/361.7/541.9s、未审批），W16 批次**不得作合规闭合证据**；③ R-PANEL 措辞由「唯一 primary 根因」降为「**已证缺陷 + 主要使能因素**」；④ 撤回上一版错误的 `file_line_drift_verified`（40/45/62→36/41/58 方向错误）；⑤ lease 红先证标注 `red_first_strength=formatted_string`（非真实 assert）；⑥ clean 池改 `UNDECIDABLE`；⑦ W16 v2 `agents.db 11–16` 改 `UNDECIDABLE`；⑧ 006/p01 标 `PASS_REJUDGED` / `PASS_OPERATIONALISED`；⑨ 恢复 `_harness/stop_pilot_r17.py` 源并移除静默 pyc 回退。

---

## 0. 首屏（结论先行）

| 项 | 结论 |
|---|---|
| **产品 KPI `D_total`（root-stop 主臂）** | **`BLOCKED(R-PANEL_DOM)`**；且 W16 批次因 **HB-1（未获批超墙）** 不作合规闭合证据 |
| **n 三列（见 §1）** | `valid_full`=**1**（006，`PASS_REJUDGED`）；`operationalised`=**1**（p01，`PASS_OPERATIONALISED`，**HB-1 污染**）；`valid_d_total_only`=**1**（C0 007）；strict valid=**0** |
| **C2 有效样本值** | 006 **757.0ms**（A 378.6 + B 378.4；D_commit 106.2 / D_DOM 20.3）；p01 **638.4ms**（A 111.6 + B 526.8；D_commit 148.5 / D_DOM 29.0） |
| **C0** | full-valid **0**；**D_total-only = 1**（007 = 1076.3ms；`A_main/B_render = null + reason=c0_no_root_record`） |
| **paired** | **full pair = 0**；**D_total-only pair = 1**（007 vs 006，Δ=−319.3ms，n=1 无统计力） |
| **`<300ms`** | **未达成 — 不判 PASS**（757.0 / 638.4 均 >300ms；n 不足） |
| **段主导** | **B_render 主导**（378.4 / 526.8 vs A_main 378.6 / 111.6） |
| **物理剩余** | `A_main` 111.6–378.6 + `B_render` 378.4–526.8；距 300ms ~338–457ms |
| **A3 成果（三项）** | ① G-LEASE-WIRE 接线（默认 30000 不变 / env 180000 生效 / `lease_expired` 0 / fencing 34 passed）② 只读 commit mark（D_commit/D_DOM 可测、零副作用）③ 长窗配方（1 次 gate 命中 638.4ms，但所属 W16 批次受 HB-1 限制） |
| **硬阻断链** | **R-PANEL（已证缺陷 + 主要使能因素）** + **R-ROOT-NOOP**；**本次 A3 未授权主进程行为改动** |
| **流程事故** | **HB-1**：W16 驱动批级墙 1180s（W12 为 285s），chunk 359.2/361.7/541.9s，未审批 → P0 候选，需人类裁定 |
| **GATE** | **`BLOCKED`** |
| **独立观察** | A2 = CAUTION-PASS（不是通过）；A3 = `independent_review_a3.md`（**HB-1 硬阻断候选 + 观察项**，本次已按 §GN-004 处置表修正） |
| **G-KPI** | **approved**（人类已批准 `t_ui=min(root, first_nonroot)` + root marker） |
| **G-CHILD-STOP-KPI** | **not adopted** |

**一句话**：A3 解除了 lease 与 commit mark 两个前置硬阻断，并验证长窗配方可达 gate；但 n≥21 paired 仍被 **R-PANEL**（主进程 list 契约漂移 = 已证缺陷 + 主要使能因素，**非已证唯一/充分原因**：006 同窗 DOM=10 与 00:40–00:55 仍 379 行 fail-closed 并存）与 **R-ROOT-NOOP** 阻断；且 W16 批次因 **HB-1 未获批超墙（1180s 批级墙、541.9s chunk）不得作合规闭合证据**。故 **D_total = BLOCKED**、`<300ms` 未达成、**不判 PASS**；n 口径已按三列显式分列（full=1/operationalised=1/d_total_only=1，full pair=0 / d_total_only pair=1）。

---

## 0.1 召回记录 + 本轮修正清单

| 节点 | 我是谁 | 执行卡/条款 | 本节点产物 | 证据落点 |
|---|---|---|---|---|
| N0 续接启动 | R17-A3 叶 W13（修正） | G0 leaf；M4=不适用（单线）；TSL=已召回未触发 | 技能加载 + A3 原文读取 | 本文件 |
| N1 证据勘察 | 同上 | popper-sword ③ file:line；「复核场景：对端=声明方，读原文」 | file:line 定标冲突裁决（read+grep+Python 三法） | §13 |
| N2 器械恢复 | 同上 | popper-sword ⑤ 不伪造；coding 判据 | stop_pilot 源恢复 + pyc 回退移除 | `_harness/**` |
| N3 口径修正 | 同上 | 四值 + 不降级 + n 三列 | REPORT/GATE 修正 | 本文件 / GATE |
| N4 收口 | 同上 | G0 leaf 闭合 | 交付 4 文件 | 本目录 |

- **M4-ringofamphoreus = 不适用**（单线修正，无跨线 parent-lead 协同）。
- **TSL = 已召回、未触发**（只写证据/文档域；未起栈、未重启共享核/桥）。

**本轮相对上一版的修正（逐条）**：见 §GN-004 A3 处置表（§9.2）。

---

## 1. n 口径分列（三列，不得混算）

> 定义（本报告强制口径）：
> - `valid_full`：gate 命中 ∧ 全分解可得（`t_main` + `t_ui`（root 或 first_nonroot）+ commit mark）。
> - `valid_d_total_only`：gate 命中 ∧ 仅 `D_total` 可得（无 `t_main` 或 root marker）。
> - `operationalised`：post-hoc rejudge 或单侧口径（如 `t_ui_root=null`→first_nonroot；读时 selfcheck 失败后 rejudge）。
> 三列按**样本**归属，互斥；`strict valid`（读时 selfcheck 即通过）= 0，单列。

| 样本 | arm | `D_total` | 分解完整度 | 读时严格自检 | 标签 | 所属批次 / 合规 |
|---|---|---:|---|---|---|---|
| `w12b1-006-c2` | C2 | **757.0** | full（t_main + t_ui_root + commit） | `selfcheck_failed(terminal_ingress=false)` → post-hoc rejudge | **`valid_full`（PASS_REJUDGED）** | W12（墙 285s，合规） |
| `w16-p01-c2` | C2 | **638.4** | partial（t_main + commit；`t_ui_root=null`→first_nonroot） | `inner=UNDECIDABLE(no_terminal_dom_flip_observed)` → 单侧 | **`operationalised`（PASS_OPERATIONALISED）** | **W16（HB-1 污染，非合规闭合证据）** |
| `w12b1-007-c0` | C0 | **1076.3** | d_total_only（`t_main=null`；first_nonroot） | `rejudged_valid_d_total=true`（`rejudge_w12.json`） | **`valid_d_total_only`（C0）** | W12（墙 285s，合规） |

**计数（可复算）**
- `valid_full` = **1**（006；PASS_REJUDGED，W12）。
- `operationalised` = **1**（p01；PASS_OPERATIONALISED，W16 — **受 HB-1 限制**）。
- `valid_d_total_only` = **1**（007；C0，W12）。
- **strict valid = 0**（006/p01 均依赖 post-hoc / 单侧口径）。
- C2 的 `D_total` 样本 = **2**（006 full-rejudged + p01 operationalised）；C0 full = **0**，C0 d_total_only = **1**。
- **paired：full pair = 0；D_total-only pair = 1**（`rejudge_w12.json.paired[0]`：C0 007 1076.3 vs C2 006 757.0，Δ = **−319.3ms**，n=1 无统计力）。
- **不得**以两口径任一宣称 n≥21 或 `<300ms` 可达（K32）。

> 说明：006 虽在 `valid_full`（分解齐全），但**读时 selfcheck 失败、依赖 post-hoc rejudge**（其 post-hoc terminal 事件在保留 DB 中已不可独立复核，见 §9.2 OBS-13）；p01 依赖 first_nonroot 单侧口径且批次受 HB-1 限制。两 C2 样本**都不是 strict valid**。

---

## 2. A3 成果（三项已闭合交付；口径按 GN-004 修正）

### 2.1 成果一：G-LEASE-WIRE 核 additive 接线（默认不变 / env 生效）

| 项 | 内容 |
|---|---|
| 改动面 | `modules/模块i_EurekaProkaryon/session/server.py` 单文件 2 处（默认 30000 不变） |
| 形参 + 传参 | `_start_inline_gateway(db_path, token, lease_ttl_ms)`（`:40`）→ `WriteGateway(path, token=token, lease_ttl_ms=lease_ttl_ms)`（`:45`） |
| 调用处 | `build_runtime` 内 `_start_inline_gateway(db_path, token, config.lease_ttl_ms)`（`:62`） |
| 未改 | `event/lease.py`（`DEFAULT_LEASE_TTL_MS=30000` 原样）、`event/gateway.py` 语义、`public/**`、桥、`current-note.md` |
| 红先证（**强度受限，如实标注**） | `red_first_strength = "formatted_string"`：`probe_lease_ttl.py` 全文 `assert` 计数 **0**、`raise AssertionError` **0**；`:166` 以 `verdict = PASS if span == expected else FAIL` 判定，`:168–189` 的 `defect_stack` 是含 `"AssertionError: ..."` 的**格式化字符串**。**判别力**来自 `default`（改前 PASS，30000）与 `extended`（改前 FAIL 30000 → 改后 PASS 180000）双跑，**不是字面断言**。**待改为真实 `assert span == expected`**；本报告**不声称真实断言**。 |
| 真实隔离实测 | 不设 env：`span=30000`、`lease_expired`=1；`EUREKA_LEASE_TTL_MS=180000`：`span=180194ms`、busy 读回 `busy`、`lease_expired`=**0** |
| fencing 回归 | **34 passed / 0 failed**（gateway 17 / tx6 1 / reclaim 8 / capacity 8） |

> 证据：`arms/lease_wire/REPORT.md`、`arms/lease_wire/f40/**`、`arms/lease_wire/probe_lease_ttl.py`。K26/K27/K28 PASS（K12 字面因 formatted_string 标「未满足，判别力成立」）。

### 2.2 成果二：只读 commit mark（D_commit / D_DOM 可测，零副作用）

| 落点 | 位置（当前源码核验） | 触发 |
|---|---|---|
| `applied_at` | `services/subagent/terminalFacts.ts:323`（`f02CommitMarkApplied(id)`） | 每个真实终态事实写入 |
| `notified_at` | `services/subagent/clusterTerminalFactsStore.ts:299`（`f02CommitMarkNotified(id)`） | 终端事件路径 |
| `committed_at` + `commit_seq` | `pages/agents/components/ClusterTreeTrigger.tsx:1689`（`f02CommitMarkCommittedForFacts`） | 每 applied_seq 只记一次 |
| mark store API | `services/subagent/f02Probe.ts`（`window.__r17commit`，环形 ≤64，`__eureka_f02_instrument` 门控） | instrument 开启时 |

- 零副作用（代码级 + 测试）：mark 仅写 `globalThis.__r17commit`，无 `setState`/`notify`/持久化；`W11-ZERO-SIDE-EFFECT`（OFF vs ON renders/notifies 相等）；`W11-OFF` ⇒ null。**诚实边界：浏览器零副作用测试未在本轮独立复跑**（GN-004 §5 U-2），代码级只读路径已读。
- 真样本：006 `D_commit=106.2`/`D_DOM=20.3`；p01 `148.5`/`29.0`。
- **OBS-7（限制）**：p01 的 `commit_mark.target_id` 是 root，`t_ui_policy=first_nonroot`；本例三 mark 同 commit 使 D_DOM 恰好成立，但**若 root 与 first_nonroot 不在同一 React commit，当前实现会把 root 的 commit 与 child 的 flip 相减**（潜在跨节点配对；本例未致病，登记为限制）。

### 2.3 成果三：长窗配方（1 次 gate 命中达 638.4ms — **受 HB-1 限制**）

- 配方：新根扇出 3×2=6 孙 + 3 子 + root = 10 节点；root `ping -n 70` 保持 busy；≥1800 字长流式总结。
- 实测（W16 p01 C2）：DOM `node_count` t≈64.7s 达 10；root_busy；label=3；pause 可用 → gate reached；`D_total=638.4ms`。
- **限制**：p01 所属 W16 批次违反批级时间墙（HB-1），**不作为合规闭合证据**；其数值仅可算术复算。配方「确定可达 gate」结论**降级为「在合规批次内未复验」**（当前不可判定其批次合规前提）。

---

## 3. 硬阻断链与流程事故

### 3.1 R-PANEL — 主进程 list 契约漂移（**已证缺陷 + 主要使能因素**，非已证唯一/充分原因）

| 证据层 | 事实 |
|---|---|
| 真实 payload | legacy `GET /session` 返回 `200 {sessions:[...], next_cursor}`，行键 `session_id`（`/api/session` 404） |
| 主进程解析不兼容（当前行号） | `mapKernelSessionRecord`（`EurekaAgentService.ts:9634`）、`parseKernelSessionListPayload`（`:9659`）、`listKernelSessionsLegacy`（`:9695`）、拒绝 throw（`:9701–9702` `kernel session list payload shape invalid`）、v2 中段拒绝（`:9757`） |
| 已证缺陷 | 真实 payload + file:line + 运行时日志（`payload shape invalid` 6,320 行）均可复算 → **parser 漂移是真实缺陷，且是强有力的使能因素** |
| **反例（并存）** | **006 同窗** 于 `00:47:39` 产出 `root human record produced`（`dev70_stdout.log:8628614`），`db_snapshot_transcript.md` 006 子树=10；**同窗（00:40–00:55）仍有 379 行 `payload shape invalid`** ⇒ **fail-closed 不是 DOM≥10 的必要条件** |
| 结论 | parser 漂移是**已证缺陷 + 主要使能因素**，**不是已证的充分/唯一原因**；充分性 `UNDECIDABLE`，待「修 parser / 重启实例」对照实验 |
| W16 v2 `agents.db 11–16` | **`UNDECIDABLE`**：无持久 DB 转录；现有 trace `w16a2-007 inner.last_poll.db_nodes=0`、`root_mapping.struct.subtree=1`；`samples_w16.jsonl` 无该字段 → 删除「11–16」作为结论（只保留 kernel/DOM 两层可复算计数） |
| kernel vs DOM（可复算） | `batchA_v2_summary.json`：001 10/9、003 12/8、004 14/6、006 9/3、007 21/3、008 17/1、009 14/1、010 10/1 ⇒ kernel 9–21，DOM 1–9（从未 ≥10） |

> 证据：`arms/r_panel/{GATE_PACKAGE.md,R_PANEL_REPORT.md,shape_evidence.json}`、`paired/w16/W16_V2_REPORT.md` §3.1、`arms/clean/logs/dev70_stdout.log`（独立扫描）。

### 3.2 R-ROOT-NOOP — root 终态记录偶发 no-op（次因）

| 证据层 | 事实 |
|---|---|
| 缺陷点 | `finalizeHumanGlobalStopInner`（`EurekaAgentService.ts:7796`）活动快照判空 → `:7849–7850` no-op 分支，`return null`，root record 从未 `emitTerminalRecord` |
| 观测 | W15 C0：同刻 mirror `busy[root]` 为真，但 `computeSubtreeActivity` 判 `runningRuns=∅` 且 `activityUnknown=false` ⇒ `active=false` ⇒ no-op |
| 后果 | C0 无 `t_main`（`A_main/B_render=null+reason=c0_no_root_record`）；W16 p01 C2 偶发 `t_ui_root=null` |
| 不可判定 | 「为何 no-op」的精确竞态（preBusy 快照竞态）仅 n=1 → `UNDECIDABLE`（W15 自标） |

### 3.3 HB-1 — 批级时间墙事故（**硬阻断候选 / 流程红线**）

| 证据 | 内容 |
|---|---|
| 墙常量 | `paired/w16/batch_driver_w16.py:152` `--whole-s` 默认 **1180.0s**；对照 W12 `paired/w12/batch_driver_w12.py:174` 默认 **285.0s** |
| 实际 chunk | `chunk_b1.json` `wall_total_s=359.2`（4 cases）；`chunk_a2_1.json` **361.7**（5 cases）；`chunk_a2_2.json` **541.9**（5 cases，9.03min） |
| 审批 | chunk JSON 无 `approved_overrun` / `human_approved` / `approval_ref`；W16 报告未登记 >300s 审批 |
| 定性 | 按 spec §6「单批 ≤300s」/ checklist K14 / HG-4 / AGENTS §4.13 v46，属**未获批超墙**（P0 候选）；口径歧义（adapter 单案 vs driver chunk）须**人类裁定**，裁定前从严 |
| 影响 | **W16 批次（含唯一完整 C2 样本 p01）不得作为合规闭合证据**；不重跑/不扩量；后续批次 ≤300s |
| 附：止损口径 | W16 v2 以「10 案批 0/10<5/10 停」代替 W12 的「连续 4 次 non-valid 止步」；两者非同一规则，与 HB-1 一并说明（不是「未超止损」） |

> **本次 A3 授权边界**：仅 `server.py` additive 传参 + renderer 只读 commit mark。**主进程（EurekaAgentService.ts）行为改动 = 闸门包，未实施**（spec §1 R17-8）。

---

## 4. 产品 KPI 测量结果（root-stop 主臂）

### 4.1 有效样本（双报 t_ui；见 §1 三列） 

| case | arm | gate(node/label/busy) | `t_main` 来源 | `t_ui_root` | `t_ui_first_nonroot` | `t_ui_adopted` | source | `A_main` | `B_render` | **`D_total`** | `\|Δ\|` | `D_commit` | `D_DOM` | 标签 |
|---|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|
| `w12b1-006-c2` | C2 | 10/3/busy5 | `terminal_record.confirmedAt` | 1795106859409.4 | 1795106859409.6 | 1795106859409.4 | root | 378.6 | 378.4 | **757.0** | 0.0 | 106.2 | 20.3 | PASS_REJUDGED |
| `w16-p01-c2` | C2 | 10/3/busy3 | `confirmedAt` | null（root no-op） | 1795110948355.8 | 1795110948355.8 | first_nonroot | 111.6 | 526.8 | **638.4** | 0.0 | 148.5 | 29.0 | PASS_OPERATIONALISED（HB-1 污染） |
| `w12b1-007-c0` | C0 | 10/3/busy2 | **null**（`c0_no_root_record`） | null | 1795106992951.4 | 1795106992951.4 | first_nonroot | — | — | **1076.3**（D_total-only） | — | — | — | C0 d_total_only |

- 恒等式 `|D_total−(A_main+B_render)| ≤2ms` 仅对可分解样本成立（006/p01 Δ=0.0ms）；C0 无 `t_main`，`A_main/B_render` 不可算。
- **不据此宣称 n≥21 或 `<300ms` 可达**（K32）。

### 4.2 分布与 `<300ms` 判定

- **`D_total`**：C2 757.0 / 638.4；C0 d_total_only 1076.3。**n 不足，无统计力**。
- **C2 vs C0**：**full pair = 0**（C0 full n=0）；**D_total-only pair = 1**（Δ=−319.3ms，n=1 无统计力）⇒ C2 增益 **`UNDECIDABLE`**。
- **`<300ms` = 未达成**：006 757.0 / p01 638.4 均 >300ms；最小 638.4 仍为阈值 2.13 倍。**不判 PASS**。
- **B_render 主导**：p01 B 526.8 > A 111.6；006 A 378.6 ≈ B 378.4（各半）；聚合 B 主导。

### 4.3 gate 命中率与分母

| 批次 | 臂 | attempts | gate hit | 结果 | 合规 |
|---|---|---:|---:|---|---|
| W12 Batch1 | C2 | 14 | 2 | 14% ⇒ `BLOCKED(gate_hit_rate)` | 合规（墙 285s） |
| W16 v1 | C2 | 7 | 1 | 14.3% ⇒ 4 连 non-valid 止步 | **HB-1 污染** |
| W16 v2 | C2 | 10 | 0 | 0% ⇒ 停 | **HB-1 污染** |

- 未调 gate、未充数、未用 fixture/aux 冒充（K24）。
- W16 批次因 HB-1 **不计入合规分母结论**（数值可算术复算，流程不合规）。

---

## 5. 每轮增益表（V4a–V4e）与累计

| 轮 | 单一 lever | 结果 | 保留 / 回滚 | 理由 |
|---|---|---|---|---|
| **V4a** | root 终态总结下限 500→1800 字 | 改后首个 gate hit（W12 006）；无改前 valid 基线，增益未证 | 保留（env 仅 parallel 模板） | 无害且需 pause 窗口 |
| **V4b** | 注入后点 `[data-scene-btn="current"]` | 013/014 树满 10 但面板 1/3，无改善 | 保留为 env-gated，默认关 | 无改善；默认关避免副作用 |
| **V4c** | kernel `session.created` 驱动面板刷新 | 003/004 抖动 12–13 次 → 面板坍缩 1；负收益 | 回滚为默认关（限速 1.5s） | 负收益；保留开关供诊断 |
| **V4d** | `_truth_terminal_wait`（≤16s 有界等待） | 消除 selfcheck 假阴（006 事后实证） | 保留（器械修复） | 修器械假阴，非产品 |
| **V4e** | 每 poll `poll_trace` + summary（≤240 条） | 诊断出「kernel 树满 / 面板不全」主因 | 保留（只读器械） | 只读观测，定位 R-PANEL |

- **累计增益 = 仅器械修复**；无 ms 级产品优化进入（无稳定分布前不盲优化）。
- 器械源现状：`V4a–V4e` 的实现位于 `_harness/stop_pilot_r17.py`（**本轮已从 `.CORRUPT` 结构化恢复**，见 §13；5 个含破损中文字符串的 prompt 构建函数为显式存根）。

---

## 6. 分解 / 恒等式 / 物理剩余

| 段 | C2 006 | C2 p01 | 说明 |
|---|---:|---:|---|
| `A_main` | 378.6 | 111.6 | 主进程段 |
| `B_render` | 378.4 | 526.8 | 渲染段（`t_ui − t_main`） |
| `D_total` | **757.0** | **638.4** | `t_ui − t_click` |
| 恒等式 | Δ=0.0 | Δ=0.0 | ≤2ms |
| `D_commit` | 106.2 | 148.5 | store→commit（W11 mark） |
| `D_DOM` | 20.3 | 29.0 | `t_commit→t_ui`（MO；**OBS-7 跨节点配对限制**） |
| 物理剩余 | 距 300：457.0 | 距 300：338.4 | 主刀 B_render |

---

## 7. 不变量与器械自检（K26–K32 + 诚实限制）

| 判据 | 状态 | 依据 |
|---|---|---|
| **K26** G-LEASE-WIRE 默认不变 | **PASS** | 不设 env span=30000；unit_default 前后 30000 |
| **K27** G-LEASE-WIRE 测试实例生效 | **PASS** | env=180000 → span=180194ms；`lease_expired=0` |
| **K28** fencing 语义未变 | **PASS** | 34 passed；`fencing_token=1` 初始一致 |
| **K29** commit mark 只读 | **PASS**（代码级 + 测试记录） | mark 只写 `globalThis.__r17commit`；零副作用测试记录（未独立复跑） |
| **K30** n≥21 valid | **`BLOCKED`** | full=1 / operationalised=1 / d_total_only=1；C0 full=0；HB-1 限制 |
| **K31** 迭代增益记录 | **PASS** | V4a–V4e 前后值 + 保留/回滚 + 理由 |
| **K32** 不伪造 | **PASS** | 无 fixture/aux 冒充；未宣称 n≥21/<300；BLOCKED/UNDECIDABLE 原样 |
| **K12** 红先证字面 | **未满足（判别力成立）** | lease RED=`formatted_string`（非真实 assert，待改） |
| **K13/K14/K15** | 见 §9 | K14 受 **HB-1** 影响；K15 九件套 198/198（GN-004 独立扫描） |
| **K20** A_main/B_render 可测 | **PASS** | 006/p01 恒等式 Δ=0.0ms |
| **K25** t_ui 双报 | **PASS** | root/first_nonroot/adopted/source 全记录 |
| **clean 池（sessions=0）** | **`UNDECIDABLE(clean_pool_not_evidenced)`** | `pool_evidence=arm_name_only`；无 sessions=0 独立取证 |
| **root flip 恰好 1 次** | **`UNDECIDABLE`** | 器械只记每会话首次 flip |

---

## 8. 闸门包（供人类 / 具写面叶裁决；本次 A3 未实施主进程/产品行为改动）

| ID | 归属 | 状态 | 内容 |
|---|---|---|---|
| **G-PANEL-LIST** | 主进程（BLOCKED） | pending | 列表解析器 additive 形状兼容 `{sessions,next_cursor}` + `session_id`（保留 Array/{data}） |
| **G-PANEL-REPARENT** | 主进程（BLOCKED） | pending | 有界补锚 sweep（parent_session_id IS NULL 且 parentKernelId 命中已存在父行 → 回填 + reload） |
| **G-ROOT-NOOP** | 主进程（BLOCKED） | pending | 修 finalize 活动快照/判定（:7796/:7849–7850），保「不伪造 record」 |
| **G-DOM-LAG** | 主进程（BLOCKED） | pending | 集群树改读内存 registry（而非 ~60s flush DB） |
| **G-DOM-FLIP-ANOMALY** | 产品（只读诊断） | candidate | e08 类终态不可见需 ≥3 复现 |
| **G-KPI** | 人类口径 | **approved** | `t_ui=min(root, first_nonroot)`（tie→root）+ root marker |
| **G-CHILD-STOP-KPI** | 人类口径 | **not adopted** | child-stop 不作产品 KPI |

**另：HB-1（流程红线，非产品闸门包）** — 见 §3.3；请人类裁定 A（chunk=批 → P0 事故，W16 不作合规）/ B（批=adapter 单案 → 补批级墙口径，但仍须把驱动默认墙降回 ≤300s）。

---

## 9. 独立观察（GN-004）与本轮处置

### 9.1 历史

- A2：`independent_review_a2.md` = 警示放行（CAUTION-PASS，不是通过）：0 硬 / 0 软 / 10 观察 / 8 不可判定。

### 9.2 GN-004 A3 处置表（`independent_review_a3.md`）

> 原文：`test_reports/r17/independent_review_a3.md`。本版按其逐条修正；**不修改 GN-004 原文**，只在执行产物侧补证/重算/登记。

| GN-004 项 | 内容 | 本版处置 |
|---|---|---|
| **HB-1** | W16 批级墙 1180s / chunk 359.2/361.7/541.9s / 未审批 → P0 候选 | **已登记**（§3.3）；W16 批次不作合规闭合证据；后续 ≤300s；呈人类裁定 |
| OBS-1 | lease RED 是格式化字符串非真实 assert | **已标注** `red_first_strength=formatted_string`；待改真实 `assert span==expected`；不声称真实断言 |
| OBS-2 | `EUREKA_LEASE_TTL_MS` 无「仅测试实例」技术隔离 | **已注明**影响面（代码路径对任何设 env 实例生效；默认路径不变） |
| OBS-3 | n/口径未统一 | **已统一三列**（§1）；D_total-only pair=1 与 full pair=0 并列 |
| OBS-4 | case 级 PASS 与 inner=UNDECIDABLE 并存 | **已标** `PASS_REJUDGED`（006）/ `PASS_OPERATIONALISED`（p01）；不据此宣称 n≥21/<300 |
| OBS-5 | R-PANEL 被写成 primary/单向根因，006 同窗 DOM=10 | **已改**为「已证缺陷 + 主要使能因素」；补 006 同窗 DOM=10 与 00:40–00:55 379 行 fail-closed 并存 |
| OBS-6 | W16 v2 agents.db 11–16 无持久证据 | **已改 `UNDECIDABLE`**（trace db_nodes=0/subtree=1 矛盾） |
| OBS-7 | D_DOM mark 取 root、t_ui 可能 first_nonroot 的跨节点配对 | **已登记**限制（§2.2/§6） |
| OBS-8 | tasks/topology 仍待启动/待回填；W13 无 task_id | **本叶无 `.trae/specs/**` 写权**：台账回填归 lead；本叶 `actual_agent_id` 未在本会话从 task 返回捕获 → 当前不可判定（由拉起方回填） |
| OBS-9 | `file_line_drift_verified` 反向/错误 | **已撤回并更正**：无漂移，当前=`40/45/62`、`323/299/1689`（read+grep+Python 三法） |
| OBS-10 | clean 池 sessions=0 未取证 | **已改 `UNDECIDABLE(clean_pool_not_evidenced)`** |
| OBS-11 | GATE 写面漏 vitest.config.ts | **已补** `cherry-studio-v1.9/vitest.config.ts`（W11 单行注册）与 `_harness` 器械文件 |
| OBS-12 | stop_pilot_r17.py 源缺失、静默 pyc 回退 | **已恢复源**（sha256 见 §13）+ **移除静默 pyc 回退**（缺失即显式 `RuntimeError`） |
| OBS-13 | 006 post-hoc terminal 事件不可独立复核（DB 重开） | **已登记 `UNDECIDABLE`**（仅转录为据） |
| OBS-14 | W16 v2 未触发 4-consecutive 止步 | **已登记**（与 HB-1 一并说明） |

### 9.3 A3 复核状态

- GN-004 A3 **已产出**（本版依其修正）；其**硬阻断/观察项**送达人类；本报告**不构成通过/闭合**。

---

## 10. arms 索引（A3）

| 组 | 内容 | 证据形态 |
|---|---|---|
| `arms/lease_wire` | 核 additive + 红先证 + 回归 + 隔离实例 | `REPORT.md`、`f40/**`、`probe_lease_ttl.py`（RED=formatted_string） |
| `arms/commit_mark` | 只读 commit mark | `W11_EVIDENCE.md`、`evidence_*/**` |
| `arms/r_panel` | R-PANEL 根因/闸门包 | `GATE_PACKAGE.md`、`R_PANEL_REPORT.md`、`shape_evidence.json`、`db_snapshot_transcript.md` |
| `arms/c0_main` | C0 t_main 取证 + 器械修复 | `W15_REPORT.md`、`w15-c0-01|02/**`、`cleanup.json` |
| `paired/w12` | 14 attempts / 2 gate（合规批次） | `W12_REPORT.md`、`cases/**`、`rejudge_w12.json` |
| `paired/w16` | v1 1/7 + v2 0/10（**HB-1 污染**） | `W16_REPORT.md`、`W16_V2_REPORT.md`、`chunk_*.json`、`batch_driver_w16.py` |

- 九件套：GN-004 A3 独立扫描 **198/198** 适配器 case 齐全（4 个 `instance/*` 为探针自定义 result，不计入）。
- `arms/ARMS.md`：本版追加 A3 索引段（不改 A1/A2）。

---

## 11. 残差（A3，修正后）

| # | 残差 | 归属 | 性质 |
|---|---|---|---|
| HB-1 | W16 批级墙超限（1180s；chunk 359.2/361.7/541.9s；未审批） | 流程 / 人类裁定 | **硬阻断候选**；W16 批次非合规 |
| R-PANEL | 面板 root busy 期间 ≥10 不成立；parser 漂移=已证缺陷+使能因素 | 主进程（G-PANEL-LIST/REPARENT） | 充分性 UNDECIDABLE |
| R-ROOT-NOOP | finalize 活动快照判空 → root record 偶发不产 | 主进程（G-ROOT-NOOP） | 次因 |
| R-C0-MAIN | C0 无主进程 record → A_main/B_render=null | 主进程（同 R-ROOT-NOOP） | C0 d_total_only |
| R-N21 | n≥21 / paired（full 0 / d_total_only 1） | 测量预算（需先解 R-PANEL + HB-1） | BLOCKED |
| R-LT300 | `<300ms` 未达成 | 产品性能 | 未达成，不判 PASS |
| R-ANOM | e08 类终态不可见需 ≥3 复现 | 产品（G-DOM-FLIP-ANOMALY） | 候选 |
| R-DT2 | W12 `dbn` 轮询恒 0 = 探针 D-T2 | 器械 | 已登记 |

---

## 12. 证据索引（相对仓根，无外链）

| 主题 | 路径 |
|---|---|
| 四锚 + note | `.trae/specs/r17-dtotal-under-300/{spec.md,topology.md,tasks.md,checklist.md,note.md}` |
| G-LEASE-WIRE（W10） | `arms/lease_wire/{REPORT.md,f40/**,probe_lease_ttl.py}` |
| commit mark（W11） | `arms/commit_mark/{W11_EVIDENCE.md,evidence_*/**}` |
| R-PANEL（W14） | `arms/r_panel/{GATE_PACKAGE.md,R_PANEL_REPORT.md,shape_evidence.json,db_snapshot_transcript.md}` |
| C0 t_main（W15） | `arms/c0_main/{W15_REPORT.md,w15-c0-01|02/**,cleanup.json}` |
| n 测量 + rejudge（W12） | `paired/w12/{W12_REPORT.md,cases/**,rejudge_w12.json,batch_driver_w12.py}` |
| 长窗 + HB-1（W16） | `paired/w16/{W16_REPORT.md,W16_V2_REPORT.md,chunk_*.json,batch_driver_w16.py}` |
| 独立观察 | A1 `independent_review.md`；A2 `independent_review_a2.md`；A3 `independent_review_a3.md` |
| GATE | `test_reports/r17/GATE.json` |
| 器械恢复 | `_harness/stop_pilot_r17.py`（恢复源，sha256 见 §13）、`_harness/stop_pilot_r17.py.CORRUPT_20261120`（污染源留存）、`_harness/__pycache__/stop_pilot_r17.cpython-313.pyc`（归档参考，sha256 见 §13） |

---

## 13. 写面自检、器械恢复与 G2

| 项 | 结果 |
|---|---|
| `public/**` | **未写** |
| 主进程 `src/main/**` | **未写**（R-PANEL / R-ROOT-NOOP 仅取证 + 闸门包） |
| 核 `modules/模块i*/**` | A3 授权改动（W10）：`session/server.py` 仅传 `lease_ttl_ms`（默认 30000 不变）；`event/lease.py` 硬默认未改 |
| 桥 `u0_http_bridge.py` | **未写** |
| `current-note.md` | **未写**（G2 = N/A） |
| `.trae/specs/**` | **未写**（本叶只读四锚；台账回填归 lead） |
| renderer（W11，授权） | 只读 commit mark：`f02Probe.ts`/`terminalFacts.ts`/`clusterTerminalFactsStore.ts`/`ClusterTreeTrigger.tsx` + `__tests__` + **`cherry-studio-v1.9/vitest.config.ts`**（单行注册） |
| **本叶（W13 修正）写面** | `test_reports/r17/REPORT.md`、`REPORT.html`、`GATE.json`；`_harness/stop_pilot_r17.py`（恢复）、`_harness/timing_decomp_r17.py`（移除静默 pyc 回退）；`arms/ARMS.md`（A3 索引追加） |
| 越界写 | **无** |

**器械恢复（GN-004 OBS-12）**
- 来源：`_harness/stop_pilot_r17.py.CORRUPT_20261120`（PS GBK↔utf8 往返污染）。
- 恢复方式：归一化换行（CRLF→LF）+ 去 BOM；含破损中文字符串的 5 个 prompt 构建函数（`_gc` / `tree_prompt_parallel` / `tree_prompt_longwindow` / `tree_prompt_longwindow_v2` / `tree_prompt`）因引号/括号被 GBK 误解码吞掉、无法机械保真还原（3.13 无可用反编译器）→ 以显式 `raise RuntimeError("SOURCE-RESTORED-STUB ...")` 存根并在文件头注明；其余函数（`run`/poll/selector/gate/heartbeat 等）为原 ASCII 源，完整保留。
- **`_harness/stop_pilot_r17.py` sha256 = `0661af3e17403689e263a6b69d19762d68d6a1dd4b4290f00af1cbfc806a3b22`；`python -m py_compile` = OK。**
- 归档 pyc（参考，**不再静默加载**）：`_harness/__pycache__/stop_pilot_r17.cpython-313.pyc` sha256 = `83ee14ce0b9fac29fd72a640409fc142bb10ae05cb921db65054920131567a8d`。
- 静默回退移除：`_harness/timing_decomp_r17.py::_load_sp` 改为**加载恢复源**；源缺失 → 显式 `RuntimeError`（不再静默加载 pyc）。`timing_decomp_r17.py` sha256 = `52d46c97f475c090875deebd13197429b4090bb8463ee38dc55e02e9ddd77a66`，`py_compile` OK。
- **不重跑 live；不重跑同号**（遵任务）。

**file:line 更正（OBS-9）**
- **撤回**上一版 GATE 的「`server.py 40/45/62 → 36/41/58`」漂移映射（方向错误；源于 PowerShell `Get-Content` 行号偏移）。
- **权威定标（`read` + grep + Python `splitlines` 三法一致）**：当前源码即 A3 数据行号——`server.py`：`:40`（def）/`:45`（WriteGateway）/`:62`（调用）；`EurekaAgentService.ts`：`:7849–7850`（no-op）、`:9634`（map）、`:9659`（parse def）、`:9695`（legacy）、`:9701–9702`（拒绝 throw）、`:9757`（v2 mid-pagination）；commit mark：`terminalFacts.ts:323` / `clusterTerminalFactsStore.ts:299` / `ClusterTreeTrigger.tsx:1689`。**无漂移。**

- `actual_agent_id`（台账）：本续接会话未从 `task` 工具返回捕获 `task_id` → **当前不可判定**（由拉起方从 task 返回回填；rules-7-a §四）。

---

## 14. 闭合声明边界

- 可宣称：**R17-A3 组级交付（修正版）**（lease 接线 + 只读 commit mark + 长窗配方[受 HB-1 限制] + R-PANEL/R-ROOT-NOOP 根因与闸门包 + HB-1 事故登记 + 器械源恢复 + n 三列口径）。
- **不可宣称**：产品闭合、全局闭合、S5 闭合；`D_total` 未达 `<300ms`、**未判 PASS**；`D_total=BLOCKED(R-PANEL_DOM)` 且 W16 批次受 **HB-1** 限制；GN-004 A3 为独立输入（HB-1 硬阻断候选）；`G2` 未过不得全局闭合。
- `GATE.gate = BLOCKED`；`BLOCKED`/`UNDECIDABLE` 原样保留，不降级为红/绿，不写成 PASS。

---

# 附录：A1 / A2 基线段（保留，供追溯）

> 摘要；凡与 §0–§14 冲突者以修正版（本文件）为准。

## A.1 R17-A（A1）要点
- C2 默认 ON（`subagentState.ts:856`，单行回滚）；真实代表树 11/3；产品 D_total：C0 1 valid 566.1ms / C2 0；0 对；`t_ui_root=null`（A1）。
- 辅助臂 child-stop 436.2/390.3ms（非 KPI）；e08 需 ≥3 复现；GN-004 A1：0 硬 / 1 软（SB-A）/ 14 观察 / 10 不可判定。

## A.2 R17-A2 要点（已被 A3 取代）
- root 终态 marker（W6）；`A_main/B_render` 可测（W7，零契约变更）；`t_ui=min` 器械化（W8 续接）。
- lease env 不达 LeaseStore（A3 已由 W10 修复）；D_total n=2（root 765.7/852.5；min 616.8/600.0）；0 对；`<300` 未达成；GN-004 A2 = CAUTION-PASS（不是通过）。
- A2 闸门包：G-LEASE-WIRE（A3 已闭合）、G-DOM-LAG、G-DOM-FLIP-ANOMALY、G-KPI（A3 已 approved）、G-CHILD-STOP-KPI（not adopted）。


---

## R17-RERUN-3（独立中层 · 2026-11-20）

- **固定版本**：start_dev.py SHA256 `8ACE927C6412E9DA89D53903BB585B8B2B1A0492648B6F664761F4ED93D56757`（13:17:19）；launch_dev70_r17.py SHA256 `CA4C381224FECA569BC3EE791EB984B6E929E0C03493B94D5C00A7BCE31C7778`（13:31:06）。只读，无并发编辑。
- **offset 77**（vite 5250 / cdp 9410 / api 23410 / api+1 23411 / bridge 8788 / kernel 23349 / HSG 8798；claim 时全 FREE；per-offset userData-77）。避开 59/70/74/75/76/f17。
- **bringup = PASS**：provision(PROVISIONED, sessions 0, cache→23410) → kernel(READY pid21520) → bridge(READY pid22824→23349, prokaryon, deepseek-flash) → dev(READY/PASS, electron21028, HSG3944, reconcile=20000ms/10) → readiness(ok=true, madoka=eureka, model pinned)。
- **R17 采样 = BLOCKED(resource_avail_low)**：2 次真实尝试（r3lt_c01 1.05s；r3lt_c02 47.09s 已入 sample_start 后 avail 6138.8<6144 触地板）。n_attempted=2 / n_valid=0 / n_paired=0；**D_total=null；<300ms 未达成（UNDECIDABLE，非产品红/绿）**。
- **次生阻塞**：W16 long-window 路径 `stop_pilot_r17.py` 仍为 `SOURCE-RESTORED-STUB`；归档 pyc 为 stub 构建、`.CORRUPT` 双重编码且有字节丢失 → prompt 无法逐字忠实恢复（不伪造）；改用完好的 `probe_r17.py` 路径。
- **物理剩余**：本 run UNDECIDABLE（无有效样本）；历史 A3（仅标注）C2 638–757ms / B_render 主导，相对 300ms ~338–457ms。
- **清场 PASS**：本实例 5 口全 FREE，residue=[]；共享 8770=[23188]/23336=[10508]/8779=[11108]、dev-59 5232=[5160]/9392=23392=[22648] 全部 unchanged，未重启。
- **重派前提**：avail≥8192MB 稳定；若续接 offset-77 需重跑 --provision + --start（栈已清理）。
- 详细：`test_reports/r17_rerun3/{REPORT.md, BLOCKED_RERUN3.json}`。


---

## R17-RERUN-3 续跑（资源门修复 + R17 重跑 · 2026-11-20）

- **资源门 = FIXED**（原地）：adapter 去抖 `AVAIL_CONFIRM_TICKS=3`（0.5s tick → 1.5s 窗）+ preflight/probe 稳定中位；**6144 硬门不降**。红先证 10/10 PASS；adapter `--self-test` ALL_PASSED=True（S1–S21）。器械自检：OS/psutil/L.free_mb 一致（delta 0）。
- **重跑**：offset 77 bringup 全 PASS（kernel 23349 / bridge 8788 / dev READY / reconcile 20s/10 / readiness ok）；运行期 avail ~11–14GB，**4 案（最长 104s）均无 resource_avail_low**。
- **R17 结果 = BLOCKED(r_panel_gate_unreachable)**：n_attempted=4 / n_valid=0 / n_paired=0；D_total=null；<300 未达成。最佳案 r3v2c：149 polls/104s，max_node=**9**，max_label=**0**，busy_n 6–8，**root_k 未解析（db_nodes=0）→ root_busy 恒 false**。
- 归因：v2 树结案后已在 agents.db 出现（root+TREE 子行），但 102s 窗内 DOM/注册不可见 → **R-PANEL 产品侧投影/注册延迟**（同 REPORT §3.1）；资源门已不再是阻塞。
- harness 使能（非产品）：`stop_pilot_r17.py` root_k 延迟解析 + root_k pending 抑制 idle 误判；用 `w16_v2_prompt.py` 完好 v2 prompt（R17_V2=1）。
- 清场 PASS：本实例全口 FREE，shared 8770/23336/8779 + dev-59 未变，residue=[]。
- task_id=null（single live-device closure）。
- 详见 `test_reports/r17_rerun3/{RESOURCE_GATE_FIX.md, RESUME_REPORT.md}`。

---

## R17-CLEAN 指针段（新中层独立 · 2026-11-20）

> 完整交付：`test_reports/r17_clean/{REPORT.md,RECIPE.md,GATE.json,evidence/**}`。

- **配方冻结**：offset 77 / userData-77 / kernel-data-77 / bridge 8788 / kernel 23349；每次启动 `--provision`；未回落 8781/23342。
- **harness 振荡修复（PASS，红先证）**：`r17/_harness/{build_tree_r17.py,stop_pilot_r17.py}` 新增 opt-in 稳定门（`R17_GATE_STABLE_POLLS`，默认 1=legacy）+ 抑制大树后 close→open 自扰刷新（`R17_SUPPRESS_REFRESH_AFTER_BIG`，默认 0=legacy）；解决 `node=1↔10` / one-shot。变更档：`.trae/documents/20261120_模块0_R17-CLEAN振荡修复.md`。
- **bringup**：kernel(28992/23349) + bridge(36108/8788) + dev(30012, 5250/9410/23410, reconcile 20000/10) READY；`--readiness` 于 `BLOCKED(resource_avail_low:5745)`。
- **R17 live 采样 = BLOCKED(resource_avail_low)**：栈起来后 avail 稳定 5546–5668MB（37 样本、34/34 个 1.5s 窗 <6144，100% 低于）；**未降 6144、未伪造**。n=0 valid；D_total/<300/物理剩余 = UNDECIDABLE（非产品红/绿）。
- **清场**：residue=[]；本实例 5 口全 FREE；共享 8770/23336/8779/23333 与 offset-59 未变。
- **重派前提**：起栈前 `avail≥8192MB` 稳定或人类给独占窗口；续跑按 `test_reports/r17_clean/RECIPE.md`。

---

## R17-CLEAN2 指针段（新中层独立 · 2026-11-20）

> 完整交付：`test_reports/r17_clean2/{REPORT.md,GATE.json,ANALYSIS.json,evidence/**,measure/**}`。

- **bringup PASS（offset-77）**：provision（sessions 199→0）→ kernel(38900/23349) + bridge(8252/8788) + dev(5250/9410/23410) → readiness 8/8；ownership ok、preflight PASS。
- **干净重跑（clean 池）**：attempted 18（9 C2 + 9 C0）/ **valid 9 strict（5 C2 + 4 C0）** / invalid 9（不计分母）；树门 9/9（node≥10, label=2, root_busy）；稳定门修复 **live 首证**（连续 3 poll 稳定触发，无 `node=1↔10` 振荡）。
- **`D_total` p50 = 1002.5ms**（min 776.0 / max 1830.0）；C2 p50 946.4、C0 p50 1209.0。**`<300ms` 未达 = FAIL（非 PASS）**；n=9<21 为分母残差。
- **分解**：`B_render` 主导（p50 838.0）；其内部 `notify_gap`（t_main→React render_start）p50 **748.9ms** 主导，真实 React render 仅 p50 114.3ms → 佐证「产品 UI 不是根因」；消除 notify 间隙需主进程/桥改动（闸门项，未授权）。
- **不变量 9/9 PASS**（terminal=1 / root DOM flip / ids unique / commit_seq / 恒等式 abs_err=0）。
- **器械**：`probe_r17.inject_robust` 注入硬化（Enter 吞键回退 send 点击；变更档 `.trae/documents/20261120_模块0_R17CLEAN2注入硬化.md`），分类判据红先证 `all_pass=true`。
- **清场 PASS**：residue=[]；本实例 5 口 FREE；共享 8770/23336/23333/8779 与 offset-59 未变。task_id=null（人类直接派单，无 task 工具拉起）。

## R17-NOTIFY-FIX 指针段（新中层独立 · 2026-11-20）

> 完整交付：`test_reports/r17_notify/{REPORT.md,GATE.json,ANALYSIS.json,analysis_L1.md,measure/**}`；变更档 `.trae/documents/20261120_模块0_R17NOTIFY终端事件合帧.md`。

- **定位**：`notify_gap` 749ms 中 S1（主进程 emit→renderer 首次处理）占 89.2%（p50 668.3）；S2 0.1ms / S3 11.2ms ⇒ 不是 store/优先级。S1 内部 = 前序 sibling 串行整树 commit（每周期 140–352ms，`label_end→label_layout` p50 171ms）+ pre/post 缝；root 恒排最后。
- **修复（最小）**：终态窗口事件同帧合并派发（`terminalEventQueue.ts` 新增）+ root record 同步 flush + root 优先派序；`__eureka_terminal_event_batch=false` 回退。事实/registry/父块语义不变。
- **数据**：A 臂 3 例（仅延迟合并）notify 900.9/903.3/998.1（反而更差：root 被排队 sibling 压后）→ 加 root 同步 flush；**最终修复 nf-007-c2：notify_gap 638.1ms**（基线 p50 748.9，−110.8/−14.8%），D_total 1016.9，invariants PASS。**n=1，未确认显著**。
- **`<300ms` = FAIL**；n≥21/paired 未达：nf-008/nf-009 被 F40 **BLOCKED(resource_avail_low)**（系统 avail 5657–6271MB，外部会话 ~7.5GB），未降 6144。
- **单测**：terminalEventQueue 4/4、clusterTerminalFactsStore 7/7、useClusterTerminalFacts.r15 5/5、useClusterTreeActions(browser) 11/11、entryEvidence.r11 7/7；typecheck:web 仅既存 module12 TS6133。
- **清场**：本实例 5 口 FREE、residue=[]；stop FAIL 为外部 8770 owner 漂移（23188→13996），非本线。
- **残差主源**：剩余 ~616ms 为渲染器主线程被 sibling 终态整树 commit 阻塞（缺 send_at/ipc_recv/lag 锚，最终切分当前不可判定）。task_id=null；L1 子代理 `ses_e079c7103ffeSC92kGcF58bln6`。


## R17-HISTORICAL 指针段（新中层独立 · 2026-11-21）

> 完整交付：`test_reports/r17_historical/{REPORT.md,GATE.json,independent_verify.md,measure/**}`；独立核验叶 task_id=`ses_e02dbb239ffehy2KvoGTuzNytg`。

- **代码级四步流程 PASS**：`stop_pilot_r17.py` child-stop 臂 节点点击(:619-621) → terminate(:630-633) → modal 等待(:635-643) → confirm(:644-648) 齐备。
- **本次活测 1 样本 BLOCKED**：`hist-smoke-001` 注入成功、root 起、树 root+2（busy_n=3, DOM node=3<4），root 于 ~31s `lease_expired` → `invalid(root_idle_before_gate)`；四步未进入，无 confirm/D_total；F40 rc=1 属过程态（case_verdict=null），非产品红。
- **历史 child-stop 真实数据（一手全量扫描）**：29 样本 / 7 confirm.ok / **4 个 PASS 产出 D_total = 445.5 / 556.3 / 436.2 / 390.3 ms**；p50=**440.9**、p95=**539.7**、min=390.3。
- **<300ms 未达成**：0/4；p50 差距 ≈ +140.9ms。A_main(n=2) p50 162.3；B_render(n=2) p50 338.6（渲染段主导）。
- **n≥21 未达**（历史 n=4）；本次新有效样本 0。
- **正式 MDLT BLOCKED(recipe_unregistered)**：`r17_dtotal_child_stop` 未注册。
- **解锁（未执行，需人类授权）**：以 `EUREKA_LEASE_TTL_MS=180000` 重启隔离核 23349（15:52 重启后丢了长租约），再按 ≤112s/案、≤300s/轮分批取 n≥21。
- **清场**：无孤儿探针；共享核23336/桥8770/HSG8779 未重启；offset-59 未触碰。**GATE=BLOCKED**。
