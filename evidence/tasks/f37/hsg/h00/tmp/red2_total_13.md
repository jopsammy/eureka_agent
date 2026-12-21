# 工程目录拓扑——Eukaryon 自建 runtime 模块树、所有权表、依赖 DAG 与分阶段启用表

> **来源**：六稿 §4.2 Unit 定义表、§4.3 Unit 耦合图、§4.4 治理行为→Unit 映射、§3.2 治理 agent 族定义。S0 只做形式化冻结，不新增架构决策。
> **定位**：本文档是 `modules/` 目录与模块所有权的**真相源**（根级 `AGENTS.md` 引用之）；S1-S5 各阶段 spec 的模块边界与依赖以此为准。
> **修订记录 v1（2026-08-05）**：随 S0 Task 2 首次冻结。
> **修订记录 v2（2026-09-03）**：随 S4.5 T14.5 新增模块8_IDE协同面（本仓首个 TS 前端模块，独立 vite 构建链；人类裁决——eureka 前端 UI 资产自 cherry 仓收敛至此）——§一模块树 9→10、§二所有权表、§四启用表、§五生成时机表、§六隔离表措辞修订同步落盘。
> **修订记录 v3（2026-09-11）**：随 F7 支线 G-0 新增模块9_IDE监视宿主（watcher 子系统自 cherry 主进程析出；Q1 人类裁决 + F7 spec 三件套人类批准 + host_protocol 契约 V0.5 冻结）——§一模块树 10→11、§二所有权表、§三 DAG 注记、§四启用表、§五生成时机表同步落盘。
> **修订记录 v4（2026-09-18）**：随 f9 黑盒支线 P0 契约冻结新增模块10_黑盒真相感知（黑盒真相感知系统：常驻生命链 + 黑盒面板 + 诊断导出；人类批准 f9 spec 三件套 + P0 [V] 四项裁决 + `public/schema/blackbox/` 四契约 1.0.0 冻结）——§一模块树 11→12、§二所有权表、§三 DAG 注记、§四启用表、§五生成时机表、§六参考仓隔离（cherry 侧 blackbox 改动条目）、§七并行可行组（G1/G2）同步落盘。
> **修订记录 v6（2026-10-25）**：新建 `模块12_集群树可视化`（eureka Agent 会话可视化前端模块，独立于模块8 IDE 面板域）；cherry 仅保留 trigger + host adapter + vite alias；模块12 验收 = `src` 全量零 cherry 导入 + 双向 depDag 断言。来源 = 2026-10-25 人类批准（编号/P0/#21）。模块树 13→14、所有权表新增模块12、DAG 注记 v6。
> **修订记录 v5（2026-10-21）**：随 f30 H1 人类终裁新增模块11_品牌资产（品牌资产唯一归档：logo/图标族/托盘/字体/自用构建声明；纯资产、无运行时依赖、不参与构建、不被导入）——§一模块树 12→13、§二所有权表 12→13、§三 DAG 注记 v5、§四启用表新增 f30 行、§五生成时机表新增模块11；来源 = f30 终裁 + `20261021_模块30_品牌资产模块11归档.md`。
> **修订记录 v7（2026-10-30）**：随 f37 Homura-s-gun 新增 `模块13_Homura-s-gun锚点契约`（锚点声明契约 + 提取/校验/公证/状态向量/星座折叠/信号 API/五视图；Homura 锚点维护入口）——§一模块树 14→15、§二所有权表新增模块13 行、§三 DAG 注记 v7、§四启用表新增 f37 W1 行、§五生成时机表新增模块13。来源 = f37 spec §九 + tasks H-00（人类批准 H1 / GL-0 批准）。同时显式声明 **§八 为模块12_集群树可视化的权威补充**（模块12 不另立 §二 行，避免双源）。

---

## 一、模块目录树

`modules/` 下共 **13 个模块目录**（U0-U7 + U5' 每个 Unit 映射到唯一 `模块N_中文名` 目录；模块8 为 T14.5 新增 eureka 自有前端模块，无六稿 Unit 对应——见下行注；模块9 为 F7 新增 eureka 自有 TS 模块，亦无六稿 Unit 对应；模块10 为 f9 新增 eureka 自有 TS 模块，承载黑盒真相感知系统；模块11 为 f30 新增纯资产模块，承载品牌资产归档；模块12 为 f27 新增 eureka 自有 TS 前端模块，承载集群树可视化；模块13 为 f37 新增 eureka 自有 TS 模块，承载 Homura-s-gun 锚点契约）+ **治理 agent 族配置位**。命名 `模块N_中文名` 中 N 与 Unit 编号对齐（U5' 记为 `5p`，与 `public/interface_stub/U5p_subagent_governance.pyi` 命名一致；模块8/模块9/模块10/模块12/模块13 编号依次取下一可用阿拉伯数字）。

> **模块12 登记方式（最小改动，v7 起口径）**：由 v6 修订（2026-10-25）新增，**§八 为模块12 的权威补充**（所有权/依赖/测试/回退全在 §八；§一 树与 §二 表不重复登记，避免双源漂移）。模块12 仍计入本句 15 个总数。

```
modules/
├── 模块0_核适配层/                        # U0 对应，S1 起填肉
│   └── .gitkeep
├── 模块1_治理事件日志/                    # U1 对应，S1 起填肉
│   └── .gitkeep
├── 模块2_状态投影引擎/                    # U2 对应，S1 骨架 → S2 填肉
│   ├── .gitkeep
│   └── agent_config/                     # [配置位] Homura（写状态 agent 族）独立 AgentConfig 落点
│       └── homura/.gitkeep
├── 模块3_控制面闸门/                      # U3 对应 + 资源治理边界声明层（寄于 U3），S1 主权 → S3a 实拦
│   ├── .gitkeep
│   └── agent_config/                     # [配置位] Geass（写契约 agent 族）独立 AgentConfig 落点
│       └── geass/.gitkeep
├── 模块4_契约与校验器/                    # U4 对应，S3a 首次启用
│   └── .gitkeep
├── 模块5_独立评测调度/                    # U5 对应，S3b 首次启用
│   ├── .gitkeep
│   └── agent_config/                     # [配置位] GN-004（独立审查 agent 族）独立 AgentConfig 落点
│       └── gn004/.gitkeep
├── 模块5p_Subagent治理域/                 # U5' 对应，S3b 首次启用
│   └── .gitkeep
├── 模块6_人机信号网关/                    # U6 对应，S2 信号骨架 → S4 真 IDE
│   └── .gitkeep
├── 模块7_档位配置器/                      # U7 对应，S5 首次启用
│   └── .gitkeep
└── 模块8_IDE协同面/                       # T14.5 新增（2026-09-03 人类裁决）：eureka 自有 TS 前端模块，独立 vite 库模式构建链（@eureka/ide-panel），承载 IDE 面板全部前端资产（monaco/xterm 依赖随本模块），cherry 渲染层仅以薄挂点消费其 dist
    ├── package.json / tsconfig.json / vite.config.ts / vitest.config.ts
    ├── src/                                # idepanel 14 组件 + store + refChip + monacoLoader/monacoEditorWorker + governance 词表 + types（自 cherry 迁入）
    └── dist/                               # 构建产物（cherry 经 vite alias 消费）

模块9_IDE监视宿主/                          # F7 新增（2026-09-11 Q1 人类裁决 + 三件套批准）：watcher 子系统自 cherry 主进程析出，eureka 自有 TS 模块，独立 vite/vitest/typecheck 构建链（@eureka/watcher-host）
├── package.json / tsconfig.json / vite.config.ts / vitest.config.ts
└── src/
    ├── shared/                           # 五件：protocol（host_protocol 契约投影）/ ignoreRules / pathNorm / clocks / fingerprint+debouncer+perfProbe——零 Electron/零 Node 特有 API
    ├── host/                             # 子进程侧（G-2 起填充）：watcherHost 薄入口 ≤100 行 + watchdog + engine/ + pipeline/
    └── client/                           # 主进程侧（G-3a 起填充）：cherry 经此薄挂点消费，host↔client 仅 MessagePort

模块10_黑盒真相感知/                        # f9 新增（2026-09-18 人类批准三件套 + P0 [V] 四项裁决）：黑盒真相感知系统（常驻生命链 + 启动演出 + 黑盒面板 + 诊断导出），eureka 自有 TS 模块，独立 vite 构建链（@eureka/blackbox）
├── package.json / tsconfig.json / vite.config.ts / vitest.config.ts
├── src/
│   ├── shared/                           # 零 Electron / 零 Node：五态词表、三面映射、compress 不变式、生命链几何与链线判定、节拍模型、投影纯函数、类型（probes/snapshot/frames/ipc 四契约投影）
│   ├── collector/                        # 探针编排（宿主能力经依赖注入传入，不直触 Electron）
│   └── ui/                               # 生命链 / 启动演出 / 黑盒面板 / 导出面
└── dist/                                 # 构建产物（cherry 经 vite alias 消费；改 src 后必须 rebuild——模块8 no-op 教训）

模块11_品牌资产/                            # f30 新增（2026-10-21 人类终裁）：品牌资产唯一归档模块（logo 矢量源/图标族/托盘/字体/自用构建声明）；纯资产、无运行时依赖、不参与构建、不被导入；只读消费，变更须人类授权
├── brand_assets/ icons/ fonts/
├── README.md / MANIFEST.md / LEGAL_SELF_BUILD.md
└── tray_icon.png / tray_icon_dark.png / tray_icon_light.png

模块13_Homura-s-gun锚点契约/                # f37 新增（2026-10-30 人类批准 H1）：锚点声明契约 + 提取/校验/公证/状态向量/星座折叠/信号 API/五视图；Homura 锚点维护入口
├── core/                                 # 承诺/Merkle DAG/范围偏序/状态向量/fold；core/scopes.yaml（H-04 唯一 owner）
├── extractors/ adapters/                 # L0–L3 提取 + 每种锚点类型的 claim/witness/predicate
├── validators/                           # anchor_validate（8 规则、批量、必终止）
├── views/ signal_api/                    # 五视图投影 + push/pull API
├── ui/                                   # 宝石星座 + 四视图
└── tests/                                # fixture / 红先证 / 性能
```

> **模块12_集群树可视化**：v6 新增（2026-10-25），登记于 **§八（权威补充）**；本树不重复展开，计入上方 15 个总数。

**治理 agent 族定位**（六稿 §3.2）：Geass / Homura / GN-004 三族**架构相同（都是 OpenCode subagent）、治理配置不同（权限 ruleset 与工具集不同）**——是「带治理配置的 subagent 特例」（独立 `AgentConfig.permissions` + `tools`），**非三套代码**。其配置与提示词落在各自主导治理域的模块下的 `agent_config/<族名>/` 配置位：

| agent 族 | 治理域 | 配置位 | 写入权约束 |
|---------|--------|--------|-----------|
| Geass | 契约 | `模块3_控制面闸门/agent_config/geass/` | 只有写 `public/` 等契约目录的权限（S3a 立起） |
| Homura | 状态 | `模块2_状态投影引擎/agent_config/homura/` | 只有写 `.anchors/` 等锚点目录的权限（S2 立起） |
| GN-004 | 评测 | `模块5_独立评测调度/agent_config/gn004/` | 读/自备验证手段 allow，写被审查产出 deny（§5.5） |

> 说明：三族 AgentConfig 最终注入核由 U0 边界承载；配置位仅承载**配置与提示词文件**，不承担 runtime 逻辑。

---

## 二、模块所有权表

> 四列：职责、可写范围、输入/输出契约引用（指向 `public/` 对应文件）、禁止依赖方向。行数 = 14（覆盖 U0-U7 + U5' + 模块8 + 模块9 + 模块10 + 模块11 + 模块13）。**模块12 见 §八 权威补充（不在本表另立行）。**

| 模块目录 | Unit | 职责 | 可写范围 | 契约引用（`public/`） | 禁止依赖方向 |
|---------|------|------|---------|---------------------|-------------|
| 模块0_核适配层 | U0 | 封装一切对 OpenCode 核的调用（`opencode serve` HTTP API：订阅事件/发 prompt/reply 裁决/拉 subagent），把 V2 重构风险收敛到一处 | 仅自身实现 + 经已定义外部边界调用核 API | `interface_stub/U0_kernel_adapter.pyi` | **唯一允许碰核的 Unit**；禁止其它 Unit 直连核；U0 不依赖其它自建 Unit |
| 模块1_治理事件日志 | U1 | 以"治理决策"为单元的 append-only 日志，全系统留痕脊梁 | 仅自身实现 + 日志数据落盘 | `interface_stub/U1_governance_ledger.pyi`、`schema/governance_event_log.schema.json` | 全系统唯一被写方（虚线单向指入）；**不反向依赖任何 Unit** |
| 模块2_状态投影引擎 | U2 | 消费事件流投影出"做到哪了"的语义状态，只读不干预 | 仅自身实现（投影器注册表）；**状态写入权归 Homura**，U2 不写锚点 | `interface_stub/U2_state_projection.pyi`、`schema/stage_seam_contract.schema.json`（checkpoint 信号/状态断面/三段交接） | 不直接碰核（事件流经 U0→U1 或 U0 边界）；不干预执行（无 reply）；写状态由 Homura 承担 |
| 模块3_控制面闸门 | U3 | 通过 reply 通道注入阻塞决策，唯一"干预执行"的 Unit；资源治理边界声明层（寄于 U3）：声明→Madoka 编译注入；**Madoka 私有 SubmissionStore（S3a-runtime 方案 B，2026-08-16）：append-only submission 事件账本 + 可重建投影，作为 `submission_id` 治理事务的唯一权威（U0/Cherry/SSE 不得持有业务真相）** | 仅自身实现 + 决策规则注册位 + 私有 submission 账本落盘；声明数据面见 config | `interface_stub/U3_control_plane_gate.pyi`、`config_template/resource_boundary_declaration.schema.json`、`config_template/governance_mode_preset.schema.json`（消费 U7） | 不直接碰核（reply 通道经 U0）；U3 是唯一执行干预口，U4/U5/U7 不直接碰核 |
| 模块4_契约与校验器 | U4 | 契约冻结/版本化 + 契约/锚点/证据/顺序的 schema 校验 | 仅自身实现 + 校验器注册位；**契约写入权归 Geass**，U4 不直接写 `public/` | `interface_stub/U4_contract_validator.pyi`、`schema/*`（消费校验） | 不直接碰核；校验是规则/schema 比对，不做 LLM 调用 |
| 模块5_独立评测调度 | U5 | 拉起身份隔离的 GN-004 subagent 做无知之幕审查（触发检测 + 去身份化上下文组装 + 结论路由） | 仅自身实现 + GN-004 AgentConfig 配置位；GN-004 不写被审查产出 | `interface_stub/U5_review_scheduler.pyi`、`schema/stage_seam_contract.schema.json`（GN-004 审查结论三态） | 不直接碰核（subagent 调度经 U0）；GN-004 是唯一语义判定者，不做前置物理过滤 |
| 模块5p_Subagent治理域 | U5' | 状态主权 + 提交-验证-接受 + 责任追溯 + 三族权限差异化（独立第一等域） | 仅自身实现 | `interface_stub/U5p_subagent_governance.pyi` | 不直接碰核（subagent 机制透传核）；不重写调度系统 |
| 模块6_人机信号网关 | U6 | 治理输出的唯一出口：结构化 EC-6/EC-7 信号（NotifyUser L2 / AskUserQuestion L3 + 结构化视图协议） | 仅自身实现 | `interface_stub/U6_human_signal_gateway.pyi`、`schema/stage_seam_contract.schema.json`（EC-7 结构化选项） | 不直接碰核；只消费 U3/U5 信号，不产生治理决策 |
| 模块7_档位配置器 | U7 | 把常规/狂奔、行动/工作台沉淀为正交配置；ruleset preset 装载→编译为 U3 策略 | 仅自身实现 | `interface_stub/U7_mode_configurator.pyi`、`config_template/governance_mode_preset.schema.json` | 不直接碰核；狂奔 = 治理权委托非治理关闭；不新增治理逻辑 |
| 模块8_IDE协同面 | —（T14.5 新增，无六稿 Unit 对应） | eureka 自有 TS 前端模块：IDE 面板全部前端资产（编辑器/diff/文件树/终端/状态条/搜索/追踪 + store + refChip + monacoLoader + governance 词表 + types），独立 vite 库模式构建（@eureka/ide-panel），react/react-dom externalize 防双实例 | 仅自身实现（src/ + 构建链 + dist/）；monaco-editor/@xterm/xterm 依赖属本模块 | `schema/ide_panel/`（ide-panel IPC 契约 1.0.0，T14 冻结） | 不直接碰核；不经 cherry 源码相对导入被消费（仅 dist + vite alias 薄挂点）；主进程 idepanel 服务层留驻 cherry（O-3 登记修订见模块9 行，不属本模块） |
| 模块9_IDE监视宿主 | —（F7 新增，无六稿 Unit 对应） | eureka 自有 TS 模块：watcher 子系统宿主（shared/host/client 三层九单元）——@parcel/watcher 引擎 + utilityProcess 隔离 + 看门狗 + 复验地板 + 协议编解码；独立 vite/vitest/typecheck 构建链（@eureka/watcher-host） | 仅自身实现（src/ + 构建链 + dist/）；@parcel/watcher 依赖属本模块 | `schema/ide_panel/host_protocol.schema.json`（**1.1.0**：1.0.0 F7 V0.5 冻结 → 2026-09-11 s0601 MINOR 补口）、`schema/ide_panel/frames.schema.json`（FsEventFrame 直接投影，不转引模块8） | 不直接碰核；**与模块8 零依赖边**；host↔client 仅经 MessagePort；shared/ 零 Electron/零 Node 特有 API；cherry 主进程仅经 client 薄挂点消费（O-3 登记修订：watcher 子系统析出本模块，cherry 留 client/ + 瘦身 idePanelIpc + 旁路 gateState——Q1 裁决） |
| 模块10_黑盒真相感知 | —（f9 新增，无六稿 Unit 对应） | eureka 自有 TS 模块：黑盒真相感知系统——shared/（五态词表、三面映射、compress 不变式、生命链几何与链线判定、节拍模型、投影纯函数）+ collector/（探针编排，宿主能力依赖注入）+ ui/（生命链/启动演出/面板/导出）；独立 vite 构建链（@eureka/blackbox） | 仅自身实现（src/ + 构建链 + dist/） | `schema/blackbox/`（probes/snapshot/frames/ipc 四契约 1.0.0，2026-09-18 P0 冻结） | 不直接碰核；**与 U0-U7、模块8/9 零依赖边**；shared/ 零 Electron/零 Node 特有 API；cherry 仅经薄挂点消费 dist（主进程 `services/blackbox/` + 渲染层 `blackboxHost.ts` + `AgentNavbar.tsx` 挂载点 + `IpcChannel.ts` blackbox: 键 + preload blackbox 面——逐条留痕，add-only 只追加不改既有行为）；**黑盒不得进关键路径；不新增 fs watcher；双向 depDag 断言（反向扫描 allowlist 显式列路径 + 先红 fixture）机械化钉死** |

| 模块11_品牌资产 | —（f30 新增，无六稿 Unit 对应） | 品牌资产唯一归档：logo 矢量源 / 图标族 / 托盘图标 / 字体 / 自用构建声明 | 仅自身资产；不含运行时代码、不参与构建 | 无 `public/` 契约（消费方 = f30 产物 / 打包链） | 与 U0-U7 零依赖边；不被导入；只读消费，变更须人类授权 |

| 模块13_Homura-s-gun锚点契约 | —（f37 新增，无六稿 Unit 对应） | 锚点声明契约（文档级 anchor 块）+ 提取/校验/公证/状态向量/星座折叠/信号 API/五视图；Homura 锚点维护入口 | 仅自身实现 `core/ extractors/ validators/ adapters/ views/ signal_api/ ui/ tests/`（以及 `core/scopes.yaml`、模板）；不写共享面 | `public/schema/` 的 anchor/v1、signal、adapter 契约（**未获批前只出草案，CH-HSG-2**）；可读模块0/1/2/3 公开接口 | 不直接碰核（经 U0）；不反向依赖任何 Unit；不写 `.anchors`（Homura 职责）与共享 b7/核/桥；不允许执行者写锚点 |

**跨模块协作约束**（rules-4 §4.3 + s0203）：
- 模块间仅允许依赖 `public/` 下的契约，禁止模块间直接导入其他模块的内部实现代码
- 禁止写入不符合数据契约的数据；所有数据读写必须通过公共契约校验
- 只有 U0 碰核；U4/U5/U7 不直接碰核；各 Unit 单向写入 U1（虚线留痕）

---

## 三、模块依赖 DAG

与六稿 §4.3 Unit 耦合图逐边一致（Mermaid 等价描述）：

```mermaid
flowchart TD
    U0[U0 核适配层<br/>唯一碰核的 Unit]
    U1[U1 治理事件日志<br/>唯一留痕脊梁]
    U2[U2 状态投影引擎]
    U3[U3 控制面闸门]
    U4[U4 契约与校验器]
    U5[U5 独立评测调度]
    U5p[U5p Subagent治理域]
    U6[U6 人机信号网关]
    U7[U7 档位配置器]

    U0 -->|事件流| U2
    U0 -->|reply通道| U3
    U0 -->|subagent| U5
    U0 -->|subagent| U5p
    U0 -->|信号透传| U6
    U2 -->|断面/checkpoint| U4
    U2 -->|状态断面/锚点对照| U5
    U4 -->|校验结论| U3
    U5 -->|三态结论| U3
    U5 -->|送人| U6
    U3 -->|结构化选项| U6
    U7 -->|编译策略| U3
    U2 -.留痕.-> U1
    U3 -.留痕.-> U1
    U4 -.留痕.-> U1
    U5 -.留痕.-> U1
    U5p -.留痕.-> U1
    U6 -.留痕.-> U1
```

**边清单核对**（与 checklist 要求逐条对上）：

| 边 | 方向 | 语义 |
|----|------|------|
| U0→U2 | 实线 | 事件流 |
| U0→U3 | 实线 | reply 通道 |
| U0→U5 | 实线 | subagent |
| U0→U5' | 实线 | subagent |
| U0→U6 | 实线 | 信号透传 |
| U2→U4 | 实线 | 断面/checkpoint |
| U2→U5 | 实线 | 状态断面/锚点对照 |
| U4→U3 | 实线 | 校验结论 |
| U5→U3 | 实线 | 三态结论 |
| U5→U6 | 实线 | 送人 |
| U3→U6 | 实线 | 结构化选项 |
| U7→U3 | 实线 | 编译策略 |
| U2/U3/U4/U5/U5'/U6 → U1 | 虚线单向 | 留痕（U1 不反向依赖） |

**三条保证低耦合的规则**（六稿 §4.3）：① 只有 U0 碰核；② 只有 U1 被所有人写（虚线单向指入），U1 不反向依赖任何 Unit；③ U3 是唯一执行干预口，U4/U5/U7 不直接碰核——决策与执行分离。

> 注记（v3）：模块8/模块9 为 eureka 自有 TS 模块，与 U0-U7 **零依赖边**——不消费任何 Unit 内部实现、不被任何 Unit 导入；对外交互仅经 `public/schema/` 契约与薄挂点（模块8：cherry vite alias → dist；模块9：cherry 主进程 → client 薄挂点 + MessagePort）。故不入上方 U 系 DAG 图与边清单，其依赖方向由模块级静态断言机械化钉死。

> 注记（v4）：模块10 同样与 U0-U7、模块8/9 **零依赖边**（同模块8/9 形态），不入 U 系 DAG；对外交互仅经 `schema/blackbox/` 四契约与 cherry 薄挂点。依赖方向由**双向** depDag 断言机械化钉死（模块10 `src/shared/__tests__/depDag.assert.test.ts`）：正向 = src 不 import 任何 `modules/模块N` 与 cherry 源码（沿用 depDag 先例扫自身 SRC_ROOT）；反向 = **新建跨仓扫描**（范围 = `modules/*/src` + `cherry-studio-v1.9/src`），allowlist 显式列路径 = `cherry-studio-v1.9/src/main/services/blackbox/**` 与 `cherry-studio-v1.9/src/renderer/src/pages/agents/blackboxHost.ts`（P3 定稿时若 preload 需 type-import 一并列入），先红 fixture = allowlist 外插一行 `import '@eureka/blackbox'` 断言必变红。

> 注记（v5）：模块11_品牌资产 为 f30 新增的**纯资产模块**，与 U0-U7、模块8/9/10 **零依赖边**，不入 U 系 DAG；不含运行时代码、不被导入、不参与构建；只读消费，变更须人类授权。来源 = f30 H1 人类终裁（2026-10-21）。

> 注记（v7）：模块13_Homura-s-gun锚点契约 为 f37 新增的 eureka 自有 TS 模块，**出边仅为对模块0/1/2/3 公开接口的只读依赖**（经 public 契约/公开 API，不经内部实现导入）；与 U0-U7、模块8/9/10/11/12 **无反向依赖边**，不入 U 系 DAG 图与边清单。不写 `.anchors`（Homura 职责）、不写共享 b7/核/桥、不直接碰核（经 U0）；执行者不写锚点。来源 = f37 spec §九 + H-00（2026-10-30）。

---

## 四、分阶段启用表

| S 阶段 | 首次启用 / 填肉 | 说明 |
|--------|----------------|------|
| S1 | U0、U1、U2 骨架、U3 骨架 + 资源边界声明层骨架 + provider 映射器 | U2 仅空投影器注册表；U3 主权（透传档全 allow）+ 内置三条声明编译注入 + A3 路径硬拦 |
| S2 | U2 填肉、Homura 立起、U6 信号骨架预留 | U2 状态断面投影/checkpoint 检测/三值闭合/三段交接校验/B8/B7；U6 先留信号出口 |
| S2-b | **表现层子阶段（不改模块边界）**：主线委派思考链 + 侧栏【委派（Delegated）】收纳区 + 子会话只读审查 | 仅动 Cherry 表现层（`cherry-studio-v1.9/`）与 `模块0_核适配层/u0_governance_consumer.py`（注入 subagent 事件）；不新增模块、不改 `public/` 契约（依赖契约外 message 端点已登记，S3a 迁移）。规划见 [s2-b-delegation](file:///d:/eureka_agent/.trae/specs/s2-b-delegation/spec.md) |
| S3a | U4、U3 实拦、Geass 立起 | U4 契约层（A1/A2/C3/B4/B5）；U3 权限管线②层实拦（核前 deny 主路径 + 治理上交治理）；资源边界内置三条全生效；**受保护写主路径 = 核前 deny → governance_submit（旧 E4/ask 已废止）**；Madoka 私有 SubmissionStore（S3a-runtime 方案 B）作为 submission 事务唯一权威 |
| S3b | U5、U5' | U5 GN-004 最小审查庭（D1/D2/D3）；U5' Subagent 治理域（状态主权/提交-验证-接受/追溯/三族权限差异化） |
| S4 | U6 真 IDE（首次自建产出） | 工作台表现层落地（Cherry 1.9.13 基底）；U6 升级为结构化裁决界面（E1/E2/E3） |
| S4.5（T14.5 插队，2026-09-03 人类裁决） | 模块8_IDE协同面 立起 | eureka 前端 UI 资产自 cherry 仓收敛至模块8（首个 TS 前端模块，独立 vite 构建链）；cherry 渲染层仅留薄挂点（vite alias → 模块8 dist + Dock 入口） |
| F7（G-0，2026-09-11 三件套人类批准） | 模块9_IDE监视宿主 立起 | watcher 子系统自 cherry 主进程析出至模块9（Q1 裁决）：骨架 + shared/ 五件 + 独立构建链落地，host_protocol@1.0.0 契约冻结（V0.5）；host/client 随 G-2/G-3a 填肉 |
| f9（P0，2026-09-18 三件套人类批准 + P0 [V] 四项裁决） | 模块10_黑盒真相感知 立起（P2） | 黑盒真相感知系统：P0 契约冻结（`schema/blackbox/` 四契约 1.0.0 + 测试套件 29/29 绿）→ P2 模块立起（构建链 + shared/ + 双向 depDag 断言 + 模块级 AGENTS.md）→ P3 cherry 主进程探针层 → P4 生命链+演出 / P5 面板 / P6 导出 → P7 三重闸门。规划与验收 = `.trae/specs/f9-blackbox/` + 融合稿 |
| S5 | U7 | 常规/狂奔 ruleset preset；行动/工作台适配器切换；2×2 正交 = 配置组合 |
| f30（2026-10-21 人类终裁） | 模块11_品牌资产 立起 | 品牌资产唯一归档；纯资产模块，无运行时依赖 |
| S5 / f37 W1（2026-10-30 人类批准 H1） | 模块13_Homura-s-gun锚点契约 立起 | 先契约草案与只读迁移（H-01 schema 草案 + H-05 legacy 只读分类）；实现按 W1→W5 分波（validator→Homura→notary→fold/signal→UI/收口） |

**前置预留 ↔ 后续兑现**（六稿 §7.7）：事件投影管道、reply 决策通道、治理事件日志、校验器注册位、subagent 调度位+信号出口、资源治理边界声明层、provider 映射器，均须在 S1 一次预留挂载点。

---

## 五、模块级 AGENTS.md 生成策略

- **S0 只规划策略，不预写全部模块级文件**。
- 各模块级 `AGENTS.md` 在**对应 S 阶段模块首次启用时**由 s0301 生成（rules-4 §三：模块级 AGENTS.md 绑定单个模块边界，工具自动生成，禁止手动修改）。
- 生成时机映射：

| 模块 | 生成时机 | 依据 |
|------|---------|------|
| 模块0/模块1/模块2/模块3 | S1 启动时（U0/U1/U2 骨架/U3 骨架启用） | 六稿 §7.1 |
| 模块6 | S2 启动时（U6 信号骨架预留） | 六稿 §7.2 |
| 模块4 | S3a 启动时 | 六稿 §7.3 |
| 模块5/模块5p | S3b 启动时 | 六稿 §7.4 |
| 模块7 | S5 启动时 | 六稿 §7.6 |
| 模块8 | S4.5 T14.5 启动时（2026-09-03，模块8 立起即应生成） | T14.5 人类裁决立项 |
| 模块9 | F7 G-0 启动时（2026-09-11，模块9 立起即生成） | F7 Q1 人类裁决立项 + spec 三件套批准 |
| 模块10 | f9 P2 启动时（模块10 立起即由 s0301 生成） | f9 三件套人类批准（2026-09-18）+ P0 契约冻结 |
| 模块11 | f30 H1 收口时（2026-10-21，模块11 立起即由 s0301 生成） | f30 人类终裁 + 品牌资产归档 |
| 模块13 | f37 W1 立起时（2026-10-30，模块13 立起即由 s0301 生成） | f37 人类批准 H1 + spec §九 模块架构 |

---

## 六、参考源码隔离（对齐 Task 1 冻结边界，不重新裁决）

| 参考仓 | 定位 | 隔离约束 |
|--------|------|---------|
| `opencode/` | 核参考源码，基线零改动 + **S1 定向修复**（2026-08-08 人类裁决：`packages/core/src/tool/edit.ts` / `write.ts` 错误映射透传 `CorrectedError.feedback`，仅限这两个文件） | 不进 `modules/`；只能由 U0 模块通过已定义外部边界（`opencode serve` HTTP API）引用；源码锚点 `opencode/packages/protocol/src/groups/`；**后续任何内核改动须经人类裁决并留痕** |
| `cherry-studio-v1.9/` | 表现层基底参考（Cherry 1.9.13），基线 + **S1 定向改造**（2026-08-07/08 人类裁决渐进明细：`EurekaAgentService`（~200 行）/ `SessionMessageService` registry 化（~25 行）/ `BaseService` eureka 分支（~20 行）/ `AgentService` eureka type（~5 行）+ claudecode 彻底铲除 + Skill 系统移除） | cherry 基底不进 `modules/`；**modules/ 可新增 eureka 自有模块（含前端）——模块8_IDE协同面为先例（T14.5，2026-09-03 人类裁决）**，此后 eureka 前端 UI 资产归属模块8，cherry 渲染层仅留薄挂点消费其 dist；**禁止触碰 `CodeToolsService` spawn 路径（`run()` L950 起）**；参考仓改动均须人类裁决并留痕（S0 冻结措辞「~240 行本体零改动」已被 S1 渐进明细修订）。**f9 blackbox 授权条目（2026-09-18 人类批准，add-only = 只追加、不改既有行为，逐条留痕）**：① `src/main/services/blackbox/`（新增目录，探针层 + IPC 注册）② `packages/shared/IpcChannel.ts` 追加 `blackbox:` 键 ③ `src/preload/index.ts` 追加 blackbox 面（onSnapshot/onPulse/onChain/exportDiagnostics）④ `src/renderer/src/pages/agents/blackboxHost.ts`（新增薄挂点）⑤ `src/renderer/src/pages/agents/AgentNavbar.tsx` `HStack` 插入链挂载点（UpdateAppButton 之后、搜索图标之前）⑥ `src/main/index.ts` 追加 blackbox 服务注册行 |
| `vscode/` | 工程环境技术参考（Node/Electron 版本对齐） | 不进 `modules/`；零改动 |
| `工程预思考/` | 施工依据（第一轮 + 第二轮） | 非 Eukaryon runtime 产出目录，不改动 |

---

## 七、并行可行组与失败回退锚点

**并行约束**（s0203 + rules-0 §四-4）：**并行不设固定上限**（并发按 结构宽度 × 注意力预算 × 失效隔离 × 资源余量 动态决定；2026-10-05 人类授权解锁，`rules-7 §八`）；涉及 subagent 调度的并行组必须显式写明 `subagent_type`，启动后立即回填真实 agent id 至台账。

| 并行组 | 涉及 Task/Unit | 并行理由 | 失败回退锚点 |
|--------|---------------|---------|-------------|
| S1 内部 | M1 控制面骨架（U0/U1/U2/U3）‖ provider 映射器 | 六稿 §7.1：两者无硬依赖 | 各自独立验收；映射器失败不影响 M1，反之亦然；M2（行动模式）依赖两者均完成 |
| S0 Task-4/5/6 [P] | 数据契约 ‖ 接口契约 ‖ 配置契约 | 依赖 Task 3 缝接表，彼此无直接依赖 | Task 3（缝接表）——契约内容不一致时以缝接表为准重写 |
| S0 Task-8/9 [P] | S 阶段 spec 模板 ‖ 根级 AGENTS.md | Task 8 依赖 2/3；Task 9 依赖 1/2/3/4/5/6 | Task 3（缝接表）/ Task 1（边界） |
| f9 **G1** [P]（2026-09-18 登记） | P1 后端补口（模块0 `u0_http_bridge.py` 4 端点 + `touch_unit()`）‖ P2 模块10 立起（`modules/模块10_黑盒真相感知/**`） | **无共享写面**（两分支写面不相交）；subagent_type = parallel-sub-agent ×2 | P0 契约冻结态（本修订 v4 + `schema/blackbox/` 四契约） |
| f9 **G2** [P]（2026-09-18 登记） | P4 生命链+启动演出（模块10 ui/ 链与演出组件）‖ P6 诊断导出（模块10 ui/ 导出面） | 不同入口文件，无共享文件面；均依赖 P3 探针层闭合 | P3 探针层闭合态；**P5 面板与二者共享同层 store，不入 G2，串行** |
| S2→S3a→S3b | U2 填肉 → U4 → U5/U5' | S3a 依赖 S2 断面；S3b 硬依赖 S3a 契约 + S2 断面 | 阶段级独立验收，失败定位到子阶段（六稿 §10） |

**全局回退锚点**：S1 失败→回退到 S0 冻结的契约/拓扑（本文件 + `public/`）；S3a/S3b 任一失败→阻断 S4，独立验收定位；核 API 变动→只改 U0。

---

## 八、2026-10-25 v6 追加：模块12_集群树可视化

| 项 | 内容 |
|---|---|
| 模块 | `modules/模块12_集群树可视化` |
| 域 | eureka Agent 会话可视化（集群树/回合归档/详情/终止 UI），**不并入模块8 IDE 面板域** |
| 所有权 | 模块12 自有 `src/{domain,view,host,index}`；cherry 仅 `ClusterTreeMount` + trigger + vite alias |
| 依赖方向 | 模块12 `src` 不导入 `@renderer`/cherry；cherry 可 import `@eureka/cluster-tree`；双向 depDag 断言 |
| 外部契约 | host port 为渲染层内部接口；若跨进程再走 s0601；`public/` 不动 |
| 测试 | 模块12 自有 vitest/typecheck；cherry 保留薄挂点 alias 测试 |
| 阶段 | S5 W1-β / f27 R5 收口；R0 先迁移+端口化，行为中性 |
| 回退 | cherry 原位快照；alias 单点回退 |

