# B7 语义独立分析（B7-SEM）：12 条“永久不一致”的来源与 GN-004 可切性

> **⚠️ 历史证据说明（2026-10-28 人类裁决后追加）**：本文为 **B7 裁决前的语义分析证据**。文中出现的「人日 / 工作日 / 天 / 周」等数字**仅为当时的历史估算，已按人类 2026-10-28 裁决撤回，不得作为工程量基准、不得作为排期或承诺引用**；文中的方案倾向（如 KEEP/逐条裁决/U3 join 等）亦为裁决前备选，**现行口径以 f37 四锚（`.trae/specs/f37-b7-reconcile-overhaul/`）与 `.trae/documents/20261028_模块0_B7裁决与f37基线.md` 为准**（裁决 = G1-C + G2-A；不做 U3 join / scope / suppress）。正文不改写，保留原文以保证证据可追溯。

> 角色：B7-SEM 独立分析 subagent（只读/离线）。
> 纪律：**未启停桥/dev/核、未 build、未改产品代码/`.anchors`/`public`/`.trae/rules`/`current-note.md`；未宣称 B7 或 R9 闭合。**
> 日期：2026-10-28。证据分级：**【实证】**= 本次只读复核；**【推断】**= 由实证与源码推出；**【当前不可判定】**= 缺证据。
> 复算脚本（仓外临时目录，不改仓）：
> - `C:\Users\jopsa\AppData\Local\Temp\opencode\b7_sem_analyze.py`
> - `C:\Users\jopsa\AppData\Local\Temp\opencode\b7_sem_analyze2.py`
> - `C:\Users\jopsa\AppData\Local\Temp\opencode\b7_sem_table.py`
> - 输出：同目录 `b7_sem_out.json` / `b7_sem_out2.json` / `table12.md`；关键片段见 §10。

---

## 0. 一句话结论

**12 条不是 12 个异常，而是 12 个“锚点有非「当前不可判定」声明、U1 账本却没有锚点域肯定裁决”的声明。** 逐条数据（§2）显示：

- **6 条**在 `模块3_控制面闸门/data/submission_events.jsonl` 里有**状态匹配的人工批准**（B7 只读 U1，未 join，故看不见）；
- **1 条**（`S3a:Debug:submit-entry-01`）的 creation submission 批准的是 `当前不可判定`，锚点后来是 `已闭合`；process 文本称“2026-08-20 人类指令对齐锚点”；
- **1 条**（`S3a:Case6:步1`）的 `evidence_ref` 指向的是**另一个 ref**（`S3a:Case6:anchor-06`）的 submission，证据链错挂；
- **4 条**（F24 ×3 + `S2:probe`）无任何 anchor 类 submission；其中 `S2:probe` 的 process 文本称人类指令闭合，F24 ×3 是测试用例锚点，provenance 在可审计账本中缺失。

**“永久”不是 idempotency 缺陷，而是确定性函数的必然**：锚点声明不变 + 相关证据不增 + `projected_status` 被 GN-004 `None` 钉成常数 ⇒ 每趟结果相同。重复写 6,486 行才是 evidence-emission/idempotency 缺陷；两者必须分开。

**GN-004 可以从 B7 切掉**：它在 B7 里只贡献一个常数（`evaluate_closure(..., None) → 当前不可判定`），与 86 锚点交集为 0；真接结论反而会把 **82/86** 打成“介入”（§4）。但**切掉不会让 12 条消失**——12 条只是从“疑似人类介入”变成“无证据声明（unverified claim）”。要减少 12 条，只能补证据/裁决或修正 join，不能靠切 GN-004。

**复杂度下降有限**：B7 求值路径约 70 行、W4 约 0.5–1 人日、总工程量约 5% 以内；真正的收益是**语义诚实**（去掉一个假二元判定），不是代码量。

---

## 1. 口径、快照与完整性

### 1.1 只读快照

| 项 | 本次实测 | 与设计文档对照 |
|---|---|---|
| 账本 | **10,107 行 / 5,042,539 B**；解析 10,107；坏行 0 | 一致 |
| CRLF | **7 行** | 一致 |
| 时间戳文件序逆序 | **1 处（30µs 级）** | 一致 |
| `Z` / `+08:00` | 13 / 9,223（其余为其他偏移） | 量级一致 |
| 治理事件 schema 校验 | **10,107/10,107 通过，0 失败（7.7 s）** | 账本结构健康 |
| 锚点 | **86**：74 当前不可判定 / 8 未闭合 / 4 已闭合 | 一致 |
| 零事件锚点 | **66** | 一致 |
| 12 条 | **12（8 未闭合 + 4 已闭合）** | 一致，无差异 |
| B7 注记 | **6,486 行 / 仅 12 ref**（538–542/ref） | 一致 |
| `审查_结论` | **58 条 / 21 ref** | 一致 |
| `审查_结论` ∩ 86 锚点 | **0** | 一致 |
| `【锚点域】` 事件（全账本） | **0** | 设计文档未单列，本次新增实证 |
| 86 锚点中 `supports=True` | **0**（因锚点域事件为 0） | 【实证】 |

### 1.2 一个此前未被写进设计文档的关键事实

`模块3_控制面闸门/data/submission_events.jsonl`（U3 上交事务账本）：

- **2,535 行 / 524 个 submission**；其中 **anchor 类 81 个**；
- 81 个 anchor 类 submission 的 target 中，**19 个能解析到当前 86 锚点之一**；
- **最大的 anchor 类 submission 日期 = 2026-10-17**；**2026-10-19 之后 0 个**；
- `u0_governance_consumer.py:1545-1606` 的 P5 修复（2026-10-19）才在 anchor allow 时追加 `【锚点域】` 事件（`:1578-1579` 仅 anchor+allow）。

⇒ **全账本 0 条 `【锚点域】` 事件，不是“没人授权”，而是“所有 anchor 类 submission 都早于 P5 落账机制”**。这解释了 `_governance_record_supports` 为何对 86 个锚点从未命中过：它的证据通道是 2026-10-19 才建立的，而历史 anchor 证据在 U3 账本里。

---

## 2. 12 条来源表（逐条实测）

> 共同原因：`anchor_status != 当前不可判定` + `projected_status` 恒 `当前不可判定` + `_governance_record_supports` 为 False ⇒ `human_intervention=True`（`u2_upgrade_reconcile.py:455-462`）。
> “U1 事件”均只有 `状态_标注`、来源均为 `系统自动`；每 ref 的 `rationale/decision/closure_status/source` 去重后均只有 1 种。

| # | ref | 声明 | U1 投影 | U1 支持 | 注记数 | submission 证据（机器） | 类别 | 具体原因 |
|---|---|---|---|---|---|---|---|---|
| 1 | `F24:CG:C1:B03-D08-3835538` | 未闭合 | 当前不可判定 | 否 | 542 | 无 anchor 类 submission | F24 用例生成 | U1 无证据；U3 无裁决；创建事件不在账本 |
| 2 | `F24:CG:C1:V04-a-3669199` | 未闭合 | 当前不可判定 | 否 | 542 | 无 | F24 用例生成 | 同上 |
| 3 | `F24:CG:C1:V04-a-6535524` | 未闭合 | 当前不可判定 | 否 | 542 | 无 | F24 用例生成 | 同上 |
| 4 | `S2:probe` | 已闭合 | 当前不可判定 | 否 | 540 | 无精确 target 匹配（`S2_探针.json` 对应另一个 id `S2: 探针`，不是本 id） | 探测 | process 文本称“2026-08-20 人类指令对齐锚点并闭合”，但无机器事件 |
| 5 | `S3a:Case6:步1` | 已闭合 | 当前不可判定 | 否 | 542 | `evidence_ref` → `case6-anchor-test-20260820-06`，该 submission 的 target 是 `S3a:Case6:anchor-06`、状态 `当前不可判定` | 验收 Case6 | 证据链错挂到另一个 ref；process 称人类指令闭合 |
| 6 | `S3a:Case8:anchor-01` | 未闭合 | 当前不可判定 | 否 | 542 | **SUPPORTED**：`case8-anchor-test-20260821-01`，批准状态 `未闭合` | 验收 Case8 | U3 有匹配证据；B7 只读 U1，看不见 |
| 7 | `S3a:Debug:submit-entry-01` | 已闭合 | 当前不可判定 | 否 | 540 | **CONTRADICTED**：`debug-submit-entry-20260820-01`，批准状态 `当前不可判定` | 调试验证 | 批准写 UND，锚点后来变已闭合；process 称人类指令对齐 |
| 8 | `S5:test:anchor-01` | 未闭合 | 当前不可判定 | 否 | 540 | **SUPPORTED**：`S5-test-anchor-01`，批准状态 `未闭合` | 通道试用 | U3 有匹配证据；B7 看不见 |
| 9 | `Sandbox:CosmologyDoc:anchor-02` | 未闭合 | 当前不可判定 | 否 | 540 | **SUPPORTED**：`anchor-20261010-cosmology-doc-02`，批准状态 `未闭合` | 沙箱 | 同上 |
| 10 | `T16:4d:probe-homura-boundary-r2-20260905` | 未闭合 | 当前不可判定 | 否 | 538 | **SUPPORTED**：`T16-4d-homura-boundary-r2-allow-20260905`，批准状态 `未闭合` | 探针 | 同上 |
| 11 | `T16:4d:probe-homura-boundary-r2` | 已闭合 | 当前不可判定 | 否 | 538 | **SUPPORTED**：`t16-probe-4d-homura-public-r2-20260905`，批准状态 `已闭合` | 探针 | 同上 |
| 12 | `sandbox:sanguo-demo:anchor-01` | 未闭合 | 当前不可判定 | 否 | 540 | **SUPPORTED**：`homura-demo-20261010-02`，批准状态 `未闭合` | 沙箱 | 同上 |

**汇总（机器证据，不读 process 文本）：6 SUPPORTED / 1 CONTRADICTED / 1 EVIDENCE-REF-MISMATCH / 4 NO-ADJUDICATION。**
口径：`SUPPORTED` = `human_approved` + `execution_succeeded` + submission 的 `anchor.handover_status` 与当前锚点声明一致（6 条均满足四项）；`CONTRADICTED` = 批准状态与当前声明不一致；`EVIDENCE-REF-MISMATCH` = evidence_ref 指向的 submission 是另一个 ref；`NO-ADJUDICATION` = U3 无 anchor 类 submission。
**汇总（含 process 文本）：其中 3 条明确写着“2026-08-20 人类指令对齐锚点”（S2:probe / S3a:Case6 / S3a:Debug），属于有文字说明的人工直接修改；4 条（F24 ×3 + S2:probe）无机器裁决，F24 ×3 无任何 provenance。**

> 12 条**全部**是 probe / test / Case / Debug / sandbox / F24 用例类锚点，没有一条是生产治理锚点。这一点与设计文档 §1.3 的判断一致，但本次给出了证据级分解：它们不是“12 个可疑”，而是“6 有外部证据、3 有人类文字说明、3 是测试产物”。

**`handover_sections.process` 自述（摘录，证明其测试/探针属性）**：

| ref | process 自述摘录 |
|---|---|
| `F24:CG:C1:B03-D08-3835538` | “f24 CG-C1 B03-D08 现造治理 child（二次召回）反查绿侧；rand=3835538” |
| `F24:CG:C1:V04-a-3669199` | “f24 CG-C1 V04 直投 anchor 型单臂复跑” |
| `F24:CG:C1:V04-a-6535524` | “f24 CG-C1 V04 直投 anchor 型单臂复跑” |
| `S2:probe` | “S2 probe 探测（agent 显式上报 checkpoint 通道验证）；2026-08-20 人类指令对齐锚点：标记为历史探测残留并闭合” |
| `S3a:Case6:步1` | “S3a Case 6（批量 anchor submission）人类闭合审查……复验-06 全证据链通过” |
| `S3a:Case8:anchor-01` | “S3a Case 8 重启一致性全链审计的独立测试锚点” |
| `S3a:Debug:submit-entry-01` | “调试 governance_submit 自定义工具 execute 入口……人类指令对齐锚点” |
| `S5:test:anchor-01` | “写一个锚点通道试用样本……不含实质工程进度” |
| `Sandbox:CosmologyDoc:anchor-02` | “登记状态锚点（免裁决通路）：sandbox/test_文档.md 已改至……” |
| `T16:4d:probe-homura-boundary-r2-20260905` | “T16 4d 探针段一（allow 侧，r2）：创建探针锚点文件，实证治理代理 Homura 写入权限” |
| `T16:4d:probe-homura-boundary-r2` | “创建文件 .anchors/T16_4d_probe-homura-boundary-r2-20260905.json……探针段一（allow 侧）” |
| `sandbox:sanguo-demo:anchor-01` | “请求 Homura 写入一条演示状态锚点（逻辑 checkpoint_ref = sandbox:sanguo-demo:anchor-01）……三国演练” |

---

## 3. 为什么“永久”：逐条件验证

### 3.1 四个条件

| # | 条件 | 实测 | 结论 |
|---|---|---|---|
| C1 | 锚点声明不变 | 12 条 `updated_at` 均早于首条注记（F24 为 10-19 01:xx vs 首注 10-19 22:35；S5 为 10-17 14:56 vs 15:02；其余更早）；540±2 条注记的 `closure_status` 与该锚点声明完全一致（每 ref 去重后 1 种） | **声明在观测窗内未被改动**（强证据；字节级历史见 §3.3） |
| C2 | 没有新证据 | 12 条的 U1 事件：`非系统自动=0`、`非状态_标注=0`、`【锚点域】=0` | **相关证据零增长** |
| C3 | 第三源无肯定裁决 | 全账本 `【锚点域】=0`；58 条 `审查_结论` 与 86 锚点交集 0 | **无锚点域肯定裁决** |
| C4 | 投影被 GN-004 钉成常数 | `_extract_gn004_conclusion` 恒 None（`u2_upgrade_reconcile.py:289-306`）→ `_projected_status` 恒 `当前不可判定`（`:309-321`；`u2_closure_validation.py:215-216`） | **投影恒为常数** |

### 3.2 演绎证明：为什么每一趟都必然相同

B7 的结论只依赖三个输入（`u2:392-479`）：`E_r`（该 ref 的事件）、`A[r]`（锚点字节/状态）、`P`（策略）。

- 12 条新增的事件只有 B7 自己的 `状态_标注`；它在三个谓词上**全部惰性**：
  - `_governance_record_supports` 排除 `source=系统自动`（`u2:338-343`）；
  - `_event_affirmative` 只认 `permission_裁决/审查_结论`（`u2:548-551`），`状态_标注` 不通过；
  - `_latest_anchor_decision` 还要求 `【锚点域】`（`u2:599-601`）。
- 因此 `E_r` 虽然在增长，但**有效统计量不变**；`A[r]` 与 `P` 不变 ⇒ `V_r` 不变（定理 1/2 的局部性 + 最小充分统计量）。
- 12 条的 `anchor_status != 当前不可判定`，`projected_status == 当前不可判定` 恒真，`supports == False` 恒真 ⇒ `human_intervention == True` 恒真。

**这不是“跑了很多次发现它一直错”，而是“按当前定义它不可能不这样”。**

### 3.3 它不是 idempotency 缺陷（必须分开的两件事）

| 现象 | 性质 | 修复它需要什么 |
|---|---|---|
| **12 条每趟都出现在结果里** | evidence/semantics 状态：声明无证据 + 常数投影 | 补证据、改声明、人类裁决，或修正 join；**改幂等无用** |
| **6,486 行同义注记** | evidence-emission/idempotency 缺陷（I5）：同一 basis 重复 append | basis_key + span + 解除事件；**不改变 12 条是否存在** |

反事实（§4）：只做幂等注记，`V` 的 12 条纹丝不动，只是不再写账本；只切 GN-004，12 条也纹丝不动，只是标签从“介入”变成“未验证”。**把两个问题混为一谈，会得出“去重后 12 条会消失”的错误结论。**

### 3.4 出口只有四个

1. 出现一条该 ref 的 `【锚点域】` + 肯定裁决 + `closure_status` 匹配（新治理动作）；
2. 锚点声明改变（例如从 `已闭合` 改为 `当前不可判定/未闭合`）；
3. 策略变化（例如重新定义 `consistent`，这不是“修 12”，而是改判定）；
4. 人类裁决/证据 join（把 U3 submission 批准纳入证据，或对无证据项做一次性裁决）。

### 3.5 “没有证据支持声明”不等于“账本坏了”

- 账本本身健康：10,107/10,107 解析成功、schema 0 失败、只有 7 行 CRLF 与 1 处 30µs 逆序；
- 86 个锚点的 `evidence_ref`：47 个 UUID、18 个字符串、21 个缺失；**在 U1 中 0 个可解析**（47 个 UUID 未在 U1 命中；16 个字符串是 `evt_agent_checkpoint_*` 旧事件 id；2 个字符串显式写 `submission_events.jsonl#<sid>`，**是唯一能指到 U3 的证据指针**——恰好就是 `S3a:Case6:步1` 与 `S3a:Debug:submit-entry-01` 两条）；
- U3 里确实有 81 个 anchor 类 submission，19 个能解析到当前锚点；但 B7 从不读 U3。

⇒ **不是账本坏了，是 B7 的查询键/证据源太窄**：它只认 `checkpoint_ref == 锚点 id` 且带 `【锚点域】` 的 U1 事件；历史证据在 U3，未来证据要等 P5 之后的 anchor submission。

---

## 4. 反事实实验（离线，未改任何生产数据）

> 方法：用与生产代码逐字一致的谓词（`supports / affirmative / anchor-domain / latest`）在内存中重算；不调用 `reconcile_anchors` 的写账本分支。数据快照见 §1。

| 实验 | 12 条 | 74 条“一致” | 说明 |
|---|---|---|---|
| **基线（KEEP，GN-004=None）** | **12 介入** | **74 一致**（66 零事件 + 8 仅状态标注） | 当前生产语义 |
| GN-004 合成=通过（全量） | 4 一致 / 8 介入 | 74 全部翻成介入 | **82/86 介入**；把“没声明”当成“声明了已闭合” |
| GN-004 合成=警示放行（全量） | 同上 | 同上 | 同上 |
| GN-004 合成=HARD_BLOCK（全量） | 8 一致 / 4 介入 | 74 全部翻成介入 | **78/86 介入** |
| 真实接线（只对已有 `审查_结论` 的 ref） | **12 不变** | **74 不变** | 交集 0 ⇒ 接线对 86 锚点**零效果** |
| 移除 GN-004：投影=最近锚点域肯定裁决 | **12 不变** | **74 不变** | 全账本 0 锚点域事件 ⇒ 投影仍恒 UND |
| 移除 GN-004：投影=最近肯定裁决（忽略锚点域） | **12 不变** | **74 不变** | 12 条无 permission；74 条仅状态标注 |
| 移除 GN-004：投影=最后一条事件（任意） | **12 变“一致”** | 74 不变 | **假绿**：最后一条是 B7 自己的注记，`closure_status` 被写成锚点状态（`u2:382-384`）⇒ 循环自证；**禁止采用** |
| 移除 GN-004：三态 claim/evidence | **12 UNVERIFIED** | **74 NO_CLAIM** | 0 SUPPORTED；更诚实，但 12 仍可见 |
| 只做幂等注记（basis+span） | **12 仍在**（V 不变） | 74 不变 | 每趟写账本 12→0（首 basis 后）；6,486 历史行不回写 |
| scope 过滤：process 文本 | 排除 8/12，**剩 4** | 排除 6 个 UND | 排除 14 个锚点；F24 ×3 + Case6 漏网 |
| scope 过滤：ref 命名空间 | 排除 9/12，**剩 3**（F24 ×3） | 排除 31 个 UND | 排除 40/86（47%）；仍漏 F24 |
| scope 过滤：ns-or-proc | 排除 9/12，**剩 3** | 排除 32 个 UND | 排除 41/86；**没有任何单一自动规则清零** |
| **多源证据（U3 submission join）** | **6 SUPPORTED / 1 CONTRADICTED / 1 REF-MISMATCH / 4 NO-ADJUDICATION** | 74 NO_CLAIM | 证据级分解；12 条降到 6 条“有证据”、6 条需裁决/说明 |

### 4.1 关键读数

1. **接线 GN-004 会把 74 个“空洞一致”变成 74 个“介入”**（合成 pass 时 82 介入）。因为 74 个锚点根本没有任何闭合声明（状态=UND），而 pass 投影=已闭合；这不是它们变坏了，是判定被强行赋予了一个它们从未主张过的结论。
2. **真实接线对 86 锚点零效果**：58 条 `审查_结论` 的 ref 是 submission/空串，和锚点 ref 不在同一命名空间；`checkpoint_ref` 直接 join 不通。
3. **“信任最后一条事件”能让 86/86 全绿**，但这是把 B7 自己的注记当证据（注记的 `closure_status` 被刻意写成锚点状态）；这是最危险的假绿路径，必须在测试里做红先证禁止。
4. **scope 过滤没有干净的自动规则**：process 文本漏 F24/Case6，ref 命名空间漏 F24；要清零必须外挂一个“F24:CG 也算测试”的人工规则。而它会同时排除 40–41/86 个锚点（其中 31–32 个是 UND 锚点）——**把审计关掉一半来消除 12 条噪声，代价不是 12，而是 86 的可观测性。**

---

## 5. GN-004 语义切掉分析

### 5.1 GN-004 在 B7 里到底贡献什么

| 位置 | 事实 | 贡献 |
|---|---|---|
| `_extract_gn004_conclusion`（`u2:289-306`） | 只对 `审查_结论` 打 debug 日志，**恒 return None** | **零** |
| `_projected_status`（`u2:309-321`） | `evaluate_closure({"id":ref}, None)` | 常数 `当前不可判定` |
| `evaluate_closure(..., None)`（`u2_closure_validation.py:215-216`） | 无 GN-004 结论 → `CLOSURE_UNDECIDED` | 常数 |
| `consistent`（`u2:455`） | `anchor_status == projected_status` | 退化为 `anchor_status != 当前不可判定`，是**同义反复** |
| `human_intervention`（`u2:457`） | `not consistent and not supports` | 12 条恒真；74 条恒假 |

**58 条 `审查_结论` 与 86 锚点交集 0 意味着什么**：
- 37 条 `checkpoint_ref` 为空串，21 条是 `sub_t07_1` / `gn004-*` / `step4*` 等 submission/测试键；
- 58 条 `source` 全是 `GN-004`，`decision` 分布：通过 31 / 警示放行 17 / SOFT_BLOCK 3 / HARD_BLOCK 3 / 当前不可判定 4；
- **没有一条**同时满足“锚点 id + `【锚点域】`”。GN-004 的结论是关于“某次上交”的质量裁决，不是关于“某个锚点声明”的归属证据；两者需要一张 submission→anchor 映射，而这张表当前只有 19/81 可解析。

### 5.2 切掉后，B7 的义务变成什么

**能切，而且更贴近原始朴素意图。**

`u2_upgrade_reconcile.py:17-35` 的原始描述是：“锚点内容变了但事件流中无对应 agent 操作 → 标记人类直接介入/外部变更”；源 C 的定义就是“U1 中是否有治理决策记录支撑源 A 的新状态”。**这句话本身就是 evidence/attribution 问题，不是 quality 问题。** GN-004 的 `evaluate_closure` 是 B3 的“闭合质量判定”，被借来当源 B，才产生了“锚点声明 vs 质量结论”的错位比较。

切掉后：

```
claim = anchor_status ∈ {已闭合, 未闭合} 或 NO_CLAIM（当前不可判定）
evidence_state = SUPPORTED | CONTRADICTED | UNVERIFIED | NO_CLAIM
consistent = (evidence_state == SUPPORTED)
reason_code = R-SUPPORTED / R-CONTRADICTED / R-UNVERIFIED / R-NO-CLAIM
```

- **程序正义**：从“没有质量结论 ⇒ 疑似人类篡改”变成“没有归属证据 ⇒ 未验证”。未验证不是有罪；这与“疑罪从无”一致。
- **质量收敛**：不受影响。GN-004 仍在 submission/closure 的门上；B7 从来不是质量门（它只写注记，不阻断）。如果确实想要“闭合声明必须有审查结论”，应作为**可选策略** `R-NO-REVIEW` 明确表达，而不是靠一个恒 None 的投影。

### 5.3 代码/测试/工程量下降（诚实估计）

| 项 | 可删/可简化 | 量 |
|---|---|---|
| `_extract_gn004_conclusion` | 整段删除 | 18 行 |
| `_projected_status` | 整段删除 | 13 行 |
| `evaluate_closure` import | 若本文件不再使用则删 | 1 行 |
| `ReconcileResult.projected_status` / 构造 | 删除或改为显式“无投影” | 2 行 |
| `_log_human_intervention` + `logged_event_id` | 若改为 gauge-only，可整体退役 | 37 + 3 行 |
| B7 测试（`test_u2_b8b7.py`，19 个 B7 用例） | 改 4–6 个（consistent/字段形状/介入语义），新增 4–6 个 evidence-state 用例 | 约 0.5 人日 |
| W4 工程量 | 去掉投影源改造 + 12 条“介入”语义，W4 约 **3.0 → 2.0–2.5 人日** | **-0.5 ~ -1.0 人日** |
| 总 B7（12–18 人日） | 占比 **约 3%–8%** | **不是数量级下降** |

> 结论：**切 GN-004 降低的是“语义复杂度”，不是“工程量”。** 如果同时要 join U3 submission 账本，需新增跨模块只读适配/查询接口，工程量反而 **+1–2 人日**，且引入跨账本一致性风险。建议把“切 GN-004”和“join U3 证据”拆成两个决策。

### 5.4 风险：如何避免“把未决当一致”

1. **默认值必须是 UNVERIFIED，不是 True**；`consistent` 只在 `evidence_state == SUPPORTED` 时为 True；`NO_CLAIM` 不是“一致”。
2. **gauge 必须显示 0 supported**（当前 86 个锚点、U1-only 时 supported=0）；0 是一个 loud signal，不能隐藏。
3. **禁止 scope 静默跳过**；scope 只能作为展示标签，不能改变判定；若要做 scope，必须用**冻结的注册表**（写时分类），不能用可变的 `process` 自述。
4. **禁止把最后一条事件/自己的注记当证据**（§4 假绿路径）；测试必须做红先证：构造“注记 closure=锚点状态”的用例，断言不得变绿。
5. **`reason_code` 必须覆盖**：`R-SUPPORTED / R-CONTRADICTED / R-UNVERIFIED / R-NO-CLAIM`；若保留 scope，另加 `R-OUT-OF-SCOPE`（仅展示）。
6. **span 只读**：历史 6,486 行折成 12 个 open span，不回写、不删除、不追加折叠声明。

### 5.5 `basis_key` 是否还成立

**概念成立，公式必须改。**

- 现公式（设计 §4.4）含 `projected_status`（常数）与 `has_governance_record`（86 个全 False）。这两个项对当前数据不提供区分度；去掉 `projected_status` 不改变当前 key 的等价关系。
- 切掉后必须把 **`evidence_state`** 放进 key（否则“UNVERIFIED → SUPPORTED”在同一 `ref/anchor_status` 下会碰撞，导致该发注记时被误判为未变）；若接入 U3，再加 **`evidence_digest`**（support 事件 id / submission id）。
- `anchor_basis_hash` 的实测警告：86 个锚点中 **62 个共享同一个 `final_result.content_fingerprint`（`69fcde9f...`）**，它**不是内容哈希**，只是占位符。因此：
  - 对“状态变化”检测，靠 `anchor_status` 已足够；
  - 对“内容/闭合判据变化”检测，`content_fingerprint` 不可靠；若需要，必须用规范化 JSON 的 SHA-256，**不要用 mtime/updated_at**（12 条中多条 mtime 被 2026-10-15 批量 touch）。

### 5.6 修订后的最小充分语义模型（不是实现代码）

```
输入：
  A   = {ref: {status, content_hash, evidence_refs}}
  E   = U1 events（可选：U3 submission adjudications）
  P   = policy_version

每 ref：
  claim         = status if status in {已闭合, 未闭合} else NO_CLAIM
  support       = ∃ e ∈ E_r : affirmative(e) ∧ anchor_domain(e) ∧ closure_status(e)==status
  contradiction = ∃ e ∈ E_r : affirmative(e) ∧ anchor_domain(e) ∧ closure_status(e)!=status
  evidence_state= NO_CLAIM if claim==NO_CLAIM
                = SUPPORTED if support
                = CONTRADICTED if contradiction
                = UNVERIFIED otherwise
  reason_code   = R-NO-CLAIM | R-SUPPORTED | R-CONTRADICTED | R-UNVERIFIED
  basis_key     = sha256(policy_version ‖ ref ‖ claim ‖ evidence_state ‖ evidence_digest ‖ anchor_hash)[:16]
  emit          = basis_key changed ? 1 open span/event : 0
  gauge         = counts by evidence_state（persistent）
```

---

## 6. 12 条处理选项对比

| 选项 | 语义 | 审计后果 | 工程量 | 风险 | 建议 |
|---|---|---|---|---|---|
| **① gauge + span** | 12 条作为 `UNVERIFIED` 持久可见；历史 6,486 行折成 12 个 open span；不再写账本 | 最诚实；不丢历史；不假绿；12 长期黄色 | W4A+W4B 约 1–1.5 人日（span 构建 + gauge + reason_code） | 人类可能长期忽略；需定期复审 | **推荐作为 W4B 基线** |
| **② 逐条裁决/补证据** | 对 12 条逐条补机器证据或人类裁决 | 最强；可真正消除未决 | 6 条可只读 join U3（0.5–1 人日适配）；3 条人类文字说明可转成一次性裁决；3 条 F24 测试产物需判“测试范围/废弃” | 12 次人类仪式浪费；可能变成橡皮图章；跨账本 join 是新接口 | **推荐作为 ① 之后的定向阶段**：只处理 6+3+3，不做 12 次仪式 |
| **③ scope 过滤** | probe/test/sandbox 不参与一致性判定 | 12 条从审计消失，但同时排除 40–41/86（31–32 个 UND 锚点）；F24 仍漏 3 条，除非外挂人工规则 | 小（谓词 + 注册表） | 最高之一：自述可变、fail-open、安静=一致；无法自动清零 | **不推荐**；最多做展示标签，不改判定 |
| **④ 显式抑制** | 标“已知形态”不再提示 | 安静；但“安静会被误读为一致” | 最小 | 最高；违反 I10 | **不推荐** |

**推荐组合**：**①（基线）+ ②（只读证据分类，定向处理 6/3/3）**；不采用 ③/④。若资源只够一件事，先做 ①——它把“12 个疑似介入”降级为“12 个未验证”，语义立即诚实，且不写账本。

---

## 7. 在 GN-004 切掉前提下，LDR 各层如何变化

| 层 | 是否变 | 说明 |
|---|---|---|
| L0 真相源 | **不变** | U1 / `.anchors` 字节与锚点仍是唯一真相 |
| L1 manifest/段哈希 | **不变** | 与语义无关 |
| L2 读模型 | **简化** | `ref_fold` 去掉 `gn004 argmax`（或保留不用）；`reconcile` 增加 `evidence_state/reason_code`；`annotation_span` 不变 |
| L3 求值/发射 | **简化** | 不再调用 `evaluate_closure`；只求 support/contradiction；12 条不再发射；basis 不变则不写 |
| L4 桥 | **不变** | 只读状态面 + 单写者 + 脏标记 |
| W1/W2/W3/W5/W6 | **不变** | 索引、调度、span、fold、worker 与 GN-004 无关 |
| W4 | **简化** | W4A（basis/span/history）不变；W4B 去掉投影源，改为 evidence-state/gauge；W4-02b/W4-04b 可删或缩减 |

**`basis_key`**：概念成立（见 §5.5），公式改为 `policy ‖ ref ‖ claim ‖ evidence_state ‖ evidence_digest ‖ anchor_hash`；`projected_status` 不再入 key。

**12 条进入 note/span/gauge 的方式**：

- **note（读模型/审计报告）**：12 条各一行 `ref / claim / evidence_state / reason_code / 历史 span / submission 证据（若有）`；不新增 U1 事件，不改锚点原文。
- **span**：12 个 open span；`first_ts` = 首条注记，`last_ts` = 最后观测，`count_ledger` = 538/540/542，`count_observed` 每趟 +1（off-ledger）。
- **gauge**：`{supported: 0, contradicted: 0, unverified: 12, noClaim: 74}`（U1-only），或 join 后 `{supported: 6, contradicted: 1, refMismatch: 1, unverified: 4, noClaim: 74}`；**0 supported 必须显式显示**。

---

## 8. 通俗解释（两个比喻）

**比喻 1：报销单 / 审批邮件 / 财务系统**

- **锚点声明** = 报销单上写着“已批准”；
- **账本证据** = 审批邮件/财务系统里“谁在何时批准了这笔”；
- **GN-004 结论** = 财务经理对“这笔支出是否合规”的质量复核签字。

B7 现在的做法是：拿报销单去问“财务经理签字了吗？”——可这位经理从没签过任何一笔（恒 None），于是它把**所有非“待定”的报销单**都标成“有人私自改单”。同时，它把**两张都没填金额的单子**判成“账目一致”（74 个空洞一致）。

“找不到审批邮件”不等于“财务系统坏了”；更可能是**审批邮件在另一个系统里（U3 submission 账本），B7 没去查**。切掉“经理签字”这一问，不会让报销单自动合规，但至少不会再把它误判成“伪造”。

**比喻 2：体检报告 / 挂号记录 / 主任医师签字**

- 锚点 = 体检报告结论；
- U1 = 挂号/诊疗记录；
- GN-004 = 主任医师复核签字。

B7 拿“报告结论”去对“主任签字”，但主任从未签过（恒 None），于是任何“健康/不健康”的报告都被判“报告被篡改”。真正的挂号记录（submission 批准）在另一个系统里；切掉“主任签字”检查后，报告仍然存在，只是从“疑似篡改”变成“缺签字/未复核”——这才是事实。

---

## 9. 给人类的裁决点（不替人类拍板）

1. **G1：GN-004 是否从 B7 切掉？**
   - 推荐 **CUT**：它只贡献常数，交集 0；保留它会让 `consistent` 永远是“是否非 UND”的同义反复。
   - 代价：必须批准 `consistent` 语义改变（从“锚点==投影”改为“证据支持声明”）；这是语义变更，不是纯重构。
   - 若要求“先不动语义”，选 **KEEP + reason_code**（G1-A），但这只是把语义债显式化，不解决 12。

2. **G2：12 条如何表示？**
   - 推荐 **gauge + 12 open span + `UNVERIFIED`**（不写账本、不 suppress）。
   - 若人类要求“减少黄色”，追加 **只读 U3 证据分类**：6 supported / 1 contradicted / 1 ref-mismatch / 4 no-adjudication；只对 4 条无裁决项做定向人类裁决，不做 12 次仪式。
   - 不推荐 scope 过滤/抑制（§6）。

3. **G3：B7 的证据源是否扩到 U3 submission 账本？**
   - U1-only：最简单，12 条全 `UNVERIFIED`，0 supported；与新 P5 通道向前兼容。
   - U1+U3：更准确（6 条 supported），但新增跨模块只读契约/适配（+1–2 人日），且要定义“human_approved = 归属证据，不是质量结论”。
   - 推荐：**W4B 先 U1-only；U3 join 作为独立后续决策**，不要和 G1 打包。

4. **G4：`basis_key`/五字段契约是否允许改？**
   - `ReconcileResult` 无 `public/` 契约、`/api/governance/reconcile` 仓内无生产消费者（设计 §6.7 N5/N6 已核）；但 spec §五 写“五字段语义不变”。
   - 若 CUT，必须显式批准：`projected_status` 删除/改为“无投影”，`consistent` 改为 evidence-based，新增 `evidence_state/reason_code`（add-only）。这不是 s0601 级契约变更，但必需 spec 修订与 GN-004 记录。

---

## 10. 复算命令与证据路径

### 10.1 数据路径

```
D:\eureka_agent\modules\模块1_治理事件日志\data\events.jsonl
D:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl
D:\eureka_agent\.anchors\*.json
```

### 10.2 关键复算（只读）

```powershell
python -X utf8 C:\Users\jopsa\AppData\Local\Temp\opencode\b7_sem_analyze.py
python -X utf8 C:\Users\jopsa\AppData\Local\Temp\opencode\b7_sem_analyze2.py
python -X utf8 C:\Users\jopsa\AppData\Local\Temp\opencode\b7_sem_table.py
```

核心逻辑（与生产谓词逐字一致，节选）：

```python
LEGACY={"gn004":"GN-004","gn-004":"GN-004"}
SUPPORT={"人类裁决","规则引擎","GN-004"}
AFF={"permission_裁决":{"allow"},"审查_结论":{"通过","警示放行"}}
def supports(evs, st):
    return any(LEGACY.get(e.get("source"),e.get("source")) in SUPPORT
               and str(e.get("decision") or "") in AFF.get(str(e.get("event_type") or ""),set())
               and "【锚点域】" in str(e.get("rationale") or "")
               and e.get("closure_status")==st for e in evs)
```

### 10.3 证据文件

- 本报告：`test_reports/f27/r9/audit/B7_SEMANTICS.md`
- 机器输出：`C:\Users\jopsa\AppData\Local\Temp\opencode\b7_sem_out.json`（基线/12 条/反事实）
- `b7_sem_out2.json`（投影变体/scope/86 全表/submission join）
- `table12.md`（§2 表）

---

## 11. 诚实边界（当前不可判定）

1. **锚点字节级历史**：无历史快照；`mtime` 被 2026-10-15 批量 touch，`updated_at` 是自述字段。**“锚点内容在 540 趟内完全未变”是强推断，不是字节级证明**；可证明的是 `status` 与注记 `closure_status` 在观测窗内一致。
2. **47 个 UUID 型 `evidence_ref`**：未在 U1/U3 命中；可能存在于核 sqlite/消息库，本次未查 → **当前不可判定**（不据此断言“证据不存在”）。
3. **F24 ×3 的 provenance**：U1 无创建事件、U3 无 anchor 类 submission；是否有人类授权为 **当前不可判定**（只能说是“审计账本不可见”）。
4. **U3 `human_approved` 的语义**：它是“允许 Homura 写入该状态”的授权，不是 GN-004 质量结论；把“状态匹配”当 supported 是**归属证据**，不等于质量认证。
5. **“12 条都是测试/探针”**：来自 ref 命名空间 + process 自述 + 数据形态，强证据但非不可辩驳；未逐条向人类确认其测试归属。
6. **B7/R9 闭合**：本报告不宣称任何闭合；所有反事实均为离线重算，未在生产 runtime 复跑。

---

## 12. 附：与设计文档的主要差异/补充

| 设计文档 | 本次补充 |
|---|---|
| §1.2 “12 条全部 probe/test/sandbox” | 同意，但给出证据级分解：6 有 U3 匹配批准、1 状态冲突、1 证据错挂、4 无裁决 |
| §1.3 “源 B 常数” | 同意；补充“全账本 0 条 `【锚点域】` 事件”与“81 个 anchor 类 submission 均早于 P5 落账机制”的因果 |
| §6.4 “接 GN-004 不会消除 12 条” | 同意；补充反事实：合成 pass 会让 82/86 变介入，真实接线对 86 零效果 |
| §6.5 “12 条 gauge+span” | 同意；补充“不切 GN-004 也可做”“切 GN-004 不消除 12 条”“scope 无法自动清零” |
| §4.4 `basis_key` | 概念成立，但 `content_fingerprint` 62/86 为占位符，不能当内容哈希；CUT 后 key 必须含 `evidence_state` |
| §12 F3/F4 | 建议 CUT + gauge/span；不建议把 U3 join 与 CUT 打包 |
