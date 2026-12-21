# F37 · Homura-s-gun（HSG）UI 只读诊断

> **审计日期**：2026-10-31。**性质**：只读 UX/UI 诊断；未改任何代码、`public/`、`.anchors/`、共享核/桥；未启动 dev、未跑 live；本文件是唯一写面。
> **证据基线**：`test_reports/f37/hsg/h13/d/`（产品 dev 7 张截图 + `REPORT.md` + `product_dev_archive.json`）、`test_reports/f37/hsg/h13/c/live_snapshot.json`（archive 86 真实快照）、`modules/模块13_Homura-s-gun锚点契约/ui/react/src/**`、`test_reports/f37/hsg/h13/a/archive_dom.{json,html}`。
> **结论边界**：这是产品设计诊断，不是 W6/F37 闭合判定；不替代 GN-004 与人类签收。截图来自 2026-10-31 的 archive 只读投影（active=0），live 五视图未验证。

---

## 〇、结论：是“视图语义没构思好”，不是“治理逻辑算错了”

**一句话**：当前画面回答了“这里有 86 个归档锚点”，但没有回答“这 86 个里哪些不可信、哪些未闭合、谁负责、该先看哪一个”。

| 判断 | 结论 |
|---|---|
| 治理/数据逻辑 | **没有发现算错**。`archive.total=86`、`status_counts=74/8/4`、`buckets=62/12/12`、`archive.root` 与 claims 一致；数据是诚实的。 |
| 视图语义（H-08/H-09 投影契约） | **主要缺陷**。`ViewGraph` 把“claim”降级成无差异节点；真正有差异的 `asserted_status` / `bucket` / `authority` / `claim_type` / `source_file` / 时间只存在于 `archive.claims` 与 `archive.clusters`，**从未进入 UI**。五视图只是同一 86 节点集的五种几何。 |
| UI 构思与执行（H-13a） | **次要但致命**。固定 1000×620 画布、标签塞进 17px 圆点、无聚合/LOD、默认详情 6 个“—”、HUD 重叠、重复 6~7 次“归档”。这些把“语义缺失”放大成“完全不可读”。 |
| 责任切分 | 约 **60% 视图语义/数据契约（回 H-08/H-09）**，约 **40% 纯 UI（可立即改）**；但“5 秒首屏失败”是 **100% 产品设计问题**。 |
| 建议顺序 | **先补视图契约与信息架构，再谈视觉换皮**；不要先做“更好看的星空”。现有数据已足够支撑“状态/桶/证据覆盖/责任”四类聚合，可先做无数据变更的 UI 原型。 |

---

## 一、默认画面：人类第一眼看到什么（5 秒诊断）

截图：`test_reports/f37/hsg/h13/d/shots/product-archive-default-86.png`

| 5 秒问题 | 当前答案 | 判定 |
|---|---|---|
| **这是什么？** | 顶部写 “Homura-s-gun 宝石星座 / ARCHIVE / 归档（非活跃）· 86”，画面是一颗中心金色圆 + 86 个同色小圆 + 8 条辐条。能猜到“一个簇里有 86 个归档锚点”，但看不到 scope=`f37/b7`、claim_type=`closure`、authority=`none` 的明确陈述。 | **勉强，不完全** |
| **有没有问题？** | **无法回答**。86 个全是同一种 amber，没有颜色键；`status_counts=74 当前不可判定 / 8 未闭合 / 4 已闭合` 与 `bucket=62 placeholder / 12 open / 12 unbacked` 在画面上**一个字都没有**。底部只写“活跃 0 · 归档 86 · 总 86”。 | **失败** |
| **我该看哪？** | **无法回答**。没有异常排序、没有“先看这 3 个”、没有未闭合清单；86 个节点视觉上等价，点哪个都一样；五个 tab 也不改变“看哪”的答案。 | **失败** |

**根因不是“信息太少”，而是“有信息但没被组织成问题”**：快照里有 3 种断言状态、3 种 bucket、1 个作用域、1 个 owner、86 条证据、86 个 source_file，全部没有出现在首屏。首屏只组织了“节点数量”。

---

## 二、86 个同质宝石 / 86 行叠扇 / 173 条边，编码了什么语义

### 2.1 实际数据：除 id/label 外，86 个 anchor 完全同质

代表节点（`test_reports/f37/hsg/h13/c/live_snapshot.json:1505-1519`）：

```json
"id": "anchor:E28:r2:webfetch-repro@1",
"kind": "anchor",
"label": "E28:r2:webfetch-repro",
"labels": ["closure", "legacy", "none"],
"color": "warn",
"impact": 1,
"brightness": 1.0,
"pulse": false,
"owner": "none:none",
"timestamp": "2026-10-30T09:40:27+08:00",
"state": null
```

全量核对结果（86 个 anchor）：

| 视觉通道 | 绑定字段 | 数据取值 | 结果 |
|---|---|---|---|
| 颜色 | `color` | **86/86 = `warn`** | 全 amber，无区分 |
| 大小 | `impact` | **86/86 = 1** | 全 17.4px（`r=7+1×1.7`） |
| 亮度 | `brightness` | **86/86 = 1.0** | 全不透明 |
| 脉冲 | `pulse` | **86/86 = false** | 无变化信号 |
| 虚线 | `dashed` | 0 条 | 无缺失/过期信号 |
| 标签 | `labels` | **86/86 = `closure/legacy/none`** | 无法区分 claim_type / authority |
| owner | `owner` | **86/86 = `none:none`** | 单一 owner |
| 时间 | `timestamp` | **86/86 = `2026-10-30T09:40:27+08:00`** | 同一时刻 |
| 状态 | `state` | **86/86 = null** | 无状态 |

**结论**：这 86 个宝石编码的事实只有一条——“它们同属 `f37/b7::closure`，且都被标成 warn”。其余视觉通道全是常数。这不是“人类看不懂”，是**视觉通道里没有信息**。

### 2.2 真正有差异的维度被留在 archive 层，没有进入图

`live_snapshot.json:229-255`：

| 维度 | 真实取值 | 图节点里有吗 | UI 里有吗 |
|---|---|---|---|
| `asserted_status` | 当前不可判定 **74** / 未闭合 **8** / 已闭合 **4** | ❌ | ❌ |
| `bucket` | legacy_placeholder **62** / legacy_open **12** / legacy_unbacked **12** | ❌ | ❌ |
| `claim_type` | closure 86 | 只在 labels（不可读） | ❌ |
| `scope` | f37/b7 86 | 只在 cluster label | 部分（`f37/b7::closure`） |
| `authority` | none 86 | labels 里一个 `none` 字符串 | 作为中性 chip，未当作结论 |
| `evidence` | 86/86 存在，无缺失/过期 | evidence 视图有 86 节点 | 无覆盖率摘要 |
| `source_file` / `generation` | 每 claim 不同 / 全 1 | ❌ | ❌ |
| 时间 | 86 个同一秒（导入时刻） | 时间视图使用 | 被画成时间轴 |

**这解释了“173 条边”**：证据视图 173 节点 = 86 anchor + 86 evidence + 1 cluster；172 条边 = 86 `part_of` + 86 `evidences`，且 86 条证据全部存在、全部未过期。也就是说“173”不是 173 个洞察，而是 **86×2+1 的拓扑普查**。责任视图 173 边 = 87 `owned_by` + 86 `part_of`，全部指向同一个 `none:none`。时间视图 171 边 = 86 `part_of` + 85 条 `at_time`，而 86 个时间戳完全相同——`at_time` 链是**人为顺序**，不是真实先后。

### 2.3 标签为什么不可读（可算出来）

- anchor 标记：`r = 7 + min(1,12)×1.7 = 8.7`，直径 **17.4px**（`scene.ts:253`；DOM 内联样式实测 `width: 17.4px`）。
- 标签在标记内部：`NodeLabel` 10px 字号 + 左右各 5px padding（`HsgStage.tsx:427-439`），可用宽度约 **7.4px** → 只能显示 1 个字符，所以截图全是 `f...`。
- cluster：`r=27.4`，宽 `27.4×2.4=65.8px`；`f37/b7::closure` 约 82px → 被 ellipsis 成 `f37/b7:clo...`。
- task 视图：卡片高 26px，86 个 anchor 同处第 0 层，在 620px 高内均匀分布 → 行距 `(620-112)/85 ≈ 5.98px`，**重叠约 20px**，形成“86 行叠扇”；cluster 在第 1 层（x=500），scope 在第 2 层（x=944，通常被裁掉）。
- responsibility 视图：87 个同组节点放在 `x=944`（`layout.ts:355-358`），纵向间距同样约 5.9px；画布实际宽度不足时整列被裁掉，只剩边。

### 2.4 一个关键的“假结构”

星座的 8 条辐条不是数据里的 8 个分组，而是布局常数（`layout.ts:155-158`）：

```ts
const radius = 64 + 26 * Math.floor(index / 8)
const angle = -Math.PI/2 + (index * 2 * Math.PI) / Math.max(1, Math.min(total, 8))
```

`Math.min(total, 8)` 把 86 个节点强制压在 **8 个角度**上。人类会把“8 条臂”读成 8 类结构，但数据里没有这个分类。**这是最危险的视觉误导：它让一个没有结构的数据看起来有结构。**

---

## 三、五视图：是“换布局”还是“换问题”

| 视图 | 它声称回答什么（`state.ts:23-29`） | 实际回答了什么 | 本数据集的方差 | 判定 |
|---|---|---|---|---|
| 星座 | “簇=星团 · 锚点=宝石” | 1 个簇 + 86 个成员；8 条布局伪臂 | 0（全同质） | **换布局，没换问题** |
| 任务 | “范围 DAG / roll-up · 分层” | 只有 `part_of`（+1 条 `refines`），所有 anchor 在同一层；“任务 DAG”名不副实 | 0（无 depends_on/状态/顺序） | **换布局；命名误导** |
| 证据 | “锚点—证据双栏 · 虚线=缺失/过期” | 86 条 anchor 一对一到 86 条 evidence，全部存在、全部未过期 → 唯一结论是“覆盖率 86/86” | 0（无缺失/过期） | **有一点点新问题，但被 173 个点淹没** |
| 时间 | “时间轴 + 回滚纪元” | 86 个同一时间戳被均匀铺开；85 条 `at_time` 制造假顺序 | 0（无时间序） | **制造了不存在的问题** |
| 责任 | “owner/authority 分组 · 冲突高亮” | 87 个节点同属 `none:none`；authority 全是 none；无冲突 | 0（单一 owner） | **只该输出一句结论，却画了 88 个点** |

**共同问题**：
1. 五个视图共享同一个 86 anchor 集合（id 完全相同），所谓差异主要是**脚手架节点不同**（scope / evidence / owner）和几何不同，不是**分析单位**不同。
2. tab 徽标用 `graph.node_count`（`scene.ts:193-205`、`Hud.tsx:131-134`），显示 87/88/173/87/88。人类会读成“证据视图问题最多”，实际是同一批数据 + 86 个证据节点。
3. **切换视图会清空选中与轨迹**（`state.ts:80-83`），所以不能“把同一个锚点切到证据视图看证明”；跨视图对比能力为零。
4. 每个视图都没有“结论句”。正确的五视图应该各自输出一句可判定的话，例如：
   - 星座/任务：“1 个闭合簇，86 个成员，无异常子群。”
   - 证据：“证据覆盖 86/86，0 缺失，0 过期。”
   - 时间：“86 条均为 2026-10-30 09:40 批量导入；无更晚变更。”
   - 责任：“86 条全部 authority=none，owner=none:none；这是唯一责任缺口。”
   现在五句都没有。

---

## 四、为什么“远 / 中 / 近”手动挡是错的

**手动挡把“视图过滤”伪装成“语义缩放”**：

- `far` = 顶层对象；`mid` = 顶层 + 热/异常/冲突/回滚；`near` = 一个焦点 + 直接邻居（`scene.ts:141-176`）。这不是聚合/展开，是**硬过滤**。
- 归档模式直接把 far/mid 都改成“全量”（`scene.ts:547-551`），所以**两个按钮是死的**，画面完全一样。
- `near` 在没有选中时**自动取第一个 anchor**（`scene.ts:127-133`），用户按“近”会莫名选中 `E28:r2:webfetch-repro`。
- `near` 丢掉上下文：只剩一个节点 + 邻居，看不到“它在 86 个里的位置”。
- 切视图/下钻都会改 zoom 或清空选择（`state.ts:80-83,129-141`），三档与选择状态互相打架。

**应替代为**：
1. **总览 = 聚合**（簇/状态/桶/owner 的计数与占比），不铺实例；
2. **选择 = 焦点 + 上下文**（选中节点保留，祖先折叠成带计数的 chip，兄弟汇总为“其他 84 个”，相关证据/owner 作为邻接节点展开）；
3. **相机缩放**（连续 zoom/pan + 自动 fit），不是三档模式；
4. **固定上下文条**（“你在 f37/b7 · 86 成员 · 8 未闭合”），任何层级都不丢；
5. **面包屑 + 返回聚合**，不是“全部/返回/0”三个含义重叠的按钮。

人类不应该先猜“答案在哪一档”。

---

## 五、右侧详情、底部状态行、顶部按钮、刷新/关闭、badge

| 元素 | 现状 | 问题 | 可行动吗 |
|---|---|---|---|
| 右侧详情默认态 | “未选择节点” + state/claim/evidence/root/owner 全是 “—” + 一段缩放说明（`DetailPanel.tsx:23-33,67`） | 占 300px 黄金位置，零信息；说明文字与 toolbar 的 zoom 提示重复 | ❌ |
| 右侧详情选中态 | 显示 label/kind/state/claim/evidence/root/owner/at/labels/members（detail 截图） | **缺** `asserted_status`、`bucket`、`claim_type`、`scope`、`generation`、`source_file`、`evidence_hash`；`state=null` 时写“无状态字段”，但 claim 实际有 `asserted_status`（`live_snapshot.json:266-267`）——这是错误陈述；根/路径是死文本，不可复制/打开 | ❌（只能看） |
| 底部状态行 | “活跃 0 · 归档 86 · 总 86 · 归档（非活跃）·86 · root … · 无活跃锚点/归档 86 · 预算 128 · 已省略 0 · 全部对象已展开 · 图例 · 可见 87/87 节点 · 86 边” | 1443px 截图下**文字重叠**（`Hud.tsx:527-573` 固定 40px、StatusText 未设 `nowrap`）；`REPORT.md:145` 也记录该 P2；绝大多数是调试信息 | ❌ |
| 顶部按钮 | 刷新 / × / 5 个视图 tab / 全部 / 返回 / 远中近 | 40px 内 9+ 控件，层级扁平；“全部”“返回”“0”三个重置语义重叠；视图 tab 同时承担“问题入口”和“布局选择”，语义混杂 | 部分 |
| 刷新 | 重新调用 loader；默认 loader 返回 bundled 常量（`snapshot.ts:212-217`、`HsgOverlay.tsx:199`） | **“刷新”不会取到新数据**（除非重建 dist），却给人类“实时”暗示 | ❌（误导） |
| 关闭 | X + Esc，焦点归还（已验证） | 一致、可用 | ✅ |
| badge / 归档标识 | `ARCHIVE` + “归档（非活跃）·86”（顶部/底部/banner）+ `ARCHIVED · 非活跃（只读）`（水印）+ `archived · 非活跃（只读）`（详情）+ “无活跃锚点/归档 86” | 同义状态 **6~7 处**；中英混排；噪声盖过真正信号 | ❌ |

**一致性判断**：视觉控件（圆角、边框、按钮）基本一致；**语义一致性失败**——同一个“归档”被重复表达 6~7 次，而“74 不可判定 / 8 未闭合 / 12 open / 12 unbacked”一次都没有。**噪声很多，可行动作是零。**

---

## 六、视觉语言：与 Cherry / 集群树不一致，且是典型“AI 星空”

| 体系 | 表面 | 主色 | 圆角 | 阴影/光效 |
|---|---|---|---|---|
| Cherry 基底（`cherry-studio-v1.9/.../color.css:24`、`container.css:7`） | 中性黑/白，token 化 | `#00b96b` 绿 | 8~10px | 无霓虹 |
| 模块12 集群树（`CubeNode.tsx` `G4_TOKENS`） | 沙色材料 `#F3ECDF / #E8DDCA`，ink `#3B352B`，line `rgba(90,74,52,.17)` | amber `#B4762F` | 7px | 平面、低阴影 |
| HSG（`theme.ts:5-23`、`HsgOverlay.tsx:335-340`、`HsgStage.tsx:251-263,328-338`） | 深海军蓝 `#070b18/#0d1428` + 紫蓝径向渐变 + 星点 | `#8ab4ff` 蓝、`#6d28d9` 紫、`#fbbf24` amber | 16px（stage）/14px（panel）/999px（pill） | 发光宝石、drop-shadow、脉冲 |

**HSG 是第三套视觉语言**，既不是 Cherry 的中性绿，也不是模块12 的沙色材料。它命中的“AI 星空”套路：

1. 深蓝紫径向渐变背景（HsgOverlay）；
2. 随机星点纹理（HsgStage `::before`）；
3. 发光圆球 + 高光（`radial-gradient` + `box-shadow`）；
4. 渐变胶囊 tab；
5. “宝石/星座”隐喻；
6. 几乎全部元素都有 glow。

**最严重的不是审美，而是隐喻反噬结构**：把 claim 画成“宝石”，就要求标记是 17px 圆；把标签塞进圆里，就必然只能显示 1 个字。**视觉隐喻决定了信息容量，而不是信息需求决定标记形态。** 重设计必须允许“标签在标记外 + 引导线”，或者干脆不用点标记。

---

## 七、信息架构缺了什么（人类真正要的六类信息）

| 人类需要 | 现在有什么 | 缺什么 |
|---|---|---|
| **安全 / 风险** | 全 amber、无解释 | 74 “当前不可判定”、12 `legacy_unbacked`、12 `legacy_open` 的风险陈述；“哪些不能被信任” |
| **可信** | root 哈希、evidence 路径 | “证据覆盖 86/86、hash 一致性、root 与 archive 一致”的**结论**，不是原始哈希；authority=none 应作为可信度降级 |
| **待处理** | 无 | 未闭合 8、unbacked 12 的队列；下一步动作；owner 缺口；是否可正式化 |
| **关联** | cluster→members；anchor→claim/evidence | owner→anchors、evidence→anchor、scope→claims、跨簇关系；当前 owner/evidence 视图都断链 |
| **来源** | 一个 evidence 路径 | `source_file`、`generation`、ledger `seq`/事件、producer/provenance、导入批次 |
| **变化** | `seq`、generated_at | 与上一快照的 diff；新增/闭合/回滚；为什么这次 seq 是 10161；哪些状态变了 |

**IA 的核心错位**：当前 IA 以“图/节点”为一级对象，人类以“判断/动作”为一级对象。应该反过来：**先给判断，再给图作为证据**。

---

## 八、下钻路径：从哪里断

**现在能走通的一条**：cluster → 详情 members（`scene.ts:288-298` 只认 `part_of`）→ anchor → claim/evidence/root 文本。这是唯一完整链路。

**断点**：

| 入口 | 期望到达 | 现状 | 证据 |
|---|---|---|---|
| status（74/8/4） | 状态清单 → anchor | **不存在**；节点无 status，详情无 asserted_status | `types.ts:27-41`；`DetailPanel.tsx:27-46` |
| owner（none:none） | 该 owner 的 86 个 anchor | 详情 members 为空（owner 使用 `owned_by`，`memberLabels` 只认 `part_of`） | `scene.ts:288-298`；responsibility 边为 `owned_by` |
| evidence 节点 | ref/hash/kind → 打开证据文件 | `attributes` 已放进 `SceneDetail`（`scene.ts:343`），但 `DetailPanel` **完全不渲染** | `scene.ts:343` vs `DetailPanel.tsx:14-69` |
| time 节点 | 该时刻的事件/账本 | 只显示 `at`；无 `events.jsonl` 入口；85 条 `at_time` 是假顺序 | `live_snapshot.json` time 视图；`layout.ts:303-331` |
| anchor → 原文/事件 | `.anchors/<file>`、ledger 行 | 路径是死文本，不可复制/打开；`source_file` 未显示 | `DetailPanel.tsx:39,45` |
| 证据缺失/过期 | 缺失清单 | 本数据无此方差；图例承诺了但无实现 | `Hud.tsx:266-280` |

**目标链路（设计约束）**：状态/桶 → 清单 → claim → 卷宗（状态/桶/authority/scope/time/evidence hash/source）→ 打开 `.anchors` 文件 → 查看 ledger 事件 → 返回同一定位。现在这条链只完成了中间两跳。

---

## 九、逻辑 vs UI：哪些回 H-08/H-09，哪些是纯 UI

| 缺陷 | 归属 | 理由 |
|---|---|---|
| 节点不携带 `asserted_status` / `bucket` / `authority` / `claim_type` / `scope` / `generation` / per-claim 时间 | **H-08/H-09 视图投影契约** | 数据在 `archive.claims`，但 `HsgGraphNode`（`types.ts:27-41`）没有字段；UI 无法凭空区分 |
| 五视图没有“问题/聚合”定义，只有 node/edge 集合 | **H-09 视图语义** | `ViewGraph` 只描述拓扑；`HsgViewGraph` 无 question/aggregation/结论字段（`types.ts:51-67`） |
| 时间视图使用同一导入时间 + `at_time` 链 | **H-08/H-09**（需区分 created/asserted/imported） | 数据本身只有一个时间戳；UI 只是忠实地画了它 |
| `push` 只服务 active；archive 无摘要卡 | **H-09 信号契约** | archive 有 `status_counts/bucket_counts`，但没有对应的 PushCard/Summary 契约 |
| `archive.clusters` / `archive.claims` 除校验外完全未被消费 | **契约→UI 接线** | `snapshot.ts` 只用它们做断言；`scene.ts` 只读 `archive.total/root` 和 `views` |
| 固定 1000×620 画布、SVG 拉伸而节点不拉伸 | **纯 UI** | `HsgOverlay.tsx:57-58`、`HsgStage.tsx:114-118,144-151` |
| 标签塞进 17px 圆点 | **纯 UI（隐喻选择）** | `HsgStage.tsx:210-233,427-439` |
| 无聚合、无自动 LOD、手动远中近 | **纯 UI** | `scene.ts:141-176,547-551`；`state.ts:90-107` |
| 默认详情空态、字段缺失、死路径 | **纯 UI + 详情契约** | `DetailPanel.tsx:23-46`；`SceneDetail` 可扩展 |
| HUD 重叠、归档重复 6~7 次、tab 显示节点数 | **纯 UI** | `Hud.tsx:131-134,192-247,527-573` |
| 视觉语言与 Cherry/模块12 不一致 | **纯 UI（设计系统）** | `theme.ts:5-23` 等 |

**判定**：**不是“系统逻辑有问题”**——治理计算、归档语义、root 链都没有被证伪。**是“视图没有把治理语义翻译成人类问题”**；UI 又在执行层把这种缺失变成了不可读。先修 H-08/H-09 的“视图 = 问题 + 聚合 + 可下钻证据”，再让 UI 遵循；否则三个样张只会做出三套更漂亮的星空。

---

## 十、问题登记（P0 / P1 / P2）

### P0-1 画布与视口失配：节点被裁掉，边却还在

- **证据**：`product-archive-view-responsibility.png` 中 DOM 有 88 个节点，画面上**看不到 86 个 anchor**，只剩从左侧收束的扇形边；`product-archive-default-86.png` 星座右臂在画布边缘被切断；`product-archive-view-evidence.png` 右侧证据列缺失。代码：`HsgOverlay.tsx:57-58` 固定 `1000×620`；`HsgStage.tsx:114-118` SVG `viewBox 0 0 1000 620` + `preserveAspectRatio="none"`；`HsgStage.tsx:144-151` 节点用绝对 px；`HsgStage.tsx:243` `overflow:hidden`；`layout.ts:355-358` 把 87 个同组节点放在 `x=944`。截图反推：详情栏固定 300 CSS 在图中约 450px → CSS 视口约 960×600，画布约 620 CSS 宽，场景坐标却按 1000 宽算。
- **人类影响**：责任视图、证据右列、星座右臂事实上不可见；用户会得出“这里没有数据/只有几条线”的错误结论。更严重的是：现有验证只数 DOM 节点（`REPORT.md:132-135`、`selfcheck.json`），所以“88/173 节点通过”与“画面上没有节点”同时成立——**验收口径是 presence，不是 visibility**。
- **设计约束**：DC-9、DC-10；验收必须用 bounding box / 像素可见性，不得再以 DOM 计数代替。

### P0-2 分析单位错位：86 个节点携带零个可区分维度

- **证据**：`live_snapshot.json:1505-1519`（86 个 anchor 的 color/impact/brightness/owner/timestamp/labels/state 全部相同）；真正有差异的 `status_counts=74/8/4`、`bucket=62/12/12` 只在 `:229-255` 的 archive 层；`scene.ts:233-267` 只把 color/impact/brightness/labels 映射到视觉；`DetailPanel.tsx:27-46` 不显示 asserted_status/bucket；`types.ts:27-41` 的节点模型没有 status 字段。
- **人类影响**：无法区分 status / claim_type / authority / evidence / scope / time / owner；最关键的 74 个“当前不可判定”完全不可见；86 个点只是“86 个 id”的视觉噪声。
- **设计约束**：DC-2、DC-3、DC-8；此条必须回 H-08/H-09 补节点/视图契约，UI 单方无法补全。

### P0-3 首屏不回答任何决策问题

- **证据**：`product-archive-default-86.png`；`DetailPanel.tsx:23-33` 默认 6 个“—”；`HsgOverlay.tsx:282-283` 归档时直接隐藏 push 卡；`Hud.tsx:192-227` 只显示 active/archived/total；`archive.status_counts` 没有任何 UI 出口。
- **人类影响**：5 秒内答不出“是什么/有没有问题/先看哪”；最重要的 8 未闭合、12 open、12 unbacked 无入口；打开即迷失。
- **设计约束**：DC-1、DC-7。

### P0-4 标签在构造上不可读

- **证据**：`archive_dom.html` 节点内联样式 `width: 17.4px`（anchor）/`65.76px`（cluster）；`HsgStage.tsx:210-233` 决定尺寸；`HsgStage.tsx:427-439` 标签在标记内、10px 字号、左右各 5px padding、`overflow:hidden`；截图中所有 anchor 只剩 `f...`，cluster 被截成 `f37/b7:clo...`。
- **人类影响**：无法识别任何节点；只能逐个 hover 读 tooltip；86 个的识别成本不可接受；详情标题成为唯一可靠标签来源。
- **设计约束**：DC-4。

### P1-1 五视图 = 同一节点集的五种几何，不是五个问题

- **证据**：`product-archive-view-{constellation,task,evidence,time,responsibility}.png`；五个视图的 anchor id 完全相同；`layout.ts:378-392` 只切换布局；`state.ts:23-29` 的 hint 只描述几何；`Hud.tsx:131-134` 用 `node_count` 当 tab 徽标（87/88/173）。
- **人类影响**：87/88/173 让人误以为数据量不同；切换后 `setView` 清空 `selectedId/trail`（`state.ts:80-83`），无法把同一锚点切到证据视图对照；每次切换都是重新开始。
- **设计约束**：DC-5。

### P1-2 手动“远/中/近”是模式税

- **证据**：`scene.ts:547-551` 归档时 far/mid 都返回全量；`state.ts:90-107`；`scene.ts:127-133` near 无选中时自动取第一个 anchor；`state.ts:129-141` 下钻直接改 zoom；截图里“远/中”在归档下同画面。
- **人类影响**：用户必须猜“答案在哪一档”；按“近”会莫名选中某条；近景丢上下文；三档与选择/视图切换互相覆盖。
- **设计约束**：DC-6。

### P1-3 时间视图制造了不存在的时间序

- **证据**：`live_snapshot.json` time 视图 87 个节点的 `timestamp` 全是 `2026-10-30T09:40:27+08:00`；time 视图却有 85 条 `at_time` 边；`layout.ts:303-331` 按同一时间排序后均匀铺开；`product-archive-view-time.png` 是一条密集金色条带，无日期轴/刻度/分组。
- **人类影响**：看起来像有先后顺序，实际是同一导入时刻；人类会误读演化/因果；无法回答“最近改了什么”。
- **设计约束**：DC-3、DC-8；需要 H-08/H-09 区分 `created_at / asserted_at / imported_at`，UI 应在只有导入时间时显示“同一批次导入”而不是时间轴。

### P1-4 HUD 重叠与“归档”重复

- **证据**：`product-archive-default-86.png` / `product-archive-detail-anchor.png` 底部状态行叠在图例上；`REPORT.md:145` 也记录；`Hud.tsx:527-573` 固定 40px、StatusText 未设 `nowrap`；归档状态出现在 SourceBadge、顶部 ArchiveLabel、Banner、Stage 水印、Detail chip、底部 ArchiveLabel、底部 no-active，共 6~7 处（`HsgOverlay.tsx:268-276`、`HsgStage.tsx:189-193`、`DetailPanel.tsx:20-22`）。
- **人类影响**：底部信息不可读；“归档”噪声盖过“74 不可判定/8 未闭合”；界面像调试 HUD，不像产品。
- **设计约束**：DC-10。

### P1-5 详情卡默认空、选中后仍缺关键字段

- **证据**：`DetailPanel.tsx:23-46,67`；默认态 6 个“—”；选中态有 claim/evidence/root/owner/at/labels/members，但没有 `asserted_status`、`bucket`、`claim_type`、`scope`、`generation`、`source_file`、`evidence_hash`；anchor 的 `state=null` 时显示“无状态字段”，而对应 claim 实际有 `asserted_status=当前不可判定`（`live_snapshot.json:266-267`）。
- **人类影响**：详情卡是“证明字段陈列”，不是“案件卷宗”；看完仍不知道可信度、归属、下一步；“无状态字段”是错误陈述；长哈希/路径不可操作。
- **设计约束**：DC-7。

### P1-6 下钻链在 owner/evidence/time/status 处断开

- **证据**：`scene.ts:288-298` 只按 `part_of` 计算 members；responsibility 的边是 `owned_by`，点 owner 无成员；`scene.ts:343` 把 evidence `attributes` 放进 `SceneDetail`，但 `DetailPanel` 不渲染 attributes；time 节点只显示 `at`，无 ledger/事件入口；status 维度不存在；`source_file` 未显示。
- **人类影响**：从“谁负责/证据是什么/何时发生/为什么不可判定”都到不了原文/事件/账本；只能停在 id 与哈希；审计闭环断裂。
- **设计约束**：DC-7；需要详情契约扩展（evidence/owner/time/status 四个下钻面）。

### P1-7 图例承诺了不存在的编码，且没有颜色键

- **证据**：`Hud.tsx:266-280` 硬编码“大小=影响 · 亮度=覆盖 · 脉冲=变化 · 虚线=缺失/过期”；实际 impact 全 1、brightness 全 1.0、pulse 全 false、无 dashed；`graph.legend` 里有颜色语义（`live_snapshot.json` constellation.legend），但 UI 从不显示；截图中全 amber 没有任何颜色键。
- **人类影响**：人类会把“全 amber”读成“全警告”或“纯装饰”；图例反而制造错误期待；无法知道 warn 的定义。
- **设计约束**：DC-3、DC-8。

### P2-1 视觉语言是第三套，且是“AI 星空”套路

- **证据**：`theme.ts:5-23` 深海军蓝 + 紫；`HsgOverlay.tsx:335-340` 紫蓝径向渐变；`HsgStage.tsx:251-263` 星点；`HsgStage.tsx:328-338` 发光宝石；`Hud.tsx:439-460` 渐变胶囊 tab。对照 Cherry `color.css:24`（primary `#00b96b`）、`container.css:7`（radius 10）；模块12 `CubeNode.tsx` `G4_TOKENS`（沙色 `#F3ECDF/#3B352B`、radius 7）。
- **人类影响**：不像同一产品的治理工具，像演示 Demo；发光/星点把状态色当装饰，降低可信度；“宝石”隐喻直接导致 17px 标记装不下标签。
- **设计约束**：DC-12。

### P2-2 顶部是调试信息面板，刷新语义不诚实

- **证据**：`Hud.tsx:44-90`（seq、generated_at、archive root、ARCHIVE、归档、刷新、×）；`HsgOverlay.tsx:199` refresh 重新调用 loader；`defaultLoader` 返回 bundled 常量（`snapshot.ts:212-217`），刷新不会取新数据；顶部有 6 项元数据 + 4 组控件。
- **人类影响**：人类不知道“刷新”能改变什么；raw seq/root 占用首屏注意力；“ARCHIVE”英文与中文混排。
- **设计约束**：DC-10、DC-11。

### P2-3 tab 徽标是节点数，不是问题数

- **证据**：`scene.ts:193-205` `tabsFor` 用 `graph.node_count`；`Hud.tsx:131-134`；截图 87/88/173/87/88。
- **人类影响**：证据 173 看起来“问题最多”，实际是 86 anchor + 86 evidence；tab 不帮助决策。
- **设计约束**：DC-5。

### P2-4 原始 schema 词汇与长哈希直接暴露

- **证据**：`DetailPanel.tsx:27-46`（`I/V/C/S`、claim/evidence/root/owner/at）、labels chips `closure/legacy/none`；detail 截图 root 换行 3 行；`HsgStage.tsx:166-167` 用 `anchor`；`Hud.tsx:45-50` 用 `ARCHIVE`。
- **人类影响**：非治理工程师读不懂；“none”既像空值又像 authority 值；长哈希打断阅读；`I/V/C/S` 没有图例。
- **设计约束**：DC-7、DC-10。

### P2-5 可访问性与可读性下限

- **证据**：`HsgStage.tsx:427-439` 10px 标签；颜色是唯一状态通道；视图切换无 `aria-live`；完整标签只在 `title`/`aria-label`；`muted #8ea0c8` 在 10px 下仍吃力。
- **人类影响**：低视力/色觉差异用户不可用；150% DPI 下 10px 实际更小；只能 hover 读标签，键盘用户可下钻但看不到内容。
- **设计约束**：DC-4、DC-12。

---

## 十一、12 条硬设计约束（供 3 个样张遵循，均可验收）

| ID | 约束 | 可验收口径 |
|---|---|---|
| **DC-1 首屏三问** | 默认画面必须直接写出三句话：①这是什么（数量+scope+claim_type）②有没有问题（状态/桶分布）③先看哪（排序后的 1~3 个入口）。 | 隐藏交互，仅看首屏；5 名未参与设计的人独立回答三问，≤5 秒/人；三问均需有明确文本答案，不能要求 hover/点击。 |
| **DC-2 聚合优先** | 任何 >50 个实例的画面，一级标记必须是聚合（簇/状态/桶/owner），实例标记只能是二级。 | 默认画面中编码“实例”的可见标记 ≤12 个；86 个只能经“展开/查看全部”到达。 |
| **DC-3 通道有效性** | 颜色/大小/亮度/边型只能绑定“本数据集 ≥2 个取值”的维度；恒定维度必须移除通道，并写“全部 86 条均为 X”。 | 图例逐项审计：每条图例对应 ≥1 个肉眼可见的差异元素；0 条“图例承诺、数据恒定”；每个恒定维度有一句显式结论。 |
| **DC-4 标签可读** | 任何可见主标签必须完整可读；标记装不下标签时，标签必须外置 + 引导线，或改为 hover/focus 显示，或聚合。 | 100% zoom 下 0 个 ellipsis 主标签；字号 ≥11px；标签宽度 ≤ 标记宽度的 3 倍时不得放在标记内。 |
| **DC-5 一视图一问题** | 每个视图必须声明“回答什么问题 + 支持什么决定”；数据对该问题无方差时，输出聚合结论，不得画 86 个点。 | 视图契约表（question/decision/aggregation）齐全；任意两视图不得仅以几何不同而重复同一 86 节点集；tab 徽标展示“问题数/异常数”，不展示 node_count。 |
| **DC-6 无手动 LOD** | 取消 far/mid/near 三档；导航 = 聚合 → 焦点 → 卷宗；相机缩放独立；选中节点在切视图后保留。 | 界面上无“远/中/近”；选中任一节点后必须同时看到 ≥1 个祖先 + 兄弟计数；返回恢复到完全相同的先前状态；切视图后 selectedId 不变。 |
| **DC-7 详情卷宗** | 默认详情显示当前 scope 摘要而非空态；选中后至少含：人类可读状态（asserted_status）、bucket、authority、scope、时间（含“导入/断言”区分）、证据覆盖率+短哈希、source_file、owner；≥2 个动作（打开锚点/查看事件/复制 id）。 | 默认详情 0 个“—”；每个下钻目标 ≥1 个可点击动作；所有字段有中文标签；不得出现未解释的 `I/V/C/S`。 |
| **DC-8 状态/桶/权威/时间一等公民** | 74/8/4 与 62/12/12 必须成为可筛选、可点击、可下钻的一级维度；authority=none 必须作为“责任缺口”结论呈现，不是中性 chip。 | 首屏可见 74/8/4；点击“8 未闭合”精确得到 8 条；点击 `legacy_unbacked` 精确得到 12 条；authority=none 有独立的风险文案。 |
| **DC-9 分辨率无关** | 布局坐标由实际容器尺寸推导；SVG/HTML 节点同一坐标系；任何节点不得被裁切。 | 在 1280×720、1440×900、1920×1080 三档：100% 渲染节点 bbox 落在 stage 内；边的端点到节点中心偏差 ≤2px；无“只有边没有节点”。 |
| **DC-10 HUD 预算** | 顶栏 ≤5 个人类语义项；归档状态只出现 1 次；raw seq/root 收进“详情”；底栏单行不换行。 | 统计主 chrome 中“归档”出现次数 = 1；底栏在 ≥1280px 下所有文本 bbox 互不相交；顶部无 `sha256:` 全串。 |
| **DC-11 诚实可供性** | 不得用“刷新/live”暗示不存在的实时性；刷新必须写明“重新加载本地快照”并显示快照年龄；archive 不得使用 live 视觉。 | 刷新按钮的可见文案/aria/tooltip 含“本地快照”；显示 `generated_at` 年龄；archive 无绿色 live 态。 |
| **DC-12 视觉对齐** | 颜色/圆角/字体/阴影必须来自 Cherry token 或模块12 `G4_TOKENS`；只允许一个状态强调色；禁止星点、紫蓝渐变、霓虹 glow（除单一状态信号）。 | 设计 token 表 100% 可映射到既有 token；与 Cherry + 模块12 并排评审，表面语言一致；0 个装饰性 glow/星点。 |

---

## 十二、3 个样张应探索的不同方向

**方向 A：Triage Board（决策台，先结论后图）**
把首屏从“星空”换成“状态板”：按 `asserted_status × bucket` 做 3×3 矩阵或三列看板，每格显示计数 + 前 3 个 claim 名；顶部一行写“86 归档 / 74 不可判定 / 8 未闭合 / 12 unbacked / authority 全 none”；右侧是“下一步”列表（未闭合 8 → 补证；unbacked 12 → 找证据；placeholder 62 → 决定是否正式化）。图只作为第三层上下文（小地图或抽屉）。它优化“我该先处理什么”，替换“默认星座”，直接使用现有的 `status_counts/bucket_counts/claims`，不需要新数据；风险是失去空间结构感，需要保留一个可展开的簇概览。

**方向 B：Focus + Context Map（语义地图，聚合优先）**
保留空间隐喻，但把“一个簇 + 86 个等价宝石”换成“一个可分区的簇 glyph”：外环按 status 分 3 段（74/8/4），内环按 bucket 分 3 段（62/12/12），点击任一段进入该段的 claim 列表；选中 claim 后进入焦点模式——选中的 claim 放大并外置标签，祖先折叠成带计数的 chip，兄弟汇总为“其他 84 个”，证据/owner 作为邻接节点展开；缩放是连续相机，不是三档。它优化“问题在结构的哪个位置”，替换 8 辐条伪结构和手动 LOD；需要 H-08/H-09 给节点补 status/bucket/authority 与 per-claim 时间；风险是契约未补前只能做静态样张，不能宣称可用。

**方向 C：Audit Ledger（审计账本 / 时间线，来源优先）**
把 86 条 claim 当成审计日志：一行一条，列为 claim id、asserted_status、bucket、source_file、evidence hash（短）、generation、导入批次；因为 86 条时间戳相同，顶部明确写“2026-10-30 09:40 批量导入（1 批）”，不画假时间轴；当未来有真实 `created/asserted` 时间时再切换为状态迁移时间线（未闭合→已闭合、回滚纪元）。簇树/作用域作为左侧索引，图作为可选总览。它优化“证据是什么、来源在哪、什么变了”，替换“时间视图=一条金色条带”；需要 claims + hashes + source_file + ledger seq（现有），以及 per-claim 时间/迁移（需 H-08/H-09）；风险是首屏不够“空间感”，需要强筛选与搜索。

---

## 十三、边界、证据索引与限制

**边界**：
- 只读诊断；未改任何代码；未启动 dev；未跑 live；未碰共享核/桥/`public/`/`.anchors`。
- 不宣称 W6/F37 闭合；不替代 GN-004/人类签收；W6 的“P0 通过”是 presence 级，不等于可用性通过（见 P0-1）。

**证据索引**：
- 截图：`test_reports/f37/hsg/h13/d/shots/product-archive-default-86.png`、`product-archive-view-{constellation,task,evidence,time,responsibility}.png`、`product-archive-detail-anchor.png`。
- 产品活测：`test_reports/f37/hsg/h13/d/product_dev_archive.json`、`REPORT.md`（§八 P0 结论、§八末 P2 重叠观察）。
- 快照：`test_reports/f37/hsg/h13/c/live_snapshot.json`（`:6-10` counts；`:229-255` status/bucket/cluster；`:1505-1519` 代表 anchor）。
- DOM 尺寸：`test_reports/f37/hsg/h13/a/archive_dom.html`（节点 `width: 17.4px / 65.76px`）。
- 代码：`ui/react/src/{types,snapshot,layout,scene,state,theme}.ts`、`components/{HsgOverlay,HsgStage,Hud,DetailPanel,PushBanner,HsgButton,HsgEntry}.tsx`。

**限制**：
1. 本轮只有 archive 数据集（active=0），且是 legacy 退化集：86 条在 status/bucket 上有差异，但在时间/authority/claim_type 上恒定。live 五视图未验证；active 数据可能有更多方差，但“节点模型丢维度、五视图换布局、手动 LOD、固定画布”是**结构性**问题，不随数据集消失。
2. 截图视口尺寸为反推（1443×902 图、详情栏固定 300 CSS 约 450px），精确 CSS 视口未在证据中记录；P0-1 的“约 620 CSS 宽”应视为量级判断，但“责任视图 86 个 anchor 不可见、星座右臂被裁”是截图直接可见事实。
3. 未做人类 5 秒实测；DC-1 的 5 秒/5 人是**验收方法建议**，不是本轮已执行结果。
4. 本诊断不提供生产代码；三个方向是样张探索，不是实现方案。
