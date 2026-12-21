# r2 · S5 W2/W3 未落码支线就绪度侦察（只读）

> **性质**：只读侦察报告。未改任何项目文件（唯一写入 = 本文件）；未启动/停止 dev、核、桥；未跑 live。
> **范围**：f25 / f26 / f28 / f29（W2/W3）+ f24 / f24-β / f35（收尾与基线）。
> **并行背景**（未在 9 支内，但占同一资源/写面）：f27、f34、f36、f37（模块13）、f30 已落资产。
> **三值纪律**：`已核`（有实体证据）/ `未闭合` / `当前不可判定`。无证据不写绿。

---

## 〇、口径更正（先看，避免全局调优基于错标）

| # | 输入口径 | 核对结果 | 证据 |
|---|---|---|---|
| K-1 | `20261101_模块7_指令模式定位修正.md`（f26 最新设计变更） | **未找到该文件名**。2026-11-01 唯一落盘变更为 **`20261101_模块7_指挥模式档位增补.md`**（8,249B / 2026-11-01 06:11），f26 五锚同批 06:04–06:15 更新。若人类另有一份「指令模式定位修正」稿，则其**当前不可判定（未落盘/不可检索）**；本报告按已落盘的「指挥模式 v6」分析。 | `.trae/documents/20261101_模块7_指挥模式档位增补.md`；f26 `spec.md` 修订 v6 / `topology.md` v7 |
| K-2 | f24 残余含「P1 67 项」 | **归属更正**：`P1 67 项` 属 **f31 残余**（`P1-C1 216 = 可切 67 / 需适配 7 / 保留 142 / 不可判定 0`），不属 f24。f24 残余 = `B-07b / G2 UI / P5 R3/R5/R9`。 | `current-note.md` f31 行 + 七字段④；f24 `spec.md §十一(2)` |
| K-3 | f24「67 项」类表述 | f24 侧相关数是 **动作条目 71 = T17 四场 + case1~67**（映射表 M-03），不是「67 项残余」。 | f24 `ledger/semantic_map.md §七`（21·61·71 来源计数）；f24 note v16 |
| K-4 | W1 是否已闭合 | **锚点分叉**：S5 `checklist.md §二 CP1 W1 收口 = 未闭合`；`current-note.md` 记 **W1 主线条件闭合**（f24/f30/f31/f33），f27 移入 W1-β 且未闭合。故「W2 是否可越过 W1 启动」**当前不可判定，需人类裁定门口径**。 | `.trae/specs/s5-finalization/checklist.md §二`；`current-note.md` 状态头 / f27 行 |

---

## 一、每支一行总表

| 支线 | 当前阶段（三值） | 依据路径 | 已落码 | 下一断面 |
|---|---|---|---|---|
| **f25** 规划体系 | **设计期 / 执行未启动**（四锚+note 齐；T1 警示放行于 v2，v5 E6 更正后**未再复审**） | `f25/spec.md §十一(2)`；`tasks.md §〇`；`checklist.md CP0/CP1` | 0 个 WP（P1–P3/T1–T3/H1–H3/C1/I1–I2 全未开始） | V4 门包 → 波次 A |
| **f26** 模式与启闭 | **设计期 / 执行未启动**（v6 三档增补已落；**v6 未过 T1 复审**） | `f26/spec.md §十三`；`note.md §〇/§四`；`20261101_模块7_指挥模式档位增补.md` | 0 个 WP（WP0–WP9 全未开始；但 WP4/WP6 有 f30 已落载波，见 §二） | WP0 契约核查 + [V] V3 |
| **f28** 能力融汇 | **设计期 / 执行未启动**（T1 警示放行于 v2） | `f28/spec.md §十三`；`topology.md §五`；`note.md §二` | 0 个 WP（WP0–WP7 全未开始） | WP0 能力矩阵 + 触核判定 |
| **f29** 运行时配置 | **设计期 / 执行未启动**（T1 警示放行于 v2；11 WP 全未开始） | `f29/spec.md §十一(2)`；`tasks.md §〇`；`topology.md §五` | 0 个 WP（WP0–WP10 全未开始） | WP0 触核核查 + [V] V2 |
| **f24** 双通道套装 | **条件闭合**（2026-10-21 人类终裁；残余挂账） | `f24/spec.md §十一(2)`；`checklist.md CP-f24-final`；`note.md §七` | 29 WP 已执行（B0–B5；条件通过） | 残余处置；F24-β 预留 |
| **f24-β** 分发前再冻结 | **未启动（预留）** | `f24-beta/spec.md` 文首；`note.md §一` | 0（占位五件） | 等 S5 全支线闭合 + 分发前 |
| **f35** 关键行为音效 | **B0 设计面闭 / 四锚不齐 / 验证未启动** | `f35/note.md §一/§四`；`spec.md §三`；`tasks.md §〇` | B0 普查与设计（21 事件；MVP 9） | D1–D5 裁决 → B1 |

**并行背景（占用 W2/W3 写面/窗口）**

| 支线 | 状态（三值） | 对 W2/W3 的直接含义 | 证据 |
|---|---|---|---|
| f27 集群树 | **未闭合（W1-β）** | 占 `AgentNavbar` / `AgentChat`（R9 P0 临时交集）；与 f26/f29/f37 撞挂点 | `current-note.md` f27 行；S5 `topology §6.3` |
| f36 核独立 | **W6/W7 未完成**；sidecar schema 1.0.0 已落 | 改 `modules/模块0` guard/lease + `start_dev` + cherry main + kernel 端口解析；与 f28/f29 共享 U0/核窗口 | `f36/spec.md §四`；`current-note.md` 状态头 |
| f34 卡死仲裁 | **未闭合**；P1 停泊 | 改核 `task`/`hangWindow` + 桥检测器 + cherry main；kernel train 占用 | `f34/spec.md §九`；`tasks.md` P1 停泊行 |
| f37 模块13 | **W1–W5 闭 / W6+H-13 P0 验证过 / H-14a 完成 / H-14b–f 未启 / F37 未终闭** | 写 `modules/模块13` + cherry `HsgEntry/AgentNavbar/AgentContent/electron.vite/tsconfig/vitest`；**不写核**；CH-HSG-2（anchor/v1→public）**未启动** | `f37-homura-s-gun/topology.md §三/§十二/§十三`；`tasks.md` CH-HSG-2 行 |
| f30 品牌/表现层 | **已闭合** | 已落地 `EurekaToggle/MadokaSwitch/useMadokaMode`（声明为 f26 WP4 载波）；残余 ⑪ 交 f26 W2 | `f30/note.md`；`cherry .../components/Eureka/EurekaToggle.tsx` 头注 |

---

## 二、工作包与波次清单

### 2.1 f25（12 WP / 波次 A–D；结构 MIS-1 = 6）

| WP | 波次 / [P] | 依赖 | 写面 | 闭合判据 |
|---|---|---|---|---|
| P1 规划 skill 主体 | A / A-6 | f23（外部） | `.eureka/skills/kongming-spec-forge/SKILL.md` | FC1/FC12 |
| P2 规划 skill 深页 | A / A-6 | P1（占位避让） | `.eureka/skills/kongming-spec-forge/references/*.md`×4 | FC1 |
| P3 四锚模板 | A / A-6 | f23 | `.eureka/specs/_template/{spec,topology,tasks,checklist,note}.md` | FC2 |
| T1 T1 仪器（无 description） | A / A-6 | P1/P3（镜像） | `.eureka/skills/gn004-eurekaspec-review/**` | FC5/FC12 + 红先证 |
| C1 装配与行为对齐 | A / A-6 | f23 E6（**已交付**） | kongming 装配引用 + f25 目录对账表 | FC9 |
| H1 三问钩子 rules | A / A-6 | **f23 严格** | eureka rules 段（**具体文件 TBD**；`.eureka/rules/**`） | FC3 |
| T2 GN-004 prompt 条件加载 | B1 / B1-2 | **T1 严格** | `.trae/documents/AC核文件/words.md` | FC6 |
| T3 T1 触发点契约 | B1 / B1-2 | **T1 严格** | `modules/模块5` / `modules/模块2` + 契约文件 | FC7 |
| H2 规划入口按钮 | B2 / B2-1 | P1,P3,H1 严格 | cherry `components/Tab/TabContainer.tsx` + 按钮 + i18n | FC4 |
| H3 现状对齐按钮 | B3 / B3-1 | P3,H1,H2（**同文件串行**） | 同 H2 + Homura 固定提示词 | FC8 |
| I1 一体联调 + V4 输入 | C / C-1 | 全部严格 | `.trae/specs/f25-*/` + `test_reports/f25/` | FC10（**V4 门**） |
| I2 双通道 + 活测清单 + note | D / D-1 | I1 严格 | `test_reports/f25/` + note | FC11 |

> 关键：**f25 不依赖 public 契约、不触核、不依赖 F37 anchor/v1**。波次 A 六点可离线并行；H2/H3 是唯一 cherry 写面（`TabContainer`），H2→H3 串行。

### 2.2 f26（10 WP / 波次 B1–B4；B3 宽 5）

| WP | 波次 / [P] | 依赖 | 写面 | 闭合判据 |
|---|---|---|---|---|
| WP0 契约冻结核查 [V]V3 | B1 / B1-2 | — | 只读 public U7 `.pyi` + schema；写 f26 目录核查记录 | f26-C1/C8 基准 |
| WP4 拨动开关共享机制（两态+三态） | B1 / B1-2 | — | cherry `components/Eureka/EurekaToggle.tsx`（**已存在**）、`hooks/useToggleTransition.ts`（**未存在**；f30 为 `useMadokaMode.ts`） | f26-C6 |
| WP1 U7 编译核心（三档） | B2 / B2-2 | WP0 严格 | `modules/模块7_档位配置器/{u7_mode_configurator.py,test_u7.py,__init__.py}`（**现仅 .gitkeep**） | f26-C1/C9 |
| WP6 启闭（madoka 层）拨动 | B2 / B2-2 | WP4 | `components/Eureka/EurekaQuickStartButton.tsx`、`pages/agents/AgentNavbar.tsx`、hooks/services（**f30 已有 MadokaSwitch/useMadokaMode 载波**） | f26-C2/C5 |
| WP2 档位注入治理运行时 | B3 / B3-5 | WP1 严格 | `modules/模块3_控制面闸门/{u3_control_plane_gate.py,madoka_orchestrator.py}`（**模块3 串行令牌**） | f26-C2/C3 |
| WP3 自压缩暴露 + 纪律 | B3 / B3-5 | WP1；接口依赖 f28 compact | 提示词段栈（TBD）+ `modules/模块0_核适配层/` 暴露过滤 hook | f26-C4 |
| WP5 贤者·指挥·疯狂拨动前端 | B3 / B3-5 | WP4 严格；WP2 接口级 | cherry `pages/home/Inputbar/tools/permissionModeTool.tsx`（**实际路径**）、`components/Popups/agent/AgentModal.tsx`、`config/agent.ts`、i18n | f26-C2 |
| WP7 madoka 构成显隐门控 | B3 / B3-5 | WP6 | 四门控层：渲染层 / cherry 主进程 / **核配置** / U0 桥 + spec §〇.2 清单 | f26-C5 |
| WP9 指挥模式行为纪律 | B3 / B3-5 | WP1；段栈与 WP3 区段隔离 | 提示词段栈（区段所有权）+ `modules/模块7` 档位语义表 | f26-C9 |
| WP8 一致性收口 + 双通道 | B4 / — | {WP2,WP3,WP5,WP7,WP9} | `test_reports/f26/**` + f26 目录 | f26-C2/C7/C8（**六组合**） |

> 关键：**WP4/WP6 不是绿地**——f30 D5b 已于 2026-10-18 落地 `EurekaToggle/MadokaSwitch/useMadokaMode`，且 `EurekaToggle.tsx` 头注自陈「f26 WP4 登记载波」。f26 WP4 的「新建」措辞需改为「三态扩展 + 复用/审计」，否则违反 I7（第二套拨动）。
> `WP7` 的「核配置」门控层与 f26 I8「设计不触核」存在口径张力；若确需改核配置，属 §十一 重开条件（当前不可判定）。

### 2.3 f28（8 WP / 波次 B1–B4；B2 宽 4）

| WP | 波次 / [P] | 依赖 | 写面 | 闭合判据 |
|---|---|---|---|---|
| WP0 能力盘点与融汇设计 [V]V2 判定 | B1 / B1-1 | — | 只读核 session 路由/U0/madoka/cherry；写 f28 目录 + `test_reports/f28/wp0_design/` | f28-C1 |
| WP1 机制层：语义与幂等 | B2 / B2-4 | WP0；**模块3 令牌（f26 后）** | `modules/模块3_控制面闸门/`（新能力语义/幂等模块 + 测试） | f28-C2 |
| WP2 桥层：核能力路由适配 | B2 / B2-4 | WP0 | `modules/模块0_核适配层/u0_kernel_adapter.py` + `u0_http_bridge.py` + 测试 | f28-C3 |
| WP3 渲染层：chatbox 菜单 | B2 / B2-4 | WP0 | cherry `pages/home/Messages/MessageMenubar.tsx` + `useMessageOperations.ts` + i18n `messageMenubar.*` | f28-C4 |
| WP4 渲染层：会话栏 | B2 / B2-4 | WP0；f29 命名链占位避让 | cherry `pages/home/Tabs/components/Topics.tsx` + `hooks/useTopic.ts` + i18n `topics.*` | f28-C5 |
| WP5 跨层幂等贯通 | B3 / B3-1~2 | {WP1..WP4} | f28 目录 + `test_reports/f28/wp5_idempotency/` | f28-C6 |
| WP6 触核定向改动（**条件**） | B3 / B3-1~2 | WP0 判定 + WP1/WP2；[V] V2 | `opencode/`（授权范围）+ `.trae/documents/` + `test_reports/f28/wp6_kernel/` | f28-C7（不触核则记「不适用」） |
| WP7 收口 + 双通道 + 回退 | B4 / — | WP5、(WP6) | `test_reports/f28/wp7_*/` + f28 目录 | f28-C8 |

> 关键：f28 的**核改动是条件性的**（核已有 revert/compact/fork 路由；U0 桥现无对应端点）。WP0 若判「经 U0 桥消费既有路由即可」→ V2 记「不适用」；则 f28 主要写 `模块0` 桥 + cherry + `模块3` 新模块，可大幅并行。

### 2.4 f29（11 WP / 波次 W0–W5；MIS-1 宽 3）

| WP | 波次 / [P] | 依赖 | 写面 | 闭合判据 |
|---|---|---|---|---|
| WP0 触核授权核查 [V]V2 | W0 / — | — | 只读核 `opencode/**` + U0；写 f29 目录 + `test_reports/f29/wp0_authtouch/` | FC0 |
| WP1 探测 + init 引导 | W1 / B1-3 | WP0 + **f25 `.eureka/` 结构约定（严格）** | cherry `components/Eureka/EurekaProbeButton.tsx`（新）+ `hooks/agents/useEurekaProbe.ts`（新）+ `.eureka/{六对标物}/.gitkeep` + U0 探测路由（若需） | FC1 |
| WP3 转换 skill 升级 | W1 / B1-3 | **f23 严格** | `.eureka/skills/eureka-migration/**` | FC3 |
| WP6 热加载（核侧，触核） | W1 / B1-3 | WP0 授权 | 核 `opencode/packages/**/config/**`（reload/watch）+ U0 `reload` | FC6 |
| WP2 迁移转化编排 | W2 / B2-3 | WP1,WP3 | cherry `components/Eureka/EurekaMigrationDialog.tsx`（新）+ `.eureka/config/migration.json` | FC2 |
| WP7 全局锚点自动热加载 | W2 / B2-3 | WP6 | 提示词段栈（TBD）+ `.eureka/config/load-list.json` | FC7 |
| WP8 命名打通（触核 title） | W2 / B2-3 | WP0 授权 | cherry `hooks/useTopic.ts` + `services/sessionNaming.ts`（新）+ U0 `title` + 核 title 区段 | FC8 |
| WP4 屏蔽 / 双投影（触核 mask） | W3 / B3-2 | WP0,WP2 | 核 config mask 区段 + U0 config + `.eureka/config/mask.json` | FC4 |
| WP9 命名纪律提示词 | W3 / B3-2 | WP8 | 提示词（TBD）+ `.eureka/config/naming-prompt.md` | FC9 |
| WP5 设置开关（场景穷举）[V]V2b | W4 / B4-1 | WP2,WP4 | cherry `pages/settings/EurekaConfigSettings.tsx`（新）+ `.eureka/config/settings.json` | FC5 |
| WP10 集成收口 + 双通道 | W5 / B5-1 | WP1–WP9 | `test_reports/f29/**` + f29 目录 | FC10 |

> 关键：**f29 的 `f25→WP1` 是严格外部依赖，但 f25 侧未显式命名「`.eureka/` 目录结构约定」**（f29 `topology §十三` 观察-4 要求启动前命名一次并落锚）。该接口当前**未冻结**。
> f29 三处触核（WP4/WP6/WP8）共享同一条核配置加载路径；**同刻仅一处改核**，且与 f28/f34/f36 的核改动必须错峰。

### 2.5 f24（29 WP / B0–B5；条件闭合）

| 路 / WP | 批次 / [P] | 依赖 | 写面 | 状态 |
|---|---|---|---|---|
| M-00 | B0 [P] | — | f24 目录（schema/口径/覆盖边界） | 已完成 |
| M-01 → M-02 → M-03 | B1 / **串行（同文件）** | M-00 | `.trae/specs/f24-*/ledger/semantic_map.md` | 已完成 |
| M-04 | B2 | M-01~03 | `test_reports/f24/m04/m04_audit.py` + map | 已完成（表侧） |
| M-05 | B3 [V]V-f24-3 | M-04 | `semantic_map.md §七/§九` | 已完成并冻结 |
| A-00 | B1 [P] | — | `test_reports/f24/channelA/` | 已完成 |
| A-01..A-06 | B1 [P] | A-00 | `test_reports/f24/channelA/`（六层） | 已完成（携已归因红） |
| A-07 | B4 [P] | M-05 + A-01..06 | `coverage_audit.md` | 已完成（66/66） |
| A-08 | B4 | A-07 + 全层 | `runbook.md` / `rerun.md` | 已完成（分片） |
| B-00 | B1 / **串行前置** | R-02 | `test_reports/f24/channelB/`（路径清单） | 已完成 |
| B-01..B-05 | B1 [P] | B-00 | `channelB/`（五组案卷） | 已完成（条件） |
| B-06 | B4 [P] | M-05 + B-01..05 | `selfcheck_audit.md` | 已完成（条件） |
| B-07 | B4 | B-06 | `rerun.md` | 已完成（B-07a）；**B-07b 独立** |
| R-00 | B0 [P] | — | `baseline/` | 已完成并冻结 |
| R-01 | B1 | A-00/B-00 | `runbook.md` | 已完成 |
| R-02 | B0 [P] | — | `reuse_index.md` | 已完成 |
| R-03 | B1 [P] | — | `coordination_boundary.md` | 已完成 |
| R-04 | B5 [V]V-f24-1 | — | `agents_change_request.md`（**只出请求**；已由主线程写 AGENTS v39） | 已完成 |
| R-05 | B5 | 全体 | `ledger/final_check.md` | 条件通过 |
| P5 例外写面 | 已授权 | — | `modules/模块0/模块2/模块3` 相关代码/测试 + Homura prompt 双落点 | P4 已落；**P5 R3/R5/R9 残余** |

> **残余定义（三值）**：`B-07b` = 108 条行为覆盖扩张（独立批，不阻塞 R-05）；`G2 UI` = PinnedTodoPanel UI 环待核（候选根因 `TodoWrite/todowrite` 大小写）；`P5 R3/R5/R9` = Homura 锚点闸门残余（R3 字段双语义 / R5 / R9；详见 f24 note v15/v12）。
> f24 总体 = **条件闭合**，不得宣称「全局零劣化完全闭合」或「分发基线最终冻结」。

### 2.6 f24-β（预留；无 WP）

| 组 | 内容 | 写面 | 状态 |
|---|---|---|---|
| 单组（激活时填充） | 通道 A/B 全量复跑 + R-00b 刷新 + 零劣化对账 + 再冻结 | `test_reports/f24/beta/**`（唯一） | 未启动 |

> 边界：不写 f24 主四锚、S5 spec、W1 文档、AGENTS、产品代码；不改映射表/套件结构。

### 2.7 f35（5 批；B0 设计闭）

| 批 | 内容 | 依赖/门 | 写面 | 状态 |
|---|---|---|---|---|
| B0 | 关键行为普查 + 音效清单草案（21 事件；MVP 9） | — | `test_reports/f35/b0/**` + `ledger/sound_inventory.md` | **设计面闭**（验证面未闭） |
| B1 | 清单人类确认 [V] + 技术选型/素材定稿 | D1–D5 裁决 | 本目录 | 未开始 |
| B2 | 触发链 + 设置项 + 素材 + 观测面 | B1 | **TBD**（大概率 cherry 定向改造区/模块8） | 未开始 |
| B3 | 双通道 + 人类听感 [V] | B2 | `test_reports/f35/` | 未开始 |
| B4 | 收口与登记 | B3 | f35 目录 | 未开始 |

> f35 四锚不齐（缺 `topology.md` / `checklist.md`）；B2 写面未定 → **当前不可判定**。

---

## 三、跨支线依赖图与核实

```text
f23（已闭合；E6 已交付）
  ├─严格→ f25 (H1/C1)        ├─严格→ f26 (P-04 段栈“契约”)
  ├─严格→ f28 (P-04 段栈)     ├─严格→ f29 (WP3/WP7/WP9 落点)
  └─严格→ f31（已闭合）
f25 ──严格（.eureka 结构约定）──→ f29 (WP1)
f26 ──串行令牌（modules/模块3, WP2 先）──→ f28 (WP1)
f28 ──接口（compact 能力）──→ f26 (WP3)
f26 ──public s0601 先行（U7/governance_mode_preset）──→ f28（如 WP0 判定需契约）
f28 ──错峰（opencode/ + U0 桥）──→ f29 (WP4/6/8)
f24 ──测试基线（语义表/R-00b/runbook）──→ 全体（条件可用；C2 未全绿）
f30 ──已落 MadokaSwitch/EurekaToggle/useMadokaMode──→ f26 (WP4/WP6 载波)
f36 ──lease/端口单源 + modules/模块0──→ f28/f29
f34 ──核 task/hangWindow + 桥检测器──→ f28/f29（核窗口）
f37 ──只读 .trae/specs 快照（H-14）+ cherry AgentNavbar/AgentContent 写面──→ f25/f26/f29
f27 ──AgentNavbar/AgentChat（R9 P0）──→ f26/f29/f37
```

### 3.1 指定依赖边核实

| 边 | 核实结论 | 证据 |
|---|---|---|
| **f25 → f29** | **严格依赖成立，但接口未冻结**：f29 WP1 依 f25 的 `.eureka/` 结构约定；f25 交付物是 `_template/`（P3）+ skill 目录，未显式定义六对标物目录约定。f29 自身要求 WP1 启动前「命名一次并落锚」。当前判 **接口未冻结 / 不可开工 WP1**。 | f29 `topology §三 WP1`、`§十三`；f25 `topology §三 P3` |
| **f26 → f28（madoka 写面串行令牌）** | **成立但只卡 f28 WP1**：f26 WP2 持 `modules/模块3` 令牌；f28 WP1 是唯一写 `模块3` 的 WP。f28 WP0/WP2/WP3/WP4 **不依赖令牌**，可与 f26 B1/B2 并行。反向 f28→f26 的 compact 接口可用 stub，非硬阻塞。 | f28 `tasks §〇/§五`；f26 `topology §4.4/§六` |
| **f28 ↔ f29（共享核）** | **成立，但主要是 U0 桥与核窗口，不是同一函数**：f28 WP2 写 `u0_http_bridge.py`/`u0_kernel_adapter.py`；f29 WP6/WP4 也写 `u0_http_bridge.py` 的 reload/config 区段；f36 亦写同文件（lease 消费）。→ **同文件多支线，必须区段所有权或串行**。f28 WP4 与 f29 WP8 在 cherry `useTopic.ts` 相交（f29 主导命名，f28 只做呈现）。 | f28 `topology §4.3`；f29 `topology §三 WP4/WP6/WP8`；f36 `spec §四` |
| **f23 → f25/f26/f28/f31** | **外层门已过（f23 已闭合）**：f25 H1/C1 的 f23 交付已兑现（`.eureka/rules` 9 + `.eureka/skills` S0/S1 三件）；f31 已闭合。但 f26/f29 依赖的 **P-04 段栈装配契约是“契约/装配约定”，不是现成落点**（f23 E6 明示「集群行为段不再追补，由 E6 升级层 + f25 装配承接」）。→ f26 WP3/WP9、f29 WP7/WP9 的段栈落点仍需执行期判定（**当前不可判定**）。 | f23 `ledger/E6_s0s1_conversion.md` R8；f23 `note.md` U-06；f26 `topology §三 WP3/WP9`；f29 `topology §三 WP7/WP9` |
| **f24 → 全体测试基线** | **条件可用，未全绿**：f24 条件闭合；语义表 153 条冻结、R-00b 基线、runbook/复用索引在案；但 B-07b（108 条未执行）+ G2 UI + P5 R3/R5/R9 未清。S5 C2（全部支线落地后全局套装全绿）**未满足**。 | f24 `spec §三` T-2 口径；`checklist CP-f24-3/final`；S5 `spec §三 C2` |

### 3.2 额外发现（不在给定边内，但影响 W2/W3）

| 发现 | 结论 | 证据 |
|---|---|---|
| **f30 已落 f26 WP4/WP6 载波** | f26 WP4/WP6 应改为「复用 + 三态扩展 + gap audit」，不是新建；否则违反 I7。f26 WP4 的 `hooks/useToggleTransition.ts` 与 f30 `useMadokaMode.ts` 是同一职责，**不得双实现**。 | `cherry .../components/Eureka/EurekaToggle.tsx:1-12`；`MadokaSwitch.tsx:1-8`；`useMadokaMode.ts`；f26 `topology §三 WP4/WP6` |
| **f26 WP7「核配置」门控 vs I8「不触核」** | 存在口径张力：WP7 四门控层含「核配置」；若需改 `opencode/` 配置代码，即触发 f26 §十一 重开 + 授权。**当前不可判定**（需 WP0/WP7 刺探）。 | f26 `spec §〇.3`、`I8`、`topology §三 WP7` |
| **f37 W3 恢复治理族完整工具** | f37 已恢复 Homura/Geass/GN-004 全工具（config mtime 2026-10-30）；f24 P4 的 `write sandbox/public/** deny` 仍在 `a3_declaration.py`（mtime 2026-10-19）与 GN-004 config 中。**未观察到 P4 被破**，但 f24 P5 残余（Homura 闸门 R3/R5/R9）与 f37 H-03a/H-03b 语义重叠，必须对账，避免双重修复/互相覆盖。 | `GN-004_config.json` permissions；`a3_declaration.py:110-113`；f37 `spec C-HSG-4/C-HSG-19` |
| **f37 H-14 只读 `.trae/specs` 快照** | f37 H-14a（48/48）已盘点；H-14b–f 未启。W2 会改 f25/f26/f28/f29 四锚 → f37 快照会过时。**不阻塞 W2**，但 H-14c/d/e 应在 W2 锚点稳定后重跑，否则“真实实践”快照失真。 | f37 `topology §十三`；`current-note.md` 2026-11-01 块 |
| **f37 CH-HSG-2（anchor/v1→public）未启动** | f25/f26/f28/f29 **均不依赖** F37 anchor/v1：f25 写 `.eureka/**`；f26 写 `.eureka`+`modules/模块7/3`+U7 public；f28 写 `模块3/模块0`+cherry；f29 写 `.eureka`+核 config+cherry。唯一交集 = f37 H-14 读 `.trae/specs`（读，不阻塞）。 | f37 `tasks.md` CH-HSG-2 行；四支线写面表 |

---

## 四、契约与人类门（当前状态）

| 门 | 支线 / WP | 类型 | 当前状态 | 证据 / 备注 | 阻塞面 |
|---|---|---|---|---|---|
| **V4** 规划体系语义冻结 | f25（I1/FC10 前） | [V]（GN-004 + 人类） | **未裁**（CP5 未闭合） | f25 `spec §2.2`、`checklist CP5` | f25 I1/FC10；**不阻塞波次 A** |
| **V3** U7 契约冻结 | f26 WP0→WP1 | [V]（GN-004 + 人类） | **未裁**（CP1 未闭合） | f26 `spec §2.1`、`checklist CP1` | f26 WP1 及全部下游 |
| **f26 s0601 MINOR（指挥档）** | f26 WP0 | public 契约 | **未启动**（schema 仍两档；`active_mode` enum 仍两值） | `public/config_template/governance_mode_preset.schema.json:14-29`；变更档 K-1 | f26 WP1（三档编译）/WP5（三档 UI）/WP8（六组合） |
| **f26 s0601 MINOR（`self_compaction_gate` 补口）** | f26 WP0 | public `.pyi` | **未启动**（`.pyi` 无该函数） | `public/interface_stub/U7_mode_configurator.pyi:36-50`；f26-C1 | f26 WP1/WP3 |
| **f26 v6 复审 / 上游锚点同步** | f26 | 锚点一致性 | **未闭合**：T1 只到 v5；S5 C5/spec 仍写「贤者/疯狂」 | f26 `note §三`；f26 note U10；S5 `spec §三 C5` | f26 人类坐签① 与 S5 C5 口径 |
| **V2** 核定向改核（f28，条件） | f28 WP0→WP6 | [V] | **未裁**；WP0 尚未判定是否需触核 | f28 `spec §2.1` | 仅 f28 WP6；**不阻塞 WP0/2/3/4** |
| **f28 s0601（条件）** | f28 WP0 | public 契约 | **未判定**（WP0 产出「触核/契约判定」后才知） | f28 `spec §三 f28-C1/C7` | 若需新契约 → WP1/WP2 接口 |
| **V2** 核授权（f29） | f29 WP0→WP4/6/8 | [V] | **未裁** | f29 `spec §2.2`、`§八` | f29 全部触核 WP |
| **V2b** 迁移模型/场景穷举冻结 | f29 WP5 | [V] | **未裁** | f29 `spec §2.2`、`§八` | f29 WP5/FC5 |
| **f29 s0601** | f29 | public 契约 | **默认不需要**；跨层 eureka 独有 schema 为开放项 | f29 `spec §2.1 J4` | 非默认写面 |
| **`.eureka/**` 写入白名单** | f25 / f29（大量） | AGENTS §4.1 治理门 | **未闭合**（S5 P4 条文②「待增补」；现行 §4.1 白名单无 `.eureka/`） | S5 `tasks.md Task P4`；AGENTS `§4.1` | f25 P1–P3/T1/H1；f29 WP1/2/3/5/7/9/10 |
| **cherry 本体定向授权** | f25/f26/f28/f29 | AGENTS §4.2 治理门 | **未闭合**（S5 P4 条文③「待增补」；现行 §4.2 仅 S1 定向改造 + f30/f36/f37 个案授权） | S5 `tasks.md Task P4`；AGENTS `§4.2` | 全部 cherry 写面（H2/H3、WP4/5/6/7、WP3/4、WP1/2/5/8） |
| **f24 V-f24-1/2/3/4** | f24 | [V] | **已批准/冻结**（2026-10-21） | f24 `spec §2.2`；`checklist CP-f24-0/1/2/final` | 无（f24 已条件闭合） |
| **F24-β [V] + GN-004 T3** | f24-β | [V] | **未启动** | `f24-beta/spec §四` | f24-β 全部 |
| **f35 D1–D5 + B1/B3 [V]** | f35 | 人类裁决 | **未裁**（5 项选择题） | f35 `note §二.3` | f35 B1–B4 |
| **f36 W6/W7** | 背景 | 收口 | **未完成**；sidecar schema 1.0.0 已落 | f36 `spec` 头；`current-note` 状态头 | f36 对 W2/W3 的 lease/端口约束 |
| **f34 核授权 / P1** | 背景 | 核授权 | 授权已获；**P1 停泊**、final 未闭合 | f34 `spec §九`；`tasks` P1 停泊行 | 核 train 队列 |
| **f37 CH-HSG-2** | 背景 | public 契约 | **未启动**（四锚草稿） | f37 `tasks` CH-HSG-2 行 | 仅 f37 自身；**不阻塞四支线** |

> **门口径**：`V2` 是「按支线一次性授权」，f28/f29 **分次**；`V3` 是 f26 的 U7 契约冻结；`V4` 是 f25 的语义冻结。三者均不能由 subagent 自拉，须主线程 GN-004 + 人类。

---

## 五、关键问题直接回答

### Q1. f25 / f26 哪些部分现在就能开工且不依赖 F37 anchor/v1？哪些必须等契约冻结？

**先回答依赖关系本身**：**f25 与 f26 均不依赖 F37 anchor/v1**。f37 的 `anchor/v1` 是模块13 的「锚点声明块」schema，落点是 `modules/模块13` + 未来 `public/schema/**`（CH-HSG-2 未启动）；f25 写 `.eureka/**`，f26 写 `modules/模块7/3` + `public U7` + cherry。唯一交集是 f37 H-14 **只读** `.trae/specs/**` 作快照。

**f25 现在就能开工（不必等任何 public 契约）**：
- **波次 A 六点**：P1、P2、P3、T1、C1、H1。
  - P1/P2/P3/T1：纯 `.eureka` 文本/模板/skill，无装置。
  - C1：f23 E6 的 `S0-*/S1-*` 已交付（`.eureka/skills/S0-requirement-closure-structuring` / `S1-generating-multiple-schemes` / `S1-merging-schemes` 实体存在）。
  - H1：f23 rules 落点已兑现（`.eureka/rules` 9 文件），但 **H1 具体写入文件仍 TBD**（f25 只写「eureka rules 段」）。
- **可随后开工（不待 V4）**：T2/T3（T1 就位后）、H2（P1/P3/H1 后）、H3（H2 后）。
- **必须等 V4 的**：I1（FC10 的 V4 冻结记录）、I2 之前的人类节点；V4 是「f25 定稿前/交付前」门，不是波次 A 门。
- **注意**：f25 当前真正的门不是契约，而是 **`.eureka/**` 写白名单（S5 P4 条文②未增补）** 与 **cherry 本体授权（P4 条文③未增补）**；这两项未闭合时，落码可能被 s0401/AGENTS 拦。

**f26 现在就能开工（不等契约）**：
- **WP0**（只读 U7 `.pyi` + schema，产出字段对位表 + 指挥档/self_compaction_gate 缺口 + 轴差异）——纯只读。
- **WP4 的现状审计/三态设计**：读 f30 已落 `EurekaToggle/MadokaSwitch/useMadokaMode`，判定三态扩展点；**不要直接新建第二套**。
- **WP6 的 gap audit**：f30 已实现启闭拨动 + bringup + 上下文保持；f26 WP6 应先做差距核对（对照 f26-C5），不是重写。
- **WP9 的提示词草案**：可离线起草（闭包仍依赖 WP1 的三档语义表）。

**f26 必须等契约冻结（V3 + s0601 MINOR）**：
- WP1（三档编译核心）→ WP2/WP3/WP9 → WP5/WP8 等全部下游。
- s0601 需改两处：`governance_mode_preset.schema.json` 的 `modes` + `defaults.active_mode`（指挥档）；`U7_mode_configurator.pyi` 增 `self_compaction_gate`。
- 另需补 **v6 复审 + S5 上游 C5 口径同步**（否则人类坐签①与 S5 总门自相矛盾）。

### Q2. f26「2026-11-01 指挥模式」变更新增/改动了哪些 WP？是否改变 W2 关键路径？

**变更实体**（按实际落盘 `20261101_模块7_指挥模式档位增补.md`）：
- **新增 WP9**（指挥模式行为纪律：委派逐项攻坚 / 关键节点拓扑复核 / 中层语义层与波次调优 / 设计分叉请示 / 关键节点总体汇报 / 决策点集中化）。
- **WP0**：核查范围扩为「指挥档 s0601 + `self_compaction_gate` 缺口 + 轴差异」。
- **WP1**：三档语义表 + 指挥档编译产物 `{default_reply:allow, ec7_enabled:true, auto_continue:true, review_court_active:true}`。
- **WP4**：两态 → **三态**（贤者/指挥/疯狂）但要求同一组件/同一过渡控制器。
- **WP5**：两档 UI → **三档** UI。
- **WP8**：四组合 → **六组合**（三档 × 启闭），且双通道覆盖指挥档。
- **判据/结构**：新增 f26-C9；WP 数 **9→10**；波次 **2+2+5+1**；独立集 **2+2+5+1**；`WP1→WP9` 严格依赖；`WP3↔WP9` 段栈区段隔离。
- **契约**：`modes` + `defaults.active_mode` 走 **s0601 MINOR** + [V] V3；`self_compaction_gate` 走 `.pyi` 补口。

**是否改变 W2 关键路径**：
- **串行深度不变**（仍是 B1→B2→B3→B4；WP9 是 B3 的并行叶，不是新波次）。
- **但入口门变重**：W2 关键路径的实际最长杆从「WP1 实现」前移到 **「WP0 契约冻结（s0601 + V3）」**；且 WP1 的三档编译面变大。
- **B3 并行宽度 4→5**：指挥档行为纪律与 UI/注入/门控可并行（开发面），但活测仍单实例串行。
- **新增跨层一致性债**：S5 `spec §三 C5` / `topology` 仍写「贤者/疯狂」；f26 v6 未复审。这会阻塞人类坐签①与 S5 总门 C5 的一致性判定。

### Q3. f28 / f29 的核改动能否与 f36（核独立）/ f34（卡死仲裁）/ f37（模块13）并行？冲突点是什么？

| 对 | 代码层可否并行 | 必须串行的窗口 | 冲突点（精确） |
|---|---|---|---|
| **f28 vs f36** | **部分可**：f28 WP2 写 `u0_kernel_adapter.py`/`u0_http_bridge.py`；f36 写 `kernel_guardian.py`/`bridge_guardian.py`/`u0_kernel_standalone.py`/`start_dev.py`，但 **f36 也改 `u0_http_bridge.py`/`u0_kernel_adapter.py` 的 lease 消费** → **同文件**。 | **核重启/端口窗口**：f36 D15 改「lease 唯一权威 + canonical 4096 + 4096→4115 回退」，f28 的核调用若硬编码 4096 会与 lease 漂移冲突。 | `modules/模块0/u0_http_bridge.py`、`u0_kernel_adapter.py`、`start_dev.py`、`public/schema/kernel/kernel_sidecar.schema.json`、kernel 端口 4096/lease。 |
| **f28 vs f34** | **大体可**：f34 主要写核 `task`/`hangWindow` + `f34_hang_guard*.py` + `f34_eureka_guard.py` + cherry main action；f28 WP2 写 U0 能力端点。 | **核构建/重启窗口**：f34 P1 已停泊（`test_reports/f34/p1_parked/f34_p1.patch`），核 patch 未入；f28 不应在 f34 patch 未落时改同一 kernel `task` 语义。 | 核 `task` schema + `hangWindow`；SSE/DB 活动信号；桥检测器与 f28 能力端点的 SSE 复用。 |
| **f29 vs f36** | **低**：两者都写 kernel config/lifecycle + U0 + `start_dev` + cherry main（`OpenCodeKernelManager.ts`/`portSpectrum.ts`）；**基本必须串**。 | **核构建/重启 + 端口 lease 窗口**：f29 WP4/6/8 改核 config mask/reload/title；f36 W6/W7 改核看护/端口。 | `opencode/packages/**/config/**`、`opencode/**/title/**`、`modules/模块0`、`start_dev.py`、cherry main 端口解析。 |
| **f29 vs f34** | **低**：f29 热加载/配置 vs f34 卡死检测；文件不同，但同核进程。 | **核构建/重启窗口**：f29 改配置加载时若 f34 检测器在跑，可能产生假挂起/假活动；需错峰。 | 核 config reload/watch；SSE 活动信号；桥 API 池。 |
| **f28 vs f37** | **可**：f37 不写核；写 `modules/模块13` + cherry `HsgEntry/AgentNavbar/AgentContent/build configs`；f28 写 `MessageMenubar/Topics`。 | **cherry 单实例/文件**：`AgentNavbar` 不在 f28 写面；仅共享 cherry dev 实例。 | cherry dev offset / CDP 9333+N；`electron.vite/tsconfig/vitest` 若 f28 新增 alias 需 f37 协调（当前 f28 不需要）。 |
| **f29 vs f37** | **可（核面）**：f37 不写核；**冲突在 cherry `AgentNavbar`**（f29 WP1 探测挂点；f37 H-13b 挂点/移除旧入口）。 | **`AgentNavbar.tsx` 单 owner**；cherry dev 实例分时。 | `pages/agents/AgentNavbar.tsx`；`EurekaQuickStartButton`（f29 探测触发 vs f26 启闭拨动）。 |

**结论**：
- **f28 的「核改动」是条件性的**；若 WP0 判「经 U0 桥消费既有核路由」→ f28 无核改动，可与 f36/f34/f37 **代码并行**；但仍与 f36/f29 共享 **U0 桥同文件**，需区段所有权。
- **f29 的核改动是确定的**（配置加载/mask/reload/title）→ **不能与 f36/f34 并行在同一核窗口**；必须进 **kernel 单车道**（见 §六 B5）。
- **f37 与两者的核面可并行**；真正冲突是 **cherry `AgentNavbar` / `AgentContent` / 构建配置**，以及 **f37 H-14 对 `.trae/specs` 的只读快照**（W2 改锚点后需重跑）。

### Q4. f24 残余与 f24-β 门槛关系；f24-β 最早可启动条件？

**残余关系**：
- f24 = **条件闭合**，不是完全闭合。残余三项（B-07b / G2 UI / P5 R3/R5/R9）**不得被 F24-β 的“再冻结”掩盖**（f24-β spec §六 明示）。
- **B-07b** = 108 条行为覆盖扩张，**独立批次**，不阻塞 R-05；但它决定「全局通道 B 是否真正 136/136」。
- **G2 UI** = PinnedTodoPanel UI 环待核；属观察项，不判产品红，但影响「UI 行为链」完整性。
- **P5 R3/R5/R9** = Homura 锚点闸门残余；与 f37 W3（Homura 规则/权限）**语义重叠**，需对账，避免双重修复。

**F24-β 最早启动条件（全部满足才可激活）**：
1. **S5 全部支线闭合**（至少 f23–f31 九支；`f35` 是否计入「全部支线」**当前不可判定**，需人类定义分发范围；f36/f34 为 W1-β、f37 为独立主线，是否纳入也需人类裁决）。
2. **分发前窗口**确认（主线程）。
3. **f24 当前冻结基线在案**（`semantic_map §七/§九` + R-00/R-00b）——已具备。
4. **残余逐项处置**：B-07b 关闭或显式接受；G2 UI 核清；P5 R3/R5/R9 修复或显式挂账。未处置项不得被“再冻结”放行。
5. **人类 [V] + GN-004 T3** 排期确认。
6. 全量通道 A/B 分片复跑（≤300s/≤5min）+ R-00b 刷新 + 零劣化对账。

**当前判断**：F24-β **最早只能在 S5 收尾后**（W2/W3 + 残余处置完成），**现在不可启动**。

### Q5.（补充）W2 能否现在启动？W1 门怎么算？

- **锚点分叉**：S5 `checklist CP1 W1 收口 = 未闭合`；`current-note` 记 **W1 主线条件闭合**（f24/f30/f31/f33），f27 未闭合且移入 W1-β。
- **两种口径**：
  - 严格按 S5 checklist：W1 未闭合 → W2 不应启动。
  - 按 current-note「主线条件闭合」：W2 可启动，但 f27/f34/f36/f37 的 cherry/kernel 窗口需并行协调。
- **建议**：把 W1 显式拆为 **W1-main（已条件闭合）** 与 **W1-β（f27+f34+f36，未闭合）**，由人类裁定「W2 可与 W1-β 并行」；否则 W2 会被 f27 的 AgentNavbar/AgentChat 与 f36/f34 的核窗口卡住。**当前判：W2 启动门口径未闭合，需人类裁决**。

---

## 六、结论：W2/W3 最大化并行建议批次（只建议，不宣称闭合）

> 约束前提：资源门（§4.15/§4.16）、单实例重栈、单次 ≤5min、无可见窗；cherry `AgentNavbar.tsx` **单 owner**；`modules/模块3` 先按**文件级隔离**复核（f26 WP2 改既有 `u3_control_plane_gate.py`/`madoka_orchestrator.py`；f28 WP1 新增模块 → 可并行，若确认不撞文件），否则回退串行令牌。

| 批 | 成员（建议） | 建议宽度 | 前置门 | 共享窗口 / 装置 | 说明 |
|---|---|---|---|---|---|
| **P0 门包（离线）** | f26 WP0；f28 WP0；f29 WP0；f25 V4 包 | 4 | 无（只读/文档） | 无 | 一次性产出 V3/V2/V2b/V4 的呈裁包；**不落产品代码** |
| **P1 离线波次 A** | f25 P1/P2/P3/T1/C1/H1（6，可 3+3）；f26 WP4 审计+三态设计；f26 WP6 gap audit；f28 WP2/WP3/WP4（WP0 后）；**可选前拉：f29 WP3**（只依赖 f23，写 `.eureka/skills/eureka-migration`，与 f25 目录不相交） | 6（离线；f29 WP3 为第 7 席可选） | f25 仅 `.eureka` 写授权；f28 WP0 完成；f29 WP3 仅需 f23（已闭） | 无 dev/核 | **最大并行点**；f25 六点 MIS-1=6；f28 三点写面互斥；f29 WP3 前拉可减少 W3 长度 |
| **P2 cherry live 1** | f25 H2 → H3（串行） | 1 live + 2 离线 | P1 的 P1/P3/H1 | 1 个 offset dev（`EUREKA_SPECTRUM_OFFSET`） | `TabContainer.tsx` 单文件；H2→H3 不可并行 |
| **P3 契约冻结 → W2 核心** | f26 WP1；f26 WP6 收口；f26 WP2；f28 WP1（文件级并行/或令牌后）；f28 WP2；f25 T2/T3 | 5 | **V3 + s0601 MINOR**；f26 v6 复审/上游同步 | `modules/模块3`（f26 WP2 / f28 WP1）；U0 桥区段 | 关键路径：WP1→WP2→f28 WP1；若文件级隔离成立，可省一段 |
| **P4 UI/三态/门控** | f26 WP4（三态扩展）；WP5；WP7；WP9；f28 WP3/WP4；f29 WP1（f25 结构约定命名后） | 4-5 | P3；f25 结构约定冻结；`.eureka` 写授权 | cherry 1-2 dev；`AgentNavbar` 单 owner | WP5 三档 UI + WP7 构成门控；WP9 与 WP3 区段隔离；f29 WP3 已在 P1 前拉时此处只留 WP1/WP2 |
| **P5 核单车道** | **串行**：f29 WP6 → WP8 → WP4；f36 W6/W7；f34 final；f28 WP6（仅条件）；f31 F4（若仍待） | 1 核 + 2 离线 | **V2（f29）/ V2 授权（f28 条件）**；协同通告；lease | **单核/单桥窗口**；共享 4096/8770 不并行 | 唯一严格串行段；每步核重启后回归；≤5min/轮 |
| **P6 运行时/收口** | f29 WP5（V2b）、WP7、WP9、WP10；f26 WP8（六组合）；f28 WP5/WP7；f25 I1（V4）/I2 | 3 | P5；V2b；V4 | cherry 1 dev + 核 | 双通道串行活测；六组合一次矩阵 |
| **P7 全局收口** | f24 局部复跑 + C2 证据；f30 视觉收敛复验；F24-β（仅当 S5 全闭） | 2-3 | S5 全支线闭合；残余处置；人类 [V] + GN-004 T3 | 共享核/桥；F24-β 专用窗口 | **不得在 F24-β 前宣称分发基线冻结** |

### 6.1 关键路径

- **W2 关键路径**：`V3 + s0601` → `f26 WP1（模块7）` → `f26 WP2（模块3）` → `f28 WP1（模块3）` → `f28 WP5` → `f28 WP7`；并行支路 `f26 WP3/WP9/WP5/WP7`、`f28 WP2/WP3/WP4`、`f25 全部`。
  - 若 `模块3` 降为**文件级隔离**（f26 改既有两文件 / f28 新增文件），`f26 WP2` 与 `f28 WP1` 可并行 → 关键路径缩短为 `WP1 → 模块3 → WP5/WP8`。
- **W3 关键路径**：`V2` → `f29 WP6（reload）` → `WP8（title）` → `WP4（mask）` → `WP5（V2b）` → `WP10`；前置 `f25 结构约定 → WP1 → WP2 → WP4`。
- **S5 总关键路径**：`f26 契约门` + `模块3` + `f29 核/V2b` + `f30 视觉收敛` + `F24-β`。

### 6.2 最大并行点

1. **P1 离线波次 A**：f25 六点 + f26 WP4/WP6 审计 + f28 WP2/3/4 → 结构上 10+ 可并行；实际建议 **5–6 席**（上下文/注意力），无 dev/核。
2. **P3/P4 交界**：f26 B3 宽 5 + f28 三 WP → 开发面 **7–8 潜在并行**；受 `AgentNavbar` 单 owner + cherry 单实例 + `模块3` 文件隔离约束，实际 **4–5 席**。
3. **最大瓶颈**不是支线数，而是：**f26 public 契约/V3**、**`modules/模块3` 写面**、**U0 桥同文件（f28/f29/f36）**、**核单车道（f29/f34/f36）**、**cherry `AgentNavbar`**、**人类门（V2/V2b/V3/V4）**。

---

## 七、未闭合 / 当前不可判定清单（显式）

| # | 项 | 三值 | 说明 |
|---|---|---|---|
| U-1 | W2 启动门（W1 主线 vs W1 全支） | **当前不可判定** | S5 CP1 未闭合；current-note W1 主线条件闭合；需人类裁 |
| U-2 | f26 v6 是否需 GN-004 复审 | **当前不可判定** | T1 只到 v5；v6 未复审 |
| U-3 | f26 上游 S5 C5/拓扑三档同步 | **未闭合** | S5 仍写「贤者/疯狂」 |
| U-4 | f26 WP4/WP6 与 f30 载波的差距 | **当前不可判定** | f30 已落两态开关；f26 三态/gap 未审计 |
| U-5 | f26 WP7「核配置」门控是否触核 | **当前不可判定** | 与 I8「不触核」张力 |
| U-6 | f28 是否需触核 / 需 s0601 | **当前不可判定** | WP0 未判定；核已有路由，U0 桥无端点 |
| U-7 | f29 核改动具体区段 | **当前不可判定** | WP0 未核查 |
| U-8 | f25 H1 的 eureka rules 具体文件 | **当前不可判定** | 规划只写「段」 |
| U-9 | f25→f29「`.eureka/` 结构约定」 | **未闭合** | f29 观察-4 要求先命名；f25 未显式定义 |
| U-10 | `.eureka/**` 写白名单 | **未闭合** | S5 P4 条文②待增补 |
| U-11 | cherry 本体定向授权（f25/f26/f28/f29） | **未闭合** | S5 P4 条文③待增补 |
| U-12 | f23 P-04 段栈装配落点 | **当前不可判定** | f23 只交付「契约/装配约定」；E6 明示不再追补 |
| U-13 | f24 P5 残余与 f37 W3 的语义重叠 | **当前不可判定** | 需对账；P4 deny 仍在，未见破坏 |
| U-14 | f35 B2 写面 | **当前不可判定** | 未定 cherry/模块8 |
| U-15 | F24-β 的「S5 全部支线」边界（是否含 f35/f36/f34/f37） | **当前不可判定** | 需人类定义 |

---

## 八、证据索引（本次只读）

- S5：`.trae/specs/s5-finalization/{spec,topology,tasks,checklist}.md`
- f25：`{spec,topology,tasks,checklist,note}.md`
- f26：`{spec,topology,tasks,checklist,note}.md`；`.trae/documents/20261101_模块7_指挥模式档位增补.md`
- f28：`{spec,topology,tasks,checklist,note}.md`
- f29：`{spec,topology,tasks,checklist,note}.md`
- f24：`spec.md`、`tasks.md`、`checklist.md`、`note.md`、`ledger/{semantic_map,final_check}.md`
- f24-β：`{spec,tasks,checklist,note,topology}.md`
- f35：`{spec,tasks,note}.md`
- 背景：f27/f34/f36/f37 四锚（读其状态/写面节）；`current-note.md` 状态头/支线路由/七字段
- 契约实体：`public/config_template/governance_mode_preset.schema.json`；`public/interface_stub/U7_mode_configurator.pyi`
- 代码实体（只读核对）：`cherry .../components/Eureka/{EurekaToggle.tsx,MadokaSwitch.tsx,madokaCore.ts}`、`hooks/useMadokaMode.ts`、`pages/home/Inputbar/tools/permissionModeTool.tsx`、`pages/agents/{AgentNavbar.tsx,AgentChat.tsx,components/HsgEntry.tsx}`、`pages/home/Messages/MessageMenubar.tsx`、`pages/home/Tabs/components/Topics.tsx`、`hooks/useTopic.ts`、`components/Tab/TabContainer.tsx`
- 模块实体：`modules/模块7_档位配置器/`（仅 `.gitkeep`）、`modules/模块3_控制面闸门/{a3_declaration.py,madoka_*}`、`modules/模块0_核适配层/{u0_http_bridge.py,u0_kernel_adapter.py}`、`modules/模块5_独立评测调度/agent_config/GN-004/GN-004_config.json`
- `.eureka/` 现状：`rules/`(9)、`skills/`(16)、`agents/`(3)、`.anchors/`；**缺 `specs/`、`config/`、`documents/`**
