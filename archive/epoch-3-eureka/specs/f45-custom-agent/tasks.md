# f45-custom-agent · 执行面（tasks.md）

> **锚位**：四锚点之「执行面」（定形 = `spec.md` / 结构 = `topology.md` / 执行 = 本文件 / 证据 = `checklist.md`）。
> **定位**：承载**批次 / [P] 组 / 三值状态 / 逐次委派台账 / 双通道测试计划 / 依赖 / 追加批**。
> **生命周期**：**滚动**；新工作走**追加批**（append-only）。

## 〇、状态标记约定

- 三值：`已闭合` / `未闭合` / `当前不可判定`；批次级另用 `未开始` / `进行中` / `阻塞` / `已完成`。
- 禁止把「未开始」写成「已完成」，把「不可判定」写成「未闭合」。

## 一、任务总览（波次 / 批次）

| 波次 | [P]组 | 成员 | 装置 / 约束 |
|---|---|---|---|
| **B0 闸门** | 串行 | 人类 [V] V1–V8 + 四锚落盘 + GN-004 + Homura 固定 | 无装置 |
| **B1 基座** | **5 路 [P]** | P1 registry / P5 runner pool / P10 settings 新文件 / P13 TUI / P14 测试基座 | 单测为主；P10/P13 装置后续 |
| **B2 核集成** | **3 路 [P]** | P2 core HTTP / P6 execution(+router) / P7 prompt | errors 归 P1；P6 与 P8 先后 |
| **B3 工具/桥** | 串行 | P8/P9 tools/task → P3 bridge → P4 provider catalog | execution/tools 先 |
| **B4 GUI 收口** | 串行（共享 preload/i18n） | P10 收尾(SettingsPage/i18n) / P11 composer / P12 主进程 IPC | cherry dev token |
| **B5 TUI 集成** | [P] 视实例 | P13 TUI 集成 + P14 通道 A 全绿 | TUI PTY token |
| **B6 MDLT/活测** | 装置令牌串并行 | 7 recipe 执行 → 人类活测 | dev offset + CDP + PTY |

**分配核对**：B1(5) + B2(3) + B3(4) + B4(3) + B5(1) = 16 执行点次；对应 P1–P14（P15 贯穿 B0/B9），与 topology §一一致（P 去重 15 点）。

## 二、工作包任务清单（逐点勾选）

### B0 闸门

- [ ] **V1–V8 裁决**：人类 [V]（推荐值见 spec §2.1）；V2/V3/V5/V6 待裁。
- [ ] **AGENTS §4.1.1 白名单 append**（V1 授权落地）：owner = 主线程；经 s0401 留痕；仅 append `.eureka/agents/*.md` 受控写条目，治理三族子目录保持只读。
- [ ] **四锚落盘 + 自检视图**：SP-01..SP-09 自查。
- [ ] **GN-004 独立观察**：提交并迭代至无 HARD。
- [ ] **Homura 固定**：`.eureka/specs/f45-custom-agent/` → `.eureka/.anchors/specs/f45-custom-agent/`。

### B1 基座

- [ ] **P1** registry：`session/agent_registry.py` + `config.py` + `errors.py`；判据 FC1；回退：删除新增模块。
- [ ] **P5** runner pool：`provider_runner_pool.py` + `model_runner.chat(options)`；判据 FC4；回退：回退单 provider。
- [ ] **P10** settings 新文件：组件骨架（未改 `SettingsPage.tsx`）；判据 FC8 部分；回退：删除新文件。**（B1 骨架无外部依赖；B4 集成依赖 P2/P3）**
- [ ] **P13** TUI 基座：命令表/intent/client 骨架；判据 FC10 部分；回退：回退模块16 src。**（B1 骨架无外部依赖；B5 集成依赖 P3/P6）**
- [ ] **P14** 测试基座：`gh_lib` 参数化 + recipe/manifest 骨架；判据 FC11/FC12 前置；回退：删除新证据脚本。

### B2 核集成

- [ ] **P2** core HTTP：`/api/agent*`、`/api/session/:id/agent`；判据 FC2；依赖 P1。
- [ ] **P6** execution：create/prompt/bind、模型/variant/锁、durable 重放、router；判据 FC5；依赖 P1/P5。
- [ ] **P7** prompt：末尾追加/去重/缓存；判据 FC6；依赖 P1（+P6 SessionState 接口契约；接口先行）。

### B3 工具/桥

- [ ] **P8** tools：动态 task 清单、工具子集、dispatch 防御；判据 FC7；依赖 P1/P6。
- [ ] **P9** task child：child 自身 model/prompt/tools；判据 FC7；依赖 P8（同文件区段串行）。
- [ ] **P3** bridge：`/api/agent*` 代理、prompt model/variant、spawn fix；判据 FC3；依赖 P2。
- [ ] **P4** provider catalog：桥原子写 provider 契约；判据 FC14；依赖 V2 裁决。

### B4 GUI 收口

- [ ] **P10** 收尾：`SettingsPage.tsx` 路由/菜单/i18n；判据 FC8；依赖 P2/P3。
- [ ] **P11** inputbar：按钮/badge/弹层/退出；判据 FC9；依赖 P3/P6；**回合进行中按钮冻结（V3）**。
- [ ] **P12** 主进程/IPC：`EurekaAgentRegistryService.ts`、preload、ipc；判据 FC15（FC8/FC9 为其 GUI 消费方）；串行。

### B5 TUI 集成

- [ ] **P13** 收尾：命令族/badge/发送 body/竞态；判据 FC10；依赖 P3/P6；**回合进行中命令冻结（V3）**。

### B6 MDLT/活测

- [ ] **P14** 通道 A 全绿 + 7 recipe：FC11/FC12；依赖全实现点。
- [ ] **FC13** 人类活测：GUI 设置页逐项、GUI 按钮、TUI 命令、端到端。

> 勾选至多表示**动作完成**；闭合须证据（见 `checklist.md`）。

## 三、[P] 并行合法性依据（可复算）

| 组 | 依据 |
|---|---|
| B1-5路 | P1(session/*.py)、P5(model_runner+新文件)、P10(cherry 新文件)、P13(模块16)、P14(test_reports) 写面两两不相交；无内部严格依赖；装置可共存 → 逐对复算通过（P10/P13 为骨架级，无外部依赖；集成依赖在 B4/B5） |
| B2-3路 | P2(http_api)、P6(execution+router)、P7(prompt) 不同文件；errors 归 P1；P6 与 P8 先后（不在本组）→ 通过 |
| B4 | 共享 preload/i18n，故串行，不进 [P] |
| B3 | 结构上 P3∥P4 可并行（MIS-3），但 B3 实际串行：P4 待 V2（provider 契约写者）裁决，且 P8/P9→P3→P4 有接口依赖；**串行已归因** |

## 四、逐次委派台账（逐次委派一行，字段不可删减）

> `actual agent id` 未启动时保持「待回填（启动后填入真实拉起 ID）」；禁止填状态描述；禁止编造 ID。

### 4.1 规划期已发生委派（已回填）

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| R-core | — | general | 核/桥 agent 能力勘察 | 只读 | 机制地图+gap | `note.md §一` | 重派 | `ses_dc85a5719ffeRpFvMxUz3LRL09` | 已完成 |
| R-gui | — | general | GUI agent/输入栏勘察 | 只读 | 文件地图+插入点 | `note.md §一` | 重派 | `ses_dc85a3a9effeUY0aoXvGt2t4C1` | 已完成 |
| R-tui | — | general | TUI 架构勘察 | 只读 | 文件地图+插入点 | `note.md §一` | 重派 | `ses_dc85a279dffeQSVXamdrrMn69d` | 已完成 |
| R-test | — | general | 测试基建勘察 | 只读 | 入口地图+配方 | `note.md §一` | 重派 | `ses_dc85a0bbaffemASnxeCuwD5kJn` | 已完成 |
| D-lead | — | general | 设计中层：共享契约+四专项 | 只读+设计 | 设计包 | `note.md §一` | 重派 | `ses_dc84c93bdffeMG7xhbSeboDMAQ` | 已完成 |
| D-core | — | general | core/bridge 设计（D-lead 子） | 只读+设计 | core 设计摘要 | 设计包 §2 | 重派 | `ses_dc8484d74ffeiSulKofQg7Lxzs` | 已完成 |
| D-gui | — | general | GUI 专项设计（D-lead 子） | 只读+设计 | GUI 设计摘要 | 设计包 §3 | 重派 | `ses_dc84823e5ffeawdk8DxrL1OgCF` | 已完成 |
| D-tui | — | general | TUI 专项设计（D-lead 子） | 只读+设计 | TUI 设计摘要 | 设计包 §4 | 重派 | `ses_dc848036bffeaqZafoNEpinZoj` | 已完成 |
| D-test | — | general | 测试设计（D-lead 子） | 只读+设计 | 测试设计摘要 | 设计包 §5 | 重派 | `ses_dc847dca0ffebvC8NrRW5PnQLp` | 已完成 |

### 4.2 执行期待回填（启动后填真实 ID）

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| B1-P1 | B1 | general | registry | `topology §八 P1` | `agent_registry.py` | `note.md` | 删除新增 | `ses_dc81b5fd6ffeZE85hf9X1KZ4NQ` | 已完成 |
| B1-P5 | B1 | general | runner pool | `§八 P5` | `provider_runner_pool.py` | `note.md` | 回退单 provider | `ses_dc81b4c84ffevZXq3iNIIVC2x5` | 已完成 |
| B1-P10 | B1 | general | settings 骨架 | `§八 P10` | cherry 新文件 | `note.md` | 删除新文件 | `ses_dc81b3421ffe656SdtY0Xr4VSh` | 已完成 |
| B1-P13 | B1 | general | TUI 基座 | `§八 P13` | 模块16 src | `note.md` | 回退 src | `ses_dc81b1d49ffe1ZR6GOm1D2xFrU` | 已完成 |
| B1-P14 | B1 | general | 测试基座 | `§八 P14` | 脚本/recipe | `checklist.md` | 删除新脚本 | `ses_dc81b054bffe4h9MJ8wlUqvDMb` | 已完成 |
| B2-P2 | B2 | general | core HTTP | `§八 P2` | http_api 区段 | `note.md` | 关闭端点 | `ses_dc811977fffeqRZy5FpH1rNiVC` | 已完成 |
| B2-P6 | B2 | general | execution | `§八 P6` | execution/router | `note.md` | 回退 | `ses_dc8117d5cffeFFtA0Ju80EHcEb` | 已完成 |
| B2-P7 | B2 | general | prompt | `§八 P7` | prompt_assembly | `note.md` | 回退前缀 | `ses_dc8116cdbffeUNecxGgExppSqU` | 已完成 |
| B3-P8/P9 | B3 | general | tools+task | `§八 P8/P9` | builtin_tools | `note.md` | 回退 | `ses_dc7feeea5ffes7x2KLfrLDfG8V` | 已完成 |
| B3-P3 | B3 | general | bridge | `§八 P3` | 桥 | `note.md` | 回退 | `ses_dc7fee097ffeCWGmQD2AcAOCjQ` | 已完成 |
| B3-P4 | B3 | general | provider catalog | `§八 P4` | u0_provider_catalog | `note.md` | 回退 | `ses_dc7fed12fffe4SZEfv20brKdV3` | 已完成 |
| B4-P10 | B4 | general | settings 收尾 | `§八 P10` | 页面/i18n | `note.md` | 回退 | `ses_dc7e5fd34ffegRx7vtvPgAwd5i` | 已完成 |
| B4-P11 | B4 | general | inputbar | `§八 P11` | composer 区段 | `note.md` | 回退 | `ses_dc7d7f26bffeX7AvsE7vb4mYPO` | 已完成 |
| B4-P12 | B4 | general | 主进程/IPC | `§八 P12` | service/preload | `note.md` | 回退 | `ses_dc7ed96dffferugkNUXDJRBQnB` | 已完成 |
| B5-P13 | B5 | general | TUI 收尾 | `§八 P13` | 模块16 src | `note.md` | 回退 | `ses_dc7f22462ffeCHP4szx2JAtWAc` | 已完成 |
| B6-P14 | B6 | general | 通道A+MDLT | `§八 P14` | 证据 | `checklist.md` | 重跑 | `ses_dc7c32b1fffeMT4jq5UiM4BPiN` | 部分完成（A core/bridge+TUI单元 PASS；GUI A BLOCKED；7 MDLT UNDECIDABLE） |
| B7a driver | B7 | general | 7 driver 实现 | `§八 P14` | drivers | `test_reports` | 重写 | `ses_dc6f1e4dfffeXXPRSfffSRggvD` | 已完成（7 driver + GUI 拆分，静态 7/7） |
| B7b live | B7 | general | full 实例跑 7 | `§八 P14` | 证据 | `test_reports` | 重跑 | `ses_dc6e37939ffePKgun6tBTNQ7QK` | 部分（GUI A 147/153；7 recipe 2 BLOCKED/4 UNDECIDABLE/1 FAIL；cleanup OK） |
| B7d 续跑 | B7 | general | dev-266 续跑 7 | `§八 P14` | 证据 | `test_reports` | 重跑 | `ses_dc53350b1ffe2T2RPAiqCIJCPJ` | 6/7 PASS；inputbar UNDECIDABLE（会话映射）；cleanup OK |
| B7e 修复 | B7 | general | GUI inputbar 集成修复 | `§八 P11` | 代码+driver | `note.md` | 回退 | `未捕获（两次中断，改动已落盘）` | 已完成（由 B7f 验证） |
| B7f 验证 | B7 | general | inputbar+settings live | `§八 P14` | 证据 | `test_reports` | 重跑 | `ses_dc4b19934ffe69aWcDCwsEixgT` | 已完成（2/2 PASS） |

> 规划期 D-lead 的 `task_id` 由主线程从 task 结果捕获：`ses_dc84c93bdffeMG7xhbSeboDMAQ`（已回填）。四叶 ID 由 D-lead 捕获并逐字上交（已回填）。

## 五、任务依赖

- **外部**：V1 `.eureka/agents` 写授权（已裁）；V2 provider 契约写者（待裁）；核/桥现状；cherry 写面逐文件授权。
- **内部严格链**：P1 → P2 → P3 → P10/P11/P13；P5 → P6；P1 → P7；P1 → P8 → P9；P8 → P9（同文件）。
- **门**：B0 人类 [V] + Homura 固定；V2/V3/V5/V6 待裁；cherry 写面令牌。
- **三段交接**：`spec.md §十` + `note.md`。

## 六、双通道测试计划（缺通道 B = 计划不完整，不得执行）

| 工作包 / 波次 | 通道 A（过饱和机械化） | 通道 B（提示词注入 → 端到端行为链 → 逐环机判） | 证据落点 |
|---|---|---|---|
| P1/P2/P5/P6/P7/P8/P9 | schema 校验/单测/HTTP 契约/红先证两跑 | 核真实路径（fake provider 或 deepseek-flash）驱动 agent 绑定→prompt→模型/variant/工具/task | `test_reports/f45_custom_agent/channelA/` |
| P3 桥 / P4 provider catalog / P12 主进程IPC | 桥单测 / 原子写+非法不改+无密钥探针 / 主进程单测 | 桥代理+prompt model/variant；provider 契约写；IPC→HTTP 映射（FC15） | `test_reports/f45_custom_agent/channelA/` |
| P10 GUI 设置页 | 组件 + renderer-browser 每字段/选项/按钮 | `f45_gui_settings_fields`（CDP 真实指针+读回） | `.../mdlt/f45_gui_settings_fields/` |
| P11 GUI 输入栏 | renderer-browser 状态机 | `f45_gui_inputbar_agent`（点按钮→选→badge→发送 body→退出） | `.../mdlt/f45_gui_inputbar_agent/` |
| P13 TUI | Rust 单测 + TestBackend | `f45_tui_agent_cmd`（ConPTY 真机命令+badge+发送） | `.../mdlt/f45_tui_agent_cmd/` |
| 端到端 | 装配单测 | `f45_prompt_assembly_e2e`（capture/行为探针：marker==1、位置、幂等） | `.../mdlt/f45_prompt_assembly_e2e/` |
| 模型锁定 | 单测 | `f45_model_lock_live`（锁 M1 vs 继承 M2；variant；缺件可见） | `.../mdlt/f45_model_lock_live/` |
| 工具限制 | 单测 | `f45_tool_restrict_live`（写成功对照/0 工具/未知 4xx） | `.../mdlt/f45_tool_restrict_live/` |
| task 暴露 | 单测 | `f45_task_exposure_live`（清单/child 自配置/四治理族兼容） | `.../mdlt/f45_task_exposure_live/` |

**红线**：
- **器械自检**：报红/绿前提交「观测动作确实发生」证据；不成立 → `当前不可判定`。
- **红先证（两跑制）**：RED = 反事实断言期望 `AssertionError`；GREEN = 正向断言；两跑都成立方判「非恒真」。
- **行为系统必须走提示词注入范式**，不得以 UI 点选代替（纯 UI 形态类除外）。

## 七、追加批（append-only）

| 批次 | 内容 | 前置门 | 产物 / 证据 |
|---|---|---|---|
| 追加批 1（预留） | 跨 provider 锁定增强 / `name` 别名 / 写路径矩阵扩展 | V 裁决 | 各 spec append |

## 八、交接（三段，强制）

- **(1) 工程过程**：已完成 4 路侦察 + 5 分叉裁决 + 设计中层/四专项 + 四锚草案；未开始实现。
- **(2) 交接状态**：B0 闸门（自检/GN-004/[V]）中 · 三值 = **未闭合**；P1–P15 均 `未开始`。
- **(3) 最终结果**：批次 B0–B6 规划完成；未闭合项见 `spec.md §十`；接续入口 = 自检视图 → GN-004 → 人类 [V] → Homura 固定。
