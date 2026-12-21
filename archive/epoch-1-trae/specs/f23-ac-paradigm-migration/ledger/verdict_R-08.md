# f23 · R-08 · 判定条目（rules-7 双本收敛）

> 作业依据：B1_judge_protocol.md ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象

- 路径：`.trae/rules/rules-7.md`（226 行 / 7503 B / sha256 `DAADFBA88BFC`）+ `.opencode/rules/rules-7.md`（223 行 / 7412 B / sha256 `9DD530ADC890`）——双本。
- 现状摘要：**DIFF（17 个差异块 · 全部平台机制适配）**。差异 = subagent 类型模型（trae 两类 `parallel-sub-agent` / `general_purpose_task` 并入 opencode 单行 `general`）+ 续接机制全套（`Agent ID` + `resume` ↔ `task_id`）于 §一~§六整体置换；结构等价（净 −3 行 = 类型表合并 −1 / §二范式示例注 +1 / §五 三处 JSON 各 −1）。独立复算与 R-00 登记逐项一致（`git diff --no-index` 独立复现 17 个 `@@` 块；sha256 / 字节 / 行数三项全吻合）。

## 二、判定

- **处置码**：**D1（对齐）**——语义已适配 eureka，原样保留双本；17 块差异全部登记为设计内差异（零写，不要求字节统一）。
- **理由**（逐块归类：映射 vs 语义；判据 = 协议 §二-2 词表映射属设计内差异 + §二-3 语义对齐检验）：

| # | 差异块（trae 行号基准） | 差异要点 | 归类 |
|---|---|---|---|
| 1 | L1-3（frontmatter description） | 三类→两类 subagent；`Agent ID`/`resume`→`task_id` | 映射（类型模型+词表） |
| 2 | L15-18（§一 类型表） | 两行合并为 `general` 单行（两类型的定位/用途/约束全文并入保留）；`GN-004` 行不动 | 映射（类型模型） |
| 3 | L24-33（§二 IDENTITY / AGENT_ID_PROTOCOL） | `real_id`→`task_id（形如 ses_...）`；`resume_entry`→`task_id`；`source_of_truth`：`post_task_system_hint`→`task_tool_result` | 映射 |
| 4 | L35-38（§二 OBSERVATION_ORDER） | 观测源：post-task system-reminder → task 工具返回结果 | 映射 |
| 5 | L43-59（§二 INVALID_SOURCE/ASSERTIONS/原始范式） | `agent_id`→`task_id`；范式示例置换为 `<task id="ses_..." state="completed">`；assert 增注「（存 opencode `task_id` 值）」+1 行说明 | 映射（附注说明） |
| 6 | L63-83（§三 最小判定链全套） | `Agent ID:`/`UUID`/`resume`→`task_id`（含 FORBIDDEN / ABSENCE_PROOF） | 映射 |
| 7 | L104-109（§四 FIELDS_MIN） | 取值 `general \| GN-004`；`actual_agent_id`/`source` 措辞迁移 | 映射 |
| 8 | L112-118（§四 WRITE_TIME/WRITE_RULE） | `Agent ID`/`resume`/`UUID`→`task_id` | 映射 |
| 9 | L120-123（§四 MANDATORY_CAPTURE） | `if_seen_agent_id`→`if_seen_task_id`；抄录对象→`完整 task_id 值` | 映射 |
| 10 | L133-137（§五 首例 JSON） | `query`→`prompt`；`response_language` 移除；类型→`general`（−1 行） | 映射（参数面=两平台原生） |
| 11 | L139-144（§五 返回示例） | 系统提示 → task 工具返回格式 | 映射 |
| 12 | L149-152（§五 回填记录） | 值置换（UUID → `ses_...`） | 映射 |
| 13 | L154-156（§五 标题） | `续接同一 agent`→`续接同一子代理` | 映射（措辞） |
| 14 | L159-164（§五 续接 JSON） | `query`→`prompt`；`resume`→`task_id`；`response_language` 移除（−1 行） | 映射 |
| 15 | L171-175（§五 错误新建 JSON） | 同 #14 词表（−1 行） | 映射 |
| 16 | L179-182（§五 判定） | `resume`→`task_id`；`agent`→`子代理` | 映射 |
| 17 | L191-219（§六 失败处理全段） | `resume_used`/`previous_agent_id`/`resume_result`→`task_id_used`/`previous_task_id`/`task_id_result`；NOTE_MIN/CHECKLIST 等逐条同词表迁移 | 映射 |

  **归类合计：映射 17 / 语义 0。** 语义对齐检验（协议 §二-3）：无任何块增删规范条款；类型表合并保留了两个 trae 类型的全部定位/用途/约束语义；`response_language` 移除 = 该参数为 trae 原生而 opencode task 工具无此参数（参数面差异）；净 −3 行逐行可归因（上表 #2/#5/#10/#14/#15）。**未见规范语义漂移** → 属设计内差异，无需对齐改写。

  **运行时一致性核对（特有要点 · 登记结论）**：

  1. **续接机制一致** ✓：`.opencode` 侧 `real_id = task 工具返回结果中的 task_id（形如 ses_...）`、`resume_entry = task_id（task 工具参数）`——与当前 opencode task 工具契约一致（task 工具含 `task_id` 参数、返回携带 task_id，本会话工具契约可直读）；实派证据 = f23 tasks.md v4 回填的真实 task_id `ses_ebec33a50ffeAHYX0InP4bnFEv`（L3-R-00）/ `ses_ebec3390fffe3tAmcKQor4uyIE`（L3-S-00，2026-10-16），与 `source_pattern: task id="ses_..." / task_id` 逐字吻合。
  2. **类型模型一致** ✓：opencode 侧受控类型 = `general` + `GN-004`；当前运行时可用 agent 类型含 `general` / `GN-004`（另有 eureka/explore/Geass/Homura，属主/治理/工具类，不在本规则「受控调度类型」面）；tasks.md v4 已登记降级映射「`parallel-sub-agent` → opencode 实际类型 `general`（本执行环境无 `parallel-sub-agent` 类型名）」。
  3. **台账字段 / lineage 一致** ✓：§六 `LEDGER_APPEND`（`task_id_used` / `previous_task_id` / `task_id_result`）与 `task_id` 机制一致；f23 台账实况（`actual agent id` 列 = 真实 `ses_...` 值）与 §四 `FIELDS_MIN`（`actual_agent_id = task 工具结果里的 task_id`）一致。lineage 字段名粒度差（rules-0 §四-11 用 `previous_id` vs 本规则 §六 `previous_task_id`）在 trae 本同构存在（`previous_id` vs `previous_agent_id`）——双本镜像对称，非双本分叉（见 §五-1）。
  4. **受保护-未保护上下文矩阵**：矩阵本体在 rules-0 §四-12（R-01 判定对象）；rules-7 侧对应面 = §四 `SINKS_REQUIRED` 落点纪律——所引落点 `.trae/documents/`、`current-note.md`、spec `tasks.md` 在当前工程均存在/活跃（`Test-Path` = True + f23 四锚活跃），一致。

- **证据**：
  - R-00 `rules_diff_ledger.md` §3.4（17 块逐点明细）+ §二 #8 行（对级判定）+ §六 #15/#16 行（sha256/字节/行数全量）；
  - 本判定独立复算输出：`Get-FileHash` → `DAADFBA88BFC`/`9DD530ADC890`（与 R-00 一致）；`git diff --no-index --unified=1` → 17 个 `@@` 块；关键词计数（`-CaseSensitive`）：`.opencode` 侧 `Agent ID`=0 / `UUID`=0 / `parallel-sub-agent`=0 / `response_language`=0 / `task_id`=58，`.trae` 侧镜像（`Agent ID`=20 / `resume`=19 / `task_id`=0）；
  - f23 `tasks.md` v4（实派 task_id 回填 + 降级映射记录）；本会话 task 工具契约（task_id 参数 + 返回说明）；落点 `Test-Path` 核验（`.trae/documents`/`current-note.md` = True）。

## 三、落地计划（草案 · 本任务不执行）

- **动作**：**零写 + 差异清单登记**（D1 命名内差异；不要求字节统一，协议 §二-2）。不触发 V-f23-2 / V-f23-3；无 `.trae/rules/**` 写入动作，V-f23-4 不触发。
- **拟写文件清单**：无（零写；本 verdict 即登记落点，供 B1 收口汇总引用）。
- **变更内容（diff 级）**：登记设计内差异清单如下（17 块 · 映射类 · trae 侧行号基准）：
  1. L1-3 `三类 subagent / Agent ID / resume` → `两类 subagent / task_id`；
  2. L15-18 `parallel-sub-agent` + `general_purpose_task` 两行 → `general` 单行（两类型内容全文并入；`GN-004` 行不动）；
  3. L24-33 `visible_label`/`real_id`→`task_id（形如 ses_...）`/`resume_entry`→`task_id`/`source_of_truth` `post_task_system_hint`→`task_tool_result`/`source_pattern`/`action_on_seen`；
  4. L35-38 观测源 `post-task system-reminder` → `task 工具返回结果`；
  5. L43-59 `agent_id`→`task_id`；范式示例 → `<task id="ses_..." state="completed">`（+1 行中文注）；assert 增注「（存 opencode `task_id` 值）」；
  6. L63-83 `Agent ID:`/`UUID`/`resume` → `task_id` 全套；
  7. L104-109 取值 `general | GN-004`；`actual_agent_id`/`source` 措辞；
  8. L112-118 `Agent ID`/`resume`/`UUID` → `task_id`；
  9. L120-123 `if_seen_agent_id`→`if_seen_task_id`；抄录对象 → `完整 task_id 值`；
  10. L133-137 `query`→`prompt`；`response_language` 移除；类型→`general`（−1 行）；
  11. L139-144 返回示例 → task 工具返回格式；
  12. L149-152 值置换（UUID → `ses_...`）；
  13. L154-156 `续接同一 agent` → `续接同一子代理`；
  14. L159-164 `query`→`prompt`；`resume`→`task_id`；`response_language` 移除（−1 行）；
  15. L171-175 同 #14 词表（−1 行）；
  16. L179-182 `resume`→`task_id`；`agent`→`子代理`；
  17. L191-219 `resume_used`/`previous_agent_id`/`resume_result` → `task_id_used`/`previous_task_id`/`task_id_result`；NOTE_MIN/CHECKLIST/ONLY_CAN_CONCLUDE_UNKNOWN/FORBIDDEN_CONCLUSION/FORBIDDEN_BEFORE_POST_TASK_SCAN 逐条同词表。
- **执行前置**：无特殊项（零写；无快照需求）。本清单供 V-f23-1 判定总表汇总与 C-f23-2 收口复算引用。

## 四、复算方式

> 对齐 checklist §二 R-08 行闭合信号「每本：1 条唯一处置 + 落地差异复算」。

1. **双本比对**：`Compare-Object (Get-Content .trae\rules\rules-7.md) (Get-Content .opencode\rules\rules-7.md)` → 期望 DIFF，且差异**全部可归因**到本 verdict §三 登记的 17 块清单（无未归因）。收敛后判定口径（C-f23-2）：差异 = 0 或仅剩登记的、经判定的设计内差异。
2. **差分复现**：`git --no-pager diff --no-index --unified=1 -- .trae\rules\rules-7.md .opencode\rules\rules-7.md` → 17 个 `@@` 块。
3. **指纹复算**：`Get-FileHash -Algorithm SHA256` 双本 → `DAADFBA88BFC...` / `9DD530ADC890...`（与 R-00 §六 一致 = 未漂移）。
4. **词汇面零残留核对**：`.opencode` 侧 `Agent ID` / `UUID` / `parallel-sub-agent` / `response_language` 计数 = 0，`task_id` ≥ 1。

## 五、遗留与观察

1. **lineage 字段名粒度差（观察 · 无需动作）**：rules-0 §四-11 用 `previous_id`（双本同），rules-7 §六用 `previous_task_id`（trae 侧对应 `previous_agent_id`）——该粒度差**双本镜像对称**，非双本分叉；若未来统一命名属跨文件微调，不在 R-08 双本收敛范围。
2. **`.opencode` 侧 `resume_entry` 键名保留英文 `resume`（观察 · 无需动作）**：值已迁为 `task_id（task 工具参数）`；该键属 IDENTITY 记录结构键（语义 =「续接入口」），非机制残留。
3. **受保护-未保护上下文矩阵本体在 rules-0 §四-12**（R-01 判定对象）；R-08 已核其落点纪律面的运行时一致性（§二·4）；矩阵全文与运行时编排的深层对齐由 R-01 判定承载。
4. **待裁决策：无**（本对象不触发 D4/D5；无「待裁决」登记）。
