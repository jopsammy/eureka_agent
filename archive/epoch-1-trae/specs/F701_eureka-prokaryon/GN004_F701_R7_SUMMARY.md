# GN-004 F701 R7 最终复审摘要（人类已基本批准）

- **审查器 task_id**：`ses_e3bfb5904ffeQhABzy3ThQwAT2`
- **结论**：**警示放行（CAUTION-PASS）**，无 HARD；可提呈。
- **人类裁决**：**基本批准**；委派新 subagent 清干净 SOFT，**不再跑 GN-004**；修完汇报。
- **R6 的 2 HARD**：已独立复核关闭（R5 摘要实体存在；G-V3-a 统一 F0 后）。
- **R1–R6 HARD**：无回归。

## 必清 SOFT（R7）

### 高优先
- **SOFT-1 记录/版本不一致**：`checklist.md:79` CP0 仍 v4-r5；`tasks.md:6` 仍 R1..R5；`spec.md:595` 仍 R1–R5；与 `note.md:219` 声称 v4-r6/R1–R6 不一致。→ 统一 **v4-r7 / R1–R7**；CP0a 改「R7 警示放行 → [V] 基本批准 → SOFT 清理（v4-r7）→ Homura」。
- **SOFT-2 M3/M4 字段**：`relative_threshold` 限定到 `A_main_kernel`/`throughput_queue`/`aep_scale_events`/`aep_migration`；M3/M4 允许 `None`；统一 `mem_threshold[N]`；补 M2 队列面不可观测时 `BLOCKED/undecidable` 分支；`checklist:330` SP-05 改「有条件」或「通过（字段收口后）」。
- **SOFT-10 E-TREAT 漏 FC-26**：`tasks.md:63/65`、`topology.md:410` 补 `FC-26`；或明确 FC-26 由 `A{n}-EXEC`+`G-AEP` 独立承载并从 `checklist.md:44` 的 E-TREAT 承载移除；同步 SP-03 自检。

### 中/低
- **SOFT-7**：`spec.md` §二十一 补 H-8（V3 两门）/H-9（M2 双面），或显式指针到 `note §十三`。
- **SOFT-8**：J11 改「**禁 process-per-agent 作为默认执行面**；有界隔离层例外走 V4 + 资源-收益证明」，与 H-3/§7.2 对齐。
- **SOFT-9**：`topology.md:543`、`tasks.md:304`、`checklist.md:469` 的字面 `\n` 换真实换行；复扫 `badctrl=0 / loneCR=0 / tabs=0`。
- **SOFT-11**：VERDICT 区分「回链（provenance）」与「判定输入（judged inputs）」；`manifest_backlink.primary/.secondary_aep` 只作回链，`inputs_judged` 只 M1–M4。
- **SOFT-12**：`note.md:68` 加限定「FC-28 判定机制可复算；`run_0/verdict.json` 未产生，FC-28 仍未闭合」。
- **SOFT-13**：`tasks.md` §十/§十二 补 FC-24（双通道）/FC-25（禁区+时间墙）指针。
- **SOFT-14**：GN-REVIEW 加「FC-26 五不变量最终复核」。
- **SOFT-15**：E0 序列补 `G-ROUND-GO` 箭头：`… VERDICT → G-ROUND-GO → F0`。
- **SOFT-16**：`W`/`W_ms` 统一为 `prereg.load.W_ms`。
- **SOFT-17**：SP-08 标签统一为「R7 复算」或「R5 发现、R7 复算」。

## 清理纪律
- 只改五件 + note；不写产品代码/`public/`/核。
- 版本统一 **v4-r7**；记录 R1–R7；三值仍「未闭合（待 [V]/Homura）」。
- 修完自检：字节扫描（badctrl/loneCR/tabs = 0）、`spec §4.2` ↔ `checklist §4.2` 逐字一致、FC 计数 29、MIS 6/5 口径、无 `baseline_fingerprint` 现行引用、无字面 `\n`。
- **不跑 GN-004**；完成后汇报变更 + 自检结果 + 仍需人类 [V]/Homura 的项。
