# F37-UI · 可推进面评估（离线，2026-11-02）

> **性质**：只读评估 + 离线产出说明。**不写 cherry host**（`HsgEntry.tsx` / `hsgHost.ts` / `AgentContent.tsx`）、不启 dev/live。
> **结论先行**：F37-UI 的**数据契约侧**可离线推进且已推进（真实语料 → `hsg-ui-snapshot/v1`）；**产品挂载侧**被 host 写权闸门挡住（§四 闸门包）。

---

## 一、现状盘点（只读）

| 层 | 资产 | 状态 | 证据 |
|---|---|---|---|
| 组件库 | `modules/模块13.../ui/react/**`（`@eureka/hsg-ui`）+ `ui/dist/**` | 已建：trigger/overlay/HUD/五视图/真实指针/状态三态 | H-13a（30 tests、12/12 红先证） |
| 数据生产者（归档） | `ui/live_snapshot.py` → `ui/snapshots/live_snapshot.json` | 已建：archive 86、`source=archive`、`counts.active=0` | H-13c |
| 产品挂载 | `HsgEntry.tsx` / `hsgHost.ts` / `AgentContent.tsx` + alias | 已由 H-13b 接线，产品 dev 已验证 archive 86 | H-13d（`data-hsg-trigger=1`、overlay、五视图 87/88/173/87/88） |
| 真实实践语料 | `h14/documents/*.md`（44 篇）+ `h14/e/snapshot.json` | 已建（H-14c/e，非 legacy） | `h14/e/checkpoint/CP-F37-SYS.md` |
| 真实实践（产品形状） | **本轮新增**：`ui/snapshots/h14_live_snapshot.json`（`source=live`、44 active、五视图） | 已建并通过镜像契约 | `ui/verify/mirror_check.json` |

**口径提醒**：现有产品 UI 展示的是 **archive 86**（`counts.active=0` + `archive`）；真实实践语料是 **44 active**（`source=live`、`archive` 缺省合法）。两者是**不同语料不同投影**，不得互相冒充。

---

## 二、可离线推进面（本轮已完成 / 可继续）

| # | 项 | 状态 | 产物 |
|---|---|---|---|
| O-1 | 用 44 篇真实 task 锚点产出 `hsg-ui-snapshot/v1`（`source=live`，`counts 44/0/44`，五视图 + push card） | **已做** | `ui/snapshots/h14_live_snapshot.json`（284 nodes / 318 edges） |
| O-2 | 按 `snapshot.ts::assertSnapshot` 的规则做镜像校验 + 恒真防线 | **已做** | `ui/verify/mirror_check.json`（PASS；红先证 3/3） |
| O-3 | 五视图「真实语料」样张（冻结风格，H-14e） | 已做（上一轮） | `h14/e/sample/index.html` + 7 截图 |
| O-4 | 视图数据自检（每视图 nodes/edges 与 counts 一致） | **已做** | 同上 `checks[]` |
| O-5 | 把 `hsg-ui-snapshot/v1` 提升为公共契约 | **不做**（需另立 CH；见 `CH2 submission BOUNDARY §五`） | — |
| O-6 | 组件库回归（vitest） | **已做（Round 2）**：`tsc` 0 / `build` 0 / `vitest 36/36` | `REPORT.md §六` |
| O-7 | 浏览器真实渲染（`@eureka/hsg-ui` 消费 h14 快照） | **未做**（需 browser harness；当前仅有镜像 + 冻结样张） | 残余 R-UI-1 |

---

## 三、F37-UI 完成还差什么（差距清单）

1. **产品侧消费真实语料**：产品 `hsgHost` 目前只取归档快照（`source=archive`）；要让它能展示 44 真实锚点，需 host 侧选择数据源 / 或在生产者侧加 `h14` 模式 → **host 或模块13 产品代码写入**（闸门）。
2. **浏览器级验收**：镜像校验不等于真实渲染；需要 `file://` harness 或产品 dev（禁 dev 本轮）→ 残余。
3. **人类观感**：H-14f 审阅（真实案例是否符合意图）+ 五视图观感 → 人类门。
4. **契约落位**：`hsg-ui-snapshot/v1` 仍是内部形状；若产品/外部工具要依赖，须另立 CH（不在 CH-HSG-2 内）。

---

## 四、闸门包（host 只读，未写；请上级/主线程裁决）

**为什么需要裁决**：以下文件属 cherry token 单写 / f37 host 只读避让，本 lane **不得写**。

| # | 精确路径（写权归属） | 若要推进 F37-UI 需要的改动 | 风险 |
|---|---|---|---|
| G-1 | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/hsgHost.ts`（f37 组 E，只读避让） | 增加数据源选择：`archive`（现状） / `h14`（真实语料） | 直接改会让 HsgUI 在无 h14 快照时退化；需回退开关 |
| G-2 | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/HsgEntry.tsx`（f37 组 E） | 若 G-1 用 query/开关暴露，需 UI 入口区分 | 同上 |
| G-3 | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentChatNavbar/AgentContent.tsx`（f37 组 E） | 仅当入口调整时联动；当前已移除旧入口，**默认不需要** | 低 |
| G-4 | `cherry-studio-v1.9/electron.vite.config.ts` / `tsconfig.web.json` / `vitest.config.ts` / `R/pages/agents/AgentNavbar.tsx`（**集成叶单写**） | 仅当新增 alias / 新组件目录 | **写入即违 §4.2.1**（非集成叶） |
| G-5 | `modules/模块13.../ui/live_snapshot.py` 或新增 `h14_live_snapshot.py`（模块13 产品代码） | 让生产者直接产 h14 快照（避免 test_reports 依赖） | 需产品代码变更授权；不影响 cherry |

**选项（呈裁）**

- **A（推荐）**：先落 **G-5**（模块13 侧新增/扩展生产者，产出 `h14` 模式快照）→ 再由集成叶在 G-1 加「数据源=快照内 `provenance.corpus`」的**只读判别**（不新增 alias、不改 config）。代价：2 处产品写，1 次产品 dev 复验。
- **B**：只做 G-1（host 内切源），不碰模块13 —— 但 h14 快照仍来自 `test_reports/**`，不适合作为产品真值源。
- **C**：暂不推进产品侧，等 CH-HSG-2 落位 + H-14f 人类审阅通过后再动 host（最保守，F37-UI 维持「样张 + 镜像」）。
- **D**：由集成叶单写 alias/入口（我们只交片段）—— 与 §4.2.1「集成叶单写」一致，但需集成叶排期。

> 本 lane **未执行** G-1~G-5 任何写入；`ui/**` 内所有产物均为离线证据。

---

## 五、残余

| # | 残余 | 性质 |
|---|---|---|
| R-UI-1 | 镜像校验 ≠ 真实渲染；未跑浏览器 harness | 器械边界（已标注 `mirror only`） |
| R-UI-2 | 产品 host 未消费 h14 语料 | 闸门（§四） |
| R-UI-3 | `hsg-ui-snapshot/v1` 未契约化 | 另立 CH |
| R-UI-4 | 组件库未跑回归（本批未改库，但改数据契约后应回归） | 待做（需 node） |
