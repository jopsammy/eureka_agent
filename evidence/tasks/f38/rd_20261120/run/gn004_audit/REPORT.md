# GN-004 独立观察报告 — Rd（M4-RD-20261120）最终报告与关键证据

> **角色**：GN-004 独立观察者（咨询相位）。**不授权、不闭合、不发放「通过」**；只指出硬阻断 / 软阻断 / 偏差 / 证据不一致。**未修改任何被审产物**。
> **本节点召回**：显式召回 `G0-zero-mask-meta-discipline-ritual`（Zero / lelouch）；按独立观察相位执行，不替代人类裁决。
> **审查时间**：2026-11-23｜**审查对象**：`RD_REPORT.md`（R5/R6 人类主报告）+ `RD_CLASSIFY.md` / `RD_ACTION.md` / `RD_EVIDENCE_INDEX.md` + 其引用的原始证据。

---

## 一、审查对象（六字段 1）

- 阶段：Rd（R0–R6）**执行后收口**：R5 分类（`RD_CLASSIFY.md`）、R6 行动（`RD_ACTION.md`）、人类主报告（`RD_REPORT.md`）、证据索引（`RD_EVIDENCE_INDEX.md`）。
- 基线/判据源：`RD_FULL_PLAN.md §S2.2/§S2.3/§S7.1/§S7.3/§S8/§S9`（G1/G5 定义与 A/B/C/D/U 条件）。
- 上游产物：`RD_PREREG.md`、`RD_DECISIONS.md`、`RD_TRACE_SCHEMA.md`、`RD_WIRING.md`、`RD_ROLLBACK.md`、`RD_THEORY.md`、`RD_POLICY.md`、`run/**`。

## 二、读取实体（六字段 2）（独立读取，非摘要）

**文档原文**：`RD_REPORT.md`、`RD_CLASSIFY.md`、`RD_ACTION.md`、`RD_PREREG.md`、`RD_DECISIONS.md`、`RD_WIRING.md`、`RD_ROLLBACK.md`、`RD_THEORY.md`（含 §9）、`RD_POLICY.md`、`RD_EVIDENCE_INDEX.md`、`RD_FULL_PLAN.md`（§S0/§S2/§S7–§S9/§S11/§S13）、`run/g2a/audit/AUDIT_REPORT.md`。

**原始证据（逐项复核/复算）**：

- `run/trace/run-20261123T060839Z-rdb0-bd4cf2/{trace.jsonl, g1_metrics.json, run_manifest.json}`；`run/trace/run-20261123T065654Z-rdb0-targeted-89b34a/{trace.jsonl, g1_metrics.json, run_manifest.json, f40/*/pilot_report.json, f40/*/cmd.json}`。
- `run/g2a/g2a_overall.json`、`run/g2b/g2b_overall.json`、`run/g2a/rows/g2a_*.jsonl`（300 行）、`run/g2b/rows/g2b_*.jsonl`（300 行）。
- `run/g2a/audit/{audit_summary.json, spotcheck_result.json, recompute_audit.py, spotcheck_rerun.py, probe_checkpoint_coverage.py}`。
- `rc_20261119/{RC_OFFLINE.json, RC_REPORT.md, RC_ALIGN.md, offline/sim/features_offline.jsonl}`。
- 代码事实：`run/trace/g1_metrics.py`（KS 实现、窗口聚合、core 逻辑）、`run/trace/trace_collector.py:517-522`、`modules/模块14_崔判官系统/cui/core/coverage.py:34-57`、`cui/producer.py:17-20`、`cui_calibration.py:570-575`。
- 运行态旁证：`consent/consent_record.json`；`modules/模块14_崔判官系统` 下 `.py` 最新 mtime（2026-11-20 12:24，11-23 无改动）。

> 未接受执行者摘要替代原文；未读取到的项已列入 §七「未独立验证项」。

## 三、结论等级（六字段 4）

**不阻断（HARD = 0）；但存在 2 项高优先级偏差 + 5 项软阻断/观察项。** 进入 PKG-U（唯一行动）与交付人类前，应先修正/裁定 §四、§五 中标「高」的项。GN-004 不发放「通过」。

判定依据摘要：claim 级别未见越级；抽查的关键数字（G2a/G2b、R1 两轮、Rc 对照）与原始证据逐项一致；但 **R3 回填后的跨文档状态不一致** 与 **G1 仪器 KS 实现错误** 是两份必须显式登记的偏差。

---

## 四、硬阻断（HARD）

**无。**

未发现「假闭合确认」「绕过预定义闭合信号」「缺失强制结构且未登记」到足以判 HARD 的程度。理由：

1. **无假闭合**：`RD_REPORT.md:4/93`、`RD_CLASSIFY.md:7`、`RD_ACTION.md:4` 均明写不宣称闭合、不自动执行；G2a/G2b 标注 `mechanism (artifact-only)`；G1 标 `NOT_ALIGNABLE`；claim 封顶 `model-conditional`。
2. **无绕过闭合信号**：`RD_FULL_PLAN §S2.3` 的 G1 定义被 G1 仪器实现（`g1_metrics.py:250-264` 以 `core=(tools_per_turn, checkpoint_bytes)` 判总体），未发现「用单指标 ALIGNED 冒充 G1 过」的结论性使用（`RD_POLICY.md:228` 明确禁止）。
3. **G2a/G2b 的 PASS 可独立复算**：我从 `rows/*.jsonl` 独立重算得 G2a 300/300、`false_protection=0`；G2b 300/300、`false_protection=0`、`counted_yes=60`（仅 crash），与 overall/audit 一致。

> 说明：HARD=0 不等于「无问题」；下述偏差中 DEV-1/DEV-2 若不修正，会在 PKG-U 或人类阅读时造成实质性误导。

---

## 五、软阻断（SOFT）/ 观察项

> 说明：以下不是 SB-A/B/C 的「方向漂移 / 假闭合 / 批量模板化」三类硬触发，而是**证据独立性、可追溯性、判据预定义**层面的软风险。

**SOFT-1（中）G2b 硬门「部分同义反复」未上送主报告。**
- 原文：`AUDIT_REPORT.md:112`「`verified` 已蕴含 `persisted`，故 invariant 在构造上部分同义反复；其语义内容（未真实恢复即不计安全点）仍成立」；`audit_summary.json` `g2b.recompute.invariant_note` 同义。
- 报告：`RD_REPORT.md:36/50` 将「`counted⟺persisted∧verified` 违规 0」列为**已证实**，未带该限定；`RD_REPORT §四-6` 只提「G2b 的 A0 是 harness 建模」，未提同义反复。
- 影响：不推翻 G2b PASS，但「硬门未被违反」的证据强度被高估。建议主报告补一句限定。

**SOFT-2（中）R0 授权与 consent 的可独立验证性不足。**
- 原文：`RD_PREREG.md:25-39`（「人类 R0 逐字」引文）、`consent/consent_record.json`（`granted_at 2026-11-20`）。
- 事实：两者均由执行侧落盘；在本地 `modules/模块3_控制面闸门/data/submission_events.jsonl` 与 `modules/模块1_治理事件日志/data/events.jsonl` 中检索 `rd_20261120|M4-RD|consent-rd-20261120` **未见**对应治理事务记录；未发现人类签字/独立快照。
- 判定：**当前不可判定**（只能确认「记录存在且采集前已落盘」，不能独立确认「人类确已授予」）。若人类确认未授予，则升级为 HARD（无 consent 采集）。建议主线程在 closeout 时向人类复核一次。

**SOFT-3（中）执行叶 `task_id` 台账缺失。**
- 原文：`RD_EVIDENCE_INDEX.md:179`「执行叶 R1/R2/R3/R4/R5/R6 … 当前不可判定（产物未登记）… 无法从产物取得，不臆造」。
- 规则：`rules-7-a §四` 要求 `task_id` 由拉起方从 task 工具结果逐字回填；`RD_FULL_PLAN §S13` 仅登记了规划叶 L1–L5 与 GN-004。
- 判定：已「注明缺失及原因」，属合规性边缘；但「R2 独立审计」的**身份隔离**因此无法从台账独立证明（其结果我已用独立复算验证，见 §六）。

**SOFT-4（中）G1 判定阈值未在 R0 预注册 + 小样本。**
- 原文：`RD_WIRING.md:159` 定义 `ALIGNED = KS p≥0.05 且中位比∈[0.70,1.43]`；`g1_metrics.py` 内含 `ks_alpha=0.05`、`median_ratio_band=[0.70,1.43]`。
- 事实：`RD_PREREG.md` 未出现该阈值（仅 G1 的定性 Go）；`g1_metrics.py` mtime 14:48:30，晚于 run1 采集完成（reuse B 于 14:46:13 完成），属**结果后定义**。
- 判定：对**负结论**无影响（checkpoint_bytes 在任何合理阈值下都不对齐）；但「run1 tools_per_turn ALIGNED」这一正向子结论的判据不是预注册的，且 n=29 的 KS 检验功效低。建议标注或改为「观测到中位数为 7.0，未作预注册显著性判定」。

**SOFT-5（低-中）18 次成功写的最终磁盘证据被覆盖。**
- 原文：`run/trace/run-20261123T065654Z-rdb0-targeted-89b34a/run_manifest.json` `write_verification.final_disk_note`「最终 `sandbox/undo_turn_e2e/rd_trace/` 只保留 6 个被排除 round3 的文件（文件名复用）」；`RD_WIRING.md:252` 同义。
- 事实：round1/round2 的 `pilot_report.json` 有 6/6 `exists/size` 即时核验（我读取确认：round1 36/36/39/39/14/14，round2 11/11/14/14/14/14），trace 有 18 条 `tool.reversible=true` + `write.bytes_logical>0` + 12 条 `checkpoint.emitted=true`。
- 判定：claim 有证据，但**最终文件系统状态不可复核**（被 round3 同名文件覆盖）。主报告未提该残差（RD_WIRING/ manifest 已提）。建议在 REPORT §四 列入。

**SOFT-6（低）`event_loss` checkpoint 读 `complete` 的探针输出未落盘。**
- 原文：`AUDIT_REPORT.md:123`「独立探针实测：event_loss 的 checkpoint 自身 `coverage=complete`」；`probe_checkpoint_coverage.py` 只 `print` JSON，未写结果文件。
- 事实：我按代码读 `cui/core/coverage.py:34-57`，`classify_coverage` 对「完全未到达的事件」不可见（`dirty`/`q_event` 均无该路径）→ 该机制成立；但我**未重跑探针**（探针会写 `audit/_ws_probe`，超出本审查允许写面）。
- 判定：机制结论有代码支撑；「实测输出」当前不可从产物复核。建议补落 `probe_result.json`。

**SOFT-7（低）「机制已证实」的表述边界。**
- 原文：`RD_REPORT.md:83`「Rd 证明了『回滚引擎在 artifact 层是真的能回滚、且没有假 complete』（机制已证实）」。
- 事实：限定词「artifact 层」在句内；`§四-6` 列了 crash 进程内模拟、storage/silent artifact-only、total_loss 诚实失败。故不构成越级，但「机制已证实」单独摘出易被误读为「引擎整体已证」。建议保持限定词不可省略。

---

## 六、偏差（DEVIATION）

### DEV-1（高）R3 回填后跨文档状态不一致（正是本任务点名的检查项）

**事实**：`RD_THEORY.md` 已于 2026-11-23 15:32 回填 §9：
- `RD_THEORY.md:28`「【回填更新 2026-11-23，已取代本节 §1/§4 的『PENDING』快照】… 现状以 §9 回填为准」；
- `RD_THEORY.md:83` 表头「R1/R2 已产出并回填（见 §9）」；`:90-97` T1/T2/T5/T6/T7/T8 逐条有「已回填」；`:303` 计数 1/4/2/1 不变；`:306` 明写「本回填不改 … `RD_REPORT.md`」。

**但仍引用旧状态的文档**（均早于 15:32）：
- `RD_REPORT.md:77`「R3 为 code-only：`RD_THEORY` 的 `PENDING-R1/R2` 标记早于 R1/R2 产出；本轮沿用其判定分布，但**不声称 R3 已吸收 R1/R2 新证据**（见 `RD_CLASSIFY.md §6-1`）」；
- `RD_CLASSIFY.md:135`「R3 是 **code-only 版**，其 `PENDING-R1/R2` 标记相对现状已过期，且 T2/T3/T7 的 `trace_anchor` **未按 R1/R2 新证据回填**」；
- `RD_EVIDENCE_INDEX.md:204-205`「`RD_THEORY.md` … `DONE`（code-only）… R3 判定未按新证据回填」；`:240` 同义。

**判定**：这是**事实性不一致**。回填后：T2/T7 已回填（`RD_THEORY.md:91/96`）、T1/T6 已回填但仍不可判定/保留（`:90/95`）、T5/T8 已回填（`:94/97`）；「T2/T3/T7 未回填」对 T2/T7 已不成立；「不声称 R3 已吸收新证据」与 §9 明文相反。
**方向**：下游文档**低估**了 R3 的证据状态（保守方向），且 8 条判定计数未变，故**不影响分类结论**；但读者会误以为 R1/R2 证据没有被 R3 吸收。**建议**：把三处改为「§9 已回填、判定不变」或由人类确认以 `RD_THEORY §9` 为准。

### DEV-2（高）G1 仪器 `_ks_2samp` 实现错误 → 报告引用的 KS D/p 不可复现

**事实**：`run/trace/g1_metrics.py:79-102` 为自实现 KS。该实现对**离散/大量并列值**（`tools_per_turn` 为 1–17 整数）系统性高估 D：循环在 `a[i] <= b[j]` 时只推进 `i`、不推进 `j`，在并列值处把「尚未计入的 b」当作已越过，产生虚假大偏差；且尾部不计算。

**我按同一数据、正规 ECDF/`scipy.stats.ks_2samp` 复算**：

| 指标（run） | 报告/产物值 | 正确复算值 | 判定是否改变 |
|---|---|---|---|
| run1 `tools_per_turn` | D=**0.2233**, p=**0.0968**（`g1_metrics.json`；`RD_WIRING.md:163`；`RD_CLASSIFY.md:35`；`RD_THEORY.md:268`） | D=**0.0937**, p=**0.9412**（手动 ECDF 最大值亦 0.0937103） | 否（两者均 ≥0.05，仍 ALIGNED） |
| run2 `tools_per_turn` | D=**0.844**, p=**1.6979e-8**（`g1_metrics.json`；`RD_WIRING.md:258`；`RD_THEORY.md:268`） | D=**0.7144**, p=**1.079e-6** | 否（两者均 ≪0.05，仍 NOT_ALIGNABLE） |
| run2 `checkpoint_bytes` | D=1.0, p=9.34e-12 | D=1.0（复算一致） | 否 |
| run2 `write` | D=0.8946, p=1.71e-9 | D=0.8946（复算一致） | 否 |

**影响**：当前所有**结论方向**未变（G1 总 NOT_ALIGNABLE；run1 tools 仍「数值上对齐」），但**报告引用的统计量是错的**。PKG-U 会用同一仪器判定「G1 是否可对齐」，若 D 被系统性高估，可能在临界点把「可对齐」误判为「不可对齐」（或反之），直接消耗唯一一次定向 run。**建议**：修复 `_ks_2samp`（标准 ECDF + 并列值处理，或直接用成熟实现），重跑两轮 G1，回填 `RD_WIRING/RD_CLASSIFY/RD_REPORT/RD_THEORY` 的 D/p，再进入 PKG-U。

### DEV-3（中）`tools_per_turn` 的 live 分母是 window、offline 分母是 turn；T1 不可判定

**事实**：`g1_metrics.py:151` `tools = [w["tools"] for w in windows]`，分母是 **product window**；offline `features_offline.jsonl` 每行是一个模拟 **turn**（字段 `tools_per_turn`、`turn_length_s≈30.4s`），分母是 **turn**。`RD_THEORY.md:90` T1 明写「window ↔ 人类 request」**当前不可判定**（`trace_collector.py:519` 的 `request_id` 是 `(session, window_index)` 派生 token）。
**判定**：G1 的 `tools_per_turn` 对齐**以 T1 成立为前提**，而 T1 未闭合。`RD_WIRING.md:163` / `RD_CLASSIFY.md:35` / `RD_REPORT.md:38` 把它作为「ALIGNED」呈现时**未声明该口径**。数值上真实 D=0.0937（比报告更对齐），但「同量纲」并未被证明。**建议**：在 G1 判据中显式写明分母口径与「以 T1 成立为前提」，或先解 T1；否则 PKG-U 的「生产规模」对齐仍是跨量纲比较。

### DEV-4（中）报告用「五指标同轮对齐」作为 G1 不开放的理由，严于冻结判据与仪器

**事实**：`RD_FULL_PLAN.md:84`（G1 Go）=「`tools_per_turn`/`checkpoint_bytes` 核心对齐，**且** `turn_length`/`write`/`bash` 三项**可对齐或带理由显式排除并阻断 loss 人类回合量纲**」；`RD_FULL_PLAN.md:300`（SB-2）同义。仪器 `g1_metrics.py:250-264` 也以 `core=(tools,checkpoint)` 判总体（其余三项可为 `NOT_ALIGNABLE`）。
**报告**：`RD_REPORT.md:70`「**无任何一轮五指标同轮对齐**；故 `production-conditional` 不开放」；`RD_CLASSIFY.md:35`「五指标全 NOT_ALIGNABLE → G1 总 NOT_ALIGNABLE」。
**判定**：真实阻断项是 **核心 `checkpoint_bytes` 未对齐**（run1=0；run2=28B、KS 比 0.021），不是「五指标」。按冻结判据，若 core 2 对齐 + 三项带理由排除 + loss 人类回合量纲被阻断，G1 可 Go。报告的五指标口径**过严**，会让人类误以为 G1 永不可达（三项结构性不可对齐），也会与 `RD_ACTION.md:49/53`（重点 core 2）冲突。**建议**：统一为「core 2 对齐 + 3 项显式排除」，并把理由从「五指标」改为「checkpoint_bytes」。

### DEV-5（低）`RD_THEORY` 的 grep 引文「scheduler 0 命中」不准确

**事实**：`RD_THEORY.md:139/223` 写「`grep import random|random.|propensity|scheduler` 于 `cui/` **0 命中**」。实际：`import random`/`random.`/`propensity` 各 0；`scheduler` **6 命中**（`retention.py:144,306`、`runtime.py:51,360`、`__init__.py:22,32`，均为 `RetentionScheduler`，与随机 checkpoint 调度无关）。
**判定**：结论「无随机化/propensity/scheduler」成立，但引文「0 命中」不成立。建议改为「random/propensity 0 命中；scheduler 仅 RetentionScheduler（非 checkpoint 调度）」。

### DEV-6（低-中）run2 证据的脚本 provenance 未固定

**事实**：run1 `run_manifest.json.code` 记录 `pilot_driver.py` sha256 `afeb4874…` / 14425 B；当前文件 sha256 `6d171b62…` / 18071 B（mtime 15:04:34，晚于 targeted rounds 结束 15:02:46）。run2 `run_manifest.json` **无 `code` 段**，未记录 run2 使用的脚本 sha。`cmd.json` 只记 argv/pid。
**判定**：run1 的其余 4 个脚本 sha 与当前文件一致（`trace_collector` a458…、`a0_shadow` aacb…、`g1_metrics` d437…、`pilot_reuse` 33e4…）；唯 `pilot_driver.py` 在 run2 后又被修改且 run2 未留 sha，**无法从产物证明 run2 由哪一版脚本产生**。不影响 trace 数据本身，但削弱复现性。**建议**：PKG-U 前固定 harness 版本并记录 sha；补记 run2 sha 或声明不可复现。

### DEV-7（低）`RD_WIRING §6` 对「eureka 无权写 sandbox/」的表述过宽

**事实**：`RD_WIRING.md:132`「eureka agent 对 `sandbox/` 的 write 全部被治理拒绝（`path_not_allowed`，agent=eureka 无权写入）」；但 run2 向 `sandbox/undo_turn_e2e/rd_trace/` 的 18 次写全部成功（`run_manifest` run2；`pilot_report.json`）。实际拒绝是 path allowlist（`sandbox/rd_probe_*` 不在 `_WRITE_PREFIXES`），不是「eureka 不能写 sandbox」。`RD_WIRING.md:276` 已说明改为特批路径，属自相矛盾的局部表述。**建议**：改为「对 `sandbox/rd_probe_*` 的写被 path allowlist 拒绝」。

### DEV-8（低）「抽查 6/6」被表述为同时覆盖 G2a/G2b

**事实**：`RD_CLASSIFY.md:36` R2 行「均 PASS … 独立审计复算一致、**抽查 6/6 sha16 逐字一致**」；`AUDIT_REPORT.md:179` 的 6/6 抽查是 **G2a 六类 + baseline**，G2b 仅做**复算**（`audit_summary.json` g2b 无 spotcheck 段）。`RD_REPORT.md:11` 的「G2a/G2b … 抽查 6/6」同样可被读为两者。**判定**：G2b 的 300/300 与硬门已被复算（我已独立复算），但「6/6 逐字」不适用于 G2b。建议分列。

### DEV-9（低）`RD_FULL_PLAN` 的状态行仍为执行前

**事实**：`RD_FULL_PLAN.md:30`「G2a 未验 + 无产品可执行 sparse arm → U-UNDECIDABLE」；`:239` PKG-0「维持暂停 … 直至人类 R0 解冻」；`:355`「规划完成；执行仍 `BLOCKED`，等人类 R0 批准」。而 `:6` 已写 R0 AUTHORIZED，且 R1–R6 已执行。`RD_CLASSIFY.md §5` 已逐项登记与规划期的差异，故属**已披露**的基线滞后；但 `RD_FULL_PLAN` 自称「人类可读主交付」，其 `§S0/§S8/§尾部` 的状态句会误导只读该文件的人。**建议**：在状态句加「（R0 前状态，执行后见 RD_REPORT）」或更新。

### DEV-10（低）`U-BLOCKED` 的理由混入了「判据不全」与「PREREG 未要求的逐类口径」

**事实**：`RD_CLASSIFY.md:53/104` 把 U-BLOCKED 的理由列为「`n_main=PENDING-PILOT`、七阈值占位、**逐类 ε_fp 不足**、**成本门不可裁定**」。按 `RD_FULL_PLAN §S7.3`，U-BLOCKED = 前置不满足（含 n 未预注册）；「成本门不可裁定」是**判据不全**（更贴 U-UNDECIDABLE）；「逐类 ε_fp」不是 PREREG 的门（`RD_PREREG §4.2` 的 `n_fp=299` 是整表口径，`§S7.1` 只要求观测 0 + 单侧上界 ≤ ε_fp，未要求逐类）。
**判定**：U 的两形态并存本身成立（n 未预注册 → BLOCKED；coverage/q/G1/T1 不全 → UNDECIDABLE）；但把「逐类 ε_fp」当 G5 门的一部分，是**在 PREREG 之外新增了更严门槛**（`RD_POLICY.md:267` 自己说「是否要求逐类由人类 R0 定」）。建议拆分理由，并把「逐类 ε_fp」标为「人类待定，不作为当前 BLOCKED 依据」。

---

## 七、关键数字抽查（≥8 项；报告值 vs 原始值）

> 方法：trace/rows 用 Python 独立重算；Rc 用 `RC_OFFLINE.json`/`features_offline.jsonl` 复算；G1 的 KS 用正规 ECDF/scipy 复算。

| # | 项 | 报告/分类值 | 原始证据复算值 | 结论 |
|---|---|---|---|---|
| 1 | G2a 行数/类 | 300（6 类×50） | `g2a_overall.json` `n_actual=300`，per_class 各 50；rows 重算 300 | ✅ 一致 |
| 2 | G2a `false_protection` | 0/300 | rows 重算 `False` 计数 0；overall 0 | ✅ 一致 |
| 3 | G2a CP 单侧上界 | 0.009936 ≤ 0.01 | `0.009936081944457664`（k=0,n=300）；`n_fp_required=299` | ✅ 一致 |
| 4 | G2b 行数/计点 | 300（5 类×60），仅 crash 计点 60 | `g2b_overall.json` n=300、per_class 60、`counted_yes=60`；rows 重算 60 | ✅ 一致 |
| 5 | G2a crash 恢复率 | 1.00 | crash rows 50/50 `restored_O=true`、`status=complete` | ✅ 一致 |
| 6 | R1 run1 规模/写 | 12 sessions/29 windows/224 events；72 写全拒、成功 0 | trace 重算 224/12/29；`tool.kind=write` 72、`reversible=true` 0；manifest `successful_writes=0` | ✅ 一致 |
| 7 | R1 run2 规模/写 | 6/12/59；18 成功写/12 checkpoint | trace 重算 59/6/12；write 18 全 `reversible=true`；`checkpoint.emitted=true` 12 | ✅ 一致 |
| 8 | run2 `checkpoint_bytes` 中位 | 28 B（11–78 B） | trace 12 个值 [32,72,26,78,14,28,37,22,59,28,11,28] → 中位 28，min 11，max 78 | ✅ 一致 |
| 9 | run2 `tools_per_turn` | 3.5 vs 7.0 | trace 窗口工具数 [3×6,4,5×5] → 中位 3.5，mean 3.9167；offline 中位 7.0 | ✅ 一致 |
| 10 | run1 `tools_per_turn` KS | **D=0.2233, p=0.0968** | **正确 D=0.0937, p=0.9412**（报告值由 `g1_metrics.py:79-102` 的并列值缺陷产生） | ❌ **数值错误**（判定仍 ALIGNED） |
| 11 | run2 `tools_per_turn` KS | D=0.844, p=1.6979e-8 | 正确 D=0.7144, p=1.079e-6 | ❌ **数值错误**（判定仍 NOT_ALIGNABLE） |
| 12 | 逐类 `ε_fp` 上界 | 0.0582（n=50） | `1−0.05^(1/50)=0.05815` | ✅ 一致 |
| 13 | D 轴 d=1 | A0 0.8376 / A1 0.9507 / A2 0.9041 | `RC_OFFLINE.json` arms.{A0,A1,A2}.{1}.C_d = 0.8376369 / 0.9507 / 0.9041 | ✅ 一致 |
| 14 | d≥2 S0 点估计 | 0.9395 | `RC_OFFLINE.json` A0.{2}.C_d = 0.9394956（Wilson 下界 0.9202） | ✅ 一致 |
| 15 | Rc 成本 | 12476 / 14555 / 13220 B/turn | `RC_OFFLINE.json` cost.A0/A1/A2 = 12476.12297 / 14555.47679 / 13220.04645 | ✅ 一致 |
| 16 | R3 8 条计数 | 保留1/修正4/删除2/U1 | `RD_THEORY.md:303` 同；§9.5 逐条 T1–T8 同 | ✅ 一致 |
| 17 | `n_main` | PENDING-PILOT | `RD_PREREG.md:110-114`、`RD_DECISIONS.md:29/99` | ✅ 一致 |
| 18 | Wilson 下界 | A1 d=1 0.9336；A2 d=1 0.8809 | `RC_OFFLINE.json` C_wilson.low = 0.9336 / 0.8809 | ✅ 一致 |

**数字一致性结论**：除 #10/#11 的 KS 统计量（由仪器缺陷产生）外，所有抽查项与原始证据一致；**未发现编造或跨文档数字漂移**。Rc 数字均按 `model-conditional` 对照使用，未冒充 live。

---

## 八、对「当前既成类 = U、唯一行动 = U + PKG-U」的支持 / 反对

### 支持（evidence-based）

1. **A 不成立**：按 `RD_FULL_PLAN §S7.3/§S2.3`，A 需 G2a + 全部硬门 + 无需机制改动 + 仅测试 scope。实测：G2a PASS，但 **G1 未闭合（核心 `checkpoint_bytes` 不对齐）**、无 live `coverage@loss`、唯一非基线 arm（S2）`not_wired` → 硬门不全、需机制接线。**A 不成立成立**（`RD_CLASSIFY.md:49/68-69` 与证据一致）。
2. **B/C 当前不可执行**：B 的唯一候选 S2 需 A0→真 checkpoint 接线（`RD_POLICY.md:77/205`）；C 的 C-1..C-5 均未获人类 go/no-go（`RD_CLASSIFY.md:86-91`）。二者都是「条件性/投资项」，不是当前可执行步。
3. **D 无可执行动作**：D1（total_loss）与 D2（回合中点）已是**有界决定**；D3（G2a 失败）未触发（G2a PASS）。D 不提供「下一步动作」。
4. **U 是 G5 门唯一合规落点**：`n_main=PENDING-PILOT` + 七阈值占位 → G5 No-Go（`RD_FULL_PLAN §S2.2 R5`）→ 正式 A/B/C 不得发布；同时 coverage/q/G1/T1 判据不全 → U-UNDECIDABLE。两形态并存有证据。
5. **PKG-U 是计划内的「当前主包」**（`RD_FULL_PLAN §S8` PKG-U），且其子动作（生产规模定向 trace）**直接作用于唯一卡点 `checkpoint_bytes`/`tools_per_turn`**，不涉及产品改动，时间/资源受限（≤300s、RSS≤1GB、avail≥6144MB），符合「最小成本补证据」的目标。
6. **行动包字段齐备**：`RD_ACTION.md §2` 的 task/owner/dependency/write_surface/acceptance/cost/risk/fallback/evidence_refs/rd_in/rd_after 均在，且 `rd_in=是`、`rd_after=否` 与「Rd 内收口」一致。

### 反对 / 保留（不影响「唯一行动」成立，但影响其可执行质量）

1. **成功判据不自洽**：`RD_REPORT.md:70` 用「五指标同轮对齐」；`RD_ACTION.md:49/53` 用「core 2 + 其余记录理由」；`RD_FULL_PLAN §S2.3` 与 `g1_metrics.py:250-264` 用「core 2 + 3 项可排除」。三者不一致。若按报告口径，PKG-U 的「成功」几乎不可达（3 项结构性不可对齐）；若按 action/仪器口径，则可达。**在人类批准前必须统一**（DEV-4）。
2. **判分仪器有缺陷/口径未定**：`_ks_2samp` 对离散值高估 D（DEV-2）；`tools_per_turn` 的 live 分母是 window、offline 是 turn（DEV-3）。用同一仪器判定 PKG-U 的「是否对齐」，可能**误判**（尤其是临界点）。
3. **目标是模型基准而非生产分布**：1.3KB 写、7 tools/window 来自 Rc O-sim 中位数（`g1_metrics.json` offline median 1321.47/7.0），报告 §四-7 已承认「对齐也只说明与模型一致」。因此 PKG-U 的最多产出是「与声明模型一致」，不是「生产真实覆盖」。这不否定行动，但**预期收益应被限定**。
4. **`n_main` 仍是独立门**：PKG-U 明确不含 `n_main` 预注册（`RD_ACTION.md:35/51`）；即使 G1 对齐，G5 仍可能因 `n_main` 未预注册而 No-Go。因此「唯一行动」不是「一步到正式分类」，而是「G1 前的补证据」。报告 §〇-4 已如此表述，但读者需注意。
5. **时间/资源风险**：consent `expiry=2026-11-27`（距审查日 4 天）；本 episode 中共享核 `23342` 在 run1/run2 期间多次 down（`run_manifest.json` state transitions；run2 round4 `BLOCKED kernel_unreachable`）。PKG-U 的 dependency 已列「consent 有效 + 核/桥可用 + avail≥6144」，但执行窗口可能不足。
6. **「一个决定」含条件分支**：`RD_ACTION.md:38` 的停止条件包含「G1 仍 NOT_ALIGNABLE → 封顶 model-conditional」，这是一个**后果**而非并列决定，结构上可接受；但它意味着该行动的「成功/失败」两条路都已预设，人类批准时应知道**这不是一个能改变 A/B/C/D 分类的决定**，只是补证据。

**结论**：**支持「当前既成类 = U」与「唯一行动 = U + PKG-U」作为当前唯一合规路径**；但**有条件**——批准前应统一 G1 成功判据、修复 G1 仪器、声明 window/turn 口径，并确认 consent/核可用。否则这次唯一的定向 run 可能被一个**有缺陷或口径不一致的 oracle** 判定，浪费证据机会。

---

## 九、仍不可判定项（六字段 5）

1. **R0 授权与 consent 的人类来源**：只有 `RD_PREREG.md §一` + `consent_record.json`（执行侧落盘）；本地治理日志未检索到对应事务。**人类是否确已授予 Full Rd + opt-in** 当前不可独立判定（SOFT-2）。若否，升级 HARD。
2. **`event_loss` checkpoint 读 `complete` 的实测输出**：代码机制支持，`probe_checkpoint_coverage.py` 未落结果文件；我未重跑（写面受限）。**当前不可判定（有代码支撑）**。
3. **G2b 的独立抽查**：审计只对 G2a 做 6/6 抽查；G2b 仅复算（我已独立复算 300/300 + counted 60，但未做注入重跑）。**G2b 的「逐行可复现」当前不可判定**。
4. **run2 的确切脚本版本**：run2 manifest 无 code sha；`pilot_driver.py` 在 run2 后又被修改（DEV-6）。**当前不可判定**。
5. **共享核/桥未被触碰**：两 run manifest 均声明 `shared_stack_restarted/killed=false`；但这是执行侧自述，未从独立进程/日志侧复核（核状态在 run 期间多次 down/up，可能为外部原因）。**基于声明的判断**。
6. **18 次成功写的最终磁盘状态**：最终 `sandbox/undo_turn_e2e/rd_trace/` 被 round3 同名文件覆盖；仅 per-round `pilot_report` 与 trace 可证。**最终 FS 不可复核**（SOFT-5）。
7. **T1（turn↔window）与真实生产分布**：按设计不可判定；因此任何「人类回合损失」「真实覆盖」都只能是 `model-conditional`。
8. **逐类 `ε_fp` 是否必须**：PREREG 只锁整表 `n_fp=299`；逐类 `0.0582` 是**更严的追加要求**，是否作为产品门由人类裁定（DEV-10）。
9. **G1 的「Go」到底按 core 2 还是五指标**：判据源 `§S2.3` 与仪器支持 core 2 + 排除，报告用五指标；需人类明确（DEV-4）。
10. **「机制已证实」的最终边界**：artifact-only + 进程内 crash + harness A0；未覆盖真实 OS kill、生产 A0、session-leg。**超出该边界不可判定**。

---

## 十、后续动作（六字段 6）

**建议（按优先级；均需主线程/人类决定，GN-004 不代裁）**：

1. **修正/统一 R3 状态**（DEV-1）：把 `RD_REPORT.md:77`、`RD_CLASSIFY.md:135`、`RD_EVIDENCE_INDEX.md:204-205/240` 改为「`RD_THEORY.md §9` 已回填 R1/R2，8 条判定不变」；或由人类确认以 §9 为准。
2. **修复 G1 仪器并重跑**（DEV-2/DEV-3）：修 `g1_metrics._ks_2samp`（标准 ECDF/并列值），重算两轮 D/p；补声明 `tools_per_turn` 的 window/turn 分母与 T1 前提；重填 `RD_WIRING/RD_CLASSIFY/RD_REPORT/RD_THEORY` 的 D/p。
3. **统一 G1 成功判据**（DEV-4）：以 `§S2.3` + `g1_metrics.py:250-264` 为准（core 2 + 3 项显式排除），改 `RD_REPORT.md:70`/`RD_CLASSIFY.md:35` 的「五指标」表述；确保与 `RD_ACTION.md:49/53` 一致后再批 PKG-U。
4. **补主报告残差**：G2b 同义反复（SOFT-1）、最终磁盘覆盖（SOFT-5）、run2 无 code sha（DEV-6）、G2b 未抽查（DEV-8）应进 `RD_REPORT §四`。
5. **人类复核授权/consent**（SOFT-2）：由人类在 closeout 确认 R0/consent；否则不得把本 episode 作为「已授权」证据。
6. **补 task_id 台账**（SOFT-3）：按 `rules-7-a §四` 记录 R1–R6 的 `task_id`，或逐项标注「缺失 + 原因」。
7. **PKG-U 前置**：同意 DEV-2/DEV-4 修正后，再按 `RD_ACTION.md` 执行一次生产规模定向 trace；判据必须用修正后的仪器与统一口径；若仍不对齐，按 action 的停止条件封顶 `model-conditional`，不得调参凑绿。
8. **文档状态同步**（DEV-9）：`RD_FULL_PLAN §S0/§S8/尾部` 的「G2a 未验 / 执行仍 BLOCKED」加历史标注或更新。

---

## 十一、审查自身可证伪性

- 本报告的所有数字均给出复算路径：trace/rows 用 Python 独立重算；Rc 用 `RC_OFFLINE.json`/`features_offline.jsonl`；KS 用标准 ECDF + `scipy.stats.ks_2samp`；G1 仪器缺陷用同一数据复现其 `_ks_2samp` 输出（0.2233103448275862 / 0.844）。
- 未修改任何被审产物；唯一写入 = 本文件 `run/gn004_audit/REPORT.md`。
- 若后续审查者按相同实体文件复算，应得到相同结论；若认为 `_ks_2samp` 的「D」是另一种自定义统计量，需在 `g1_metrics.py` 中显式命名与论证（当前代码命名为 `_ks_2samp` 并使用 KS 渐近 p 公式，故按 KS 判）。

> **GN-004 口径**：本报告是独立观察与反馈，**不构成「人类批准」「产品可用」或「闭合」**；闭合、责任与最终裁决归主张者/人类。
