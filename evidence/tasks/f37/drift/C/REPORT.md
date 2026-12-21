# f37 drift 规划期 · 独立只读核验叶 C 报告

- **角色**：叶 C（独立只读核验）。唯一写面 `D:\eureka_agent\test_reports\f37\drift\C\**`。
- **纪律**：所有数字均由原始文件独立复算；`test_reports/f37/drift/A|B/**` **未作为证据使用**（仅在定位字面量命中时确认命中落点就在 A/B 自身打印的检索命令里）。
- **失败回退**：不可读即 UNDECIDABLE（本报告无 UNDECIDABLE 项；覆盖率残余已显式标注，未伪装为完整）。
- **代码级时间墙**：三个探针脚本内建 hard deadline（240s / 200s / 240s），单次实跑 150.0s / 83.94s / 238.0s；无无界循环；未启动 dev/live/测试装置；未弹窗。

## 一、结论总表

| 项 | 命题 | 结论 | 关键数字（本人复算） |
|---|---|---|---|
| V1 | 三套语料的块位置分布 | **PASS** | legacy 87 文件/86 带块/`index.md` 无块/首块 start 恒 27/尾部 10 行内 0；h14 44/44 带块/start 83–110（median 91）/尾部 10 行内 44/头部 15 行内 0；new_standard 86/86/start 恒 27/尾部 0 |
| V2 | 取块与校验位置无关 | **PASS** | `l0_declared.py:59-81,104-115`、`anchor_validate.py:185-205,208-210,744-757`、`live_snapshot.py:271,275-276` 均无位置判据 |
| V3 | 模板对块位置的原文规定 | **PASS** | `anchor_doc_template.md:31`「## 三、声明块（全文唯一，置于文档末尾）」；`:10` 唯一块 |
| V4 | 是否存在头部捕获层 | **PASS** | 代码/契约/规范面 0 命中（CORE 2943 文件全扫、.trae 5277 全扫、f37 3050 全扫）；`anchor-header/anchor_header/EUREKA_HSG_HEADER` 唯一命中在 drift A/B/C 审计产物自身 |
| V5 | Homura 11 条硬规则 | **PASS** | 条文 lines 184–194；无任一条规定块位置（规则 10 只要求"对信号 API 可见"）；与 `.opencode/agents/Homura/prompt.md` 逐字节相同（14440 B / SHA256 `50617F1A…4A23`） |
| V6 | public 契约位置语义 | **PASS** | `anchor.schema.json:5`「at most one fenced \`\`\`anchor block」；claim.required lines 191–206（14 项）；无位置/头部字段 |
| V7 | body_hash 语义与复算 | **PASS** | 注释 line 277；实现 208–210（+187 归一）；4 真实文件 declared=computed；块内改 1 字符 → 4/4 不变；正文改 1 字符 → 4/4 变化 |
| V8 | 块重定位哈希不变性 | **PASS** | 4 文件搬块到 H1 后 → body_hash 完全相同、文件总行数不变 |
| V9 | push 文本面 | **PASS** | `push.py:48-49` 预算常量；item_line 214–221；OK 行 315–319；卡片只含 cluster 级字段，不带文档头/块原文 |
| V10 | 注入链路 | **PASS** | `_format_injection` 269–283：卡 ≤4（271）、每卡行 ≤12（276）；`_injectable` 139–145；`prepare_prompt` 294–298/303–308/318–319；桥 `3410`→`3413`（`send_prompt`），`3421-3422` 回填计数 |
| V11 | 生产 leaf 供给 | **PASS** | 桥仅传 `enabled`+`publisher`（`5773-5777`）；生产无 `leaf_provider`（仅测试 3 处）⇒ leaves=`()` ⇒ 卡片恒为单条 OK 行 ⇒ **永不注入** |
| V12 | F701 锚点文档 | **PASS** | 180 行、块 start 55、claims=2、scope=`s5`、authority=`none/none`、两 claim body_hash 相同且等于复算值 `sha256:9dbc2a0b…cca5` |

## 二、逐项证据链

### V1 语料位置
- 复算方式：自带 fences 正则按行扫描（与 `l0_declared.py:13-14` 同构），统计首块 start_line 与块结束行到文件末尾的距离。
- 观测（原始文件，非 A/B 数字）：
  - legacy：87 个 `.md`，86 带块，`index.md` 无块；**全部**首块 start=27、block 27..68（文件 90 行 ⇒ 块后仍有 22 行）；`前 15 行内=0`、`末尾 10 行内=0`。
  - h14：44 个全带块；start min 83 / median 91 / max 110；`前 15 行内=0`、`末尾 10 行内=44`。
  - new_standard：86 个全带块；start 恒 27；`前 15 行内=0`、`末尾 10 行内=0`。
- **额外独立发现**：legacy 与 new_standard 同名 86 文件 **SHA256 全等**，仅 legacy 多一个 `index.md`（`Get-FileHash` 比对 differing=0）。`legacy/index.md:3` 亦自述"归档副本…字节一致"。⇒ new_standard 不是独立重排版，而是字节副本。

### V2 位置无关解析
- `l0_declared.py:59-81` 从 `i=0` 逐行扫描，仅在命中 open fence 时收集，无位置判据；`104-115` 只做「0 块报错 / >1 块报错 / 取 `blocks[0]`」；`134-151` 的 span 仅作为 `line_or_span` 元数据。
- `anchor_validate.py:185-205` 同上（带 `guard.tick()` 有界）；`208-210` body_hash 仅由块前后行拼接；`744-746` 取 `blocks[0]`，`anchor_block_line` 只用于报告；`747-757` 唯一的"块相关"规则是 DOC-UNIQUE（多块），不含"必须位于第 N 行"。
- `live_snapshot.py:271` 调 `extract_l0`，`275-276` 只要求 `blocks_found == 1`。
- 反证：三文件内不存在任何 `start_line` 比较 / 头部偏移 / 行号阈值判断。

### V3 模板规定（原文逐字）
- `anchor_doc_template.md:31`：`## 三、声明块（全文唯一，置于文档末尾）`
- `anchor_doc_template.md:10`：`1. **一份文档最多一个 fenced \`anchor\` 块**；块内 \`claims[]\` 承载全部声明。不建 sidecar、不建逐锚点文件。`
- 判读：位置是**模板约定**（末尾），机器路径不强制（V2）——二者存在"约定 vs 强制"落差，但**不构成机器对位置的依赖**。

### V4 头部捕获层
- 全扫（truncated=false）：CORE 2943 文件 / 111.3MB；`.trae` 5277 / 143.2MB；`test_reports/f37` 3050 / 70.2MB。
- 三枚头部针（`anchor-header` / `anchor_header` / `EUREKA_HSG_HEADER`）：CORE **0**、`.trae` **0**、f37 的 20/16/9 命中**全部**落在 `test_reports/f37/drift/A/**`、`drift/B/**`（其中 `A/commands.md:40`「C5 字面量 `anchor-header` / `anchor_header` 全仓检索」、`:43` 即检索命令正则本身）与本人 C 产物内；对 f37 排除 `drift/` 独立复扫（2468 文本文件）三针 **0**。
- `front matter` / `frontmatter`：CORE 0/243（69 文件）；`.trae` 78/1307；f37 13/37。逐目录定性：`public/` **0**；`modules/` 仅 4 个数据日志（`模块1/data/events.jsonl`、`模块3/data/submission_events.jsonl` + 2 个 .bak）；其余为 skill/rules 的 YAML frontmatter（`SKILL.md`、`rules-6.md`、`acp-skill-creator` 脚本）。
- 残余（显式标注，不伪装完整）：`S4_BULK`（test_reports 非 f37 + sandbox + .dbg + .nodejs + `.eureka-self-iteration`）1631332 文件中处理 365536（6.5GB 已扫），三针 **0** 命中，但 126 万文件未达；该域为缓存/快照，非代码面。
- 结论：**不存在头部捕获层**（代码 / 契约 / 规范面 0 命中）。

### V5 Homura 11 条
- 小节头 `Homura_prompt.md:182`「### 11 条硬规则（原文）」，条文 **184–194**（逐条 1..11）。
- 唯一涉"可见性"的是第 10 条（`:193`）「声明块必须对信号 API 可见，不得有隐藏状态」——**可见性**，非位置。
- 逐字节比对：两份均 14440 B、SHA256 `50617F1A4D6AABA814BDE87DA814EA0109D43B4F20E8AF57BFAD6048A4004A23` ⇒ **相同**。

### V6 public 契约
- `anchor.schema.json:5` `$comment`：「One markdown document carries at most one fenced \`\`\`anchor block (enforced by tooling, not expressible here).」
- 顶层 `required` lines 8–12 = `schema/scope/claims`；`additionalProperties:false` line 7。
- claim `required` lines **191–206**（14 项：id / subject / claim_type / asserted_status / asserted_by / asserted_at / generation / supersedes / status / body_hash / evidence / authority / valid_until / provenance）。
- claim `properties` 207–302 全量无 `position` / `header` / `line` 类字段；`body_hash` 定义 275–278。⇒ **契约不含位置/头部字段或约束**。

### V7 body_hash
- 语义（`anchor.schema.json:277`）：剔除**整块（含围栏行）**、LF 归一、UTF-8 的 sha256；改块不变、改正文变。
- 实现（`anchor_validate.py:208-210`）：`body = lines[:start] + lines[end+1:]`；`187` 已把 CRLF→LF；`759` 计算并 `880-894` 以 L-03 比对声明值。
- 独立复算（4 真实文件，全部 declared == computed）：

| 文件 | 行数 | 块 | computed |
|---|---|---|---|
| legacy/b8_d1_step6.md | 90 | 27..68 | `sha256:8bffef94…4ac96e` |
| legacy/d10_final.md | 90 | 27..68 | `sha256:1480348b…3d20e0d` |
| h14/documents/f37-homura-s-gun.md | 166 | 110..166 | `sha256:b544fed0…bbccfb7` |
| new_standard/…/F13_B4_case19-9912697.md | 90 | 27..68 | `sha256:2a517f4f…4480e90a` |

- 反事实：**块内**翻 1 个字母（`"asserted_status"` 行首字母）→ 4/4 body_hash **不变**；**正文**（第 3 行）翻 1 个字母 → 4/4 body_hash **变化**。

### V8 重定位哈希不变性
- 模拟：删整块 → 原样插到 H1 之后（其余行零改动）。4 文件（legacy×2 + h14×1 + new_standard×1）结果 **body_hash 完全一致**、总行数不变（90→90、166→166）。
- 最小差异原因：**无需**——迁移未增删任何非块行，正文（文件减块）逐字节相同。反向条件亦实测有效：正文改 1 字符即变（V7），故该不变性只在"纯搬块"时成立。

### V9 push/pull 文本面
- `push.py:48` `DEFAULT_PUSH_BUDGET = 8`；`:49` `LINE_EXPECTATION = 10`。
- item 行格式 `:214-221`：`[severity] key | anchors=N | I= V= C= S= [ | authority=insufficient] | meaning: … | action: …`。
- OK 行 `:315-319`：`OK | boundary=… | status=… | clusters=n leaves=n | I= V= C= S=`。
- 卡片字段（`PushCard.to_dict` 109–131）只有 cluster 级维度（key=scope::claim_type、members、I/V/C/S、模板 meaning/action、root/proof_ref）；**不含**任何 markdown 文档头或 ```anchor 块原文。

### V10 注入链路
- `_format_injection`（`u0_hsg_signal.py:269-283`）：`cards[:4]`（**271**，≤4 卡）；每卡 `lines[:12]`（**276**，≤12 行）+ meaning/action（278–281）⇒ 单块最多 1+4×(1+12+2)+1 = **62 行**。
- `_injectable`（**139-145**）：`isinstance(dict) and not ok and bool(lines) and not error`。
- `prepare_prompt`（**286-320**）前置：enabled 且 text 非空（294–295）；session_id 非空（297–298）；首 prompt 判定 + resume（303–308）；仅注入 `_injectable` 卡（311–317）；无卡即原样返回（318–319）。
- 桥：`u0_http_bridge.py:3410` 调用 → `3413` 以 `prompt_text` 调 `send_prompt`（→ 核 `POST /api/session/:sid/prompt`）→ `3421-3422` 回填 `hsg_signal_injected` 计数。

### V11 生产 leaf 供给
- 生产唯一 `configure` 调用：`u0_http_bridge.py:5773-5777`，只传 `enabled` 与 `publisher=_sse_bus_publish_sync`。
- 模块0 全目录检索 `leaf_provider|leaves=|configure(`：非测试调用点传 `leaf_provider` 的 **0 处**；只有 `test_u0_hsg_signal.py:75/192/233`。
- 传导链：`_STATE['leaf_provider']=None`（59）→ `_get_leaf_provider()` 返回 `lambda: ()`（122–126）→ `raw_leaves=()`（181）→ `fold_constellation(())` 空星座（push.py 288–293）→ items 空 → 单条 OK 行、`ok=True`（304–319、336）→ `_injectable=False`（139–145）。
- ⇒ 现状：**leaves 为空、卡片恒为单条 OK 行、永不注入**。

### V12 F701
- 180 行；块 1 个、start_line **55**；claims **2**；scope **`s5`**；`authority.kind` = **`none` / `none`**。
- body_hash 声明：line 76 与 line 135 **相同**（`sha256:9dbc2a0b…cca5`），且等于独立复算值。

## 三、与前序叶产物（A/B）的关系

- **未采信 A/B 数字**，未把其报告当证据。
- 唯一接触：V4 的字面量命中落在 A/B 文件内，核查后确认是**其自身打印的检索命令/结果**（`A/commands.md:40,43`、`B/commands.md:56,62`、`B/interface_map.json:72`），不构成"仓库存在头部捕获层"的证据。
- 未发现与我复算冲突的数字（我未读取其结论数字，故不做数字比对声明）。

## 四、值得 GL-DR 注意的独立发现（不含改造建议）

1. **legacy 与 new_standard 字节同一**（86/86 SHA256 相同，仅 legacy 多 `index.md`）：new_standard 是归档副本，不是独立重排版。
2. **legacy/new_standard 的块位于文档中段**（27..68，后随 22 行），`末尾 10 行内=0`，与模板 line 31「置于文档末尾」的约定不一致；h14 的 44 份全部符合末尾约定。
3. **模板约定未被机器强制**：模板要求末尾，但 `l0_declared`/`anchor_validate`/`live_snapshot` 均不校验位置（V2）——这是"约定 vs 强制"落差，不是位置依赖。
4. **HSG 注入在当前生产接线下属空转**：构建完整且有界（≤4 卡 / 每卡 ≤12 行），但无叶子源 ⇒ 永不注入（V11）。
5. **V4 覆盖率残余**：`S4_BULK`（缓存/快照/非 f37 证据）126 万文件未达时间墙；该域已扫 6.5GB 中三枚头部针 0 命中，且其性质非代码面。
