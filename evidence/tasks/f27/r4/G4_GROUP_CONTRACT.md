# G4 视觉系统组级契约（R4 · V10.3 冻结基线）

> 组级语义层 owner：G4 lead（子代理）。本文件是 R4-1~R4-7 各叶的**共同判据**；叶不得自行改写口径。
> 唯一视觉基线：`test_reports/f27/redesign/v10.3-frozen/`（**只读**，SHA256 32/32 已复算）。
> 契约真相源：`test_reports/f27/v10_3_contract/m13/{contract.md §4,fixtures.json,dom_anchors.json}`。
> 改前快照：`test_reports/f27/r4/snapshots/pre/`（27 文件 + SHA256SUMS.txt，2026-10-24）。
> 本轮**不跑 MDLT/CDP 真机**（真机归 R5）；只跑 `renderer-browser` 组件测试。

---

## 一、沙色 token（唯一来源 = `CubeNode.tsx` 的 `G4_TOKENS`）

取自冻结样张 `index.html:16-34`（`body[data-theme="sand"]`）。组件一律 import `G4_TOKENS`，
不得就地另立色值。深色旧 token（`#0b0b0c` / `#e8e4dc` / `#8a857c` / `#8fa3c8`）**一律退役**。

```
stage1 #F3ECDF  stage2 #E8DDCA  stageSolid #EDE4D4
top #EADDC8     left #CDBB9F    right #F7F0E4
ink #3B352B     inkSoft #4A4337 muted #6F6455 faint #8F8270
line rgba(90,74,52,.17)  lineStrong rgba(90,74,52,.30)
raised rgba(120,96,64,.075)  raised2 rgba(120,96,64,.13)
panel #2D2821   panel2 #373127  panelInk #F2E9DA  panelMuted #B9AC97
panelLine rgba(231,219,197,.16)
shadow #5A4A34  halo rgba(237,228,212,.90)
amber #B4762F   amberSoft #C99A5A  amberDeep #8E5A22
rust #A5543E    rustDeep #8A4A3A
ok #54724F      danger #A5543E
branchA #5F7F99 branchB #7E8A5E branchC #9C7B66 branchD #5F8A7A
soil #8F7552    slot #B7A07A   slotDeep #9E8661
```

## 二、DOM 属性双命名（生产 = `data-cluster-*`，V10.3 canonical 并存）

`clusterTree`/`navPath`/既有测试依赖 `data-cluster-*`，**不得删除**。V10.3 锚点选择器
（`dom_anchors.json`）在节点/标签/计数/画布上**并存**：

| 位置 | 既有（保留） | V10.3 canonical（新增） |
|---|---|---|
| 节点根 | `data-cluster-node` `data-cluster-state` `data-cluster-bucket` `data-cluster-depth` `data-cluster-role` | `data-node` `data-state` `data-bucket` `data-body-ratio="1"` `data-edge-style="solid\|dashed"` `data-focused="true\|false"` `data-selected="1\|0"` |
| 立方体（节点根内） | — | `data-state-grammar="material"`（body）· `data-fresh="1"`（一次性入场）· `data-highlight-sweep` · `data-orbit-arc` · `data-cut="failed-left\|cancelled-right\|open"` · `data-status-icon` **必须 0** |
| 标签 | `data-cluster-label` | `data-label` `data-label-tier` `data-follow-dx` `data-follow-dy` |
| 计数 | `data-cluster-stat[-*]` | `data-status-count="<bucket>"`（**6 个纯文字按钮**；无 swatch/glyph） |
| 画布/外壳 | `data-cluster-iso-stage` | `body[data-state-grammar="material"]` · `body[data-label-budget]` · `body[data-fs]` · `body[data-readonly]` |

`data-focused` 与 `data-selected` 同源（选中即聚焦）；`data-cluster-*` 的既有语义/计数口径**不变**。

## 三、立方体状态语法（9 态 / 6 桶；`betaFor()=1`）

桶由 `bucketOfState` 唯一派生（`requested|running|blocked|completed|terminated|unknown`），
**不得在组件内另立映射**。状态细分只看 `node.state`（9 值）。

| state | 几何 / 材质 / 光照 / 接地影 | 机判锚点 |
|---|---|---|
| `requested` | 面 `fill-opacity .20` + 顶/侧虚线 + 虚线接地环 | `data-edge-style="dashed"` |
| `spawning` | `fill-opacity .55`；`riseIn 620ms` **一次性**（不循环） | `data-fresh="1"` |
| `running` | 实心 + 右侧面移动高光（3.2s）+ 外侧单弧（`pathLength=360`，6.2s 闭环，90° 段）+ 右面呼吸（3.2s）+ 边粒子（1 粒/流动边，18 px/s） | `[data-highlight-sweep]` `[data-orbit-arc]` |
| `settling` | 高光收束 + 弧渐隐各 620ms，**只播一次** | 同上（animation-iteration-count=1） |
| `blocked` | 半透明琥珀磨砂（`.mat-frost`）+ 柔边 blur + 大散影；无点纹/斜纹/描边 | `data-state="blocked"` |
| `succeeded`（桶 completed） | 实心哑光稳定；无扫光、无弧、无符号 | 循环高光/弧 = 0 |
| `failed` | 去饱和石质 + **真实缺角（顶面+左面一起切）** + 断影 | `data-cut="failed-left"` |
| `cancelled` | 褪色旧纸 + **真实剪切缺角（顶面+右面一起切）** + 一次性沉降 | `data-cut="cancelled-right"` |
| `unknown` | 右面缺失 + 上/侧虚线 + 断影 | `data-edge-style="dashed"` |

- 节点内 `<rect>` **= 0**（只用 `polygon`/`path`/`ellipse`）。
- `failed` 与 `cancelled` 必须**物理不同**（不同缺角边 + 不同 filter + 不同接地影），不能同形换色。
- 无图例 / 托盘 / 状态镜 / glyph / 角色 Icon / StateDot。选中态只能有 `focus-ring`（不是状态符号）。
- `betaFor()` 恒 1：立方体高不随缩放/LOD/状态变化；`data-body-ratio="1"` 恒真。

## 四、镜头 / 布局 / 全屏 / 380

- **点击 = 选中 + 聚焦**：`animateCam(320ms)` 把节点移到安全区 **50% 居中**，动画**结束后**开卡；
  **不得** `onNavigate` / `NAVIGATE_SUBAGENT`。回退一级 / Esc 关闭卡。
- 聚焦 `k` 有下限（`1.35`），**不把整图 fit 当点击结果**。
- **全屏**：`body[data-fs="true"]`（`data-fs` 亦在面板根）；进入/退出后标签预算重算；
  退出后常驻标签归 0（非全屏默认 0 常驻，hover/选中聚焦链 ≤4）。
- **380**：面板/画布 `scrollWidth <= clientWidth`，无横向溢出；`<620px` 隐藏非必要栏段（同冻结样张 `:489-513`）。
- 画布底色 = 沙色 stage + 双 60° 细网格 + 底部暖 pool（`index.html:37-44`）；轨道线 `line`。

## 五、标签求解 / 跟手 / 预算

- 预算公式（冻结 `index.html:1634-1645`，`MAXFULL=24`）：面积预算 `area*.085/1680`、
  占用预算 `n<=32?n:ceil(n*.5)`、cap `min(24,max(8,round(24*sqrt(area/1312000))))`；
  `k<0.55 → ≤12`；`k>1.6 → cap+4`；下限 4。**非全屏预算 0（常驻）**，hover/选中/焦点链强留 ≤4。
- 目标档位：1600 全屏 **22/24**（pinned 0）、1100 全屏 **13/18**（pinned ≤3，溢出进 HUD）。
- 跟手：标签 `transform` 与相机同一 tick 重投影；`data-follow-dx/dy` ≤ **2px**；
  **禁止** 190ms 淡出/空窗与 opacity 过渡；停手 160ms 后才允许重解成员。
- 标签 = 裸字 + 同底色 halo + 短引线（≤22px；pinned ≤260px），无底板/白框/`pointer-events` 底板。
- 异常（blocked/failed/cancelled）与焦点链**强留**；溢出数进 HUD `异常 +N`。

## 六、动效 / 背景 / 静止

- running：呼吸 + 弧 + 边粒子（父→子）；`settling` 一次性；idle/archive/replay **静止**（0 循环/0 粒子）。
- `prefers-reduced-motion: reduce` ⇒ 全部动画/过渡 none，**不生成**粒子/SMIL；`data-motion-*` 计数 0。
- 背景 = 20 个远距微立方（footprint 6–26px，侧面高 = 1 边长）+ 3 条极淡等高线；非 live 时空 `innerHTML`
  （无泄漏）。卸载/切场景必须清空，不留定时器/动画。
- 一切一次性动画 `animation-iteration-count: 1`，不得 `infinite`。

## 七、信息层 / 卡片 / 归档 / 治理

- HUD：上下栏真实信息；**6 桶纯文字计数**（守恒 = total）；点击计数 = 筛选（再点归零）；
  无图例 glyph；全屏开关。
- 卡片字段 6 项：名称 / 上级 / 分支 / 耗时 / 工具量 / 最后命令；两条 `details` 收纳
  `[data-panel="input"]` / `[data-panel="output"][data-output-kind=...]`，默认折叠。
  **数据未接入的字段如实写 `—` / `未接入`，禁止编造**。
- 跳转：`onNavigate(node.id)`（`node.id` 即真实 eureka 子会话 id）；根节点/无回调 ⇒ 禁用 + `title` 说明；
  **禁止映射会话/造页**。
- 归档 M0（当前回合缩略拓扑）/ M1（历史行缩略）/ M2（回合拓扑图，只读）：缩略图内
  `[data-thumb] [data-node]=0`、`[data-thumb] [data-label]=0`；只读 `data-readonly="true"`。
- 治理 dock：4 字段（治理/运行/阻塞/最深）+ 三族（Geass/Homura/GN-004）+ unknown 单列；
  主树 `[data-gov-node]=0`。三族数据源 = `governanceGroup.ts`（R3 已就绪），不得自造。

## 八、测试 / 证据纪律（每叶必守）

1. 只跑 `renderer-browser`：`python test_reports/f27/r4/tools/run_vitest.py --out <log> <files>`（单次 ≤5min）。
2. **红先证**：先写测试 → 当前代码必红（`test_reports/f27/r4/red/<leaf>_red.log` 含 `AssertionError`）→
   再实现 → 绿（`test_reports/f27/r4/green/<leaf>_green.log`）。两跑制 + 反事实断言 `expect(()=>...).toThrow()`。
3. 器械自检：断言目标锚点 `querySelectorAll(...).length > 0`（观测动作确实发生），再断言内容。
4. `vi.mock` 只用 `@renderer/...` alias 形式，导出面必须完整（含 `EventService` 的 `EVENT_NAMES`/`EventEmitter`）。
5. 既有测试**反向锁**改写（如 `ClusterTreePanel.f27b1` 的「点击→NAVIGATE」）：必须**保留旧表述引文**注释 +
   加负例；不得静默删断言。
6. 不得写 `public/**`、`opencode/**`、`.trae/specs/**`、`AGENTS.md`、`current-note.md`、`vitest.config.ts`、
   冻结目录；不得重启共享核/桥/dev。

## 九、波次与叶（owner / 写面 / 测试 / 闸门）

| 波 | 叶 | 写面 | 测试 | 闸门 |
|---|---|---|---|---|
| W1 | **R4-1 立方体语法** | `CubeNode.tsx` `clusterIsoGeometry.ts` `ClusterTreeHud.tsx`(删图例+body grammar) | `R4CubeGrammar.r4.test.tsx` | R0RED-C2-01/02/03/04 转绿；`ClusterTreePanel.f27b1` 不回归 |
| W1 | **R4-2 镜头/布局/全屏/380** | `ClusterTreeCanvas.tsx` `clusterIsoLayout.ts` `ClusterTreePanel.tsx` `ClusterTreeTrigger.tsx` `ClusterTreeCard.tsx`(卡壳) | `R4CameraLayout.r4.test.tsx` | R0RED-C6-01/02 转绿；1600/1100/380 无溢出 |
| W2 | **R4-3 标签/动效/背景** | `LabelLayer.tsx` `labelSolver.ts` + 动效样式（Canvas 内 flow/bg 由 R4-2/R4-3 协商，R4-3 只加 gating 与背景） | `R4LabelMotion.r4.test.tsx` | 22/24、13/18、≤2px、idle 静止、reduced 全停、无泄漏 |
| W2 | **R4-4 卡片/跳转** | `ClusterTreeCard.tsx` | `R4CardJump.r4.test.tsx` | 6 字段 + 两收纳 + 真实 session 跳转 + 禁用说明 |
| W2 | **R4-5 归档/治理** | `ClusterTreeArchive.tsx` `GovernanceDock.tsx` | `R4ArchiveGovernance.r4.test.tsx` | M0/M1/M2 + 只读 + 三族/unknown + 主树零治理 |
| W2 | **R4-6 HUD/计数/筛选** | `ClusterTreeHud.tsx` | `R4Hud.r4.test.tsx` | 6 桶文字计数守恒 + 筛选 + 全屏；无图例 |
| W3 | **R4-7 集成** | `ClusterTreePanel/Trigger/Iso` + 合并批 | `R4Integration.r4.test.tsx` | 合并批复跑 + typecheck |
| W4 | **R4-8 残余收口** | `Panel/Trigger/Iso/Canvas/Archive/Card`（治理物理剔除 / 归档常驻 / 卡片真实源） | 追加至 `R4ArchiveGovernance`/`R4CardJump`/`R4Integration` | 合并批 228/228 + typecheck + 冻结 32/32 |

> W1 两叶并行；W2 三叶并行（写面互不重叠：HUD 归 R4-6，Card 归 R4-4，Archive/Dock 归 R4-5，
> Label/labelSolver 归 R4-3）；W3 单 owner 串行。R4-1 先落 HUD 图例删除，R4-6 继承并保留
> `data-state-grammar` 与「无图例」不变量。
>
> **执行期调整（2026-10-24，组 lead 裁定，已留痕）**：
> 1. `hover 3 项`（runtime/tools/last）实现落 `LabelLayer.tsx`（hover 属标签层）→ 归 **R4-3**；
>    R4-4 专注卡片 6 字段 / 两收纳 / 跳转。
> 2. 背景与 motion gating 落 `ClusterTreeCanvas.tsx`（R4-3 在 W2 串行追加，W1 已收口后写入）。
> 3. R4-7 集成层**不**物理剔除治理节点（仅不标 `data-gov-node`），物理分区留后续裁决。

## 十、台账（task_id 逐字回填）

| 叶 | subagent_type | actual agent id (task_id) | 状态 |
|---|---|---|---|
| R4-1 | general | `ses_e961ede6effezV8CNSEEcqJz8a` | 交付完成（19/19；R0RED-C2 转绿） |
| R4-2 | general | `ses_e961eaadbffe8ON4mGx2tqEBW0` | 交付完成（R0RED-C6 转绿，8 files/61） |
| R4-3 | general | `ses_e96143a52ffe9BOo0Ao89htweC` | 交付完成（22/24、13/18、≤2px、reduced 全停） |
| R4-4 | general | `ses_e96141ba0ffevgfdrTwrKs34Ep` | 交付完成（6 字段/两收纳/真实 session 跳转） |
| R4-5 | general | `ses_e96095c2effeZkuBTYQstWYgN5` | 交付完成（M0/M1/M2 + 三族/unknown 单列） |
| R4-6 | general | `ses_e96093f15ffeIJrA9cKbYIDNJd` | 交付完成（6 桶守恒/筛选/沙色 HUD） |
| R4-7 | general | `ses_e9603eee2ffea5XYQIt4qLF4n2` | 交付完成（合并批 20 files/219 绿） |
| R4-8 | general | `ses_e95f946dcffeqQqy5WhPWqYpFu` | 残余收口（治理物理剔除 / 归档常驻 / 卡片真实源；合并批 228/228） |

> 收口（2026-10-24）：合并批 `logs/g4_r48_final_merged.log` = 20 files / 228 tests passed（rc 0）；
> `typecheck:web` / `typecheck:node` rc 0（`logs/g4_r48_typecheck_*`）；冻结 32/32 未改；
> R4-8 快照 `snapshots/pre_r4_8/`（11 文件）。**组内交付完成；W1-β / R4 闭合未宣称**，
> 真机（通道 B）与 GN-004 / 人类门归 R5 与上级。详见 `G4_REPORT.md`。
>
> **R4-8 语义增补**：① 主树 = `partitionClusterTree(vm).main`（治理/unknown 只进 dock；分类只认 `identityOf`）；
> ② 归档入口常驻，`history` 缺省 ⇒ 空态；内联 `sceneReadonly=false`；③ 卡片 `detail` 有源即真值、
> 无源显式 `—/unavailable`（`tools`/`lastCommand` 仍无源）。
