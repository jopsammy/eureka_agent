# f29 · 运行时配置体系 · note（三段交接）

> **锚位**：f29 支线的**跨断面状态接力锚点**（rules-5 §三）。读者 = 接续者、GN-004。**外置不占常驻**。
> **性质**：本 note 承载 f29 规划的**工程过程 / 交接状态 / 最终结果**三段；不作规范性判据（判据见 `spec.md §四`）。
> **T5 4 条阻断已裁（2026-10-20）**：C1/C2/C3/C9=A；阻断 4→0、待裁 28→24、未闭 44→42；G10 解除，G3/G4/G5/G6 仍阻塞。
> **T5 B0 输入（2026-10-20）**：T5 B0 语义层已交付统一设计基线 `test_reports/t5/b0/package.md`（四份 B0 + `consistency.md`；9 一致性问题 / 28 待裁）。**设计面可消费；落码待 C-f24-5 十三组前置与阻断项裁决**；本支线四锚状态未因此改变。
> **修订记录 v1（2026-10-15）**：初版。
> **修订记录 v2（2026-10-15）**：GN-004 T1 = 警示放行后就地修正（F-01/F-02/F-03 + 观察-2/3/4），记录见 §六。
> **修订记录 v3（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（冲突图 §四 / 调度 §六 / 变更区 §十四；审查记录内既有指向 topology 的裸节号一并归一）；**本节号同步含他锚引用**（同批改 spec/tasks/checklist 三锚）。
> **修订记录 v4（2026-11-01）**：追加 §八「W1 执行记录（WP3 + WP6 批）」——三段交接更新 + 闸门包 G-WP6-1 + 流程缺口自登记；**不改** §一~§七 既有内容（append-only）。
> **修订记录 v5（2026-11-02）**：追加 §九「WP6 双档 reload 执行交接」——D2=A、FC6a/FC6b 拆分、不改核结论 + 通道 A 两跑证据 + 通道 B 三值；**不改** §一~§八 既有内容（append-only）。
> **修订记录 v6（2026-11-02）**：追加 §十二「V2b 落锚 + WP4 mask 计划层执行交接」——V2b = 已闭合（S4）、WP4/FC4 静态面 + 启动侧闸门包；**不改** §一~§十一 既有内容（append-only）。

---

## 一、工程过程（已完成哪些 task/check，以什么顺序）

1. 读**上游四锚**：`.trae/specs/s5-finalization/`（spec/topology/tasks/checklist）——定位 f29 = **W3 收口**、依赖 **f23/f25**、覆盖备忘 **11/21/20**、闭合判据 **C11**、[V] **V2**、回退 **f14 E62 `.eureka/sessions.index.jsonl` 现状**、触核 → [V] V2、madoka 令牌在 f28 之后。
2. 读**教训硬约束**：`eureka规划前置思考与资料/03_S5规划优质实践记录.md` §六（支线四锚落地深化标准：工作包级六列矩阵 / 从交付物反推 / 工作包级冲突图 / 独立集 / 逐次委派 / 逐工作包闭合信号）+ §七（整体方案 vs 局部最优；spec 四级层级判别）。
3. 读**方法论总纲**：`02_S5_Spec方法论建设总纲.md` §3.5（中层三单元/准入三问）/§4.6（拆点四步）/§4.7（拓扑自检 A–E）/§4.8（集群拓扑树 F 组）/§5.5（T1 仪器构造）；读 `AGENTS.md`（§4.1 资产边界 / §4.5 契约变更 / §4.10/§4.13 双通道 / §4.12 Schema 落位 / §4.15/§4.16 并行与资源护栏）。
4. 读**源材料取证**：`人类S5前备忘笔记.md` 点 11/21/20；`.eureka/sessions.index.jsonl` 现状（`name:"未命名"` + `parent_session_id`/`workspace_key` 等）；`.trae`/`.opencode` 探测（rules 各 9、skills 29、opencode.json）；`.opencode/skills/trae-to-opencode-migration`（转换 skill 源）、`anchor-purification`；U0 桥 `modules/模块0_核适配层`（`__init__` 导出面）；cherry 命名链（`hooks/useTopic.ts::autoRenameTopic` + `enableTopicNaming`/快速模型 + `EurekaQuickStartButton.tsx`）；f14 E62（会话工程仓维度 = 命名/会话表现状）。
5. **判 spec 层级**（教训 §七.2 第一步）：f29 = **中层语义级支线 spec**（整体方案），落地深化按工作包施加。
6. **从交付物反推拆点**（§4.6）：列 11 交付物（D0–D10）→ 11 工作包（WP0–WP10）→ 六列矩阵 → 冲突图 → 最大独立集（MIS-1 = {WP1,WP3,WP6}，宽 3）→ 调度（核令牌/offset/占位避让）→ 逐工作包 brief → 回退 → 证据落点。
7. **建分支**（中层准入三问）：M 发现·迁移·开关 / R 配置刷新面 / N 会话命名 / I 集成段（+ 前置门 WP0）。
8. **撰写四锚 + note**（本目录五文件）。

**过程纪律**：先取证再判 / 先结构后策略 / 先落锚后 spawn（总纲 §3.6 三先）；未 spawn 任何执行 subagent（本阶段仅规划）。

---

## 二、交接状态（当前处于哪个 task/check / 三值）

- **当前断面**：f29 **规划期**——四锚 + note **撰写完成（v1）**。
- **三值状态**：
  - f29 四锚 = **`未闭合`**（T1 已执行 = 警示放行；待 [V] V2/V2b 及 WP 执行）。
  - 11 工作包（WP0–WP10）= **`未开始`**。
  - **[V] V2 核授权** = **`未开始`**（[V] 双重闸门，须主线程拉 GN-004 + 人类裁决）。
  - **[V] V2b 迁移模型/场景穷举冻结** = **`未开始`**（同上）。
- **未闭合项（显式）**：
  1. **GN-004 T1**：**已执行 = 警示放行（无 HARD）**（记录见 §七「审查记录（T1）」）；v2 已就地修正（F-01/02/03 + 观察-2/3/4，见 §六）；对照物清单见 `checklist.md §五`。
  2. **[V] V2 核授权**：WP0 核查核配置加载路径区段后，须人类按支线一次性授权；未授权 → WP4/WP6/WP8 全 `阻塞`。
  3. **[V] V2b 迁移模型/场景穷举**：探测→转化→屏蔽/双投影 + 开关的语义与场景矩阵须经人类冻结。
  4. **f23 依赖兑现**：WP3/WP7/WP9 落点以 f23 交付为严格前置。
  5. **f25 依赖兑现**：WP1 `.eureka/` 骨架以 f25 目录结构约定为严格前置。
  6. **推断项**：核配置加载路径区段 / 热加载衍生问题 / f23·f25 落点 / 多开 offset 粒度（`topology §十二`），搭时验证；失败走重开条件或降级。
- **未决风险**：触核推翻"零改动"（E5/E7/E9）→ 靠 WP0 + V2 + 留痕 + 回归；屏蔽节约不可观测 → 判据可观测（加载清单/token）；热加载衍生问题 → WP6 先评估后改。

---

## 三、最终结果（已完成部分的验证结论 / 产出物清单 / 接续入口）

- **产出物清单**（`.trae/specs/f29-runtime-config/`）：
  - `spec.md`（定形面：10 组件整体方案语义 + 四条贯通线 + FC0–FC10 + 不变量 J1–J11 + 接口 + [V] V2/V2b + 交接）
  - `topology.md`（结构面：11 工作包级六列矩阵 + 4 分支 + 冲突图 + MIS-1={WP1,WP3,WP6} 宽 3 + 调度 + 逐包 brief + 回退 + 证据落点 + A–F 自检 + 假设清单 + 重开条件）
  - `tasks.md`（执行面：波次 W0–W5 + [P] 合法性依据 + 双通道测试计划 + **逐次委派一行台账**）
  - `checklist.md`（证据面：判据↔工作包双向覆盖 + 逐工作包闭合信号 + 检查点 + 重开条件 + 对照物清单）
  - `note.md`（本文件）
- **验证结论（已完成部分）**：四锚齐备、判据↔工作包**双向覆盖无漏无余**（`checklist.md §一`）；拓扑 A–F 自检全过、无"未归因"项（`topology.md §十一`）；上游一致性核对通过（f29 行 / W3 / C11 / V2 / madoka 令牌 / 回退 f14 E62 均对齐 s5-finalization）；与 f25（`.eureka/` 目录级隔离）、f28（核错峰 + madoka 令牌）自洽（`topology §十四`）。
- **接续入口**：**下一步 = WP0 触核授权核查 + [V] V2 门**（人类裁决；GN-004 T1 已执行 = 警示放行，见 §七）→ 按 `tasks.md` 波次 W1（[P] 三路）启动执行。数据入口 = 本目录四锚；依赖入口 = f23/f25 交付物；回退入口 = f14 E62 `.eureka/sessions.index.jsonl` 现状。

---

## 四、认知分区

- **阅读记录**：上游四锚 / 教训 §六§七 / 总纲 §3.5/4.6/4.7/4.8/5.5 / AGENTS.md（§4.1/4.5/4.10/4.12/4.13/4.15/4.16）/ 备忘 11-21-20 / `.eureka`·`.trae`·`.opencode` 现状 / cherry 命名链 / U0 桥 / f14 E62。
- **诊断草稿**：f29 判为中层语义级；10 组件一体（四贯通线）；11 工作包（WP0–WP10）+ 4 分支；宽度 3；核配置加载面（mask/reload/title）= 同一路径三侧面 → 核令牌串行；屏蔽/双投影/锚点热加载共构"上下文节约面"。
- **审查记录**：**GN-004 T1 = 警示放行（无 HARD）**（2026-10-15）——就 F-01/F-02/F-03 与观察-2/3/4 落实 v2 就地修正；逐条处置见 §六。
- **终态处理**：[未到终态]。

---

## 五、降级声明（承 rules-0 §四-8）

**已消歧**：GN-004 **T1 已由主线程执行 = 警示放行（无 HARD）**（见 §七「审查记录（T1）」）；原"subagent 无法拉起 GN-004"提醒**已失效**，仅作留痕。后续 **T2/T3** 仍须主线程在关键检查点/交付前拉起。

---

## 六、v2 修正记录（2026-10-15 · GN-004 T1 = 警示放行 · append-only）

> GN-004 T1 结论 = **警示放行（无 HARD）**。以下修正**仅落本目录**，尊重 append-only（于各锚变更区 / 修订记录追加，v1 结论保留可达）。

| 档 | 结论 | 处置 | 落点 |
|---|---|---|---|
| **F-01** | §四 声明共享写面"WP1↔WP8（cherry `components/Eureka/`）"与矩阵不符；WP8 亦不写 `.eureka/config/` | **已清**：§四 删除 `components/Eureka/` 与 WP8 在 `.eureka/config/` 的失实依据；WP1↔WP8 边型改为**共享装置（cherry dev）→ 调度边**；§4.1 对应边改标 `(cherry dev 装置调度)` | `topology.md §四/§4.1/§十四` |
| **F-02** | §三 WP1 依赖列仅记"WP0"，§四 列"f25→WP1（严格·外部）" | **已清**：§三 WP1 依赖列补 `+ f25（`.eureka/` 结构约定·严格·外部）` | `topology.md §三/§十四` |
| **F-03** | 核串行令牌"序 = WP4→WP6→WP8"与波次序（WP6〔W1〕→WP8〔W2〕→WP4〔W3〕）混淆 | **已清**：改为"**同刻排队默认序（非依赖）；本排程跨波天然错开**"，与波次序区分 | `topology.md §六/§十四`、`tasks.md §五/§六` |
| **观察-2** | `modules/模块3` madoka 令牌 f26→f28（f29 无 madoka 写面不占） | **已标注**："**不适用（f29 无 madoka 写面）**"减噪 | `topology.md §六/§十四` |
| **观察-3** | tasks §三 双通道表缺 WP0 行 | **已补**：WP0 行"通道 A/B 不适用（只读核查，无行为面）+ 理由" | `tasks.md §三/§六` |
| **观察-4** | f29 依赖"f25 交付的 `.eureka/` 目录结构约定"，f25 侧未显式命名 | **已记**："WP1 启动前须与 f25 对『`.eureka/` 目录结构约定』命名一次并落锚" | `topology.md §十三`、`spec.md §九`、`checklist.md §四` |

- **影响面**：f29 四锚文本级修正；**不改**工作包边界 / 判据 / 点集 / 独立集（MIS 宽 3 不变）、不改波次结构、不触 core、不碰 `public/`。
- **回退点**：v1 原文见各锚初版（版本快照）。对照 `topology.md §十四` 变更区、`tasks.md §六`。
- **交接状态更新**：四锚 = `未闭合`（T1 已过、无 HARD；待 [V] V2/V2b 及 WP 执行）。仍为**执行前**断面。

---

## 七、审查记录（T1）

- **GN-004 T1（f29 规划组织审查）= 已执行 = 警示放行（无 HARD）**（主线程拉起，日期 2026-10-15）；对照物 = 本支线四锚 + note。
- **主要发现/处置**：F-01（WP1↔WP8 共享写面声明/边型）、F-02（WP1 依赖列补 f25）、F-03（核串行令牌序与波次序区分）+ 观察-2/3/4（madoka 令牌不适用标注 / tasks 双通道补 WP0 行 / f25 `.eureka/` 目录结构命名对账）——**已就地修正为 v2**（见 §六）。**无遗留 HARD**。

---

## 八、WP1 执行交接（2026-11-01 · 三段）

### (1) 工程过程（已完成，按序）

1. 读规则与锚点：`AGENTS.md` §4.1.1 / §4.2.1 / §4.10 / §4.13 / §4.15 / §4.16；f29 四锚 + 本 note；`20261101_模块0_W0_PLAN_f25A批与f29独立面设计.md` §2.2.2；`test_reports/f29/w0/*`；`test_reports/f25/w0/eureka_six_pairs_inventory.md`；`STARTUP.md`；`test_reports/instances/OFFSET_REGISTRY.md`；`20261101_模块0_S5W1_P车道执行.md` §2.2/§2.3。
2. **gap audit（先审计后写码）**：查 renderer 侧既有 fs 能力 -> 命中 `window.api.file.{get,mkdir,write}`（preload `index.ts:282/284/285`，主进程 `ipc.ts:740/743/744`，实现 `FileStorage.ts:335-354/629-638/606-612`）；查挂点 -> **无已授权宿主**。落 `test_reports/f29/w1/wp1_gap_audit.md`。
3. 写前闸门：调用 `s0401-safe-file-writing`，判定 `.eureka/**`（白名单）= ALLOWED / 两 cherry 新文件（D 组列名）= ALLOWED / `.trae/specs/f29-*`（工程交接锚点）= ALLOWED（append-only）；未触任何禁写面。
4. 实现 E1 探测核心 + init 骨架 + hook（单文件 `useEurekaProbe.ts`，可注入 fs 适配器，fail-closed）；实现 `EurekaProbeButton.tsx`（未挂载）。
5. init 骨架落盘：8 目录 + `.gitkeep`（未建 `specs`/`documents`；未写 `settings.json`）。
6. 通道 A：red/green 两跑（89 断言 x 2 = 假适配器 72 + 真实 fs 回放 17），证据落 `test_reports/f29/w1/`。
7. L0 静态片：`typecheck:web` 单腿（经 Python -> node -> tsgo），本批两文件 0 错误；2 条他支线既有红如实归因。
8. 通道 B：判 `当前不可判定`，**未启动 dev / 未领用 offset / 未触共享面**；`OFFSET_REGISTRY` 追加「未领用」行。

### (2) 交接状态（三值）

| 对象 | 状态 | 说明 |
|---|---|---|
| E1 探测核心 | **已闭合**（代码 + 单测 + 红先证） | `useEurekaProbe.ts`，SHA256 `BF99EBB2...7BBF8C` |
| init 骨架（本仓落盘） | **已闭合** | 8 目录 + `.gitkeep`；`skeleton_manifest.md` |
| `EurekaProbeButton` 组件 | **当前不可判定** | 已实现但**无已授权挂点**，真实 DOM 不可达 |
| **WP1** | **`当前不可判定`** | 通道 A 绿；通道 B 缺环 |
| **FC1** | **`未闭合`** | 三环中「UI 活测」缺失 |
| 通道 B（MDLT） | **`当前不可判定`** | 挂点缺口；非产品红 |
| L0 静态片 | **已闭合（本批范围）** | 本批 0 错误；全项目 2 条他支线既有红 |

### (3) 最终结果 / 产出物 / 接续入口

- **产出物**：
  - `cherry-studio-v1.9/src/renderer/src/hooks/agents/useEurekaProbe.ts`（新）；
  - `cherry-studio-v1.9/src/renderer/src/components/Eureka/EurekaProbeButton.tsx`（新）；
  - `.eureka/{config,schema,interface_stub,config_template,pre_generated_mock,global_mock,dependencies,test_cases}/.gitkeep`；
  - 证据：`test_reports/f29/w1/{wp1_gap_audit.md,wp1_evidence.md,channel_B_status.md,skeleton_manifest.md,probe_core.test.ts,probe_core_green.json,probe_core_red.json,typecheck_web.log}`；
  - `test_reports/instances/OFFSET_REGISTRY.md` 追加「未领用」行（未改任何旧行）。
- **闸门包**（需上级裁决，见 `wp1_gap_audit.md §六`）：
  - **A** 人类补列挂点文件（最小候选 `Sidebar.tsx` 或 `TabContainer.tsx`），f29 只加一行挂载；
  - **B** f26 在 `MadokaSwitch` 预留插槽，f29 只交片段；
  - **C** 后置 W2 集成叶统一挂载（本轮只交付核心 + 证据）。
  - **建议**：C 或 B。
- **接续入口**：挂点落地后按 `channel_B_status.md §三` 的八环断言链执行通道 B（含器械自检 + 红先证两跑）；随后回填 FC1 与 WP1 三值。

### 诊断草稿（WP1）

1. `window.api.file.get` 的 `null` **不等于** ENOENT（`fs.existsSync` 对 EACCES 亦返回 false）→ 探测以「工程根可达性 + `.eureka` 双层」取证，不确定即 `degraded`；`isEurekaMissing()` 为唯一 init 判定入口。
2. 设计文档 §2.2.2 曾计划 `src/main/services/eureka/eurekaProbe.ts`——**不在 §4.2.1 D 组列名内**，本批**不建**，改纯函数 + 适配器；若后续确需 main 侧实现，须先补列名（重开条件）。
3. renderer 侧无「工程根解析」通道：`root` 只能由宿主注入（G-1），与挂点缺口同源——两者都指向 W2 集成叶。

---

## 八、W1 执行记录（2026-11-01 · WP3 + WP6 批，append-only）

### 8.1 工程过程（本批做了什么，按顺序）

1. 读必读面：`AGENTS.md §4.1.1/§4.2.1/§4.10/§4.13/§4.15/§4.16`、f29 四锚 + note、`20261101_模块0_W0_PLAN_*` §2.1.4/§2.2.1/§2.2.7、`test_reports/f29/w0/*`、`20261101_模块0_S5W1_P车道执行.md`。
2. 读源 skill（`.opencode/skills/trae-to-opencode-migration/**`，6 文件，只读）提取：工具名映射 / 语义改写 / 机械校验 / 更新模式协议 / 拒绝降级。
3. `s0401` 写前闸门判定：`.eureka/skills/eureka-migration/**` = 白名单内轻量 ALLOWED；`modules/模块0_核适配层/**` = 免检通行区 ALLOWED；`test_reports/f29/w1/**` = 证据域 ALLOWED；f29 三锚 = 工程交接锚点，按既有结构 + 三值 ALLOWED。
4. WP3：产出 `SKILL.md`（程序骨架：触发/边界/8 步流程/校验/拒绝/自检）+ 三份 references（六对标物映射 / 批量迁移校验含真实对账样例与只读断言 / 拒绝与降级）。
5. WP3 机械校验：六 token 0 命中（RED 侧源 skill 6/6 命中）、frontmatter 合规、六对标物 6/6、源目录 6 文件 SHA256 改前==改后、无 emoji。
6. WP6 gap audit：核 reload 覆盖面（`handlers/config.ts:34-41` + `config/config.ts:641-645`）、AGENTS.md 每轮重读（`prompt.ts:1266-1272` / `instruction.ts:110-169`）、skill 缓存无失效入口（`skill/index.ts:259-317`）、U0 无 reload 直通、f28 WP2 / f36 lease 区段不重叠。
7. WP6 实现：`u0_kernel_adapter.py` 新增 `reload_config()`（630-654）+ `__init__.py` 导出两行（47/81）；**未改核**。
8. WP6 通道 A：新测试 5 例（含 RED 侧）+ 既有重锚单测 7 例回归，全绿；派生问题评估记录落盘。
9. 回填本支线三锚（tasks 台账 + v4 记录 / checklist §九 / 本 note §八）。

### 8.2 交接状态（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| WP3（FC3） | **`未闭合`** | 通道 A 全绿；通道 B `当前不可判定`（禁 live 回合） |
| WP6（FC6） | **`未闭合`** | U0 直通已落 + 通道 A 绿；skill 面缺口 G-WP6-1 待裁；通道 B `当前不可判定` |
| CP1（W1 收口） | **`未闭合`** | WP1 `当前不可判定`（见 tasks §六 v3）；WP3/WP6 `未闭合` |
| f29 支线 | **`未闭合`** | 不宣称闭合 |

**未闭合项（显式）**：

1. **G-WP6-1**：`config.reload` 不失效 skill 缓存 ⇒ FC6 的「改 skill → 下一轮生效」不可达。待上级在 A（改核加 skill 失效，推荐）/ B（复用实例处置）/ C（收窄 FC6 到 AGENTS.md 面）/ D（U0 轻/重两条 reload）中裁决。
2. **通道 B ×2**：WP3（注入迁移任务 → skill 被拉起）与 WP6（改 AGENTS.md/skill → 下一轮生效 + 会话连续性）均 `当前不可判定`；下一窗口判据草案见 `test_reports/f29/w1/wp6_derived_assessment.md §5`。
3. **流程缺口**：`modules/模块0_核适配层/__init__.py` 改前 SHA256 未就地采集（纯追加两行，已按反推哈希登记）。

### 8.3 最终结果（本批产出物 + 接续入口）

**产出物**：

- `.eureka/skills/eureka-migration/SKILL.md`
- `.eureka/skills/eureka-migration/references/对标物映射.md`（六对标物：源/目标/规则/判据/写权）
- `.eureka/skills/eureka-migration/references/批量迁移校验.md`（V1–V4 四态 + A1–A4 只读断言 + 真实对账样例）
- `.eureka/skills/eureka-migration/references/拒绝与降级.md`（Z1–Z9 禁区 / C1–C6 冲突 / 降级 / 升级路径）
- `modules/模块0_核适配层/u0_kernel_adapter.py`（`reload_config()` 630-654）、`__init__.py`（导出 47/81）、`test_u0_config_reload.py`（新）
- `test_reports/f29/w1/{wp3_channelA.json, wp6_gap_audit.md, wp6_derived_assessment.md, wp6_channelA.json}`

**验证结论**：WP3 静态面与 WP6 通道 A 均可复算通过（证据见 checklist §九）；两者**未闭合**的唯一原因是通道 B 受本轮红线（禁 live 回合 / 禁触共享核桥）阻断 + WP6 的 skill 面真实缺口。

**接续入口**：

1. 上级裁决 **G-WP6-1**（A/B/C/D）→ 若选 A/B 则进入触核授权与回归；若选 C/D 则改判据并补文档。
2. 下一窗口：按 `wp6_derived_assessment.md §5` 的 J1–J4 跑通道 B（独占 dev + offset 登记 + 无窗旗标 + ≤5min）。
3. WP2（迁移编排）可按名拉起 `eureka-migration`；拉起前确认其写入面与 `.eureka/config/migration.json` 的写者归属（WP2 写，WP3 不写）。

---

## 九、WP6 双档 reload 执行交接（2026-11-02 · 三段）

> 上游裁决：**D2=A**（`.trae/documents/20261102_模块0_S5W1P第二轮执行.md` §二 C 组）。变更档：`.trae/documents/20261102_模块0_f29_WP6双档reload.md`。

### 9.1 工程过程（已完成，按序）

1. 读必读面：`AGENTS.md §4.1/§4.10/§4.13/§4.15`、f29 四锚 + note、`test_reports/f29/w1/{wp6_gap_audit.md,wp6_derived_assessment.md,wp6_channelA.json}`、`u0_kernel_adapter.py` 既有 `reload_config()`、`20261102_模块0_S5W1P第二轮执行.md`。
2. `s0401` 写前闸门：`modules/模块0_核适配层/**` = 免检通行区 ALLOWED；`.trae/documents/**`、`.trae/specs/f29-*/**` = 工程交接锚点 ALLOWED（格式校验通过）；`test_reports/f29/w1/**` = 证据域 ALLOWED。未触核心资产 / 跨模块破坏性动作。
3. 采集改动文件改前 SHA256（8 个既有文件 + 1 个新变更档）。
4. **只读审计重 reload 路径（不改核）**：核 `POST /instance/dispose`（`groups/instance.ts:62-71` / `handlers/instance.ts:24-27` / `lifecycle.ts:23-54`）→ `InstanceStore.dispose` 清按目录 per-instance state → 下次请求重建实例；skill 两层 `InstanceState`（`skill/index.ts:259-287`）随实例清理。⇒ **不新增核源码即可达成重 reload**。
5. 实现 U0 两档 + 兼容别名 + `list_skills()` + `__init__.py` 导出。
6. 通道 A：扩展 `test_u0_config_reload.py`（状态化 `httpx.MockTransport`），RED/GREEN 两跑；证据落 `wp6_two_tier_{red,green}.json`。
7. 回归：全量 16 例 OK（既有 5 例不回归）；`test_u0_kernel_reanchor.py` 7/7 OK；包导出校验 4/4。
8. 回填 f29 四锚（spec v5 / checklist §十 / tasks v5 / 本 note §九）+ `wp6_gap_audit.md §八` + `wp6_derived_assessment.md §七`。

### 9.2 交接状态（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| `reload_config_light()`（FC6a） | **已闭合（U0 实现层）** | 通道 A 4 例绿 + RED 反事实可红 |
| `reload_config_heavy()` / `list_skills()`（FC6b） | **已闭合（U0 实现层）** | 通道 A 4 例绿（含 skill 名单翻转）+ RED 反事实可红 |
| **FC6a** | **`未闭合`** | 通道 A 绿；通道 B `当前不可判定` |
| **FC6b** | **`未闭合`** | 通道 A 绿；通道 B `当前不可判定` |
| **WP6** | **`未闭合`** | 两档判据均待通道 B |
| CP1（W1 收口） | **`未闭合`** | WP1 `当前不可判定`；WP3/WP6 `未闭合` |
| f29 支线 | **`未闭合`** | 不宣称闭合 |

**未闭合项（显式）**：

1. **通道 B ×2**：FC6a（改 AGENTS/配置 → 同会话下一轮生效 + 连续性）与 FC6b（改 skill → 处置 → 新会话 skill 新内容）均 `当前不可判定`；下一窗口判据见 `wp6_derived_assessment.md §七`。
2. **重 reload 会话连续性**：核注释与 dispose 语义推断「处置会中断该目录 in-flight 回合」，**未运行期验证**；调用方须只在空闲窗口使用（docstring 已明示）。
3. **原 G-WP6-1 处置**：改核选项 A/B **不再需要**（核既有 dispose 路径已够）；C/D 由本实现吸收。登记为「已消解」，不再挂闸门。

### 9.3 最终结果（产出物 + 接续入口）

**产出物**：

- `modules/模块0_核适配层/u0_kernel_adapter.py`：`reload_config_light` / `reload_config`（别名）/ `reload_config_heavy` / `list_skills`。
- `modules/模块0_核适配层/__init__.py`：三条新导出。
- `modules/模块0_核适配层/test_u0_config_reload.py`：既有 5 例 + 两档 8 例 + RED 3 例 + evidence 模式。
- `test_reports/f29/w1/wp6_two_tier_red.json` / `wp6_two_tier_green.json`。
- `test_reports/f29/w1/wp6_gap_audit.md §八`（不改核复核）、`wp6_derived_assessment.md §七`（通道 B 下一窗口）。
- `.trae/documents/20261102_模块0_f29_WP6双档reload.md`。

**验证结论**：两档 U0 契约面可复算通过；`未闭合` 的唯一原因是通道 B 受本轮红线（禁 live 回合 / 禁触共享核桥）阻断。

**接续入口**：

1. 下一窗口按 `wp6_derived_assessment.md §七` 的 J1–J5 跑通道 B（独占 dev + offset 登记 + 无窗旗标 + ≤5min）；先跑轻档，再跑重档（重档会处置实例，放在空闲窗口）。
2. 若通道 B 绿 → 回填 FC6a/FC6b = `已闭合`，再评估 WP6 → CP1。
3. 若重档实测发现会话连续性不可接受 → 走重开条件（`checklist.md §四`：核加载路径核查暴露 E5/E7 不可分离）或调整重档调用时机（不扩写判据文本）。

## 十、W1 第二轮交接（2026-11-02 · WP1 通道 B / WP2 / WP5，三段）

### 10.1 工程过程（已完成，按序）

1. 读 f29 四锚（v5，FC6a/FC6b）+ `channel_B_status.md §三` 八环链 + `20261102_模块0_S5W1P第二轮执行.md`。
2. WP1 挂点：`AGENTS §4.2.1 D 组` 批#3 已补列 `SettingsPage.tsx`（仅 eureka 菜单/路由区段）；新建 `EurekaConfigSettings.tsx`，挂 `EurekaProbeButton`（root 由输入框 + localStorage 提供）。
3. WP1 通道 B：offset 21（5194/9354/23354）起单实例 → 八环机判（器械自检 / DOM 命中 / probe / 六对标物 / 批准 init（临时空根）/ 拒绝零落盘 / degraded 负例 / 红先证）→ 环 1–6、8 PASS，环 7 降级行为 PASS 但 EACCES 确认 `当前不可判定`；按自起 PID 清理。
4. WP2/WP5 离线：对话框选择面 + migration/settings schema/example + 24 格矩阵 + 通道 A 红先证（33/33、53/53；组件 52/52）。
5. 静态片：`typecheck:web` 本批 0 新增错误；`oxlint` 0/0。

### 10.2 交接状态（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| WP1 / FC1 | **`已闭合`（通道 A+B）** | 八环 1–6、8 PASS；环 7 EACCES 确认 `当前不可判定`（观测通道限制） |
| WP2 / FC2 | **`未闭合`** | 通道 A 33/33 + 组件 52/52；通道 B `当前不可判定`；UI 未挂载 |
| WP5 / FC5 | **`未闭合`** | 通道 A 53/53；24 格 0 空格；V2b 未冻结 + 通道 B `当前不可判定` |
| WP6 / FC6a/FC6b | **`未闭合`** | 通道 A 绿；通道 B `当前不可判定` |
| f29 支线 | **`未闭合`** | 不宣称闭合 |

### 10.3 最终结果 / 接续入口

- 产出物：`EurekaConfigSettings.tsx`、`SettingsPage.tsx`（eureka 区段）、`EurekaMigrationDialog.tsx`、`.eureka/config/{migration,settings}.{schema,example}.json`、`test_reports/f29/w1/**`（八环、wp2/wp5、wp6 两档）。
- 未闭合：WP2/WP5/WP6 的通道 B；`G-V2b`（WP5 语义冻结）；`G-UI-MOUNT`（对话框/开关挂载）；WP6 重档真实会话连续性。
- 接续：① 人类裁 `G-V2b`；② 执行窗口（dev + offset 登记 + 无窗 + ≤5min）跑 WP2/WP5/WP6 通道 B；③ UI 挂载走执行窗口或集成叶；④ 全绿后再评 CP1/W1 收口。
- 回退：删除 WP1 两文件/区段 + WP2 对话框与四个 config schema/example；U0 两档回退见变更档第五章。


## 十一、W1 第三轮交接（2026-11-02 · WP5 24 格 / WP2 / WP6 通道 B，三段）

### 11.1 工程过程（已完成，按序）

1. 读 f29 四锚（v6）+ wp5_scenario_matrix.md + S5 第二轮裁决 §10（S4 = 24 格批准）。
2. 写变更档 `.trae/documents/20261102_模块0_f29_WP5WP2通道B与f25余项.md`（先写后改）。
3. 新增 U0 `u0_eureka_settings.py`（E6 决策投影：分层解析 / 校验 / 加载清单 / token）+ `test_u0_eureka_settings.py`（通道 A 13 例 + 反事实 2 例，RED/GREEN 两跑）。
4. `u0_kernel_adapter.py`：`reload_config_light/heavy/list_skills` 增加可选 `directory`；`__init__.py` 导出设置解析器；`test_u0_reload_directory.py` 4/4。
5. `EurekaConfigSettings.tsx` 挂载：全局根输入 + scope/migration/mask/initialized 开关 + Apply/Refresh + 迁移对话框 + migration.json 写入。
6. dev-21（offset 21）起单实例 → WP5 三批（01–08 / 13–20 / 09–12+21–24）逐格实跑 → WP2 选择面实跑 → WP6 通道 B（临时目录实例，共 6 次 reload/dispose 均限定 temp）。
7. 静态片：`typecheck:web` 本批 0 新增错误；`oxlint` 0/0。
8. 清理 dev-21（按自起 launcher PID），登记 OFFSET_REGISTRY。

### 11.2 交接状态（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| FC5 / WP5 | **未闭合（通道 B 已绿）** | 24 格逐格 PASS（16 可运行 + 8 N/A 拒绝；矩阵语义已由人类 S4 批准）；wp5_channelB_*.json / wp5_redgreen_*.json；剩余 = WP4 核侧 mask |
| FC2 / WP2 | **未闭合** | 选择面 + migration.json + 源只读对账绿；**迁移转换执行 = 当前不可判定** |
| FC6a / FC6b | **已闭合（通道 A+B）** | wp6_channelB.json（读回 v2 / 轻 reload 保留 skill 缓存 / heavy 重建 v2 / 实例未误处置） |
| FC4 / WP4 | **未启动** | 核侧真实 mask 未实现；加载清单只是 E6 决策投影 |
| CP1 / f29 | **未闭合** | WP3/WP2/WP5 未闭合；不宣称闭合 |

### 11.3 最终结果 / 产出物 / 接续入口

- 产出物：
  - `modules/模块0_核适配层/u0_eureka_settings.py`、`test_u0_eureka_settings.py`、`test_u0_reload_directory.py`
  - `modules/模块0_核适配层/u0_kernel_adapter.py`（`directory` 透传）、`__init__.py`（新增导出）
  - `cherry-studio-v1.9/src/renderer/src/pages/settings/EurekaConfigSettings.tsx`（开关 + 迁移对话框挂载）
  - `test_reports/f29/w2/**`（WP5 三批 / WP2 / WP6 / 解析器通道 A / 清理与登记）
- 接续入口：
  1. **V2b**：24 格语义已批准（S4）；FC5 的剩余缺口是 **WP4 核侧 mask（FC4）**，其完成后 FC5 方可收口。
  2. **WP2 转换执行**：需 eureka-migration 真实模型回合（建议 offset 实例 + ≤5min 分包）；当前无证据，不得以选择面代闭合。
  3. **WP4 / FC4**：核侧 mask 仍未实现；不得引用 WP5 的加载清单冒充核侧屏蔽。
  4. **WP3 通道 B** 仍 当前不可判定（skill 拉起需真实回合）。
- 回退：见变更档 §4.2 / checklist.md §十二。

### 11.4 诊断草稿

1. 设置解析器只做**决策投影**，token 用 4 字符/token 估算——同夹具下方向性比较有效，绝对值不是核侧真实 token；不得当性能判据。
2. WP5 的 8 个 N/A 格本质是 schema 跨字段拒绝；UI 与解析器双拒才成立（任一放行即红）。
3. WP6 heavy 的 directory 透传是隔离关键：不带 directory 的 dispose 会命中工程目录实例（跨支线风险）。
4. 13–20 的迁移产物是夹具预置，不代表迁移执行已通过；FC2 仍缺真实转换证据。

## 十二、V2b 落锚 + WP4 mask 计划层交接（2026-11-02 · 三段）

> 编号说明：任务书原称「§十四」；本文件现有最高节为 §十一，按顺序编号为 **§十二**（避免空洞节号）。
> 上游：人类 **S4** 已批准 24 格（`test_reports/f29/w1/wp5_scenario_matrix.md` §六）。变更档：`.trae/documents/20261102_模块0_f29_WP4_mask.md`。

### 12.1 工程过程（已完成，按序）

1. 读必读面：`AGENTS.md §4.1.1/§4.10/§4.13/§4.15`、f29 四锚 + note、`wp5_scenario_matrix.md`、`.eureka/config/settings.schema.json`、`u0_eureka_settings.py` 的 `build_manifest`。
2. 只读审计核配置杠杆（file:line）：`config/paths.ts:27-33`、`config/config.ts:47-48/402-411/469-477`、`session/instruction.ts:81-84/122-127`、`skill/index.ts:205-208`、`flag/flag.ts:54-56`。
3. `s0401` 写前闸门：`modules/模块0_核适配层/**` = 免检通行区 ALLOWED；`.trae/specs/f29-*/**` 与 `.trae/documents/20261102_模块0_f29_WP4_mask.md` = 工程交接锚点 ALLOWED（命名/frontmatter/append-only 校验通过）；`test_reports/f29/**` = 证据域 ALLOWED。
4. 采集改动文件改前 SHA256（6 个既有文件，见变更档 §5.1）。
5. 先写变更档（问题/方案/步骤/预期/回滚）。
6. 实现 `u0_eureka_mask.py`（`resolve_mask` / `build_mask_plan`）+ `__init__.py` 追加导出；**核零改动、启动侧零改动**。
7. 通道 A 两跑：GREEN 13/13、RED 4/4；证据 `wp4_channelA_{green,red}.json`。
8. 回归：`test_u0_eureka_settings.py` 15/15、`test_u0_reload_directory.py` 4/4、`test_u0_config_reload.py` 16 OK（skipped=3）。
9. V2b 落锚（`spec.md §十三`）+ CP4/FC5 新口径（`checklist.md §十三`）+ tasks v8 + 本 note §十二。

### 12.2 交接状态（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| `[V] V2b` | **`已闭合`** | 人类 S4 批准 + 24 格冻结（`spec.md §十三`） |
| WP4 / FC4 | **`未闭合`** | 静态计划面达成（GREEN 13 / RED 4）；真实屏蔽 = `requires_launch_env` |
| CP3（W3 收口） | **`未闭合`** | WP4 未闭合；WP9 未启动 |
| CP4（W4 收口） | **`未闭合`** | V2b 已批准；取决于 WP4/WP5 |
| FC5 | **`未闭合`** | 通道 A+B 绿 / 24 格冻结；剩余 = WP4（FC4） |
| f29 支线 | **`未闭合`** | 不宣称闭合 |

**未闭合项（显式）**：

1. **真实屏蔽（启动侧）**：`mask`/`dual_projection` 需注入 `OPENCODE_DISABLE_PROJECT_CONFIG=1`（+ 显式 eureka 配置）；精确路径与最小改法 = `checklist.md §13.4`（A/B/C/D 四路径 + A+C / B+C / 仅 C 选项）。
2. **`.trae` 屏蔽为声明性 no-op**：核不读 `.trae`；不得以 mask 计划宣称 `.trae` 已从上下文移除。
3. **`mask.targets` 未被消费**：生效来源 = `migration.sources`；计划已 warning 明示。
4. **dual_projection 只读标记为 eureka 侧**：核不识别，真实只读投影仍需落地。
5. **FC5 剩余 = WP4**：24 格语义冻结不等于真实屏蔽落地。

### 12.3 最终结果（产出物 + 接续入口）

**产出物**：

- `modules/模块0_核适配层/u0_eureka_mask.py`、`test_u0_eureka_mask.py`、`__init__.py`（追加导出）。
- `test_reports/f29/w2/wp4_channelA_green.json` / `wp4_channelA_red.json`。
- `.trae/documents/20261102_模块0_f29_WP4_mask.md`。
- 四锚：`spec.md §十三` / `checklist.md §十三` / `tasks.md §六 v8` / 本 note §十二。

**验证结论**：三模式计划语义与跨字段拒绝可复算通过；`enforcement_applied` 恒 False 的诚实边界被测试钉住。`未闭合` 的唯一原因是**真实 env 注入属启动侧**（不在 f29 写面）。

**接续入口**：

1. 上级/人类裁决闸门包（`checklist.md §13.4`）选项（A+C / B+C / 仅 C）。
2. 授权后：在 `OpenCodeKernelManager.spawnKernel` 或 `kernel_guardian.sanitize_kernel_env` 调用方合并 `plan["kernel_env"]` + `plan["kernel_config"]["path"]`；再跑通道 B（offset 实例，≤5min，无窗）观测"源配置不进上下文 / token 对照 / compat 兼容"。
3. 若真实屏蔽通过 → WP4/FC4 回填；随后评估 CP3/CP4。

### 12.4 诊断草稿

1. 源屏蔽的**唯一核杠杆**是 `OPENCODE_DISABLE_PROJECT_CONFIG`（同时管配置目录、项目配置文本、项目 AGENTS.md/CLAUDE.md、项目 `.opencode` skills）；`instructions` 是并集合并，无法"删减"，只能"禁用项目配置 + 显式配置"。
2. `mask` 会连根 `AGENTS.md` 一起屏蔽——这是**上下文语义变化**，不是纯"节约"；显式 eureka 配置必须补回规则面，否则违规风险高于 token 收益。
3. 计划层与执行层分离是刻意的：U0 解析层不掌握核进程生命周期；把 env 注入留在启动侧，才能让"计划可测、执行可审计"。
4. 编号偏差（任务书 v6/v7/§十四 vs 实际 v7/v8/§十二）已就地记录，未覆写旧节；后续接续以实际编号为准。

## 十三、WP4 启动侧（B 方案）+ 通道 B 交接（2026-11-03 · 三段）

> 上游：S5 W1 第五轮任务书；变更档 `.trae/documents/20261103_模块0_f29_WP4启动侧.md`。
> 设备：offset 21（vite 5194 / cdp 9354 / api 23354）；共享核 4096 / 桥 8770 不重启；人类 Cherry 23333 不碰。

### 13.1 工程过程（已完成，按序）

1. 读必读面：`AGENTS.md §4.1.1/§4.10/§4.13/§4.15/§4.16`、本轮变更档、f29 四锚、`u0_eureka_mask.py` / `u0_eureka_settings.py` / `kernel_guardian.py` / `test_u0_kernel_guardian.py`、`wp5_scenario_matrix.md`、`STARTUP.md`、`runtime_ports_dev-21.json`。
2. spawn 链复核（只读）：lease（guardPid=8348 / pid=34132 / startedAt=2026-11-01）、`start_dev.py` 探测-only、guardian `_spawn_and_bind` 唯一普通 spawn、cherry 非 SI attach-only → 写入 `wp4_spawn_chain.md`。
3. `s0401` 写前闸门 + 改前 sha256 + 先写变更档。
4. 实现 `kernel_guardian.py`（helper + 注入点 + extra）；扩测试 6 正 + 5 反。
5. 通道 A 两跑 + 全量回归。
6. 通道 B：R1（offset 21）起 dev → 三态/UI/器械 → R1 期间共享核资源事故（旧核 34132 死亡、guardian 自动恢复 32628）→ 精确清 dev-21 → R2 复跑 PASS → 精确清 dev-21。
7. 四锚 append-only 回填（checklist §十四 / tasks v9 / 本 note §十三）。

### 13.2 交接状态（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| WP4 / FC4 | **`未闭合`** | 启动侧已落；通道 A 6/6 + 5/5（全量 43 passed）；通道 B 22/22 PASS；**env 真实生效 `当前不可判定`** |
| CP3（W3 收口） | **`未闭合`** | WP4 未闭合；WP9 未启动 |
| CP4（W4 收口） | **`未闭合`** | 取决于 WP4/WP5 |
| f29 支线 | **`未闭合`** | 不宣称闭合 |

**未闭合项（显式）**：

1. **env 真实生效**：本轮 4096 由旧 guardian（pid 8348，2026-11-01 加载）spawn，`spawn` 事件无 `maskEnvKeys`；需下一次核 spawn（装载新代码）+ 工程根合法 settings。
2. **工程根 settings 未写**（本轮禁写）：当前默认 compat，故即使新 guardian spawn 也应是 `{}`。
3. **共享核资源事故**：旧核 34132 死亡与 guardian 自动恢复（32628）已登记；4096 owner 前后差异因事故而非本支线重启。
4. **双杠杆**：`OPENCODE_CONFIG`（显式 eureka 配置）未接入（第二杠杆，需另开闸门包）。

### 13.3 最终结果（产出物 + 接续入口）

**产出物**：

- `modules/模块0_核适配层/kernel_guardian.py`（改）；`test_u0_kernel_guardian.py`（扩）。
- `test_reports/f29/w2/wp4_startup_{green,red}.json`；`wp4_channelB.json`；`wp4_channelB_notes.md`；`wp4_spawn_chain.md`；`wp4_dev21_{pre,post}state.json`；`wp4_channelB.py` / `wp4_start_dev21.py`。
- `.trae/documents/20261103_模块0_f29_WP4启动侧.md`；四锚本节。

**验证结论**：guardian spawn env 注入边已可用伪 spawn 复算（三态差异 + 顺序 + fail-closed）；通道 B 可判面（计划/清单/token/UI 读取/器械）全绿；env 生效因共享核生命周期未重启而保持 `当前不可判定`。

**接续入口**：

1. 上级/人类裁决闸门包（`checklist.md §14.4`）：工程根 settings 写权 + guardian 重启窗口。
2. 授权后：写合法 settings → 协同窗口重启 guardian（加载新代码）→ `GET :4096/config` 读 `instructions` 对照；切回 compat 再重启一次作对照。
3. 若真实屏蔽通过 → WP4/FC4 回填；随后评估 CP3/CP4。

### 13.4 诊断草稿

1. 启动侧只认**工程根单文件**（不做全局层回退），与任务书「不存在 → default compat → `{}`」一致；全局层回退留给 UI/解析器（`load_effective`）。
2. fail-closed 选「按 mask 处理 + 告警事件」而非「拒绝 spawn」：设置写坏不应升级为核不可用；事件 `mask_invalid_fail_closed` 可审计。
3. 事故归因：两套 dev + 多 agent 会话并存，avail 跌破 6144；旧核先死、guardian 护栏拒绝补起。处置顺序（先停本实例、再等 guardian 自恢复）证明「护栏 + 精确清理」有效，但也说明 **多开预算应按 §4.15 N=3~4 与 avail 实测评估，不得以启动前阈值一次性放行**。
4. 旧 guardian 的 `spawn` 事件缺 `maskEnvKeys` 是「新代码未生效」的直接证据；下一窗口必须以该字段 + `GET /config` 双证，不得只看 settings 文件。

## 十四、WP2 复跑交接（2026-11-03 · offset 22，三段）

### 14.1 工程过程（按序）

1. 修 `wp2_real_migration.py`：D-WP2-1（回合完成判据）、D-WP2-2（对账报告落点/RC-04）、D-WP2-3（IN-02 要求 skill completed）、D-WP2-4（任一 user 匹配 + 每案新建会话）、D-WP2-5（拒绝用例独立提示词）。
2. 红先证两跑：`--wait-redgreen`（RED 7/7 AssertionError、GREEN 3/3）与 `--red-first`（38/38）。
3. 起单台 dev-22（5195/9355/23355，无窗）；前置（桥 8770 / 核 4096 / agent=eureka / provider）全绿。
4. 三案独立进程复跑（≤300s/案）：case-1 FAIL(IN-02) / case-2 PASS / case-3 PASS。
5. 共享核 4096 于 case-3 首次尝试回合内再次消失（32628 -> 40016，gen4，guardian 自愈）；该次判 `当前不可判定`，恢复后复跑 case-3 得 PASS。
6. 精确清理 dev-22（自起 launcher PID 18632 `/T /F`）；共享面仅读，未重启。

### 14.2 交接状态（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| WP2 | **`未闭合`** | case-1 IN-02 红（skill not found）；case-2/3 PASS |
| FC2 | **`未闭合`** | 「转换 skill 全自动迁移」证据不稳定（IN-02 间歇失败） |
| 脚本 | **已修** | D-WP2-1~5；两套红先证 PASS |
| 共享面 | **事故（已自愈）** | 4096 32628 -> 40016（gen4）；执行者未重启 |

### 14.3 接续入口

- FC2 收口前置 = 解决 `eureka-migration` skill 加载不稳定（核 skill 发现/加载面），使 IN-02 在三案中稳定 completed；建议另案核查 `OPENCODE_DISABLE_PROJECT_CONFIG` / `.eureka/skills` 加载路径（WP4/FC4 相邻）。
- 其余 37 条断言已三案复跑通过；无需重复迁移逻辑改造。
- 共享核两次回合内自愈（34132->32628->40016）应作为稳定性缺陷上报；后续复跑建议在稳定窗口执行并记录 generation。

## 十五、共享面受控重启 + WP4 双证 + IN-02 交接（2026-11-03 · 三段）

### 15.1 工程过程（按序）

1. 协同通告 + 预检（无 offset dev；桥 8770 owner 39560；人类 23333 38440）。
2. 三态 settings 变体（mask / dual / compat）+ 非法变体，逐次 jsonschema 校验。
3. 受控重启 5 次（stop → restart → `/global/health` 200 + lease ready），逐次读 `spawn.maskEnvKeys` 与 `GET /config.instructions`。
4. 删除 settings 恢复 compat（restore），核 4096 现 owner 36228、guardian 12420。
5. IN-02 根因定位 + 配置侧修复（`opencode.eureka.json` + `OPENCODE_CONFIG` 注入），重启后 `/skill` 52 条含 `eureka-migration`。
6. WP2 case-1 复跑：资源门中止（avail 5579 < 6144），回合未开始；dev-22 清理。

### 15.2 交接状态（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| WP4 启动侧 / 通道 A | **`已闭合`** | 45 passed；5 次 spawn env 双证 |
| WP4 / FC4 | **`未闭合`** | mask/compat 双证；dual「源只读投影」消费侧未实现 |
| WP2 / FC2 | **`未闭合`** | case-1 `当前不可判定`（资源门） |
| IN-02 根因/修复 | **`已闭合`（修复面）** | `/skill` 52 条含 `eureka-migration` |
| f29 支线 | **`未闭合`** | 不宣称闭合 |

### 15.3 接续入口

- WP2 case-1：待 avail ≥10000MB 的窗口复跑（`--execute --offset 22 --reset`），预期 IN-02 不再红；其余 37 条已三案通过。
- FC4 dual：需实现「源只读投影」消费侧（eureka 侧读取 `EUREKA_MASK_SOURCES_READONLY` 并呈现只读投影）；本轮只注入 markers。
- 运维回滚：`EUREKA_MASK_DISABLE=1` 启 guardian 可禁用 mask 注入。

## 十六、WP4 dual 投影消费侧交接（2026-11-03 · 三段）

### 16.1 工程过程（按序）

1. 复核 WP4 启动侧证据：guardian 在 dual 下注入 `EUREKA_MASK_MODE=dual_projection` + `EUREKA_MASK_SOURCES_READONLY=1`（`wp4_guardian_restart_verify.json`），确认消费边缺失。
2. `u0_eureka_settings.py` 新增 `apply_env_markers(manifest, env=None)`；`build_manifest` 增补 `mask_targets`；`resolve(..., env=None)` 接入 marker 并返回 `markers`。
3. 通道 A GREEN 8 例 + RED 反事实 4 例（`wp4_dual_channelA_{green,red}.json`）。
4. 回归 settings 27 / mask 17 / guardian 45 全绿。
5. 四锚追加：checklist §十七、tasks v12、本节。

### 16.2 交接状态（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| WP4 消费侧 / FC4 | **`已闭合（eureka 侧消费 + 核侧 spawn 双证）`** | dual：read_only/projection=12、included=0、projection token 171 < compat 256；mask/compat 无回归；不一致 fail-closed |
| WP4 启动侧 / 通道 A | **`已闭合`** | 45 passed；5 次 spawn env 双证 |
| WP2 / FC2 | **`未闭合`** | case-1 `当前不可判定`（资源门） |
| CP3（W3 收口） | **`未闭合`** | WP9 未启动 |
| CP4（W4 收口） | **`未闭合`** | 取决于 WP5 收口 |
| f29 支线 | **`未闭合`** | 不越级宣称闭合 |

### 16.3 接续入口

- 消费侧：`apply_env_markers` 已接入 `resolve`；`build_manifest` 单独调用语义不变（旧测试全绿）。
- 诚实边界：只读投影是 manifest 层呈现语义；核侧排除源配置由 `OPENCODE_DISABLE_PROJECT_CONFIG=1` 保证，本轮未改核。
- WP2 case-1：待 avail ≥10000MB 窗口复跑（`--execute --offset 22 --reset`）。
- 回退：移除 `apply_env_markers` 与 `resolve` marker 接入、回退 `mask_targets`；证据保留。

## 十七、WP2 三案复跑交接（IN-02 修复后 · 2026-11-03 · 三段）

### 17.1 工程过程（按序）

1. 资源门轮询：7845 → 10879.9MB（≥10000，165s）后起 offset 22 单台 dev。
2. 预检：桥 8770 200 / 核 4096 200 / `/skill` 52 含 `eureka-migration` / provider / agent=eureka。
3. 三案独立进程（每案 `--reset`；≤300s）：case-1 PASS 38/38、case-2 FAIL 36/38（RC-07+RC-09）、case-3 PASS 38/38。
4. 并发写入取证（RC-09 假红）：他路写 `.trae/specs|documents`；两个绿窗口零写入。
5. 清理 dev-22（launcher 23576）；三口 closed；共享面 owner 前后一致；avail 收尾 11346→11981MB。

### 17.2 交接状态（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| WP2 / FC2 | **`未闭合`** | case-1/case-3 全绿；case-2 RC-07 行为面红（D-WP2-9 待裁） |
| FC5 | **`已闭合`** | 24 格 + V2b + WP4/FC4 双证 |
| 器械修复 | 部分已修 | D-WP2-1~5 已修；D-WP2-6/7/8 待裁定 |
| f29 | **`未闭合`** | 不越级宣称 |

### 17.3 接续入口

- D-WP2-7：RC-09 收窄到 `.trae/{rules,skills,agents}` + `.opencode`（消除并发假红）；D-WP2-8：每案强制 `--reset`；D-WP2-6：冷启动就绪等待。
- D-WP2-9（行为面）：由 skill 侧定性「额外骨架是否越权」；若合法 → 强制机读 `extra_attributed`；若越权 → 修 skill 并复跑 case-2。
- 上述闭合后静默窗口复跑 case-2 → FC2 可判；CP4 收口复核。

## 十八、D-WP4-1 marker 缺失时 settings 推导交接（2026-11-03 · 三段）

### 18.1 工程过程（按序）

1. 复核残余风险 D-WP4-1：marker 仅注入核子进程，eureka 侧无 marker 时 dual 走 `mismatch_fail_closed`。
2. `u0_eureka_settings.apply_env_markers` 增加「env 无任何 marker」分支：settings `dual_projection` → 只读投影（不 fail-closed）；`markers` 增 `source: env|settings`。
3. 通道 A GREEN 5 例 + RED 反事实 5 例（`wp4_marker_fallback_{green,red}.json`）；旧 fail-closed 用例按新裁决改为 settings 推导断言。
4. 回归 settings 37 / mask 17 / guardian 45 全绿。
5. 四锚追加：checklist §十九、tasks v14、本节、变更档 `20261103_模块0_f29_DWP41.md`。

### 18.2 交接状态（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| D-WP4-1 | **`已闭合`** | 无 marker + dual → `read_only/projection`、`included=False`、projection token >0、`env_mismatch=False`、`markers.source=settings`；mask/compat 各自正确；有 marker 行为不变 |
| FC4 | **`已闭合`（保持）** | 原双证不回归；本轮补 eureka 侧无 marker 推断 |
| FC5 | **`已闭合`（保持）** | 24 格 + V2b + WP4/FC4 |
| CP3 / CP4 | **`未闭合`** | WP9 未启动；CP4 待复核 |
| f29 支线 | **`未闭合`** | 不越级宣称闭合 |

### 18.3 接续入口

- eureka 侧：直接调用 `resolve(project_root, global_root)`（默认读 `os.environ`）或传 `env={}` 均可在无 marker 时按 settings 推导；机判读 `markers.source` 与 `manifest.projection_mode`。
- 回退：移除 settings 推导分支与 `markers.source`，恢复旧 fail-closed 用例；证据保留。
- 诚实边界：只读投影仍是 manifest 层呈现语义，核侧排除源配置由 `OPENCODE_DISABLE_PROJECT_CONFIG=1` 保证，未改核。

## 十九、D-WP2-9 + 器械修正交接（2026-11-03 · 三段）

### 19.1 工程过程（按序）

1. 人类裁 D-WP2-9 = 产品红（只写被选 pair；额外件须机读 `extra_attributed` + 授权）。
2. `eureka-migration` skill 收敛：B8 + references（specs/config/documents 禁合成/合并/补未选）；校验器 V3 以 `extra_attributed` 判红。
3. 器械修正：D-WP2-6 冷启动就绪；D-WP2-7 RC-09 收窄；D-WP2-8 恒 reset；各红先证。
4. 离线回归：`--red-first` 38/38、`--wait-redgreen` 7/3、`--instrument-selftest` 3/3、`extra_attributed` 4/2。
5. 三案复跑：资源门 BLOCKED（峰值 9688 < 10000）→ 未起 dev、未执行；未伪造。

### 19.2 交接状态（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| D-WP2-9 修复面 | **`已闭合`** | B8 + references + 机读红先证 |
| D-WP2-6/7/8 器械 | **`已闭合`** | 各红先证 3/3 |
| WP2 / FC2 | **`未闭合`** | 三案端到端复跑未执行（资源门） |
| f29 | **`未闭合`** | 不越级宣称 |

### 19.3 接续入口

- 资源恢复 ≥10000MB 后，offset 22 同序复跑 case-1/2/3（`--reset` 已恒生效）；case-2 verdict 三分：不补写→绿；补写+机读登记授权→绿；补写未登记→**产品红**。
- 建议把 `v3_alignment()` 的 `extra_attributed` 解析与 `wp2_real_migration_assertions.md` 同步（已在草案 §六 登记）。

## 二十、CP4 复核材料交接（2026-11-03 · 三段）

> 性质：**材料组装批**（不是收口批）。本轮**不开 dev、不触共享核 4096 / 桥 8770 / guardian、不触 offset 22、不做真实模型回合、不拉 GN-004**。变更档：`.trae/documents/20261103_模块0_CP4材料与V4缺项.md`。

### 20.1 工程过程（按序）

1. 读必读面：`AGENTS.md §4.1.1/§4.10/§4.13`、`20261103_模块0_S5W1P第九轮执行.md`、f29 四锚相关段（spec §十三、checklist §十二/§十七/§十九/§二十、tasks v13–v15、本 note §十八/§十九）、`wp5_scenario_matrix.md`、`test_reports/f29/w2/wp4_*` / `wp2_real_migration_run_20261103T031806.json`。
2. `s0401` 写前闸门：目标全部 = 工程交接锚点 / 证据域 → `ALLOWED`（未触核心资产与禁写面）。
3. 采集 26 个证据文件 sha256（含 4 个 f25 T3 文件）；核对证据文件结构（`wp5_channelB_*.json` = `summary` + `records`，格判定在 `summary.cells[*].verdict`）。
4. 产出 `test_reports/f29/cp4_review_package.md`：四节（证据索引 / 三值 / 残余 / GN-004 检查清单）。
5. 追加本文件 §二十 + `checklist.md §二十一`（CP4 材料索引）。
6. 取证纪律自查：offset 22 三口空闲；共享核 4096 owner 36228、桥 8770 owner 39560、人类 23333 owner 38440 前后一致；未起进程。

### 20.2 交接状态（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| `[V] V2b` | **`已闭合`** | 人类 S4 + 24 格冻结（`spec.md §十三`） |
| **FC5** | **`已闭合`** | 24 格 + V2b + WP4/FC4 双证（§十八） |
| **WP4 / FC4** | **`已闭合`** | spawn 五态 + 消费侧双侧证据（§十七/§十九） |
| **WP5** | **`已闭合`** | 逐格可运行、0 空格（§十八） |
| **CP4** | **`未闭合`** | **待 GN-004 独立审查 + 人类裁决**（本批只备材料） |
| **CP3（W3 收口）** | **`未闭合`** | WP9 未启动 |
| **CP2（W2 收口）** | **`未闭合`** | WP2 case-2 RC-07 未处置完 |
| f29 支线 | **`未闭合`** | 不越级宣称 |

**未闭合项（显式）**：

1. CP4 的**流程项**：GN-004 未审、人类未裁 → 不得收口。
2. WP2 case-2（RC-07）属 CP2 / FC2 线，**与本 CP4 无关**，不得并入以免混淆检查点边界。
3. WP9 未启动 → CP3 仍 `未闭合`。
4. sha256 表对**取证时点**成立；后续轮次若重写证据文件须重算并追加，不覆写。

### 20.3 最终结果（产出物 + 接续入口）

**产出物**：

- `test_reports/f29/cp4_review_package.md`（新）
- `checklist.md §二十一`（CP4 材料索引）
- 本 note §二十
- `.trae/documents/20261103_模块0_CP4材料与V4缺项.md`（变更档）

**验证结论**：CP4 的证据侧（V2b 语义冻结 + WP5 24 格 + WP4 双证）已在复核包内逐条可复算；残余仅剩「审查与裁决未发生」这一流程项。**本轮不宣称 CP4 闭合。**

**接续入口**：

1. 主线程按 `cp4_review_package.md §4.1` 的 12 文件清单拉起 GN-004（工作范围 = 复核包 §4.2 的 A1–A12）。
2. GN-004 结论若为「阻断」→ 按 §4.4 对应项修正后**完整复审**（不得只审修正点）；若「警示放行」→ 登记后进入人类裁决。
3. 人类裁决收口后才可把 CP4 回填为 `已闭合`；CP4 闭合不自动等于 CP3 / CP6 闭合（WP9 / WP10 另计）。
4. 回退：删除本节 + `checklist.md §二十一` + 复核包 + 变更档；既有证据文件不重写。

## 二十一、WP2 D 批资源门交接（2026-11-03 · 三段）

### 21.1 工程过程

1. 资源门：起 7806 / 复核 8280.3 → 180s 内 13 采样峰值 9973.0（<10000）→ 不出手。
2. 只读预检（未起 dev）：桥 8770 200 / 核 4096 200 / `/skill` 52 含 `eureka-migration` / 无其它 dev。
3. 三案 0/3 执行；未伪造 verdict。

### 21.2 交接状态（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| WP2 / FC2 | **`未闭合`** | 资源门 BLOCKED；三案未执行 |
| CP4 | **`未闭合`** | 材料已备（`test_reports/f29/cp4_review_package.md`），待 GN-004 + 人类 |
| f29 | **`未闭合`** | 不越级宣称 |

### 21.3 接续入口

- 待整机 avail 稳定 ≥10000MB（建议连续 2 次采样 ≥10000 且无其它 dev）→ offset 22 三案（`--reset` 恒生效）；case-2 三分判。
- CP4：主线程按 `cp4_review_package.md §4.1` 拉起 GN-004 → 人类收口。

## 二十二、WP2/FC2 CP2 独立审查（2026-11-03 · 三段）

> 口径更正（W-2）：§20.2 的「CP2 = 未闭合｜WP2 case-2 RC-07 未处置完」与 §21.2 的 D 批资源门口径已被后续批取代；**现行状态以本节为准**。

### 22.1 工程过程（按序）

1. 组 CP2 送审包 `test_reports/f29/cp2_review_package.md`（WP2/FC2 定义、三案 38/38、红先证两跑、器械自检、D-WP2-9/B8 根因修复、与 CP4 B-1 关系、A1–A12、三值建议）。
2. 真拉 `subagent_type='GN-004'`：`task_id = ses_e60bc958bffeXHD54vBV8BnTy5`（10:36–10:39）。
3. GN-004 结论：**A1–A12 全通过；CAUTION-PASS，无阻断**；WP2/FC2 建议 `已闭合`（附 W-1 边界）；**CP2 保持 `未闭合`**（WP7/WP8 未启动）。
4. 按 handle：W-2 追加本节 + `checklist §二十四` + `tasks v18`；O-1/O-2 在送审包追加 §十一 勘误（原文保留）；W-1/W-3 登记呈人类。
5. 本轮未起 dev、未触共享核/桥/人类端口、未做真实模型回合、未 git 提交。

### 22.2 交接状态（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| **WP2 / FC2** | **`已闭合`（建议；待人类签收）** | 三案 38/38 + B8 生效 + 红先证 + 器械自检；GN-004 A1–A12 通过 |
| **CP2（W2 收口）** | **`未闭合`** | `checklist §三` 判据 = WP2/WP7/WP8；WP7/WP8 `未开始` |
| **CP4** | **`未闭合`** | B-1 的 WP2 前置可随签收消除；B-2 + W-1~W-5 / O-1/O-2 仍待人类 |
| **CP3** | **`未闭合`** | WP9 未启动 |
| **f29** | **`未闭合`** | 不越级宣称 |

**未闭合项（显式）**：

1. 人类尚未签收 WP2/FC2（本叶不代签）。
2. CP2 仍缺 WP7/WP8（未启动）。
3. CP4 B-2（人类收口）与 W-1~W-5 / O-1/O-2 未处置。
4. W-1（RC-09 指纹盲区）/ W-3（夹具载体 vs 真实工程迁移）待人类裁（H-4 / 终局证据口径）。
5. W-2 已由本节更正；O-1/O-2 已由送审包 §十一 勘误。

### 22.3 最终结果（产出物 + 接续入口）

**产出物**：

- `test_reports/f29/cp2_review_package.md`（新；追加 §十一 勘误后 sha256 `f5b84e20c47de135e768986e30f9cf49f2a34235e6269f1851baa15f0523533b` / 21220B）
- `test_reports/f29/cp2_gn004_result.md`（新；GN-004 结论归档）
- `checklist.md §二十四`、本 note §二十二、`tasks.md v18`、`s5-finalization/tasks.md` f29 行
- `.trae/documents/20261103_模块0_f29_CP2收口审查.md`（变更档）

**验证结论**：WP2/FC2 证据面成立并经 GN-004 独立复核（A1–A12 全通过）；CP2 因 WP7/WP8 未启动保持 `未闭合`；CP4 仍 `未闭合`。**本轮不宣称 CP2/CP4/f29 闭合。**

**接续入口**：

1. 主线程把闸门包呈人类：H-1 WP2/FC2 签收 → H-2 CP2 处置 → H-3 CP4 B-1 / H-4 W-1 边界 / H-5 锚点更正。
2. 人类签收 WP2/FC2 后：CP4 的 B-1 WP2 前置消除，可按 `cp4_gn004_result.md` 继续处置 B-2 + W-1~W-5。
3. CP2 收口需先启动/闭合 WP7（全局锚点热加载）与 WP8（命名打通）。
4. 回退：删除本节 + `checklist §二十四` + `tasks v18` + 两个 `test_reports/f29/cp2_*` 文件 + 变更档；既有证据不动。

**人类签收（2026-11-03，会话内）**：WP2/FC2 = **`已闭合`（人类批准）**；CP2 保持 `未闭合`（后续推 WP7/WP8）。CP4 的 B-1（WP2 前置）自此消除，B-2 与 W-1~W-5 仍待处置。

## 二十三、CP4 收口准备交接（B-1 消除 + W 项处置 + GN-004 复核 · 2026-11-03 · 三段）

> 变更档：`.trae/documents/20261103_模块0_f29_CP4收口准备.md`。
> 送审包：`test_reports/f29/cp4_final_package.md`（旧包 `cp4_review_package.md` 原样保留）。
> 签收材料：`test_reports/f29/cp4_signoff_sheet.md`。

### 23.1 工程过程（按序）

1. 读必读面：`cp4_review_package.md`、`cp4_gn004_result.md`、`cp2_review_package.md`、`cp2_gn004_result.md`、f29 四锚、`s5-finalization/tasks.md` 台账。
2. `s0401` 判定：`.trae/specs/**` / `.trae/documents/**` / `test_reports/**` = 工程交接锚点 / 证据域 → `ALLOWED`。
3. 写变更档（先写后改）。
4. 产出 `cp4_final_package.md`：B-1 消除证据链、W-1/W-5 更正、W-2/W-3/W-4 登记（W-4 = 未补五态读回）、O-1/O-2 登记、A1–A12、三值。
5. 更正 `tasks.md §四` WP2/WP4/WP5 三行（状态 + `actual agent id` / 缺失说明 + 第二落点）+ `v19`；更正旧变更档 frontmatter（W-5）。
6. 追加 `checklist.md §二十五`、本节。
7. 真拉 `subagent_type='GN-004'` 复核更新后的包（`task_id = ses_e5e6fb201ffeembpdpRu3fIxy5`）；结论 **CAUTION-PASS + `[SOFT_BLOCK] SB-B`**；按 handle 修正 SB-B / W-6~W-9 后落盘 `cp4_final_gn004_result.md`。
8. 产出 `cp4_signoff_sheet.md`；更新 `s5-finalization/tasks.md` f29 行。
9. **本批自纠**：首稿曾在审查前把「GN-004 结论」预写进 v19 / 本节步骤 7 / §23.3 / s5 行（SB-B），且签收单尚未落地（W-7）；已全部改为引用**真实结果文件与真实 `task_id`**，并补齐签收单。

### 23.2 交接状态（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| **WP2 / FC2** | **`已闭合`** | 人类 2026-11-03 签收（§二十二 末行） |
| **WP4 / FC4** | **`已闭合`** | §十九 / `checklist §十七/§十九` |
| **WP5 / FC5** | **`已闭合`** | `checklist §十八` |
| `[V] V2b` | **`已闭合`** | `spec.md §十三` |
| **CP2（W2 收口）** | **`未闭合`** | WP7/WP8 `未开始` |
| **CP3（W3 收口）** | **`未闭合`** | WP9 未启动 |
| **CP4（W4 收口）** | **`未闭合`** | **B-1 已消除；唯一阻断 = B-2（人类收口裁决未发生）** |
| **f29** | **`未闭合`** | 不越级宣称 |

**未闭合项（显式）**：

1. **B-2**：CP4 人类收口裁决未发生（[V] 第二闸门）。
2. W-2/W-3/W-4 = 已登记边界（不阻断）；W-4 明确**未补五态读回**。
3. CP2 缺 WP7/WP8；CP3 缺 WP9；f29 CP6 未到。

### 23.3 最终结果（产出物 + 接续入口）

**产出物**：

- `test_reports/f29/cp4_final_package.md`（新）
- `test_reports/f29/cp4_final_gn004_result.md`（新）
- `test_reports/f29/cp4_signoff_sheet.md`（新）
- `checklist.md §二十五`、本 note §二十三、`tasks.md §四` 更正 + `v19`、`s5-finalization/tasks.md` f29 行
- `.trae/documents/20261103_模块0_f29_CP4收口准备.md`

**验证结论**：B-1 已由 WP2/FC2 人类签收消除（`{WP2,WP4}→WP5` 前置**事后满足**，非时序自然满足；**H-3=A 为推论标注**）；W-1/W-5 已更正，W-2/W-3/W-4 已登记边界（W-4 = 未补五态读回）；GN-004 两轮复核（`ses_e5e6fb201ffeembpdpRu3fIxy5` / `ses_e5e683733ffeU3zqH4xIRcqKqP`）结论 = **CAUTION-PASS**（首轮含 SB-B，已修；次轮无 SB-B，残留 W-a~W-d 已修）；A1–A12 不回归；**CP4 仍 `未闭合`，修正后唯一门 = B-2**（另需人类知悉 W-2/W-3/W-4 边界与 H-3 推论性质）。**不宣称 CP4 / W4 / f29 闭合。**

**接续入口**：

1. 主线程把 `cp4_signoff_sheet.md` 呈人类 → 人类对 CP4 收口裁决（H-2 A/B/C）。
2. 人类批准后，才可把 CP4 回填 `已闭合`；CP4 闭合不等同 CP3 / CP6 闭合。
3. 若人类要求，W-2/W-3/W-4 可另立补证批（代表格真实 mask kernel 复跑 / guardian 全局层 / 五态含 `OPENCODE_CONFIG` 读回）。
4. 回退：删除 §23 + `cp4_final_*` 三文件 + checklist §25 + tasks v19 + s5 f29 行追加 + 变更档；§四 三行恢复 v18；旧包与既有证据不动。

## 二十四、S-C4 静态设计包交接（2026-11-07 · 三段）

> 性质：**静态设计 / 裁决包**（`ledger/s_c4_package.md`）。**不跑 live、不启 dev、不碰共享核/桥、不改产品码、不写 `.eureka` 实体、不写 `current-note.md`。**
> 四锚已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + 本 note 原文；读取时间 = 2026-11-07 10:31–10:40（+08）。**四锚已读: spec.md / topology.md / tasks.md / checklist.md**。
> 时间墙：静态单步 ≤30s、整轮 ≤5min；资源门 avail 10862MB（≥6144）；无 live、无无界循环。

### 24.1 工程过程（按序）

1. 逐份读四锚 + note；同读 `branch_gap_audit.md` f29 段、`topology_opt_proposal.md` §2.3（TK-3/TK-9）/§3.3（L-7）/§4.1（S-C4）/§4.2（L-7）、`f25 ledger/s_c1_package.md`、`AGENTS §4.1.1`、`cherry-write-surface.md` D 组、`test_reports/f29/**`（w1/w2 + cp2/cp4 五件）。
2. 只读核对 `.eureka` 现状（六目录 + `.eureka/config/{migration.*,settings.*,opencode.eureka.json,mode_switch.jsonl,.gitkeep}`；`load-list.json` / `naming-prompt.md` 不存在）、`sessions.index.jsonl` 字段与 `name:"未命名"`。
3. 只读核对写面：`.eureka/config/**`（f29）、`.eureka/sessions.index.jsonl`（f29/WP8）、cherry D 组（`hooks/useTopic.ts` + `services/sessionNaming.ts` 新）、TK-3/TK-10 现状。
4. 产出 `ledger/s_c4_package.md` + 本节；**未开 dev、未跑 live、未跑 F40、未改产品码 / `.eureka` 实体 / rules / AGENTS / current-note**。

### 24.2 交接状态（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| 本包（静态文档） | **`已闭合`** | `ledger/s_c4_package.md` |
| WP7 / FC7 | **`未开始`** | `tasks.md §四`；包 §1.1 |
| WP8 / FC8 | **`未开始`** | `tasks.md §四`；包 §1.2 |
| WP9 / FC9 | **`未开始`** | `tasks.md §四`；包 §1.3 |
| CP2 | **`未闭合`** | WP2 已闭；WP7/WP8 未开始 |
| CP3 | **`未闭合`** | WP4 已闭；WP9 未启动 |
| CP4 | **`未闭合`** | 唯一门 = B-2 人类收口（`cp4_signoff_sheet.md §四` H-CP4-1） |
| CP6 | **`未闭合`** | 补列 WP0/FC0 + WP3/FC3 + WP7/8/9 + CP1–CP5 + G2 |
| f29 / C11 | **`未闭合`** | 不越级宣称 |

**关键口径修正**：`branch_gap_audit` f29 行的「WP7/8/9 + CP2/3/4/6」是粗分组，**未列 WP0/FC0 与 WP3/FC3**；本包按四锚补列。**WP8 不等 f25 骨架**（`.eureka` 写面仅 `sessions.index.jsonl`；硬门 = V2/TK-10/TK-3）。

### 24.3 最终结果 / 接续入口

- 产出：`ledger/s_c4_package.md`（WP7/8/9 逐项包；CP2/3/4/6 缺口；init/迁移/热加载/命名不可逆点；第一波顺序与宽度；TK-9/TK-3 要点；待人类清单）。
- 第一波：前置 = **f25 V4 冻结 + f29 WP0/V2 留痕**；A 静态 3 叶并行（宽度 3）→ B 单窗串行 live（WP8 → 回归 → WP7 → WP9；宽度 1）→ C 收口（CP2/CP3/CP4 → WP10/CP5 → CP6）。CP4 B-2 人类裁决可与 A/B 并行。
- 待人类：CP4 B-2（H-CP4-1..4）；f25 V4；f29 V2 按支线留痕；FC3 是否以 WP2 IN-02 `completed` 回填（需显式判定）。
- 回退：删除 `ledger/s_c4_package.md` + 本节；既有证据与锚点不动。
- **不宣称** C11 / CP2 / CP3 / CP4 / CP6 / f29 任一闭合。

## 二十五、W4-P1 静态实现交接（2026-11-08 · 三段）

> 性质：**静态实现 + 静态证据**（`ledger/w4p1_static_brief.md`）。**不跑 live / 不起 dev / 不碰共享核 4096 / 桥 8770 / Cherry 23333 / 不改 `public/` / 不写 madoka / 不写 `current-note.md`。**
> 四锚已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + 本 note 原文；读取时间 = 2026-11-08（静态）。**四锚已读: spec.md / topology.md / tasks.md / checklist.md**。
> 时间墙：纯静态；F40 适配器 green+red `total_wall=1.128s`；资源门开工 avail ≈13515MB。**无 live、无 dev、无无界循环。**

### 25.1 工程过程（按序）

1. 读 f29 四锚 + note；同读 `DECISION_ALIGNMENT` / `S5_REPLAN_v2` / `branch_gap_audit` f29 段 / `f25 ledger/w1a_semantic_freeze.md` / `f29 ledger/s_c4_package.md` / `test_reports/f25/v4_gap_list.md` / `f25 i1_i2_offline_plan.md`。
2. 只读核对 V4 → f29 前置：V4 语义已冻（12 点）；V4 整体 `未闭合`；H2 i18n / `.opencode` G3 patch 未应用；WP0/V2 未完成 → **WP8 阻塞，WP7/WP9 不触核可落**。`.eureka` 六目录物理存在且属上游裁决⑩/§4.1.1，非本轮新增；f25 12 冻结条目未单列该约定 → 登记为记录粒度备注，**不宣称 V4 覆盖该项**。
3. 落 WP7 `.eureka/config/load-list.json`（conservative；仅 current-note.md；不可激活）+ WP9 `.eureka/config/naming-prompt.md`（限长 + 机判纪律）。
4. 写静态复算器并经 **F40 唯一入口**跑 green/red → green 52/52、red 7/7。
5. 写 `f25/ledger/w4p1_c4_live_prep.md`（C4 live 入口/设计/R1–R8/验收/时间墙/停手）。
6. append `tasks v20` / 本 note §二十五 / `checklist §二十六` + 本 brief。**未开 dev、未跑 live、未改产品码 / public / current-note。**

### 25.2 交接状态（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| WP7 / FC7 | **`未闭合`** | 静态清单已落（`load-list.json`）；FC7 需 live |
| WP8 / FC8 | **`未开始`** | V2 / WP0 / TK-10 / TK-3 未满足；命名链不在 `.eureka` 写面 |
| WP9 / FC9 | **`未闭合`** | 提示词 + 静态红先证已落；通道 B 未跑 |
| CP2 / CP3 / CP4 / CP6 | **`未闭合`** | 本波不改变（CP4 唯一门 = B-2 人类收口） |
| f29 / C11 | **`未闭合`** | 不越级宣称 |
| f25 C4 | **`未闭合`**（live 前置已备，未执行） | `f25/ledger/w4p1_c4_live_prep.md` |

**关键口径**：`load-list.json` 是清单不是生效——`settings.json` 不存在，`anchor_hotload.mode` 默认 `off`；本波**不写 settings.json**，故生效面不变。`naming-prompt.md` 只提供提示词，不接线命名链。

### 25.3 最终结果 / 接续入口

- 产出：`.eureka/config/{load-list.json,naming-prompt.md}`；`test_reports/f29/w4p1_static/**`（F40 green 52/52、red 7/7）；`ledger/w4p1_static_brief.md`；`tasks v20`；本 note §二十五；`checklist §二十六`；`f25/ledger/w4p1_c4_live_prep.md`。
- 接续：WP7 live（改 current-note → 下一轮 → 核侧检索）与 WP9 通道 B（真实会话命名）需 dev 窗口；WP8 需先完成 WP0/V2 + TK-10/TK-3 + cherry D 组写权；C4 按 f25 prep §四 执行（F40 入口 + 单窗）。
- task_id：执行叶未从 task 工具结果看到自身 `task_id`，按缺失登记，不编造。
- 回退：删除本 §二十五 + `tasks v20` + `checklist §二十六` + `ledger/w4p1_static_brief.md` + 两个 `.eureka/config` 新文件 + `test_reports/f29/w4p1_static/**`；既有证据不动。
- **不宣称** WP7/WP8/WP9、CP2/CP3/CP6、C11/f29 任一闭合。

## 二十六、WP0 静态核查 + WP8 静态设计交接（2026-11-08 · 三段）

> 性质：**纯静态 / 只读**（`ledger/f29_wp0_wp8_brief.md`）。**不跑 live / 不起 dev / 不重启核 / 不碰共享核 4096 / 桥 8770 / Cherry 23333 / 不改 `public/` / 不写 `current-note.md` / 不写产品码 / 不创建 `settings.json`。**
> 四锚已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + 本 note 原文；读取时间 = 2026-11-08。**四锚已读: spec.md / topology.md / tasks.md / checklist.md**。
> 时间墙：纯静态；F40 green+red `wall_actual_total=1.088s`；资源门 avail 13285.5MB。**无 live、无 dev、无无界循环。**

### 26.1 工程过程（按序）

1. 逐份读 f29 四锚 + note；同读 `w4p1_static_brief`、`s_c4_package`、`DECISION_ALIGNMENT` / `S5_REPLAN_v2` f29/WP8 段、`closeout_progress`、`topology_proposal §17.4`、`test_reports/f29/w4p1_static/**`。
2. 只读采集核现态指纹（版本 / git HEAD / lease / 配置 hash / 相关文件 mtime+SHA256 / 端口 owner / 资源 / 索引基线）。
3. 只读核对核配置加载路径与 title 链（file:line），确认 WP4/WP6/WP8 的改核必要性。
4. 只读核对 `.eureka/config/{load-list,naming-prompt}` × `settings.schema.json` 一致性；确认 `settings.json` 不存在。
5. 产出 `test_reports/f29/wp0_checklist.md` + `wp0_fingerprint.json` + `test_reports/f29/wp8_static/title_chain_manifest.json`。
6. 实现 `check_wp8_static.py` 并经 **F40 唯一入口**跑 green/red（76/76、11/11）。
7. 写本 brief + append `tasks v21` / 本 note §二十六 / `checklist §二十七`。

### 26.2 交接状态（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| WP0 静态核查表 / 指纹 | **已完成（静态面）** | `wp0_checklist.md` / `wp0_fingerprint.json` |
| WP0 / FC0 / CP0b | **`未闭合`** | 缺 f29 支线级 V2 留痕（B-WP0-1） |
| WP8 静态设计 | **已完成** | `ledger/f29_wp0_wp8_brief.md` §二~§六；manifest |
| WP8 / FC8 | **`未开始`（执行 BLOCKED）** | B-WP8-1/2/3/5；F-WP8-1 未裁 |
| 通道 A（静态） | **PASS（76/76 + 11/11）** | F40 证据 |
| 通道 B（live） | **未执行（设计已定）** | brief §6.2 |
| CP2 / CP3 / CP4 / CP6 | **`未闭合`** | 本波不改变 |
| f29 / C11 | **`未闭合`** | 不越级宣称 |

**未闭合项（显式）**：

1. **B-WP0-1**：f29 支线级 V2 留痕未落 → 改核路径阻塞；FC0/CP0b 未闭合。
2. **B-WP8-1/2/3**：`messageThunk.ts` / `SessionService.ts` / `handlers/sessions.ts` / `ApiService.ts` 未列入 cherry-write-surface → agent session 自动命名 + 索引回填 + WP9 接线不可开工。
3. **B-WP8-5**：`sessions.index.jsonl` 无父子链（parent 非空 0）。
4. **分叉待裁**：F-WP8-1（零核 vs 改核）/ F-WP8-2（命名系统范围）/ F-WP8-3（索引写者）/ F-WP8-4（长度口径）/ F-WP8-5（WP9 接线点）。

### 26.3 最终结果 / 接续入口

- 产出：`test_reports/f29/wp0_checklist.md`；`test_reports/f29/wp0_fingerprint.json`；`test_reports/f29/wp8_static/title_chain_manifest.json`；`test_reports/f29/wp8_static/check_wp8_static.py` + F40 证据；`ledger/f29_wp0_wp8_brief.md`；`tasks v21`；本 note §二十六；`checklist §二十七`。
- 接续：① 主线程/人类裁 F-WP8-1（零核 vs 改核）→ 决定 V2/TK-10 是否仍需要；② 裁 F-WP8-2/F-WP8-3 → 补列 cherry 主进程写面；③ 取 TK-3 → U0 自动补名；④ 通道 A 补 TS 单测；⑤ live 前置门通过后按 brief §6.2 在 offset 47/48 跑三轨迹。
- task_id：执行叶未从 task 工具结果看到自身 `task_id`，按缺失登记，不编造。
- 回退：删除 §二十六 + `tasks v21` + `checklist §二十七` + `ledger/f29_wp0_wp8_brief.md` + `test_reports/f29/wp0_checklist.md` + `test_reports/f29/wp0_fingerprint.json` + `test_reports/f29/wp8_static/**`；既有证据不动。
- **不宣称** WP0/FC0/CP0b、WP8/FC8、CP2/CP3/CP4/CP6、C11/f29 任一闭合。




## 二十七、F-04 命名打通 / 索引投影落地（2026-11-09 · 三段交接）

> 性质：实现叶（非纯只读）。边界：不碰 `public/`/`current-note.md`/`DECISION_SHEET.md`/23333；共享核 4096 / 桥 8770 未重启；不宣称闭合。
> 四锚已读：spec/topology/tasks/checklist 原文（2026-11-09）。权威记录：`ledger/f04_impl_brief.md`；变更档 `.trae/documents/20261109_模块0_f04_impl.md`。

### 27.1 工程过程
读四锚 + 复用分析 + WP8 设计 + F-04 裁决 → 读 cherry 命名链/索引 + opencode title/task + 治理三族 config → 实现 G1 投影 / G2 校验器与接线 / G3 同构命名 → 补测试 → F40 静态 green/red + vitest + 回归 → 记录写面 → 变更档 + 四锚 append。

### 27.2 交接状态（三值）
| 项 | 三值 | 依据 |
|---|---|---|
| G1 索引投影 | `未闭合` | 实现 + 通道 A 绿；live 未跑 |
| G2 命名纪律 | `未闭合` | 实现 + 通道 A 绿；live 未跑 |
| G3 治理同构 | `未闭合` | 实现 + 通道 A 绿；live 未跑 |
| 通道 A | PASS | 静态 24/24+24/24；vitest 27+16；回归 61 |
| 通道 B | `当前不可判定` | 未执行（offset45 free / avail 19.1GB；未起 dev） |
| WP8/WP9/FC8/FC9 | `未闭合` | 本波不改变 |
| CP2/CP3/CP4/CP6/f29 | `未闭合` | 不越级宣称 |

### 27.3 最终结果 / 接续入口
- 产出：代码改动（见变更档 related_files）；`test_reports/f29/f04_impl/**`（F40 证据）；`cherry-write-surface.md` P 组；本 note；`tasks v22`；`checklist §二十八`；`spec §十四`；`topology §十四 v6`；`ledger/f04_impl_brief.md`。
- 接续：资源窗口内按 `f29_wp0_wp8_brief §6.2` 在 offset45 跑主/子/深嵌套命名 + 索引对账 + 失败降级 live，再交 GN-004。
- task_id：执行叶未获自身 `task_id`，按缺失登记，不编造；由拉起方回填。
- 回退：见变更档 §四 / checklist §二十八。
- **不宣称** WP8/WP9/FC8/FC9、CP2/CP3/CP4/CP6、f29/C11 任一闭合。


<!-- S5-GLOBAL-20261113 -->
## 人类门材料（append-only，2026-11-13）

- 材料：`test_reports/s5_global_20261113/human_gates/f29.md`（12 待裁 / 32 选项 / 21 证据）。
- 关键：CP4 收口 H-CP4-1..4；F-WP8-1 零核 vs 改核；F-WP8-4 长度口径；WP9 接线点；cherry 写面补列。
- 未执行 WP8 live；未碰核/桥/dev。
- 三值：材料完成；裁决未开始；f29 未闭合。

<!-- S5-PARALLEL-20261113 -->
## 人类门材料 · 独立复核（append-only，2026-11-13）

- 叶 task_id：`ses_e2dd1df57ffes07hE6Lo1WLo1V`（S5-PARALLEL E4）。
- 44 项 / 129 选项独立复算一致；本支线 12 项 / 32 选项；证据存在率 100%。
- stale 校正：CP4 / F-WP8-1 / F-WP8-4 / WP9 / cherry 写面材料与四锚一致，无状态变化；WP8 live 仍禁止开启。
- V2 五件仍 `awaiting_human`（5/5），`public/schema/prokaryon/` 不存在；治理可达，状态未变。
- 证据：`test_reports/s5_parallel_20261113/human_gates/**` + `v2_state/**`；组账 `LEDGER.md §五`。
- 三值：材料完成；裁决未开始；f29 未闭合。

## 二十八、追加波 W6：工程仓初始化 + 逐轮热加载（2026-12-02 · 三段）

> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + 本 note 原文；读取时间 = 2026-12-02（本回合）。判据 FC11–FC14 = `spec.md §十五`；变更档 = `.trae/documents/20261202_模块0_f29工程仓初始化与热加载.md`。

### 28.1 工程过程（按序）

1. 读 f29 四锚 + note；勘察现行代码（`prompt_assembly` / `execution` / `builtin_tools` / `u0_http_bridge` / `EurekaAgentService` / `MadokaSwitch` / `useMadokaMode` / `useEurekaProbe` / `EurekaProbeButton` / `SessionWorkspaceMeta`）。
2. 人类裁决四项（2026-12-02）：工程仓 = `session.accessible_paths[0]` + 触核；初始化复制应用 `.eureka/{rules,skills,agents}`（rules-0~8、22 skills、3 agents），六对标物骨架，只新增不覆盖，强制初始化覆盖刷新模板 rules/skills/agents；“不再提醒”勾选；独立初始化演出。
3. 落变更档（先写后改）；四锚 append（spec §十五 / topology §十四 v7 / tasks §六 v23 / checklist §二十九 / 本节）。

### 28.2 交接状态（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| W6-A 工程仓穿透（触核） | `实现完成；FC11 PASS` | w6a 子代理 + W6-D 独立验证 |
| W6-B 初始化核心（主进程） | `实现完成；FC12 PASS` | w6b + w6d 真实服务类实验 |
| W6-C UI 接线 + 演出 | `实现完成；FC13 通道 A PASS / UI 注入 BLOCKED` | w6c 74 tests + 红先证 |
| W6-D 双通道验证 | `已完成` | FC11/12/14 PASS；FC13 BLOCKED |
| FC11 / FC12 / FC14 | `已闭合` | w6d REPORT |
| FC13 | `当前不可判定`（BLOCKED） | UI 注入未执行 |
| f29 / C11 | `未闭合` | 不越级宣称 |

### 28.3 最终结果 / 接续入口

- 产出：变更档 §五 + 四锚 append + W6-A/B/C/D 实现与证据（`test_reports/f29/w6/**`）。
- 验证：FC11/FC12/FC14 PASS（含真实 TUI 二进制 live）；FC13 通道 A PASS、UI 注入 BLOCKED。
- 接续：① 人类在 Cherry 里点 eureka/切仓做一次 UI 活测（或另起隔离 dev 补 CDP）；② 读面显示工程仓根可另取 `session.created.data.workspace_root`；③ 旧 `EurekaProbeButton` 8 目录口径建议删除/改指向。
- 回退：删除本节 + 四锚 append + 变更档 + 本波代码/证据；既有 f29 结论不动。

## 二十九、2026-12-02 后续对齐（f44 D2/D3 复核 · append-only）

- f44-runtime-bundle 的 D2/D3 对 f29 W6 做了跨支线复核：
  - **D2 在共享核 23336（旧代码）**上尝试“临时仓 `.eureka/rules` A→B”失败 → `UNDECIDABLE`；根因 = 共享核未加载 W6-A2 新代码，**非产品缺陷**。
  - **D3 用全隔离私有核（新代码）**验证：`location=A` → system 含 A；A→B → 第二轮含 B、不含 A；同会话 `location=B` → 逐轮切根；RED 不传 location → 主仓。**W6-A/A2 的 per-session 根与热加载在真实新核上成立。**
- **F29 W6 状态不变**：FC11/FC12/FC14 = `已闭合`；FC13 初始化 UI 活测 = `当前不可判定（BLOCKED）`，并入 **F44-O 首启 onboarding**；f29/C11 仍未闭合。
- 证据：`test_reports/f44/d2/REPORT.md`、`test_reports/f44/d3/REPORT.md`；f44 四锚 `tasks W3`。
- 回退：删除本节；既有 f29 结论不动。
