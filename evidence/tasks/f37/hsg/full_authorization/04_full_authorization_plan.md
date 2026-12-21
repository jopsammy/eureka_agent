# HSG 全面授权执行计划（04_full_authorization_plan）

> 【强制召回块】本节点已逐字召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）skill，按其叶节点参考执行；本文件继续向下传递该召回块，未召回者不得执行本计划。
>
> **日期**：2026-11-19
> **角色**：lelouch/Zero 全面授权支线下的程序计划叶。
> **唯一写面**：本文件。未改 prompt / schema / core / validator / producer / UI / Cherry / `public/` / `.eureka/` / `.anchors/` / 四锚 / `current-note.md`；未启 dev/live/核/桥；未跑测试；未提交契约；未调用 Homura。
> **输入**：`01_homura_contract_audit.md`、`02_prokaryon_hsg_wiring_audit.md`、`03_anchor_migration_inventory.md` 全文；`.trae/specs/f37-homura-s-gun/{spec,topology,tasks,checklist,note}.md`；`.trae/specs/f37-anchor-discovery/{spec,topology,tasks,checklist,note}.md`；根 `current-note.md`；V3.2 UI README；`public/schema/anchor/**`；H-14 44；`.trae/specs/**` 59 目录；`.eureka/.anchors/**` 30；根 `.anchors/**` 130 JSON。
> **性质**：计划 / 台账，不是完成声明。凡 `[计划]` 均为未实现；凡 `[事实]` 来自 2026-11-19 只读复算或 01/02/03 引用；凡 `[gate]` 是需登记裁决的设计分叉，本叶不向人类提问（迁移停点除外）。

---

## 〇、交接三段

### (1) 工程过程

1. 读取 01/02/03 三份只读审计全文，读取 f37 两组四锚与 note、`current-note.md`。
2. 独立复算关键计数：`.trae/specs` 59 目录；`public/schema/anchor/` 13 文件；`.eureka/.anchors` 30 文件；根 `.anchors` 118 直挂 JSON + 12 嵌套 = 130 JSON；H-14 44 文档；三份 Homura prompt 均 23,381 B / `bd7adea8…`。
3. 按「契约 → 生成器 → 提示词 → 生产接线 → UI → 测试 → 迁移 → 独立验证」排布波次、写面、组级层、回退点与停点。

### (2) 交接状态

**未闭合**：本计划只定义执行拓扑与判据，未实现任何一项；B0–B3 全部 `待启动`，无任何 `task_id`。

### (3) 最终结果

本文件 = 总目标、阻塞基线、W0–W6 波次拓扑、迁移范围正名、契约 v2 / prompt / 接线 / 审计器 / 测试 / 停点协议、风险回退、任务台账、立即三动作与迁移前 16 项机器门。

---

## 一、一句话总目标与完成定义

**总目标**：把「Prokaryon 事件 → HSG D2 → pending/index → 闭包闸门 → fold/push → UI 卷宗」接成一条真实生产链，同时以 `anchor-header/v2`（可选 `relations[]`）与改写后的 Homura prompt 完成全量锚点迁移，使人类能看到真实关系、真实状态与可复算证据。

**完成定义（全绿才算完成，任一未达即"未完成"）**：

| # | 完成项 | 判据 |
|---|---|---|
| D1 | 产品接线 | Prokaryon `tool.call/result` 产生真实 `ChangeRecord`，D2 `wire_status.ingested/rows` 与第二证据源可对账；pending/index/closure/fold/push 有真实叶，非空卡 |
| D2 | 契约 v2 | `anchor-header/v2` + 可选 `relations[]` 经 s0601/Geass/人类落 `public/`；v1 冻结、双读；`public/` 无直写 |
| D3 | Homura prompt | 三份同文、无元污染、含 IRPSG/relations/push 合同；重启后运行时加载 hash 经验证 |
| D4 | 全量锚点迁移 | B0 3 → B1 44 → B2 48/59 → B3 86 legacy 按批完成，每批独立验证 + 人类座签；无伪造关系、无静默状态改写 |
| D5 | 测试 | 通道 A + 通道 B 双绿，全部经 F40 唯一入口；红先证、器械自检、墙、资源、清理证据齐备 |
| D6 | 人类活测座签 | H-14f 已填、C-HSG-6 已批、C-HSG-12/H2 已签、UI 真实数据走查通过；主线程 G2 已同步 `current-note` |

> 完成定义不等同 f37 全局闭合判决；闭合由主张者 + 人类裁定。

---

## 二、当前事实与阻塞

### 2.1 事实基线（as-of 2026-11-19）

| 对象 | 事实 | 来源 |
|---|---|---|
| H-14 文档 | 44 文档 / 44 claims / 1 claim 每篇 / `anchor-header/v1` 44 / `relations` 0 / `supersedes=self` 44 / body bytes 325,229 / manifest `cbd9a405…` | 03 |
| H-14 状态 | header status 32 closed / 11 declared / 1 unverified；`claim_type` closure 30 / evidence 14；authority human 35 / gn004 8 / none 1 | 03 |
| 证据 | 184 条引用（36×4 + 8×5），55 去重来源；1 条 stale（`f31-architecture-audit` → `.trae/specs/f31-architecture-audit/note.md`，声明 `4c58c8e5…`，当前 `62c3b9a1…`） | 03 |
| 快照 | `real_snapshot.json` SHA `59872cbc…`；root `874ec35b…`；generated_at `2026-11-18T11:49:09Z` | 01/02 |
| state44 / oracle | `state44.json` SHA `00a5ce6f…`（44 行，`document_bytes_sha256` 44/44 匹配）；oracle SHA `897b1906…` | 03 |
| 三份 prompt | 均 23,381 B / 344 行 / SHA-256 `bd7adea897e1b0f8…`，逐字节一致 | 01/03（本叶复算一致） |
| public anchor schema | 13 文件；v1 `$id=urn:eureka:anchor-header:v1`，14 必填，`additionalProperties:false`，无 `relations`，无 v2 文件 | 01/03 |
| `.trae/specs` | 直挂目录 59；H-14a 冻结口径 48（44 有文档 + 4 无文档目录）；H-14a 外新增 12，历史空目录 `f26-s-cluster-generalization` 已不在 | 03 |
| `.trae/documents` | 2,121 Markdown（历史口径 1,619，已过期）；仅作证据，不作 claim 语料 | 03 |
| `.eureka/.anchors` | 30 文件（23 md + 2 json + 5 无扩展占位），822,589 B；含 F701-a / F701_eureka-prokaryon 固定区 | 03 |
| 根 `.anchors` | 130 JSON（118 直挂 + 12 嵌套）= 86 legacy + 44 非 legacy；status 115 当前不可判定 / 11 未闭合 / 4 已闭合 | 03 |
| V3.2 UI | summary 读 8779 本地 H-14 快照（不读 23336/8770）；relations 为 `relations_demo.json` 10 条 `demo:true`；真实关系 0 | 02 |

### 2.2 阻塞清单（迁移与完成的前置）

| # | 阻塞 | 事实 | 影响 | 解除判据 |
|---|---|---|---|---|
| K1 | H-14f 未签 | `REVIEW_PACKAGE.md §五` 空白 | B1 不得宣称 H-14 接受 | 人类填 ≥3 条判定 |
| K2 | C-HSG-6 未批 | 86 id 集 / 62-12-12 桶具备，人类复核未发生 | B3 不得进入窗口 | 人类批准 86 id 集 + 44 非 legacy 排除 |
| K3 | C-HSG-12 未签 | T3 警示放行、真实窗口未执行、H2 未签 | f37 终局 | 真实窗口 + H2 人类签收 |
| K4 | 44/44 `asserted_status` 与源不一致 | header 已归一为 `已闭合/pending/unverified`，源为 raw 文本 | B0/B1 写入即固化错误语义 | 人类批准精确映射/对账规则 |
| K5 | 2 条生命周期差异 | `f37-homura-s-gun` 源 open → header closed；`popper-sword` 源 partial → header closed | 伪闭合风险 | 单独裁定两条 |
| K6 | 1 条证据 hash 漂移 | f31 note 声明与当前源不一致 | H-01/L-03 会失败或静默 | owner 决定刷新或登记保留 |
| K7 | `supersedes/generation` 语义未定 | 44/44 self（gen 3=42 / 4=2），正文仍写 gen1/null | 关系与世代链产出噪声 | [V] 定 self→null 与 generation 策略 |
| K8 | 无独立审计生成器 | `state44.json` 是产物，非独立生成链；producer selfcheck 依赖 pinned oracle | 迁移后无第二证据源 | 生成器落地 + 红先证 |
| K9 | Prokaryon↔HSG 未闭链 | `tool.result` 未映射 D2；D2 `ingested=0/rows=0`；push `leaf_provider=()`；anchor API 503 | D1 不成立 | W1/W2 全链 PASS |
| K10 | UI 非生产数据源 | 8779 本地快照 + demo relations | 人类看到的是 H-14 静态像 | W2 生产数据源 + demo/real 分列 |
| K11 | 桥身份不一致 | 8770 对 23336 报 `backend=opencode, strict=false, source=canonical` | strict fail-closed 未生效 | 三源对账 + 身份修正 |
| K12 | `ChangeRecord.source` 枚举不足 | 仅 `a1/rdcw/usn/git/reconcile`，无 Prokaryon tool 来源 | W1 无合法契约入口 | s0601 MINOR 扩枚举或显式映射决策 |
| K13 | Homura 无 Markdown 写权 | Prokaryon ACL 仅 `.anchors/**`、`.eureka/.anchors/**` | B0/B1 无法正式化 | 授权写者接口（gate G-WRITER） |
| K14 | prompt 元污染 | 16/14 混写、VSCI 代码转写、11 条/AH-POS 重复正本、无关域占约 1/4 | 迁移期错误行为 | prompt v2 冻结 + 重启生效 |

---

## 三、全局拓扑与波次

### 3.1 波次图（串行脊柱 + 波内并行）

```text
主线程（集群根 / 调度 + G2 + 人类出口）
 └─ GL-CONTRACT（W0）──┬─ 契约 v2 / s0601 / Geass
                       ├─ 独立审计生成器（无 producer import）
                       ├─ Homura prompt v2 草案（staging）
                       └─ 迁移写者接口（gate）
        │
        ├─ GL-DATA（W1）  事件 → D2 → pending/index → closure → fold/push
        ├─ GL-UI（W2）    生产数据源 / 刷新 / 卷宗 / 真实关系
        └─ GL-TEST（W3）  通道 A/B + 迁移前机器门
                │
             [ W4 提示词三份冻结 → 显式停手 → 用户重启终端 ]
                │
             GL-MIG（W5）  B0 3 → B1 44 → B2 48/59 → B3 legacy/archive
                │
             GL-VERIFY（W6） 独立验证 + 人类活测座签 + G2
```

- **硬串行**：W0 契约/生成器 → W1 → W2 → W3 → W4 重启 → W5 → W6。
- **可并行**：W0 四件（契约、生成器、prompt 草案、写者接口，写面互斥）；W1 内部 fixture 与适配器；W2 静态布局与 IRPSG 投影；W3 通道 A 与 B 设计。
- **不可并行**：同一文件双写；共享核/桥重启；prompt 冻结与迁移同窗口；`.anchors` 两个写窗口（见 B3）。

### 3.2 每波写面 / owner / 依赖 / 串并行 / 回退

| 波 | 内容 | 写面（owner） | 依赖 | 串并行 | 回退点 |
|---|---|---|---|---|---|
| **W0** | 契约 v2 + 独立审计生成器 + prompt 草案 + 写者接口 | `public/schema/anchor/**`（Geass，经 s0601+人类）；`test_reports/f37/hsg/migration_v2/audit/**`（审计叶）；`test_reports/f37/hsg/full_authorization/prompt_v2/**`（prompt 叶）；`test_reports/f37/hsg/migration_v2/writer_iface/**`（接口叶） | 无（可立即起） | 四叶并行，产物在 GL-CONTRACT 汇合 | 契约未落 → 无产品改动；v2 落盘被拒 → Geass 撤文件、CHANGELOG 留痕；生成器可整体弃用 |
| **W1** | event→D2→pending/index→closure→fold/push | `modules/模块0_核适配层/{u0_kernel_adapter,u0_anchor_d2,u0_http_bridge,u0_anchor_index,u0_injection_formatter}.py`；`modules/模块14.../cui/**`（pending provider 注入）；`test_reports/f37/hsg/wiring/**` | W0 的 `ChangeRecord.source` 与 v2/identity 口径 | 内部：适配器 fixture 可先行；bridge compose 串行 | `EUREKA_ANCHOR_D2=0` / `set_wired(false)`；`EUREKA_HSG_SIGNAL=0`；不改核/账本 |
| **W2** | 生产 UI 数据源 / 刷新 / 阅读卷宗 / 真实关系 | `modules/模块13.../ui/{real_snapshot.py,serve.py,react/**,data/**}`；cherry `HsgEntry.tsx`/`hsgHost.ts`（按 §4.2.1 逐文件 token） | W1 稳定 snapshot 契约 | 静态布局/IRPSG 可先行；Cherry host 单写 | 回退到只读上一快照；demo/real 分列；IDE 不可用 → 页面保留 + 失败提示 |
| **W3** | 全链测试 + 迁移前机门 | 仅 `test_reports/**` 证据（各 owner 自写） | W0/W1/W2 | 通道 A / B 可并行设计，执行串行 | 任一 BLOCKED/UNDECIDABLE → 保持只读快照，不进入迁移 |
| **W4** | 提示词三份冻结 + 停手 | `.opencode/agents/Homura/prompt.md`、`.eureka/agents/Homura/prompt.md`（需单次授权）、`modules/模块2.../Homura_prompt.md` | W0 prompt 草案 + W3 机门 | 三文件同批写入（单 owner） | 三份 pre-freeze manifest 字节恢复 + 再次重启 |
| **W5** | B0 → B1 → B2 → B3 | Homura 经授权写者接口写 staging `migration_v2/b*/`；批准后发布 `h14/documents/**`；B2 `migration_v2/b2_specs/**`；B3 默认无写 | W0 v2+审计器+写者；W4 prompt 生效；W3 机门 | 批间串行；批内校验/只读扫描可并行 | 每批整批回滚到 preimage；staging 保留；已发布批不得半批混用 |
| **W6** | 独立验证 + 人类座签 + G2 | `test_reports/f37/hsg/full_authorization/verify/**`；`current-note.md`（主线程） | W5 | 验证叶独立、互不 import | 任一 FAIL → 回该批检查点 |

### 3.3 组级语义层与叶分工

| 组级层 | 为什么必须建层（≥2 叶共享） | 组级产物 | 叶 |
|---|---|---|---|
| **GL-CONTRACT**（W0） | 契约 v2 同时被审计器、prompt、迁移、UI 消费；共享口径 | v2 schema hash、审计行契约、prompt 语义合同、写者接口规格 | 契约叶 / 审计叶 / prompt 叶 / 写者接口叶 |
| **GL-DATA**（W1） | event 映射、pending schema、wire_status 对账被 4 个以上叶共享 | D2 事件映射表、wire_status 对账口径、pending/closure 契约 | 事件映射叶 / index 叶 / pending+closure 叶 / fold+push 叶 |
| **GL-UI**（W2） | snapshot 契约与 demo/real 分列被数据叶与 UI 叶共享 | `hsg-real-snapshot` 消费字段、IRPSG 投影合同 | snapshot 叶 / 刷新叶 / 卷宗+IDE 叶 / 关系叶 |
| **GL-TEST**（W3） | 通道 A/B 共享 fixture、判据、资源口径 | 机门清单执行表、红先证模板 | 通道 A 叶 / 通道 B 叶 / 机门裁决叶 |
| **GL-MIG**（W5） | B0–B3 共享 preimage manifest、ledger、回滚协议 | `migration_v2/LEDGER.md`、批 preimage 清单 | B0/B1/B2/B3 各一叶 + 校验叶 |
| **GL-VERIFY**（W6） | 各批验证共享判据与座签表 | 最终验证报告、座签记录 | 独立验证叶 / 盲复算叶 / 座签整理叶 |

> 主线程不兼任任何组级层；组级层由子代理承载，可在自身委派范围内再拆叶。

### 3.4 拓扑复核点

批次开始/结束、W3 机门解除、W4 重启完成、B0 通过、B1 通过、资源变化时，显式回答：串并行、嵌套深度、并行宽度、装置通道是否仍最优；结论写入 `migration_v2/LEDGER.md` 或任务 note。

---

## 四、迁移范围正名

### 4.1 四类范围

| 范围 | 数量 | 可迁 | 只读 | 永不迁 | 说明 |
|---|---:|---|---|---|---|
| H-14 44 文档 | 44 | B0 3 + B1 44（条件） | — | — | `test_reports/f37/hsg/h14/documents/*.md`；v2 + status 对账 |
| `.trae/specs` | 48 冻结 / 59 现状 | B2（48 冻结 + 12 待 [V]） | 源目录始终只读 | — | 48 = H-14a 冻结口径；59 = 当前直挂目录 |
| 根 `.anchors` | 130 JSON（86 legacy + 44 非 legacy） | B3 仅 86 legacy（且仅 tombstone/ACL） | 全部 | 44 非 legacy；任何文件删除/移动 | 不整批转换 130 |
| `.eureka/.anchors` | 30 文件 | 0 | 全部 | 全部 | 产品侧固定区，本任务无授权 |

### 4.2 12 个新 spec 目录是否纳入

**用户口径是"所有锚点文档"，因此 59 必须全部进入范围登记**；但"进入范围登记"≠"生成 claim"。建议：

- **B2a**：48 冻结口径（44 已有 claim id 复用 + 4 无文档目录显式排除）——完整对账。
- **B2b**：12 个新增目录（`F701_eureka-prokaryon`、`eureka-prokaryon`、`f24-golden-baseline`、`f37-anchor-discovery`、`f37-drift-repair`、`f38-cui-panguan-system`、`f38-undo-turn-projection`、`f39-unified-termination`、`f40-test-entry-adapter`、`r15-stop-scope-identity`、`r16_5-termination-causal-gate`、`ursl-undo-semantics`）——先做只读四锚 mask 扫描，逐目录给出 `映射 / 待定 / 排除`；**任何 claim 生成须 gate G-SCOPE 放行**（owner + 人类确认），不得按目录名自动推定状态与权威。
- **1 个历史空目录**（`f26-s-cluster-generalization`）已不在现状 59 中：B2 只登记为历史差异，不复建。

> 理由：12 个目录多处活跃且已有各自固定/授权面（如 F701-a 有 `FIXED.json`、f40 有唯一测试入口纪律），静默并入会制造重复 claim 与权威升格。B2b 是"全部登记、逐目录裁决"，不是"全部迁移"。

---

## 五、契约 v2 最小方案

### 5.1 兼容与版本

1. `anchor-header/v1` 原 schema 与 44 篇原文件冻结，不直改；新增并行 `anchor-header/v2`。
2. 新文件建议 `public/schema/anchor/anchor_header_v2.schema.json`，新 `$id=urn:eureka:anchor-header:v2`；v1 `$id` 不变。
3. extractor / validator / producer / UI **双读** v1+v2；v2 才允许写 `relations`；v1 文档投影 `relations=[]`。
4. v1 是历史与回滚基线；回滚不得静默丢弃已批准关系（关系信息另存 v2 候选）。

### 5.2 `relations[]` 最小字段

- 位置：claim 级可选字段；`maxItems=8`；`additionalProperties=false`。
- `type ∈ {supersedes, refines, depends_on, supports, contradicts, implements}`。
- 方向固定：**当前 claim（source）→ `target` claim id**；不接受反向字段，不按路径/标题猜目标。
- `target`：稳定 claim id；`target_generation`：可选；`unresolved`：可选布尔（目标暂不在索引时置 true，不得替换/猜测）。
- 不写派生边：`part_of`、`at_time`、`owned_by`、cluster membership、`shares_source`。
- `supersedes` 仍是世代权威字段；投影时可派生一条 `supersedes` 边，`relations[]` 不重复记录同一边。

### 5.3 机械名保留（不改 `evidence` / `claim_type=evidence`）

- v2 **不改机械名**；UI 用 `sourcesOf(m) = m.sources ?? m.evidence ?? []` 做显示映射，文案可为"来源/支撑"。
- 全量改名属 v3/独立 MAJOR 路线，会同时冲击 44 篇字节、`content_hash`、Merkle root、oracle、`state44`、validator、adapter、fold、views、producer、U0；收益低于成本。
- [gate G-RENAME]：若人类要求全量改名，另立批次，不在本计划。

### 5.4 IRPSG 人类投影（不写回 header）

| 人类问题 | 字段 | 来源 | UI 默认 |
|---|---|---|---|
| 这是什么 | Identity | `id/subject/claim_type/generation/document_ref` | subject + 短类型名 |
| 跟谁有关 | Relation | v2 `relations[]`；真实前代用 `supersedes` | 焦点态最多 1 跳；无关系显式 0 条 |
| 做到哪 | Progress | `status` / 内部 `S` | 已闭合 / 未闭合 / 当前不可判定 |
| 谁认账 | Standing | `authority.*`；`asserted_status` 仅声明态 | 默认不单列授权流水；仅动作被阻断时给中性提示 |
| 凭什么 | Grounds | `evidence[]` / 正文 / `body_hash` | 来源 N 条 + 文档入口；"有引用"≠"已验证" |

> VSCI 内部保留（fold/push 严重度与 critical），作为人类文案降级：V 只叫"声明状态/声明强度"，不得叫"已验证"。

### 5.5 s0601 / Geass / public 路由

| 变更 | 路由 | 版本口径（[gate G-VER]） |
|---|---|---|
| 新增 `anchor_header_v2.schema.json` + `relations[]` | s0601 → 人类 → Geass 写 `public/` → CHANGELOG | 推荐：新文件 + 新 `$id`；header 格式视为 v1→v2（MAJOR 语义），family CHANGELOG 记为"新增并行格式 + 双读"，由 Geass 落盘时定名 |
| `change_record.schema.json` 增 `source` 枚举值 | s0601 → Geass | MINOR（可选新增枚举，向后兼容）；消费方双读 |
| `signal.schema.json` 增关系/IRPSG | 本计划不做 | 不改 |
| `pending_candidate`/`anchor_record` 落 relations | 若只在 header 读取，不改；若落索引，新增可选字段登记 | 由 W1 实现面决定 |

- **绝不直写 `public/`**；本叶不提交任何契约。
- 若 v2 未被批准：W5 的 B0/B1 降级为"v1 语义对账 + 关系候选 staging（不入生产）"，迁移不启动。

### 5.6 `ChangeRecord.source` 扩枚举 [gate G-SOURCE]

- 现状：`ChangeRecord.source` 仅 `a1/rdcw/usn/git/reconcile`，无 Prokaryon tool 来源。
- 推荐：新增 `prokaryon_tool`（MINOR，可选新增），保留来源可追溯；不把 Prokaryon 事件伪装成 `a1`。
- 备选：在 U0 侧映射到既有值——被否，因会污染来源语义并使审计无法区分。
- 未批则 W1 的 D2 写入被阻断（不是"先跑再说"）。

---

## 六、Homura prompt 改写计划

### 6.1 目标结构（约 86 行，≤100 行）

| 段 | 行预算 | 内容 |
|---|---:|---|
| 1 角色与写面 | 6 | 正式化者；无知之幕；`.anchors/state` 与指定 header 可写；`public/modules` 只读 |
| 2 输入与责任分界 | 6 | 正文/header/D2 pending/authority/关系提案；发现≠正式化；不猜语义 |
| 3 两种载体 | 8 | 运行态 `.anchors/state` 16 项 vs 文档 header 14 项 + 可选 relations；禁止混写 |
| 4 机械头合同 | 18 | 14 字段指向 schema；v1/v2 双读；`body_hash`/notary 派生/`supersedes=null`；不复制完整模板 |
| 5 IRPSG 人类投影 | 10 | 五问；I/C/V 不作人类主进度；不称"验证" |
| 6 关系录入 | 14 | 六类边、方向、target claim id、代次、max 8、unresolved；不写派生边/自由叙事/来源列表 |
| 7 push 合同 | 6 | 只读 fold card；critical 保留；meaning/action；关系与叙事不进 push |
| 8 写后校验 | 8 | 时序、`anchor_validate`、block 回滚/隔离、事件留痕 |
| 9 禁止项与引用 | 10 | 无占位/无批量伪造/无 fake authority/无 self-supersedes；指向 spec §6.4、schema、validator README、IRPSG 合同 |

### 6.2 删除 / 外链清单（对应 01 §2 的 M1–M16）

- 整节移除：`:35-46`（锚点净化）、`:59-77`（AGENTS.md 生成）。
- 删除细节、改指针：`:84-106`（写前判定引擎）、`:139-144`（S2/S3b 阶段语言）、`:174-239`（大 JSON 模板）、`:244-254`（VSCI 代码表）、`:281-320`（11 条硬规则全文）、`:322-333`（AH-POS 码）、`:335-344`（元解释）。
- 压缩保留：`:12-16`（一句元纪律）、`:18`（"你是正式化者"，调度规则外链）、`:29-33`（三行写面表）。
- **最高优先级修正**：`:110-126` 把运行态 16 项与文档 header 14 项拆成两个载体小节，禁止把 16 项写入 header。
- 新增：IRPSG 投影、relations 录入、push 合同、写者通道调用方式（见 6.3）。

### 6.3 新增合同（必须写进 prompt）

1. **IRPSG**：给出五问映射与"不显示授权流水"的 UI 口径；明确 VSCI 是内部代数。
2. **relations**：六类有向边、`target` 必须是 claim id、`maxItems=8`、`unresolved` 用法、禁止自动推断、禁止 demo 边进入。
3. **push**：只读 fold card，不把 relations/正文/授权写进卡；critical 永久保留；meaning/action 齐全。
4. **写者通道**：Homura 只能经授权写者接口写 staging/publication 路径；普通 `write` 到 H-14 路径被拒（错误须可行动，带下一步）。

### 6.4 三份同文与 hash 对账

- 三份路径：`.opencode/agents/Homura/prompt.md`、`.eureka/agents/Homura/prompt.md`、`modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md`。
- 冻结批：单 owner 同批写入，写后立即三向对账（SHA-256 / 字节 / 行数全等），并记录 pre-freeze manifest。
- [gate G-PROMPT-EUREKA]：`.eureka/agents/**` 属只读遗产面，写入需单次人类授权；未获授权则只冻结另外两份并显式登记"三份未同文"，不得宣称完成 D3。

### 6.5 生效前置与停手

- prompt 文件写入 **不等于** 运行时生效：必须终端重启并由新会话加载。
- 重启后必须验证**运行时实际加载的 hash**，仅看到磁盘文件变化不算生效。
- 生效验证通过前，**不得调用 Homura 做任何迁移写入**。

---

## 七、Prokaryon / HSG 生产接线计划

### 7.1 目标闭环

```text
Homura 写文件（经授权写者）
  → Prokaryon tool.call / tool.result（ok / error_code / detail）
  → U0 adapter 配对（tool_call_id）
  → D2 ChangeRecord（source=prokaryon_tool）
  → pending（PendingCandidate，append-only，不正式化）
  → 人类/治理裁决
  → Homura 正式化 header + U1 同事务留痕
  → U2 纯投影
  → 模块13 extract/commitment/fold
  → push card（四边界）
  → UI views / 卷宗
```

### 7.2 分步（W1 内部）

| 步 | 内容 | owner / 写面 | 通过判据 |
|---|---|---|---|
| W1-1 | **事件映射**：Prokaryon `tool.call/result` 按 `tool_call_id` 配对；成功写/失败写/read/write/delete/rename 分类 | 模块0 `u0_kernel_adapter.py` / `u0_anchor_d2.py` | 真实 Prokaryon 形状 fixture：成功写恰好 1 条 `ChangeRecord`；失败写 0 条；重放幂等；delete 带 before_hash、rename 带 from |
| W1-2 | **wire_status 对账** | 模块0 | `events_seen/ingested/failed/rows/blind` 与 Prokaryon durable ledger + 文件 hash/独立扫描三方对账 |
| W1-3 | **持久 index**：D2 候选接入 `u0_anchor_index`（离线可重建、watermark 可复算） | 模块0 | 索引重建后行数与 watermark 一致；`u0_injection_formatter` 或有明确"不使用"的登记理由 |
| W1-4 | **pending 契约**：PendingCandidate JSONL append-only、TTL、幂等键、`closure_relevant` | 模块0 | 重复投递幂等；queue-full 显式升级；不写 `.anchors` |
| W1-5 | **closure gate**：CUI `set_closure_pending_provider` 由唯一生产 composition root 注入 | 模块14 host | pending blocking / provider error / Homura not fresh → fail closed；fresh + no blocking 才允许 |
| W1-6 | **fold/push**：可信 `AnchorRecord` → `AnchorLeaf` → 既有 fold/push（不在模块0重算 fold） | 模块13 消费面 + 模块0 装配 | 非空真实叶；四边界记录；空资料不得报"无锚点" |

### 7.3 身份、拒绝与错误反馈

- **身份**：bridge 对 23336 必须报告真实 backend/strict/source；`backend=opencode` 与 Prokaryon 主机不一致时按缺陷处理（K11）。
- **拒绝反馈**：Prokaryon `permission/question reply` 501 必须映射为稳定 `error.code=EUREKA_CAPABILITY_MISSING`，不得退化为无 code 的 502。
- **HSG 观测错误**：push/observer 异常必须有可查询出口（至少加入 `/api/hsg/signal/log` 或独立 errors 端点）；prompt 捕获异常时原文继续发送，不得静默。
- **空数据**：D2 空/超时/降级必须显式 `degraded` + reason；不得把"没数据"写成"确认无锚点"。

### 7.4 UI 消费

- 数据源：UI 必须读生产 read API（U0 snapshot 或模块13 生产 producer），`generated_at` 与 anchor IDs 必须来自同一批生产数据；8779 本地 H-14 快照降级为**离线基线/回退**，并显式标注 as-of。
- 刷新：`POST /api/refresh` 必须触发生产数据刷新（或明确"这是离线重建"），不得把本地重扫包装成"系统已更新"。
- 关系：真实 `relations[]` 与 demo 分离计数；demo 未替换前必须显著标注 `demo:true`；真实为 0 时显示 0。
- 卷宗/IDE：`hsg:open-document` → Cherry `requestJump` 必须有 live readback 证据。

### 7.5 共享面纪律

- 不重启共享核 4096 / 桥 8770；部署新码走**受控重启窗口 + 跨线通告**（§4.15），并按自身 PID 树清理。
- 端口/owner 以 `runtime_ports*.json` + 实际 LISTEN owner + bridge `/healthz` 三源对账；不以陈旧快照为真值。

---

## 八、独立审计生成器

### 8.1 缺口

producer 的 selfcheck 读取 pinned oracle 与 `state44.json`，但仓内**没有与 producer 解耦、能从 v1/v2 文档重新生成审计行的生成器**；现有 `state44.json` 是产物而非生成链。没有它，任何迁移后的 root/oracle 都是自证。

### 8.2 输入 / 输出

| 项 | 内容 |
|---|---|
| 输入 | 指定目录的 v1/v2 Markdown；`public/schema/anchor/anchor_header*.schema.json`；scope 注册表；批 preimage manifest |
| 输出 | 逐文档行：`document_bytes_sha256 / body_hash / generation / status / asserted_status / authority / evidence[]（含每条 hash 校验）/ relations[]（含 target 解析、unresolved）/ claim_type`；汇总计数（status/claim_type/authority/family）；重算 Merkle root；与 producer 快照的双向差异；producer oracle / `state44` 对照 |
| 判定 | `PASS / FAIL / UNDECIDABLE`，附逐条差异；超时为 `UNDECIDABLE`，不得写成空/False/0 |
| 落点 | `test_reports/f37/hsg/migration_v2/audit/**`（含 `before/`、`after/`、`redfirst/`） |

### 8.3 独立性禁止项

- 禁止 import producer（`ui/real_snapshot.py` 的 `build_snapshot` 及其派生物）。
- 禁止复用 Homura 生成的期望值、`state44.json` 当前行、oracle 作为唯一 oracle。
- 关系 target 解析须独立实现（claim id → 文档），不得依赖 producer 的投影图。
- 输出必须可与 producer 快照做**双向**差异（多一条/少一条都要报）。

### 8.4 红先证

- RED：故意改一个字节 / 改一条 evidence hash / 注入一条 demo 关系 / 删除一个 target → 必须 FAIL 且定位到行。
- GREEN：原样 44 篇 → PASS，且与 producer root 一致。
- 两跑制成立才可判"判据非恒真"。

### 8.5 迁移前后

- 任何批（B0–B3）之前：`before/` 基线；之后：`after/` 重算；差异必须与批准的期望集合逐条对齐。
- oracle **不自动 re-pin**；只产出 before/after 提案，待独立验证 + 人类批准后由授权方更新。

---

## 九、测试与验收

### 9.1 通道 A（过饱和机械化）

- 契约级：v2 schema 正/反 fixture 双通过/双拒绝；v1 双读不变；`relations` 越界（>8、未知 type、target 非 claim id、自指）必须拒绝。
- 逻辑级：D2 配对/幂等/失败写 0 条；pending append-only；closure fail-closed；fold==replay。
- 边界：时间墙/资源/清理单测；错误码映射。
- 全部经 `test_reports/_harness/test_entry_adapter.py`。

### 9.2 通道 B（MDLT）

- 触发路径：提示词注入（原生 setter + input + Enter）驱动真实会话；不用 UI 点选代替行为链。
- 机判判据：事件流行/内容、会话状态、U1/pending 账本、推送卡字段、UI DOM 结构、卷宗打开结果——逐环机判。
- 前置门：实例归属、端口三源、agent API 200、`madokaEnabled=true`、路由 `#/agents`、provider/model/key、输入口、资源；任一不满足 → `BLOCKED`，不得注入。

### 9.3 墙 / 资源 / 清理

- 单案 ≤120s，整轮 ≤300s（>300s 需 `--human-approved`），单步 ≤30s，stall 30s；RSS ≤1024MB（renderer-browser 4 片永久 2048MB），avail ≥6144MB。
- 超时返回三值，不得写成空/False；finally 按自身 PID 树清理，禁止按名/端口模糊杀。

### 9.4 每批迁移的独立验证与座签

每批（B0/B1/B2/B3）必须齐备：

| 证据 | 内容 |
|---|---|
| preimage | 该批全部源文件 SHA-256 清单（B1 为完整 44 行） |
| before/after audit | 独立生成器两套输出 + 逐条差异 |
| validator | 官方 schema 校验 + 独立 parser；0 未解释差异 |
| readback | 按写入字节重开，逐字段比对；v1+v2 双读 |
| root/oracle | 新旧 root 差异说明；oracle 不自动 pin |
| GN-004 | 独立观察（非闸门、非"通过"） |
| 座签 | 人类逐批 [V]：batch id / 源 manifest hash / v2 schema hash / audit PASS / verifier id / 决定 / 时间 / 回滚 manifest |

### 9.5 人类活测座签

- H-14f：人类打开任一真实 task 锚点，能回答四问（状态原文依据 / 权威不升格 / 证据可复算 / 残余显式）；`REVIEW_PACKAGE §五` ≥3 条。
- UI 走查：入口、刷新、统计、阅读卷宗四条；真实关系与 demo 分列；IDE jump live 成功或显式 UNDECIDABLE。
- C-HSG-6 / C-HSG-12/H2：按既有入口签收，不代签。
- 主线程 G2：更新 `current-note` 七字段后才可宣称全局闭合。

---

## 十、迁移停点协议

### 10.1 停点定义

**`HSG-MIG-STOP-01` = `WAIT_USER_PROMPT_REFRESH_AND_TERMINAL_RESTART`。**
提示词三份冻结后，**本计划一切迁移动作停在此点**；用户重启终端前不得调用 Homura 写任何锚点。

### 10.2 重启前（禁止清单）

1. 不改任何源文档、44 篇、`.anchors`、`.eureka/.anchors`、`public/`。
2. 不调用 Homura / Geass（除已批准的契约提交）。
3. 不更新 `current-note`（主线程 G2 除外，且须如实写"停在停点"）。
4. 保留本计划、三份 pre-freeze manifest、批 preimage 清单、审计 before 基线。

### 10.3 重启后验证（缺一即回退）

1. 主线程重读根 `AGENTS.md` + f37 两组四锚 + 本计划；记录"四锚已读"路径与时间。
2. 验证 **运行时加载** 的 Homura prompt hash = 冻结 hash（三份同文）；仅磁盘变化不算。
3. 校验 v2 契约版本/`$id`/schema hash 与冻结记录一致。
4. 重算 44 篇 + 源文件 manifest；与停点基线比对。
5. 复核 stale evidence（f31）处置结果。
6. 资源前置门：avail ≥6144MB；共享核/桥 owner 未变。
7. 任一不符 → `BLOCKED(rebaseline)`，出新 inventory 修订，不得用摘要续跑。

### 10.4 重启后分派

`B0（3 篇）→ 停 → 座签 → B1（44）→ 停 → 座签 → B2（48/59）→ 停 → 座签 → B3（86 legacy，仅审计，窗口另批）`。
每批之间必须整批通过、人类座签、更新 ledger；任一批失败即停，不回退到"半批通过"。

### 10.5 重基线

若 prompt/契约/源映射/资源任一漂移：停手、保留 partial 证据、出新 inventory 修订；不得在旧基线上继续写入。

---

## 十一、风险 / 回滚 / 失败回退

| 风险 | 触发信号 | 处置 / 回退 |
|---|---|---|
| 契约未批 | v2 未落 `public/` 或 Geass 拒 | 迁移不启动；B0/B1 降级为 v1 语义对账 + 关系 staging |
| prompt 未生效 | 运行时 hash ≠ 冻结 hash | 停手；恢复三份 pre-freeze 字节；再次重启 |
| 共享面冲突 | 需改 4096/8770 或他线在用 | 按 §4.15 协同；不单方重启；只在受控窗口部署 |
| hash/root/oracle 漂移 | 审计 before/after 差异未解释 | 整批回滚到 preimage；oracle 不自动 re-pin |
| 关系误推 | target 不存在/自指/环/来自 demo | 该条 `unresolved` 或拒绝；整批不得带入推断边 |
| 重复生成 | 同 source 出现第二条 claim | 按 stable claim id + generation 去重；重复即 FAIL |
| 权威升格 | header authority 高于源证据 | 拒绝；按源权威或 `none` |
| 资源不足 | avail <6144 / RSS 超限 | 降并发/串行/分片；不删墙；不合并证据 |
| 半批发布 | 部分文件成功 | 禁止；整批回滚，staging 保留 |
| 状态归一误用 | 用 UI/fold 结果反推 status | 拒绝；只认源文档显式状态 |

---

## 十二、任务台账（未启动 = 待回填，无任何 task_id）

| 节点 | 角色 | 类型 | 任务 ID | 交付 | 依赖 | 状态 |
|---|---|---|---|---|---|---|
| 主线程 | 集群根 / 调度 + G2 + 人类出口 | 主线程 | — | 波次调度、座签组织、`current-note` G2 | — | 待启动 |
| GL-CONTRACT | 中层 | general | 待回填 | v2 契约包 / 审计器 / prompt 草案 / 写者接口 | 无 | 待启动 |
| 契约叶 | 叶 | general | 待回填 | `anchor_header_v2` 草案 + s0601 包 | — | 待启动 |
| 审计叶 | 叶 | general | 待回填 | 独立审计生成器 + 44 基线 + 红先证 | 契约草案（可并行） | 待启动 |
| prompt 叶 | 叶 | general | 待回填 | prompt v2 staging + 三向 hash 预对账 | — | 待启动 |
| 写者接口叶 | 叶 | general | 待回填 | Homura Markdown 授权写者接口规格 + ACL 方案 | — | 待启动 |
| Geass | 治理 | Geass | 待回填 | v2/枚举落 `public/` + CHANGELOG | 人类裁决 | 待启动 |
| GL-DATA | 中层 | general | 待回填 | W1 全链 | W0 | 待启动 |
| 事件映射叶 / index 叶 / pending+closure 叶 / fold+push 叶 | 叶 | general | 待回填 | 各自实现 + fixture + 证据 | W0 契约 | 待启动 |
| GL-UI | 中层 | general | 待回填 | W2 | W1 稳定契约 | 待启动 |
| snapshot / 刷新 / 卷宗 / 关系 叶 | 叶 | general | 待回填 | UI 四闭环 | W1 | 待启动 |
| GL-TEST | 中层 | general | 待回填 | W3 机门 | W0/W1/W2 | 待启动 |
| GL-MIG | 中层 | general | 待回填 | B0–B3 包 + ledger | W0+W3+W4 | 待启动 |
| Homura | 治理 | Homura | 待回填 | B0/B1/B2 正式化（B3 仅审计） | 写者接口 + prompt 生效 | 待启动 |
| GL-VERIFY | 中层 | general | 待回填 | W6 验证 + 座签整理 | W5 | 待启动 |
| GN-004 | 独立观察 | GN-004 | 待回填 | 观察反馈（非闸门） | 各批包 | 按需 |

> 台账规则：每个 `task_id` 由拉起方从 task 工具结果逐字捕获并回填；无 ID 写"待回填"；禁止编造。

---

## 十三、交付顺序、立即三项与迁移前机器门

### 13.1 交付顺序

`W0（契约+生成器+prompt 草案+写者接口）` → `W1（事件→D2→pending/index→closure→fold/push）` → `W2（生产 UI）` → `W3（通道 A/B + 机门）` → `W4（prompt 冻结 + 停手）` → `[用户重启]` → `W5（B0→B1→B2→B3）` → `W6（独立验证 + 座签 + G2）`。

### 13.2 第一批可立即执行的 3 个动作（均不含迁移、互不写面冲突）

1. **独立审计生成器 v0**（审计叶）：只读解析当前 44 篇 + v1 schema，产出逐文档行、计数、root，与 `state44`/oracle 对照；做 RED/GREEN 红先证。这是 K8 的唯一解除路径，且不触碰任何受保护面。
2. **契约 v2 + `ChangeRecord.source` 决策包**（契约叶 → Geass 队列）：出 `anchor_header_v2` 草案、relations 定义、s0601 包、枚举扩值方案、影响面清单；提交待裁，**不写 `public/`**。
3. **Homura prompt v2 staging 草案 + 迁移写者接口设计**（prompt 叶 + 写者接口叶）：按第六节结构改写，落 staging 并做三向 hash 预对账；同时给出 Homura 可审计 Markdown 写者接口（工具/ACL 两方案对比与推荐）。

### 13.3 进入迁移前必须满足的机器门清单（缺一即"未进入迁移"）

- [ ] M1 **v2 契约**：`anchor_header_v2.schema.json` 经 s0601/Geass/人类落 `public/` + CHANGELOG；v1 未改；正/反 fixture 双通过/双拒绝。
- [ ] M2 **来源枚举**：`ChangeRecord.source` 的 Prokaryon 来源经批准并落 schema（或人类批准显式映射方案）。
- [ ] M3 **独立审计器**：不 import producer；当前 44 篇 PASS；RED 改一字节 → FAIL。
- [ ] M4 **基线一致**：44/44 `body_hash`；44/44 文档 SHA 对 `state44`；1 条证据漂移有 owner 处置记录。
- [ ] M5 **状态对账规则**：44/44 `asserted_status` 映射经人类 [V]；2 条生命周期差异（f37-homura-s-gun / popper-sword）单独裁定。
- [ ] M6 **世代语义**：`supersedes=self`→null 与 generation 策略经 [V]，不静默。
- [ ] M7 **H-14f**：`REVIEW_PACKAGE §五` 由人类填 ≥3 条。
- [ ] M8 **C-HSG-6**：86 id 集批准；44 非 legacy 显式排除。
- [ ] M9 **写者接口**：Homura 经授权接口写 staging/publication；非 Homura 写被拒；拒绝理由可行动。
- [ ] M10 **运行时身份**：bridge backend/strict/source 与 23336 实际一致；端口/owner 三源对账。
- [ ] M11 **D2 事件链**：真实 Prokaryon 形状 RED/GREEN fixture；成功写恰好 1 条、失败写 0 条、重放幂等；`wire_status` 三方对账。
- [ ] M12 **pending/index/closure/fold/push**：PendingCandidate append-only；CUI preflight 注入并 fail-closed；push 有非空真实叶；空资料不报"无锚点"。
- [ ] M13 **UI 生产数据**：snapshot IDs/`generated_at` 来自生产源；demo/real 分列；卷宗 live readback。
- [ ] M14 **测试**：通道 A + B 全绿；全部经 F40；红先证/自检/墙/清理证据齐备。
- [ ] M15 **prompt**：三份同文 hash 一致；重启后运行时加载 hash 验证通过。
- [ ] M16 **资源与协同**：avail ≥6144MB；共享核/桥未重启；跨线协同已通告。

---

## 十四、未闭合项（显式，不静默）

1. `anchor-header/v2` 与 `relations[]` **未批准、未落 public**（G-V2 / G-VER）。
2. `ChangeRecord.source` 扩枚举 **未批**（G-SOURCE）。
3. 独立审计生成器 **不存在**（K8）。
4. Homura Markdown 授权写者接口 **不存在**（K13）。
5. Homura prompt v2 **未改写、未冻结、未生效**（K14）。
6. Prokaryon→D2→pending/index→closure→fold/push **未接线**（K9）。
7. UI **仍读本地 H-14 快照**，真实关系 0、demo 10（K10）。
8. 桥身份 `backend=opencode/strict=false` **未对齐**（K11）。
9. 44/44 `asserted_status` 与源不一致、2 条生命周期差异、1 条证据 hash 漂移（K4/K5/K6）。
10. `supersedes/generation` 语义未定（K7）。
11. H-14f / C-HSG-6 / C-HSG-12 **未签**（K1–K3）。
12. 12 个新增 spec 目录的纳入范围 **未裁**（G-SCOPE）。
13. B1 全量 44 迁移 vs 保留 v1 的取舍 **未裁**（G-B1）。
14. `.eureka/agents/Homura/prompt.md` 写入授权 **未取**（G-PROMPT-EUREKA）。
15. 本计划 **无任何 task_id**；所有节点 `待启动`。

---

## 十五、Gate 登记（不向人类提问，除迁移停点）

| gate | 分叉 | 本计划建议 | 解除方 |
|---|---|---|---|
| G-V2 | 是否新增并行 v2 文件 | 新增文件 + 新 `$id` + 双读 | 人类 [V] + Geass |
| G-VER | v1→v2 的版本语义（MAJOR 格式 / family 记法） | header 格式 MAJOR，family 记"新增并行格式" | Geass 落盘定名 |
| G-RENAME | 是否全量改 `evidence/claim_type` | 不改；仅 UI 人话映射 | 人类 [V]（另批） |
| G-SOURCE | Prokaryon 事件如何进入 `ChangeRecord.source` | 新增 `prokaryon_tool` | 人类 [V] + Geass |
| G-SCOPE | 12 个新目录是否生成 claim | 全部登记；claim 逐目录 owner+[V] | 人类 [V] |
| G-B1 | 44 篇是否全量迁移 v2 | 先做 status 对账；格式迁移需显式 [V] | 人类 [V] |
| G-WRITER | Homura 如何写 Markdown 投影 | 专用授权写者工具（优先）/ ACL 精确扩列（备选） | 人类授权 + 模块 owner |
| G-PROMPT-EUREKA | `.eureka/agents/**` 写入 | 需单次授权；否则登记"三份未同文" | 人类单次授权 |
| G-H14F/C6/C12 | 三项人类门 | 不代签 | 人类 |

---

## 十六、引用

- 只读输入：`01_homura_contract_audit.md`、`02_prokaryon_hsg_wiring_audit.md`、`03_anchor_migration_inventory.md`。
- 四锚：`.trae/specs/f37-homura-s-gun/{spec,topology,tasks,checklist,note}.md`；`.trae/specs/f37-anchor-discovery/{spec,topology,tasks,checklist,note}.md`。
- 现状：`current-note.md`（只读，主线程 G2）。
- 契约：`public/schema/anchor/anchor_header.schema.json`、`change_record.schema.json`、`CHANGELOG.md`。
- 纪律：`AGENTS.md §4.5/§4.7/§4.10/§4.13/§4.14/§4.15/§4.16`、`rules-3`、`rules-6`、`rules-7-a/7-b`。
