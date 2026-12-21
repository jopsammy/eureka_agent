# G4 视觉系统 · R4 组报告（V10.3 冻结基线）

> 组 lead：G4（子代理承载）｜日期：2026-10-24｜阶段：W1-β / R4（R4-1~R4-7）
> **结论级别：R4 组内交付完成（组件级通道 A 全绿）；W1-β / R4 整体闭合未宣称 —— 真机（通道 B）归 R5。**

## 一、基线与边界

| 项 | 值 |
|---|---|
| 视觉唯一基线 | `test_reports/f27/redesign/v10.3-frozen/`（只读） |
| 冻结完整性 | 开工前 **32/32** SHA256 复算全等；收口后 **32/32** 仍全等（未修改） |
| 契约真相源 | `test_reports/f27/v10_3_contract/m13/{contract.md,fixtures.json,dom_anchors.json}` |
| 组级契约 | `test_reports/f27/r4/G4_GROUP_CONTRACT.md` |
| 改前快照 | `test_reports/f27/r4/snapshots/pre/`（27 文件 + `SHA256SUMS.txt`） |
| 写面外改动 | **0**（快照比对 + mtime 复核：组件/服务层仅 11 个生产文件变更，均在授权写面；`R0RedF2ClickV103`、`clusterIso.test`、`clusterTree.ts` 等 22 个快照文件哈希不变） |
| 未触碰 | `public/**`、`opencode/**`、`.trae/specs/**`、`AGENTS.md`、`current-note.md`、`vitest.config.ts`、冻结目录；未启停 dev/核/桥 |

## 二、V10.3 契约映射（必须机判项）

| 契约 | 要求 | 生产落点 | 机判证据 |
|---|---|---|---|
| **C2** 立方体状态语法 | 9 态/6 桶；材质/几何/光照/接地影/动效；无图例/托盘/状态镜/glyph；节点内 `<rect>`=0；`betaFor=1`；failed≠cancelled | `CubeNode.tsx:26`（`G4_TOKENS`）`:90/94/98`（edge/fresh/geometry）`:157`（`Cube`）`:191-192`（真实缺角）`:221-225`（grammar 属性）`:513`（SolverRing）；`clusterIsoGeometry.ts:26`（`betaFor`）；`CubeNode.tsx:178`（`H = betaFor(state)*L`，体高恒定） | `R4CubeGrammar.r4`（19）· `R0RED-C2-01/02/03/04` 转绿 · `R0GREEN-C2-05` |
| **C6** 节点卡与跳转 | 点击=聚焦 50% 居中（320ms）+ 开卡；卡 6 字段 + 原始任务/汇报两收纳；跳转=真实 `session_id` | `ClusterTreeCanvas.tsx:64`（`R4_FOCUS_MS=320`）`:66`（下限 1.35）`:280+`（`handleSelect`）`:429`（`data-camera-focus`）；`ClusterTreeCard.tsx:282`（output kind）`:412`（`NodeDetailCard`）`:533/544`（两收纳）`:558`（`data-jump-session`） | `R4CameraLayout.r4`（8）· `R4CardJump.r4`（15）· `R0RED-C6-01/02` 转绿 |
| **C7** 镜头与标签 | 1600 22/24、1100 13/18；跟手 ≤2px；非全屏 0 常驻/hover ≤4；190ms 空窗禁止 | `labelSolver.ts:53`（cap）`:72`（`labelBudgetFor`）`:92`（既有求解不变）；`LabelLayer.tsx:183`（`ClusterLabelLayer`）`:435`（`data-label`）`:443`（`data-follow-error`）；`ClusterTreeCanvas.tsx`（相机→标签同 tick） | `R4LabelMotion.r4`（11）：1600 `22/24` rendered 22；1100 `13/18` rendered 13；follow error `[0,0]` |
| **C8** 动效/背景/LOD | running 呼吸+弧+粒子；settling 一次性；idle 静止；reduced 全停；无泄漏 | `CubeNode.tsx`（sweep/orbit/一次性 keyframes + `prefers-reduced-motion`）；`ClusterTreeCanvas.tsx`（边粒子/gating/`BackgroundFx`，`BG_PARTICLE_COUNT=20`） | `R4LabelMotion.r4`：running 5 → sweep/arc 各 5；全 completed → idle 静止、flow/bg 0；reduced → 0 |
| **C9** 信息层 | 6 桶纯文字计数（守恒）、筛选、全屏、380 无溢出 | `ClusterTreeHud.tsx:168`（`data-status-count-sum/total`）`:208`（`data-status-count`）`:231`（footer/fs 态）；`ClusterTreeCanvas.tsx:98`（`toggleClusterFs`）`:338`（`[data-cluster-fs-toggle]`） | `R4Hud.r4`（7）：6 按钮/纯文字/守恒；`R4CameraLayout.r4`：380 `scrollWidth ≤ 380`、`body[data-fs]` 往返；`R4LabelMotion.r4`：预算随画布 |
| **C3/C4**（R4-5/R4-8 侧） | M0/M1/M2 缩略只读；三族 + unknown 单列；**主树物理零治理节点** | `ClusterTreeArchive.tsx:171/137/223/260/296`（组件）+ `ClusterTreePanel.tsx:120/140`（`governance.main` + `excludeIds`）+ `ClusterTreeIso.tsx:69-96/109`（布局前过滤）+ `ClusterTreeCanvas.tsx:291/361`（渲染前过滤）；`GovernanceDock.tsx:111/137/150/162` | `R4ArchiveGovernance.r4`（16）：治理 g1/g1a/u1 不在主树、业务 b1/b1a 在、stats total=2、缩略图 node/label=0、unknown 单列、整页 `[data-gov-node]`=0 |

**DOM 双命名**（组契约 §二）：生产保留 `data-cluster-*`，并存 V10.3 canonical（`data-node`/`data-state`/`data-body-ratio`/`data-edge-style`/`data-focused`/`data-label`/`data-status-count`/`data-fs`/`data-readonly`/`data-thumb`/`data-panel`）。

## 三、叶交付与证据

| 叶 | 子 task_id（逐字） | 生产写面（file:line 关键） | RED | GREEN |
|---|---|---|---|---|
| **R4-1** 立方体语法 | `ses_e961ede6effezV8CNSEEcqJz8a` | `CubeNode.tsx:26/90/94/98/157/191/221/513`；`clusterIsoGeometry.ts:26`；`ClusterTreeHud.tsx`（删图例 + body grammar effect） | `red/R4-1_cube_red.log`：**14 failed / 19**，14×`AssertionError` | `green/R4-1_cube_green.log`：19/19；`R4-1_regression.log` 13/13；`R4-1_extra_related.log` 24/24；typecheck/oxlint rc 0 |
| **R4-2** 镜头/布局/全屏/380 | `ses_e961eaadbffe8ON4mGx2tqEBW0` | `ClusterTreeCanvas.tsx:64/66/73-98/191-196/280/327/338/349-354/377/411-438`；`ClusterTreePanel.tsx:74/97-170`；`ClusterTreeTrigger.tsx:348-358`；`ClusterTreeCard.tsx:280/412`（卡壳，后由 R4-4 完整化） | `red/R4-2_camera_red.log`：**7 failed / 8** | `green/R4-2_camera_green.log`：8 files / 61；typecheck rc 0 |
| **R4-3** 标签/动效/背景 | `ses_e96143a52ffe9BOo0Ao89htweC` | `labelSolver.ts:22-84`（预算；`solveLabelPlacement` 未改）；`LabelLayer.tsx:109/118/132/183/354/435/443`（预算/评分/跟手/hover 3 项）；`ClusterTreeCanvas.tsx`（hover 迟滞/motion gating/`BackgroundFx`/标签层同 tick） | `red/R4-3_label_red.log`：**11 failed / 11** | `green/R4-3_label_green.log`：10 files / 93；`extra_related` 25/25；typecheck/oxlint rc 0 |
| **R4-4** 卡片/跳转 | `ses_e96141ba0ffevgfdrTwrKs34Ep` | `ClusterTreeCard.tsx:282/315/356/378/394/412/504-531/533/544/558/572`（6 字段、两收纳、内置 markdown、跳转/禁用、沙色卡） | `red/R4-4_card_red.log`：**11 failed / 15** | `green/R4-4_card_green.log`：6 files / 69 |
| **R4-5** 归档/治理 | `ses_e96095c2effeZkuBTYQstWYgN5` | `ClusterTreeArchive.tsx:86/119-164/195-201/223/236-245/256-290/296`；`GovernanceDock.tsx:23/30/38/49`（原样保留）`:67/111/137/150/162`（新增） | `red/R4-5_archive_red.log`：**9 failed / 11** | `green/R4-5_archive_green.log`：6 files / 81；typecheck rc 0 |
| **R4-6** HUD/计数/筛选 | `ses_e96093f15ffeIJrA9cKbYIDNJd` | `ClusterTreeHud.tsx:38/64/117-137/147-166`（六条筛选全局规则）`:168-229`（6 桶/守恒）`:231-251`（footer/fs 态） | `red/R4-6_hud_red.log`：**6 failed / 7** | `green/R4-6_hud_green.log`：7 files / 59 |
| **R4-7** 集成 | `ses_e9603eee2ffea5XYQIt4qLF4n2` | `ClusterTreeIso.tsx:39-50/78-90/96/107/117/138-146`（沙色壳 + archive opt-in）；`ClusterTreePanel.tsx:42-54/61-68/108-125/146-167/192-224`（治理 chip 默认折叠/只读/卡片接线）；`CubeNode.tsx:508-528`（SolverRing 沙色）；`ClusterTreeTrigger.tsx:314-418` | `red/R4-7_integration_red.log`：1 failed（归档区未接线） | `green/R4-7_integration_green.log`：1/1；**合并批 `green/R4-7_merged.log`：20 files / 219 tests**；typecheck web/node rc 0；oxlint rc 0 |
| **R4-8** 残余收口 | `ses_e95f946dcffeqQqy5WhPWqYpFu` | `ClusterTreePanel.tsx:110-120/140/142-163/185`（`treeVm=governance.main` + 只认 identityOf + archive 常驻 + detailOf）；`ClusterTreeIso.tsx:61-96/109/113-117`（`excludeIds` 布局前过滤 + stats 重算）；`ClusterTreeCanvas.tsx:260/291/361/479`（第二道防御）；`ClusterTreeArchive.tsx:99/185/204/218-219/313-317`（`sceneReadonly` + M2 空态）；`ClusterTreeCard.tsx:414/423-439/496-531/625`（`NodeDetailSource`：task/decision/anchorPath/createdAt/tools/last，`wired|live|unavailable`）；`ClusterTreeTrigger.tsx:102-107/131-133/161-163/240-269/355-356`（真实 identityOf/detailOf 注入） | `red/R4-8_residuals_red.log`：**9 failed / 26**，8×`AssertionError` | `green/R4-8_residuals_green.log`：35/35（ArchiveGovernance 16 / CardJump 18 / Integration 2）；**合并批 `green/R4-8_merged.log`：20 files / 228 tests**；typecheck web/node rc 0 |

> 组 lead 独立复核（非叶自述）：合并批 **20 files / 219 tests passed**（`logs/g4_final_merged_after_nodeid.log`，rc 0，8.3s）；`tsconfig.web.json` rc 0（`logs/g4_typecheck_web_final.log`）、`tsconfig.node.json` rc 0（`logs/g4_typecheck_node_final.log`）；冻结 32/32 复算全等。
> 组 lead 追加修正：`ClusterTreeCanvas.tsx:206` 传 `nodeId={node.id}`，落实 V10.3「逐节点 id 哈希相位」（R4-1 残余 #2）；修正后合并批仍 219/219 绿。
> R4-8 收口后组 lead 复跑：**20 files / 228 tests passed**（`logs/g4_r48_final_merged.log`，rc 0，9.9s）；typecheck web rc 0（`logs/g4_r48_typecheck_web.log`）、node rc 0（`logs/g4_r48_typecheck_node.log`）；冻结仍 32/32。
> R4-8 后组 lead 追加修正：**归档入口常驻**（`ClusterTreePanel.tsx:142-163` 去掉 `archiveHistory !== undefined` 条件 ⇒ 生产路径不传 history 也有 M0 + 历史/M2 空态），并补测试 `R4-8-B0`（ArchiveGovernance 16 用例）；复跑 9 files / 100 tests + 合并批 228/228 全绿。

## 四、合并批复跑清单（全绿）

`R4CubeGrammar.r4`(19) · `R4CameraLayout.r4`(8) · `R4LabelMotion.r4`(11) · `R4CardJump.r4`(18) · `R4ArchiveGovernance.r4`(16) · `R4Hud.r4`(7) · `R4Integration.r4`(2) · `R0RedF2ClickV103.r0red`(9) · `ClusterTreePanel.f27b1`(10) · `ClusterTreeActions.f27f`(9) · `ClusterTreeArbitration.f27b6`(5) · `ClusterTreePanelF6.f27f6`(1) · `ClusterTreeViewport.f27e`(9) · `ClusterTreeTrigger`(11) · `ClusterTreeStateIntegration.r1`(…) · `R2TerminationAtomic.r2`(18) · `clusterIso.test`(…) · `R3TurnOrigin.r3`(24) · `R3GovernanceGroup.r3`(…) · `R3TruncationOrphan.r3`(…) = **228 passed / 0 failed**（R4-8 收口后；`logs/g4_r48_final_merged.log`）。

反向锁改写（留旧引文）：`ClusterTreePanel.f27b1.test.tsx:13-48` 保留旧「点击→`NAVIGATE_SUBAGENT`+navChain」三案原文，`:49` 写明 V10.3 失效原因，新断言改为「点击不导航 + 聚焦 + 开卡」「跳转按钮才导航」「孤儿不伪造 navChain」；统计/空树/孤儿计数断言原样保留。`R0RedF2ClickV103` **未改**（哈希与快照一致）并转绿。

## 五、明确偏差（受控，已登记）

1. **卡片同步开启**：V10.3 样张在 320ms 相机动画结束后开卡；`R0RED-C6-02`（冻结红基线，不可改）要求 `fireEvent.click` 同 tick 断言 `[data-panel="input"]` ⇒ 生产**卡与相机并行**，相机仍 320ms（`data-focus-ms="320"`）。
2. **标签预算密度系数**：任务书给 `ceil(cap*density)`，`ceil(18*.72)=13` 但 `ceil(24*.92)=23`（与 22 冲突）；实现取 `round`，同时复现 `22/24` 与 `13/18`（`labelSolver.ts:72` 注释登记）。
3. **hover 3 项归属**：按「hover 属标签层」由 R4-3 落在 `LabelLayer`（`data-hover-field="runtime|tools|last"`），R4-4 负责卡片字段/收纳/跳转。
4. **`data-follow-dx/dy`**：按样张语义 = 标签相对节点锚点偏移；**误差**另以 `data-follow-error` 表达（实测 0）。`dom_anchors` 对 `data-follow-*` 的 `lte 2` 字面读法不成立，已在测试中以 `data-follow-error` 钉 ≤2。
5. **治理节点物理剔除**（R4-8 已实现）：主树一律渲染 `partitionClusterTree(vm).main`；治理/unknown 只进 dock。分类**只认** `identityOf → governanceFamilyOf`，已删除 `displayName/role` 猜测（防伪造）。`ClusterTreeIso`（布局前）+ `ClusterTreeCanvas`（渲染前）双层防御；root 永不剔除。
6. **归档入口常驻**（R4-8 已实现）：不再 caller opt-in；`archiveHistory` 缺省 ⇒ 历史/M2 空态，M0 由真实 VM 构建；内联归档 `sceneReadonly=false`（不写 `body[data-readonly]`）。
7. **全屏**：`body[data-fs]` + 面板根 `data-fs` 模拟（同冻结 NOTES §8-4）；真实桌面全屏窗口未测。

## 六、残余与未接线（如实，不冒充）

> **2026-10-24 R4-8 收口**：原 #2（卡片数据）/ #3（归档 opt-in）/ #4（治理身份 + 物理剔除）已收口或部分收口，状态见下表；未收口项逐条保留。

| # | 项 | 收口状态 | 事实 |
|---|---|---|---|
| 1 | **真机（通道 B）** | **未收口（归 R5）** | MDLT 提示词注入、CDP、真实观感/体感、`data-nav-current`、深树密度、真实全屏窗口 —— 本轮未跑；组件测试绿 ≠ 真机视觉通过 |
| 2 | 卡片 `task` / `decision` / `anchorPath` / `createdAt` | **已接线** | `ClusterTreeTrigger.tsx:253-266` 从 `delegatedSessions` 构造 `detailOf`（`block.task/decision/anchorPath` + `child.created_at`）→ Panel → Card；有源即真值（`data-field-state="wired"/"live"`） |
| 2b | 卡片 `tools` / `lastCommand` | **仍无源** | `SubagentMessageBlock` / `ChildSessionEntity` 均无该字段 ⇒ 一律 `—` + `unavailable`（`title` 说明），**未编造** |
| 2c | 卡片终态 `耗时` | **部分** | `ChildSessionEntity` 只有 `created_at`、无结束时间 ⇒ 终态 `—`（unavailable）；运行中给「运行 N」`live` |
| 3 | **归档生产消费** | **已收口** | Panel 归档入口常驻（`[data-cluster-archive-toggle]`），挂载时 `buildTurnArchive` 从真实 VM 构建 M0；历史/M2 无源即空态；`sceneReadonly=false` 不污染主树 |
| 3b | 归档历史源 | **仍缺** | 生产尚无历史回合存储 ⇒ `archiveHistory` 缺省，历史列表与 M2 显示空态（不伪造） |
| 4 | **治理身份 / 物理剔除** | **已收口** | Trigger 注入 `identityOf`（`child ?? block.subagent`）→ `governanceFamilyOf`；主树 `governance.main`；未知/启发式猜测已删除 |
| 5 | `body[data-readonly]` | **已收敛** | 仅独立归档场景（`sceneReadonly=true`，默认）设置；Panel 内联归档为 `false`；卸载清理 |
| 6 | 1100 pinned ≤3 | **未逐条机判** | pinned 仅在间隙 >22px 出现；本轮只钉 `13/18` 与跟手 ≤2px |
| 7 | reduced-motion | **注入验证** | 以 `matchMedia` 注入，非真实 OS 偏好 |
| 8 | `act(...)` stderr | **既有噪声** | Viewport/LabelLayer/CardJump 场景；非失败 |
| 9 | 视觉取证 | **R5** | 仅 R4-7 红跑截图（其 HUD 黑底系沙色壳修复前），不作收口证据 |

## 七、回退方案

| 对象 | 回退 |
|---|---|
| 生产 11 文件 | `test_reports/f27/r4/snapshots/pre/<mirror>` 逐文件覆盖（SHA256 见 `SHA256SUMS.txt`） |
| R4-8 收口批（7 生产 + 3 测试） | `test_reports/f27/r4/snapshots/pre_r4_8/<mirror>` 逐文件覆盖（11 文件 + `SHA256SUMS.txt`） |
| `ClusterTreePanel.f27b1.test.tsx` | 同上快照（旧 V10.3 前口径；R4-8 未改，哈希一致） |
| 新增 7 个 R4 测试 | 删除文件即可（vitest 预登记条目不产生运行副作用） |
| 整体回退 | 恢复 27 个 pre 快照 → 复跑 `logs/g4_final_merged_after_nodeid.log` 同清单应回到 R4 前基线（R0RED 5 红）；仅退 R4-8 → 恢复 `pre_r4_8` 11 文件，合并批应回到 219/219 |

## 八、结论

- R4 组内交付完成：**C2/C6/C7/C8/C9（+R4-5 侧 C3/C4）全部有生产落点 + 机判测试**；R4-8 收口三项残余（治理物理剔除 / 归档常驻消费 / 卡片真实源接线），7 个 R4 测试文件共 **81 用例**，合并批 **228/228** 绿，typecheck web/node rc 0，冻结 32/32 未动。
- **不宣称 W1-β / R4 整体闭合**；不把组件测试绿当真机视觉通过。真机与观感裁决归 R5；GN-004 独立审查与人类门由上级/主线程发起。
