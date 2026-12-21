# f23 · R-00 · rules 双本差分登记册（rules_diff_ledger）

> **对照基准说明**：本登记册 = f23 支线 Route R **逐本收敛（R-01..R-09）的对照对象**。收敛以本册对应行的「差异点清单」为输入；收敛后按 `checklist.md` C-f23-2 复算——**差异 = 0（或仅剩本册登记的、经判定的设计内差异），逐条对账、无未归因**。
>
> **双本性质（读表前提）**：`.trae` 侧 = trae 环境原生词汇版；`.opencode` 侧 = opencode 适配版。两平台既有词表映射（本册多数差异的来源）：`AskUserQuestion`→`question`、`NotifyUser`→`notify_user`、`TodoWrite`→`todowrite`、`parallel-sub-agent`/`general_purpose_task`→`general`、`launch(…, task=…, context=…)`→`task(…, description=…, prompt=…)`、`Agent ID`（post-task 系统提示）+ `resume` 参数 → `task_id`（task 工具返回）。

> **修订记录 v1（2026-10-16）**：初版——R-00 双本差分登记（9 对 / 18 文件；sha256 + 逐行对比；DIFF 4 对 / SAME 5 对）。

---

## 一、头注

| 项 | 值 |
|---|---|
| 清点日期 | 2026-10-16 |
| 清点对象 | `.trae/rules/rules-0..8.md`（9 文件）+ `.opencode/rules/rules-0..8.md`（9 文件）= **18 文件 / 9 对** |
| 方法 | ① sha256 全文件字节比对（`Get-FileHash -Algorithm SHA256`；另以 Python `hashlib` 独立复算一致）。② 逐行对比（等行数对 = PowerShell 逐行位置比对；含增删对 = `git diff --no-index --unified=1` 统一差分）。③ 辅助复算 = `Compare-Object`（checklist §三 规范命令）+ 关键词计数（`Select-String`） |
| 总计 | **DIFF 4 对**（rules-0 / rules-1 / rules-5 / rules-7）；**SAME 5 对**（rules-2 / rules-3 / rules-4 / rules-6 / rules-8） |
| 物理事实 | 18 文件均 UTF-8（无 BOM）、LF 行尾（CR 计数 = 0）——**不存在行尾 / BOM / 编码类「排版差异」**；全部差异均为内容层差异 |
| 规划期观察对照 | 规划期初测（`note.md` L63、`topology.md` §三「已验证」）为 `0/1/5/7=DIFF，2/3/4/6/8=SAME`；本次**先独立完成差分**再对照，**9/9 一致**——无需标注「与规划期观察不一致」的行 |
| 收口判据对照 | `checklist.md` §二 R-00 闭合信号「18 行登记，每行含{文件, DIFF/SAME, 摘要}」→ 本册 **§二 = 9 行对级登记**（含摘要）+ **§六 = 18 行文件级登记**（含 sha256 全量），两表合计覆盖 18 文件 |

---

## 二、登记表（9 对 · 每对一行）

| # | rules-N | .trae sha256（前12） | .opencode sha256（前12） | 判定 | 差异摘要（逐点明细见 §三；行号按 trae 侧计） |
|---|---|---|---|---|---|
| 1 | rules-0 | `01A9ADFCB6EB` | `3145F7F47868` | **DIFF** | 27 个差异块 = **映射类 26 块**（`AskUserQuestion`→`question` 13 词次；`NotifyUser`→`notify_user` 14 词次；`TodoWrite`→`todowrite` 2 词次；subagent 类型 general 化 4 处；`launch(…)`→`task(…)` 调用形态 5 处；台账表 `task_id` 增注 1 处）+ **语义差异 1 处：§四-4 并行上限**（trae 保留上限常量 + 批断言；opencode 已按 2026-10-05 人类授权解锁移除）。详见 §3.1 |
| 2 | rules-1 | `30F74BB32919` | `8E5B0109B10D` | **DIFF** | 1 个差异块（L25）：`AskUserQuestion`→`question` ×1。性质：工具名映射（措辞级），无语义差异。详见 §3.2 |
| 3 | rules-2 | `3D90CD16DBB8` | `3D90CD16DBB8` | **SAME** | 字节级全同（sha256 相等），无差异 |
| 4 | rules-3 | `658870F14AD9` | `658870F14AD9` | **SAME** | 字节级全同（sha256 相等），无差异 |
| 5 | rules-4 | `718E0B1CA755` | `718E0B1CA755` | **SAME** | 字节级全同（sha256 相等），无差异 |
| 6 | rules-5 | `36B78A232D3D` | `F6A9BA42195A` | **DIFF** | 3 个差异块（L46 / L59 / L117）：`AskUserQuestion`→`question` ×3。性质：工具名映射（措辞级），无语义差异。详见 §3.3 |
| 7 | rules-6 | `7D3DC8AA71A5` | `7D3DC8AA71A5` | **SAME** | 字节级全同（sha256 相等），无差异 |
| 8 | rules-7 | `DAADFBA88BFC` | `9DD530ADC890` | **DIFF** | 17 个差异块，全篇平台机制适配：subagent 类型模型（两类合并为 `general` 单行）与续接机制全套（`Agent ID` + `resume` ↔ `task_id`）于 §一~§六整体置换；结构等价（净 −3 行）。性质：**同一规范的两平台形态适配，未见规范语义漂移**。详见 §3.4 |
| 9 | rules-8 | `EF92DF10E337` | `EF92DF10E337` | **SAME** | 字节级全同（sha256 相等），无差异 |

---

## 三、DIFF 对差异明细（逐点）

> 行号 = trae 侧行号（`git diff` 的 a/ 侧）；差异块数按 `@@` 块计；数据源可复算（命令见 §五）。
> 差异性质三分：**映射（措辞/形态级，平台词表所致）** / **语义（内容性，须收敛判定）** / **排版（本册 0 例）**。

### 3.1 rules-0（trae 477 行 / opencode 476 行；27 个差异块）

**性质总判**：27 块中 26 块为平台词汇 / 调用形态映射（无语义漂移）；**1 块（#4，L77-86）在映射之外含语义差异 1 处**（并行上限策略，见下 **B**）。

**A. 逐块清单（27 块；#4 为「映射 + 语义」混合块）**

1. L16-18（§一-3 极力挽救原则）：`触发 L3 信号（AskUserQuestion）`→`（question）`
2. L60-62（§四-2 证据链）：`不凭TodoWrite状态变更声称闭合`→`不凭todowrite…`
3. L73-75（§四-4 引言）：`parallel-sub-agent`（参数 `subagent_type='parallel-sub-agent'`）→`general`（参数同比）
4. L77-86（§四-4 代码块）：**（映射 + 语义，见 B）** `launch(subagent_type="parallel-sub-agent", task=task)`→`task(subagent_type="general", task=task)`；**且** trae 侧 `MAX_PARALLEL_PER_BATCH = 2` / `MAX_PARALLEL_GLOBAL = 3` 常量与 `assert len(tasks) <= MAX_PARALLEL_PER_BATCH` 批断言被 opencode 侧移除，代以 2026-10-05 解锁注释
5. L91-93（§四-5 引言）：`在 TodoWrite 中以 [V] 标记`→`在 todowrite 中…`
6. L95-100（§四-5 `on_v_node`）：注释 `拉起 GN-004 和 AskUserQuestion`→`和 question`；`launch(subagent_type="GN-004", context=checkpoint)`→`task(subagent_type="GN-004", prompt=checkpoint)`
7. L103-105（§四-5 `user_decision=`）：`AskUserQuestion(`→`question(`
8. L117-119（§四-6 请示闭环）：`（AskUserQuestion/NotifyUser）`→`（question/notify_user）`
9. L128-133（§四-7 `SIGNAL`）：`"action": "NotifyUser"`→`"notify_user"`；`（AskUserQuestion|NotifyUser）`→`（question|notify_user）`
10. L156-161（§四-7.1 `alignment_mode`）：`ac_carrier: NotifyUser(L2)`→`notify_user(L2)`；`AskUserQuestion(L3)`→`question(L3)`
11. L176-178（§四-7.1 `ec7_self_check`）：`AskUserQuestion(`→`question(`
12. L187-189（§四-7.1 同函数）：`AskUserQuestion(question=…, options=options)`→`question(…)`
13. L191-195（§四-7.1 同函数）：注释 `改成选择题：构筑选项 → AskUserQuestion` 与调用同步迁移
14. L197-200（§四-7.1 判断题分支）：`NotifyUser(content=…)`→`notify_user(…)`
15. L206-208（§四-7.1 EC-7 闭合条件注释）：`通过 AskUserQuestion 获得人类裁决`→`通过 question…`
16. L221-223（§四-7.1 `drift_self_check`）：`NotifyUser(`→`notify_user(`
17. L245-247（§四-7.2 `ec7_action_gate`）：`AskUserQuestion(`→`question(`
18. L273-275（§四-8.0 段）：`NotifyUser` ×2→`notify_user` ×2
19. L279-281（§四-8.0 docstring）：`不得NotifyUser`→`不得notify_user`（docstring 内）
20. L283-287（§四-8.0 `spec_plan_gn004_gate`）：`gn004_result = launch(`→`task(`；`context={`→`prompt={`
21. L298-303（§四-8.0 尾）：`NotifyUser(file_paths=[…])`→`notify_user(…)`；行末注释同步
22. L333-335（§四-8 `[SOFT_BLOCK]` 行）：`主agent拉AskUserQuestion送达人类`→`拉question`
23. L339-344（§四-8 GN-004 降级）：`通过 L2 信号（NotifyUser）`→`（notify_user）`；`通过 L2 NotifyUser`→`notify_user`
24. L401-405（§四-11 台账表）：`subagent_type` 行取值 `parallel-sub-agent / general_purpose_task / GN-004`→`general / GN-004`；`actual agent id` 行 opencode 侧**增注**「（opencode = task 工具返回的 `task_id`）」
25. L419-421（§四-11 `ledger_required` 断言）：`assert row.subagent_type in (…)` 取值同步
26. L452-458（§四-12 隔离分支）：`launch(subagent_type=…, task=…, context=…, isolate=True)`→`task(subagent_type=…, description=…, prompt=…)`（隔离语义改由「prompt 仅含受保护内容」注释承载）
27. L460-464（§四-12 复用分支）：`launch(…, context=current_context)`→`task(…, prompt=current_context)`

**B. 语义差异（1 处 · R-01 须判定处置）**

- **位置**：L77-86（§四-4 代码块，与上表 #4 同块）。
- **内容**：`.trae` 侧保留并行上限策略——`MAX_PARALLEL_PER_BATCH = 2`、`MAX_PARALLEL_GLOBAL = 3` 两常量 + `assert len(tasks) <= MAX_PARALLEL_PER_BATCH` 批断言；`.opencode` 侧已按 **2026-10-05 人类授权**解锁——常量与断言移除，代以 2 行解锁说明注释（注明「原 … 及批断言已移除；原文保真 → 变更档 `20261005_模块0_opencode并行上限解锁.md` + 改前快照」）。
- **复算**：`MAX_PARALLEL` 词次 = trae 3 / opencode 2（后者仅存于解锁注释内）；`解锁` 词次 = trae 0 / opencode 2；变更档存在性 `Test-Path` = True。
- **性质**：**内容性 / 策略性差异（非词汇映射）**——opencode 侧为版本推进后的新态，trae 侧仍为解锁前旧态；双本此点已漂移。处置归属留给 R-01（rules-0 收敛）。

### 3.2 rules-1（trae 42 行 / opencode 42 行；1 个差异块）

1. L25（`[V]` 节点注）：`触发双重闸门（GN-004独立审查 + AskUserQuestion人类裁决）`→`（GN-004独立审查 + question人类裁决）`。

**性质**：工具名映射（措辞级）×1，无语义差异。

### 3.3 rules-5（trae 168 行 / opencode 168 行；3 个差异块）

1. L46（§2.4 第 1 条）：`通过 L3 信号（AskUserQuestion）向人类报告`→`（question）`
2. L59（§2.4 代码注释）：`双检查点后未拉起AskUserQuestion → 阻断`→`未拉起question → 阻断`
3. L117（§4.2）：`触发 L3 AskUserQuestion 向人类发出执行者合规性警告`→`触发 L3 question…`

**性质**：工具名映射 ×3，无语义差异。旁证（可复算）：字节差 9201 − 9180 = 21 = 3 × 7（每处 `AskUserQuestion`→`question` 恰减 7 字节）。

### 3.4 rules-7（trae 226 行 / opencode 223 行；17 个差异块 · 全篇逐点）

**性质总判**：17 块**全部**为平台机制 / 词表适配——trae 侧机制 = post-task 系统提示 `Agent ID: <UUID>` + `resume` 参数续接；opencode 侧机制 = task 工具返回 `task_id`（`ses_...`）续接；二者承载**同一规范内容**。**未见规范语义漂移**。结构等价核算：净 −3 行 = §一表合并 −1 / §二范式示例 +1 / §五三处 JSON 各 −1。

1. L1-3（frontmatter description）：`定义三类 subagent、Agent ID 查看/回填方式，以及同一 agent 的 resume 续接范例`→`定义两类 subagent、task_id 查看/回填方式，以及同一子代理的 task_id 续接范例`
2. L15-18（§一 类型表）：`parallel-sub-agent` 与 `general_purpose_task` 两行→合并为单行 `general`（类型模型映射；`GN-004` 行不动）
3. L24-33（§二 IDENTITY / AGENT_ID_PROTOCOL）：`visible_label`、`real_id`（`Agent ID: <UUID>`→`task 工具返回结果中的 task_id（形如 ses_...）`）、`resume_entry`（`resume`→`task_id`）、`source_of_truth`（`post_task_system_hint`→`task_tool_result`）、`source_pattern`、`action_on_seen`
4. L35-38（§二 OBSERVATION_ORDER）：`read immediate post-task system-reminder`→`read task 工具返回结果中的 task_id 字段`；`match Agent ID: <UUID>`→`match task_id`
5. L43-59（§二 INVALID_SOURCE + ASSERTIONS + 原始范式示例）：`agent_id`→`task_id` 类词；`resume`/`no_system_hint`→`task_id`/`no_task_id_in_result`；assert 增注「（存 opencode `task_id` 值）」；示例 `Agent ID: <UUID> (can be used with the resume parameter…)`→`<task id="ses_..." state="completed">` + 中文注（+1 行）
6. L63-83（§三 VALID_ID / SAME_AGENT / NEW_AGENT / UNKNOWN + FORBIDDEN + ABSENCE_PROOF）：`Agent ID:`/`UUID`/`resume`→`task_id`（含 `post-task system-reminder`→`task 工具返回结果`）
7. L104-109（§四 FIELDS_MIN）：`subagent_type` 取值→`general | GN-004`；`actual_agent_id`、`source` 措辞迁移
8. L112-118（§四 WRITE_TIME / WRITE_RULE）：`首次看到真实 Agent ID`→`真实 task_id`；`resume 成功`→`task_id 续接成功`；`一旦看到 UUID`→`一旦看到 task_id`
9. L120-123（§四 MANDATORY_CAPTURE）：`if_seen_agent_id`→`if_seen_task_id`；抄录对象 `Agent ID: ... 行或完整 UUID`→`完整 task_id 值`
10. L133-137（§五 首例 JSON）：`"query"`→`"prompt"`；`"response_language": "中文"` 行移除；`subagent_type: parallel-sub-agent`→`general`
11. L139-144（§五 返回示例）：`系统提示：Agent ID: <UUID> (…)`→`task 工具返回：<task id="ses_..." …>`
12. L149-152（§五 回填记录示例）：`subagent_type: parallel-sub-agent`→`general`；`actual_agent_id: 1a3c3142-…`→`ses_ef7f47d41ffeJKvB0ouHGKQRZt`
13. L154-156（§五 标题）：`续接同一 agent`→`续接同一子代理`
14. L159-164（§五 续接 JSON）：`query`→`prompt`；`resume`→`task_id`；`response_language` 移除（−1 行）
15. L171-175（§五 错误新建 JSON）：同 #14 词表（无 resume 项；−1 行）
16. L179-182（§五 判定）：`resume 存在且等于 actual_agent_id`→`task_id 存在且等于…`；`同一 agent`→`同一子代理`
17. L191-219（§六 失败处理全段）：LEDGER_APPEND 字段 `resume_used`/`previous_agent_id`/`resume_result`→`task_id_used`/`previous_task_id`/`task_id_result`；NOTE_MIN/CHECKLIST/ONLY_CAN_CONCLUDE_UNKNOWN/FORBIDDEN_CONCLUSION/FORBIDDEN_BEFORE_POST_TASK_SCAN 逐条同词表迁移

---

## 四、SAME 对声明

rules-2 / rules-3 / rules-4 / rules-6 / rules-8：两侧 sha256 全等（见 §二 与 §六），即**字节级完全相同**——无需逐行比对，无差异、无漂移。

---

## 五、复算命令（原文 · 本册实际运行）

```powershell
# ① sha256 逐对判定（本册主判据）
foreach ($i in 0..8) { $f = "rules-$i.md"; $a = (Get-FileHash -LiteralPath "d:\eureka_agent\.trae\rules\$f" -Algorithm SHA256).Hash; $b = (Get-FileHash -LiteralPath "d:\eureka_agent\.opencode\rules\$f" -Algorithm SHA256).Hash; $v = $(if ($a -eq $b) { "SAME" } else { "DIFF" }); "$f|$v|$a|$b" }

# ② 逐行位置比对（等行数对：rules-1 / rules-5）
foreach ($f in @("rules-1.md","rules-5.md")) { $a = Get-Content -LiteralPath "d:\eureka_agent\.trae\rules\$f" -Encoding UTF8; $b = Get-Content -LiteralPath "d:\eureka_agent\.opencode\rules\$f" -Encoding UTF8; $n = [Math]::Min($a.Count,$b.Count); for ($i=0; $i -lt $n; $i++) { if ($a[$i] -ne $b[$i]) { "L$($i+1)"; "  T: $($a[$i])"; "  O: $($b[$i])" } } }

# ③ 统一差分（含增删对：rules-0 / rules-7）
git --no-pager diff --no-index --unified=1 -- "d:\eureka_agent\.trae\rules\rules-0.md" "d:\eureka_agent\.opencode\rules\rules-0.md"
git --no-pager diff --no-index --unified=1 -- "d:\eureka_agent\.trae\rules\rules-7.md" "d:\eureka_agent\.opencode\rules\rules-7.md"

# ④ 独立复算（Python hashlib；sha256 / 字节 / 行数）
python -c "
import hashlib
paths = []
for n in range(9):
    f = f'rules-{n}.md'
    paths.append(('trae', f, r'd:\eureka_agent\.trae\rules\%s' % f))
    paths.append(('opencode', f, r'd:\eureka_agent\.opencode\rules\%s' % f))
for side, f, p in paths:
    b = open(p, 'rb').read()
    print(f'{f}|{side}|{hashlib.sha256(b).hexdigest()[:12].upper()}|bytes={len(b)}|lines={b.count(chr(10).encode())}')
"

# ⑤ checklist §三 规范复算（B1 收口复核用；本次已运行，9/9 与本册一致）
0..8 | ForEach-Object { $n=$_; $a=".trae/rules/rules-$n.md"; $b=".opencode/rules/rules-$n.md"; $d=Compare-Object (Get-Content $a) (Get-Content $b); if($d){"rules-$n DIFF"}else{"rules-$n SAME"} }

# ⑥ 关键词计数（rules-0 语义差异点旁证；-CaseSensitive 逐词）
#    AskUserQuestion: trae 13 / opencode 0；NotifyUser: 14 / 0；TodoWrite: 2 / 0（todowrite: 0 / 2）；
#    launch(: 5 / 0；parallel-sub-agent: 5 / 0；general_purpose_task: 2 / 0；MAX_PARALLEL: 3 / 2；解锁: 0 / 2
```

---

## 六、附录：18 文件级登记（sha256 全量 · 补「18 行登记」收口口径）

| # | 文件 | sha256（全量） | 字节 | 行数 | 对判定 |
|---|---|---|---|---|---|
| 1 | `.trae/rules/rules-0.md` | `01A9ADFCB6EB5DD1A8CD47E8411C07722A593F54860D16EA90D315224A947FBB` | 26549 | 477 | DIFF |
| 2 | `.opencode/rules/rules-0.md` | `3145F7F47868F443DC17D5E12CD717A7B5D11410C7A63B74217B78248836ADBF` | 26502 | 476 | DIFF |
| 3 | `.trae/rules/rules-1.md` | `30F74BB3291958610CB6BEF073C248859F640C3C7FA961417D41AD83DEA56E58` | 2756 | 42 | DIFF |
| 4 | `.opencode/rules/rules-1.md` | `8E5B0109B10DDA663C4B007F2BD44BFF5837B8EED014917E1B1797E68AB7C26F` | 2749 | 42 | DIFF |
| 5 | `.trae/rules/rules-2.md` | `3D90CD16DBB8B9DC22061F6B0D268C3A6BBFF5F89915DD688723356210FCAF2A` | 2479 | 59 | SAME |
| 6 | `.opencode/rules/rules-2.md` | `3D90CD16DBB8B9DC22061F6B0D268C3A6BBFF5F89915DD688723356210FCAF2A` | 2479 | 59 | SAME |
| 7 | `.trae/rules/rules-3.md` | `658870F14AD9C50587297236DA39C11412F333C8145C1397B4B6A8EECC2B7A80` | 4823 | 128 | SAME |
| 8 | `.opencode/rules/rules-3.md` | `658870F14AD9C50587297236DA39C11412F333C8145C1397B4B6A8EECC2B7A80` | 4823 | 128 | SAME |
| 9 | `.trae/rules/rules-4.md` | `718E0B1CA755928B01A6447613CE45F5267069F95FA550BEC906774121A97125` | 6144 | 96 | SAME |
| 10 | `.opencode/rules/rules-4.md` | `718E0B1CA755928B01A6447613CE45F5267069F95FA550BEC906774121A97125` | 6144 | 96 | SAME |
| 11 | `.trae/rules/rules-5.md` | `36B78A232D3DBFE18904E4459707B480812E612AAC1B0B28498E4AC4DC88A9C4` | 9201 | 168 | DIFF |
| 12 | `.opencode/rules/rules-5.md` | `F6A9BA42195ADBFCEC5F9D412D71D603D926DE5B34515FFB41E51AF63AB0D0F1` | 9180 | 168 | DIFF |
| 13 | `.trae/rules/rules-6.md` | `7D3DC8AA71A5AB8F0C4656D2576EBE4B0C85A54F771945654E3ACB0262991C3A` | 7691 | 185 | SAME |
| 14 | `.opencode/rules/rules-6.md` | `7D3DC8AA71A5AB8F0C4656D2576EBE4B0C85A54F771945654E3ACB0262991C3A` | 7691 | 185 | SAME |
| 15 | `.trae/rules/rules-7.md` | `DAADFBA88BFC78FCD0DB66910CBE2106F87B27434415F871D235EB71B7024EAB` | 7503 | 226 | DIFF |
| 16 | `.opencode/rules/rules-7.md` | `9DD530ADC89022350F9450B8C06F322031EC0F2EACEE86E82EF8A15F432FB402` | 7412 | 223 | DIFF |
| 17 | `.trae/rules/rules-8.md` | `EF92DF10E3370C123AD4F70EDBAC8400540F9EE5319A881C1F0E9F0A6A3D9331` | 20440 | 276 | SAME |
| 18 | `.opencode/rules/rules-8.md` | `EF92DF10E3370C123AD4F70EDBAC8400540F9EE5319A881C1F0E9F0A6A3D9331` | 20440 | 276 | SAME |

> 行数 = LF 计数（两法一致：PS `Get-Content -Encoding UTF8` 计数 / Python `\n` 计数）；字节 = 文件实际大小（`Get-ChildItem Length` 与 Python `len(bytes)` 一致）。
