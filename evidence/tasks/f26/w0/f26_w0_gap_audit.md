# f26 · WP4 / WP6 Gap Audit（spec/tasks ↔ 实况）

- **批次**：S5 W0 解门批 · W0-MODE · f26 WP4/WP6（只读 gap audit）
- **时间**：2026-11-01（CST）
- **性质**：只读对照；**未修改任何产品文件**（含 cherry / modules / public / opencode）
- **结论状态**：**未闭合**（审计结论；不代表 WP4/WP6 已实现或已验收）
- **方法**：以 f26 `spec.md` v6 / `tasks.md` v6 / `topology.md` 为要求面，逐条对照仓库实况（file:line）。

---

## 一、总览

| WP | 结论 | 一句话 |
|---|---|---|
| WP4 | **部分存在 + 形态不符** | 共享 toggle 视觉件已存在（f30 产物），但只有两态；三态扩展、通用过渡控制器、三态单测均缺 |
| WP6 | **主体已存在 + 验收未取证** | MadokaSwitch 已实现启闭/落位/演出联动；但 spec 写的挂点已退役，且缺 f26 口径的活测证据 |

**重要**：WP4/WP6 不是绿地新建。spec/tasks/topology 的文件清单已相对实况漂移，**必须先按锚点纪律修正锚点或至少登记漂移**（本文件只登记，不改 spec）。

---

## 二、WP4 逐条对照

要求面（topology §三 WP4 / §八 WP4 / checklist WP4）：

| # | 要求 | 实况（file:line） | 判定 | 缺口 |
|---|---|---|---|---|
| R1 | 新建 `components/Eureka/EurekaToggle.tsx` | 已存在：`EurekaToggle.tsx:1`（f30 B6 D5b 产物，注释自称“f26 WP4 登记载波”） | **存在** | 写面“新建”口径失效 |
| R2 | 新建 `hooks/useToggleTransition.ts` | **不存在**（仅 `useMadokaMode.ts`） | **缺** | 通用过渡控制器缺失 |
| R3 | 支持两态与三态两种形态 | 组件 props：`value: boolean` + `phase: MadokaPhase`（`EurekaToggle.tsx:21-32`） | **仅两态** | 三态（贤者/指挥/疯狂）未支持 |
| R4 | 过渡中态 + 失败回滚 | 有 phase 驱动视觉与 disabled（`EurekaToggle.tsx:388-427`）；失败相位 `error` | **部分** | 三态过渡未定义；“回滚到前档”未实现 |
| R5 | 单一组件/控制器复用（I7） | MadokaSwitch 使用 EurekaToggle（`MadokaSwitch.tsx:15,57`）；编排在 `useMadokaMode` + `madokaCore` | **两态层面成立** | 扩展三态时必须保持单一实现 |
| R6 | 静态断言无第二套拨动 | `madokaStatic.test.ts:40,46` 有 MadokaSwitch 静态断言 | **部分** | 未覆盖“三档拨动”无第二套 |
| R7 | 组件单测（renderer-browser） | `madokaCore.test.ts`（纯逻辑）、`madokaStatic.test.ts`（静态） | **部分** | 无三态渲染/过渡/回滚用例 |
| R8 | 回退 = 原生 `Switch` | 可回退到 f30 现状（EurekaToggle 两态） | **可回退** | 回退粒度应为“两态现状”，非第三方 Switch |

### WP4 需修改文件（后续实装，不在本批）

| 文件 | 改动性质 |
|---|---|
| `cherry-studio-v1.9/src/renderer/src/components/Eureka/EurekaToggle.tsx` | 扩展 `value` 为 `boolean` 或三态联合；增加三态视觉/位置；保持 MadokaSwitch 两态兼容 |
| `cherry-studio-v1.9/src/renderer/src/hooks/useToggleTransition.ts`（新） | 通用过渡编排（相位集合可注入）；两态/三态共用 |
| `cherry-studio-v1.9/src/renderer/src/components/Eureka/madokaCore.ts` | 抽出通用 `deriveVisual`/`decideToggle` 或让位给通用 hook（避免第二套） |
| `cherry-studio-v1.9/src/renderer/src/components/Eureka/MadokaSwitch.tsx` | 适配通用 hook/组件签名 |
| 对应 `__tests__` | 三态单测 + 两态回归 + 静态无第二套 |

### WP4 测试缺口

- 三态切换的显示态 = 持久态；
- 三态过渡中锁定（防双击）；
- 切换失败回滚到前档；
- 静态断言：三档拨动与 eureka/chat 启闭共用同一组件/控制器；
- 两态回归：f30 MadokaSwitch 行为不退化。

### WP4 设计约束（给后续执行）

- **不得**复制一份三态开关；三态是 `EurekaToggle` 的状态位扩展。
- **不得**破坏 MadokaSwitch 现有 `data-madoka-switch/-state/-phase` 机判锚（f30/f26 WP6 活测依赖）。
- 三档顺序固定：**贤者 | 指挥 | 疯狂**。

---

## 三、WP6 逐条对照

要求面（topology §三 WP6 / §八 WP6 / checklist WP6）：

| # | 要求 | 实况（file:line） | 判定 | 缺口 |
|---|---|---|---|---|
| R1 | 写面 `EurekaQuickStartButton.tsx` 改造为拨动 | 该文件已退役为垫片：`EurekaQuickStartButton.tsx:1-15`，仅 re-export `MadokaSwitch` | **漂移** | 真实挂点在 `MadokaSwitch` |
| R2 | 挂点 `AgentNavbar.tsx` | AgentNavbar 无 MadokaSwitch 挂载（`AgentNavbar.tsx:99-134` 仅 Spawn/Instance/Hsg/Cluster/Blackbox/Search） | **漂移** | 实际挂点 = `Sidebar.tsx:74`（rail）+ `TabContainer.tsx:240`（tab） |
| R3 | 复用 WP4 toggle | `MadokaSwitch.tsx:57` 使用 `EurekaToggle` | **成立（两态）** | 三态扩展后需回归 |
| R4 | 产出 madoka 层单一状态源 | `settings.madokaEnabled`（`store/settings.ts:162,356,716`）+ `runtime.madoka.phase`（`store/runtime.ts:105-108`） | **成立** | 需在 WP7 前固化“单一源”定义与读取口径 |
| R5 | 启动演出（f9 bringup） | `useMadokaMode.ts:80-84` 调 `watchBringupDone()`；engage 链在 `useEurekaEngage` | **主体成立** | 需 f26 口径的 CDP 活测取证 |
| R6 | 会话上下文保持（I6） | `useMadokaMode.leave()` 仅 `setMadokaEnabled(false)` + `navigate('/')`，不停核/不重建会话（`useMadokaMode.ts:92-101`） | **设计成立** | 缺“同一会话消息序列连续”的显式测试 |
| R7 | 启闭门控（madoka 不发生） | `App.tsx:26-30` 按 `madokaEnabled` 门控 U6 全局挂载；组件内另有门控（如 HsgEntry/ClusterTreeEntry 注释） | **部分** | 构成清单逐项门控属 WP7，未收口 |
| R8 | 证据落 `test_reports/f26/wp6_toggle/` | 目录不存在 | **缺** | 无 f26 口径活测证据 |
| R9 | 演出失败可降级 | `useMadokaMode.ts:72-75` 进入 `error` 相位并回落 idle | **设计成立** | 未做降级活测 |

### WP6 需修改文件（后续实装/取证，不在本批）

| 文件 | 改动性质 |
|---|---|
| `cherry-studio-v1.9/src/renderer/src/components/Eureka/MadokaSwitch.tsx` | 若 WP4 签名变化：适配；保留机判锚 |
| `cherry-studio-v1.9/src/renderer/src/hooks/useMadokaMode.ts` | 若抽通用过渡：适配；上下文保持断言点 |
| `cherry-studio-v1.9/src/renderer/src/components/Eureka/EurekaQuickStartButton.tsx` | 垫片可保留；不再作为 WP6 写面 |
| `cherry-studio-v1.9/src/renderer/src/components/app/Sidebar.tsx` / `components/Tab/TabContainer.tsx` | 挂点归属登记（只读避让，非 f26 主力写面） |
| `test_reports/f26/wp6_toggle/`（新） | CDP 活测 + DOM + 会话 id 连续证据 |

### WP6 测试缺口

- 关 → 原生 chatbox：eureka 独有 DOM 锚点不命中（先器械自检）；
- 开 → 演出 + 满血；
- 同一会话 id 与消息序列连续；
- 演出失败降级（error → idle）；
- 与 WP4 共用 toggle 的回归。

---

## 四、锚点漂移登记（建议修正，未应用）

> 按 rules-5 / S5 I10，锚点更新须含 topology。以下为**建议文本修正**，本批不改 spec/tasks/topology，交由组级 lead 决定何时落。

| # | 锚点位置 | 现行文本（摘要） | 建议修正 |
|---|---|---|---|
| D1 | f26 `topology.md` §三 WP6 写面 | `EurekaQuickStartButton.tsx`（改造为拨动）、`AgentNavbar.tsx`（挂点） | `MadokaSwitch.tsx` + `Sidebar.tsx` / `TabContainer.tsx` 挂点；`EurekaQuickStartButton.tsx` 为退役垫片 |
| D2 | f26 `topology.md` §八 WP6 边界 | 同上 | 同上 |
| D3 | f26 `tasks.md` §二 WP6 预期产物 | `EurekaQuickStartButton.tsx`/`AgentNavbar.tsx`/hooks | `MadokaSwitch.tsx`/`Sidebar.tsx`/`TabContainer.tsx`/`useMadokaMode.ts`/`useEurekaEngage.ts` |
| D4 | f26 `spec.md` §四 输入4 | 含 `EurekaQuickStartButton` | 增补 `MadokaSwitch` / `EurekaToggle` / `useMadokaMode` |
| D5 | f26 `spec.md` §〇.2 ① UI 清单 | 列 `EurekaQuickStartButton` | 替换为 `MadokaSwitch`（`EurekaQuickStartButton` 仅垫片） |
| D6 | f26 `topology.md` §八 WP4 边界 | “只写**新建** `EurekaToggle.tsx` + `useToggleTransition.ts`” | `EurekaToggle.tsx` 已存在（f30 载波）→ 改为“扩展 + 新建通用过渡 hook” |
| D7 | f26 `topology.md` §十 WP4/WP6 回退点 | WP4 回退原生 `Switch`；WP6 回退一键启动按钮 | WP4 回退两态 EurekaToggle 现状；WP6 回退 MadokaSwitch 现状 |

**漂移根因**：f30 B6 D5b（2026-10-18 人类裁决「火箭不要了，直接从 logo 开始动手」）先于 f26 执行期落地了 MadokaSwitch/EurekaToggle；f26 锚点未随实况更新。

---

## 五、本批未触碰的边界（红线确认）

- 未写 `modules/模块3_控制面闸门/`（madoka 令牌未放行）。
- 未写 `public/`（U7 `.pyi` / schema 未授权）。
- 未写 `opencode/`（核零改动）。
- 未写 `modules/模块0_核适配层/` U0 桥区段。
- 未启 dev、未动共享核/桥、未执行任何活测。
- 未宣称 WP4/WP6 闭合。
