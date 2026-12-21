# F37 · H-14d · 叶 d1 —— 独立机械与依据核验报告

```yaml
scope: f37/homura-s-gun
leaf: H-14d / d1（独立机械与依据核验）
date: 2026-11-02
inputs:
  - test_reports/f37/hsg/h14/documents/*.md          # 44 篇待检（只读）
  - test_reports/f37/hsg/h14/a/inventory.json        # 48 条盘点（只读）
  - test_reports/f37/hsg/h14/b/classification.json   # 44 条分类（只读）
  - test_reports/f37/hsg/h01/draft/anchor.schema.json
  - modules/模块13_Homura-s-gun锚点契约/core/scopes.yaml
write_surface: test_reports/f37/hsg/h14/d/d1/**     # 仅此目录
independence:
  - 未 import / 未复制 test_reports/f37/hsg/h14/c/tools/* 任何代码
  - 自写 tools/validate_d1.py（自有块解析器 / body_hash / 证据哈希 / 注册表读取 / 启发式）
  - 外部校验器 h01 / h02 仅作为“独立重跑对象”被调用，不参与自写校验器实现
```

---

## 一、工程过程（已完成什么，以什么顺序）

| # | 步骤 | 产出 | 结果 |
|---|------|------|------|
| 1 | 只读勘定输入（44 文档 / 48 盘点 / 44 分类 / schema / scope 注册表） | — | 44 文档 = 分类 44 条；盘点多出 4 条 = 分类登记的空目录排除项（无文档，符合 H-14a 口径） |
| 2 | 独立重跑 H-01（44 绝对路径） | `h01_all.json` | **PASS**，44 文件 / 0 violations |
| 3 | 独立重跑 H-02（目录 + 120s） | `h02_all.json` | **FAIL**，44 文件 / 44 claims / **1 violation（L-03）**；复跑一次结果一致（确定性） |
| 4 | 自写独立解析器（文档级 + body_hash + 证据哈希 + scope 注册表 + 依据/闭合启发式 + SUPPORTED 推导） | `validate.json`、`tools/validate_d1.py` | 文档级 0 错误；body_hash 44/44；scope 44/44 |
| 5 | 器械自检 + 红先证（自检四项 + 比较器/判据可红） | `selfcheck.json` | 四项计数全部达标；红先证全为“可红” |
| 6 | 对自写校验器做故障注入（7 类，注入到副本，不碰原文档） | `fault_injection.json`、`fault_validate.json` | **7/7 全部被检出，0 侧效应** |
| 7 | 证据新鲜度核查（path:line 位置引用 vs 内容哈希） | `freshness.json` | 3 处行号漂移、1 处引用文件晚于文档生成（即 L-03 根因） |
| 8 | 汇总数字 | `numbers.json` | 见 §三 |

未使用 dev / live / 共享核桥 / git / 网络 / 可见窗；单次命令均 < 5min（最长 H-02 ≈ 1s，注入批 ≈ 3s）。

---

## 二、交接状态（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| 44 篇文档机械合格（结构面） | **已闭合** | 自写解析器 0 文档级错误；H-01 PASS |
| 44 篇文档机械合格（含证据 L-03） | **未闭合** | H-02 FAIL：`f27-agent-cluster-tree.md` 第 1 条证据哈希不符（详见 §四/§九） |
| 证据覆盖 ≥43/44 且每 family ≥1 | **已闭合** | 44/44；state 36/36、craft 5/5、structural 3/3 |
| 权威依据（locus + 逐字引用） | **已闭合**（附 3 处行号漂移观察项） | `authority_unbacked = 0`；quote T1/T2/T3 = 27/16/1 |
| 伪 SUPPORTED / 伪造 authority | **已闭合** | 两项均 0 |
| 无依据 closure | **未闭合**（启发式 1 条，需人类裁） | `converge-s45-render-alignment`（归档折叠而非“闭合”） |
| needs_human_review 逐条登记 | **已闭合** | 6 条已列出并逐条归因（§七） |
| 器械自检 | **已闭合** | 44 / 44 / 140 / 30；红先证 + 7/7 故障注入 |

---

## 三、最终结果（数字）

### 3.1 外部校验器独立重跑

| 工具 | 文件 | claims | violations | verdict |
|---|---|---|---|---|
| `h01/tools/check_h01.py --files …(44) --json-out` | 44 | （工具不输出 claim 计数；自写解析器计 44） | **0** | **PASS** |
| `modules/…/validators/anchor_validate.py documents --timeout 120 --quiet` | 44 | 44 | **1**（L-03 / block） | **FAIL** |

H-02 唯一违规：

```text
path: test_reports/f37/hsg/h14/documents/f27-agent-cluster-tree.md
pointer: /claims/0/evidence/0/hash   line: 124
rule: L-03 severity: block
message: evidence hash mismatch: declared sha256:49f0a449… != computed sha256:2fa9332d…
ref: .trae/specs/f27-agent-cluster-tree/spec.md
```

### 3.2 自写独立解析器（文档级）

| 检查 | 结果 |
|---|---|
| 恰好 1 个 ` ```anchor ` 块 | 44/44（块内 JSON 全部可解析） |
| `schema = anchor/v1` | 44/44 |
| `scope` 命中 scopes.yaml 注册表 | 44/44（全部 `f37/homura-s-gun`；注册表 = 14 个 scope + 16 个别名 = 30 个可接受名，与 H-02 的 `registry.names=30` 一致） |
| `claims` 长度 = 1 | 44/44 |
| 必填 14 字段齐全 | 44/44（字段清单直接取 schema `claim.required`） |
| `generation = 1` 且 `supersedes = null` | 44/44 |
| `body_hash` 自算比对（剔除整块含围栏行 → LF 归一 → sha256） | **44/44 全部相符** |
| `evidence[].ref` 存在 + sha256 相符 | 140 条证据中 **139 相符 / 1 不符**（同 §3.1） |
| 文档级错误文档数 | **0** |

### 3.3 证据覆盖（family 取 classification.json）

| family | 有 ≥1 条“存在且哈希相符”证据 | 该 family 文档总数 |
|---|---|---|
| state | 36 | 36 |
| craft | 5 | 5 |
| structural | 3 | 3 |
| **合计** | **44 / 44** | 44 |

（要求 ≥43/44 与每 family ≥1 —— 均满足。）

### 3.4 依据核验（启发式，已声明）

- 权威 `path:line` locus：44/44 文件存在且行号在行数内。
- `authority_raw.quote` 逐字性（分级判定，见下）：
  - `T1_exact`（去空白即逐字子串）：**27**
  - `T2_decor`（再去 Markdown 装饰符 `*` `` ` `` `~` 后逐字）：**16**
  - `T3_segments`（含省略号，按段全命中）：**1**（f17，quote 含 `…` 省略）
  - **失败：0**
  > 说明：inventory 的 quote 是“阅读形”摘录（去粗体/反引号、允许 `…` 省略），故以分级判定而非单一严格子串；分级结果与命中行号落在 `validate.json.docs[*].quote`。
- `authority.kind=human` 标记：严格标记（人类/批准/裁决/确认/签收）命中 41（quote 内）+ 1（quote 未含但**所引行文本**含“人类闭合审查”：`s1-activation`）；语义等价仅 1（`f12-anchor-system`：`已获批`）。
- `authority.kind=gn004` 标记（GN-004/独立审查/警示放行/审查结论）：全部命中。
- `authority.kind=none`：`f35-ux-soundscape` 的 `actor = none`，合规。
- **`authority_unbacked = 0`**；`authority_semantic_only = 1`（f12，见 §九-4）。

### 3.5 伪造类判据

| 判据 | 数量 |
|---|---|
| 伪 SUPPORTED（`gn004` 单侧写成 supported / `none` 升格） | **0** |
| 伪造 authority（claim `authority.kind/actor` 与 inventory `authority_raw` 不符） | **0** |
| 由 claim 推导的 support 分布 | supported 35 / asserted 8 / none 1 |
| classification 的 support 分布 | supported 35 / asserted 8 / none 1（逐篇零差异） |
| classification 的 authority 分布 | human+gn004 22 / human 13 / gn004 8 / none 1（逐篇与 inventory 一致） |

### 3.6 闭合依据 / 待人工复核

| 判据 | 数量 | 条目 |
|---|---|---|
| 无依据 closure（启发式） | **1** | `converge-s45-render-alignment` |
| needs_human_review | **6** | `converge-s3a-runtime`、`f13-infra-sweep`、`f14-session-abstraction`、`f7-watcher-optimization`、`f8-delegation-presentation`、`s0-preparation` |

### 3.7 器械自检四项（写 `selfcheck.json`）

| 计数 | 值 | 要求 |
|---|---|---|
| 读到且字节数 > 0 的文档数 | **44** | = 44 |
| `^```anchor$` 命中行数（全量扫描） | **44** | = 44 |
| 证据哈希实际重算次数 | **140** | > 0 |
| YAML 注册表加载 scope 名数 | **14** 个 scope（+16 别名 = **30** 个可接受名；`registry_method = yaml`） | > 0 |

红先证（全部成立，证明观测/判据非恒真）：哈希比较器可红可绿；围栏计数器“有块=1 / 无块=0”；闭合标记对“未闭合；未开始”判空、对“已闭合”判真、对“暂当 F7 完毕”判真；human 标记对“人类批准闭合”判真、对“机器测试全部通过”判假；body_hash 对正文增删敏感。
故障注入（副本上）：删块 / 复制块 / 改正文 / 未注册 scope / 篡改证据哈希 / 提升 generation / 降级 authority —— **7 注入 7 检出，0 侧效应**。

---

## 四、H-01 / H-02 独立重跑结论

- **H-01：PASS**（44 文件、0 violations、`elapsed_s ≈ 0.61`）。
- **H-02：FAIL**（44 文件、44 claims、1 violation / L-03 / block、`hash_recomputations = 140`）；连续两次运行结果一致。

失败**不是**文档生成缺陷，而是**源文件在 H-14c 之后被再次修改**导致证据哈希过期：

| 事实 | 时间 |
|---|---|
| H-14c 侧 `h02_all.json` 记录 **PASS（0 violations）** | 2026-11-01 23:27:21 |
| `documents/f27-agent-cluster-tree.md` 生成 | 2026-11-01 21:32:33 |
| `.trae/specs/f27-agent-cluster-tree/spec.md` 最近写入 | **2026-11-02 00:48:06** |
| 本次 d1 重跑 | 2026-11-02 → **1 处 L-03** |

补充核验：该不符**不是**行尾归一化造成的（raw / LF / CRLF / 去尾空行 四种口径均不命中声明值），是实体内容变化。因此“44 files / 44 claims”断言成立，“violations = 0 / verdict = PASS”**在本次时点不成立**。

---

## 五、自写独立解析器的独立含义

- 自带围栏扫描（正则仅匹配整行 ```` ```anchor ````）、块内 JSON 解析、`body_hash`（剔除 `start..end` 整块后以 `\n` 连接、保留原尾换行）、证据 sha256（二进制直算）、scopes.yaml 读取（PyYAML；失败回退文本解析）、claim 必填字段（取自 schema 而非硬编码列表）。
- 与外部两个校验器**无代码共享**；两者对 `body_hash`（44/44）与证据不符（恰好同 1 处）结论一致，可视为交叉印证。

---

## 六、逐条说明：needs_human_review（6 条）

> 口径：判据为启发式——所引**状态证据行**同时含“闭合标记”与“否定标记”。此处**不判违规**，只登记并要求人工判定。6 条的否定标记**全部**来自“异主体 / 历史引文 / 否定之否定”，没有一条是在陈述“本 task 未闭合”。

| # | slug | 否定标记所在语境（原文片段） | d1 判读 |
|---|---|---|---|
| 1 | `converge-s3a-runtime` | 「**S3b** 暂缓启动…保持「未开始」」 | 否定指向 **S3b**，与 S3a-runtime 无关；S3a 自身“已正式闭合 + 人类批准”。**判读：非缺陷。** |
| 2 | `f13-infra-sweep` | 「…属残留登记（**非支线级未闭合**）」 | 否定之否定（刻意说明“不是未闭合”）。**判读：非缺陷。** |
| 3 | `f14-session-abstraction` | 「**原表述**「…（三值：未开始）…」为**旧口径、保留为历史引文**」 | 历史引文。**判读：非缺陷。** |
| 4 | `f7-watcher-optimization` | 「裁定留痕与**未闭合清单** → 记录档 §十一」 | 是指向“未闭合清单”的链接名，不是对 F7 的否定。但 F7 本身是**「暂当完毕」**（约定性收束、V3 未免签），语义上确属“非绝对闭合”。**判读：非缺陷，但 F7 的“闭合”本就带条件，宜由人类确认口径。** |
| 5 | `f8-delegation-presentation` | 「**原表述**「**未闭合**——…取消第三态未闭合」为**旧口径、保留为历史引文**」 | 历史引文；现行是“有条件闭合”。**判读：非缺陷，但 f8 为“有条件闭合”，其残余（端到端活测/闸门2/取消第三态）应随 H-14 一并被人类看到。** |
| 6 | `s0-preparation` | 「本 spec 为**已闭合阶段**的施工规格，**非现行未闭合项**」 | 否定之否定。**判读：非缺陷。** |

---

## 七、逐条说明：无依据 closure（1 条）

| slug | 证据坐标 | 所引状态原文（节选） | 判读 |
|---|---|---|---|
| `converge-s45-render-alignment` | `.trae/specs/converge-s45-render-alignment/spec.md:3` | 「本伞…已于 2026-10-13 **冷藏收纳**（人类批准）。本文件正文已移入冻结区…」 | 文档 `claim_type=closure` + `status=closed`，但所引状态行**不含任何闭合标记**（无“已闭合/闭合/暂当完毕”），只有“冷藏收纳（人类批准）”。其 `status_bucket_derived = terminal-dispatch`（折叠/归档→closed 的映射）。**启发式判为“无依据 closure”**；实体上可解释为“折叠处置 = 终结态”，但“终结”不等于“完成闭合”。建议人类二择一：①确认 terminal-dispatch 折叠视同 closure（则口径应写明，判据可收敛为 0）；②要求 H-14c 更正为 archive/fold 类 claim（或补一条“折叠入 S4.5 §九、人类批准”的闭合依据行）。 |

---

## 八、偏差与异常（如实登记）

1. **H-02 由 PASS 变 FAIL（1 处 L-03）**：根因 = `.trae/specs/f27-agent-cluster-tree/spec.md` 在 H-14c 收口后被改写（2026-11-02 00:48:06）。**我没有修改任何源文件或文档**；该文件属只读面，修复须由文档 owner / 人类授权（重算哈希或重生成 f27 文档）。风险：若 f27 spec 的改动涉及该 task 的闭合结论，则文档 `asserted_status` 亦可能过期（本次 quote 仍逐字可命中，状态原文仍在文内可检索，未见结论反转）。
2. **位置引用漂移（3 处）**：`f26-mode-switch-system`、`f27-agent-cluster-tree`、`s5-finalization` 的 authority quote 能逐字命中，但命中行 ≠ 声明行（source 在 inventory 之后被编辑，行号整体位移）。其中 `f27:145`、`s5:157` 现为**空行**（`freshness.json`：状态 locus 空行 2 处、权威 locus 空行 1 处）。结论：内容哈希可自证，但 `path:line` 不具自证性 —— 建议 H-04/H-14a 侧对位置引用加“引用行内容指纹”或在消费侧改为“文件 + quote 检索”。
3. **f12 权威标记为语义等价（1 处）**：quote 用“已获批”，不在严格标记表（人类/批准/裁决/确认/签收）内。按语义等价记入 `authority_semantic_only`，**不计** `authority_unbacked`。
4. **s1 权威标记只在所引行、不在 quote 摘录内（1 处）**：quote 为 GN-004 结论句；同一行含“人类闭合审查关键步骤”。按“所引证据文本（行）= 命中”判定，记 `strict_locus`。
5. **c/tools 未被使用**：仅调用 h01 / h02 两个外部校验器作独立重跑对象；`h14/c/tools/*` 零 import、零复制（可 grep 自写工具的 import 面验证）。
6. **H-14c 的 44 文档我未改动**（只读）；所有写入均在 `h14/d/d1/**` 内。

---

## 九、未闭合项与风险

| # | 未闭合项 | 性质 | 影响 | 建议 |
|---|---|---|---|---|
| R1 | f27 证据哈希过期（L-03） | 机械红灯 | H-02 verdict = FAIL；`evidence_all_ok = false` | 由文档 owner 重算哈希/重生成；或人类裁定“以生成时刻哈希为准 + 记录源文件后续变更” |
| R2 | 1 条 closure 无闭合标记（converge-s45-render-alignment） | 语义口径 | 影响 closure 类计数（0 → 1） | 人类裁定 terminal-dispatch 是否视同 closure |
| R3 | 3 处 path:line 漂移（2 处已落到空行） | 可追溯性 | 引用定位失效（内容仍可检索） | 位置引用加内容指纹；或消费侧改“文件+quote”检索 |
| R4 | f7 / f8 为“暂当完毕 / 有条件闭合” | 既有条件闭合 | 若被当作“绝对闭合”使用会过度表述 | 保持三值口径，不升格 |
| R5 | 44 文档均为 staging（未归档复制） | 流程 | 归档批次未做，public 契约未接（CH-HSG-2） | 按 H-14c/H-14 后续批次推进；本叶不越界 |

---

## 十、三值结论（逐项 + 依据）

| 判据项 | 三值 | 依据 |
|---|---|---|
| 1. 全量机械校验 · H-01 独立重跑 | **已闭合** | PASS；44 文件 / 0 violations（`h01_all.json`） |
| 2. 全量机械校验 · H-02 独立重跑（含 L-03） | **未闭合** | FAIL；44/44/44 但 1 处 L-03（f27 spec 哈希过期，源文件生成后被改写） |
| 3. 自写独立解析器 · 文档级 + body_hash | **已闭合** | 44/44 块唯一且可解析、schema/scope/claims/14 字段/generation/supersedes 全通过；body_hash 44/44 |
| 4. 证据引用完整性覆盖 | **已闭合** | 44/44 有“存在且哈希相符”证据；state 36/36、craft 5/5、structural 3/3（≥43 与每 family ≥1 均满足） |
| 5. 权威依据（locus + 逐字引用 + kind 标记） | **已闭合** | `authority_unbacked = 0`；quote T1/T2/T3 = 27/16/1、失败 0；3 处行号漂移另记为观察项（R3） |
| 6. 伪 SUPPORTED | **已闭合** | 0（support 推导 35/8/1 与 classification 逐篇一致） |
| 7. 伪造 authority | **已闭合** | 0（22/13/8/1 与 inventory 逐篇一致） |
| 8. 无依据 closure | **未闭合** | 1 条（converge-s45-render-alignment；启发式，待人类裁定口径，见 §七） |
| 9. needs_human_review 登记 | **已闭合** | 6 条全部列出并逐条给出否定标记语境与判读（§六） |
| 10. 器械自检（四项 + 红先证 + 故障注入） | **已闭合** | 44 / 44 / 140 / 30；红先证全成立；7/7 注入检出、0 侧效应 |

> 一句话：**结构面与依据面全绿；唯一机械红灯是 f27 证据哈希在收口后被源文件改动而导致过期（非伪造）；另 1 条 closure 系“归档折叠”口径问题，需人类裁定。**

---

## 十一、产出清单（全部位于 `test_reports/f37/hsg/h14/d/d1/`）

| 文件 | 内容 |
|---|---|
| `h01_all.json` | H-01 独立重跑原始输出（44 文件，0 violations，PASS） |
| `h02_all.json` | H-02 独立重跑原始输出（44 文件/44 claims/1 L-03，FAIL） |
| `validate.json` | 自写解析器全量结果（逐篇：块/字段/body_hash/证据/quote 分级/locus/启发式/推导 support） |
| `selfcheck.json` | 器械自检四项计数 + 红先证 + 故障注入摘要 + 外部重跑摘要 |
| `fault_injection.json` / `fault_validate.json` | 7 类故障注入的检出证据与注入副本上的全量结果 |
| `freshness.json` | path:line 漂移 / 空行 locus / 晚于文档生成的证据引用 |
| `numbers.json` | 判据数字汇总（供 lead 直接取数） |
| `tools/validate_d1.py` | 自写独立校验器（唯一判据实现） |
| `tools/run_d1.py`、`tools/run_h01.py`、`tools/run_h02.py` | 复算入口（可直接重跑） |
| `tools/fault_inject.py`、`tools/freshness.py`、`tools/finalize.py` | 红先证 / 新鲜度 / 汇总 |
| `REPORT.md` | 本文件 |
