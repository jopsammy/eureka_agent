# f37 漂移修复（规划期）· 语料盘点叶 A · REPORT

> 角色：只读语料盘点叶 A（由 GL-DR 拉起）。**本文件只陈述取证事实，不含任何"应如何改"的方案裁决。**
> 生成脚本：`test_reports/f37/drift/A/tools/f37drift_census_A.py`（只读扫描 + 单次 hard deadline 100s）
> 数据工件：`test_reports/f37/drift/A/census.json`（逐文件全量）、`test_reports/f37/drift/A/commands.md`
> 运行：`python -X utf8 "D:\eureka_agent\test_reports\f37\drift\A\tools\f37drift_census_A.py"`（实测 `elapsed_s=0.08`，见 §六）

---

## 一、语料盘点（census.json 摘要）

### 1.1 四组语料目录

| 组 | 路径 | 口径 |
|---|---|---|
| A1 | `.trae/documents/archive/anchors/legacy/*.md` | 87 个 `.md`；其中 `index.md` = **非锚点索引文件**（无 anchor 块） |
| A2 | `test_reports/f37/hsg/h14/documents/*.md` | 44 个 `.md`，全部含 1 个 anchor 块 |
| A3 | `test_reports/f37/hsg/new_standard/documents/*.md` | 86 个 `.md`，全部含 1 个 anchor 块 |
| A4 | `.eureka/.anchors/specs/F701_eureka-prokaryon@v2/F701_ANCHOR.md` | 单文件，1 个 anchor 块，`claims=2` |

**A1 与 A3 的关系（实测）**：A1 与 A3 的 86 个同名文件**逐字节完全一致**（sha256 比较：common=86，identical=86，diff=0）；A1 额外多一个 `index.md`（A3 无）。即 A3 = A1 去掉 `index.md` 的字节级副本。

**统计口径说明**：`start_line` 的 min/median/max **只在含块文件（blocks≥1）上计算**；`files` 计数含无块文件。A1 的 `index.md`（无块）计入 `files=87` 与 `no_block_files=1`，但不进入 start_line 统计。

### 1.2 每组关键数字

| 组 | 文件数 | 无块数 | 多块数 | 含块文件 | start_line min | median | max | 块 start 在前 15 行内 | 块**结束**在末尾 10 行内 | 块 **start** 在末尾 10 行内 |
|---|---|---|---|---|---|---|---|---|---|---|
| A1 | 87 | 1（`index.md`） | 0 | 86 | 27 | 27 | 27 | 0 | **0** | 0 |
| A2 | 44 | 0 | 0 | 44 | 83 | 91 | 110 | 0 | **44** | 0 |
| A3 | 86 | 0 | 0 | 86 | 27 | 27 | 27 | 0 | **0** | 0 |
| A4 | 1 | 0 | 0 | 1 | 55 | 55 | 55 | 0 | **1** | 0 |

> 「末尾 10 行内」给出两个口径以防歧义：**按块结束行**（block 的 `end_line` 落在最后 10 行）与**按块起始行**。块体约 42 行，物理上不可能整体落在末尾 10 行内，故主口径取「块结束行在末尾 10 行内 = 块一直延伸到文件末」。

### 1.3 位置分布实测（关键事实）

- **A1 / A3**：86 个文件**块位置完全一致** = `start_line=27 / end_line=68`；`preamble_lines=26`；`remaining_after_block=22`（块之后尚有 22 行正文：`## 声明说明` / `## 证据与出处` / `## 迁移注记`）。样例 `S3a_Case8_anchor-01.md`（total=90）：块 27–68，69–90 为正文。
- **A2**：44 个文件块 `start_line` 分布 83–110（min `f24-beta-final-freeze.md`=83，max `f37-homura-s-gun.md`=110），`remaining_after_block=0`（全部**块到文件末尾**）。
- **A4**：块 `start_line=55 / end_line=180`（total=180），`remaining_after_block=0`（块在末尾）。

### 1.4 字段/结构分布

| 组 | schema | scope | claims 条数 | 含 `# ` 一级标题 | 含"声明块/头部/header"二级标题 | 含 `body_hash` | JSON 解析异常 |
|---|---|---|---|---|---|---|---|
| A1 | `anchor/v1` ×86；`None` ×1(index) | `f37/b7` ×86 | 1 ×86 | 87/87 | **0/87** | 86/87 | 0 |
| A2 | `anchor/v1` ×44 | `f37/homura-s-gun` ×44 | 1 ×44 | 44/44 | **44/44** | 44/44 | 0 |
| A3 | `anchor/v1` ×86 | `f37/b7` ×86 | 1 ×86 | 86/86 | **0/86** | 86/86 | 0 |
| A4 | `anchor/v1` ×1 | `s5` ×1 | 2 ×1 | 1/1 | **1/1** | 1/1 | 0 |

> 逐文件全量（file / total_lines / block start-end / preamble / remaining / schema / scope / claims / has_h1 / has_decl_h2）见 `census.json` → `groups.<A1|A2|A3|A4>.files[]`。

---

## 二、位置口径取证（文件:行，只读引用原文）

### 2.1 `modules/模块13_Homura-s-gun锚点契约/extractors/l0_declared.py`

| 事实 | 文件:行 | 原文（节录） |
|---|---|---|
| fence 正则**不锚定绝对行号** | `l0_declared.py:13-14` | `FENCE_OPEN = re.compile(r"^\s{0,3}`{3,}\s*anchor\s*$")` / `FENCE_CLOSE = re.compile(r"^\s{0,3}`{3,}\s*$")` |
| "全文扫块"循环：从第 0 行走到末尾，任何位置出现 fence 都收块 | `l0_declared.py:59-81`（循环 `while i < n` 在 64 行；`blocks.append(...)` 在 75-77 行） | `blocks.append({"start": start, "end": j, "content": "".join(lines[start + 1 : j])})` |
| **完全不校验位置**：只校验「有块 / 块数≤1」，不校验 start 是否为 0/n | `l0_declared.py:108-115` | `blocks, _ = extract_blocks(raw)` … `if not blocks:` … `if len(blocks) > 1:` … `block = blocks[0]` |
| 唯一用到位置处仅用于**报告 span**，不作判定 | `l0_declared.py:89-90` + `134` | `"start_line": block["start"] + 1, "end_line": block["end"] + 1` / `span = _span(block)` |
| **不解析任何"头部"**：全文无 header/头部 相关解析分支（仅按 fence 扫描） | `l0_declared.py:104-159` | `parse_block` 直接 `json.loads(block["content"])`，无标题/header 语义 |

### 2.2 `modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py`

| 事实 | 文件:行 | 原文（节录） |
|---|---|---|
| `extract_blocks` 取块与 l0 同构，位置无关 | `anchor_validate.py:185-205` | `blocks.append({"start": start, "end": j, "content": "".join(lines[start + 1 : j])})` |
| **`body_hash_of` 剔除块行后拼接，位置无关** | `anchor_validate.py:208-210` | `body = "".join(lines[: block["start"]] + lines[block["end"] + 1 :])` / `return sha256_bytes(body.encode("utf-8"))` |
| 取 `blocks[0]`，只记录 `anchor_block_line`，**不校验位置是否在末尾** | `anchor_validate.py:744-746` | `block = blocks[0]` / `block_start_line = block["start"] + 1` / `result["anchor_block_line"] = block_start_line` |
| body_hash 计算调用 | `anchor_validate.py:759` | `computed_body_hash = body_hash_of(lines, block)` |
| 仅有的"唯一性"约束是**块数**（DOC-UNIQUE），不是位置 | `anchor_validate.py:738-742` + `747-757` | `no ```anchor block found` / `more than one ```anchor block in one document` |

### 2.3 `modules/模块13_Homura-s-gun锚点契约/ui/live_snapshot.py`

| 事实 | 文件:行 | 原文（节录） |
|---|---|---|
| 调用 `extract_l0` 的位置 | `live_snapshot.py:70`（import）、`:271`（调用） | `from extractors.l0_declared import extract_l0` / `result = extract_l0(path)` |
| 对 `blocks_found` 的断言 = **只断言数量为 1**，不涉及位置 | `live_snapshot.py:275-276` | `if result.blocks_found != 1:` / `raise SnapshotRefusal("DRAFT_BLOCK_MISMATCH", f"blocks={result.blocks_found}")` |
| 快照载荷只透出 blocks_found 计数 | `live_snapshot.py:326` | `payload = {"blocks_found": result.blocks_found, "claims": len(claims), "scope": scope}` |

### 2.4 模板 `modules/模块13_Homura-s-gun锚点契约/templates/anchor_doc_template.md`

| 事实 | 文件:行 | 原文 |
|---|---|---|
| **"置于文档末尾"原文** | `anchor_doc_template.md:31` | `## 三、声明块（全文唯一，置于文档末尾）` |
| 「一份文档最多一个 fenced anchor 块」 | `anchor_doc_template.md:10` | `1. **一份文档最多一个 fenced \`anchor\` 块**；块内 \`claims[]\` 承载全部声明。不建 sidecar、不建逐锚点文件。` |
| body_hash 定义（剔除整块） | `anchor_doc_template.md:19` | `10. **\`body_hash\`**：本文件**剔除整个 \`anchor\` 块后**正文的 \`sha256\` 摘要。…块内改写不改变 \`body_hash\`。` |
| claim 必填 14 项 | `anchor_doc_template.md:15` | `必填字段 = 14 项 …：id / subject / claim_type / asserted_status / asserted_by / asserted_at / generation / supersedes / status / body_hash / evidence / authority / valid_until / provenance` |

### 2.5 契约 schema `public/schema/anchor/anchor.schema.json`（权威字段口径）

| 事实 | 文件:行 | 原文（节录） |
|---|---|---|
| 顶层只允许 `schema/scope/claims`，`additionalProperties:false` | `anchor.schema.json:7-12` | `"additionalProperties": false, "required": ["schema","scope","claims"]` |
| claims 聚合：一份文档一个块承载全部 claims | `anchor.schema.json:28` | `"One document-level block carries all claims."` |
| claim 必填 14 项（权威枚举） | `anchor.schema.json:191-206` | `required: id, subject, claim_type, asserted_status, asserted_by, asserted_at, generation, supersedes, status, body_hash, evidence, authority, valid_until, provenance` |
| body_hash 语义：剔除整块（含 fence 行）、块内改写不变、正文改写变 | `anchor.schema.json:277` | `sha256 of the document body with the whole ```anchor block (fence lines included) removed, LF-normalized, UTF-8. Editing the anchor block does not change it; editing the body does.` |

### 2.6 "位置无关"直接证据小结

1. 正则 `FENCE_OPEN`/`FENCE_CLOSE`（`l0_declared.py:13-14`、`anchor_validate.py:81-82`）按**单行字符串**匹配，`^` = 该行行首，**不含任何绝对行号约束**。
2. 扫块循环从 `i=0` 递增到 `n`，**在任意行命中 fence 即收块**（`l0_declared.py:64-80`、`anchor_validate.py:191-204`）。
3. `body_hash_of` 用 `lines[:start] + lines[end+1:]` **剔除块行后拼接**（`anchor_validate.py:209`）——只依赖块的对数区间，不依赖块的绝对位置。
4. 全文无任何"块必须在首/在尾"的校验分支：`parse_block`（`l0_declared.py:104-159`）与 `validate_document`（`anchor_validate.py:686-1006`）均只判「有块/唯一块」。
5. `live_snapshot.py:275-276` 只断言 `blocks_found == 1`。

---

## 三、旧 `anchor` 块 vs "anchor-header" 差异清单（**只写现状**）

> ⚠️ **术语核验**：全仓检索字面量 `anchor-header` / `anchor_header` = **0 命中**（检索范围 `modules/模块13_Homura-s-gun锚点契约`、`test_reports/f37`、`.trae/specs`；见 §六 commands.md 命令 C5）。因此**不存在名为 `anchor-header` 的代码/契约标识**。下表的"header/头部"取自**可观测的两处相反惯例**：`index.md:3` 称块在"文档头部"，模板 `anchor_doc_template.md:31` 称"置于文档末尾"。二者是文本惯例冲突，非两个不同的代码产物。

| 维度 | 现状（实测） | 证据 |
|---|---|---|
| **载体** | 均为 markdown 内**唯一一个 fenced ```` ```anchor ```` 块**（A1/A2/A3/A4 全部 blocks=1，多块=0） | census §1.2；`l0_declared.py:13-14` |
| **位置（实测分布）** | A1/A3：块在**前部**（27–68，后面还有 22 行正文）；A2/A4：块在**末尾**（remaining=0） | census §1.3 |
| **位置（文本惯例）** | **冲突**：`index.md:3` = "文档头部"；`anchor_doc_template.md:31` = "置于文档末尾"；代码**两者皆不校验** | `index.md:3`；`anchor_doc_template.md:31`；§二 |
| **schema 标识** | 统一 `anchor/v1`（顶层 `schema` const） | `anchor.schema.json:14-17`；census §1.4 |
| **顶层字段集** | `schema` / `scope` / `claims`（且 `additionalProperties:false`，额外字段被拒） | `anchor.schema.json:7-12` |
| **claim 必填字段集** | 14 项：`id, subject, claim_type, asserted_status, asserted_by, asserted_at, generation, supersedes, status, body_hash, evidence, authority, valid_until, provenance` | `anchor.schema.json:191-206`；模板 `:15` |
| **body_hash 剔除对象** | 剔除**整个 fenced `anchor` 块（含两条 fence 行）**后的正文；LF 归一化、UTF-8 | `anchor.schema.json:277`；`anchor_validate.py:209`；模板 `:19` |
| **claims 聚合方式** | **一份文档一个块承载全部 `claims[]`**；块数强制为 1（DOC-UNIQUE by count） | `anchor.schema.json:28`；`l0_declared.py:111-114`；`anchor_validate.py:747-757` |

---

## 四、哈希语义实测

### 4.1 声明的 `body_hash` vs 实算（剔除整块后 sha256）

脚本按 `anchor_validate.py:208-210` 同口径实算：`sha256( "\n".join(块前所有行 + 块后所有行) )`（LF 归一化、UTF-8），与文件内 claim 的 `body_hash` 逐字比较。

| 组 | 抽样文件 | 块行 | 声明 body_hash | 实算 | 一致? |
|---|---|---|---|---|---|
| A1 | `S3a_Case8_anchor-01.md` | 27–68 | `sha256:7e276b1c…554c7379` | `sha256:7e276b1c…554c7379` | ✅ |
| A1 | `S5_test_anchor-01.md` | 27–68 | `sha256:4325b4a6…68096fa9` | `sha256:4325b4a6…68096fa9` | ✅ |
| A1 | `sandbox_sanguo-demo_anchor-01.md` | 27–68 | `sha256:75d1967b…7a13fd59aea` | `sha256:75d1967b…7a13fd59aea` | ✅ |
| A2 | `f37-homura-s-gun.md` | 110–166 | `sha256:b544fed0…3bbccfb7` | `sha256:b544fed0…3bbccfb7` | ✅ |
| A2 | `s5-finalization.md` | 90–141 | `sha256:2dfbe6a8…c17bbb2fa9` | `sha256:2dfbe6a8…c17bbb2fa9` | ✅ |
| A2 | `f12-anchor-system.md` | 86–142 | `sha256:5c7d1dc3…4d0509c944e` | `sha256:5c7d1dc3…4d0509c944e` | ✅ |

**一致计数 = 6 / 不一致计数 = 0**（不一致样例：无）。全量哈希见 `census.json → hash_test.sample_results`。

### 4.2 反事实验证（临时副本，入 `C:\Users\jopsa\AppData\Local\Temp\opencode\` 语义，实际在内存字符串上做，不落仓）

对同一 6 个样本做两组对照：

| 变异位置 | 结果 | 计数 |
|---|---|---|
| **块内改 1 个字符**（在块首内容行末追加 `X`） | `body_hash` **不变** | 6/6 `changed=false` |
| **正文（块外）改 1 个字符**（文件首字符前插 `Y`） | `body_hash` **改变** | 6/6 `changed=true` |

⇒ 双跑成立：`body_hash` 对**块外**变化敏感、对**块内**变化不敏感，与 schema `anchor.schema.json:277` 与模板 `:19` 的语义描述一致（**非恒真**，器械自检通过）。数据见 `census.json → hash_test.counterfactuals`。

---

## 五、写面自证（实际写过的文件绝对路径）

本叶**只写**以下 4 个文件（全部位于授权写面 `test_reports/f37/drift/A/`）：

1. `D:\eureka_agent\test_reports\f37\drift\A\tools\f37drift_census_A.py`
2. `D:\eureka_agent\test_reports\f37\drift\A\census.json`
3. `D:\eureka_agent\test_reports\f37\drift\A\REPORT.md`
4. `D:\eureka_agent\test_reports\f37\drift\A\commands.md`

**未写**：`modules/**`、`public/**`、`.anchors/**`、`.eureka/**`（含 A4 源文件）、`cherry-studio-v1.9/**`、`.trae/specs/**`、`.trae/documents/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`。**未执行**任何 git 操作、dev/live/测试装置、核/桥重启、可见窗进程。

---

## 六、BLOCKED / 当前不可判定项

1. **`anchor-header` 字面量：当前不可判定（不存在）。** 全仓检索 0 命中（命令见 `commands.md` C5）。故 §三 无法给出"旧 anchor 块 vs 新 anchor-header"的代码级对照；已改以**可观测的文本惯例冲突**（`index.md:3` "头部" vs `anchor_doc_template.md:31` "末尾"）如实列出，不含推测。
2. **无其他 BLOCKED 项。** 四组路径全部存在且可读；无解析异常（census `json_parse_error` 全为 `None`）。

---

## 七、复算入口

- 全量逐文件数据：`census.json`（`groups.A1/A2/A3/A4.files[]`）。
- 复跑脚本（只读，≤100s hard deadline）：`python -X utf8 "D:\eureka_agent\test_reports\f37\drift\A\tools\f37drift_census_A.py"`。
- 精确命令与预期输出：`commands.md`。
