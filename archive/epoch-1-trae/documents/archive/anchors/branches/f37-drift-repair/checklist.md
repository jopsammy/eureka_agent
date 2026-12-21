# f37 漂移修复 · 证据面（checklist.md）

> **状态**：规划（L2）。本文件是**判据 ↔ 证据**双向覆盖表；每条判据至少一条证据；未映射测试不得合入。**本批未执行任何用例（除了已完成的只读取证 A/B/C），未宣称任何闭合。**

---

## 〇、三段交接

### (1) 工程过程

1. 从 spec §六 D-1~D-15 反推通道 A / 通道 B 用例。
2. 为每案设计**红先证（两跑制）**与**器械自检**；缺一即 `UNDECIDABLE`。
3. 登记 GN-004 / 人类门、证据路径、三值状态、停止条件。
4. 本批已落地的证据 = 只读取证（`test_reports/f37/drift/{A,B,C}/**`），不是用例执行结果。

### (2) 交接状态

- D-1（契约定稿）**已具备（本 spec §二）**；其余 D-2~D-15 **未执行**。
- 通道 A / B **未运行**；修复批只跑了 F40 适配器下的两项只读证据（A 盘点 + 载体清单，PASS），**不构成通道 A/B 通过**。

### (3) 最终结果

- 判据/用例/证据路径/三值/门已定义；无运行期证据。

---

## 一、判据 ↔ 证据（双向覆盖）

| 判据 | 内容 | 通道 A | 通道 B | 证据路径（计划） | owner | 当前 |
|---|---|---|---|---|---|---|
| **D-1** | 目标契约定稿（AH-POS 五条 + 字段集 + 退役/豁免 + body_hash P1–P4） | — | — | `spec.md §二` + `drift/schema/anchor_header.schema.json` | 叶 P1 | **已具备（草案在 spec；schema 文件未建）** |
| **D-2** | 位置可机判：11 fixture 精确 `rule+pointer` | A-D2 | — | `drift/wp2/position_matrix.json` | 叶 P2 | 未执行 |
| **D-3** | body_hash 三性质（位置无关/正文敏感/迁移不变） | A-D3 | — | `drift/wp2/bodyhash_triple.json` | 叶 P2 | 未执行（取证侧 V7/V8 已证前提） |
| **D-4** | archive 豁免是谓词；活跃 claim 不放宽 | A-D4 | — | `drift/wp2/exemption_predicate.json` | 叶 P2 | 未执行 |
| **D-5** | 策略三档 × 三种文档状态 = **9 格**（P2-7）逐格期望正确；`off` = 代码级回退（header-only 文档 = 旧路径拒绝） | A-D5 | — | `drift/wp1/policy_matrix.json` | 叶 P1 | 未执行 |
| **D-6** | Homura 11 条编号不变 + 两处增补 + 双侧同文 + 拒绝写入 | A-D6 | B-D2 | `drift/wp3/**` | 叶 P3 | 未执行 |
| **D-7** | 声明头段进入 prompt，字段齐全；预算/remainder 正确 | A-D7 | B-D1 | `drift/wp5/inject_contract.json` | 叶 P5 | 未执行 |
| **D-8** | 拼接不重算 meaning/action、不动 fold/root | A-D8 | — | `drift/wp5/no_rereg.json` | 叶 P5 | 未执行 |
| **D-9** | 迁移守恒 **逐文件分类计数** 219=131+87+1（迁移前 218）；0 双载体；0 字节漂移；幂等；I-MIG-6 块 JSON 深度相等；世代唯一（基线 86 组三重重复 + 新增冲突 0）；**既有 L-03 残留 = 24** | A-D9 | — | `drift/migration/conservation.json` | 叶 P4a/b | 未执行 |
| **D-10** | 双通道 A/B 全绿 + 红先证 + 器械自检 | 全部 | 全部 | `drift/verify/**` | 叶 V1/V2 | 未执行 |
| **D-11a** | `EUREKA_HSG_HEADER=off` **代码级回退**（9 格矩阵的 `off` 行） | A-D11a | — | `drift/wp1/rollback_off.json` | 叶 P1 | 未执行 |
| **D-11b** | **数据级回退**：`backup/<sha256>.md` 校验后还原 | A-D11b | — | `drift/migration/rollback_data.json` | 叶 P4a/b | 未执行 |
| **D-12** | GN-004 通过 + 人类 `[V]` 签收 | — | — | 本目录 + 审查记录 | GL-DR | G-DRIFT-0 已拉（CAUTION-PASS）；修复后**待完整复审**；人类未发生 |
| **D-13** | 正文散文一致性（P1-6）：(a) 最小正文改写 + 新 generation/supersedes 或 (b) 登记已知残留 | A-D13 | — | `drift/migration/prose_consistency.json` | 叶 P4a/b | 未执行（待 `[V]-1`） |
| **D-14** | 生成器对齐（P1-7）：重生成后顶部 header + 散文一致 + `enforce` 下 AH-* 域 0 block（L-03 既有残留 24 不计入） + 幂等 | A-D14 | — | `drift/wp4g/regen.json` | 叶 P4G | 未执行 |
| **D-15** | adapter 契约（P1-14）：`input_kind` 新增 header 类型（CH-DRIFT-3，MINOR） | A-D15 | — | `drift/wp6/adapter_contract.json` | Geass/叶 P1 | 未执行 |
| **D-16** | 活跃过滤（P1-G）：WP2b 在 `state_vector`/`fold` 按 `RETIRED_CARRIERS` 排除 `@v2`；`@v2` 不在活跃集、`@v3` 在、同键 `uniqueness_violations=0` | A-D9-10 | — | `drift/wp2b/active_filter.json` | 叶 P2b | 未执行 |

- **【2026-11-12 校正 · append-only · M3 人类裁决】** D-9 守恒改为 **`222 = 135 + 87 + 0`**（原 `219 = 131 + 87 + 1` 保留作历史、不作验收值）；D-16 的 `@v3` 断言失效，改为「`@v2` 已删除、`RETIRED_CARRIERS` 为空、`AH-RETIRED-MANIFEST` = 0」。依据：人类裁决**删除 FIXATION、删除 @v2、五份固定文档就地加机械头、不建 @v3**。

---

## 二、通道 A（机械化，受控环境）

> 全部经 `test_reports/_harness/test_entry_adapter.py` 唯一入口执行（§4.13 F40）；缺 `time_wall` 的委派 = 无效。

### A-D1 契约 schema

| ID | 用例 | 判据 | 红先证（必败） | 器械自检 |
|---|---|---|---|---|
| A-D1-01 | `anchor-header/v1` 合法文档 | schema 校验通过；14 必填齐全 | 删 `asserted_at` → 必拒 | 文件存在 + 块命中=1 |
| A-D1-02 | 非法：`schema` 值写成 `anchor/v1` | `AH-SCHEMA` 精确 pointer | 改回合法值 → 必红 | 解析成功 |
| A-D1-03 | 非法：写 notary 派生字段 | `additionalProperties:false` 拒绝 | 删该字段 → 通过 | 字段名可检索 |

### A-D2 位置矩阵（11 fixture，**核心**）

| ID | fixture | 期望 |
|---|---|---|
| A-D2-01 | 无 front matter、无 H1、块在第 1 行 | **PASS** |
| A-D2-02 | 有 front matter + 单 H1 + 空行 + 块 | **PASS** |
| A-D2-03 | 单 H1 + 块（无空行） | **PASS** |
| A-D2-04 | 块在首个 `## ` 之后 | `AH-POSITION` |
| A-D2-05 | 块在文末 | `AH-POSITION` |
| A-D2-06 | 两个 header 块 | `AH-MULTI` |
| A-D2-07 | header + 旧 `anchor` 并存 | `AH-DUAL` |
| A-D2-08 | 只有旧 `anchor`（活跃 claim） | **唯一主码 `AH-RETIRED`**（`warn`=warn / `enforce`=block；`AH-MISSING` 被主码优先级抑制，记入 `also[]`） |
| A-D2-09 | 块前有普通正文段落（无 `##`） | `AH-POSITION` |
| A-D2-10 | **无 header 且无旧 `anchor`**（活跃文档） | `AH-MISSING`（`warn`）/ block（`enforce`） |
| A-D2-11 | header 存在但 `body_hash` 与复算不符 | `AH-BODYHASH` block |

- **红先证**：对 A-D2-01 断言 `rule == "AH-POSITION"` → 必须 `AssertionError`；对 A-D2-05 断言 `rule == ""` → 必须 `AssertionError`。
- **器械自检**：每个 fixture 实际被读入（文件字节数 >0、块命中数按期望）、校验函数被调用（计数 >0）。

### A-D3 body_hash 三性质

| ID | 用例 | 判据 | 红先证 | 自检 |
|---|---|---|---|---|
| A-D3-01 | 同一 doc 三位置（头/中/尾） | `body_hash` 三者相等 | 断言不等 → 必红 | 三次实算各有输出 |
| A-D3-02 | 块内改 1 字符 | `body_hash` 不变 | 断言变 → 必红 | 改动字节可回读 |
| A-D3-03 | 正文改 1 字符 | `body_hash` 变化 | 断言不变 → 必红 | 同上 |
| A-D3-04 | 130 份真实文件迁移前后 + `@v3` 单列 | **130/130 逐字节相等**（M1 86 + M2 44）；`@v3` 是新建世代，比较对象 = `@v2` 对应 claim 的 `body_hash` 基线（单独断言，不混入 131） | 人为插入一个空行 → 必红 | 前后行数一致；`@v3` 基线可回读 |

### A-D4 archive 豁免谓词

| ID | 用例 | 期望 | 红先证 | 自检 |
|---|---|---|---|---|
| A-D4-01 | archived + structured + file + authority none | 豁免成立（不报 AH-RETIRED/POSITION） | 把 status 改 `declared` → 必报 | 谓词被调用 |
| A-D4-02 | **active** + structured 旧载体 | 必报（不放宽） | 改成 archived → 必绿 | 同上 |
| A-D4-03 | archived + **craft** claim_type | 必报（不豁免；沿用 L-04 gate：`claim_type ∉ {closure,evidence}`） | 改 `claim_type=closure` → 豁免成立（必绿） | 同上 |
| A-D4-04 | **归档 claim 在归档路径之外**（把 legacy 文档复制到 `new_standard/documents/`，claim 字节相同） | **必报（不豁免；路径护栏生效）**；主码按优先级为 **`AH-RETIRED` block**（旧 `anchor` 载体），`AH-MISSING` 记入 `also[]` | 把路径改回 `archive/anchors/legacy/**` → 豁免成立（必绿） | 两份同名文件 sha256 相同 + 谓词被调用 |

> 注（P1-2 / P1-B）：文档级豁免 = **路径护栏**（仅 `.trae/documents/archive/anchors/legacy/**` 或精确 `test_reports/f37/hsg/h05/legacy-86.anchor.draft.md`）**且**该文档全部 claim 均满足 `is_archived_legacy(claim)`（claim_type ∈ {closure,evidence} + status=archived + provenance=structured + authority.kind=none + evidence 全为 kind=file 且 ref ∈ `.anchors/`）；**任一不满足 ⇒ 文档不豁免**。`new_standard/documents/**` 的 86 份归档 claim 副本**不得豁免**。不得实现为"整篇文档级放宽"或按 `status` 单字段豁免。

### A-D5 策略矩阵（P2-7：3 档 × 3 文档状态 = **9 格**，逐格写死期望）

| `EUREKA_HSG_HEADER` | ① 只有旧 `anchor`（活跃） | ② 只有 header（正确位置） | ③ header 错位 |
|---|---|---|---|
| `off` | **PASS**（旧路径解析） | **拒绝：`DOC-UNIQUE（旧校验器；UI DRAFT_BLOCK_MISMATCH）`**（旧路径无载体；不产生 AH-*；注入层跳过） | **拒绝：`DOC-UNIQUE（旧校验器；UI DRAFT_BLOCK_MISMATCH）`**（同上，不校验位置） |
| `warn` | `AH-RETIRED` warn（主码；另记 `legacy_carrier` info） | **PASS** | `AH-POSITION` **block** |
| `enforce` | `AH-RETIRED` **block** | **PASS** | `AH-POSITION` **block** |

- **`off` 语义（P1-8）**：`off` 只回退**代码行为**，不回退数据；对已迁移（header-only）文档必然拒绝，**"完全回退"仅对未迁移语料成立**；数据回退走 A-D11b。
- **红先证**：断言 `warn` 下旧载体为 block → 必红；断言 `off` 下 header-only 为 PASS → 必红。
- **自检**：三档各实际读取环境变量一次（打印生效值）→ 证明开关被读到；9 格逐格记录 `policy × doc_state × expected_primary_code`。

### A-D6 Homura 规范文本

| ID | 用例 | 判据 |
|---|---|---|
| A-D6-01 | 11 条编号 1–11 齐全可检索 | 逐条匹配编号 + 关键词 |
| A-D6-02 | rule 1 含"顶部唯一 `anchor-header` 块" | 子串精确匹配 |
| A-D6-03 | rule 10 含 AH-POS/头部捕获 | 子串精确匹配 |
| A-D6-04 | 两处 prompt sha256 相等 | sha256 相等 |

- **红先证**：把 rule 1 的增补删掉 → A-D6-02 必红（反事实副本）。
- **自检**：两个文件都被实际读入（字节数 >0）。

### A-D7 注入契约

| ID | 用例 | 判据 |
|---|---|---|
| A-D7-01 | 注入文本含 5 字段 | `scope` / `claim id` / `asserted_status` / `authority` / `body_hash` 前缀全命中 |
| A-D7-02 | 去重 | 同一 (path, body_hash, generation) 第二轮不重复注入 |
| A-D7-03 | 预算（P1-10 分段） | 声明头段 ≤20 行（1+3×6+1）；卡片段 ≤62 行；总 ≤82 行；>3 头时只注入 3 个 + `还有 K 个声明未展开`；断言 40 行旧上限不存在；**输入域见 A-D7-04（枚举源/选择优先级），二者共同构成 D-7** |
| A-D7-04 | 枚举源 / 选择优先级（P1-9；N-02） | 候选集只来自 `scopes.yaml` 路径映射（或显式批次清单）；排序 `(path, claim id)`；`RETIRED_CARRIERS` 注入计数 = 0；`archive_exempt` 默认注入计数 = 0（`EUREKA_HSG_INJECT_ARCHIVE` 缺省 0）；**`F701@v3` 注入计数 = 0（`.eureka/` 无 scope 前缀，不进入注入域）**；余量 K 正确 |
| A-D7-05 | 段序（P1-11 校正） | **声明头段在卡片段与用户原文之前**：`header_index < card_index < user_text_index` |

- **红先证（逐案）**：A-D7-01 删 `authority` 字段 → 必红；A-D7-02 断言"第二轮仍注入同一 (path,body_hash,generation)" → 必红；A-D7-03 断言"4 个头全部注入" → 必红；A-D7-04 断言"archive_exempt 注入计数 ≥1" → 必红；A-D7-05 断言"用户原文在声明头段之前" → 必红。
- **自检（逐案）**：注入函数被调用（计数 >0）；返回文本非空；A-D7-02 第二轮注入键集合与第一轮交集为空（去重键实际被观测）；A-D7-04 候选集枚举条数与清单可对上。

### A-D8 不重算语义

| ID | 用例 | 判据 |
|---|---|---|
| A-D8-01 | 声明头段无 `meaning:` / `action:` 字段 | 正则断言 |
| A-D8-02 | 卡片段与单测基线逐字节一致（注入层不修改卡片） | diff = 0 |
| A-D8-03 | fold root 在注入前后一致 | 两次求值相等 |

- **红先证**：往声明头段塞一个 `action:` → A-D8-01 必红。

### A-D9 迁移守恒

| ID | 用例 | 判据 |
|---|---|---|
| A-D9-01 | 载体守恒（**逐文件分类计数**，P2-10；**两份清单**，N-01） | 先产出 `per_file_classification[]`（每文件一条：`header_target / archive_exempt / retired_manifest / excluded` + 理由）；**迁移前**清单 = `wp0/corpus_manifest.json`（219 路径 = 218 载体 + index excluded）；**目标态**清单 = `drift/migration/target_manifest.json`（220 路径 = 219 载体 + index excluded）；再计数 `219 == 131 + 87 + 1`、`131 = 86 + 44 + 1`、`迁移前 218`；三类载体集合互斥且并集 == **target_manifest 的载体集**；**禁用恒等式单独充当判据** |
| A-D9-02 | 0 双载体 | 逐文档块计数：header 与 anchor 不同时 >0（豁免/退场文档仅 anchor=1） |
| A-D9-03 | archive 零改动 | 87 文件 sha256 前后全等 |
| A-D9-04 | 幂等 | 二次运行 changed=0 |
| A-D9-05 | as-of 复跑 | `recheck_after_ruling.py --refresh-on-drift` 留痕 |
| A-D9-06 | retired 清单逐路径 | 仅 `F701@v2` 一条；命中输出 `AH-RETIRED-MANIFEST`（信息级），清单外旧载体仍按 §2.5 判 |
| A-D9-07 | **I-MIG-6 块不变（P1-5）** | 迁移前后声明块 `json.loads` **深度相等**（或块 byte sha256 相等）；逐文件记录 |
| A-D9-08 | **世代唯一（P1-4；P1-C 修正）** | **单次调用** `anchor_validate.py <全部载体> --hash-scope all --max-files 240 --max-claims 512`（不得逐文件分跑，否则跨文档 supersedes 落入 not judged）：① 冲突集合 == **已知 86 个 `(id,generation=1)` 各 3 次**（legacy/ns/h05 同源基线）；② **新增 `(id,generation)` 冲突 = 0**；③ `@v3` 的 `(id,generation=2)` 唯一 + `supersedes` 指向 v2 同 id；④ 活跃唯一按 `(scope,subject,claim_type)`，**用 `state_vector.active_leaves` / `uniqueness_violations` 执行**：`@v2` 不在活跃集（WP2b `RETIRED_CARRIERS` 过滤）、`@v3` 在、同键 `uniqueness_violations=0` |
| A-D9-09 | **既有 L-03 残留（P1-D）** | 已知 **24 条 L-03**（`new_standard` 8 + `legacy` 8 + `h05` 8，同源 8 个 `.anchors/S2_步1..步8.json`）为**外推值（h14 44 未实跑）**；**T-MIG-0 必须用 131+87+1 全集单次调用 `--hash-scope all --max-files 240 --max-claims 512` 实测替换 24**。登记为已接受残留并从 block 计数扣除；若实测 ≠ 24 或来源变化 ⇒ 停手重列。retired `F701@v2` 的 5/6 陈旧 evidence 单独登记（**as-of 2026-11-11 17:54**；F701 工作流继续改动则重列） |
| A-D9-10 | **活跃过滤（P1-G）** | 构造 `@v2`(declared) + `@v3`(generation=2, supersedes) 同键：WP2b 未落地时 `state_vector.uniqueness_violations` 必报冲突（**红**）；落地后 `@v2` 不在 `active_leaves`、`@v3` 在、`uniqueness_violations=0`（**绿**）。**红先证**：移除 `RETIRED_CARRIERS` 过滤 → 必红；**自检**：`active_leaves()` 被调用且返回集合可打印 |

- **【2026-11-11 校正 · append-only · WP4a】实测既有 `L-03 = 37`（`legacy 8 + ns 8 + h14 13 + h05 8`），替换 A-D9-09 的 24（外推值，已被实测替换；原文 24 保留不删）。** 证据：`test_reports/f37/drift/wp2/REPORT.md:43`、`test_reports/f37/drift/wp2/corpus_result.json`；WP4a 复算 `test_reports/f37/drift/migration/validate/validate_result.json`：131+87 等价集（217 份）`L-03=37`，retired `F701@v2` 单列 `L-03=10`（5 个唯一陈旧证据源 × 2 claims，不计入 37）。**验收/停止条件按 37，不得再用 24。**

- **红先证**：A-D9-02 人为多写一个 header 块 → 必红；**A-D9-07 把 `asserted_status` 改 1 字符 → 必红**；A-D9-08 把 `@v3` 的 `generation` 改为 1（与 v2 相同）→ 新增冲突，必红；**断言"冲突集合为空"→ 必红（基线 86 组）**；A-D9-01 把任一文件分类改错（如把 h05 记为 header_target）→ 计数不一致必红。

- **【2026-11-12 校正 · append-only · A-D9-01/08/09 口径】** 人类裁决删除 `@v2`、不建 `@v3`、五份固定文档就地加头：
  - **A-D9-01（新）**：`per_file_classification[]` 目标 = **135 header（86 ns + 44 h14 + 5 F701 固定文档）+ 87 archive_exempt + 0 retired**；计数断言 `222 == 135 + 87 + 0`；原 `219 == 131 + 87 + 1` **保留作历史**。
  - **A-D9-08（新）**：`@v2` 文件删除后，删去「`@v3` `(id,generation=2)` 唯一 + supersedes 指向 v2」断言；改为「5 份 F701 固定文档各 1 claim（`generation=1`、`supersedes=null`），新增 `(id,generation)` 冲突 = 0，86 组三重重复基线不变」。
  - **A-D9-09（新）**：retired `F701@v2` 单列 L-03 **不再适用**（文件删除）；L-03 残留仍按 131+87 等价集实测口径登记（**不得写入 0 除非实测**）。

### A-D10 / A-D11 / A-D13 / A-D14 / A-D15

| ID | 用例 | 判据 |
|---|---|---|
| A-D10-01 | 双通道汇总 | A 全绿 + B 全绿 + 红先证记录 + 自检记录齐全；**本汇总的判据自身须红先证**：人为把一条 FAIL 记为 PASS → 汇总必红；自检 = 逐案 `result.json` 存在且 id 集合 == 计划集合 |
| A-D11a-01 | `off` **代码级**回退（P1-8） | 未迁移语料：同一 fixture 输出与修复前 diff=0；**header-only 文档：`off` 下 = `DOC-UNIQUE（旧校验器；UI DRAFT_BLOCK_MISMATCH）` 拒绝**（不是 PASS）；逐格记录 9 格 `off` 行 |
| A-D11b-01 | **数据级**回退（P1-8） | `backup/<sha256>.md` 存在数 == 迁移文件数；还原后逐文件 sha256 == 迁移前；archive 87 文件 sha256 前后全等 |
| A-D13-01 | 正文散文一致性（P1-6） | 若 `[V]-1` 选 (a)：逐文件记录"定位词改写 + 新 generation + supersedes"且 `body_hash` 变化被解释；若 (b)：`known_residue[]` 逐文件列出且数量可复算 |
| A-D14-01 | 生成器对齐（P1-7） | **沙箱副本重生成**（不覆盖 M1/M2）：物块在顶部（AH-POS 合规）；散文不含"下方/文末唯一"；`enforce` 下 AH-* 域 0 block（L-03 既有残留 24 不计入）；二次重生成 changed=0；M1/M2 语料 sha256 不变。**红先证**：把生成器写回中部 → 必红；**自检**：三份脚本均实际被执行（mtime/输出可回读） |
| A-D15-01 | adapter 契约（P1-14） | schema 校验：`input_kind` 含 `markdown_anchor_header_block` 合法、旧枚举仍合法；`additionalProperties:false` 未放宽。**红先证**：写入未知枚举值 → 必拒 |

---

## 三、通道 B（机械活测 MDLT）

| ID | 触发路径（脚本/资产） | 机判判据 | 陷阱规避 | 红先证（必败） | 器械自检 | 环境/证据 |
|---|---|---|---|---|---|---|
| **B-D1** | offset 实例 dev → 真实 Homura 经治理通道为一篇**沙箱文档**写头部 → 触发 `pre_closure` → 捕获该轮实际 prompt 文本 | prompt 含 `[HSG 声明头 · 自动注入]` 段；段内命中该文档的 `claim id` + `asserted_status` + `body_hash[0:12]`；命中数 ≥1；且该段在卡片段之前 | 不碰共享核 4096 / 桥 8770；只在沙箱文档与 SI 私面；单案 ≤120s | 断言"prompt 不含 claim id"→ 必须 `AssertionError` | ① 注入确实发生（prompt 文本可检索 nonce）；② 文档字节确实变化（写成功）；③ 端口 owner 与 offset 登记一致；④ 目标锚点 `querySelector`/文本命中 >0 | `test_reports/f37/drift/verify/v2/**` |
| **B-D2** | 同上实例 → 让 Homura 把头部写**文末**（错位） | `anchor_validate` 返回 `AH-POSITION`；文件 sha256 **前后不变**；拒绝理由在 agent 侧可见（tool.failed/feedback 非空）；不得 log-and-continue | 同上；不写 `.anchors` 真实锚点 | 断言"错位写入成功"→ 必须 `AssertionError` | ① 写入动作确实尝试（工具调用事件存在）；② 文件指纹不变（证明被拦或已回滚）；③ 拒绝理由字符串非空 | 同上 |

- **MDLT v2 前置门（不过门不注入）**：实例归属（OFFSET_REGISTRY + `runtime_ports` + 实际 owner 一致）、端口三源对账、agent API 200、eureka 状态 `madokaEnabled=true`（真实 UI 开关）、路由 `#/agents`、provider/model `deepseek-flash`、输入口（textarea>0 / send enabled）、资源（free ≥6144MB、本实例 RSS <1GB）。任一不满足 → `BLOCKED(<reason>)`。
- **四值判据**：`PASS / FAIL / BLOCKED / UNDECIDABLE`。前置不满足 = `BLOCKED`；观测动作未发生 = `UNDECIDABLE`；只有"前置 PASS + 自检 PASS + 逐环判据满足"才 `PASS`。
- **真实 provider 纪律**：模型 ID 固定 `deepseek-flash`；密钥只读注入、不落盘。

---

## 四、红先证与器械自检（总则）

- **两跑制**：RED = 故意断言错的期望，期望 `AssertionError`；GREEN = 正向断言，期望通过。两者同时成立方判"判据非恒真"。
- **器械自检按观测类型取**：reload 类（`timeOrigin` 变 + `nav_type=reload`）；DOM 类（目标锚点 `querySelector` 命中数 >0）；注入类（注入内容在核侧可检索）；进程类（PID/端口 owner 与预期一致，IPv4/IPv6 双栈去重，禁 `Select -First 1`）；文件类（目标文件存在 + 关键字命中 >0 + sha256 可复算）。
- **任一项自检不成立 → 该案只能判 `UNDECIDABLE`，不得报产品红/绿。**
- **时间墙**：每案代码级三层墙（整轮 / 单步 / stall）+ 资源阈值 + finally 清理；无墙 = 第一等工程事故。

---

## 五、硬闸门（每批必查）

- [ ] 未跑 live 的批次不得声称 B 通道通过。
- [ ] 未跑红先证的新判据不得判绿。
- [ ] 器械自检不成立时不得报产品红绿。
- [ ] 迁移未过 `body_hash` 不变式不得进 apply。
- [ ] archive 字节变动 = 立即停手。
- [ ] 未获授权不得写 `public/**` / `.eureka/.anchors/**`。
- [ ] 不以 `warn` 档的结果冒充 `enforce` 档通过。
- [ ] 不把 `BLOCKED` / `UNDECIDABLE` 写成 PASS 或 FAIL。
- [ ] 不把直跑 python / 手工只读的 A/B/C 取证写成 F40 闭合证据（P1-12）。
- [ ] 不把 `off` 代码级回退写成数据级回滚（P1-8）。

---

## 六、GN-004 / 人类门

| 门 | 时点 | 内容 | 本批 |
|---|---|---|---|
| G-DRIFT-0 | WP0 | 四锚审查（漂移证据/契约/迁移/验收） | **已拉；结论见 `note.md §六`** |
| 人类 `[V]-1` | WP0 后 | 批准四锚 + 裁 **V-DRIFT-1..6**（含 V-DRIFT-5 P1-6 正文散文 / V-DRIFT-6 P2-15 push/pull；只给选项与推荐，不代裁） | 未发生 |
| G-DRIFT-W1 | WP1+WP2 后 | 契约/策略/捕获/校验 | 未启动 |
| 人类 `[V]-2` | WP4 dry-run 后 | 131 份预览 + 守恒 + 例外 | 未发生 |
| G-DRIFT-W2 | WP3+WP4 后 | 模板/Homura/迁移不变式 | 未启动 |
| 人类 `[V]-3` | enforce 切换前 | 批准 `warn→enforce` | 未发生 |
| G-DRIFT-T3 | WP7 后 | 全量收口审查 | 未启动 |
| 人类 `[V]-4` | 最终 | 签收 | 未发生 |

---

## 七、三值状态

| 项 | 状态 | 说明 |
|---|---|---|
| 漂移诊断（E1–E10） | **整包：当前不可判定（辅助只读取证，不构成闭合证据）**；分列见下 | P1-12：A 盘点与载体清单已经 F40 适配器复跑 PASS（`wp0/adapter_A_census/**`、`wp0/adapter_corpus/**`）；B（手工只读无脚本）与 C（脚本 150s/83.94s/238s，超默认 120s 未获特批）为辅助证据。**限定域 = 只读取证；不含实现/迁移/双通道**。 |
| 　E5 | **已闭合（F40）** | `wp0/adapter_A_census` + `wp0/adapter_corpus` PASS；218/131 计数可复算 |
| 　E1–E4 / E7–E10 | **已复算可判（辅助证据）** | GN-004 本轮独立抽样复核为真；非 F40 通道 A 闭合 |
| 　E6 | **限定域成立 + 残余域不可判定** | 限定域 0 命中；C 的 S4_BULK 126 万文件未扫完 |
| 目标契约（D-1） | **已定稿（草案）** | 本 spec §二；schema 文件未建 |
| 四锚 | **未闭合** | 待 GN-004 结论 + 人类 `[V]-1` |
| 产品实现（WP1–WP8） | **未启动** | — |
| 迁移 | **未执行** | dry-run 亦未跑 |
| 双通道 | **未运行** | 通道 A/B 均无运行期证据 |
| 人类 `[V]` | **未发生** | — |

---

## 八、停止条件

1. 单次执行 >5min（未获豁免）。
2. 无界循环 / 无 deadline / 可见窗。
3. `avail < 6144MB` 或单进程 RSS >1GB。
4. `body_hash` 漂移 / archive 字节漂移 / 双载体出现。
5. `enforce` 下 131 份 AH-* 域非 0 block，或 L-03 数 ≠ 24（131+87 验证集）或 retired @v2 单列 ≠ 5 或 L-06 重复基线 ≠ 172。
6. 契约未批先改 `public/` / `.eureka/.anchors/`。
7. 红先证失败或器械自检不成立 → `UNDECIDABLE`。
8. 校验器自身死循环/超时 → 停手修夹具。

---

## 九、迁移守恒表（可复算）

| 项 | 数 | 复算口径 |
|---|---:|---|
| 迁移目标（header 化） | **131** | `new_standard/documents/*.md` 86 + `h14/documents/*.md` 44 + `F701@v3` 1 |
| archive 豁免（旧载体保留） | **87** | `archive/anchors/legacy/*.md` 86（含块）+ `h05/legacy-86.anchor.draft.md` 1 |
| retired 清单（不就地改、显式退场） | **1** | `F701@v2`（后继 `@v3`；原 sha256 留痕） |
| 带声明载体文档合计（目标态） | **219** | 131 + 87 + 1 |
| 不计入载体（排除清单） | 2 类 | ① `archive/anchors/legacy/index.md`（无块）；② `new_standard/legacy-86.anchor.md`（staging 大数组源，已被 86 独立文档取代；**若未来纳入须重列并撒销 219 口径**） |
| 迁移前载体数 | **218** | 86(archive) + 1(h05 draft) + 86(new_standard) + 44(h14) + 1(F701@v2) |

> 口径锁定：**以"块"为计数单位，不以"文件"为计数单位**；`index.md`、`legacy-86.anchor.draft.md`、`legacy-86.anchor.md` 的归属必须逐条写死在 `drift/migration/conservation.json`，任何调整须重列（P2-12）。
> **可复算证据（修复批，F40 适配器 PASS）**：`test_reports/f37/drift/wp0/corpus_manifest.json` + `wp0/adapter_corpus/**`；实测 `pre_migration=218 / header_targets=131 / archive_exempt=87 / retired_manifest=1 / target=219`；`legacy` 87 文件（86 载体 + index）、`h14` 44/44、`new_standard` 86/86；`legacy ≡ new_standard` 86/86 sha256 相同；`h05` canonical `start=12`、`F701@v2 start=55`。
> **两份清单（N-01）**：`wp0/corpus_manifest.json` = 迁移前枚举 **219 路径 = 218 载体 + index（excluded）**；`drift/migration/target_manifest.json` = 目标态 **220 路径 = 219 载体 + index（excluded）**，**由 T-MIG-4 后产出（规划期不存在）**。A-D9-01 的并集比较对象固定为后者。

> **【2026-11-12 校正 · append-only · M3 人类裁决替换】** 人类裁决：**删除 `FIXATION.md`、删除 `F701_eureka-prokaryon@v2/`、F701 五份固定文档就地各加 `anchor-header`、不建 `@v3`**。据此**新守恒表**（原表保留作历史，不得再作验收值）：
>
> | 项 | 新数 | 复算口径 |
> |---|---:|---|
> | 迁移目标（header 化） | **135** | `new_standard/documents/*.md` 86 + `h14/documents/*.md` 44 + **F701 五份固定文档就地加头 5** |
> | archive 豁免（旧载体保留） | **87** | `archive/anchors/legacy/*.md` 86（含块）+ `h05/legacy-86.anchor.draft.md` 1 |
> | retired 清单（显式退场） | **0** | `F701_eureka-prokaryon@v2/` 已按人类裁决**删除**；`RETIRED_CARRIERS` 空 |
> | 带声明载体文档合计（目标态） | **222** | **135 + 87 + 0** |
> | 迁移前载体（@v2 删除后） | **217** | 86(legacy) + 86(new_standard) + 44(h14) + 1(h05)；目标 = 217 + 5（F701 就地新增 header） |
>
> **原口径（已被人类裁决替换，原文保留不删）**：目标 `219 = 131 + 87 + 1`；`131 = 86 + 44 + 1(F701@v3)`；`retired = 1(F701@v2)`；`迁移前 218`。

---

## 十、修订记录（append-only）

- **v1（2026-11-11）**：证据面首版。D-1~D-12 映射、通道 A（A-D1~A-D11）、通道 B（B-D1/B-D2）、红先证/自检总则、硬闸门、门时点、三值、停止条件、守恒表。**未执行任何用例；未宣称闭合。**
- **v2（2026-11-11，修复批 GL-FIX）**：P2-7 9 格；P2-8 唯一主码；P1-8 `off` 语义 + D-11a/11b；P1-10 预算 20/62/82；P1-11 段序校正；P2-9 去"视域判"；P1-5 I-MIG-6 / P1-4 跨文档唯一（A-D9-07/08）；P2-10 逐文件分类；P2-11 红先证/自检补；P1-12 三值降级（辅助证据 / 当前不可判定）；P1-6 D-13；P2-12 守恒排除清单 + manifest 证据。**仍未执行用例；未宣称闭合。**
- **v3（2026-11-11，复审 #2/#3/#4 修复）**：D-16/A-D9-10 活跃过滤（WP2b）；A-D9-09 既有 L-03 残留 24；A-D3-04 改 130 + @v3 单列；A-D4-04 期望码 `AH-RETIRED`；旧码 `DOC-UNIQUE`；AH 七码 + AH-BODYHASH；AH-POS 计算/自检；`S2_步N` 文件名；E6 排除规划自身；`enforce` 判据全量限定 AH-* 域。**仍未执行用例；未宣称闭合。**
- **v4（2026-11-12，M3 人类裁决 · append-only）**：D-9/D-16 口径改 **222 = 135 + 87 + 0**；A-D9-01/08/09 校正（`@v2` 删除、`@v3` 不建、5 份 F701 固定文档就地加头）；守恒表追加新表、原表保留。**本批只准备 5 份 payload 与草稿同步；未执行用例；未宣称闭合。**
