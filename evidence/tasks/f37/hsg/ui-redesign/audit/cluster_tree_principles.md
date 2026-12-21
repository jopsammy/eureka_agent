# 集群树（f27 / 模块12）→ Homura-s-gun 锚点星座：可迁移设计原则审计

> 审计日期：2026-10-31　性质：**只读设计研究审计**。
> 边界：未修改产品代码 / `public/` / `.anchors/` / 共享核 / 桥；未启动 dev；未跑 live。本文只写 `test_reports/f37/hsg/ui-redesign/audit/`。
> 证据口径：优先使用 **V10.3 冻结样张 + 设计稿 + 生产 view/domain 代码**；证据不足处写“无证据/未实现”，不把样张意图冒充生产现状。

---

## 0. 结论与证据边界

**一句话**：集群树真正可迁移的不是“砂色立方体”，而是四件事——**按屏幕尺寸而非数据量做 LOD、用单一预算公式选标签、用焦点+上下文而不是单点下钻、把状态写进材质/几何而不写进图例**。HSG 必须换掉树的语义，但可以原样继承这套“信息预算 + 可机判验证”的骨架。

**证据边界（重要，防止把生产缺口当样张）**：

| 项 | V10.3 冻结样张 | 当前模块12 生产 | 对 HSG 的用法 |
|---|---|---|---|
| 全屏标签预算 | 1600 实测 22/24；1100 13/18（`v10.3-frozen/NOTES.md:74-79`） | 硬帽 8，非全屏 0（`src/domain/labelSolver.ts:23-75`） | 抄**机制与优先级**，不抄 8 这个过紧数字 |
| 归档组织 | 今天/昨天/日期组 + 当前钉住卡（`v10.3-frozen/NOTES.md:136`；`design/interaction.md:705-716`） | 单列历史行，无按日分组（`src/view/ClusterTreeArchive.tsx:571-630`） | HSG 以样张/设计稿为准，不以生产缺口为准 |
| 节点卡字段 | 删除父线程/证据/签名（`v10.3-frozen/NOTES.md:26-27`） | 仍保留条件性“证据”行（`src/view/NodeDetailCard.tsx:471-478`） | HSG 的证据是核心，不能照抄“删证据”，应改为**分层收纳** |
| 运行形态 | 单文件静态样张，全部终态/交互为 mock（`NOTES.md:175-186`） | R9 迁移中，部分 parity（`R0_CONTRACT.md:88-98`） | 设计原则可迁移；性能/真实会话结论不可迁移 |

**审计原则**：以下每条都给出“原则 2–4 行 + 证据 + HSG 具体建议”。凡涉及具体数值，均按 1600×980 基准；1100×760 需重算预算，不硬套。另需遵守 `w1b_topology_reoptimization.md:532-534` 的顺序：**先有正确的 VM/状态真相，再谈视觉**；视觉不能给错误状态“换皮”。

---

## 1. 信息层级：一眼 / 悬停 / 点击 / 下钻各给什么

### P1.1 默认只暴露“异常 + 结构骨架”，不暴露全部名字

默认视图回答“有没有事、长什么形状”，不回答“每个对象叫什么”。面板态常驻标签为 **0**，只有 hover/选中聚焦链 ≤4；全屏也只强留 hover 链、选中链、分支根、异常，**不做普通节点填充**（`design/baseline.md:34`；`src/view/LabelLayer.tsx:308-319`；`NOTES.md:79`）。完成节点默认不进候选池，非分支根的 completed 是第一批被牺牲者（`baseline.md:238`；`motion-labels.md:517`）。

**HSG 建议**：archive 86 的默认页不要一次画 86 个可读宝石。默认只给 1 个 cluster + 状态分布带 + 4 类异常/权威标签；其余宝石作为低对比背景点，放大或 hover 才进入可读层。

### P1.2 悬停只给 3 个决定下一步的字段，不替代详情卡

hover 卡是“判别器”，不是“详情页”：名称/状态 + 上级（depth>1 才加分支），字段无源就整行不出现；hover 进入有 220ms 延迟、退出有 140ms 保持、150ms 淡出，避免指针在立方体与标签之间闪断（`src/view/LabelLayer.tsx:150-154, 638-680`；`baseline.md:263`）。选中后 hover 卡主动隐藏，避免“悬停卡 + 详情卡”双卡（`LabelLayer.tsx:260-262`）。

**HSG 建议**：hover 宝石只给 3 项：`claim_type`、`asserted_status`、`authority.kind`（或 `evidence_state`）；原文、hash、时间线全部留给点击后的面板。hover 绝不触发导航或下钻。

### P1.3 点击 = 选中 + 聚焦 + 开卡；卡只放“身份 + 运行事实 + 两条折叠原文”

单击节点不是导航：选中、320ms 自动聚焦、同 tick 开卡；卡内只保留名称、一个状态词、上级、分支、耗时、工具量、最后命令、跳转/终止；父线程、证据、签名、receipt 细节移出用户卡（`src/view/ClusterTreePanel.tsx:11-14`；`NOTES.md:104-117`；`baseline.md:32`）。原始任务与给父级汇报是两条**始终存在但默认折叠**的收纳条，运行中显示“工作中…”，完成后显示最终汇报（`NOTES.md:108-117`；`NodeDetailCard.tsx:505-533`）。

**HSG 建议**：单击宝石同样“选中 + 聚焦 + 开右栏”，但右栏首屏只放**结论所需字段**：claim、claim_type、asserted_status、observed_status、authority、evidence_state、valid_until；原文与证据引用放两条折叠区。当前产品截图把 `claim/evidence/root` 原始 hash 直接铺在首屏（`h13/d/shots/product-archive-detail-anchor.png`），应把 hash 下沉到证据折叠区。

### P1.4 下钻保留祖先与回退路径；跳转是独立显式动作

点击空白/Esc 逐层回退：模态 > 抽屉 > 卡片 > 聚焦 > 全屏；面包屑 `本轮 #187 / A / A1` 既给方向感也是退出入口；相机栈深 8（`baseline.md:297, 314-319`；`interaction.md:255-263`）。跳转只在卡/抽屉头部出现，hover 卡与缩略图不出现；目标必须是真实子会话，不可用就禁用并说明，**不得造映射页**（`baseline.md:321-327`；`NOTES.md:151-155`）。

**HSG 建议**：面包屑用 `全部 › f37/b7 › anchor:E28:r2:...`；任何“打开证据文件/跳转真实会话”都只在目标真实可解析时启用，否则 `aria-disabled=true` + 原因。下钻后保留 cluster 与兄弟上下文，不要进入“只剩一个宝石 + 大片空白”的页面（当前 near 视图即此形态，`h13/d/shots/product-archive-detail-anchor.png`；`scene.ts:141-176`）。

---

## 2. 自动 LOD / 标签预算 / 焦点 + 上下文

### P2.1 LOD 由“屏幕上的尺寸”触发，不由节点数触发

冻结口径是 **按节点屏幕边长 L 切换**，不是“节点超过 80 就换档”：`L≥22` full、`17≤L<22` compact、`13≤L<17` tiny（只保 6 桶）、`L<13` 聚合 completed 叶；异常节点永不聚合（`baseline.md:29, 59-70`）。V10.3 进一步把体高比恒定为 1，禁止“远景立方体变扁”，即 LOD 只减细节、不改变对象身份（`NOTES.md:53`；`clusterIsoGeometry.ts:46-56`）。

**HSG 建议**：用宝石半径/屏幕包围盒做 3 档，但语义换成“信息档”而非“几何档”：`r≥18px` = 单宝石 + claim/authority/evidence；`10–18px` = 宝石 + 类型/状态；`<10px` = 只保留点 + 聚合计数。**任何 authority=human/gn004、conflict、evidence_missing 都不降级为不可辨识点**。

### P2.2 标签预算用唯一公式，禁止“渲染一套、测试另一套”

预算 = `min(面积预算, 占用预算, 尺寸上限)`：面积按标签单元最多占舞台 8.5%，占用按 `visible≤32 ? visible : ceil(visible×0.5)`，尺寸上限按面积平方根缩放并从 24 起（`motion-labels.md:428-474`；`baseline.md:203-218`）。强制集合允许 `budget=max(B,|forced|)` 临时突破，但必须落 `data-label-overflow`，不静默丢（`motion-labels.md:522`）。生产当前把全屏目标再压到 8、非全屏 0，是产品化的更紧取值，不是样张原值（`labelSolver.ts:55-75`）。

**HSG 建议**：保留同一公式，但把“标签单元”换成宝石 + 名称；1600×980 硬帽建议 12（异常/权威优先），1100×760 由公式自动降到 8–10。超出部分在底栏显示 `异常 +N / 证据缺失 +N`，并可点击筛选，绝不为了凑数把标签钉到远端。

### P2.3 强留顺序必须写死：焦点 > 异常 > 结构锚 > 状态

优先级是确定性的：hover 100000 / selected 97000 / focus 95000 / focus 祖先 92000；异常 blocked 80000、failed 78000、cancelled 76000；running 最久前 4 70000；分支根 64000；浅层扇出 58000；其余 running 48000；requested 44000；completed 10000；unknown 5000（`motion-labels.md:394-420`；`baseline.md:235-240`）。异常层还有硬规则：depth≤2 全部强留，depth>2 取前 12，溢出进 HUD（`motion-labels.md:508-522`）。

**HSG 建议**：重排为 `hover/selected > evidence_missing / conflict / rollback > authority human/gn004 > stale(valid_until 过期) > legacy_unbacked > legacy_placeholder > closed`。`archived` 不是“完成”，不能因为数量 74 就被降权到不可见；至少保留“不可判定”聚合带的常驻计数。

### P2.4 标签位置要“像贴在世界上”：8 向候选 + 锚点记忆 + 成员冻结

候选位按上一轮锚点 → R/L/T/B/RT/RB/LT/LB 顺序尝试；节点边距 10px、标签间 pad 3px、引线仅在 gap>10px 时画，pinned 最远 260px；成员在镜头移动 140ms 内不增删，只重定位；同输入同输出，禁止随机/时间依赖（`labelSolver.ts:83-157, 168-258, 264-312`；`LabelLayer.tsx:366-452, 481-498`；`motion-labels.md:481-506`）。生产实测拖拽/缩放跟手最大误差 0.008px（`NOTES.md:77`）。

**HSG 建议**：把同一求解器用于“宝石名 + 证据名 + 冲突标记”。先放异常/选中，再放其余；上一轮锚点优先；镜头移动期间只跟手不改成员。不要每帧重排星位或标签，否则 86 个宝石会“游动”。

### P2.5 焦点不是“只剩一个点”，而是“子树 + 祖先 + 局部邻居”

聚焦取景 = 子树 bbox ∪ 祖先链，目标子树占安全区 72%，选中节点落在 (55%, 50%)；非聚焦节点 opacity 0.28、祖先链 0.72、边 0.18；全屏打开详情列时安全区扣 360px，短边保底 220px（`baseline.md:306-318`；`Canvas.tsx:573-631, 785-815`；`Panel.tsx:271-277`；`R0_CONTRACT.md:65`）。

**HSG 建议**：near 档不要只保留 `focus + 直接邻居` 的 2 个节点（`scene.ts:139-176` 当前口径），应至少保留 **选中 + 证据节点 + supersedes 前驱/后继 + 同 scope 兄弟（上限 10–12）**，并把局部子图 fit 到 72% 安全区；其余节点压暗但仍在场，形成“焦点+上下文”。

---

## 3. 布局求解：树 vs 锚点图

### P3.1 树布局的核心是“叶序 + 父=子均值 + 深度轴”，这套不能直接搬到锚点图

V10.3 轴向：**叶按 DFS 先序水平铺开（1.92×baseL），父 = 子均值，深度向上（3.25×baseL），根在底部**；根/深度 1 的 `worldL` 分别为 1.28/1.07 倍（`clusterIsoGeometry.ts:8-13, 123-202`）。这套布局稳定、可复算，前提是“每个节点只有一个父、存在唯一根、深度有意义”。

**HSG 建议**：只迁移“稳定可复算”的约束，不迁移 DFS/父均值。锚点图用 **scope/cluster 固定扇区 + claim_type 子序 + asserted_at/id 稳定排序**；`supersedes` 画成前后代连线，`evidences` 画成卫星，不构造不存在的父子深度。

### P3.2 布局必须是纯函数：零 I/O、零时间、零随机，同输入同输出

几何文件明确“纯函数：零 I/O、零时间/随机源；同输入同输出、不改输入”（`clusterIsoGeometry.ts:4-6`）；标签求解同样把 `now` 作为入参、内部禁止 `Date.now()`（`motion-labels.md:352-356`）。这让截图对比、红先证、确定性测试都成立。

**HSG 建议**：把 `ViewGraph` 作为唯一输入，输出 `Map<id,{x,y,r}>`；测试 `layout(snapshot) === layout(snapshot)` 的序列化结果。不要在星座布局里用随机抖动/弹簧力；`pulse` 相位用稳定 id hash，不用 `Math.random()`。

### P3.3 不属于主图的语义必须物理移出布局，而不是“画小一点”

治理成员被物理剔除出主树，主画布 `[data-gov-node]=0`；治理只在 dock/底栏计数，业务与治理计数分列，禁止合成总计（`interaction.md:794-805`；`baseline.md:39, 384`；`Panel.tsx:168-178`）。这避免“第二棵树”抢布局与相机。

**HSG 建议**：constellation 只承载 scope/cluster + anchor + evidence 关系；owner/authority 不进入星座空间，放到责任视图/右侧分组。冲突不要生成“冲突节点”，用环段/断环挂在原宝石上，详情解释。

### P3.4 安全区要由真实舞台与 HUD 算出，不能由窗口尺寸猜

insets 固定为 top 40 / bottom 40 / right 360（全屏详情列），compact 不扣 right（`R0_CONTRACT.md:65`；`Panel.tsx:271-277`）。标签障碍集包含节点、HUD、治理 dock、hover 卡、已放标签（`baseline.md:244`；`LabelLayer.tsx:169-190, 362-392`）。

**HSG 建议**：当前产品底栏状态行与图例在 1449px 下重叠（`h13/d/REPORT.md:145`），根因是单行 HUD 宽度预算不足且未把图例移出。HSG 应把底栏拆成“计数左 / 缩放与动作右”，图例迁到帮助/首启提示；标签安全区用 `stage.clientWidth/Height - insets`，不用 `window.innerWidth`。

---

## 4. 状态语法与颜色：材质/几何/光照如何避免图例堆叠

### P4.1 状态写进“材质 + 几何完整性 + 光照 + 接地影”，不写进图标

V10.3 删除全部状态图标、状态托盘、状态镜和内芯符号；9 态只靠：面材质（哑光/半透/磨砂/湿润）、几何完整性（完整/虚线/缺面/切角）、光照（扫光/固定高光/无高光）、接地影（实影/虚影/散影/断影）、运动（running 扫光+外弧，其余一次或静止）（`NOTES.md:34-53`；`baseline.md:104-136`）。节点内只允许 `polygon/path/ellipse`，`<rect>` 数为 0，从结构上防止“卡片化”（`baseline.md:57`）。

**HSG 建议**：给宝石定义四通道而非四套图标：**切面形状 = claim_type**（closure 六边、evidence 菱形、craft 方、todo 圆）、**填充/材质 = observed_status**（可信/不可判定/破损）、**外环 = authority**（human 实环、gn004 双环、rule_engine 虚线、none 断环）、**halo/虚线 = 时效**（有效/过期/无证据）。冲突用单段环切口，不新增第 5 个通道。

### P4.2 颜色只做低饱和辅助，灰度后仍须可分

颜色面积 ≤ 节点 12%；9 态各有一套渐变与分支色填充被明确禁止；分支色只用于边线、角点、分支根字母；标签不按状态上色（`baseline.md:40, 122-123`）。验收要求“灰度化后 6 桶签名两两不同，L≥17px 时 9 态签名两两不同”（`baseline.md:136`）。

**HSG 建议**：当前 HSG 同时用 `color`（ok/warn/critical/unknown）+ `size=impact` + `brightness=coverage` + `pulse=change`，并且五个视图各有一条 legend 文案（`theme.ts:5-19`；`scene.ts:235-256`；`Hud.tsx:266-278`），是 4 个竞争通道。先收敛为：**形状/切面承担 claim_type，填充承担可信度，环承担 authority**；impact 只保留尺寸一个通道，coverage 进详情，pulse 只给“本轮变化”且 ≤1 个。

### P4.3 “没有图例”是目标：节点自己就是图例，底栏只放计数/筛选

V10.3 明确删除独立图例、状态托盘、状态镜；底栏保留纯文字状态计数 + 筛选按钮，它们是统计/控件，不是图例（`NOTES.md:20-22, 30`；`baseline.md:30`）。判断标准很硬：**一个装饰如果需要图例解释，就删掉它**（`variants.md:68`）。

**HSG 建议**：archive 默认只保留一行文本计数：`已闭合 4 · 未闭合 8 · 不可判定 74 · 占位 62 / 无证据 12 / 开放 12`，点击即筛选；不要彩色 swatch，也不要“大小=影响 · 亮度=覆盖 · 脉冲=变化 · 虚线=缺失”这类长图例常驻（当前 `Hud.tsx:278`）。图例可放帮助浮层，不占主视野。

### P4.4 状态、权威、证据是三套轴，不能压成一个“红黄绿”

集群树把“治理”从状态语法中分离：治理成员只在 dock，`unknown` 单独成组，不得默认归 Homura；业务计数与治理计数分列（`interaction.md:778-780`；`baseline.md:384`）。这说明“运行状态”与“治理身份”不能共用一套颜色语义。

**HSG 建议**：严格分开 `asserted_status`（锚点自己声明）与 `observed_status`（对账/证据观测）；`authority.kind=none` 是一种合法权威态（legacy archived 即 none），不是失败；`archived` 只是存储处置，不是“已闭合”。详情卡必须并列显示两列，不能只显示一个“状态”词。

---

## 5. 详情卡：字段取舍、原文/汇报收纳、只读归档、真实跳转

### P5.1 首屏字段做减法：身份 + 一个状态词 + 5 个运行事实

卡片首屏只保留名称、一个状态词、上级、分支、耗时、工具量、最后命令；父线程、会话 id、证据、结构签名、receipt 细节删除（`NodeDetailCard.tsx:6-9`；`NOTES.md:104-107`；`w1b_topology_reoptimization.md:110`）。字段无真实来源就整行省略，禁止用 `—`/0 伪造（`NodeDetailCard.tsx:25-28`；`R0_CONTRACT.md:34-42`）。

**HSG 建议**：首屏字段固定为：`claim id`、`claim_type`、`asserted_status`、`observed_status`、`authority.kind/actor`、`evidence_state`、`valid_until`、`generation/supersedes`。`evidence.ref/hash`、`source_file`、完整原文不在首屏；无值就省略，不用 `—` 填满。

### P5.2 原文与汇报用“两条常驻但折叠”的收纳条

原始任务（入）与给父级的汇报（出）是两条始终存在的收纳条，默认折叠、标题 + 1 行预览；running/spawning 显示“工作中…”，completed 显示最终汇报，人类终止显示理由 + 类型；默认折叠避免长期遮挡主画布（`NOTES.md:108-117`；`NodeDetailCard.tsx:505-533`）。compact 模式只给一个“详情”入口，full 模式右栏内联全文（`NodeDetailCard.tsx:536-610`；`baseline.md:89-96`）。

**HSG 建议**：把两条换成 `原文与断言`（source document / claim body）与 `证据与见证`（evidence refs / hashes / witness）；默认折叠，标题行给长度/条数/是否缺失。这样保留“入/出”的心智模型，又不把 81KB legacy 文档塞进首屏。

### P5.3 来源必须诚实：real / block / termination / none 四态，读取中/失败/真无要分开

汇报来源模型严格分四态：真实子会话消息 > 委派块真实 decision > 终止摘要 > none；协调器通用对账文案不得冒充真实汇报；读取中显示“正在读取…”，真无显示“无汇报”（`reportSourceModel.ts:5-17`；`NodeDetailCard.tsx:233-299`）。

**HSG 建议**：证据也应有四态：`file(可解析)` / `missing` / `invalid(校验失败)` / `unverified(未核验)`；legacy 86 的 `evidence.kind=file` 但可能只是占位文档，必须区分“文件存在”与“能支撑 claim”。不得把 `legacy_placeholder` 渲染成绿色“已验证”。

### P5.4 只读归档仍可跳真实目标；不可用就禁用并说明，不造页

归档节点卡 `readonly` 且 `allowJump`，允许跳真实子会话但禁用终止；历史/回放中跳转默认禁用（`Panel.tsx:349-363`；`baseline.md:327`）。生产硬约束原文：“跳转会话必须打开真实的 eureka 子会话……若目标会话不可用，则禁用并说明，不得用映射页顶替”（`NOTES.md:151-155`）。

**HSG 建议**：archive 详情是只读：`打开证据文件` 仅在真实路径可解析时启用；`查看活锚点` 仅在 active 集存在时启用；两者都不可用时给出原因，不生成“合成详情页”。终止/编辑在 HSG 中不存在，不要为了对齐交互而引入。

---

## 6. 归档：为什么用列表/按日分组，而不是硬画全图

### P6.1 归档缩略图是“结构指纹”，不是小号主树

M0 196×66（30 节点）、M1 240×104（60 节点）、M2 560×280（120 节点）；节点半径固定（2.1/1.8/2.4），拥挤时聚合/采样，不缩小硬塞；`[data-thumb] [data-node]=0`，缩略图内禁止 pan/zoom/hover 标签/终止/跳转（`interaction.md:98-112`；`baseline.md:269-279`；`Archive.tsx:142-157`）。它只回答三个问题：这一回合长成什么形状、异常贴在哪条支线、值不值得展开（`interaction.md:74-82`）。

**HSG 建议**：archive 86 的默认结构应是 **scope/status 分组列表 + 每组的 87 节点缩略指纹（M0/M1 级）**；全尺寸星座作为“查看拓扑”二级面，而不是 archive 首屏。这既保留 86 的真实性，又避免 86 个标签同时竞争。

### P6.2 列表 + 手指纹 + 详情三层分工，避免“每个缩略图都变成小号主树”

纯数字最快回答“多少”，但回答不了形状；纯列表能回答精确节点名/耗时，但形状要靠读缩进；缩略图回答形状与异常位置，但不承担精确信息。三者分工明确，缩略图只保留 L1 结构、L2 状态、L3 异常，治理出图、标签出图（`interaction.md:145-167`）。通过“信息预算封顶 + 单一交互 + 固定尺寸 + 视觉降权 + 补注代替标签”避免退化（`interaction.md:159-167`）。

**HSG 建议**：archive 列表行 = 时间 + scope + `claim_type` + 状态印章 + `evidence_state` + 节点数（86/87）；展开行 = 小指纹 + 计数；点“查看拓扑”才进入全尺寸星座。不要把五视图全部做成 5 个大画布默认并排，否则每个都是“小号主树”。

### P6.3 采样必须诚实：保留异常/权威/证据缺口，只采样重复的占位

保留集 = `branchRoots ∪ anomalies ∪ root`；完成节点按 `k=ceil(completed/max(1,B-|保留集|))` 采样；省略处在最近保留祖先画扇形刻度并标 `+N`；“省略就是省略，不伪造节点”（`interaction.md:114-122`；`baseline.md:278`）。异常永不因拥挤被撤，M2 异常>8 时前 8 编号，其余标 `+K 异常`（`interaction.md:122`）。

**HSG 建议**：86 中 74 个“当前不可判定”不是噪声，不能按 completed 采样掉；可采样的只有 `legacy_placeholder` 的重复占位（62 个）。保留 `evidence_missing`、`conflict`、`authority=human/gn004`、`rollback_epoch` 全部；被省略的占位显示 `+62 占位`，并可一键展开。

### P6.4 归档状态用三值印章；历史只读，不把 live 写进回放

状态印章只有 `已完成 / 含终止 / 含阻塞 / 未确证`；只要有 `requested` 或 `unknown` 就不得标“已完成”（`baseline.md:377`；`interaction.md:716`）。归档/回放使用快照 VM，live 事件不得改变回放 DOM；两回合节点 id 交集必须为 0；切换回合清空选择/相机/overlay（`interaction.md:693-703, 719-728`）。

**HSG 建议**：archive 印章改为 `已全部闭合 / 含未闭合 / 含不可判定 / 含冲突 / 含证据缺失`；`archived` 与 `closed` 分开显示。快照必须钉住 `seq / generated_at / archive.root`，refresh 不能把新 live 混入旧 archive（当前 HSG 已有 `seq/generated_at/root`，应保留并作为不可变标识）。

---

## 7. 动效：哪些传达状态，哪些只是装饰

### P7.1 动效按“所有权 + 回答的问题”分三类，只有 running 允许常驻

状态动效归节点，回答“它现在是什么状态”；关系动效归边，回答“谁在向谁流动、还活着吗”；镜头动效归视口，回答“我正在看哪里”。只有 running 允许持续呼吸/边流；completed/terminated/unknown 持续动画=0；blocked 是进入时一次性双拍，不是平滑呼吸；镜头只在显式动作时 320/280ms（`motion-labels.md:52-58, 60-83, 95-113`；`baseline.md:184-191`）。

**HSG 建议**：archive 86 = 全静态（0 循环、0 粒子），因为它是“已封存断面”，不是活系统；只有 `source=live` 且存在“本轮变化”的锚点允许一次性脉冲。不要给 86 个 legacy 宝石加星点闪烁/轨道漂移/呼吸。

### P7.2 时长只有五档，一次性动效只播一次；reduced-motion 全部归零

一次性动效固定 160/200/240/420/700ms；running 呼吸 3.2s（±0.2 相位错开）；边流 2.0s/12px；blocked 2×120ms；同一节点 200ms 内多次状态变化只播最后一次，禁止动画排队；`prefers-reduced-motion` 下循环=0、粒子=0、一次性压到 0.001ms（`motion-labels.md:122-151`；`baseline.md:179-189`）。idle 可机判：无限动画=0、500ms 内 rAF=0、标签求解=0、截图哈希相同（排除时钟）（`motion-labels.md:136-151`；`baseline.md:190`）。

**HSG 建议**：新增锚点 240ms 升起/淡入一次；状态变化 320ms 交叉淡入；选中呼吸只给 1 个宝石（3.2s，α0.55→1，scale≤1.035）；证据缺失用静态虚线断环，不闪。reduced-motion 下全部瞬时到位，且不得保留“伪静态”的 JS 粒子循环。

### P7.3 相位由稳定 id 派生，重建后不重置；动效不得改变布局/排序

环绕弧的 `animation-delay` 由 `performance.now() + 节点 id 哈希` 计算，`renderTree` 重建后仍在同一相位，且每个节点起始相位不同，形成自然乱序（`NOTES.md:83-84`）。这说明“随机感”应来自确定性哈希，而不是每次渲染重新随机。

**HSG 建议**：宝石入场/脉冲相位用 `hash(anchor_id)`，同一 snapshot 两次渲染相位一致；动效只改 opacity/transform/滤镜，不改 x/y/顺序/大小，避免“动画一跑，图就重排”。

### P7.4 背景“活着”只在 live，且必须能停；归档/回放/空闲一律静止

V10.3 背景仍有 20 个远距微立方 + 3 条等高线，但 idle/archive/replay/reduced 时 flow/背景/循环全部为 0；强度由 `--alive` 控制，存在 running 为 live，停止则衰减（`NOTES.md:87-98`；`Canvas.tsx:21-29`）。这是“环境动效不设常驻”的折中：可以“活着”，但必须有停止条件与机判指标。

**HSG 建议**：archive 不渲染背景星尘；live 才保留极低透明度“证据流动”或“观测扫描”，并且只在有 `push`/本轮变化时启动；无变化 5s 后自动停止。任何背景动画都必须有 `data-motion-*` 计数与 idle 断言。

---

## 8. 视觉 token：砂/墨、字体、间距、按钮、HUD，以及和 Cherry 外壳一致

### P8.1 一套材质 token 管三面，一套状态通道管语义；不要 9 套渐变

砂色只有 3 个面色 token + 4 个状态通道；顶面最亮、左面中、右面最暗，ΔL*≥10（浅色≥12）；浅色允许 0.75–1px 暖墨语义描边，白描边=红线；高光只占顶面靠左 1/3 的 4–6%（`baseline.md:76-86`；`CubeNode.tsx:30-64`；`NOTES.md:12`）。颜色只做低饱和辅助，面积≤12%，灰度化后状态仍可分（`baseline.md:40, 122-123`）。

**HSG 建议**：当前 HSG 的 `bg #070b18 / bg2 #0d1428 / panel rgba(16,24,48,.92)` + 8 个语义色是独立“深空宇宙”，和 Cherry 默认外壳没有共享 token（`theme.ts:5-19`；Cherry `color.css:13-34`）。建议收敛为“3 个中性层 + 1 个强调色 + 3 个状态色”，并把面板/边框/文字绑定到 Cherry 变量或显式声明为“画布模式例外”。

### P8.2 顶/底栏是 40px 单行，字号 9–13px，数字等宽，圆角 7px，边框 1px

顶栏 40px 单行：品牌 + 当前/归档 tab + 开始/耗时/工具 + 全屏；底栏 40px 单行：筛选 + 6 桶计数 + 唯一总数 + 治理 chip + 异常 + 缩放/选中 + −/+/适配（`HudTop.tsx:4-13, 163-185`；`HudBottom.tsx:4-15, 235-261`）。按钮圆角 7px、边框 1px、字号 9.5–11px；数字用 `tabular-nums`（`HudBottom.tsx:282-300, 403-438`）。重复标题/“求解器/总节点/总计”被删到只剩一个总数（`HudBottom.tsx:119-122`）。

**HSG 建议**：保留 40px HUD 语言（HSG 已有 `HSG_HUD_HEIGHT=40`），但底栏必须做**宽度预算**：左侧只放状态计数，右侧只放缩放/动作；图例行移出。当前 1449px 下图例与状态行重叠（`h13/d/REPORT.md:145`），应作为布局红项修掉，而不是备注。

### P8.3 标签是裸字 + 同底色 halo + 短引线，无底板/白框/圆角卡片

标签无边框、无圆角矩形、无卡片阴影；文字用 3px 同底色 halo（85%）从地面托起；引线 0.75px/25% 透明，仅 gap>10px 时画，长度≤26px；三层字号 11.5/11/10.5；`pointer-events:none`（`motion-labels.md:696-700`；`baseline.md:41`；`NOTES.md:68`）。这避免“标签框常驻难看”，也让标签不抢节点点击。

**HSG 建议**：宝石名沿用裸字 + 背景 halo；证据名可用等宽字体但仍无 pill；只有 pinned 异常标签允许虚线引线（`LabelLayer.tsx:588-597`）。不要把标签做成带边框的 chip。

### P8.4 与 Cherry 外壳一致：要么绑定变量，要么声明“画布例外”，不能两套宇宙

Cherry 外壳有明确的 `--color-background / --color-background-soft / --color-text-1..3 / --color-border / --color-primary`；深色默认 `#181818`、浅色 `#ffffff`，主色 `#00b96b`（`cherry-studio-v1.9/src/renderer/src/assets/styles/color.css:13-34, 73-105`）。集群树面板用固定砂色 `#F3ECDF`、顶栏渐变 `rgba(243,236,223,.96)→rgba(233,222,203,.88)`，是“画布例外”而非外壳变量（`Panel.tsx:395`；`HudTop.tsx:163-173`）。

**HSG 建议**：二选一并写进 design token：**(A) 仪表暗色** = 直接消费 Cherry 暗色变量（背景/边框/文字/主色），去除紫色星云；**(B) 纸面砂色** = 消费 Cherry 浅色变量并保留砂色画布；两者不要混用。若保留“画布例外”，必须在视觉稿中标注它是有意的沉浸面，并让 HUD/按钮回到 Cherry 变量，避免现在“深空紫 + 产品外壳”的断裂。

---

## 9. 验证方法：preflight、标签跟手、红先证、多尺寸截图

### P9.1 预闸是“场景 × 视口”矩阵，不是单张截图验收

V10.3 预闸覆盖 1600×980 / 1100×760 × current/archive/idle/large/fullscreen，10 runs 全 PASS；断言包括 `docOverflow=false`、`console=0`、`pageerror=0`、`externalRequests=0`、节点 `<rect>=0`、状态图标=0、running 扫光/弧存在、completed=0、idle 静止、reduced 全关（`NOTES.md:158-171`）。机器绿后才允许人类试玩，且“机器绿 ≠ 人类批准”（`baseline.md:463`）。

**HSG 建议**：建立 `5 views × {1600×980, 1100×760} × {archive 86, empty, loading, error}` 矩阵；每格断言 `docOverflow=false`、console/pageerror=0、view 节点数>0、archive 86 时 gem=86、无“当前无簇”、banner 存在。截图必须覆盖默认/详情/五视图/空态。

### P9.2 红先证两跑制：RED 必须拿到 AssertionError，GREEN 才成立

任何新增/修改判据，先跑“故意期望失败”的 RED（必须 `AssertionError`），再跑 GREEN（正向通过）；两者同时成立才判“判据非恒真”；记录复算命令与断言原文（`baseline.md:430-453`；`motion-labels.md:768-793`）。器械自检不成立（选择器 0 命中、舞台 0 宽、动画不可枚举）时，只能判“当前不可判定”，不得报红/绿（`motion-labels.md:785-800`）。

**HSG 建议**：直接继承 h13 已有的 6 类红先证：archived 写成 active 必须拒绝、86→85 必须拒绝、archive 视图空必须拒绝、archive=0 必须诚实空态、旧 fixture 不得冒充真实、五视图计数必须精确（`h13/d/REPORT.md:86-95, 151-177`）。新增“钻取后仍保留 cluster 上下文”与“底部 HUD 不重叠”两条，同样先红后绿。

### P9.3 标签跟手与确定性：同 tick、≤2px、0 重叠、0 出界，且可复算

跟手判据：拖拽/缩放 200ms 过程中至少 3 个采样点，标签中心与节点屏幕位置误差≤2px，无 190ms 空窗；同输入两次求解的 `labels+budget` 序列化一致（`baseline.md:113, 441`；`motion-labels.md:743-766`）。V10.3 实测最大误差 0.008px（`NOTES.md:77`），生产用 `data-follow-error` 在布局后回读（`LabelLayer.tsx:481-498`）。

**HSG 建议**：若 HSG 标签/证据名要跟手，直接复用同一 `data-follow-x/y/dx/dy/error` 断言；布局确定性另立 golden：同一 `hsg-ui-snapshot/v1` 两次 build 的位置/半径完全一致。不要只测“有 class”。

### P9.4 多尺寸 + 键盘/焦点：Esc 阶梯、焦点归还、380/1100 不溢出

验收覆盖 1600×980 / 1280×900 / 1100×760 / 380×720；Esc 按层级关闭（模态 > 抽屉 > 预览 > 聚焦 > 全屏）；缩略图只读、无缩放拖拽（`baseline.md:297, 460`；`interaction.md:126-143`）。HSG 已有 overlay 的 Esc/X 关闭 + 焦点归还 trigger，应保留为硬判据（`h13/d/REPORT.md:99-105, 136-138`）。

**HSG 建议**：HSG 的 Esc 阶梯改为 `证据抽屉 > 详情面板 > 下钻层级 > overlay`；每次关闭焦点回到上一层的触发元素；1100×760 必须测，当前 1449px 已重叠，不能只测宽屏。

### P9.5 器械自检 + 保护面：先证“观测动作确实发生”，再谈产品红绿

每案报结论前提交自检：页面 `readyState=complete`、选择器命中数（overlay/stage/node/gem/cluster/tab/close/detail/banner/watermark）、pointer 三事件、受保护面 SHA256 前后一致、端口 owner 不变（`h13/d/REPORT.md:179-190`；`motion-labels.md:785-793`）。没有自检证据的“通过”只能判“当前不可判定”。

**HSG 建议**：把 h13 的 `selfcheck.json` 作为固定模板；新增“archive 86 时 gem=86”“archive.root 非空”“五视图 nodeCount 与投影一致”三项。每次视觉改动先跑自检，再跑判据，避免“选择器 0 命中却报产品缺陷”。

---

## 10. 不可照抄：树与锚点图的语义差异，以及集群树没有的四件事

### P10.1 树是“唯一根 + 父子生成关系”，锚点图是“多 scope + supersedes + evidence 二部图”

树布局的前提是单根、树形父子、深度有意义；锚点图没有唯一根，`part_of` 只表示 scope 归属，`supersedes` 表示代际替代，`evidences` 是锚点—证据二部关系（`clusterIsoGeometry.ts:123-202` vs `layout.ts:84-176, 251-291`；`spec.md:369-377`）。把树 DFS/父均值直接套到锚点图，会伪造不存在的层级。

**HSG 建议**：星座布局用“scope 扇区 + claim_type 环带 + generation 径向层 + evidence 卫星”；不要用树深度决定半径，也不要用“父节点”概念。`supersedes` 用带箭头的代际弧，`evidences` 用细线/卫星，不混成父子边。

### P10.2 集群树没有“证据 / 权威 / 时效 / 世代”，HSG 不能压成 6 桶

集群树的 6 桶是会话生命周期（requested/running/blocked/completed/terminated/unknown），它没有“证据是否支撑”“谁有权断言”“是否过期”“第几代”这些轴（`NOTES.md:50`；`baseline.md:100-136`）。HSG 的模型明确有 `claim_type`、`authority`（human > gn004 > rule_engine > system_auto）、`evidence_state`（SUPPORTED/CONTRADICTED/UNVERIFIED/NO_CLAIM）、`valid_until`、`generation/supersedes`（`spec.md:127-142, 168, 232-247`；`CONTRACT.md:61-79`）。

**HSG 建议**：至少保留四个独立显示位：`claim_type`、`asserted_status/observed_status`、`authority.kind`、`evidence_state`；时效与世代作为第二行。不要用“绿=完成、红=失败”覆盖全部语义；`UNVERIFIED` 不是 `unknown`，`NO_CLAIM` 也不是“没有锚点”。

### P10.3 集群树的“completed”是终态；HSG 的“archived”只是存储处置

集群树 completed 表示执行完成；HSG 的 archive 86 是 legacy 锚点归档：86 = 62 `legacy_placeholder` + 12 `legacy_unbacked` + 12 `legacy_open`；状态分布 74 当前不可判定 / 8 未闭合 / 4 已闭合；authority 多为 `none`，且 `0 supported`（`h13/d/REPORT.md:30-47`；`h13/CONTRACT.md:55-79`；`spec.md:342-358`）。`archived` 绝不等于“可信/已完成”。

**HSG 建议**：任何“成功/闭合”视觉必须同时满足 `status=closed` + `authority∈{human,gn004}` + 有效证据；`archived + none` 用“中性/纸面”材质，不用绿色。默认页先把 74 个不可判定与 12 个无证据讲清楚，再谈 4 个已闭合。

### P10.4 集群树的“跳转/终止”对象是活会话；HSG 没有可终止对象，归档不可写

集群树节点对应真实 eureka 子会话，跳转有真实 `session_id`，终止是治理动作；HSG 锚点是声明/证据，归档是只读投影，`status=archived`、`authority=none`、永不 `SUPPORTED`（`NOTES.md:151-155`；`h13/CONTRACT.md:77`）。因此不能把“终止/重派/留言”搬到 HSG。

**HSG 建议**：HSG 的动作面只有“查看证据 / 查看原文 / 在证据视图定位 / 跳转真实会话（若存在）”；没有终止、没有编辑、没有“重新打开归档”。所有不可用动作都给原因，且归档页不出现可写控件。

### P10.5 集群树用体量讲生命周期，HSG 用尺寸讲 impact；两套语义不能混

集群树明确“高度只表达生命周期，不表达优先级”，且 V10.3 把体高比恒定为 1 以避免误读（`baseline.md:70`；`NOTES.md:53`）。HSG spec 则写“大小=影响，亮度=覆盖，脉冲=变化”（`spec.md:373`），三者叠加会让“大而暗且在闪”的宝石无法解释。

**HSG 建议**：选一个主编码：**尺寸 = impact（影响面）**；`coverage` 只在 hover/详情显示，不用亮度常驻；`change` 只给“最近一个窗口内变化”的锚点（≤1 个脉冲），其余静止。这样既保留 HSG 的语义，又避免四通道互相打架。

---

## HSG 设计 brief 草案（1 页）

> 性质：**设计 brief 草案**，不是已批准方案；视觉方向与交互取舍需人类 [V] 裁决。依据 = 本文 §1–§10 + `h13/d/REPORT.md` 的真实 archive 86 数据。

### 1. 人类任务（10 秒内要回答）

在 archive 86 / active 0 的现场，人类要能回答：**这批锚点里，哪些结论可信？哪些不可判定？证据缺在哪？谁有权断言？哪一代被替代？** 然后能在 30 秒内从 cluster 下钻到单条 claim 的原文、证据、时间线与权威。

### 2. 默认视图（archive 86）

- 布局：左 2/3 星座，右 1/3 详情面板（360px）；顶部 40px HUD，底部 40px 单行 HUD。
- 星座默认 **mid 档**，不是 far（只剩 1 个点）也不是 near（只剩 1 个点 + 空白）：显示 1 个 cluster + 状态分布带 + 4 类关键锚点（evidence_missing / conflict / authority human/gn004 / rollback）。
- 顶部固定 badge：`ARCHIVE · 86 · seq 10161 · generated_at 2026-10-31 03:52 · root sha256:2f0e…`；banner：`归档（非活跃）· 86 · 只读`。
- 底部计数（纯文字，可筛选）：`已闭合 4 · 未闭合 8 · 不可判定 74 · 占位 62 / 无证据 12 / 开放 12`；右侧 `可见 12/86 · 缩放 100%`；不常驻长图例。
- 空态：`archive.total=0` 才显示“当前无簇”；archive>0 绝不显示空态。

### 3. 四层信息

| 层 | 一眼（默认） | 悬停 | 点击/右栏 |
|---|---|---|---|
| L0 范围 | cluster、scope、86 总数、状态分布 | scope 全名、成员数 | 范围摘要、时间跨度 |
| L1 锚点 | gem + claim_type 形状 + 简要名 | claim id、claim_type、asserted_status | claim id、claim_type、generation |
| L2 信任 | 填充=observed_status；外环=authority；halo/虚线=时效 | authority.kind、evidence_state、valid_until | asserted vs observed、authority actor、evidence_state、conflict |
| L3 出处 | 不显示 | 无 | evidence.ref/hash、source_file、原文折叠、时间线/回滚 |

### 4. 自动 LOD / 标签预算

- 档位按**屏幕尺寸**：`r≥18px` 全量（L1+L2）；`10–18px` 只给 claim_type + observed_status；`<10px` 点 + 聚合计数。
- 预算公式沿用 `min(面积 8.5%, 占用, cap)`；1600×980 硬帽 **12**，1100×760 由公式降到 8–10；超出显示 `异常 +N / 证据缺失 +N`。
- 强留：hover/selected > evidence_missing/conflict/rollback > authority human/gn004 > stale > legacy_unbacked > legacy_placeholder > closed。
- 障碍集包含 HUD、右栏、hover 卡、已放标签；标签与宝石间隙 10px；镜头移动 140ms 内成员冻结；上一轮锚点优先；同输入同输出。

### 5. 下钻

- 单击 = 选中 + 320ms 聚焦 + 开右栏；绝不导航。
- 保留上下文：选中 + 证据 + supersedes 前后代 + 同 scope 兄弟（≤10–12）；其余 opacity 0.28；面包屑 `全部 › f37/b7 › E28:r2:webfetch-repro`。
- 右栏首屏：claim id、claim_type、asserted_status、observed_status、authority、evidence_state、valid_until、generation；`原文` 与 `证据` 两条默认折叠。
- 动作：`在证据视图定位`（保留选中）；`打开证据文件`（仅真实路径可解析）；`跳转真实会话`（仅真实 session 存在）；不可用则 disabled + 原因。
- Esc 阶梯：证据抽屉 > 右栏 > 下钻层级 > overlay；焦点归还上一层。

### 6. 视觉方向

- **与 Cherry 一致**：暗色用 Cherry `--color-background/#181818`、`--color-border`、`--color-text-*`、`--color-primary/#00b96b`；去掉紫色星云与多套发光。浅色用 Cherry 白底 + 砂/墨辅助；若保留砂色画布，标注为“画布例外”，HUD/按钮仍用 Cherry 变量。
- **宝石语法**：切面形状 = claim_type（closure 六边 / evidence 菱形 / craft 方 / todo 圆）；填充 = observed_status（可信/不可判定/破损）；外环 = authority（human 实环 / gn004 双环 / rule_engine 虚线 / none 断环）；halo/虚线 = 时效；冲突 = 单段环切口。**不在宝石上写字母/徽标**。
- **标签**：裸字 + 同底色 halo + 短引线；无底板/白框/pill；字号 11.5/11/10.5；`pointer-events:none`；证据名可用等宽字体，但同 halo。
- **HUD**：40px 单行；顶栏 badge + tabs + refresh/close；底栏计数左、缩放/动作右；数字 tabular；所有 hash 只在详情/证据折叠区出现。

### 7. 动效

- archive 86 = **全静态**：0 循环、0 rAF、0 粒子；legacy 宝石不闪、不漂移。
- live：新增锚点 240ms 淡入/升起一次；状态变化 320ms 交叉淡入；选中宝石呼吸 3.2s（仅 1 个，α0.55→1，scale≤1.035）；证据缺失静态虚线断环；变化高亮 1 个周期后静止。
- 相位由 `hash(anchor_id)` 派生，重建不重置；动效不改 x/y/排序/尺寸。
- `prefers-reduced-motion`：全部瞬时，循环=0、粒子=0；提交 `document.getAnimations()` 计数。

### 8. 验收（机器 + 人类）

- **机器**：5 views × {1600×980, 1100×760} × {archive 86, empty, loading, error}；`docOverflow=false`、console/pageerror=0；archive 86 时 gem=86、cluster=1、无“当前无簇”；五视图 nodeCount 精确（87/88/173/87/88）；banner/seq/root 存在；无 fixture 冒充；label≤12、0 重叠、0 出界、follow≤2px；idle 0 无限动画/0 rAF；archived→active、86→85、空视图三类负向必须拒绝。
- **红先证**：至少 6 条两跑制（RED=AssertionError，GREEN=通过）；器械自检含 selector 命中、stage 尺寸、pointer 三事件、保护面 hash、端口 owner。
- **人类**：10 秒内能指出“74 个不可判定 / 12 个无证据 / 4 个已闭合”；能下钻到单条 claim 并解释 authority 与 evidence；观感上不出现“深空紫 + HUD 重叠 + 单宝石空白页”。

---

### 附：本文引用的关键证据索引（便于复核）

- 冻结意图：`test_reports/f27/redesign/v10.3-frozen/NOTES.md`；`test_reports/f27/redesign/design/{baseline,interaction,motion-labels,v10-converged,variants}.md`；`test_reports/f27/redesign/w1b_topology_reoptimization.md`。
- 生产实现：`modules/模块12_集群树可视化/src/view/{ClusterTreePanel,ClusterTreeCanvas,ClusterTreeHudTopBar,ClusterTreeHudBottomBar,LabelLayer,NodeDetailCard,ClusterTreeArchive}.tsx`；`src/domain/{labelSolver,clusterIsoGeometry}.ts`；`R0_CONTRACT.md`。
- HSG 现状：`test_reports/f37/hsg/h13/d/REPORT.md`；`test_reports/f37/hsg/h13/CONTRACT.md`；`test_reports/f37/hsg/h13/d/shots/product-archive-{default-86,detail-anchor}.png`；`modules/模块13_Homura-s-gun锚点契约/ui/react/src/{theme,scene,layout,state}.ts`；`.../components/Hud.tsx`；`.trae/specs/f37-homura-s-gun/spec.md:369-383`。
- 外壳 token：`cherry-studio-v1.9/src/renderer/src/assets/styles/color.css:13-34, 73-105`。
