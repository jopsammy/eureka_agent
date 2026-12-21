# 05 · V2 设计：全局进展锚点星轨图

> **性质**：设计/取证/迁移分析。**未改任何 UI、产品代码、`public/`、`.eureka/`、Cherry、四锚**；未启停 dev/核/桥；未跑 live/1e6。唯一写面 = 本文件与 `06_v2_implementation_plan.md`。
> **日期**：2026-11-18　**角色**：lelouch/Zero 权威支线下的 V2 设计叶。
> **读法**：`[事实]` 均带 `文件:行` 或当前快照统计；`[推断]` 是设计判断，不作闭合依据。**V2a = 不触公共契约的 UI/外壳/本地服务改造；V2b = 机械头与数据契约迁移（需 s0601 + 人类批准）。**
> **输入**：`01_cluster_tree_intent_map.md`（下称 01）、`02_constellation_audit.md`（下称 02）、`20261118_模块13_锚点星座UI信息设计调优计划.md`（下称 V1 计划）、`工艺锚点族/11_集群树与星座信息设计手册.md`（下称手册 11）、V1 `03_independent_verification.md`、当前 UI 三文件、`real_snapshot.json`、模块13 `core/validators/extractors/signal_api/templates/views`、44 篇 h14 机械头、`serve.py`、`HsgEntry.tsx`、`HsgButton.tsx`、Cherry `HsgEntry.tsx`/`hsgHost.ts`、`idePanelStore.ts`、`AgentNavbar.tsx`。

---

## 0. 结论速览（先给判断，后文逐项论证）

| # | 决策项 | 结论 | 依据 | 阶段 |
|---|---|---|---|---|
| D1 | 新人类语义 | **来源**（`sources`）；机械头字段 `evidence` → `sources` | §2.2；用户裁决 2 | V2a 显示 / V2b 机械头 |
| D2 | `claim_type=evidence` | **改为 `support`（人类名「支撑」）**；V2a 先做显示映射，V2b 落机械值 | §2.2–2.3；14 篇支撑声明与 closure 同受 authority 门控 | V2a 映射 / V2b 机械值 |
| D3 | 4 视图 | **全局 / 状态锚点 / 工艺锚点 / 其他锚点**；无时间视图、无任务/来源/责任伪视图；在星轨图上过滤 | §3；用户裁决 1/4 | V2a |
| D4 | 入口 | Cherry 顶栏 `HsgButton`（有状态 + hover 有效信息）；页面内不再放“打开星轨图”按钮 | §3.2；用户裁决 3 | V2a |
| D5 | 刷新 | `serve.py` 新增 `POST /api/refresh` → 真实执行 `ui/real_snapshot.py --quiet`（单飞/锁/120s 墙）；UI 轮询状态；**绝不在未验证时报成功** | §4 | V2a |
| D6 | 打开文档 | iframe `postMessage` → `HsgEntry` → Cherry host `idePanelStore.requestJump({source:'anchor_doc'})` + 收起整个 overlay；无 IDE 时**复制路径并保持 UI**，不新窗、不 OS 打开 | §5 | V2a（需 Cherry 写权 gate） |
| D7 | 关系 | 全局态**不画对象间连线**（数据里没有 anchor↔anchor 的 `refines/supersedes`）；包含用轨道表达；焦点态只画真实 `evidences` 来源辐条；`at_time` 明令不画 | §6 | V2a |
| D8 | 统计 | 右上「统计」显示授权/分类/来源/校验/技术；状态计数只在总览条，一事实一处 | §7 | V2a |
| D9 | 机械头迁移 | **V2a 不做**；V2b 单独做，需 s0601 + 重钉 oracle + 重生成独立审计。**任何机械头改写都会改文档字节 → 改 root** | §2.5；`core/merkle.py:1-18,58-60`；`ui/real_snapshot.py:363` | V2b |
| D10 | `V2a` 是否含机械头迁移 | **不含**。理由：机械头改名不是显示问题，而是 notary 基线重置；V2a 必须先把人类语义清零 | §2.7 | — |

**一句话**：V2a 把“证据”从人类界面彻底移除、把星座变成可判断的星轨图，并把刷新与 IDE 跳转接成真动作；V2b 才动机械头，因为机械头一动，44 篇文档字节、Merkle root、独立审计与 oracle pin 全部要重钉，且当前仓内**没有独立审计生成器**（硬阻塞）。

---

## 1. 事实基线

### 1.1 当前快照（`real_snapshot.json`，`generated_at=2026-11-16T14:57:13Z`，2026-11-18 读取）

- **[事实]** `scope=f37/homura-s-gun`；`members=44`；`clusters=2`；`root=sha256:874ec35b…`；`oracle.status=match`；`audit_crosscheck.status=match`（44 行）。
- **[事实]** `state_counts.S={settled:32, open:11, unknown:1, conflict:0}`；`V={valid:32, suspect:12}`；`I={intact:43, unknown:1}`；`C={complete:44}`。
- **[事实]** `counts.families={state:36, craft:5, structural:3}`；`counts.authority={human:35, gn004:8, none:1}`；`counts.claim_type={closure:30, evidence:14}`；`counts.evidence_present=44`。
- **[事实]** 两个簇：`f37/homura-s-gun::closure`（30，非关键）、`f37/homura-s-gun::evidence`（14，`critical:true`，`critical_reasons=["authority:insufficient"]`）。12 个非 settled 成员全在 `::evidence` 簇内；唯一 `authority.kind=none` 是 `h14.task.f35-ux-soundscape`；唯一 unknown 是 `h14.task.f24-beta-final-freeze`（`doc_kind=deferred`）。
- **[事实]** 44 篇 h14 机械头：`claim_type` 30 closure / 14 evidence；每篇 `evidence` 4 条（36 篇）或 5 条（8 篇），共 **184 条引用**；`kind` 分布 `file:52 / report:132`；`evidence` 去重后 **55 个来源节点**（来自 `views.evidence.nodes` 的 55 个 `kind=evidence`）。
- **[事实]** `views`：`constellation 46n/44e`（44 `part_of` + 2 cluster）；`task 47n/46e`（44 `part_of` + 2 `refines`）；`evidence 101n/228e`（184 `evidences` + 44 `part_of`）；`time 46n/87e`（44 `part_of` + 43 `at_time`）；`responsibility 50n/95e`（51 `owned_by` + 44 `part_of`）。
- **[事实]** **没有 anchor↔anchor 的 `refines`**；`refines` 只有 2 条，均为 `cluster → scope`。也没有投影 `supersedes` 边（44 篇头里的 `supersedes` 均为自身 id；快照中无 `supersedes` 键）。
- **失效条件**：快照重生成后所有计数按新 `state_counts/clusters` 重算；本文件不承诺数字恒定。

### 1.2 页面与外壳现状

- **[事实]** 页面标题仍是 `Eureka 真实锚点 · 真实快照 · 锚点星座`（`ui/constellation.html:6`）；品牌 `锚点星座`（`:272`）；`真实快照` 徽标（`:273`）；`数据` details（`:276`）；总览首项 `锚点契约总览（只读）`（`:283`）；视图栏 `星座` + `原型未接线：任务 / 证据 / 时间 / 责任`（`:298-302`）；左侧 `需要看` / `全部`（`:337-344`）；卷宗含 `打开证据文件`（`:362`）。
- **[事实]** 页面是 5 行网格（44px topbar / 总览 / 32px 族栏 / 30px 视图栏 / stage；`constellation.html:25`）；族栏显示英文 `state/craft/structural`（`constellation.js:355`）。
- **[事实]** 页面无平移/缩放；`drawRelation()` 是**固定三点伪图**（`cluster/claim/证据`，`constellation.js:1000-1105`），并不读真实关系边；卷宗“关系”行把 `part_of` 与 `evidenced_by` 当字符串展示（`:1300-1304`）。
- **[事实]** 刷新只有“重跑 producer + 刷新页面”的说明（`constellation.js:336`；`ui/README.md:58`），没有页面内真实刷新。
- **[事实]** 文档/证据链接都是 `target="_blank"` 新窗（`constellation.js:1323-1324,1341-1342`；`ui/README.md:115-116`）。
- **[事实]** HsgEntry overlay = 深蓝 40px 标题条 + `新窗口` 链接 + iframe `http://127.0.0.1:8779/`（`ui/react/src/components/HsgEntry.tsx:108-167`）；Esc 只在父窗口监听（`:63-70`），iframe 内按键不冒泡到父窗口（02:182）。
- **[事实]** HsgButton 文案 `星座`、tooltip `Homura-s-gun · 宝石星座`、aria `打开 Homura-s-gun 宝石星座`（`HsgButton.tsx:30-31,49-53`）；没有状态/数据。
- **[事实]** Cherry 薄挂点只读 `settings.madokaEnabled` 并交库（`cherry .../HsgEntry.tsx:19-27`）；`AgentNavbar` 在 `NavbarRight` 内挂 `<HsgEntry />`（`AgentNavbar.tsx:105`）。`hsgHost` 提供 body portal + 局部 error boundary（`hsgHost.ts:16-59,122-192`）。
- **[事实]** Cherry 写面表把 f37 host 标为**只读避让**：`R/pages/agents/components/HsgEntry.tsx`、`hsgHost.ts`、`AgentChatNavbar/AgentContent.tsx`（`.trae/specs/s5-finalization/cherry-write-surface.md:26`）。任何 host 回调改动都需要新的写权授权。
- **[事实]** `idePanelStore.requestJump` 已支持 `source:'anchor_doc'`（`idePanelStore.ts:52-57,864-882`）；`isHostActive()`（`:910`）与 `openFile()`（`:914`）均可用。

### 1.3 V1 已闭合的部分（必须继承，不得回退）

- **[事实]** V1 经 F40 唯一入口 + 独立复验 **PASS**：12 行现状清单、标签近场/不重叠/无长引线、无隐形热区、空白点击无副作用、Esc 阶梯、帮助焦点陷阱、三视口无横向滚动（`03_independent_verification.md:98-109,408-443`）。
- **[事实]** V1 已知残余 P1 无、P2 四项：760 全屏卷宗遮挡画布外焦点徽标；1024 打开卷宗后预算标签 3→2；标签边缘/角点未逐像素穷举；760 徽标 DOM 在但视觉不可见（`03:445-454`；`V1 计划:382-384`）。V2 不得把这些当“已修”或放大。

---

## 2. A · 机械头改名方案

### 2.1 先拆同名异义（否则会误改授权面）

| 名称 | 实际语义 | 是否人类可见 | 建议 |
|---|---|---|---|
| `claims[].evidence[]` | **该声明所依据的来源引用**（`{kind,ref,hash}`） | 是（卷宗/文案） | **改名 `sources[]`，人类名「来源」** |
| `claim_type="evidence"` | 这是一条**支撑性声明**（非闭合声明） | 是（簇名/统计） | **改名 `support`，人类名「支撑」** |
| `views.evidence` / `edges.kind="evidences"` / `node.kind="evidence"` | 来源投影图 | 当前 UI 不消费，但数据契约可见 | **V2b 改 `sources` / `sources_of` / `source`** |
| `evidence_requirement` / `check_with_evidence`（`core/tokens.py:26-82,209-220`；`signal_api/permissions.py:94-124`） | **能力令牌的“须带证据”授权要求**，与声明来源无关 | 否 | **不改**（同名异义，机械改名会破坏授权语义） |
| `evidence_refs`（`signal_api/service.py:122-127`） | 授权检查时传入的来源引用 | 否 | 不改；仅人类文案改「来源」 |
| `evidence_invalid` / `evidence_incomplete`（`signal_api/templates.py:27-120`） | 治理信号的**机器原因码**（簇状态推导） | 间接 | **保留原因码**，只改 `action/meaning` 的人类文案 |
| `evidence` 作为结果信封字段（`u0_anchor_d2.py:133,151`） | 抓取错误的细节载荷 | 否 | 不改 |
| `AnchorLeaf.evidence` / `core/snapshot.py` 的 leaf 字段 | 内部对象/notary 投影 | 否 | **不改**（见 2.5，避免二次 notary 漂移） |

**结论**：改名只发生在**人类语义 + 外部机械头/页面快照投影**；内部授权与错误信封的同名词**不动**。这是最小自洽线，也是防止“全局替换”把授权面改坏的关键。

### 2.2 新名决策

| 候选 | 字段名 | 人类名 | 评价 |
|---|---|---|---|
| **A（推荐）** | `sources` | **来源** | 复数数组、与「凭什么」的自然回答一致；与顶层 `snapshot.source`（数据管线）不同层级，页面用「数据管线」区分即可 |
| B | `references` | 引用 | 与 `refines/supersedes` 等关系词混淆；「引用」也像关系而非依据 |
| C | `basis` | 依据 | 与 notary 的 `basis_key` 撞词；`basis` 已是派生身份名 |
| D | `witnesses` | 见证 | 贴近 schema 注释里的 `witness`，但对人太抽象、太正式 |

**字段选 `sources` / 来源。**

`claim_type` 候选：

| 候选 | 机械值 | 人类名 | 评价 |
|---|---|---|---|
| **A（推荐）** | `support` | **支撑** | 与现有 `support_label`（supported/asserted/none）同族；不与字段 `sources` 撞词；中性 |
| B | `sources` | 来源 | 与字段同名，语义层级混乱（“一条来源声明”不是“来源数组”） |
| C | `attestation` | 佐证/引证 | 精确但正式；中文仍带「证」字，违背本次词汇裁决的精神 |
| D | `reference` | 引用 | 与关系词混淆 |

**claim_type 选 `support` / 支撑。**

> 这不是“证据换个马甲”：字段回答“凭什么”，类型回答“这条声明是哪一类”。两者分开命名，避免 `sources: [...]` + `claim_type: sources` 的同词自指。

### 2.3 迁移矩阵（surface × 旧 → 新 × 消费者 × 风险）

| # | Surface | 旧 | 新 | 消费者/影响 | 风险 |
|---|---|---|---|---|---|
| 1 | `public/schema/anchor/anchor_header.schema.json` v1（冻结） | `evidence`（required） | **v1 不动**；新增 `anchor_header_v2.schema.json`：`sources`（required）、`claim_type` 枚举含 `support` | 提取器、校验器、模板、Homura | MAJOR；必须 s0601 |
| 2 | `public/schema/anchor/anchor_evidence.schema.json` | `anchor-evidence/v1` | 保留 v1；新增 `anchor_source.schema.json`（`anchor-source/v1`） | 文档/外部消费者 | 新增文件，不改旧文件 |
| 3 | `public/schema/anchor/anchor_adapter.interface.json` | `input_kind` 7 值 | **MINOR** 新增 `markdown_anchor_header_v2_block`；旧值保留 | 适配器/提取器 | 对 exhaustive 消费者提示 |
| 4 | `public/schema/anchor/anchor.schema.json`（deprecated） | 14 必填含 `evidence` | **不动**（archive 豁免继续用） | 旧 archive | 零风险，但 validator 必须双版本 |
| 5 | `extractors/header_declared.py` | `HEADER_SCHEMA="anchor-header/v1"` | 接受 v1/v2；v2 的 `sources` 归一为内部 `evidence` | producer/validator | 中 |
| 6 | `extractors/l1_structured.py` | `evidence`/`证据` 字段别名 | 增加 `sources`/`来源`；内部仍归一到 `evidence` | L1 适配器 | 低 |
| 7 | `validators/anchor_validate.py` | L-01 必填含 `evidence`；L-03 指针 `/evidence/j`；L-08 | 按 header 版本选 schema；v2 必填 `sources`、指针 `/sources/j`；消息改「来源」；**L-03/L-08 规则号保留** | 校验器/证据 | 高（2309 行，双版本） |
| 8 | `validators/README.md` | 14 项含 `evidence` | 双版本说明 | 文档 | 低 |
| 9 | `core/api.py` | `CLAIM_TYPES=(closure,evidence,…)` | 增加 `support`，保留 `evidence`（legacy） | fold/adapters/u0 | **P0**：不加入会静默降级为 `custom` |
| 10 | `core/fold.py` | `AUTHORITY_GATED={closure,evidence}`；critical 谓词 | 加 `support`；critical 原因保持 `authority:insufficient`；cluster key 随 claim_type 变 `::support` | 页面簇名/关键簇 | **P0**：漏加会导致支撑簇不再关键 |
| 11 | `core/state_vector.py` | `_missing_completeness` 查 `leaf.evidence` | **不改内部属性**；提取器把 `sources` 归一进 `leaf.evidence` | I/V/C | 零（保持语义） |
| 12 | `core/commitment.py` | canonical 投影键 `evidence` | **键不改**（内部 canonical 键保持 `evidence`），v2 `sources` 归一后进入同一键；但 `claim_type` 改 `support`、`generation` 改仍会改 canonical 值 | notary content_hash/basis_key | 中；改键会让所有 notary 身份二次漂移，故只接受 `claim_type/generation` 带来的变化 |
| 13 | `core/snapshot.py`（notary 快照 payload） | `LEAF_FIELDS` 含 `evidence` | **不改**（独立 notary schema，不是页面快照） | notary/外部快照 | 中；改则需 SCHEMA_TAG 迁移 |
| 14 | `views/*` | `VIEW_KINDS` 含 `evidence`；`views/evidence.py`；`evidences`；`evidence_missing`；`missing_evidence` | **V2b** 改 `sources`、`sources.py`、`sources_of`、`source_missing`、`missing_sources`；`at_time` 保留但页面不消费 | 页面快照 data.views | 中 |
| 15 | `ui/real_snapshot.py` | member key `evidence`；`counts.evidence_present`；`hsg-real-snapshot/v1`；`_EXPECTED_MEMBER_KEYS` | **V2b** 改 `sources`、`counts.sources_present`、`hsg-real-snapshot/v2`；同时兼容读 v1 文档 | 页面 | 高（schema 断言逐字比键序） |
| 16 | `ui/src/real_model.js` | `evidenceHref`/`member.evidence` | **V2a** 增加 `member.sources ?? member.evidence` 归一；移除 `evidenceHref` 的新窗用途；VIEW_KINDS 双读 | 页面 | 中 |
| 17 | `ui/src/constellation.js` / `constellation.html` | 「证据」文案、`data-evidence`、`ring-evidence`、`rel-edge.evidence` | **V2a** 全量改「来源」/`data-sources`/`ring-sources`/`rel-edge.source`；伪装关系图删除 | 页面 | 中 |
| 18 | 44 篇 `test_reports/f37/hsg/h14/documents/*.md` | `evidence` / `claim_type=evidence` | **V2b** 改 `sources` / `support`；`schema=anchor-header/v2`；`generation+1`、`supersedes=self`（gate） | producer/audit/oracle | **最高**（44 篇 + 基线重置） |
| 19 | `h14/b/classification.json` | `kind=evidence`/`claim_type=evidence`（14 条） | **V2b** 改 `support` | producer family/doc_kind | 高（producer 拒绝缺失/漂移） |
| 20 | `h14/g/oracle_frozen.json` | `claim_type` 计数、`root`、`clusters[].claim_type`、`views` 计数 | **V2b** 显式 `--pin-oracle` 重钉 | producer `--selfcheck` | **最高**（不可自动/静默） |
| 21 | `anchor_audit/full44/state44.json` | 逐篇 `claim_type`、`document_bytes_sha256`、`declared_body_hash` | **V2b** 由独立源重生成 | producer 交叉核对 | **硬阻塞**：仓内无生成器 |
| 22 | `modules/模块0_核适配层/u0_anchor_d2.py` | `CLAIM_TYPES` 含 `evidence` | **加 `support`**；否则 v2 文档会被降级 `custom`（`u0_anchor_d2.py:75,211-213`） | 桥/核适配 | **P0** |
| 23 | `modules/模块2.../Homura_prompt.md` | 必填 14 项含 `evidence`；示例头 v1 | **V2b** 改 `sources`/`support`，示例 `anchor-header/v2` | Homura 写入 | 高（写错会污染新文档） |
| 24 | `templates/anchor_doc_template.md` | 14 项含 `evidence` | **V2b** 同名改；`body_hash` 规则不变 | 新人写锚点 | 高 |
| 25 | `signal_api/templates.py` | `evidence_invalid`/`evidence_incomplete` 原因码与中文文案 | **保留原因码**；中文改「来源」 | 治理信号 | 低 |
| 26 | `ui/h14_snapshot.py` / `ui/live_snapshot.py` | 各自快照内含 `evidence` | **不改**（不在产品页链路；声明为 legacy） | 旧样张/历史工具 | 低；但须在 README 标明“不参与 V2 词汇” |
| 27 | `ui/react/src/snapshot.ts` / `types.ts` / fixtures | 旧 H-10 类型含 `evidence` | **V2a/B 按需兼容**；若构建报错则加别名，不强行改历史类型 | 旧 React 组件/测试 | 低-中 |
| 28 | `ui/dist/**` | 构建产物 | **V2a 必须重建**（Cherry alias 指向 `ui/dist/index.js`，`electron.vite.config.ts:159`） | Cherry 运行时 | 中（漏构建=改源码无效） |

#### 2.3.1 兼容读策略（最小自洽）

- **V2a（页面 + 外壳）**：只改人类语义与页面投影；快照仍可能是 v1。统一入口：
  ```
  sourcesOf(m) = Array.isArray(m.sources) ? m.sources
               : Array.isArray(m.evidence) ? m.evidence : []
  claimTypeLabel(t) = (t === 'support' || t === 'evidence') ? '支撑'
                    : t === 'closure' ? '闭合' : '其他'
  sourceViewOf(D) = D.views.sources ?? D.views.evidence
  ```
  页面**不显示**原始 `claim_type`/字段名；技术细节里可显示原始值（供调试），但默认折叠。
- **V2b（契约）**：提取器/validator/producer 双版本；v1 文档只读兼容（archive 与未迁移件）；v2 为唯一可写。UI 双读在迁移窗口保留，迁移完成后删除 v1 分支（另批，不在 V2b 闭合声明内）。
- **禁止**：用字符串全局替换把 `evidence_requirement`/`check_with_evidence`/`evidence_invalid` 改掉；用页面显示映射替代机械头迁移并把 V2b 写成“已完成”。

### 2.4 44 篇机械头迁移工艺（V2b）

**前置**：schema v2 已 s0601 落位；提取器/校验器/producer 已支持 v1+v2；44 篇改前快照（文件 + sha256 + body_hash + generation + claim_type）已落盘。

**逐篇步骤（机械、可复算）**：

1. 只改顶部 `anchor-header` 块，**不动正文任何字节**；`body_hash` 重算必须与旧值相等。
2. `schema` → `anchor-header/v2`。
3. `claims[0].sources = claims[0].evidence`（数组内容与顺序原样，`{kind,ref,hash}` 不变）；删除 `evidence`。
4. `claims[0].claim_type`: `evidence` → `support`；`closure` 不变；其余类型不变。
5. `generation += 1`；`supersedes = claims[0].id`；`asserted_at = 迁移时刻`（ISO-8601，统一个时间戳）；`status`/`authority`/`valid_until`/`provenance` 不变。
6. `valid_until.dependency` 不变（它引用的是来源文件 hash，不是字段名；44/44 需断言字符串不变）。
7. JSON 序列化统一 2 空格、UTF-8、LF；不排序键（保留原顺序可减少 diff；但 content_hash 反正会变）。
8. 写入后立即：校验器（v2）PASS；`body_hash` 44/44 相等；`state_counts` 与旧值逐项相等（32/11/1，V 32/12，I 43/1，C 44）；`sources` 总引用 184、去重 55；`claim_type` 30 closure + 14 support；`clusters[1].critical=true` 且 `critical_reasons` 仍为 `authority:insufficient`。

**若任何一条断言失败 → 整批回滚，不写半批。**

**Gate G-F（代次策略）**：上述第 5 步会改变每篇的 `generation` 与 `supersedes`，从而改变 Merkle 叶与 notary 身份。替代：
- **G-F1（推荐）**：`generation+1` + `supersedes=self` + `asserted_at=迁移时刻`。理由：声明块内容变了，按“新代次”记录，notary 不冲突。
- **G-F2**：不改 generation/supersedes，只改字段名/类型。理由：这是载体/词汇迁移，不是语义纠正；但 `(anchor_id,generation)` 同一代出现不同字节，和 notary 的 append-only 语义紧张。
- **G-F3**：不改机械头（V2b 不启动），只做 V2a。理由：机械头改动无人类可见收益，却重置基线。
> 三项必须人类选一；不得由执行者默认。

### 2.5 `body_hash / content_hash / notary / oracle / audit` 影响（关键）

| 对象 | 是否变 | 机制 | 结论 |
|---|---|---|---|
| `body_hash` | **不变** | 声明块整体从正文剔除后再哈希（`anchor_header.schema.json:275-278`；`templates/anchor_doc_template.md:90`） | 44/44 必须断言不变；这是迁移不碰正文的证明 |
| producer `content_hash` | **44/44 变** | `sha256(raw document bytes)`（`ui/real_snapshot.py:363,385`） | 机械头字节一变就变 |
| Merkle root | **变** | 叶载荷含 `content_hash + generation + scope + status`（`core/merkle.py:1-18,58-60`） | 必须重钉 oracle；无法“只改显示” |
| notary `core.commitment.content_hash` | **变或不变取决于选择** | canonical 投影当前键名是 `evidence`、值含 `claim_type`（`core/commitment.py:136-160`） | **推荐内部 canonical 键保持 `evidence`**，避免二次漂移；但 `claim_type` 改 `support`、`generation` 改仍会改变它 |
| `basis_key` | 同上 | 由 canonical 派生 | 仓内未发现持久化消费者；迁移前需再扫一遍 |
| `oracle_frozen.expected.root` / `claim_type` / `clusters` / `views` | **必变** | pin 是显式快照（`ui/real_snapshot.py:991-1142`） | 必须 `--pin-oracle` 显式重钉；**不得自动** |
| `state44.json` 逐篇 `document_bytes_sha256` / `claim_type` | **必变** | 独立审计行（`state44.json` rows） | 必须由独立源重生成；**仓内无生成器** |

> **这是 V2b 的核心代价，也是 D9/D10 的理由**：机械头改名不是“文案”，是一次 notary 基线重置。当前 `real_snapshot.py` 的 `--selfcheck` 要求 `oracle.status=="match"` 且 `audit_crosscheck.diff=[]`（`ui/real_snapshot.py:1845-1862`）；不重钉/不重审计就无法通过自检。

### 2.6 `s0601`、版本与回滚

- **V2b 必须走 s0601**：`anchor-header` v1 是 2026-11-12 经 s0601 + Geass + 人类批准落位的（`public/schema/anchor/CHANGELOG.md:26-38`）。新增 v2 / 改 required 字段 / 改 `claim_type` 枚举 = MAJOR，需 Geass 落位与人类批准。
- **V2a 不走 s0601**，除非把 host postMessage 协议提升为公共契约（见 Gate G-B）。
- **版本**：`anchor-header/v2` + `anchor-source/v1`；v1 保持冻结、archive 可读；adapter `input_kind` MINOR 新增 v2 值。
- **回滚（V2b）**：删除新增 schema 文件；恢复 44 篇文档、`classification.json`、`state44.json`、`oracle_frozen.json`、`real_snapshot.json`（由备份覆盖）；跑 producer + `--selfcheck`；断言旧 root/旧 state_counts 复原。**无 git 可用**（V1 计划:279 已实测 `git rev-parse HEAD` 失败），备份是唯一回滚源。
- **回滚（V2a）**：UI 三文件 + `serve.py` + 外壳源码/`dist` 的改前副本；恢复后重建 `@eureka/hsg-ui` dist；快照可保留（producer 幂等，`generated_at` 变但语义同）。

### 2.7 V2a / V2b 边界（明确不把“暂不改”写成闭合）

| 项 | V2a | V2b | 状态若未做 |
|---|---|---|---|
| 人类文案「证据」清零 | ✅ | — | 不闭合 |
| 机械头 `evidence`→`sources` | ❌ | ✅（s0601） | **未闭合，显式登记** |
| `claim_type=evidence`→`support` | 显示映射 ✅ | 机械值 ✅ | 机械值未闭合 |
| `views.evidence`→`views.sources` | 双读 ✅ | 机械值 ✅ | 未闭合（页面不消费） |
| 44 篇文档迁移 | ❌ | ✅ | 未闭合 |
| oracle 重钉 / audit 重生成 | ❌ | ✅（gate） | 未闭合 |
| 刷新 / IDE / 4 视图 / 统计 | ✅ | — | 不闭合 |

---

## 3. B · UI 信息架构（精确到 DOM/行为/布局）

### 3.1 页面骨架

```
.app  grid-template-rows: 48px auto minmax(0,1fr)
├─ header.topbar
│  ├─ .brand            全局进展锚点星轨图
│  ├─ .scope-chip       范围 f37/homura-s-gun · 本批
│  ├─ nav.views[role=tablist]  全局 44 / 状态锚点 36 / 工艺锚点 5 / 其他锚点 3
│  └─ .top-actions      锚点轨迹更新 | 统计 | 收起星轨 | ? | ×（仅嵌入式）
├─ section.overview
│  ├─ [未闭 11] [不可判 1] [已闭 32]   ← 可见按钮（状态筛选）
│  ├─ 关键 支撑组（授权不足）
│  └─ 轨迹追踪时点 11-16 14:57（38 小时前）
└─ main.stage  grid-template-columns: 268px minmax(0,1fr) 0 | detail-open: … 420px
   ├─ section.roster   现状 12 | 全部
   ├─ section.mapwrap  svg#map（轨道 + 节点 + 焦点来源辐条 + 标签）
   │                  div.trajectory（折叠态）
   │                  loading / error / filter-chip
   └─ aside.dossier   卷宗（详情打开时）
```

- **删除**：族栏（`.familybar`）、视图栏（`.viewbar`）、`真实快照` 徽标、`数据` details 的顶层入口、`原型未接线` 行、`总览（只读）` 文本、`新窗口` 链接、所有 `target="_blank"`。
- **保留**：米色纸感、衬线品牌、几何细线、无图例、无粒子/呼吸/扫光。

### 3.2 顶栏与 4 视图

- **[行为]** `.views` 是**唯一视图控制**，`role=tablist`；4 个 `button[role=tab][data-view]`：
  - `global` 全局 `<b>44</b>`（`members.length`）
  - `state` 状态锚点 `<b>36</b>`（`counts.families.state`）
  - `craft` 工艺锚点 `<b>5</b>`（`counts.families.craft`）
  - `other` 其他锚点 `<b>{total - state - craft}</b>`（当前 3；不硬编码 `structural`，未来新 family 自动落入）
- **[行为]** 切换：`app.dataset.view` 更新；`aria-selected` 唯一；不新开路由、不换舞台、不关帮助；若当前选中对象不在新视图内 → 关闭卷宗并清选中（不残留上下文）；清空“状态筛选”以外不清视图（视图与状态筛选正交，可组合）。
- **[行为]** 键盘：左右箭头 / Home / End 在 4 个 tab 间移动并选中；`Enter/Space` 不重复触发。
- **[计数口径]** 4 个按钮的数字来自快照，不来自 DOM 文本；重生成后自动变。**若 family 缺失**：`other = max(0, total - state - craft)`，并在 `title` 写“其他 = 总锚点 − 状态 − 工艺”。
- **[文案]** 不出现 `state/craft/structural`；技术细节里才显示原始 family 键。
- **[三视口]** `>1100px` 与品牌同行；`≤1100px` `.views` 换到第二行（仍 48px 内可换行），topbar 高度 `auto`；`≤760px` 四个 tab 等宽、只显示「全局/状态/工艺/其他」+ 数字，刷新/统计/收起/帮助压缩为文字或图标但均有 `aria-label`。无横向滚动。

### 3.3 左侧「现状 / 全部」

- `data-roster-mode="attention"` 文案 **`现状 N`**（N = 当前视图内 `state.S !== settled` 的数量；这是唯一出现该数的地方）；
- `data-roster-mode="all"` 文案 **`全部`**（**不带数字**：当前视图总数已在 4 视图按钮上，避免一事实两处）；
- 行：`[data-roster-claim]` + `.rid`（`subject.id`）+ `.rst`（`未闭/不可判/已闭`，3 字以内）；无行内 `<a>`。
- 排序保持 V1 风险启发式（unknown > authority none > 关键簇 > V 非 valid > 非 settled；`constellation.js:405-427`），注明“展示排序，不参与判定”。
- 状态筛选只作用于「全部」模式（与 V1 一致）；「现状」固定为该视图内非 settled，不受状态筛选影响，避免“筛选后现状为空”的歧义。
- 行 hover ↔ 画布节点外环；选中行 `.is-selected` + `aria-current`；点击打开卷宗；关闭焦点回触发元素。

### 3.4 星轨图（几何与状态语法）

- **轨道语义**（不是时间轴）：
  - 内环 `r=104`：已闭合（settled）
  - 中弧 `r=166`：未闭合（open）
  - 外环 `r=232`：当前不可判定（unknown/conflict）
  - 三段弧长度按当前视图内计数**比例**分配；段间留 2.2° 空隙（沿用 `buildGlyph` 的 `seg` 结构，`constellation.js:452-471`）。
  - 三段各有一个**轨道名**（不是图例）：`已闭合 / 未闭合 / 不可判定`，放在弧外侧的空白处；**不写计数**（计数只在总览条，一事实一处）。
- **节点状态语法（一通道一状态，形状恒常）**：
  - 所有 claim 同半径 `r=3.2`（不再用 2.4/3.4/3.2 编码状态；修正 B-11-03 与 N-11-05）。
  - 已闭合：实心墨色 `fill: var(--ink)`。
  - 未闭合：实心琥珀 `fill: var(--amber)`。
  - 不可判定：空心 + 虚线描边（`fill: transparent; stroke: var(--undet); stroke-dasharray: 2 2`），不用“缺角/裂纹”（避免第二套符号语言）。
  - 关键簇：**不在节点上叠图标、不画簇弧**（该簇成员横跨三条轨道，画“段”会伪造连续性）。关键簇是**组级事实**，由总览条「关键 支撑组（授权不足）」+ 左侧「现状」注释 + 卷宗「关键缺口」承载；节点只带 `data-critical="true"` 供 hover/`title` 使用。这样不引入第二套符号语言，也不重复计数。
  - 尺寸不随状态/视图缩放变；`hit` 半径仍固定 10（屏幕 ≈22.7px），保留 V1 的点击命中修复。
- **进度**：由三段弧的比例 + 节点分布承担；**不再在中心放长文本/进度环**（V1 的中心文本压环是审计 S5 的问题，02:145）。中心保持空白或一个极小的 `本批` 水印（推断：可省略）。
- **标签**：沿用 V1 风险预算（6/4/0）、近场四槽、140px 引线、标签-命中圈碰撞拒绝（`constellation.js:590-793`）；文字只显示 `subject.id`（“谁”），不显示状态。
- **过滤**：非当前视图的 claim 加 `.filtered-out` 并重新按可见集合排布三段弧/节点；不保留空轨道名（避免“看不见的 0”）；若当前视图为空（理论上不会）显示可见空态“该视图暂无锚点”，不画假星座。
- **无隐形热区**：空白点击不改变任何状态；无整画布折叠、无不可见状态带、无 grab/拖拽（V1 已修，V2 保持）。

### 3.5 折叠态：轨迹条（信息区分）

- `app[data-fold-state="collapsed"]` 时，`.mapwrap` 只显示 `#trajectory`（高度 100%，最小 160px），隐藏 `#expandedLayer`/标签/辐条；roster 保留；卷宗关闭。
- `#trajectory` DOM：
  ```
  .trajectory[data-traj-total=44][data-traj-open=11][data-traj-undet=1][data-traj-closed=32]
    .traj-track
      .traj-seg[data-seg=closed]  (宽 32/44)
      .traj-seg[data-seg=open]    (宽 11/44)
      .traj-seg[data-seg=undet]   (宽 1/44，最小可见宽 4px)
    .traj-tick[data-claim] × 12   (按风险排序，不是时间；`title` = id/状态)
    .traj-critical                (关键簇括号 + 文案「关键缺口」)
    .traj-meta                    (轨迹追踪时点 … · 本批 44 · 按风险排列)
  ```
- **明确写「按风险排列，不是时间」**，防止把轨迹条读成时间轴。
- 点击段 = 状态筛选；点击 tick = 展开 + 选中；hover tick 出 3 字段工具提示（名称/状态/关键簇）。
- 折叠按钮文案 `收起星轨` / `展开星轨`（只经此按钮，Esc 不折叠）。
- **信息区分**：展开 = 全轨道 + 来源辐条 + 标签 + 卷宗；折叠 = 比例段 + 12 个风险刻度 + 时点 + 关键缺口，不再只显示一个大号 `44 members`（当前 `count86`，`constellation.html:323`）。

### 3.6 卷宗（全中文、人话、无证据）

```
卷宗                                      ×
<subject.id>（可换行）
[未闭合]   ← 状态 pill（未闭/不可判/已闭）
判断：状态向量 S=open：未闭合，不能当作已完成。
为什么：V=可疑：声明的可信度尚未被独立验证。
身份：所属任务 <subject.id> · 代次 3 · 声明状态 待定（仅记录）
分类：状态锚点 · 支撑声明
状态：完整性 完好 · 验证 可疑 · 完备性 完整 · 闭合 未闭合
所属：支撑组 · 关键缺口（授权不足）
来源：4 条
  文件 · .trae/specs/.../spec.md        [复制路径]
  报告 · test_reports/.../inventory.json [复制路径]
  ...
文档：打开锚点文档（主按钮）  [复制路径]
技术细节 ▸（默认折叠；原始键值在展开时才写入 DOM）
  锚点 id / anchor_id / 文档路径 / carrier / position_ok / 声明方式 / 原始 S/V/I/C / 原始 claim_type / 原始 family
```

- **行为**：`打开锚点文档` = `postMessage` 请求宿主跳 IDE，成功后**收起整个 overlay**；失败（IDE 未接入）→ 页面内提示“IDE 面板未接入，路径已复制”，**不关闭**、不新窗、不 OS 打开。
- **来源行**：只展示 `ref` + 类型中文（文件/报告/事件/测试/决策/其他）+ 复制；**不做新窗链接**。`来源 N 条` 的 N = `sourcesOf(member).length`。
- **删除**：`打开证据文件`、`关系 evidenced_by …`、`证据 N 条（引用存在 ≠ 已验证）`、固定三点伪关系图、`source header`/`cluster`/`part_of` 等英文。
- **保留**：复制 id、复制路径、文档路径、卷宗 × / 返回、Esc 阶梯、焦点回触发元素。
- **“存在 ≠ 已验证”的人话**：`来源 4 条（引用存在，不等于逐份核验）`；不要用“证据”两字。
- **全中文例外**：`subject.id`（身份）、路径、原始键值（技术细节）保留原样；这是数据不是文案。

### 3.7 统计面板（右上「统计」）

- 触发：`button#statsBtn[aria-expanded]`；面板 `role=dialog`（非模态，无 backdrop 隐形热区），宽 `min(420px, 92vw)`，最大高 70vh，可滚；关闭 = × / Esc / 再点「统计」。
- 分区（每项带 `data-stat`，值由快照现算）：
  1. **规模**：文档 44 · 簇 2（总锚点 44 只在 `全局` tab，不重复）
  2. **验证**：完整性 完好 43 / 未知 1 · 验证有效 32 / 44 · 验证可疑 12
  3. **授权**：人类 35 · GN-004 8 · 未授权 1
  4. **声明**：闭合声明 30 · 支撑声明 14 · 文档类别 闭合 30 / 支撑 13 / 延后 1（family 36/5/3 已在 4 视图按钮，不重复）
  5. **来源**：引用 184 条 · 去重来源 55 个 · 有来源 44/44（注明“有引用 ≠ 已逐份核验；独立验证 32/44”）
  6. **校验**：交叉校验 一致 · 独立审计 44 行 一致（关键簇只在总览条，不重复）
  7. **技术细节**：`轨迹根`（完整 sha256，复制）· `文档根`（复制）· `生成器` · `快照结构` · `scope` · `generated_at`（原始 UTC，复制）
- **一事实一处**：`全局` tab 已有总锚点；总览条有三态/关键簇/时点；4 视图按钮有 family 计数；统计面板**不再重复**这些数字。`来源` 区是唯一出现“184/55”的地方；`文档类别 30/13/1` 只在统计面板；原始 hash/document_root 只在技术细节出现，不再占首屏。

### 3.8 帮助 / 加载 / 错误

- 帮助标题改「说明与边界」，≤8 段，全中文，不出现“证据”：
  1. 这是什么：本批 44 个锚点的全局进展星轨图；轨道是状态分组，不是时间轴。
  2. 三态只按状态向量的 S 分量；unknown/open 不伪装成已闭合。
  3. 关键缺口 = 支撑组授权不足；不是“整个系统坏了”。
  4. 点节点/清单 = 打开卷宗；Esc 阶梯 = 帮助 → 卷宗 → 筛选 → 退出。
  5. 折叠只经顶栏按钮；空白点击不改变状态。
  6. 刷新 = 重新扫描当前批文档并重算；不接受时点就重试。
  7. 打开文档 = 让 IDE 定位；IDE 未接入时只复制路径。
  8. 边界：本页不改锚点声明、不写锚点状态、不跑 live；刷新只重算派生快照，只覆盖当前批。
- 加载：`#loading` 文本「正在读取锚点轨迹…」，`aria-busy=true`；失败：红条 + 错误卡（保留 producer 命令），不白屏；空成员：可见空态「本批尚无锚点」，不画假星座。
- 帮助焦点陷阱保留（V1 已修）。

### 3.9 交互与可访问性（V2 增量）

- 所有可点元素有 `role`/`aria-label`/hover 产物；无“看不见但会改状态”的热区（V1 的红线）。
- `aria-pressed` 只用于真正的 toggle（状态筛选/视图 tab 用 `aria-selected`）；节点用 `aria-current`。
- 节点 roving tabindex 保持 V1（`#map [tabindex=0]` 恰 1）；4 视图 tab 可键盘操作；统计面板打开时焦点进入面板、Esc 关闭并回「统计」。
- 三视口无横向滚动；760 下卷宗为全屏 fixed（V1 已如此），关闭后焦点回行。

### 3.10 入口（Cherry 顶栏 trigger）

- **HsgButton（模块13 库，可写）**：
  - 文案 `星轨`；orbit 图标（椭圆 + 点），不再用宝石图标。
  - 状态：`data-hsg-state="ready|unreachable|stale"`；`data-hsg-attention="12"`；小圆点颜色：有未闭=琥珀、仅 unknown=灰、全闭=墨、不可达=灰空心；**不呼吸/不闪**（N-11-01：静态文档不伪装活性）。
  - hover tooltip（3 行，来自 `/api/summary`）：
    ```
    全局进展锚点星轨图
    未闭 11 · 不可判 1 · 已闭 32 · 本批 44
    轨迹追踪时点 11-16 14:57（38 小时前）
    点击展开
    ```
  - 不可达：`星轨 · 未连接`；点击**不打开空白 iframe**，tooltip/`aria-live` 显示「星轨页未启动：请运行 serve.py」。
  - aria-label：`打开全局进展锚点星轨图`（不再是“宝石星座”）。
- **HsgEntry（模块13 库，可写）**：
  - 删除 40px 深色条、`新窗口` 链接、标题文字；overlay 只剩 iframe（fixed inset 0，米色底 `#F3ECDF`，避免加载时深色闪屏）。
  - 保留 `data-hsg-overlay`、`data-hsg-frame`、`data-hsg-trigger` 以供测试；新增 `data-hsg-state`。
  - 握手：iframe `hsg:ready` 6s 超时；超时显示**角落关闭 chip**（24px，不是 40px 条）「星轨页未响应 · 关闭 / 重试」，防止无出口。
  - Esc 父窗口监听保留；iframe 内 Esc 由页面 `postMessage` 关闭。
  - 根 `aria-label` = `全局进展锚点星轨图`。

---

## 4. C · 刷新实现（真实 producer）

### 4.1 端点（`ui/serve.py`）

| 方法/路径 | 行为 | 返回 |
|---|---|---|
| `GET /api/summary` | 读 `ui/data/real_snapshot.json`，投影触发条所需的计数/时点 | `200 {schema:"hsg-summary/v1", scope, generated_at, claims, settled, open, unknown, conflict, critical_clusters:[{key,reasons}], oracle:{status}}`；文件缺失/坏 → `503 {status:"unavailable", error}` |
| `POST /api/refresh` | 单飞启动 `python ui/real_snapshot.py --quiet`（固定路径、无参数注入） | `202 {job_id,state:"running",started_at}`；已有任务 → `409 {state:"running",job_id}` |
| `GET /api/refresh` | 返回当前/最近任务状态 | `200 {job_id,state,started_at,finished_at,generated_at?,error_code?,exit_code?,stdout_tail?}`；无任务 → `204` |

- **CORS**：仅 `GET /api/summary` 返回 `Access-Control-Allow-Origin: *`（供 Cherry renderer 读取，不带凭据）；`POST` 不返回 CORS；`OPTIONS` 只对 summary 返回允许的方法。
- **Origin 检查（POST）**：`Origin` 缺省（curl/本地）或 host 为 `127.0.0.1/localhost` 且 port 为 8779；其他 → `403`。防任意网页触发本地写。
- **单飞/锁**：模块级 `threading.Lock` + `_job`；启动前检查 `proc.poll()`；job 只保留 1 个 running + 最近 5 个终态（有界，不泄漏）。
- **执行**：`subprocess.Popen([sys.executable, str(PRODUCER), "--quiet"], cwd=REPO_ROOT, stdout=临时文件, stderr=临时文件, creationflags=0x08000000)`（**无可见窗**，AGENTS §4.15）；`PIPE` 禁用。
- **时间墙**：job 线程 `proc.wait(timeout=120)`；超时 `proc.kill()` → `state="timeout"`；整案 ≤125s；不阻塞 HTTP handler（202 立即返回）。
- **成功判定**：`exit_code==0` **且** 重新读取 `real_snapshot.json`：JSON 可解析、`schema` 属于允许集合、`generated_at` 可解析；否则 `failed`。**不在 exit 0 时直接报成功**。
- **拒绝**：exit 2 → 解析 stdout 的 `{"error":{"code":...}}` → `state="refused", error_code`；exit 3 → `state="failed", error_code="SELFCHECK_FAILED"`（普通运行不会 3，但如实映射）。
- **不自动 pin**：refresh 永不执行 `--pin-oracle`；若 root/claim_type 变化导致 `oracle.status="drift"`，如实返回，UI 显示“已更新 · 校验不一致”，不伪装绿灯。
- **清理**：`finally` 关闭临时文件、释放锁；`atexit` 终止仍在跑的 proc；不按进程名杀（只按自己记录的 PID）。

### 4.2 UI 状态机

```
idle ──点击──> running ──(200+快照验证)──> ok
                    ├─(refused)──> refused
                    ├─(failed)───> failed
                    └─(timeout)──> timeout
ok ──8s──> idle（文案回到「锚点轨迹更新」，title 保留上次时点）
refused/failed/timeout ──点击──> running（可重试）
```

- 文案：
  - idle：`锚点轨迹更新`
  - running：`轨迹追踪中…`（按钮 disabled；`aria-busy=true`）
  - ok：`已更新 · 11-16 14:57`（本地时间，来自**新快照** `generated_at`）
  - refused：`更新被拒绝 · <CODE>`
  - failed：`更新失败 · <短因>`
  - timeout：`更新超时 · 未确认`
  - 端点不存在（非 serve.py 打开）：`更新不可用 · 需本地服务`
- 轮询：每 800ms `GET /api/refresh`，单次 4s 超时；**stall 10s 无状态变化** → 显示“仍在追踪…”但继续到硬上限 130s；超过 → `timeout`（不是成功）。
- 成功后：`fetch('./data/real_snapshot.json',{cache:'no-store'})` → `assertRealSnapshot` → 全量重渲染；保留当前视图/筛选/选中（若选中 id 仍存在且在当前视图，保留；否则关闭卷宗并 `announce`）。
- 失败/拒绝：**不**重拉旧快照冒充新；显示错误 + 可重试；旧画面保留但标记“上次成功时点”。
- 触发条：页面刷新成功后 `postMessage({type:'hsg:refreshed', counts, generated_at})`，父窗口更新 trigger 状态；页面打开时 `hsg:ready` 也带一次 summary。

### 4.3 不做什么

- 不做 `reload cache` 伪装刷新；不做前端重算 fold/root/state；不做后台定时刷新；不做“自动重试直到成功”。

---

## 5. D · 打开锚点文档 → IDE

### 5.1 协议（v1，最小）

**iframe → parent**
```json
{"v":1,"type":"hsg:ready","summary":{"claims":44,"open":11,"unknown":1,"closed":32,"generated_at":"..."}}
{"v":1,"type":"hsg:close"}
{"v":1,"type":"hsg:open-document","path":"test_reports/f37/hsg/h14/documents/f35-ux-soundscape.md","anchor_id":"h14.task.f35-ux-soundscape"}
{"v":1,"type":"hsg:refreshed","generated_at":"...","counts":{...}}
```
**parent → iframe**
```json
{"v":1,"type":"hsg:host","capabilities":{"openDocument":true,"close":true}}
{"v":1,"type":"hsg:open-document-result","ok":false,"reason":"ide_unavailable","copied":true}
```
- **来源校验**：父窗口只接受 `event.source === iframe.contentWindow` 且 `event.origin === 'http://127.0.0.1:8779'`（端口可配；生产打包同源时按实际 origin）；子窗口只接受 `event.source === window.parent`。
- **路径校验**：`path` 必须是仓库相对路径；拒绝绝对路径、`..`、反斜杠、URL scheme、长度 >1000；归一为 `/`。
- **能力握手**：父窗口在 iframe `load` 后发 `hsg:host`；页面 600ms 内未收到 → `capabilities.openDocument=false`，文档按钮变为「复制路径（IDE 未接入）」；不尝试 `window.open`/`location.href`。

### 5.2 宿主动作（Cherry）

```ts
// cherry host（需写权）
const handleOpenDocument = (path: string) => {
  if (!idePanelStore.isHostActive()) {
    return { ok: false, reason: 'ide_unavailable' }   // 页面提示并复制
  }
  idePanelStore.requestJump({ path, source: 'anchor_doc' })
  setOpen(false)                                      // 收起整个 overlay
  internalRef.current?.focus()                        // 焦点还原 trigger
  return { ok: true }
}
```
- `requestJump` 已存在且已接受 `source:'anchor_doc'`（`idePanelStore.ts:52-57,864-882`）；`isHostActive`（`:910`）用于判断 Dock 是否在场。**不需要新 API**。
- 若 IDE 面板未激活：不调用 `window.api.file.openPath`（OS 打开），不新窗；父窗口回 `ok:false`，页面保持打开并复制路径。
- 顺序：先 `requestJump`，回 `result`，再卸载 overlay；保证页面能收到失败回执。若 `requestJump` 本身抛错 → `ok:false, reason:'jump_failed'`，不卸载。

### 5.3 边界与 gate

- **Gate G-A（硬）**：Cherry f37 host 当前是**只读避让**（`cherry-write-surface.md:26`）。要让 `HsgEntry`（库）拿到宿主回调，必须改 Cherry `pages/agents/components/HsgEntry.tsx`（约 10 行）并补测试；**需要新的写权授权或由 f37 host owner 代改**。不改 host 就没有“收起 UI + IDE 定位”的真实链路；只剩“复制路径”降级。
- **Gate G-B（契约落位）**：该 postMessage 载荷是 eureka 独有的跨进程载荷。按 AGENTS §4.12，权威 schema 应落 `public/schema/`。建议 V2a 前走 **s0601 MINOR** 新增 `public/schema/ide_panel/hsg_host_protocol.schema.json`；若人类选择“模块内协议 + 例外登记”，必须在 note 明确，不得沉默。
- **不新窗 / 不 OS 打开**：页面移除所有 `target="_blank"`；`HsgEntry` 移除 `新窗口` 链接；fallback 只有复制。
- **live 验证边界**：Playwright standalone 只能验证 `postMessage` 发出/握手/降级；真实 IDE 跳转需 Cherry/Electron，V2a 先以单元测试 + 契约测试判，live 标 `UNDECIDABLE`（与 V1 同一诚实口径）。

---

## 6. E · 关系语义（只画真实存在的边）

### 6.1 当前边统计（事实）

| 视图 | edge kinds | 能否进星轨图 | 理由 |
|---|---|---|---|
| `constellation` | `part_of` 44 | **不画线** | 这是 anchor→cluster 的**容器归属**，不是对象间关系；画 44 条线会伪造层级图。用三段轨道表达状态分组，用卷宗「所属」表达簇归属。 |
| `task` | `part_of` 44 + `refines` 2 | **不画** | `refines` 是 **cluster→scope**，不是 anchor↔anchor；画出来只是“本批包含两个簇”。 |
| `evidence` | `evidences` 184 + `part_of` 44 | **仅焦点态画子集** | 选中节点时，画它自己的 4–5 条来源辐条；全局画 184 条=毛线球。 |
| `time` | `at_time` 43 | **明令不画** | 用户裁决：不设时间视图、不新增时间契约；画了就是时间视图的暗度陈仓。 |
| `responsibility` | `owned_by` 51 | **仅焦点态画 1 条** | 51 条线会毛线球；`owner_of` 实际是 `authority.kind:actor`（`views/common.py:248-258`），是“授权者”不是“责任归属”。焦点态画选中节点的 1 条 `owned_by`，标签「授权」。 |

- **[事实]** 数据中**没有 anchor↔anchor 的 `refines`**，也没有投影 `supersedes` 边；因此“两个锚点之间连线”在当前契约下**不存在真实边源**。不得用 `at_time` 或 `part_of` 冒充。

### 6.2 星轨图上的关系编码

- **包含**：三段轨道（状态分组）+ 卷宗「所属：支撑组/闭合组」表达；节点不画到簇的线。
- **来源（焦点）**：选中节点后，从节点向它的真实 `sources` 画 4–5 条**实线细辐条**，末端小方块（来源节点），方块旁标 `来源`；`title` = `来源 · <ref>`；`dashed` 仅在 `edge.dashed=true`（过期/缺失）时使用。
- **授权者（焦点）**：选中节点后，按真实 `owned_by` 边（每节点恰 1 条）画 **1 条**细线到「授权者」节点，标签 `授权`；文本 = 人类 / GN-004 / 人类 + GN-004 / 未授权（由 `authority.kind+actor` 映射）。全局不画（51 条会毛线球）。
- **簇 → scope**：不画；卷宗「所属」文本 + 顶栏 scope chip 已表达。
- **无来源**：焦点态显示「无来源记录」文本；不画假来源节点（当前数据 44/44 有来源，但代码必须支持空）。
- **无图例**：辐条端点写「来源」，轨道写状态名；线型只有实线（真实）/虚线（`dashed=true`），不需要图例解释。
- **与 4 视图互动**：视图切换后，若选中节点被过滤，关闭卷宗/清辐条；若仍在视图内，辐条保留。状态筛选不影响辐条（辐条属于选中对象，不是筛选结果）。
- **不伪造**：不画 `part_of` 线、不画 `at_time`、不画 `owned_by`、不画不存在的 `refines`；`views.*` 的 `color/impact/brightness/pulse` 当前页面不消费，也不假装消费（02:137,164）。

> **这是对“关系连线要表达语义”的诚实回答**：能表达的用（来源辐条 + 轨道包含 + 授权文本），不能表达的明确不画。若人类要“锚点之间有关系线”，那需要 V2b/V3 在 producer 投影真实的 `supersedes`/`refines` 边（当前 `supersedes` 均为 self，画出来是 44 个自环，仍无信息）。这是 Gate G-C 的一部分。

---

## 7. F · 统计口径（来源字段与去重）

| 统计 | 值（当前快照） | 来源字段 | 备注 |
|---|---|---|---|
| 本批锚点 | 44 | `members.length` / `counts.claims` | 只在 `全局` 视图 tab；总览/统计不重复 |
| 文档 | 44 | `counts.documents` | 统计面板 |
| 簇 | 2 | `clusters.length` | 统计面板 |
| 完整性 | 43 完好 / 1 未知 | `state_counts.I` | 统计面板 |
| 验证 | 32 有效 / 12 可疑 | `state_counts.V` | 统计面板；总览不重复 |
| 授权 | 人类 35 / GN-004 8 / 未授权 1 | `counts.authority` | 统计面板 |
| 分类 | 状态 36 / 工艺 5 / 其他 3 | `counts.families` | 只在 4 视图按钮；统计面板不重复 |
| 声明类型 | 闭合 30 / 支撑 14 | `counts.claim_type` | 统计面板；V2a 映射 `evidence→支撑`；V2b 键 `support` |
| 文档类别 | 闭合 30 / 支撑 13 / 延后 1 | `counts` 或 `members[].doc_kind` | 统计面板；不在别处出现 |
| 来源引用 | 184 | `views.sources.edges(kind=sources_of)` 或 `views.evidence.edges(kind=evidences)` | 统计面板 |
| 去重来源 | 55 | `views.<sources>.nodes(kind=source)` 唯一 ref；缺失时从 members 现算 | 统计面板 |
| 有来源 | 44/44 | `counts.sources_present`（V2b）/ `counts.evidence_present`（V2a） | 必须附「有引用 ≠ 已逐份核验；独立验证 32/44」 |
| 校验 | 一致 / 44 行 | `oracle.status` / `audit_crosscheck.status/rows` | 统计面板 |
| 关键簇 | 1（授权不足） | `clusters[].critical/critical_reasons` | 只在总览条；统计面板不重复 |
| 时点 | 11-16 14:57 | `generated_at` | 总览条一处；技术细节原始值 |
| 轨迹根 | `sha256:874e…` | `root` | 技术细节，复制 |
| 文档根 | `test_reports/f37/hsg/h14/documents` | `document_root` | 技术细节，复制 |

**一事实一处规则**：
- 总数/三态/关键簇/时点：只在总览条（+ 技术细节的原始 `generated_at` 不算第二出口）。
- 授权/分类/声明类型/来源/校验：只在统计面板。
- 单点状态：只在节点本体 + 卷宗。
- 关系：只在星轨焦点 + 卷宗。
- 原始 hash/文档根：只在统计面板技术细节。

---

## 8. G · 验收、红先证、回滚

### 8.1 V2a 验收判据（全部满足才算 V2a 通过）

| # | 判据 | 机判方式 | 视口 |
|---|---|---|---|
| A1 | 页面加载成功、无 console/pageerror | 收集计数=0；`data-load-state=ready` | 三视口 |
| A2 | 标题/品牌/aria 为「全局进展锚点星轨图」 | `<title>`、`.brand`、overlay aria 文本逐字 | 三视口 |
| A3 | **人类界面无「证据」** | `document.body.innerText` 不含 `证据`；`[data-*]`/可见文本不含 `evidence`（技术细节默认折叠，且原始键值**展开时才写入 DOM**，闭合态 DOM 中不存在该词） | 三视口 |
| A4 | 4 视图精确 | `[role=tab]` 数量=4；文本/计数 = 快照现算；无时间/任务/来源/责任 tab；无族栏英文 | 三视口 |
| A5 | 左侧现状/全部 | 模式按钮文本 `现状 N` / `全部`（全部不带数字）；N 与当前视图现状数现算一致；行数 = 当前模式的可见成员数 | 三视口 |
| A6 | 星轨过滤 | 每个视图的可见 claim 集合 = family 集合；轨道段按可见计数；切换不新开路由、不残留选中 | 1440/1024 |
| A7 | 状态语法 | 44 个 claim 同半径；settled 实心墨、open 实心琥珀、unknown 空心虚线；无状态图标/图例 | 1440 |
| A8 | 折叠信息区分 | collapsed 存在 `#trajectory`，expanded 不存在；collapsed 有 3 段 + 现状 N 个 tick（全局默认 12，其他视图按现算）+ 时点/关键缺口；expanded 有可见 claim 集合 | 1440/1024/760 |
| A9 | 刷新真实 | 点击后 `data-refresh-state=running`；`POST /api/refresh` 被调用；`real_snapshot.json` mtime/`generated_at` 变化；完成后 `ok` 文案含新时点 | 1440 |
| A10 | 刷新不伪造 | 端点 404/拒绝/超时三模拟：分别出现 `unavailable/refused/timeout`，**不出现 ok**；旧画面标记上次时点 | 1440（诊断 mock 不作闭合证据） |
| A11 | 统计 | 面板数值全部 = 快照现算；总览与面板无重复计数（脚本比对标签集合） | 1440/1024 |
| A12 | 卷宗全中文 | 可见文本无 `证据/evidenced_by/part_of/cluster/as-of/source header`；有「来源 N 条」；N = `sourcesOf(member).length`；复制 id/路径有「已复制」 | 1440 |
| A13 | 无新窗 | 页面内 `a[target=_blank]`=0；`window.open` 不被调用；文档按钮不是 `<a>` | 三视口 |
| A14 | IDE 跳转协议 | standalone：600ms 后按钮为「复制路径（IDE 未接入）」，点击复制且不关页；embedded mock：`postMessage` 类型/路径正确，宿主 `ok` 后 overlay 卸载 | 1440（单元） |
| A15 | 关系不伪造 | 全局无对象间线；焦点来源辐条数 = `sourcesOf(selected).length`，授权者辐条恰 1；无 `at_time/part_of/refines` 线（`owned_by` 仅焦点 1 条）；无来源时显示空文本 | 1440 |
| A16 | trigger 状态 | `data-hsg-state` ∈ ready/unreachable；hover 含未闭/不可判/已闭/时点；不可达点击不打开 overlay，出 toast | Cherry 单元 / 1440 mock |
| A17 | 无隐形热区 | `#map .status-hit`=0、`[data-fold-toggle]` 在 map 内=0、空白点击不改 fold/filter/selection；grab=0 | 1440 |
| A18 | V1 回归 | 标签不重叠/≤预算/≤140px；`#map [tabindex=0]`=1；帮助 Tab 不逃逸；三视口无横向滚动 | 三视口 |
| A19 | 深色条删除 | `[data-hsg-bar]`=0；`[data-hsg-external]`=0；overlay 无 40px 条 | Cherry 单元 |
| A20 | scope 诚实 | chip 含 `f37/homura-s-gun` 与「本批」；`全局` tab 含 `44`（总数只此一处）；统计面板写「本批/不代表全仓」；无“全仓/全部锚点”措辞 | 三视口 |

### 8.2 V2b 验收判据（契约迁移，另批）

| # | 判据 | 机判 |
|---|---|---|
| B1 | schema v2 合法/非法双通过双拒绝 | s0601 契约测试 + F40 |
| B2 | 44 篇 v2 文档：`sources` 总数 184、`claim_type` 30/14 | 解析统计 |
| B3 | `body_hash` 44/44 不变 | 逐篇重算 |
| B4 | `state_counts` 与迁移前逐项相等 | producer 输出比对 |
| B5 | 关键簇仍 `critical=true` / `authority:insufficient` | 快照 |
| B6 | validator v1（archive）仍可读；v2 新件必过 | 双版本 fixture |
| B7 | `u0_anchor_d2` 对 `support` 不降级 `custom` | 单测/探针 |
| B8 | `state44.json` 由独立源重生成，逐篇 bytes hash/claim_type 匹配 | producer `audit_diff`=[] |
| B9 | oracle 显式重钉，`--selfcheck` PASS | `oracle_frozen.json` + selfcheck |
| B10 | UI 双读 v1/v2 快照均 PASS | probe |

### 8.3 红先证（两跑制，V2a）

| 用例 | RED（故意错期望，必须 `AssertionError`） | GREEN |
|---|---|---|
| R1 无证据 | 断言可见文本 `含 '证据'` | 断言 `不含` |
| R2 4 视图 | 断言 tab 数 = 5（旧） | = 4 |
| R3 刷新真 | 在未调用 `/api/refresh` 时断言 `state=ok` | 调用后且快照变更才 `ok` |
| R4 无新窗 | 断言 `a[target=_blank]` > 0 | = 0 |
| R5 关系不伪造 | 断言焦点辐条数 > `sourcesOf(selected).length` | 相等 |
| R6 折叠区分 | 断言 collapsed 的 `#map [data-claim]` 数 = 44 | = 0（或仅轨迹） |
| R7 现有时点 | 断言 `data-ov-asof` 含 `as-of` | 含 `轨迹追踪时点` |
| R8 统计不重复 | 断言总览与统计面板都出现 `未闭 11` | 只出现一次 |

- 记录到 `test_reports/f37/hsg/constellation_v2/evidence/redfirst.json`；器械自检（`#map` 命中、`body.innerText>200`、`timeOrigin`）失败 → `UNDECIDABLE`，不报产品红/绿。
- V2b 红先证：断言旧字段仍存在（RED）→ 新字段存在（GREEN）；断言 `body_hash` 变化（RED）→ 不变（GREEN）；断言 `state_counts` 变化（RED）→ 不变（GREEN）。

### 8.4 执行入口与时间墙（F40）

```
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f37/hsg/constellation_v2/probe_v2.py \
  --case-timeout-s 120 --whole-timeout-s 300 \
  --evidence-dir test_reports/f37/hsg/constellation_v2/evidence
```
- 探针：Playwright headless；`page.set_default_timeout(10000)`；单步 ≤30s；整案 watchdog ≤110s；stall 30s；`finally` 关浏览器；不启 dev/核/桥；不写 localStorage；刷新测试前记录快照 hash，结束后记录新 hash。
- 刷新测试会真实写 `ui/data/real_snapshot.json`；这是被测功能的副作用，不是探针伪造。探针必须在 `preflight.json` 记录改前 mtime/hash，并在 `result.json` 记录改后值。
- 三视口 + 4 视图 + 折叠/展开 + 帮助/卷宗/统计 + 刷新（成功/拒绝/超时模拟）全部在一个探针内分步；超时返回 `命中/确认空/不可判定`，不得用空数组冒充“没有”。

### 8.5 回滚

- **V2a**：改前备份 `ui/constellation.html`、`ui/src/constellation.js`、`ui/src/real_model.js`、`ui/serve.py`、`ui/README.md`、`ui/react/src/components/{HsgEntry,HsgButton}.tsx`、`ui/dist/**`（或重建）、Cherry 改动文件（若获批）到 `test_reports/f37/hsg/constellation_v2/rollback/<date>/`；恢复 + 重建 `pnpm build`；8779 刷新后 `data-load-state=ready`；`real_snapshot.json` 可保留（producer 幂等）。
- **V2b**：见 §2.6；额外备份 44 篇文档、`classification.json`、`state44.json`、`oracle_frozen.json`、`real_snapshot.json`；回滚后 producer + selfcheck 必须回到旧 root/旧 state_counts。
- **禁止**：用“删除文件再重建”代替回滚；用 git checkout 作承诺（仓内无提交，V1 计划:279）。

---

## 9. Gate packages（必须人类裁决的岔路）

### G-A · Cherry host 写权（阻塞 D6）

- **证据**：`cherry-write-surface.md:26` 将 f37 host 三文件标为只读避让；`idePanelStore.requestJump/openFile` 可用，但只能在 Cherry renderer 内调用；模块13 库不能直接 import `@ide-panel`（模块边界）。
- **选项**：
  1. **A1（推荐）**：授权 f37 host owner 在 `pages/agents/components/HsgEntry.tsx` 增加 `onOpenDocument` 回调 + `postMessage` 监听 + 关闭 overlay（约 10–20 行）+ 测试；最小、边界清晰。
  2. A2：由集成叶（A 组 token）代改同一文件；需 token 与协调。
  3. A3：不做 IDE 跳转，只复制路径（不满足用户意图，降级）。
- **影响**：A1/A2 才能实现“收起整个 UI + IDE 定位”；A3 明确记为未闭合。
- **不越权**：V2 设计叶不写 Cherry；本 gate 未决前，D6 实现标 `BLOCKED(write_surface)`。

### G-B · host 协议落位（阻塞 D6 的合规路径）

- **证据**：AGENTS §4.12 要求 eureka 独有跨进程载荷 schema 落 `public/schema/`；现有 Cherry `useBridge` 是历史内部协议，不构成豁免。
- **选项**：
  1. **B1（推荐）**：s0601 MINOR 新增 `public/schema/ide_panel/hsg_host_protocol.schema.json`（`hsg-host-protocol/v1`），V2a 与实现同批。
  2. B2：模块内 `ui/HSG_HOST_PROTOCOL.md` + 显式例外登记（不落 public）；需人类确认接受 §4.12 例外。
- **影响**：B1 多一次 s0601/Geass 流程，但合规；B2 快，但留规则债。

### G-C · 机械头改名与基线重置（V2b；阻塞 D1/D2/D9）

- **证据**：44 篇头字节改变 → producer `content_hash` 44/44 变（`real_snapshot.py:363`）→ Merkle root 变（`merkle.py:1-18`）→ oracle pin 必重钉、`state44.json` 的 `document_bytes_sha256` 必重生成；**仓内无独立审计生成器**（全仓 grep 仅 producer 读取它，无写入器）。
- **选项**：
  1. **C1**：启动 V2b 全量迁移；先补独立审计生成器（或由独立叶重写），再迁移、重钉、自检。**推荐但成本最高**。
  2. C2：V2b 只改 schema v2 + 新文档，44 篇历史不动（新旧共存）；oracle 仍按 v1 语料；新文档用 v2。**不重置历史，但词汇双轨长期存在**。
  3. C3：不启动 V2b；机械头保持 v1；V2a 显示映射保证人类界面无「证据」。**零基线风险，但机械头未改名**。
- **影响**：C1 满足“UI + 机械头一起改名”；C2 半满足；C3 只满足 UI。无论哪项，都不得把“未做”写成“已闭合”。

### G-D · `claim_type` 枚举改名（随 C）

- **选项**：D1 改 `support`（推荐，与 `sources` 分离）；D2 保留 `evidence` 机械值，仅显示「支撑」。D2 可省 `u0/fold/validator` 的枚举改动，但机械头仍含 `evidence`。
- **影响**：D1 需同步 `core/api.py:29`、`core/fold.py:291`、`u0_anchor_d2.py:75`、validator archive 谓词；漏一处 → 静默 `custom` 或关键簇丢失。

### G-E · 代次策略（随 C）

- **选项**：E1 `generation+1` + `supersedes=self` + `asserted_at=迁移时刻`（推荐）；E2 保持 generation（词汇迁移不算语义代次）；E3 不迁移。
- **影响**：E1 notary 干净但 44 篇代次全变；E2 代次不变但与 append-only 语义紧张；E3 见 C3。

### G-F · 独立审计重生成责任

- **证据**：`state44.json` 是 producer 的**第二证据源**（`real_snapshot.py:541-560,850-954`）；仓内无生成器；现文件 `generated_at=2026-11-16T22:42:02+08:00`。
- **要求**：C1 前必须指定谁重生成、用什么独立链（不得用 producer 自己生成审计，否则失去独立性）；否则 V2b 无法通过 `audit_crosscheck`，只能停在 `drift`。
- **选项**：F1 由独立叶按现有 `REPORT.md` 口径重建生成器（推荐）；F2 人类提供生成器/新审计；F3 接受 `oracle`/`audit` 长期 drift（不可闭合）。

---

## 10. 交接（三段）

- **(1) 工程过程**：读 01/02/V1 计划/手册 11/V1 独立复验 → 统计 44 篇头与 5 视图边 → 读 UI 三文件/`serve.py`/HsgEntry/HsgButton/Cherry host/idePanelStore → 读 schema/validator/extractor/core/views/signal_api/templates/Homura prompt/u0 探针 → 形成 A–G 判断与 6 个 gate。
- **(2) 交接状态**：**设计已交付（本文件）**；未改任何产品代码/UI/`public/`/`.eureka/`/Cherry/四锚；V2a 可施工（除 D6 的 G-A/G-B）；V2b **未闭合**（G-C/D/E/F 未决）。
- **(3) 最终结果**：推荐 `sources`/来源 + `support`/支撑；4 视图；V2a 不含机械头迁移；刷新走 `serve.py` 真实 producer；IDE 走 postMessage→host callback（需写权）；关系只画真实来源辐条；统计去重。**未宣称任何设计已获批准**。
