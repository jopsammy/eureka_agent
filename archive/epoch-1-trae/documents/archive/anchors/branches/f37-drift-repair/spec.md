# f37 漂移修复 · 机械头部层（spec.md）

> **状态**：规划（L2）。**本批只产出四锚 + 只读证据 + 执行拓扑；未写产品代码、未写 `public/**`、未写 `.anchors/**`、未写 `modules/**`、未写 cherry、未改 Homura 提示词、未跑 dev/live。** 产品实现待人类 `[V]` 后另批。
> **前身**：`.trae/specs/f37-homura-s-gun/`（f37 本体，未闭合；其四锚为本次修复的输入，不因本 spec 改写）。
> **性质**：意图 → 现状漂移的定形修复规范 + 目标契约 + 迁移与验收口径。不替代 GN-004 独立审查与人类裁决。

**规划三问结论：Q1=否｜Q2=是｜Q3=是｜定档=L2**

---

## 〇、三段交接

### (1) 工程过程

1. 逐份读 f37 四锚 + note（`spec.md` 704 行 / `topology.md` 402 / `tasks.md` 864 / `checklist.md` 358 / `note.md` 134）+ 人类裁决档 `.trae/documents/20261031_模块13_legacy86新标准迁移与样张.md` L59（文件名已按实物校正：P2-3）。
2. 读实现/契约原文：`templates/anchor_doc_template.md`、`extractors/l0_declared.py`、`validators/anchor_validate.py`、`ui/live_snapshot.py`、`signal_api/push.py`、`core/scopes.yaml`、`public/schema/anchor/anchor.schema.json`、`modules/模块2.../Homura_prompt.md`、`modules/模块0.../u0_hsg_signal.py`、`u0_http_bridge.py`、`cherry.../OpenCodeKernelManager.ts`。
3. 语料盘点 **5 来源（3 组目录 + 2 单件）**：legacy 目录（87 文件 = 86 载体 + `index.md`）/ h14 44 / new_standard 86 + h05 draft 1 / F701@v2 1；逐文件测块位置、块数、body_hash、schema、scope、claims。
4. 三叶取证：叶 A（语料/位置/哈希）、叶 B（接口/消费者/生产者）、叶 C（**独立**复核 V1–V12；不采信 A/B 数字）。
5. 与人类已裁 fork 对齐，形成本 spec + topology + tasks + checklist + note。

### (2) 交接状态

- **规划已成形；未进入执行。** GN-004 独立审查见 `checklist.md §六`；人类 `[V]` 未发生。
- 目标契约（§二）、Homura 机械头规范（§三）、捕获→拼接接口（§四）、迁移计划（§五）、验收（§六）均已定稿到"可派发"颗粒度。
- 待人类裁决 6 项见 §九（V-DRIFT-1..6，含推荐项与替代项）。

### (3) 最终结果

- 实体产出：本目录五件（spec/topology/tasks/checklist/note）+ 变更档 `.trae/documents/20261110_模块13_f37机械头部漂移修复.md` + 只读证据 `test_reports/f37/drift/{A,B,C}/**`。
- **无产品改动、无契约改动、无 `.anchors`/账本写入、无删除/移动。**

---

## 一、意图 → 现状：漂移诊断（可复算）

### 1.1 原始意图（人类 2026-11-01，逐字）

> **「人类裁决：锚点不应只是一份大 JSON 数组；每个锚点应有独立文档，头部有声明，系统从文档抽取声明；星座成员应直达锚点文档。」**
> —— `.trae/documents/20261031_模块13_legacy86新标准迁移与样张.md` **L59**

拆成三条意图：
- **I-a 独立文档**：一个锚点一份文档（已实装：legacy 86 各一份）。
- **I-b 头部有声明**：文件的**头部**承载声明（**未实装**）。
- **I-c 系统从文档抽取**：捕获层按文档抽取后供 agent 使用（只实装了"任意位置扫块"，未实装"头部抽取"与拼接）。

### 1.2 现状（全部可复算；编号供 checklist 引用）

| # | 现状断言 | 证据（文件:行 / 实测） |
|---|---|---|
| **E1** | 机器接口 = **文末或任意位置**的 fenced ` ```anchor ` 块 | `spec.md §5.1`（旧 f37）：「每个承载锚点的文档最多一个 fenced ```anchor JSON 块」；`templates/anchor_doc_template.md:31`「## 三、声明块（全文唯一，**置于文档末尾**）」；`:10`「一份文档最多一个 fenced `anchor` 块」 |
| **E2** | 提取器**全文扫描、位置无关、不解析头部** | `extractors/l0_declared.py:13-14`（fence 正则无行号锚定）、`:59-81`（`i=0` 逐行扫到末尾）、`:104-115`（只判 0 块 / >1 块，取 `blocks[0]`） |
| **E3** | 校验器**不校验位置** | `validators/anchor_validate.py:185-205`（同款全文扫）、`:744-757`（唯一约束是块**数** DOC-UNIQUE）、`:208-210`（body_hash 剔除块行后拼接，与绝对位置无关） |
| **E4** | UI 生产者只断言块数=1，不管位置 | `ui/live_snapshot.py:271`（`extract_l0(path)`）、`:275-276`（`blocks_found != 1` 才拒） |
| **E5** | 实际语料 **AH-POS 合规头部块 = 0/218** | 口径（P2-1 校正，可复算）：载体枚举 = **显式语料清单（3 组目录 + 2 单件 = 5 来源：legacy 目录 / h14 / new_standard + h05 / F701）**，共 **218** = 86 legacy 归档 + 86 new_standard + 44 h14 + 1 h05 draft + 1 F701@v2（`index.md` 无块，不计载体）。实测：`new_standard/documents` 86 份块恒 `start=27,end=68`（其后 22 行正文）；`legacy` 86 份同形（与 new_standard 86/86 字节相同）；`h14/documents` 44 份块 `start=83–110`（median 91，44/44 块延伸到文件末）；`F701_ANCHOR.md` 块 `start=55`。**h05 draft 块在文件前部（canonical LF 下 `start=12`），但块前有 8 行 blockquote（第 3–10 行）+ 标题/空行，不满足 AH-POS-3，故仍非"合规头部"。** ⇒ **218 份载体中满足 AH-POS-3 者 = 0；迁移目标 131 份（86 ns + 44 h14 + 1 F701@v3）块在头部者 = 0。** 证据：`test_reports/f37/drift/wp0/corpus_manifest.json`（经 F40 适配器 PASS，`wp0/adapter_corpus/**`）。 |
| **E6** | **无任何"头部捕获/拼接"层** | **限定域检索**（P2-4 校正：不是"全仓"）：`anchor-header` / `anchor_header` / `EUREKA_HSG_HEADER` 在 `modules/模块13`、`modules/模块0`、`public/`、`.opencode/agents/Homura`、`.trae/specs`（**排除 `.trae/specs/f37-drift-repair/**` 规划自身**）、`test_reports/f37`（排除 `drift/` 自身探针文本）均 **0 命中**；`front matter` 在 `public/` = 0。C 叶 V4 残余域（`S4_BULK` 126 万文件）未扫完，属缓存/快照域而非代码面，不冒充"全仓 0"。适配器 `input_kind` 无 header 类型。 |
| **E7** | Homura 11 条硬规则**无位置规则** | `modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md`：小节头 `:182`，条文 `:184-194`；11 条中 0 条规定位置；第 10 条 `:193` 只说「对信号 API 可见」（可见性 ≠ 位置）。`.opencode/agents/Homura/prompt.md` 与之**逐字节相同**（14440 B，SHA256 `50617F1A4D6AABA814BDE87DA814EA0109D43B4F20E8AF57BFAD6048A4004A23`）。 |
| **E8** | `public/` 契约**无位置语义** | `public/schema/anchor/anchor.schema.json:5`：「One markdown document carries at most one fenced ```anchor block (enforced by tooling, not expressible here)」；claim `required` 14 项 `:191-206`；`body_hash` 注释 `:275-278`；契约内 `position` / `header` / `头部` / `末尾` 检索 = 0。 |
| **E9** | push/pull **只传聚合卡，不传文档头**；且注入链路**当前空转** | `signal_api/push.py:48-49`（`DEFAULT_PUSH_BUDGET=8` / `LINE_EXPECTATION=10`）、`:214-221`（item 行仅 key/members/I,V,C,S/meaning/action）、`:315-319`（OK 行）；卡片不含块原文。`u0_hsg_signal.py:269-283`（注入上限 `cards[:4]` × `lines[:12]`）、`:139-145`（仅非 OK 卡可注入）、`:294-320`（仅当找到非 OK 卡才改 prompt）；`u0_http_bridge.py:3410→3413`（`prepare_prompt` 结果进 `send_prompt`）。**桥唯一生产 `configure` 只传 `enabled`+`publisher`（`:5774-5777`），生产代码传 `leaf_provider` = 0 处** → 运行期 leaves=`()` → 卡片恒 OK → `_injectable=False` → **永不注入**。 |
| **E10** | 语料存在"散文说头部、代码放中部"的自相矛盾 | `archive/anchors/legacy/index.md:3` 称「机器声明在每份文档**头部**的唯一 `anchor` 块中」，而生成器 `build_documents_v2.py:204`（`body.append("```anchor")`；`## 元信息` 在 `:181`）实际把块写在中部（`start=27`）、模板 `:31` 又要求末尾。**（P2-2 行号校正：`:158` 是 `render_document()` 函数起点，不是块写入行。）** |

### 1.3 漂移判定

- **"机械头"这一层从未实装**：意图 I-b 在**任何**代码路径上都没有对应物（E6）；I-c 只实现了"任意位置扫块"，不是"从头部抽取"。
- 现存三处**互相矛盾的位置口径**（散文"头部" / 模板"末尾" / 实测"中部"），且**代码对三者皆不校验**（E2/E3）——这不是"实现有 bug"，而是**契约缺一层**。
- 结论：本次修复的对象不是"把块挪一挪"，而是**补齐"头部声明"这一契约层**，并让位置从"散文约定"升级为"机械可判"。

---

## 二、目标契约：`anchor-header/v1`

### 2.1 位置规则（"文档头部"的精确定义，唯一）

> 规则名 `AH-POS`，**五条同时成立**。任何一条不成立即"不在头部"。

| # | 规则（原文口径） |
|---|---|
| **AH-POS-1** | 全文**恰好一个** fenced `` ```anchor-header `` 块；fence info string 必须**精确等于** `anchor-header`（不允许多余参数、不允许多空格后的标识）。 |
| **AH-POS-2** | 该块必须是该文档的**第一个围栏代码块**——其开 fence 行之前不得出现任何 ```` ``` ```` 围栏行（行内 code span 不算）。 |
| **AH-POS-3** | 该块之前**只允许**：① 可选 YAML front matter（首行 `---` 至下一个 `---`，含两端）；② 可选**恰好一个** ATX 一级标题行（`# ` 开头，且不是 `## `）；③ 空行。等价判据：**剥掉 front matter 与首个 H1、跳过空行后，第一个非空行必须是该块的开 fence。** |
| **AH-POS-4** | 块之后是正文；正文内**不得出现第二个** `anchor-header`，且**不得出现** `anchor` 块（旧载体退役）——archive 豁免见 §2.4。 |
| **AH-POS-5** | 块与后续正文之间**建议**留一个空行（不参与判据；迁移时**不得**为此增删非块行，见 §2.3-P3）。 |

**判定算法（实现口径，必须逐字可复现）**：

```
text = read_utf8(path); text = text.replace('\r\n','\n').replace('\r','\n')
lines = text.split('\n')
i = 0
if lines[0].strip() == '---':                      # 可选 front matter
    i = index_of_next(lines, '---', start=1) + 1   # 缺失闭合 → AH-POS-3 fail
while i < len(lines) and lines[i].strip() == '': i += 1     # 空行
if i < len(lines) and re.match(r'^# (?!#)', lines[i]): i += 1  # 至多一个 H1
while i < len(lines) and lines[i].strip() == '': i += 1
assert FENCE_HEADER.match(lines[i])                # 否则 AH-POS-3 fail
```

`FENCE_HEADER = ^\s{0,3}`{3,}\s*anchor-header\s*$`（与既有 `FENCE_OPEN` 同形，仅标识不同）。

**被否决的替代口径（记录理由，不采用）**：

- **B1「位于首个 `## ` 之前」**——实测 legacy/new_standard 86 份的首个 `## ` 在**第 7 行**（`## 元信息`），块在第 27 行；该口径会把 86 份"27 行前有 26 行前言"判为合法，等于**保留今天"头部"的歧义**，与人类"顶部"裁决不符。
- **B2「前 N 行（如 ≤15 行）」**——N 是任意数，不是结构判据；前言一长就漂移。
- **B3「文末亦可，只要唯一」**——即现状，已被裁决否决（"不保留双载体"）。

### 2.2 字段集

- **顶层**：`{ "schema": "anchor-header/v1", "scope": <string>, "claims": [...] }`，`additionalProperties: false`（与 `anchor/v1` 同构，**仅 discriminator 与位置不同**）。
- **`claims[]`**：**与 `anchor/v1` 的 claim 完全同构**——必填 14 项 `id / subject / claim_type / asserted_status / asserted_by / asserted_at / generation / supersedes / status / body_hash / evidence / authority / valid_until / provenance`；不得出现 notary 派生字段 `basis_key / content_hash / created_at / updated_at / closed_at`。
- **不新增任何摘要/指针字段**（人类裁决②：不引入摘要层，头=块、单一载体）。`scope` 与 `claims` 同时承载于同一块内。
- **一处增量约束（Homura 义务，非 schema 约束）**：新件默认 **1 文档 = 1 锚点 = 1 claim**；多 claim 仅允许同文档族（同 `scope` + 同 `body_hash`，如 legacy 归档合并块），且必须逐条可解释。

### 2.3 `body_hash`（与头的关系）

| # | 性质 | 口径 |
|---|---|---|
| **P1** | **位置无关** | `body_hash = sha256( LF 归一化后、剔除全部声明块（含 fence 行）的剩余行按原序拼接 )`；块在头/中/尾结果相同（V7 实测 4/4 声明值 == 复算值；块内改 1 字符 → 不变 4/4）。 |
| **P2** | **正文敏感** | 块外任意一个字符变化 → `body_hash` 变化（V7 反事实 4/4）。 |
| **P3** | **迁移不变（本次关键前提）** | "把整块从原位置删除、原样插入到 H1 之后、不改任何非块行" → `body_hash` **逐字节不变**、总行数不变（V8 实测 4/4，含 legacy/h14/new_standard）。**这就是迁移 oracle：迁移后 `body_hash` 必须与迁移前一致；不一致即迁移违规，不得用新 generation 掩盖。** |
| **P4** | **哈希族不合并** | `content_hash`（notary 派生，不落盘）、`evidence.hash`（证据文件）、`anchor root`（Merkle）语义不变，不得与 `body_hash` 混用。 |

### 2.4 旧 `anchor/v1` 的退役 / 兼容 / 迁移口径

- **退役**：`anchor` 载体对**活跃文档**退役（`enforce` 档下 `AH-RETIRED` = block）。新件一律只用 `anchor-header`。
- **不保留双载体**：同一文档同时出现 `anchor-header` 与 `anchor` → `AH-DUAL`（`enforce` = block；`warn` = warn）。
- **compat 三档（单点开关，见 §2.5）**：
  - `off`：只认旧 `anchor`（= 今天行为，回退用）。
  - `warn`：两载体都认；**有 header 的文档**按全部 AH 规则判定；**只有旧 anchor 的文档**记 `legacy_carrier` 警告但放行（保证迁移期不炸存量）。
  - `enforce`：必须有 header；旧 anchor 非豁免即 block。
- **archive 显式豁免（唯一放宽，必须谓词化；P1-2 修正）**：**复用既有 `is_archived_legacy(claim)` 口径**（`validators/anchor_validate.py:496-525`，L-04/L-08 已在用），其逐 claim 条件为**全部成立**：① `claim_type ∈ {closure, evidence}`（既有 P2-1 门）；② `status == "archived"`；③ `provenance == "structured"`；④ `authority.kind == "none"`；⑤ `evidence` 非空且**每一项** `kind == "file"` 且 `ref ∈ .anchors/`（`_ref_is_anchors_history`）。
  - **文档级判定 = 路径护栏 + 该文档的全部 claim 均满足上述 per-claim 谓词**（P1-B）：
    - **路径护栏（必须）**：仅当文档路径在 `.trae/documents/archive/anchors/legacy/**` 下，或**精确等于** `test_reports/f37/hsg/h05/legacy-86.anchor.draft.md` 时，才允许进入文档级豁免。**其他路径一律不豁免**——尤其 `test_reports/f37/hsg/new_standard/documents/**`（M1 迁移目标）的 86 份虽然 claim 与 legacy 逐字节相同（`status=archived`/`authority.none`/`claim_type=closure`），也**不得豁免**，否则 `AH-MISSING` 永不触发、M1 迁移失去机械强制力。
    - **逐 claim 谓词**：`all(is_archived_legacy(c) for c in claims)`；任一 claim 不满足 ⇒ 文档不豁免。
    - 实现签名：`is_archived_legacy_doc(doc, path)`；**路径护栏不得由调用方省略**。
  - 文档级谓词名 = `is_archived_legacy_doc(doc, path)`，实现**必须调用** `is_archived_legacy`，**不得复制/放宽**其条件，也不得全局关闭 AH 规则；活跃 claim（`declared/active/closed/reopened` 等）**一律不放宽**。**实现注记（N-11）**：`is_archived_legacy` 的 docstring 现写「Only L-04 and L-08 may consult it」，WP2 必须**同步修订 docstring/契约说明**（新增 `is_archived_legacy_doc` 作为 AH 豁免消费者）并加反例测试；条件本身不得改动。
  - 实测：h05 draft 86/86 claims 满足（`h05/validate_draft_result.json:9` 的 `archived_legacy_all=true` **仅作字段旁证**；修复批用同一 `is_archived_legacy` 谓词独立复算 86/86；`wp0/adapter_h05/**` 只用于证明 8 条 L-03，**不用于证明豁免**——见 P2-16 / N-06）；legacy 86 份归档同口径。
  - 理由：`.trae/documents/archive/anchors/legacy/**` 是 H-05/H-12 钉过字节的**历史档案**；改写它等于重写历史（违反 I11）并使完整性基线漂移。
- **public 契约**：新增 `public/schema/anchor/anchor_header.schema.json`（1.0.0），`anchor/v1` 保持原位并标注 `@deprecated 2026-11-11（新件禁用；archive 豁免沿用）`；`anchor_adapter.interface.json` 的 `input_kind` 新增 `markdown_anchor_header_block`（CH-DRIFT-3）。**三者均属 public 变更，走 s0601 + Geass + 人类（CH-DRIFT-1/2/3），不在本批。**

### 2.5 校验码与单点策略开关

| 码 | 含义 | `warn` | `enforce` |
|---|---|---|---|
| `AH-SCHEMA` | `schema` 值 ≠ `anchor-header/v1` | block | block |
| `AH-MISSING` | 无 header（且非 archive 豁免） | warn | **block** |
| `AH-POSITION` | 违反 AH-POS-2/3（仅对**含 header 的文档**判定；legacy 文档无 header 块，不适用此码） | block | **block** |
| `AH-DUAL` | header 与 anchor 并存 | warn | **block** |
| `AH-RETIRED` | 仅旧 anchor 且非豁免 | warn | **block** |
| `AH-MULTI` | >1 个 header 块 | block | block |
| `AH-BODYHASH` | `body_hash` 与复算不符 | block | block |
| `legacy_carrier` | 文档仅旧 `anchor` 载体（信息级，不代表通过） | warn（信息级） | warn（信息级） |
| `AH-RETIRED-MANIFEST` | 命中 `RETIRED_CARRIERS` 显式清单项（信息级，不计 block/violation） | info | info |

- **主码唯一（P2-8）**：同一文档只输出**一个主判据码**，按固定优先级取首个命中：`AH-DUAL > AH-MULTI > AH-SCHEMA > AH-POSITION > AH-RETIRED > AH-MISSING > AH-BODYHASH`；其余命中写入 `also[]` 供审计，但**不进主判据**。据此 A-D2-08（仅旧 `anchor` + 活跃 claim）主码固定为 **`AH-RETIRED`**（`warn` 档 severity=warn / `enforce` 档 severity=block），`AH-MISSING` 被抑制。
- **`AH-BODYHASH` 与既有 `L-03` 的互斥（N-03）**：`AH-BODYHASH` 仅用于 **header 载体**的 body_hash 不符；旧 `anchor` 载体仍由既有 **`L-03`** 报（`anchor_validate.py:879-894`）。二者由 `carrier` 字段决定，**不并存、不双报**；主码优先级表只对 `AH-*` 域排序，`L-03` 不入该表。
- **码数口径（N-04）**：`AH-*` 主码 **7 条**（SCHEMA/MISSING/POSITION/DUAL/RETIRED/MULTI/BODYHASH）+ 2 条信息级（`legacy_carrier` / `AH-RETIRED-MANIFEST`）。凡写"AH 六码"处一律按"AH 七码 + 2 信息级"理解；WP2 验收必须覆盖 7 条主码。
- **单点定义**：策略值只允许在 `core/header_policy.py`（新）读取 `EUREKA_HSG_HEADER`（`off|warn|enforce`，缺省 `warn`）并导出；`extractors/**`、`validators/**`、`u0_hsg_signal.py` **不得各自写死**（镜像 AGENTS §4.15 容量参数单点纪律）。
- **默认值**：本 spec 落地时 `warn`；迁移完成 + GN-004 + 人类 `[V]` 后由配置切 `enforce`（切换本身是一次独立变更，须留痕）。

---

## 三、Homura 机械头规范

### 3.1 写什么

1. 文档**顶部**唯一 `` ```anchor-header `` 块（AH-POS 五条）。
2. 块内 `schema` + `scope` + `claims[]`；claim 14 必填；`provenance = declared`。
3. `body_hash` 用**剔除声明块后**的正文实算（P1）；不得手写 notary 派生字段。
4. **不得**在文末/中部再放 `anchor` 块；不得用"正文里的表格"充当声明（表格只是人读）。

### 3.2 何时写

| 时机 | 动作 |
|---|---|
| 新建锚点文档 | **先写头，再写正文**（正文写完后回填 `body_hash`） |
| 状态/证据/权威变化 | **新 `generation` + `supersedes`**，禁止覆盖；`supersedes` 指向同 id 的上一代（L-06 已支持同 id 世代链） |
| 载体迁移（本次） | **只重定位块**：删除原块行、原样插入 H1 之后，**不改任何非块行**；`generation` 与 `body_hash` 均不变（P3） |
| 必须改正文才能合规 | 视为正文编辑 → 新 generation + `supersedes`，并在 `evidence` 增列迁移记录 |

### 3.3 缺头 / 错位如何拒绝

- 写后**必须**调 `anchor_validate`（既有义务）；新增 AH 规则参与同一 `path/pointer/rule/severity/message/fix` 输出。
- `block` 级 → **回滚/隔离**，不得进入活跃集（沿用既有语义）。
- `warn` 级 → 卡片必须显式标注 `legacy_carrier`（不得静默当作 OK，I9/I10）。

### 3.4 与 11 条硬规则的合并（编号不变）

> **11 条编号与原文保留**（引用面广，重编号会造成锚点漂移）。**只增补两处**，并在小节头登记载体迁移。

- **rule 1 增补**（`:184`）："…写在**文档顶部唯一 `anchor-header` 块**中（AH-POS）；`anchor/v1` 载体对活跃文档退役。"
- **rule 10 增补**（`:193`）："声明块必须对信号 API 可见，**且位置符合 AH-POS、可被头部捕获层读到**；不得有隐藏状态。"
- **小节头增补**（`:182` 前）："v2（2026-11-11）：载体由文末任意位置 `anchor` 块上移为文档顶部 `anchor-header` 块；11 条编号不变。"
- **两侧同文（P2-14 写权校正）**：`modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md` 与 `.opencode/agents/Homura/prompt.md` 必须**逐字节一致**（当前已一致，sha256 `50617F1A…4A23`）。**但 `.opencode/agents/**` 不在本支线授权写面**（本批写面见 §9.1）；若需覆盖，必须取得**显式人类授权**并把两侧改动作为**同批原子动作**（单独失败即停手，禁止单侧修改造成漂移）。未获授权时，WP3 只改 `modules/` 侧并把 `.opencode/agents` 同步登记为**未闭合前置**，不得宣称"两侧同文"通过。cherry 侧由 `OpenCodeKernelManager.ts:455` 以文件引用注入，无需改代码。

---

## 四、捕获 → 拼接 → push/pull 接口设计

### 4.1 分层（谁捕获 / 拼给谁 / 何时）

```text
[文档]  anchor-header 块（唯一，顶部）
   │  ① capture：extract_declared(path) → DeclaredDoc{path, carrier, scope, claims[], body_hash, position_ok, policy}
   │     —— 只读文件；不写 .anchors；不重算 body_hash 之外的任何语义
   ▼
[拼接]  ② splice：format_header_context(docs) → "[HSG 声明头 · 自动注入]" 段
   │     —— 每行 = scope | claim id | asserted_status | authority | body_hash[0:12] | path
   │     —— 不生成 meaning/action（那是卡片的职责）
   ▼
[注入]  ③ inject：u0_hsg_signal.prepare_prompt 在四个边界把该段置于用户文本之前
         —— 段顺序：声明头段 → 信号卡段 → 用户原文
```

| 问 | 答（设计定稿） |
|---|---|
| **谁捕获** | 模块13 新增捕获入口（`extractors/` 层，与 `extract_l0` 并列）；**由模块0 在边界处调用**。执行者与 Homura 都不"推"数据，系统读文件。 |
| **拼给谁** | 触发边界的**同一 session 的下一次 prompt**（沿用 `prepare_prompt` 语义）；`session_start`/`session_resume` 也带，使新断面第一眼看到声明。 |
| **何时** | 四个边界（`session_start` / `session_resume` / `pre_closure` / `pre_high_risk`）+ 会话内首次见到某 (path,body_hash,generation) 时。**不是每一次 prompt 都注入**（避免噪声）。 |
| **去重** | 键 = `(path, body_hash, generation)`；会话内已注入集合（与既有 `prompted` / `started_pushed` 同族）。 |
| **预算（P1-10 分段写死）** | **声明头段 ≤ 20 行**（段首/段尾各 1 行 + ≤3 个声明头 × ≤6 行 = 20）；**卡片段沿用既有上限 62 行**（`_format_injection` 实测：1 + 4×(1+12+2) + 1 = 62）；**总注入 ≤ 82 行**（20 + 62）。超预算**必须**写 `还有 K 个声明未展开`（I10 禁止静默截断）。不再使用"总 40 行"（与既有 62 行单卡上限冲突，已废除）。 |
| **文档集合 / 枚举源（P1-9 写死；N-01 两份清单）** | **权威枚举源 = `core/scopes.yaml` 的 `derivation_rules`（路径前缀 → scope 的确定性映射）**；运行期候选集 = 会话 scope 对应 `allowed_path_prefixes` 下的 `.md`，**按绝对路径升序**枚举。会话 scope 绑定：显式 `EUREKA_HSG_SCOPE` > 会话 spec 的 `scope`；无绑定 ⇒ **候选集为空（不注入）**。批次迁移/校验固定**两份清单，不得混用**：① **迁移前枚举** `test_reports/f37/drift/wp0/corpus_manifest.json` = **219 路径 = 218 载体 + `index.md`（excluded）**；② **目标态清单** `test_reports/f37/drift/migration/target_manifest.json`（T-MIG-4 后产出）= **220 路径 = 219 载体（131 header + 87 archive_exempt + 1 retired）+ `index.md`（excluded）**；**A-D9-01 的并集比较对象固定为②**。清单与映射冲突时**以显式清单为准并报 `BLOCKED(spec_manifest_mismatch)`**。**选择优先级固定为**：① `RETIRED_CARRIERS` 永不注入；② `archive_exempt` 默认不注入（`EUREKA_HSG_INJECT_ARCHIVE=1` 才可见，默认 0）；③ 其余 header 文档按 (path, claim id) 升序取前 3；④ 余量写 `还有 K 个声明未展开`。**`F701@v3` 不进入会话注入域**（跨任务锚点、`scopes.yaml` 无 `.eureka/` 前缀；要注入须 H-04 注册前缀，属契约变更）。**不得**以"扫描全仓 md"作为枚举源。 |
| **与 fold/signal 关系** | **折叠不变**：header claims 仍可由既有映射进入 fold 叶（`live_snapshot.py:412-434` 已做）。**拼接层只做事实呈现**，不产出 meaning/action，不重算 root（C-HSG-9 语义不变）。 |
| **与 push/pull 关系（默认 A；待 `[V]-1` V-DRIFT-6 裁）** | **默认 A**：push/pull 契约**不改**（仍输出 cluster 卡）；声明头段是**注入前的独立段**，不进 `PushCard`。若人类选 B（卡内可见），另立 `signal/v2`；若选 C（迁移期并存），双写双预算——均不在本批，须 `[V]-1` 明示。 |

### 4.2 必须同时修复的"空转"事实（否则意图落不了地）

- 现状 E9：生产桥未注入 `leaf_provider` → `leaves=()` → 卡恒 OK → **永不注入**。这意味着即使把块挪到头部，"系统捕获后拼接给 agent"**依然什么都不会发生**。
- 因此：**拼接层的数据源 = 声明头捕获（文件），不是 fold 叶**。这是本修复能兑现 I-c 的必要条件。
- 该修复**不扩大** `push/pull` 契约，也不改动 fold；只在模块0 增加"声明头段"的捕获/格式化/预算/去重。
- 副作用登记：修完空转后，**既有卡片**也会开始真正注入（当前为 0）。这是行为变化，验收必须显式覆盖（`off` 档可回退）。

### 4.3 实现面（写面登记；实现阶段执行）

| 面 | 文件 | 变更性质 |
|---|---|---|
| 策略单点 | `modules/模块13.../core/header_policy.py`（新） | 读 `EUREKA_HSG_HEADER`，导出 `policy()` |
| 退场清单（P2-3） | `modules/模块13.../core/retired_carriers.py`（新；**单 owner 叶 P1/WP1**） | `RETIRED_CARRIERS` 物化（路径 + 后继 + 原 sha256 + 理由）；WP2b/WP4 **只读消费**，不得双写 |
| 捕获 | `modules/模块13.../extractors/header_declared.py`（新）或 `l0_declared.py` 扩展 | 双载体识别 + AH-POS 判定 + `DeclaredDoc` |
| 校验 | `modules/模块13.../validators/anchor_validate.py` | AH-SCHEMA/POSITION/MISSING/DUAL/RETIRED/MULTI/BODYHASH（七码）+ `legacy_carrier`/`AH-RETIRED-MANIFEST` + `--carrier` |
| **活跃过滤（P1-G）** | `modules/模块13.../core/state_vector.py`、`core/fold.py`（必要时 `ui/live_snapshot.py`） | **WP2b**：按 `RETIRED_CARRIERS` 显式排除 `F701@v2`；不改 status；补 `@v2/@v3` 正反测试 |
| 模板 | `modules/模块13.../templates/anchor_doc_template.md` | 头部模板 + 迁移注记 |
| Homura | `modules/模块2.../Homura_prompt.md` + `.opencode/agents/Homura/prompt.md` | rule 1/10 增补 + 小节头 |
| 注入 | `modules/模块0.../u0_hsg_signal.py`（+ `u0_http_bridge.py` 最小接线） | 声明头捕获/格式化/预算/去重 |
| 生成器（P1-7 纳入） | `test_reports/f37/hsg/new_standard/tools/build_documents_v2.py`、`build_new_standard.py`、`test_reports/f37/hsg/h14/c/tools/gen_documents.py` | 写入位置改为"顶部唯一 `anchor-header`"；产出的散文改为与头部一致；验收 = 重生成后 `enforce` 下 AH-* 域 0 block（L-03 既有残留 24 不计入） |
| 契约 | `public/schema/anchor/anchor_header.schema.json`（新，CH-DRIFT-1） | s0601 + Geass + 人类 |
| 契约（P1-14） | `public/schema/anchor/anchor_adapter.interface.json` 的 `input_kind` 新增 `"markdown_anchor_header_block"`（**CH-DRIFT-3**，MINOR） | s0601 + Geass + 人类；**不采用**"复用 `markdown_anchor_block` 改语义"；**s0601 须列消费者影响**：对 `input_kind` 做 exhaustive 枚举校验的消费者必须同步（MINOR 仅指新增枚举，不代表所有消费者无感，O-2） |

---

## 五、迁移计划

### 5.1 分类与目标态

| 类 | 对象 | 数量 | 处置 | body_hash |
|---|---|---:|---|---|
| **M1** | `test_reports/f37/hsg/new_standard/documents/*.md` | **86** | **迁到头部**；生成器对齐前**语料冻结（不得手动改/不得重生成覆盖）**；对齐后 WP4-G **只在沙箱副本重生成**，不覆盖 M1（P1-7/P2-11） | **必须逐字节不变**（P3） |
| **M2** | `test_reports/f37/hsg/h14/documents/*.md` | **44** | **迁到头部**（staging 语料；生成器同纳 WP4-G；重生成同样只在沙箱副本） | 必须不变 |
| **M3** | `.eureka/.anchors/specs/F701_eureka-prokaryon@v2/F701_ANCHOR.md` | 1 | **新目录 `@v3`**，不就地改 v2；**2 claims；`generation = 2`（v2 为 1），每条 claim `supersedes` 逐字指向 v2 对应 claim id**（P1-4）；**@v3 必须沿用 v2 的 `id` 与 `subject` 原值**（名称中的 `v2` 是历史标识、不是 generation；否则 L-06 的 `(subject, claim_type)` 键校验会失配，P1-3 的链判定落空，N-10）；scope `s5`；authority `none`；**@v3 不得复制 `(id, generation=2)` 两次**；**evidence 必须用创建时实算的稳定非 `.anchors/` 目标**（不得复制 v2 的 5/6 陈旧哈希；L-08 禁止活跃 claim 引 `.anchors/`；无稳定目标 ⇒ 返回闸门包） | 必须不变 |
| **M4** | `.trae/documents/archive/anchors/legacy/*.md`（86 带块 + `index.md`）+ `test_reports/f37/hsg/h05/legacy-86.anchor.draft.md` | 86 + 1 | **不迁移**（archive 豁免，字节冻结）；`index.md` **无块、不计载体**（P2-12） | 不改（不重算） |
| **M4b** | `.eureka/.anchors/specs/F701_eureka-prokaryon@v2/F701_ANCHOR.md` | 1 | **不就地改**；登记为 `RETIRED_CARRIERS` 显式清单项（路径 + 后继 `@v3` + 原 sha256 + 理由）；**其 claim 的"非活跃"由 WP2b 在 `state_vector`/`fold` 入口按 `RETIRED_CARRIERS` 显式过滤**（`status` 仍是 v2 文件内的 `declared`，现行实现按 status 不会自动非活跃）+ `@v3` 的 `supersedes` 链由 L-06 校验——见 §5.2 的活跃判定口径（P1-3 选项 a + P1-G） | 不改（不重算） |
| **M5** | 新件 | — | 只用 header | 建件时实算 |

**守恒（目标态）**：**219 份带声明载体的 md = 131 header + 87 archive 豁免 + 1 retired 清单**。

- `131 = 86（new_standard）+ 44（h14）+ 1（F701@v3）`
- `87 = 86（archive/anchors/legacy 带块）+ 1（h05/legacy-86.anchor.draft.md）`
- `1 = F701@v2`（被 `@v3` 取代但**不就地改**，故以显式清单退场；不得计入 header，也不得漏计）
- **迁移前带载体 = 218 = 86(legacy) + 86(new_standard) + 44(h14) + 1(h05 draft) + 1(F701@v2)**（P1-1 双口径）；**目标 219 = 迁移前 218 + 新增 F701@v3 1**（v2 仍以 retired 清单在册）。
- **活跃判定口径（P1-3 选项 a + P1-G 修正）**：现行实现按 `status` 过滤活跃（`core/state_vector.py:57` `INACTIVE_STATUSES={superseded,retracted,archived}`、`:196-208` `active_leaves()`；`core/fold.py:209` 同口径），**没有"supersedes 链→活跃"解析器**。因此 `F701@v2` 的两条 `status=declared` **不会因 `@v3` 的 `supersedes` 自动变为非活跃**。本 spec 采用：
  - **新增 WP2b（写面）**：在 `core/state_vector.py` / `core/fold.py` 入口按 `RETIRED_CARRIERS` **显式排除** `F701@v2`（不改 v2 文件；UI 路径若仍直接读 `status`，同步 `ui/live_snapshot.py`）；
  - `@v3` 建立 `generation=2` + `supersedes`（L-06 校验链）；
  - **A-D9-08 ④ 的活跃唯一改由 `state_vector.active_leaves` / `uniqueness_violations` 执行**：断言 `@v2` 不在活跃集、`@v3` 在、同键 `uniqueness_violations=0`。
  - **禁止静默跳过 AH**：若 WP2b 未落地或 `@v3` 链无效，`@v2` 仍按 `AH-RETIRED` block，停手上报。**若人类选择"就地改 v2 `status=superseded`"（选项 3）**，须显式授权并对 `.eureka/.anchors/**` 留痕，且与 M4b"零改动"冲突须单独裁决。
- `index.md` 不计入载体（P2-12：legacy 目录 **87 个文件** = 86 载体 + 1 无块索引；archive 豁免 **87 个载体** = 86 legacy + 1 h05，二者不是同一口径）。
- **语料语义（供 `[V]-1` 知情）**：`new_standard/documents` 86 份是 legacy 归档的**逐字节副本**（scope `f37/b7`、`status=archived`、`authority.kind=none`、active=0）；M1 迁的是**归档 claim 的副本**，不是活跃新增件。这影响"131 目标"的语义判断，但不改变守恒计数。
- **不得出现"同一文档双载体"**（豁免/退场文档内部也只有旧块一个载体）。
- **退场不得用"全局关闭 AH 规则"实现**：`RETIRED_CARRIERS` 必须是**逐路径显式清单**（含理由与后继），物化于 `modules/模块13.../core/retired_carriers.py`（**单 owner = 叶 P1/WP1**；WP2b/WP4 只读），命中项跳过 AH 检查并输出 `AH-RETIRED-MANIFEST` 信息级记录；清单外一律按 §2.5 判定。

- **【2026-11-12 校正 · append-only · M3 人类裁决替换】** 人类裁决（逐字）：「**删除 FIXATION、删除 @v2、F701 五份固定文档就地各加机械头、不建 @v3**」；并裁定：「**FIXATION 是 F701 spec 自带的冻结记录，但『禁止就地修改 + 新版本目录』是 FIXATION 自扩纪律；人类裁定铲掉 FIXATION、就地加头、删除 @v2。**」据此：
  - **M3（新）**：`.eureka/.anchors/specs/F701_eureka-prokaryon/{spec,topology,tasks,checklist,note}.md` **五份固定文档就地各加一份 `anchor-header/v1`**（AH-POS 合规：H1 后、正文前）；**删除 `FIXATION.md`**；**删除 `F701_eureka-prokaryon@v2/`**；**不建 `@v3`**。删除动作由 Homura 执行（本批只做 payload 准备与草稿同步）。
  - **守恒重算（目标态）**：**135 header = 86（new_standard）+ 44（h14）+ 5（F701 五份固定文档）**；**archive 豁免 87**（86 legacy + 1 h05）；**retired = 0**；**总载体 222 = 135 + 87 + 0**。
  - **迁移前载体（@v2 删除后）**：**217 = 86(legacy) + 86(new_standard) + 44(h14) + 1(h05)**；目标 **222 = 217 + 5（F701 就地新增 header）**。
  - **原口径（已被人类裁决替换，原文保留不删）**：`219 = 131 + 87 + 1`、`131 = 86 + 44 + 1(F701@v3)`、`retired = 1(F701@v2)`、`迁移前 218`——**仅作历史对账，不得再作验收值**。
  - **M4b 退场清单归零**：`RETIRED_CARRIERS` 不再登记 `F701@v2`（文件已删除）；`AH-RETIRED-MANIFEST` 计数 = 0。

### 5.2 迁移不变式（硬）

1. **I-MIG-1**：迁移后 `body_hash` 与迁移前**逐字节相同**；总行数不变；非块行**零增删改**。
2. **I-MIG-2**：对**纯重定位**（M1/M2）的 `generation` / `supersedes` / `status` / `authority` / `evidence` **零改动**；M3 是**新建 `@v3` 世代**（`generation=2` + `supersedes`，P1-4），不属"就地迁移"，@v2 文件零改动。
3. **I-MIG-3**：archive 目录**字节零改动**（前置/后置 SHA256 全量对照）。
4. **I-MIG-4（P1-D 修正）**：
   - **调用口径（钉死）**：单次调用 `anchor_validate.py <载体集> --hash-scope all --max-files 240 --max-claims 512`；**不得逐文件分跑**（否则跨文档 supersedes 落入 `not judged`）、不得用默认 `--max-files 64`（87 份批量会被硬拒）。
   - **131 份 header 目标**：`AH-*` 域 **0 block**。
   - **87 份 archive 豁免**：`AH-*` 域 0 block（可出 `legacy_carrier` info）；**但既有 `L-03` 不因豁免而消失**（豁免只覆盖 L-04/L-08）——已知 **24 条 `L-03`**（`new_standard` 8 + `legacy` 8 + h05 8），同源于 8 个 `.anchors/S2_步1..步8.json` 证据文件漂移。**该 24 是"已知 8 源"外推（h14 44 份未实跑）**；**T-MIG-0 必须用 131+87+1 全集单次调用 `--hash-scope all --max-files 240 --max-claims 512` 实测替换 24**，实测值与 24 不等即停手重列。**登记为已接受残留**，从 block 计数显式扣除；不得把 24 条写成 0。
   - **1 份 retired（`F701@v2`）**：输出 `AH-RETIRED-MANIFEST` info；其 evidence 中 **5/6 已陈旧（L-03）**（**as-of 2026-11-11 17:54**；若 F701 工作流继续改动则重列），**单独登记、不计入上述 24 条、也不得静默写成 0 violations**。
   - **@v3 证据取稳**：@v3 必须使用**创建时实算的稳定非 `.anchors/` 证据**（L-08 禁止活跃 claim 引 `.anchors/`；v2 的旧哈希不可复制）；若无稳定证据目标 ⇒ **M3 返回闸门包，不得伪造 PASS**。
   - **重开条件**：若 `.anchors/S2_步N.json` 被更新使 L-03 数 ≠ 24（131+87 验证集）或 retired @v2 单列 ≠ 5 或来源变化 ⇒ 停手重列，不得沿用旧口径。
   - **【2026-11-11 校正 · append-only · WP4a】实测 `L-03 = 37`（`legacy 8 + ns 8 + h14 13 + h05 8`）**，替换上文 **24**（= 外推值，已被实测替换；原文 24 保留不删）。证据：`test_reports/f37/drift/wp2/REPORT.md:43`（L-03 实测 37，含 h14 13）、`test_reports/f37/drift/wp2/corpus_result.json`；WP4a 复算：`test_reports/f37/drift/migration/validate/validate_result.json`（131+87 等价集 217 份 `L-03=37`；retired `F701@v2` 单列 `L-03=10`，不计入 37）。差异全部来自 h14 44 份的 13 条；`legacy 8 + ns 8 + h05 8` 与 24 口径一致。**不得再以 24 作为停止条件或验收值**。
5. **I-MIG-5**：迁移脚本必须**幂等**（二次运行 0 变化）且有 dry-run。
6. **I-MIG-6（P1-5 新增）**：迁移前后**声明块 JSON 深度相等**（`json.loads(block_before) == json.loads(block_after)`），或**块文本 byte sha256 相等**（二选一，写死在迁移脚本）；块外内容仍由 I-MIG-1 约束。**红先证**：把 `asserted_status` 改 1 个字符 → I-MIG-6 **必红**。
7. **I-MIG-7（P1-4 新增；P1-C/P1-G 修正）**：① **活跃唯一**按 `(scope, subject, claim_type)` 至多 1 个活跃 claim；活跃集以 `state_vector.active_leaves`（`status ∉ {superseded,retracted,archived}`）+ **WP2b 的 `RETIRED_CARRIERS` 显式排除**为准，`@v2` 不在活跃集、`@v3` 在、同键 `uniqueness_violations=0`；② **新增载体不得引入新的 `(id, generation)` 冲突**（相对迁移前基线）；③ `@v3` 的 `(id, generation=2)` 必须唯一且 `supersedes` 指向同 id 的 v2。**已知前置（不得误判为迁移失败）**：legacy 86 / new_standard 86 / h05 draft 三者 claim 逐字节相同，故既有 **86 个 `(id, generation=1)` 各出现 3 次**（258 条 = 86×3；**重复条数 = 258 − 86 = 172**）；这不是本次迁移引入的冲突，必须作为基线登记（`A-D9-08` 断言"冲突集合 == 已知 86 键"且"新增冲突 = 0"；停止条件中的 **L-06 重复基线 = 172** 即由此推导）。

- **【2026-11-12 校正 · append-only · M3 就地加头】** I-MIG-2 中「M3 是**新建 `@v3` 世代**（`generation=2` + `supersedes`）」**已被人类裁决替换**：M3 = **五份固定文档就地新增 `anchor-header/v1` claim（`generation=1`、`supersedes=null`、`provenance=declared`）**，**不改正文**；**I-MIG-1 仍适用**（加头后 `body_hash` 逐字节不变，块外零增删改）、**I-MIG-6 仍适用**（块 JSON 深度相等基线由本批 payload 给出）。**原 @v3 / generation=2 / supersedes 表述保留作历史，不删。** `@v2` 删除后 `RETIRED_CARRIERS` = 空清单（retired=0）。

### 5.3 顺序

```
T-MIG-0 冻结基线（131+87 全量 sha256 清单 + 既有 L-03 基线 24 条 + 86 组三重重复基线）
  → T-MIG-1 dry-run（生成本地预览 + 逐文件 body_hash 对照）→ 人类确认
  → T-MIG-2 写 M1（86）→ 校验 → T-MIG-3 写 M2（44）→ 校验
  → T-MIG-4 建 F701@v3（新目录，fresh evidence）→ 校验 v2 零改动
  → T-MIG-5 全量复算（**目标态 219 守恒 = 131 + 87 + 1；对迁移前 218 的差 = 新增 F701@v3 1** / 0 双载体 / 0 字节漂移 / AH 域 0 block / L-03 残留 == 24（131+87 集；retired @v2 5 单列）/ L-06 重复基线 == 172）
  → T-MIG-6 复跑 CP-F37-SYS as-of（`recheck_after_ruling.py --refresh-on-drift`）
  → T-MIG-7 `warn` → `enforce` 切换（独立变更 + 留痕）
```

- **【2026-11-12 校正 · append-only · 序列替换】** **T-MIG-4（新）** = 五份 F701 固定文档**就地加 `anchor-header`** + **删除 `FIXATION.md`** + **删除 `F701_eureka-prokaryon@v2/`**（三者由 Homura 单批执行；本叶只准备 5 份 payload 与草稿同步）；**无 `@v3` 新目录**。**T-MIG-5（新）目标态守恒 = 222 = 135 + 87 + 0**（原 `219 = 131 + 87 + 1` 保留作历史，不作验收值）。

### 5.4 例外处置

- 若某文档无法"纯重定位"满足 AH-POS（例如块前后紧贴标题导致 Markdown 结构问题）：**不得**擅自增删行；登记例外 → 走"正文编辑 + 新 generation"，并在迁移报告逐条列出。
- 若 M1/M2 的 `body_hash` 对照出现任何 ≠：**立即停手**，该文档不进迁移批次。
- **既有 L-03 残留（P1-D）**：24 条（ns 8 + legacy 8 + h05 8，同源 8 个 `.anchors/S2_步N.json`）登记为已接受残留；若证据文件被更新导致数量/来源变化 ⇒ 停手重列，不沿用旧口径。
- **@v3 证据（P1-D）**：若找不到稳定非 `.anchors/` 证据目标 ⇒ M3 不执行，返回闸门包；不得复制 v2 陈旧哈希或伪造 PASS。
- **正文散文变假（P1-6，价值判断，待 `[V]-1` 裁）**：130 份迁移目标（86 ns + 44 h14）的正文含"下方/文末唯一 `anchor` 块"表述（实例：`new_standard/documents/b8_d1_step6.md:5`「只存在于下方唯一的 `anchor` 块中」；`h14/documents/f37-homura-s-gun.md:5`「只存在于文末唯一的 `anchor` 块中」；h14 生成器 `gen_documents.py:230` 标题「全文唯一，置于文档末尾」）。迁头后这些散文**变假**。**不得静默选边**，两条路径登记如下：
  - **(a)（推荐）允许最小正文改写 + 新 `generation` + `supersedes`**：只改"下方/文末"→"顶部"等定位词（不改语义），并因 `body_hash` 变化而升代；迁移不变式 I-MIG-1 对这批文档**改走增量例外**（逐文件在迁移报告列出旧/新 generation 与 `body_hash`，并保留旧块 JSON 于 `supersedes` 链）。
  - **(b) 接受并登记为已知残留**：散文保持原文（`body_hash` 不变，I-MIG-1 原样成立），在 `conservation.json` 与四锚登记"已知残留：N 份正文定位词与头部事实不符"，作为 `[V]-1` 的签收已知项。
  - **实现前置**：若选 (a)，WP4-G 必须同步生成器散文；若选 (b)，生成器**新件**仍生成正确散文（旧件残留登记）。

---

## 六、验收判据（D-*，映射 `checklist.md`）

| # | 判据 | 证据形态 |
|---|---|---|
| **D-1** | 目标契约定稿：AH-POS 五条 + 字段集 + 退役/豁免口径 + body_hash P1–P4 | 本 spec §二 + `anchor_header.schema.json`（草案） |
| **D-2** | 位置可机判：11 个正反 fixture 全部精确命中 `rule+pointer` | 通道 A 用例 A-D2 |
| **D-3** | `body_hash` 三性质成立（位置无关 / 正文敏感 / 迁移不变） | A-D3 + 130 份实测（M1 86 + M2 44）+ `@v3` 单独基线 |
| **D-4** | archive 豁免是**谓词**而非全局关闭；活跃 claim 不放宽 | A-D4（含反例：活跃 archived? 用 craft 反例） |
| **D-5** | 策略开关三档 × 三种文档状态 = **9 格**（P2-7 校正）行为正确；`off` = **代码级回退**（仅对未迁移语料完全回退；header-only 文档在 `off` 下按旧路径返回"无 anchor 块"拒绝） | A-D5（9 格，逐格写死期望码）+ A-D8 |
| **D-6** | Homura 侧：11 条编号不变 + 两处增补 + 两侧逐字节同文；缺头/错位写入被拒（红先证） | A-D6 + B-D2 |
| **D-7** | 捕获→拼接：声明头段确实进入 prompt，含 scope/claim id/status/authority/body_hash 前缀；预算与 `还有 K 个` 正确 | A-D7 + B-D1 |
| **D-8** | 拼接不重算 meaning/action、不动 fold/root；卡片段与声明头段互不串味 | A-D8（静态断言 + 结构断言） |
| **D-9** | 迁移守恒 **逐文件分类计数**：219 = 131 + 87 + 1（retired 清单）；**迁移前 218**；0 双载体；0 字节漂移；幂等；**I-MIG-6 块 JSON 深度相等**；**世代唯一（基线 86 组三重重复 + 新增冲突 0）**；**既有 L-03 残留 = 24** | A-D9（含逐文件 `classification`） |
| **D-10** | 双通道 A/B 全绿（红先证 + 器械自检成立） | `checklist.md §三/§四` |
| **D-11a** | `EUREKA_HSG_HEADER=off` **代码级回退**可用（9 格矩阵逐格期望） | A-D11a（= A-D5 的 `off` 行） |
| **D-11b** | **数据级回退**：`backup/<sha256>.md` 按 sha256 校验后逐文件还原（archive 不动） | A-D11b |
| **D-12** | GN-004 通过 + 人类 `[V]` 签收 | 审查记录 + 签收记录 |
| **D-13** | **正文散文一致性（P1-6）**：按 `[V]-1` 裁决执行 (a) 最小正文改写 + 新 generation/supersedes，或 (b) 登记已知残留；两路径各有可机判清单 | `drift/migration/prose_consistency.json` + `[V]-1` 记录 |
| **D-14** | **生成器对齐（P1-7）**：三份生成器重生成后块在顶部、散文一致、`enforce` 下 AH-* 域 0 block（L-03 既有残留 24 不计入）、二次重生成幂等 | A-D14 + WP4-G |
| **D-15** | **adapter 契约影响（P1-14）**：`input_kind` 新增 `markdown_anchor_header_block`（CH-DRIFT-3，MINOR 向后兼容） | A-D15 + s0601（Geass/人类） |
| **D-16** | **活跃过滤（P1-G）**：WP2b 在 `state_vector`/`fold` 按 `RETIRED_CARRIERS` 排除 `@v2`；`@v2` 不在活跃集、`@v3` 在、同键 `uniqueness_violations=0` | A-D9-10 + WP2b |

- **【2026-11-12 校正 · append-only · D-9/D-16 口径】** 人类裁决删除 `@v2`、不建 `@v3`，故：**D-9 守恒改为 `222 = 135 + 87 + 0`**（原 `219 = 131 + 87 + 1` 保留作历史）；**D-16 的 `@v3` 断言失效**，改为「`@v2` 文件已删除、`RETIRED_CARRIERS` 为空、`AH-RETIRED-MANIFEST` 计数 0」，五份 F701 固定文档新增 header 的活跃唯一按 `(scope, subject, claim_type)` 各自成键、不引入同键冲突。

---

## 七、红先证 / 器械自检 / 双通道

- **红先证（全案强制，两跑制）**：每条新判据先证明**能红**（故意断言错期望 → `AssertionError`），再证明**能绿**。位置类必须至少 5 条反例：尾部块、中部块、`##` 之后、双载体、无块。`body_hash` 类必须证明"块内改写 → 不变"与"正文改写 → 变"。
- **器械自检（观测动作发生性）**：文件类 = 目标文件存在且 `anchor-header` 命中数 >0；解析类 = 实际读到 131 份；注入类 = 注入文本可在核侧检索到 nonce/claim id；进程类 = 端口 owner 与预期一致。**自检不成立 → 该案只能判 `UNDECIDABLE`，不得报产品红/绿。**
- **双通道**：
  - **通道 A（机械化）**：A-D1~A-D11（契约/位置矩阵/哈希/豁免/策略/拼接/结构/迁移/回退）。经 `test_reports/_harness/test_entry_adapter.py` 唯一入口执行（§4.13 F40）。
  - **P1-12 取证口径**：漂移诊断（E1–E10）的原始 A/B/C 取证为**直跑 python / 手工只读**，**不构成 F40 闭合证据**。本修复批已把可适配器化的两项经 F40 复跑并留证：`wp0/adapter_A_census/**`（A 语料盘点 **PASS**）、`wp0/adapter_corpus/**`（载体清单 **PASS**）；B（手工只读、无脚本）与 C（脚本 150s/238s，超默认 120s 且未获人类特批）**降级为"辅助只读取证"，不构成闭合证据**；因此"漂移诊断 = 已闭合"降级为**"辅助只读取证 / 当前不可判定"**（见 note §一(2)、checklist §七）。
  - **通道 B（MDLT）**：B-D1（真实 Homura 写头 → agent 下一轮 prompt 含声明头段，逐字段机判）、B-D2（错位写入被拒且无文件变化）。前置门（实例归属/三源端口/agent API/eureka=madokaEnabled/路由/provider `deepseek-flash`/输入口/资源）全过才注入；单案 ≤120s；失败即 `BLOCKED/UNDECIDABLE`。

---

## 八、停止条件与回退

**停止（任一命中即停手，保留 partial 证据，上报）**：

1. 迁移中任一文档 `body_hash` 漂移（I-MIG-1 破）。
2. archive 目录字节漂移（I-MIG-3 破）。
3. 出现双载体（I-MIG-5 破）。
4. `enforce` 下 131 份 AH-* 域非 0 block，或 L-03 数 ≠ 24（131+87 验证集）或 retired @v2 单列 ≠ 5 或 L-06 重复基线 ≠ 172。
5. `avail < 6144MB` 或单进程 RSS > 1GB。
6. 任一单次执行 > 5min（未获批）。
7. 红先证失败或器械自检不成立 → 该案 `UNDECIDABLE`。
8. 需要在 `public/**`/`.anchors/**` 落位而未获人类授权。

**回退**：

- **代码级回退** `EUREKA_HSG_HEADER=off`：捕获层/校验器/注入层全部回到"只认旧 `anchor`"，`enforce` 规则不启用。**语义边界（P1-8）**：`off` 只回退**代码行为**，**不回退数据**；对**已迁移**文档（只有 header、无旧 `anchor`）`off` 下旧路径找不到载体 ⇒ **拒绝（旧码 `DOC-UNIQUE（旧校验器；UI DRAFT_BLOCK_MISMATCH）`，不产生 AH-* 码）**，故 `off` 的"完全回退"承诺**仅对未迁移语料成立**。
- **数据级回退**：迁移前按 `sha256` 复制到 `test_reports/f37/drift/backup/<sha256>.md`；回退 = 校验 sha256 后逐文件还原（archive 从未改动，无需回退）。`off` + 数据还原 = 完整的迁移回滚。
- **迁移回退**：迁移前把待改文件按 `sha256` 复制到 `test_reports/f37/drift/backup/<sha256>.md`；回退 = 按 sha256 校验后还原。
- **契约回退**：`anchor_header.schema.json` 未落 `public/` 前，校验器用内置 schema；落位后回退需单独 public 授权。
- **注入回退**：删除声明头段代码路径即回到"仅卡片"；不影响 fold/notary/账本。

---

## 九、边界与未闭合（含待人类裁决）

### 9.1 本批边界（自证）

- **写**：`.trae/specs/f37-drift-repair/**`、`test_reports/f37/drift/**`、`.trae/documents/20261110_模块13_f37机械头部漂移修复.md`。
- **未写**：`public/**`、`.anchors/**`、`modules/**`、`cherry-studio-v1.9/**`、`.eureka/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`.trae/specs/f37-homura-s-gun/**`（f37 本体四锚零改动）。
- **未跑**：dev、live、共享核/桥、git。

### 9.2 待人类裁决（6 项，选择题）

| # | 议题 | 选项 |
|---|---|---|
| **V-DRIFT-1** | 位置严格度 | **A（推荐）** AH-POS-3 严格（front matter + 单个 H1 之后，块前只允许空行）/ B 允许 H1 后至多 N 行人读前言（会保留"前言任意长"的歧义） |
| **V-DRIFT-2** | archive 豁免是否可接受 | **A（推荐）** 86 份历史档案字节冻结、走谓词豁免 / B 强制迁移档案（改写历史字节，H-05 基线漂移、违反 I11） |
| **V-DRIFT-3** | `anchor/v1` 契约去留 | **A（推荐）** 保留并标 `@deprecated`（archive 豁免仍需）/ B 由 public 授权删除（需单独 s0601） |
| **V-DRIFT-4** | 是否本修复内一并修"注入空转"（E9） | **A（推荐）** 一并修（否则 I-c 无法兑现）/ B 仅做头部契约，空转另立支线 |
| **V-DRIFT-5** | **P1-6 正文散文变假** | **A（推荐）** 最小正文改写（"下方/文末"→"顶部"）+ 新 `generation` + `supersedes`，走增量例外 / B 保持正文（`body_hash` 不变）+ 登记为已知残留 |
| **V-DRIFT-6** | **P2-15 push/pull 并存语义** | **A（推荐）** push/pull 契约不改，声明头段作为**注入前独立段**（不进 `PushCard`）/ B 卡片内也可见（另立 `signal/v2`）/ C 迁移期两者并存（双写、双预算） |

### 9.3 其他未闭合

- 人类 `[V]-1` **未发生**；GN-004 **G-DRIFT-0 已拉（CAUTION-PASS，P0=0/P1=14/P2=17）**；修复批已逐条关闭 P1-1…P1-14 并处理 P2，**待 GN-004 完整复审**（结论见 `note.md §六`）。
- `public/` 落位（CH-DRIFT-1/2/3）未启动，需 s0601 + Geass + 人类；**CH-DRIFT-3 = `anchor_adapter.interface.json` 的 `input_kind` 新增 `markdown_anchor_header_block`**（P1-14）。
- **P1-7 生成器未纳入的风险**已由 WP4-G 承担：在三份生成器对齐前，M1/M2 语料**冻结**（不得重生成覆盖）。
- B 通道（MDLT）需 dev 实例 + offset 领用 + MDLT v2 前置门，未在本批执行。
- **写面归因（P2-7，当前不可判定）**：仓库无 VCS 基线（`git status` 全 untracked）；窗口内 `.eureka/**`、`modules/模块i_EurekaProkaryon/session/**` 有并行支线变动，无法归因本批。本批写面自证 = §9.1 路径；**`[V]-1` 时请人类确认窗口变动归属**（若为本批 ⇒ 违规；若为他线 ⇒ 登记后放行）。
- f37 本体（H-14f / C-HSG-6 / C-HSG-12 / 最终签收）状态**不因本 spec 改变**。

---

### 9.4 假设清单与重开条件（N-13）

| # | 项 | 状态 | 依据 / 若被推翻则重开 |
|---|---|---|---|
| A-1 | 载体枚举 = 5 来源显式清单（3 组目录 + 2 单件）；218/219 拆分成立 | **已验证** | `wp0/corpus_manifest.json`（F40 PASS） |
| A-2 | `body_hash` 位置无关、纯搬块不变 | **已验证** | C V7/V8 4/4；A 抽样 6/6；GN-004 独立复算 |
| A-3 | 迁移目标前提：无 front matter + 恰 1 个 H1 + **只有 h14 44/44 在 anchor 块前另有 ```` ```text ```` 围栏块** | **部分验证（GN-004 130/130：H1=1、front matter=0；44/44 h14 不满足"块为全文首围栏块"）** | 迁移不受阻：把 header 迁到 H1 之后即成为首围栏；**重开动作**：WP4 dry-run 逐文件确认"迁后块前无围栏行"，否则登记例外并停手（P1-A） |
| A-4 | F701@v2 两条 claim 的 `(id, subject)` 可在 @v3 原值沿用 | **已验证（实物）**：id = `F701.eureka-prokaryon.status.snapshot` / `F701.eureka-prokaryon.anchor-block.v2`；subject = `{task, F701_eureka-prokaryon}` / `{checkpoint, F701:anchor-block:v2}`；claim_type `evidence`/`custom`；generation 1；scope `s5`；authority none | 若字段不可沿用 ⇒ 改走 §5.4 例外并同步 L-06 口径（N-10）；v2 的 6 个 evidence 中 5 个已陈旧，@v3 必须用 fresh 非 `.anchors/` 目标 |
| A-5 | `.opencode/agents` 侧 Homura prompt 可获得写授权 | **未定（人类前置）** | 若拒绝 ⇒ WP3 只改 modules 侧，A-D6-04 登记未闭合 |
| A-6 | `.eureka/.anchors/**` @v3 可获得逐路径写授权 | **未定（人类前置）** | 若拒绝 ⇒ M3 不执行，131 目标不成立，M1/M2 迁移独立成立但守恒改口径 |
| A-7 | 生成器三份可安全改为顶部载体且重生成幂等 | **推断（待 WP4-G）** | 若重生成不幂等 ⇒ 停止 WP4，回退生成器备份 |

**重开条件（任一命中即重读 topology/spec 并重排）**：A-1/A-2/A-3 任一被实测推翻；A-5/A-6 被人类拒绝且影响 131 守恒；A-7 失败；`scopes.yaml` 与显式清单冲突；`enforce` 下 131 份 AH-* 域非 0 block，或 L-03 数 ≠ 24（131+87 验证集）或 retired @v2 单列 ≠ 5 或 L-06 重复基线 ≠ 172。

## 十、修订记录（append-only）

- **v1（2026-11-11）**：本 spec 首版。登记意图→现状漂移 E1–E10（可复算）、目标契约 `anchor-header/v1`（AH-POS 五条 + 字段集 + 退役/豁免 + body_hash P1–P4 + 策略三档 + AH 码）、Homura 机械头规范（11 条增补两处）、捕获→拼接→注入设计、迁移 M1–M5（218 = 131 + 87）、验收 D-1~D-12、停止/回退。**未实现、未迁移、未跑 live、未宣称闭合。**
- **v2（2026-11-11，修复批 GL-FIX）**：关闭 G-DRIFT-0 的 P1-1…P1-14 + P2。要点：守恒双口径 218/219（P1-1）；豁免复用 `is_archived_legacy` 逐 claim + 文档级 all（P1-2）；`@v3 generation=2 + supersedes` 且活跃由链判定（P1-3/P1-4）；新增 I-MIG-6/7（P1-5/P1-4）；正文散文两选项待 `[V]-1`（P1-6）；生成器纳入 WP4-G（P1-7）；`off` = 代码级回退 + 数据回退分离 + 9 格矩阵（P1-8）；枚举源/选择优先级写死（P1-9）；预算 20/62/82（P1-10）；段序校正（P1-11）；F40 取证降级口径（P1-12）；GL-DR `task_id` 缺失如实登记（P1-13）；CH-DRIFT-3（P1-14）。P2-1…P2-17 逐条修正/登记见 `note.md §八`。**仍未实现、未迁移、未跑 live；未宣称闭合。**
- **v3（2026-11-11，复审 #2/#3/#4 修复）**：P1-A（A-3 改"部分验证"，44/44 h14 有前序 `text` 围栏）；P1-B（文档级豁免加**路径护栏**，`new_standard` 86 份不得豁免）；P1-C（I-MIG-7 改为活跃唯一 + 新增冲突 0，登记 86 组三重重复基线）；P1-D（I-MIG-4 改为 AH 域 0 block + 既有 L-03 残留 24 条 + retired @v2 5/6 陈旧单列 + @v3 fresh evidence）；P1-E（议程 1..6）；P1-F（全量 `enforce 0 violations` → AH-* 域 0 block）；P1-G（新增 **WP2b**：`RETIRED_CARRIERS` 显式过滤 @v2；**修正 v2"活跃由链判定"的表述**为现行实现按 status + WP2b 过滤）；D-16/A-D9-10。**仍未实现、未迁移、未跑 live；未宣称闭合。**
- **v4（2026-11-12，M3 人类裁决 · append-only）**：人类裁决**删除 `FIXATION.md`、删除 `@v2`、F701 五份固定文档就地各加 `anchor-header`、不建 `@v3`**。M3 定义替换（§5.1 校正块）；守恒重算 **135 header = 86 + 44 + 5 / archive 87 / retired 0 / 总载体 222 = 135 + 87 + 0**，原 219/131/1 原文保留并标注「已被人类裁决替换」；I-MIG-2 的 @v3 表述、T-MIG-4 序列、D-9/D-16 口径同步校正。**本批只做 payload 准备与 `.eureka/specs/` 草稿同步；删除与就地加头由 Homura 执行。未跑 dev/live；未宣称闭合。**
