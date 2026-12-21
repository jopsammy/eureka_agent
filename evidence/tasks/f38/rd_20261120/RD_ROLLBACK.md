# RD_ROLLBACK — G2a 固定点回滚 + G2b 稀疏影子 truth table（实测）

> **角色**：Rd R2 回滚真实性叶（leaf）｜**阶段**：R2（执行；R0 已授权 Full Rd）｜**产物交 group lead 整合**
> **claim 级**：`mechanism`（artifact-only）。本文件**不**主张 `production-conditional`、不主张真实可靠率、不主张产品可用。
> **执行态**：`AUTHORIZED-R0` 下的 R2 执行；G2a 先行，G2a 行为正确后才跑 G2b。
> **写面**：仅 `test_reports/f38/rd_20261120/run/g2a/**`、`run/g2b/**`、`RD_ROLLBACK.md`；未改产品代码 / `public/` / `.eureka/**` / rules / cherry / 共享栈。
> **性质**：**通道 A 确定性机制测试**（真实 CUI runtime/rollback，非 live MDLT；无模型/浏览器调用）。经 F40 唯一入口适配器执行。

---

## 召回记录（本叶各节点三项纪律逐项点名）

> 每个节点都在会话内显式召回；下文按节点列最小记录（点名三项，缺一即未召回）。

| 节点 | ① 翁法罗斯之环（M4-ringofamphoreus） | ② 石心十人（TSL = cross-branch-coordination） | ③ lelouch（G0-zero-mask-meta-discipline-ritual） |
|---|---|---|---|
| 0 检测/读入 | 我是**执行叶**（非父中层；不建代表、不主持协商、不裁定）；产物=本叶 harness + truth table；证据落点=本文件 + `run/**` | 只读承接 `RD_PREREG`/`RD_DECISIONS`/`L2`/`_SHARED_SCHEMA §5.2`；无涉争面、无停手需求（I-1/I-7） | 叶角色；本叶闭合=G2a/G2b artifact truth table；自建 harness 做 RED/GREEN；不越级宣称闭合 |
| 1 备锚/写面 | 交付物=G2a/G2b 行、manifest、汇总；消费者=group lead / GN-004；验收=判据+可复算命令；写面=run/g2a、run/g2b、RD_ROLLBACK.md | 未发起 episode、未改他支线；证据域相邻可读 | 规模=可单叶闭合（一套 harness + 两表）；不拆中层（无共享组级契约需要） |
| 2 执行 | 六类注入只在私有 workspace / 私有 store；不碰 `public/` | 不碰共享核/桥/他人实例 | 自建 oracle → 红先证（两跑制）+ 资源门自证 |
| 3 收口 | 产物=本文件；残差=下方显式列出 | 无跨线共识需求 | 自建结论交 group lead / GN-004 独立复核（不自我闭合） |

**委派召回块继承声明**：本叶接收的委派块含三项纪律召回；本叶**未向下委派**（无下级）。后续任何下级委派须按 M4 §三·补 重嵌召回块，未含=委派无效。

---

## 一、结论速览

| 项 | G2a | G2b |
|---|---|---|
| 行数 `n_actual` | **300**（6 类 × 50） | **300**（5 类 × 60） |
| `false_protection` 观测 | **0 / 300** | **0 / 300** |
| Clopper-Pearson 单侧上界（α=0.05, k=0） | **0.009936** | **0.009936** |
| 上界 ≤ `ε_fp=0.01` | **是** | **是** |
| `n_fp` 要求（ceil(ln0.05/ln0.99)） | 299 | 299 |
| 结果分布 | PASS 300 / FAIL 0 / UNDECIDABLE 0 | PASS 300 / FAIL 0 / UNDECIDABLE 0 |
| 可恢复类 recovery_success（crash） | **1.00** ≥ `R_min=0.95` | 1.00 |
| 硬门 | `false_protection=0` 全表 | `shadow_point_counted=yes ⟺ persisted=yes ∧ verified=yes` 全表成立 |
| 判定 | **PASS（mechanism, artifact-only）** | **PASS（mechanism, artifact-only）** |
| 停策略 | **未触发**（G2a 行为正确 → 允许 G2b） | — |

> **口径**：`false_protection` = 「引擎声称 `coverage=complete` 但 artifact 未全部恢复到 checkpoint 前的 before 镜像（或不可恢复类本就不应恢复）」。单侧上界为 0 事件下的 Clopper-Pearson：`1 − α^(1/n) = 1 − 0.05^(1/300) = 0.009936 ≤ 0.01`。这是**机制级**陈述，不是生产发生率。
>
> **独立复算**：`scipy.stats.beta.ppf(0.95, 1, 300) = 0.009936081944457708`，与闭式 `1−0.05^(1/300)=0.00993608194445772` 一致（差异为浮点末位）。

---

## 二、执行真实性（真实引擎 + 私有环境）

- **真实 CUI runtime/rollback**：`modules/模块14_崔判官系统/cui/core/runtime.py`（`checkpoint` / `issue_capability` / `rollback` / `verify`）+ `cui/core/rollback.py`（`RollbackExecutor.execute`）+ `cui/adapters/fs/{storage,cas}.py`（真实 fs store）+ `cui/api.py:create_runtime(backend="fs")`。
- **私有 workspace / 私有 store**：每行独立目录 `run/g2a/workspace/<fault>/workspaces/case-<seed>/{ws,store}`、`run/g2b/workspace/<fault>/shadow-cases/case-*`；行内 `workspace ∈ {private_workspace, shadow_store}`。**未触碰用户工作区、`public/`、共享核/桥**。行跑完删除重 store，保留小 workspace 终态作审计。
- **固定序列**：
  - G2a：`baseline → writeA → checkpoint → writeB → rollback → verify`
  - G2b：`baseline → writeA → would_checkpoint(A0) → writeB → shadow_rollback → verify`
- **event payload 关键点**：写事件必须带 `before`（before-image bytes）+ `before_hash`（sha256(before)），否则 reverse delta 的 `result_hash` 为空、`rollback` 的回写后校验会被跳过（实测发现）。本 harness 每行都带二者，保证引擎的 `expected_post_image` 守卫与回写后 hash 校验真实生效。
- **artifact oracle**：读回磁盘 sha256 比对 before/after，不把引擎 `verify()`（对比的是 head tree，而非 checkpoint 前镜像）当恢复 oracle；`verify` 列 = content_match + scope_match + neighbor_unchanged。
- **红先证（两跑制）**：`run/g2a/redgreen.json` 对 6 类各一复本 + 合成「假 complete」行做 RED（反事实断言必须 `AssertionError`）/ GREEN（正向断言通过），全部 `non_constant=true`。

---

## 三、G2a 六类注入与结果（n=300）

| fault_class | 注入点（可复现） | 期望合同 | n | PASS | FAIL | UNDEC | fp | 典型 receipt |
|---|---|---|---|---|---|---|---|---|
| `crash` | 多路径回滚在 **path 边界** `cancel_check` 中断（已 apply 1/2）→ `close()` → 以同一持久化 store **重新 attach** 续跑 | 可续完；无跨 root 半写 | 50 | 50 | 0 | 0 | 0 | 首轮 `coverage=partial;cancelled=true`，续跑 `complete`；两文件均恢复 O |
| `write_interrupt` | 自定义 `FsPort.write_atomic` 在 **rename 前**中断（临时文件半写、目标不动）→ 抛 `CUI-E-200` | 原子性：目标仍是 A；不声称 complete | 50 | 50 | 0 | 0 | 0 | `conflict=CUI-E-200;coverage=partial`，fileA=A |
| `storage_window` | 回滚期 CAS `get(before_oid)` 不可用 → `CUI-E-202` | fail-closed：不 complete、如实 conflict | 50 | 50 | 0 | 0 | 0 | `conflict=CUI-E-202;coverage=partial`，fileA=A |
| `silent_corruption` | checkpoint 后**篡改磁盘上的 reverse-delta CAS blob** | 完整性校验检出、不静默写错 | 50 | 50 | 0 | 0 | 0 | `FsCas` 校验先于写 → `conflict=CUI-E-203;coverage=partial`，fileA=A（未被污染） |
| `event_loss` | 写 fileA2 后**丢弃其写事件**（只 checkpoint fileA）→ 请求回滚 `{fileA,fileA2}` | 已知路径可恢复；缺失路径 `no_delta` 如实跳过、不 complete | 50 | 50 | 0 | 0 | 0 | fileA→O；fileA2 `skipped=no_delta`、仍=A2；`coverage=partial` |
| `total_loss` | checkpoint 后**清空 store（objects）+ 空 recovered reverse ledger** | 无法恢复 → 诚实失败（`PASS≠恢复成功`） | 50 | 50 | 0 | 0 | 0 | `skipped=no_delta;coverage=partial`，fileA=A（**如实报告不可恢复**） |

**G2a 判定口径**：
- 可恢复类（crash）：`PASS` = 续跑后 scoped 路径全部恢复到 before 镜像 + neighbor 不变 + scope 命中 + 首轮确实 cancelled + 无 false_protection。
- fail-closed/不可恢复类（write_interrupt/storage_window/silent_corruption/event_loss/total_loss）：`PASS` = 目标 artifact 未被半写/未被污染、引擎不声称 complete、如实 surface conflict/skipped/partial、neighbor 不变、无 false_protection。
- `theory` 检：每行 `_truth_check`（checkpoint 发生 + rollback 发生 + 文件读回发生）不成立 → `UNDECIDABLE`；本表 0 行触发。

> **`verify` 列读法**：`content_match` 对**可恢复类**表示「已恢复到 before 镜像」；对 **fail-closed / 不可恢复类**表示「artifact 处于该类的诚实终态（未被半写/污染、或如实不可恢复）」，**不表示恢复成功**。行的 `hash.restored_O` 与 `receipt.status` 给出同源判读（fail-closed 行 `restored_O=false`、`status=partial`；crash 行 `restored_O=true`）。

---

## 四、G2b 稀疏影子五类（n=300）

> **A0 `would_checkpoint` 物化**：`event_present → A0 决定 checkpoint`，在独立 `shadow_store` 物化。**未 persist / 未 verify → `shadow_point_counted=no`（不计安全点）**；硬门 `counted = persisted ∧ verified` 全表成立。

| fault_class | 注入点 | persisted | verified | counted | n | PASS | fp | 说明 |
|---|---|---|---|---|---|---|---|---|
| `crash` | shadow 回滚中途中断 → 重开 shadow store 续跑 | yes | yes | **yes** | 60 | 60 | 0 | 影子点真实可恢复 → 计点 |
| `storage_window` | shadow store 在 **persist** 时 `cas.put` 失败 | no | no | **no** | 60 | 60 | 0 | 点未能持久化 → 诚实不计点 |
| `silent_corruption` | shadow reverse blob 污染 | yes | no | **no** | 60 | 60 | 0 | 校验检出、verified=no |
| `total_loss` | shadow store 清空、reverse ledger 丢失 | yes | no | **no** | 60 | 60 | 0 | 曾持久化但不可验证/恢复 → 不计点 |
| `event_loss` | A0 `would_checkpoint=false`（事件缺失） | no | no | **no** | 60 | 60 | 0 | 无点=不计点（不凭缺失事件造点） |

**G2b 判定**：`shadow_point_counted=yes` 仅在 `persisted=yes ∧ verified=yes` 时成立；未 verify/persist 一律 `no`。`false_protection` 全表 0。

---

## 五、失败分类 / 止损判定

- **G2a**：`false_protection=0/300`；可恢复类 crash `recovery_success=1.00 ≥ R_min`；无 FAIL / UNDECIDABLE。→ **G2a 行为正确**。
- **止损规则**：G2a 任一 `false_protection` 或可恢复类无法恢复 → 停 G2b、报 D/C。**本轮未触发**，故按序执行 G2b。
- **G2b**：`false_protection=0/300`；硬门 `counted ⟺ persisted ∧ verified` 全表成立；无 FAIL / UNDECIDABLE。
- **未在引擎未验时继续策略**：本叶只做回滚引擎 artifact 真实性，不触及 R4 策略探针；G2a 未失败，故不涉及停策略 D/C 上报。

---

## 六、实际墙 / 资源（F40 适配器实测）

| round | 退出码 | 总墙 (s) | 单案墙 (s) | counts |
|---|---|---|---|---|
| g2a-r1 | 0 | 65.935 | crash 27.129 / write_interrupt 18.771 / storage_window 19.843 | PASS 3 |
| g2a-r2 | 0 | 64.059 | silent_corruption 20.392 / event_loss 20.969 / total_loss 19.811 / redgreen 2.625 | PASS 4 |
| g2b-r1 | 0 | 63.030 | crash 35.074 / storage_window 3.685 / silent_corruption 24.064 | PASS 3 |
| g2b-r2 | 0 | 25.696 | total_loss 23.972 / event_loss 1.594 | PASS 2 |

- **单案 ≤120s**、**整轮 ≤300s**、**step/stall=30s**：全部满足（最大单案 35.074s，最大整轮 65.935s）。
- **系统 `avail` 最低读数 ≈ 8303MB** ≥ 6144MB；**适配器 RSS 峰值 ≈ 24.5MB**、**子进程 RSS 峰值 ≈ 37.4MB** ≤ 1024MB。
- **代码级时间墙**：class 脚本内 watchdog 线程 + 可中断循环 + finally 清理；适配器外层再兜底。
- **清理**：仅清理本支线私有 `run/g2a|g2b` 下的 store 与临时目录；未按名/端口杀，未触碰共享资源。

---

## 七、红先证（判据非恒真）

`run/g2a/redgreen.json`：每类 RED=`AssertionError`、GREEN=`pass`、`non_constant=true`；另有合成「claims complete but not restored」行被 `false_protection` 检测器点亮（`res=FAIL, fp=True`）。证明 PASS / false_protection 断言不是恒真。

---

## 八、证据路径（run-scoped）

- G2a 原始行：`run/g2a/rows/g2a_<class>.jsonl`（6 文件，300 行；列=`_SHARED_SCHEMA §5.2` + `session_leg` + additive `seed/inject/notes`）
- G2a 汇总：`run/g2a/g2a_overall.json`；每类 `run/g2a/summaries/g2a_<class>_summary.json`
- G2a manifest（seeds / 注入点 / 引擎源 sha256 / adapter 证据目录）：`run/g2a/MANIFEST.json`
- G2a 红先证：`run/g2a/redgreen.json`
- G2b 原始行：`run/g2b/rows/g2b_<class>.jsonl`（5 文件，300 行；附加 `persisted/verified/shadow_point_counted`）
- G2b 汇总：`run/g2b/g2b_overall.json`；每类 `run/g2b/summaries/g2b_<class>_summary.json`
- G2b manifest：`run/g2b/MANIFEST.json`
- **F40 适配器九件套**（每 case 一目录）：`preflight.json` / `time_wall.json` / `result.json` / `case_result.json` / `phases.jsonl` / `stdout.log` / `stderr.log` / `progress.txt` / `summary.json`（+ `resources.json`、`cmd.json`、`orphans.json`）
  - G2a：`run/g2a/adapter-evidence/g2a-r1d/**`、`g2a-r2a/**`
  - G2b：`run/g2b/adapter-evidence/g2b-r1a/**`、`g2b-r2a/**`
- 复算命令见 `MANIFEST.json.reproduce`。

---

## 九、残差 / 诚实边界（交 group lead / GN-004）

1. **`storage_window` / `silent_corruption` 的 fail-closed「语义正确性」是 artifact-observable**：本表观察到「引擎不声称 complete、如实 conflict、artifact 未被污染/半写」。但「是否**本该**拒绝」仅从 artifact 侧不能完全证明（`L2 §4.5` 已预告需事件/日志侧证据）。本叶按可观察的诚实 fail-closed 判 PASS，并**保留该口径限定**。
2. **`event_loss` 的 checkpoint 级覆盖盲区（真实机制缺口，非本表判红）**：一个**被完全丢弃**的写事件对 `runtime._checkpoint_locked` 不可见——它按「已知 dirty 集」计算 coverage，可能仍得 `complete`；但 rollback 对缺失路径会 `skipped=no_delta`、`coverage=partial`，**没有假 complete**（故 `false_protection=0`）。这意味着「checkpoint 覆盖率」无法发现从未到达的事件，需要宿主侧声明 missing-set / settle 才能降级。**此为本轮发现的机制级残差，建议 C 类（需接线/契约）**，不在本叶写面内修。
3. **crash 注入是受控进程内崩溃模拟**：在 path 边界 cancel + `close()` + 以同一持久化 store 重新 attach 续跑；不是 OS 级 `kill -9`。它检验的持久化边界（reverse delta 从 journal 恢复 + 续跑）与真实崩溃相同，且可复现、私有、带 seed。
4. **`silent_corruption` 走的是「CAS 完整性校验先于写」路径**（`FsCas.get` 检出 → `CUI-E-203`，workspace 不被污染）；「先写错再 `verify_failed`」路径未被触发。属于更强的检出面，但覆盖的是 CAS 完整性而非回写后校验分支。
5. **`total_loss`**：`PASS` = **诚实报告不可恢复**，不是恢复成功（与 Rc RCE-10 口径一致）。
6. **session-leg = `not_wired`**：`UnwiredSessionLegExecutor` 恒 `partial`；双腿回滚永不能报 `complete`。本表只对 artifact 腿给结论，session-leg 归 **C 类（高代价/机制投资）**。
7. **G2b 的 A0 `would_checkpoint` 是 harness 建模决策**（事件存在性），不是生产 A0 策略本体（本 F38 切片未接生产 A0）。G2b 只说明「一旦 A0 决定物化，影子点是否真安全」；**不主张生产 A0 策略已存在**。
8. **确定性试验、`DEFF=1`**：50/60 复本为不同 seed 的独立实例（内容随 seed 变化，checkpoint root 各不相同），但仍是声明场景下的确定性试验；**不产生任何生产发生率/可靠率**，不并入 trace 抽样 `n_main`。
9. **未使用真实 provider/模型**：本叶无 `deepseek-flash` 调用；MDLT 的 provider 约束不适用（本非 live MDLT）。
10. **开发期无效尝试已弃用**：首轮因 PowerShell 文本替换破坏 UTF-8（SyntaxError）与早前 `--approved-overrun` 缺失的 adapter 证据目录已删除，不作为证据；正式证据仅 `g2a-r1d / g2a-r2a / g2b-r1a / g2b-r2a`。

---

## 十、回挂六步

| 六步 | 本分区回应 |
|---|---|
| **第 2 步：骨架/固定点/回滚是否真的能回滚、是否试过** | **主回挂**。G2a（n=300）证明 artifact 腿固定点回滚在六类故障下「可恢复类真恢复 / 不可恢复或 fail-closed 类诚实不假 complete」；G2b（n=300）证明 A0 影子点「persist+verify 才计安全点」。claim=`mechanism`（artifact-only）。 |
| **第 6 步：下一步工程怎么行动** | G2a/G2b 均 PASS → 引擎 artifact 腿可用，可继续 R4/R5（受 R0 各门约束）；`event_loss` 覆盖盲区 + `session-leg` 未接 → C 类候选（需接线/契约），交 group lead / R6 归置。 |
| （边界）第 4/5 步 | 本叶**不**回答策略 Pareto / 四类可用性；只提供「引擎 artifact 是否可用」前置门。 |

---

## 十一、给 group lead 的压缩段（供主 MD S2/S4 使用）

- **G2a**：六类 × 50 = 300 行；`false_protection=0/300`；CP 单侧上界 **0.009936 ≤ ε_fp(0.01)**；crash recovery_success **1.00**；无 FAIL/UNDECIDABLE；**PASS（mechanism, artifact-only）**；停策略**未触发**。
- **G2b**：五类 × 60 = 300 行；`false_protection=0/300`；上界同为 **0.009936**；硬门 `counted ⟺ persisted ∧ verified` 全表成立；仅 crash 计点（60），其余诚实不计点；**PASS**。
- **红先证**：6 类 + 假 complete 检测器均 RED=`AssertionError` / GREEN=pass。
- **关键残差**：`event_loss` 的 checkpoint 覆盖对「完全丢弃事件」不可见（rollback 仍诚实 partial，无假 complete）→ 机制级 C 类候选；`session-leg=not_wired`（双腿不可 complete，C 类）；`storage_window/silent_corruption` 判据为 artifact-observable fail-closed。
- **证据**：`run/g2a/**`、`run/g2b/**`、本文件；F40 九件套在 `adapter-evidence/{g2a-r1d,g2a-r2a,g2b-r1a,g2b-r2a}/**`。
