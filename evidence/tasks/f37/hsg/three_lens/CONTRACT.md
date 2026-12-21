# 三镜组级契约（CONTRACT）

> 组级包：`f37/hsg/three_lens` ｜ 组级 owner：`three-lens-middle`（中层语义层）
> 性质：**组级冻结契约，非全局闭合**。T1/T2/T3 叶必须按本文件执行；不得自行改语义。
> 强制召回：本包所有节点已显式加载 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）；向下派发必须逐字携带召回块。

---

## 一、冻结语义（人类裁决，不得设计改向）

1. **几何**：保留原三圆三轨 `closed r=104 / open r=166 / unknown r=232`，中心标「本批」。三镜不是三张图，是同一画布上的三种**范围（lens）**。
2. **`active` 永久删除**：UI / model / producer 不出现 active 镜、active 过滤、active 计数、active label。`active` 只可作为待清理历史代码词；不得换名重生（`current` / `fixed` 一律删除，不得作为替代过滤保留）。
3. **唯一机械状态 = `status`**。`asserted_status` 只作散文/描述：可原样显示，不参与分类、不参与环位置、不参与计数。
4. **机械映射（逐字）**：
   - `closed` → 闭合环 `r=104`
   - `declared` / `reopened` → 未闭合环 `r=166`
   - `unverified` → 不可判定环 `r=232`
   - `archived` → 归档带（**不是第四环**，不进三环）
   - `active` 无任何语义
5. **archive = closed + archived**：
   - H14 30 篇 `closed` → 归档镜（同时仍在闭合环）
   - legacy 86 篇 `archived` → 全部归档（不论 `asserted_status` 为 4/8/74）
   - 归档镜 = **116**
6. **未闭合镜 = 19**：H14 14（13 `declared` + 1 `unverified`）+ F701 5（`declared`）。F701 5 是 document claims，无固定档。
7. **全局镜 = 135**；全局三环 = `closed 30 / open 18 / unknown 1`，归档带 `86`；合计 135。
8. **root = 全局 135 的一个 root**；三镜不生成各自 root，不生成 active root。
9. H14 44 只叫 **H14 task corpus 44**（30 归档 + 14 未闭合）；H14f 44 旧包仅作历史证据。
10. 不设固定档；F701 5 不单列固定镜。

---

## 二、语料与分类（冻结）

| corpus id | 根路径 | 篇数 | 分类来源 |
|---|---|---|---|
| `f701` | `.eureka/.anchors/specs/F701_eureka-prokaryon/*.md` | 5 | 无分类表：按 `claim_type` 机械映射（见下） |
| `legacy` | `test_reports/f37/hsg/new_standard/documents/*.md` | 86 | 无 family 表：`claim_type=closure` → `family=state`、`kind=closure`；其余按机械映射 |
| `h14` | `test_reports/f37/hsg/h14/documents/*.md` | 44 | `test_reports/f37/hsg/h14/b/classification.json`（`family` / `kind`） |

**family 机械映射（仅当无分类表时）**：`closure → state`；`craft → craft`；其余 → `other`。
**kind**：优先分类表 `kind`；否则等于 `claim_type`。
`FIXED.json`、非 `.md` 文件一律不扫描。

固定计数（必须逐项成立）：

| 指标 | 值 |
|---|---:|
| global documents / claims | **135 / 135** |
| by_status | `closed 30 / declared 18 / archived 86 / unverified 1` |
| rings（全局） | `closed 30 / open 18 / unknown 1` |
| archive band | **86**（legacy `archived`） |
| archive lens | **116**（closed 30 + archived 86） |
| unclosed lens | **19**（declared 18 + unverified 1） |
| corpus | `f701 5 / legacy 86 / h14 44` |

---

## 三、快照 schema（v3，冻结）

Producer 输出 schema 名：**`hsg-real-snapshot/v3`**。默认扫描 135。不得再默认 44。

顶层字段（add-only 于 v2，语义变更点见 §一）：

```json
{
  "schema": "hsg-real-snapshot/v3",
  "source": "header",
  "generated_at": "<ISO8601Z>",
  "scope": "f37/homura-s-gun+legacy+f701",
  "document_root": "multi-root:f701|legacy|h14",
  "corpora": [
    {"id": "f701", "root": ".eureka/.anchors/specs/F701_eureka-prokaryon", "documents": 5},
    {"id": "legacy", "root": "test_reports/f37/hsg/new_standard/documents", "documents": 86},
    {"id": "h14", "root": "test_reports/f37/hsg/h14/documents", "documents": 44}
  ],
  "producer": "modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py",
  "counts": {
    "documents": 135,
    "claims": 135,
    "by_status": {"closed": 30, "declared": 18, "archived": 86, "unverified": 1},
    "by_corpus": {"f701": 5, "legacy": 86, "h14": 44}
  },
  "lens": {
    "global": 135,
    "unclosed": 19,
    "archive": 116,
    "rings": {"closed": 30, "open": 18, "unknown": 1},
    "archive_band": 86
  },
  "root": "sha256:<64 hex>",
  "root_leaf_count": 135,
  "members": [ /* 见下 */ ],
  "relations": { /* 可选，沿用 v2 anchor-relation/v2；无则省略 */ },
  "provenance": { /* 见下 */ }
}
```

**members[] 每项（冻结字段）**：

```json
{
  "id": "<claim id>",
  "anchor_id": "<claim id>",
  "generation": 1,
  "subject": {"kind": "...", "id": "..."},
  "claim_type": "closure|evidence|custom|...",
  "family": "state|craft|other|<classification family>",
  "doc_kind": "closure|evidence|deferred|...",
  "status": "closed|declared|unverified|archived|reopened",
  "asserted_status": "<原样散文>",
  "authority": {"kind": "human|gn004|none", "actor": "..."},
  "evidence": [ {"kind": "...", "ref": "...", "hash": "..."} ],
  "asserted_at": "<ISO8601>",
  "document_ref": "<repo-relative path>",
  "corpus": "f701|legacy|h14",
  "lens": "closed|open|unknown|archived",
  "carrier": "header",
  "position_ok": true
}
```

- `lens` 由 `status` **唯一**推导：`closed→closed`、`declared|reopened→open`、`unverified→unknown`、`archived→archived`；其他 status 拒绝整轮（`STATUS_UNSUPPORTED`），不得猜测。
- **禁止**在 members / 顶层出现 `active` 字段、`active` 标签、`current` 过滤字段、`fixed` 字段。
- v3 **不再输出** `state` / `state_counts` / `clusters` / `views` / `settled`（这些旧字段依赖 active 支撑集或 asserted_status；三镜新路径不依赖它们）。UI 必须改为只消费 `members` / `lens` / `counts` / `root`。
- 旧 `hsg-real-snapshot/v2`（44）可作为回归 fixture 保留，但**新默认必须是 v3 / 135**。

**provenance（冻结口径）**：

```json
{
  "source": "anchor-header",
  "corpora": ["f701", "legacy", "h14"],
  "leaf_claim_payload": "full",
  "document_count": 135,
  "root_source": "core.merkle.merkle_root",
  "root_ordering": "anchor_id,generation",
  "root_covers": 135
}
```

> 禁止在 provenance / 顶层 / members 中出现任何以 `active` 命名的字段（含「墓碑」字段）；删除动作由「无该字段」本身表达，不得用 `active_*` 字段留痕。

---

## 四、root 契约（冻结）

- `root` = `core.merkle.merkle_root(sorted(all_135_leaves, key=(anchor_id, generation)))`。
- 必须覆盖 **135**（含 `archived`）；**不得**经 `active_leaves` / `select_leaves` / `fold_constellation` 的活跃集裁剪。
- 三镜不各自求 root；不得输出 `roots.global/unclosed/archive`。
- `root_leaf_count == 135` 必须硬校验；不等于 135 即整轮失败。
- `PRODUCER/root.json` 记录 `{root, leaf_count, ordering, corpora, members:[{anchor_id,generation,leaf_hash}]}`，不含任何 lens 子 root。

---

## 五、UI 契约（冻结）

页面：`modules/模块13_Homura-s-gun锚点契约/ui/constellation.html` + `ui/src/constellation.js` + `ui/src/real_model.js`。

1. **同一画布三镜切换**（lens，不是三张图）：`全局 135 / 未闭合 19 / 归档 116`。
   - 全局：三环 + 归档带（30 / 18 / 1 + 86）。
   - 未闭合：只显示 `open` / `unknown` 环（18 / 1），不显示闭合环与归档带。
   - 归档：只显示闭合环（30）+ 归档带（86）= 116；不显示 open/unknown 环。
2. **删除** `active` / `current` / `fixed` 全部过滤、计数、文案、DOM 属性；不得换名保留。
3. **保留 4 个 claim_type/family 视图**：`全局 / 状态锚点 / 工艺锚点 / 其他锚点`（`global/state/craft/other`）；视图计数按当前 lens 统计。
4. **节点坐标不重排**：同一 member 在同一环内的角度/半径由确定性规则固定；切换 lens/view 只改变显隐/强调，不改变坐标。
5. **归档带不是环**：作为外圈带（半径 > 232）呈现 86 个 archived 标记；不得画成第四圆轨；不得进入三环计数。
6. **状态展示**：环位置只由 `member.lens` 决定；`asserted_status` 只可原样出现在卷宗/提示文本，不得反推环。
7. 中心文案：「本批」；不得出现「活跃 44」「active」「current」「fixed」。
8. 允许保留旧 44 页面逻辑作为回归，但**页面默认数据 = 135 v3**。

---

## 六、写面与禁止面（全局）

**允许写**：

- `modules/模块13_Homura-s-gun锚点契约/**`（含 `ui/real_snapshot.py`、`ui/src/**`、`ui/constellation.html`、`ui/tests/**`、`ui/data/real_snapshot.json` 仅生成）
- `test_reports/f37/hsg/three_lens/**`
- `ui/react/**`（仅当 T2 明确需要；否则不动）

**禁止写**：

- `public/**`（发现契约变更只登记 s0601 候选，不写）
- `current-note.md`
- f37 `spec` / `tasks` / `checklist` / `topology`
- H14 / legacy / F701 **documents 正文**
- `.anchors/**`、root legacy 文档
- 不启动长期 dev/server/桥；不杀共享进程

**纪律**：测试经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`；单案 ≤120s、整轮 ≤300s、单步 ≤30s；资源门 `avail ≥ 6144MB`；`public/schema` 的 `active` 枚举清理只登记候选。

---

## 七、交付物（三镜目录）

```
test_reports/f37/hsg/three_lens/
  CONTRACT.md                  ← 本文件（middle 冻结）
  PRODUCER/REPORT.md
  PRODUCER/counts.json         ← §二 七项计数 + root
  PRODUCER/root.json
  UI/REPORT.md
  UI/shots/                    ← global / unclosed / archive 至少 3 张
  VERIFY/REPORT.md
  VERIFY/channel_a.json
  VERIFY/channel_b.json
  HUMAN_REVIEW.md
  OPEN_ITEMS.md
```

---

## 八、验收判据（T1/T2 叶必须逐项证明；T3 独立复算）

| # | 判据 | 证据 |
|---|---|---|
| A1 | global = 135 | `counts.json` + 独立重算 |
| A2 | archive lens = 116（closed 30 + archived 86） | 同上 |
| A3 | unclosed lens = 19（declared 18 + unverified 1） | 同上 |
| A4 | rings = 30 / 18 / 1 | 同上 |
| A5 | archive band = 86；legacy 不进三环 | 同上 + member.lens |
| A6 | root 覆盖 135，`root_leaf_count=135` | `root.json` |
| A7 | 新快照/UI 语义中无 `active` / `current` / `fixed` | grep + DOM 断言 |
| A8 | `asserted_status` 不参与分类/环/计数 | 代码审查 + 反事实用例 |
| A9 | 三镜切换 / 4 views / 坐标不重排 / 归档带非环 | DOM 断言 + 截图 |
| A10 | 旧 44 fixture 仅回归，默认 135 | producer 默认参数检查 |
| A11 | 红先证：新判据先能红后能绿 | redfirst 记录 |

`BLOCKED` / `UNDECIDABLE` 不得写成产品红/绿；不得以脚本 `rc` 代替产品结论。

---

## 九、组内调度与 task_id 台账（middle 维护）

| 节点 | 角色 | 写面 | 交付物 | task_id | 状态 |
|---|---|---|---|---|---|
| T1 producer | 叶 | `ui/real_snapshot.py`, `ui/data/real_snapshot.json`, `three_lens/PRODUCER/**`, `ui/tests/real_snapshot*.mjs` | 135 v3 快照 + counts/root | `ses_e07b799c6ffeAmpFU4poQNXQyv` | 已交付（PASS 12/12；RED 7/7） |
| T2 UI | 叶 | `ui/src/real_model.js`, `ui/src/constellation.js`, `ui/constellation.html`, `ui/serve.py`, `ui/README.md`, `ui/tests/**`, `three_lens/UI/**` | 三镜画布 + DOM 测试 + 截图 | `ses_e07b76c4fffe8hFfmf9t5hFbad` | 已交付（DOM 39/39；node 56/56 + 13/13；serve 17/17） |
| T3 verifier | 独立叶 | 只读 + `three_lens/VERIFY/**` | 通道 A/B 独立结论 | `ses_e0791894dffeUfdN3a3mE9b9dU` | 已交付（A 38/38；B 35/35） |
| T4 scribe | 报告整合叶 | `three_lens/HUMAN_REVIEW.md`, `OPEN_ITEMS.md` | 人类包 | `ses_e07882845ffem3ag3NpXyqFEPm` | 已交付（11 项 OI） |

> 组级整合结论：A1–A11 机器判据成立；人类签收与全局闭合未发生（见 `HUMAN_REVIEW.md` / `OPEN_ITEMS.md`）。

> T1 / T2 可并行：共享 schema 已在本文件冻结；T2 先按契约接线，T1 落地 producer。T3 必须在 T1/T2 完成后独立启动，不得由 T1/T2 自审。

---

## 十、2026-12-10 刷新解耦（人类指令）

> 性质：**append-only 追加**；§一 / §二 的冻结表**保持原样**，仅作为 2026-11-20 批次的历史证据，**不再是 live 刷新的拒绝条件**。

1. **人类原话要点**（2026-12-10）：「答：锚点星座应该是扫所有的机械头，最终召回到 ui 上显现。为什么锚点更新会跟 F701 挂钩？」⇒ 刷新 = 对机械头的**实时重扫与投影**，不得以时点计数（含 F701 5 篇）作拒绝条件。
2. **live 路径解耦**：`ui/real_snapshot.py` 删除全部时点计数硬校验（`EXPECTED_FULL` / `EXPECTED_CORPUS_DOCUMENTS` 及 documents / archive / unclosed / rings / archive_band / by_status / by_corpus 断言、`main()` 的 `documents == 135` 断言）。顶层 `counts` / `lens` / `corpora[].documents` 全部由本次扫描推导。
3. **保留的结构不变量**（任何一条不满足仍整轮拒绝）：每个 `.md` 必须是合法顶部唯一 `anchor-header`；`status→lens` 机械映射（不支持 status → `STATUS_UNSUPPORTED`）；`lens` 块 == 成员重算；`root_leaf_count == len(members)` 且 root 由全部成员重算；duplicate `(anchor_id,generation)` → `DUPLICATE_IDENTITY`；legacy `archived` 不进三环（始终归档带）；relations 块存在且已捕获（`EXPECTED_H14_S3A_RELATIONS` 保留，h14 语料冻结）；禁止 `active/current/fixed` 字段名；h14 分类表缺失 → `CLASSIFICATION_MISSING`。
4. **扫描集合不变**：仍 = 三个 canonical 语料根（`f701` / `legacy` / `h14`，唯一无重复 id 的机械头集合）；`test_reports/f37/hsg/migration_v2`(96) 与 `full_authorization`(10) 是迁移/夹具副本、有重复 id，**继续排除**。
5. **2026-12-10 实测**（F701 `note.md` / `tasks.md` 于 2026-11-24 program-level `closed`）：documents `135 = f701 5 / legacy 86 / h14 44`；by_status `closed 32 / declared 16 / archived 86 / unverified 1`；rings `closed 32 / open 16 / unknown 1`；archive lens `118`；unclosed lens `17`；archive band `86`；root = `sha256:75411d93f9cd48307d0b36c06c3221496a78537546b5ac402c36ae780d8354e1`（root_leaf_count 135）。
6. **§一 / §二 原文仍为 2026-11-20 批次证据**；其中 30/18/1+86、116、19 等数值**不再作为 live 刷新门**，仅供历史对账。
