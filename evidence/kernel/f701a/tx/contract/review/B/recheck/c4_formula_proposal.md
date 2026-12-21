# R3 · C-4 对账公式修正（可直接替换 `alignment_existing_termination_contracts.md §三 C-4`）

> 结论：现 C-4 公式**不成立**（迟到后代被误判越界、`resolved\cancelled` 常态被强制归因、id 空间未钉）。
> 下面给一段**可直接整段替换**的文本；替换后 C-4 判定从「必然假红」变为「三态可判（OK / FAIL / UNDECIDABLE）」。
> 本文件只提提案，不改既有文档。

---

## 可直接替换正文（复制以下整块）

### C-4′ `affectedSessionIds`（K）↔ `scope_snapshot.resolved_targets`（R）对账

**层级前提**：`KernelAbortResponse.affectedSessionIds` 是**核 abort 实际取消的运行中集合**（核 `ses_*`，不是受理回执复述）；
`scope_snapshot.resolved_targets` 是 **accepted 时按 `tree_version` 解析的意图快照**（核 `ses_*`）；
`TerminalRecord.affected[]` 是 **cherry 会话投影**（`session_*`）。
三者**不是同一集合**，对账前必须先做 id 归一，且必须区分「意图集」「运行时仍在跑的意图子集」「迟到后代」。

**符号与来源（全部先归一到核 `ses_*`）**：

| 符号 | 含义 | 来源 | 现状 |
|---|---|---|---|
| `R` | accepted 时的意图目标集 | `scope_snapshot.resolved_targets` | 已有 |
| `R_run` | `R` 中 accepted 时**仍在运行、可被取消**的子集 | `scope_snapshot.running_at_accept`（**需新增**；在 accepted 时与 `tree_version` 同批快照） | **缺失** |
| `K` | 实际取消的运行中集合 | `KernelAbortResponse.affectedSessionIds` | 已有 |
| `L` | accepted 后新出现、被级联取消的迟到后代 | `cascade_report.late_targets` | 已有（`TerminalTransaction.cascade_report.late_targets`） |
| `F` / `M` | 已显式归因的失败 / 缺失目标 | `cascade_report.failed` / `cascade_report.missing` | 已有 |
| `A` | cherry 投影受影响会话 | `TerminalRecord.affected[]`（`session_*`） | 已有 |
| `K_cherry` | `K` 映射到 cherry id 的结果 | `K` → 既有 kernel↔cherry 映射 | 已有映射能力 |

**判定（三态，不得把 UNDECIDABLE 写成 OK/FAIL）**：

```text
前置：R_run 与 L 可取得（R_run 缺失 ⇒ 整体 UNDECIDABLE，必须先补快照字段）

越界 FAIL   ⇔ K \ (R ∪ L) ≠ ∅
               # 实际取消了既不在意图集、也不是合法迟到后代 —— 真越界

漏停 FAIL   ⇔ R_run \ (K ∪ F ∪ M) ≠ ∅
               # accept 时仍在跑的意图目标，既未被取消、也未被显式归因

非异常（不得判 FAIL）：
  • R \ K 中的成员属于「accept 时已 idle/已 terminal / 目标自身空闲」→ no-op，正常
  • K \ R 非空但 ⊆ L → 合法迟到后代继承，正常
  • 目标自身 idle 时不在 K 内 → 正常

投影一致性（cherry 空间，独立于上面两式）：
  • A == unique(affectedRuns[].sessionId)                     （运行期断言，schema 不可表达）
  • kernelOnlySessionIds == K_cherry \ A                      （无 cherry 映射的核 id 面）
  • cascade[] 恰好覆盖 affectedRuns[] 中有 cherry id 的后代     （按 (sessionId,runId)）
```

**反例（用于契约测试，全部用核 `ses_*` 空间）**：

| # | 场景 | R | R_run | K | L | F/M | 旧 C-4 判定 | C-4′ 判定 |
|---|---|---|---|---|---|---|---|---|
| E1 | 迟到后代合法继承 | {root, childA} | {root, childA} | {root, childA, childB} | {childB} | ∅ | ❌ 误判越界（`K\R={childB}`） | ✅ OK（`K\(R∪L)=∅`） |
| E2 | 意图集含空闲目标 | {root, childIdle} | {root} | {root} | ∅ | ∅ | ❌ 假红（要求 `childIdle` 归因） | ✅ OK（`R\K` 属 no-op） |
| E3 | 真越界 | {root, childA} | {root, childA} | {root, childA, childX} | ∅ | ∅ | ✅ FAIL | ✅ FAIL（`K\(R∪L)={childX}`） |
| E4 | 真漏停 | {root, childA} | {root, childA} | {root} | ∅ | ∅ | ⚠️ 可能漏（若只看 K\R） | ✅ FAIL（`R_run\(K∪F∪M)={childA}`） |
| E5 | id 空间陷阱 | R=`ses_*` | — | K=`ses_*`，A=`session_*` | — | — | ❌ 直接比 `K` 与 `A` 必假红 | ✅ 先归一/映射再比 |
| E6 | R_run 缺失 | {root, childA} | **不可得** | {root} | ∅ | ∅ | ❌ 可能误判漏停 | ⛔ UNDECIDABLE（先补 `running_at_accept`） |

**落地要求（二选一，V2/V3 裁）**：

1. **推荐**：`scope_snapshot` 新增 `running_at_accept: string[]`（核 `ses_*`，accepted 时与 `resolved_targets` 同批快照；
   `LateTargets` 沿用 `cascade_report.late_targets`）。有了它，C-4′ 全量可判。
2. 若暂不加快照字段：对账**只能判到 `K \ (R ∪ L)` 越界**；漏停维度标 `UNDECIDABLE`，
   不得以「`resolved \ cancelled` 非空」代替漏停判定（那是常态，会假红）。

> 注：比较顺序一律用 `seq`/`fencing_token`，不得用 wall clock 比因果（TX §4.7 时钟纪律）。

---

## 为什么旧公式错（给裁决者的一句话）

旧式把「意图快照 R」与「实际取消 K」当成同一集合，且忽视迟到后代与空闲成员：
`cancelled ∩ ¬resolved ≠ ∅` 会把**合法迟到后代**判越界；`resolved \ cancelled` 在**任何含空闲成员**的 scope 上非空，
强制归因 → 恒假红；同时未钉 `ses_*` / `session_*` → 跨层比较必错。C-4′ 用 `R_run` 与 `L` 把这两个自由度显式化，
并把「不可判」单列，避免把常态当缺陷、把缺陷当常态。
