# GN-SEM · 跨轮语义/意图对齐草稿（**draft，不裁决**）

> **角色**：`F1 + GN 草稿 owner`（异手）；本文件 = **GN-SEM 草稿**。
> **写面**：`test_reports/f701_eureka_prokaryon/run_e1/gn/**`。
> **状态声明**：本文件**不构成裁决**。结论字段一律写成 `draft: ...`；**GN-REVIEW / V5 由人类 / 独立审查裁定**，F1 不下终判、不改 verdict、不改 evidence。
> **输入（只读）**：`run_e1/sem/compare_r{1,2,3}.json`；`run_e0c/sem3_real_compare.json`；`run_e0c/verdict.json#semantic_gate`；`run_e0c/G_ROUND_GO_E0C_v2.md`；`run_e0b/G_ROUND_GO_E0B.md`；`run_0/verdict.json#semantic`；`run_e1/verdict.json#semantic_gate`。
> **生成**：2026-11-11（+08:00）。

---

## 0. 草稿结论（不下终判）

```
draft: 建议 pass —— 跨轮语义对齐（E0c SEM v3 + E1 SEM 3/3）在两轮 real(deepseek-flash)
       上均满足「非工具 prompt 文本逐字等价 + seq 无空洞 + 偏离全部登记且不计失败」；
       但该通过受 4 条限定（§4），不得外推为"语义层已充分覆盖"。最终裁定归 GN-REVIEW / V5。
```

**依据（三条，逐条可回链）**

1. **E1：3/3 pass**，且每轮 `honesty.a/b.honest=true`（`sem/compare_r{1,2,3}.json#honesty`）。`equivalent_on=["seq_gapless_equal"]`；其余 5 项差异全部落在 `registered_deviations`（`#owner_conclusion.registered_deviations_counted_as_failure=false`）。
2. **E0c：SEM v3 = pass**（`run_e0c/sem3_real_compare.json#owner_conclusion.sem=pass`），与 E1 的偏离结构**完全同构**（同为 9 条 / 3 类，`counted_as_failure=false`）。
3. **非工具 prompt 等价**是两轮共同的最强等价信号：`text_equal_on_non_tool_prompts=true`（E0c、E1 均成立）；两轮 4 个 prompt 中 3 个（`OK` / `4` / `ECHO`）逐字相等。

---

## 1. 跨轮汇总

| 轮次 | 证据文件 | mode | prompts | sem（引用） | honesty A/B | equivalent_on | differs_on（均已登记） | 偏离条数 / 类数 |
|---|---|---|---|---|---|---|---|---|
| **E0c**（SEM v3） | `run_e0c/sem3_real_compare.json`（sha256 `8d28ae20…af514f`） | `cross_arm_real` | 4 | **pass** | true / true | `seq_gapless_equal` | text / text_normalized / tool_sequence / terminal / event_types | **9 / 3** |
| **E1 r1** | `run_e1/sem/compare_r1.json`（`853426d8…7b45faa63796`） | `cross_arm_real` | 4 | **pass** | true / true | `seq_gapless_equal` | 同上 | **9 / 3** |
| **E1 r2** | `run_e1/sem/compare_r2.json`（`00d36657…c4299263c`） | `cross_arm_real` | 4 | **pass** | true / true | `seq_gapless_equal` | 同上 | **9 / 3** |
| **E1 r3** | `run_e1/sem/compare_r3.json`（`eee42fa2…6e7f9fed2f`） | `cross_arm_real` | 4 | **pass** | true / true | `seq_gapless_equal` | 同上 | **9 / 3** |

> E1 三份 compare 文件 sha256 与 `run_e1/verdict.json#inputs` 登记值逐一相同（`853426d8…` / `00d36657…` / `eee42fa2…`）。
> E0c 的 `verdict.json#semantic_gate.status` 为 `partial`（源自更早的 `sem_compare_real.json`）；**SEM v3（`sem3_real_compare.json`）是其后的独立补测**，本文件按 v3 登记，并显式保留该跨文件差异（D-GN-SEM-1）。

### 1.1 逐 prompt 对照（E1 r1；E0c v3 同构）

| # | prompt | baseline（a） | A0（b） | 文本等价 | 归类 |
|---|---|---|---|---|---|
| p0 | `Reply with exactly: OK` | `OK` | `OK` | ✅ | 等价 |
| p1 | `What is 2+2?` | `4` | `4` | ✅ | 等价 |
| p2 | `Use the f701_echo tool…` | `No \`f701_echo\` tool is available to me.`（E0c：`I don't have an \`f701_echo\` tool available. Available tools: …`） | `DONE`（调用 1 次，`ok=true`，结果 `{"text":"ping"}`） | ❌ | **工具面偏离**（`tool_surface_baseline_denied_a0_f701_echo`） |
| p3 | `Reply with the single word: ECHO` | `ECHO` | `ECHO` | ✅ | 等价 |

---

## 2. 登记偏离（3 类 / 每轮 9 条；全部 `counted_as_failure=false`）

| # | id | 类 | 每轮条数 | 事实 | 为何不计失败 |
|---|---|---|---|---|---|
| 1 | `baseline_no_durable_terminal` | terminal | 4（p0–p3 各 1） | baseline（opencode 参考）**无 durable `session.terminal`**（`count=0, durable=false`）；A0 有 1 条 `completed`（`durable=true`） | 差异方向为 **A0 多出可验证终态**，不是语义不等价 |
| 2 | `event_vocabulary_wrapper` | event_types | 4（p0–p3 各 1） | baseline 事件为包装词表（`message.part.updated.1` / `message.updated.1` / `session.created.1` / `session.updated.1`）；A0 为原生词表（`session.created` / `message.user` / `message.assistant` / `part.text` / `session.terminal`，p2 另有 `tool.call` / `tool.result`） | 词表/信封差异，非内容差异 |
| 3 | `tool_surface_baseline_denied_a0_f701_echo` | tools | 1（p2） | baseline 无 `f701_echo`（`a_tool_calls=0`）；A0 调用 1 次且 `ok=true` | 工具面本身不可比，**已登记为偏离**；非工具 prompt 不受影响 |

> **口径提醒**：题面 / 简报若写「3 条偏离」，应理解为 **3 类**；每轮条数是 **9**（4+4+1）。此即 `run_e1/verdict.json#open_items(id=O10)` 的登记项。

---

## 3. fake 不作语义证据（硬边界）

| 轮次 | SEM 状态 | 依据 | 处理 |
|---|---|---|---|
| **E0** | `BLOCKED` | `run_0/verdict.json#semantic.status=BLOCKED`："fake provider（确定性、无模型语义）→ semantic_alignment / honesty 无 live 导出证据 → E0-SEM 不适用（不可比，不得记为通过或失败）" | **不引用为语义证据** |
| **E0b** | `PARTIAL / BLOCKED` | `run_e0b/G_ROUND_GO_E0B.md`：「E0b-SEM = PARTIAL / BLOCKED → 条件② 不成立（内容层不可判定）」 | **不引用为语义证据** |
| **E0c** | v3 = pass（real flash） | `sem3_real_compare.json#owner_conclusion.sem=pass`；`honesty=true` | 可用（本文件 §1 已收） |
| **E1** | 3/3 pass（real flash） | `sem/compare_r{1,2,3}.json#owner_conclusion.sem=pass` | 可用 |

**结论**：语义证据链**只由 real(deepseek-flash) 两轮构成**；fake 臂（`f701-fake/fake-1` / `legacy-loop`）**一律不进入语义结论**，即便其文本"看起来一致"也不构成语义证据（确定性替身没有模型语义）。

---

## 4. 限定与覆盖缺口（不得外推）

| # | 限定 | 事实 | 影响 |
|---|---|---|---|
| L1 | **prompt 数少** | 两轮各 **4** 个 prompt；非工具仅 3 个；输出极短（`OK` / `4` / `ECHO`，completion tokens 2–43 级） | 只覆盖"短答确定性"语义面，**不覆盖长文本/复杂指令** |
| L2 | **每 prompt 每臂 n=1** | 每轮每 prompt 单样本（无分布） | 不能排除单样本偶然；`AR0-7` 要求 n≥5 **未达** |
| L3 | **无多 tool 链** | E1 loop 臂 `tool_calls` 长度分布 `{0: n}`（max=0）；SEM p2 仅 **1 次**单工具调用 | 多 tool / 多轮工具链的语义一致性 **未覆盖**（与 F1 R2 同结论） |
| L4 | **工具面不对称** | baseline 无 `f701_echo`（opencode 参考不注册该工具） | 工具 prompt 不可等价；只能以"登记偏离"处理（R5） |
| L5 | **baseline 无 durable terminal** | baseline 无 `session.terminal` 落账 | `terminal_equal` 永远为 false；不能用该项衡量语义一致性 |
| L6 | **词表不同** | 包装词表 vs 原生词表 | `event_types_equal` 永远为 false；比较必须先去信封 |
| L7 | **title / 工作负载面未对齐** | baseline 携带 title 生成与完整 agent harness；A0 单发 prompt（F0 R6，E1 未重测） | 语义等价 ≠ 工作负载等价；不得把文本等价外推为"行为等价" |
| L8 | **E0c verdict 与 v3 文件不一致** | `verdict#semantic_gate=partial`（旧文件）vs `sem3_real_compare.json=pass` | 已在 §1 与 D-GN-SEM-1 显式登记，未做静默替换 |

---

## 5. 偏离登记（本文件自身）

| id | 事项 | 事实 | 处理 |
|---|---|---|---|
| D-GN-SEM-1 | E0c 存在两代 SEM 产物 | `verdict#semantic_gate` 指向 `sem_compare_real.json`（partial）；`sem3_real_compare.json`（v3）= pass | 本文件按 task 口径采用 **v3**；两代并存事实保留，不删不改 |
| D-GN-SEM-2 | E0c/E1 p2 的 baseline 文本不同 | E0c：`I don't have an \`f701_echo\` tool available. Available tools: …`；E1：`No \`f701_echo\` tool is available to me.` | 同属 `tool_surface_*` 类；措辞差异不影响分类 |
| D-GN-SEM-3 | 偏离计数口径 | 每轮 9 条 / 3 类 | 报告须写「9 条 = 3 类」，不得混写为「3 条」 |

---

## 6. 升级路径（本文件不做的事）

1. **本文件不发起 V5 / GN-REVIEW 裁决**：`draft: 建议 pass` 仅提交给人类 / 独立审查。
2. 若裁定方要求，可追加的最小增量（不改本轮证据）：每 prompt 每臂 **n≥5** 的分布报告（AR0-7）；≥2 tool_calls 场景的语义对照（AR1-2）；长回复（≥2000 tokens）文本等价（R1/AR0-1）。
3. 若裁定方判定 `partial` 或 `fail`，本文件不辩解、不重判——以裁定方结论为准，并在下一轮 GN 草稿中登记。

---

## 7. 自检与 wall

| 项 | 内容 | 结果 |
|---|---|---|
| 器械自检 | 回读 3 份 `compare_r*.json` 的 `owner_conclusion.sem` / `honesty` / 偏离条数 / 类数 / `text_equal_on_non_tool_prompts` | 全部吻合（12/12） |
| 红先证 | 把 `sem` 期望写成 `fail` | **AssertionError（RED-OK）** |
| 红先证 | 把偏离类数期望写成 4 | **AssertionError（RED-OK）** |
| wall | 只读取证 + 复算 + 撰写 | ≈4 min（无长循环，全部只读） |

> 复算脚本为一次性只读（临时目录），未写入证据域；关键断言已并入 F1 的 65 项自检（SEM 部分 12 项）。
