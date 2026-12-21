# 黄金功能语义基线 · GUI 面（sem_GUI.md）

> 面 = GUI｜owner = GUI 语义枚举叶（统一中层 → 面-E leader 组级契约 `SEM_BASELINE_CONTRACT.md`）｜日期 2026-11-27
> 方法：**只读枚举**（未跑测试 / 未起进程 / 未连端口 / 未改产品 / 未改 `.eureka`）。源 = Cherry renderer + 模块8 IDE 面板 + 模块12 集群树 + 治理/模式/品牌/设置面。
> 状态口径（契约 §一）：`绿`=已实现+有测（有可定位单测/集成证据）｜`黄`=实现有但缺测/部分/有已知残差｜`红`=有缺陷｜`未实现`=声明未落地｜`未测`=存在但无验证。
> 136 映射源：`test_reports/f24/channelB/selfcheck_audit.md §4.5`（136 = CS-01..CS-19-c 21 + D-*/OB-* + case1..case67）。**注**：136 是 f24 通道-B 行为案，GUI 元素级映射为近似语义映射；无对应即 `无（136未覆盖）`。
> ⚠️ 自建结论（枚举/状态/映射）建议由独立方盲复核（元纪律：自产结论不自我确认）。

## 覆盖边界声明（诚实）
- **本表覆盖 = eureka 语义相关的全部可交互面**：Madoka/模式/品牌/设置（f26/f30/f29/F701）、Agent 工作区导航与会话、消息/工具/权限/请示/裁决（U1–U6 呈现）、模块8 IDE 面板、模块12 集群树/终止/详情/归档。
- **上游 Cherry 通用面**（助手/话题/供应商设置/MCP/翻译/知识库/绘画/多窗口/选择助手等）属**继承基线，非 eureka 治理语义**，§F 以「族→代表组件」清单如实登记（无 136 语义），不逐按钮展开——见 §F 与差距 Top-10 第 10 条。此为已知边界，不作「已逐按钮覆盖」声明。

---

## §A Madoka / 模式 / 品牌 / 设置（GUI-001..GUI-036）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| GUI-001 | GUI | 点击 | Sidebar 左上 `MadokaSwitch variant="rail"`（logo 动态） | 单击翻转 chatbox↔eureka：OFF→engage→落位 /agents；ON→落位 /；过渡期禁用防双击 | 绿 | `components/Eureka/MadokaSwitch.tsx:49-71`；`hooks/useMadokaMode`；测 `components/Eureka/__tests__/madokaSwitch.wp6.test.ts` | 无(136未覆盖) | 无 |
| GUI-002 | GUI | 点击 | 顶栏最左 `MadokaSwitch variant="tab"`（f26 挂点） | 与 rail 同语义，落顶栏最左；两模式同落全局左上区 | 绿 | `components/Eureka/MadokaSwitch.tsx:29-72`；`__tests__/madokaMount.wp6.test.ts` | 无 | 需确认 tab 变体实际挂载点（本表见 rail 在 Sidebar） |
| GUI-003 | GUI | 键位 | `EurekaToggle` 聚焦后 Space/Enter | 键盘激活开关，等价单击；disabled 时 tabIndex=-1 | 绿 | `components/Eureka/EurekaToggle.tsx:458-467` | 无 | 无 |
| GUI-004 | GUI | 点击 | inputbar `permissionModeTool` 档位按钮（三态循环） | 单击前进一档 sage→command→madness→sage；经桥 `applyTierViaBridge` 落 `.eureka/config` 档位；显示档位 label | 绿 | `pages/home/Inputbar/tools/permissionModeTool.tsx:84-126`；测 `.../tools/__tests__/permissionModeTool.tier.test.ts` | 无 | 无 |
| GUI-005 | GUI | 点击 | 三态 `EurekaToggle onTransition` | 三档视觉：贤者=墨E+橙圆；指挥=棕E+黄圆；疯狂=深棕E+红圆（data-eureka-tier） | 绿 | `components/Eureka/EurekaToggle.tsx:179-192,444-456`；测 `toggleTier.test.ts` | 无 | 无 |
| GUI-006 | GUI | 下拉 | Agent 设置弹窗 `AgentModal` 档位 Select（sage/command/madness） | 选档写 `eureka_tier` + `soul_enabled=tier!=='sage'`；非贤者强制 `permission_mode=bypassPermissions` | 绿 | `components/Popups/agent/AgentModal.tsx:145-166,517-519`；测 `config/__tests__/agentTier.test.ts` | 无 | 需核 bypassPermissions 与档位联动的人类可见可解释性 |
| GUI-007 | GUI | 路由守卫 | `MadokaRuntime` OFF 态守卫 | eureka OFF 时 `/agents`(含子路径)→重定向 `/`（覆盖 hash 直达/历史回退） | 绿 | `components/Eureka/MadokaRuntime.tsx:24-28`；测 `madokaMount.wp6.test.ts` | 无 | 深链 `cherrystudio://navigate/agents` 不走渲染守卫（归 f26 WP7，机制层门控登记项） |
| GUI-008 | GUI | 剧本 | 持久 ON 首启落位 | 开关 ON 首启：一次性 navigate /agents + 静默 engage（物理开关语义） | 绿 | `components/Eureka/MadokaRuntime.tsx:30-40` | 无 | 仅挂载一次语义 |
| GUI-009 | GUI | 点击 | `EurekaProbeButton` 触发 `data-eureka-probe-trigger` | 探测工程根 `.eureka` 存在性 + 六对标物；fast fail-closed | 黄 | `components/Eureka/EurekaProbeButton.tsx:60-71`；挂载 `pages/settings/EurekaConfigSettings.tsx:319-321` | 无 | 组件头注释仍写「未挂载」（过期）；证据仅 f29 通道B，无 renderer 单测 |
| GUI-010 | GUI | 弹窗 | `EurekaProbeButton` 批准初始化 `.eureka` 骨架 | 缺 `.eureka` 时请示→批准→建骨架，展示创建目录数 | 黄 | `EurekaProbeButton.tsx:97-122` | 无 | 同上，缺 renderer 单测 |
| GUI-011 | GUI | 弹窗 | `EurekaProbeButton` 拒绝初始化 | 拒绝→标注「已拒绝（未落盘）」 | 黄 | `EurekaProbeButton.tsx:109-116` | 无 | 同上 |
| GUI-012 | GUI | 输入 | `EurekaConfigSettings` 工程根输入 | 输入绝对工程根，驱动探测按钮出现 | 黄 | `pages/settings/EurekaConfigSettings.tsx:303-321` | 无 | 无 renderer 单测证据 |
| GUI-013 | GUI | 输入 | `EurekaConfigSettings` global root 输入 | 设定 `.eureka` 父目录（全局层） | 黄 | `EurekaConfigSettings.tsx:332-346` | 无 | 无单测 |
| GUI-014 | GUI | 下拉 | `EurekaConfigSettings` Scope（project/global） | 选生效层级；project 覆盖 global | 黄 | `EurekaConfigSettings.tsx:348-358` | 无 | 无单测 |
| GUI-015 | GUI | 下拉 | `EurekaConfigSettings` Migration（compat/migrated） | 迁移模式；mask/dual 需 migrated | 黄 | `EurekaConfigSettings.tsx:359-369` | 无 | 无单测 |
| GUI-016 | GUI | 下拉 | `EurekaConfigSettings` Mask（compat/mask/dual_projection） | 掩码/双投影模式；resolver 拒绝非法组合 | 黄 | `EurekaConfigSettings.tsx:370-381` | 无 | 无单测 |
| GUI-017 | GUI | 勾选 | `EurekaConfigSettings` eureka.initialized | 标记 eureka 已初始化 | 黄 | `EurekaConfigSettings.tsx:382-392` | 无 | 无单测 |
| GUI-018 | GUI | 按钮 | `EurekaConfigSettings` Apply settings | 写 `.eureka/config/settings.json`（整档应用，无逐键混合）+读回展示生效 | 黄 | `EurekaConfigSettings.tsx:393-427` | 无 | 无 renderer 单测 |
| GUI-019 | GUI | 按钮 | `EurekaConfigSettings` Refresh | 重读 project/global settings + 展示 effective/projection | 黄 | `EurekaConfigSettings.tsx:397-403` | 无 | 无单测 |
| GUI-020 | GUI | 按钮 | `EurekaConfigSettings` Open/Close migration dialog | 开关迁移选择面 | 黄 | `EurekaConfigSettings.tsx:442-461` | 无 | 无单测 |
| GUI-021 | GUI | 勾选 | `EurekaMigrationDialog` 六对标物多选（rules/skills/agents/specs/config/documents） | 选迁移目标；源只读、只记录选择（selection-only, mode=pending） | 黄 | `components/Eureka/EurekaMigrationDialog.tsx:147-162` | 无 | 无 renderer 单测；Confirm 落 migration.json |
| GUI-022 | GUI | 按钮 | `EurekaMigrationDialog` Confirm selection | 产出结构化 MigrationSelection（schema 1.0.0，source_policy=readonly） | 黄 | `EurekaMigrationDialog.tsx:163-175` | 无 | 无单测 |
| GUI-023 | GUI | 按钮 | `EurekaMigrationDialog` Cancel | 关闭对话框不写 | 黄 | `EurekaMigrationDialog.tsx:164` | 无 | 无单测 |
| GUI-024 | GUI | 输入 | `ProkaryonSettings` 模块端口输入（Enter=应用） | 输 1-65535 端口；禁 23333 共享口（报错） | 黄 | `pages/settings/ProkaryonSettings.tsx:137-153` | 无 | F701-a ledger 52/25、STILL_NOT_ELIGIBLE；残差未收口 |
| GUI-025 | GUI | 按钮 | `ProkaryonSettings` Apply | 校验+持久化端口+重载 iframe | 黄 | `ProkaryonSettings.tsx:154-156` | 无 | 同 F701 残差 |
| GUI-026 | GUI | 按钮 | `ProkaryonSettings` Reload | 重载 iframe（未应用则先 apply） | 黄 | `ProkaryonSettings.tsx:157-159` | 无 | 同上 |
| GUI-027 | GUI | 按钮 | `ProkaryonSettings` Open external | 外部浏览器打开 `127.0.0.1:<port>/ui/settings` | 黄 | `ProkaryonSettings.tsx:160-167` | 无 | 同上 |
| GUI-028 | GUI | 嵌入 | `ProkaryonSettings` module7 settings iframe | 内嵌模块7 设置 UI | 黄 | `ProkaryonSettings.tsx:178-195` | 无 | 同 F701 残差（iframe 可达性/端口漂移） |
| GUI-029 | GUI | 品牌 | `EurekaMarkMini` 迷你标记 | eureka 品牌标记（迷你） | 未测 | `components/Eureka/EurekaMarkMini.tsx` | 无 | 无单测；纯视觉 |
| GUI-030 | GUI | 品牌 | 模块12 `BrandMark` 品牌标 | 集群树品牌标视觉 | 未测 | `modules/模块12_集群树可视化/src/view/BrandMark.tsx` | 无 | 无单测 |
| GUI-031 | GUI | 点击 | Sidebar 用户头像 | 打开用户信息编辑 | 未测 | `components/app/Sidebar.tsx:74-78` | 无 | 上游继承；无 eureka 语义 |
| GUI-032 | GUI | 点击 | Sidebar 主题切换图标 | 切主题 | 未测 | `Sidebar.tsx:96` | 无 | 上游继承 |
| GUI-033 | GUI | 点击 | Sidebar minapp 弹层（隐身） | 关闭迷你应用弹层 | 未测 | `Sidebar.tsx:81` | 无 | 上游继承 |
| GUI-034 | GUI | 点击 | Sidebar 导航图标（助手/agents/知识库/MCP/绘画/翻译/设置等） | 切换主导航 | 未测 | `components/app/Sidebar.tsx:108,167` 等 | 无 | 上游继承；agents 图标已退役职责上移 Madoka 开关（f30 U4a） |
| GUI-035 | GUI | 点击 | 顶栏 `LaunchTuiButton`（GUI 一键拉起 TUI，dev-only） | 单击直接拉起新模块16 TUI（人类起源·可裁决） | 未测 | `pages/agents/components/LaunchTuiButton.tsx:53-62`（f42 P1.9） | 无 | f42 新面，无 renderer 单测证据 |
| GUI-036 | GUI | 点击 | 顶栏 `SpawnInstanceButton` 多开入口 + 二次确认 | dev 多开：预览 tag/资源门/种子承载→确认拉起新实例 | 绿 | `pages/agents/components/SpawnInstanceButton.tsx:164-228`；测 `SpawnInstanceButton.f21r4b/f21e4` | 无(136未覆盖) | 资源门/自迭代语义另需 live |

---

## §B Agent 工作区导航 / 侧栏 / 会话（GUI-037..GUI-074）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| GUI-037 | GUI | 点击 | AgentNavbar 收起/展开助手侧栏 | 折叠/展开左侧助手列表 | 绿 | `pages/agents/AgentNavbar.tsx:63-90`；`AgentChatNavbar/AgentContent.tsx:53-66` | 无 | 无 |
| GUI-038 | GUI | 点击 | AgentNavbar `Menu` 打开侧栏抽屉 | 打开 AgentSidePanelDrawer | 绿 | `AgentNavbar.tsx:86-88`；`AgentContent.tsx:74-76` | 无 | 无 |
| GUI-039 | GUI | 弹窗 | AgentNavbar 搜索 `SearchPopup.show()` | 全局会话/消息搜索弹窗 | 未测 | `AgentNavbar.tsx:114-118` | 无 | 上游继承；无 eureka 语义 |
| GUI-040 | GUI | 点击 | AgentNavbar 自适应宽度（narrowMode 切换） | 切窄/宽布局（先 modelGenerating 守卫） | 未测 | `AgentNavbar.tsx:47-50,119-123` | 无 | 上游继承 |
| GUI-041 | GUI | 点击 | AgentNavbar 话题侧栏显隐 | topicPosition=right 时显/隐话题栏 | 未测 | `AgentNavbar.tsx:124-137` | 无 | 上游继承 |
| GUI-042 | GUI | 点击 | AgentContent Agent 标签 | 打开 AgentSettingsPopup | 绿 | `AgentContent.tsx:83-90` | 无 | 无 |
| GUI-043 | GUI | 点击 | AgentContent Session 标签 | 打开 SessionSettingsPopup | 绿 | `AgentContent.tsx:98-107` | 无 | 无 |
| GUI-044 | GUI | 点击 | AgentContent 模型选择按钮 | 打开模型选择并同步 agent+session 模型 | 绿 | `AgentContent.tsx:112-118`；`SelectAgentBaseModelButton.tsx:87` | 无 | 无 |
| GUI-045 | GUI | 展示/点击 | AgentContent Workspace Meta | 显示工作区路径信息 | 未测 | `AgentContent.tsx:124`；`SessionWorkspaceMeta.tsx:74-87` | 无 | 部分点击语义未核 |
| GUI-046 | GUI | 点击 | AgentContent 外部编辑器打开 | 用选中编辑器打开工作区 | 未测 | `OpenExternalAppButton.tsx:78` | 无 | 上游继承 |
| GUI-047 | GUI | 点击 | AgentContent Tools 设置按钮 | 打开设置 | 未测 | `AgentChatNavbar/Tools/SettingsButton.tsx:15` | 无 | 上游继承 |
| GUI-048 | GUI | 点击 | 顶栏 `InstanceBadge` 实例徽标 | 常驻展示 常规/多开/自迭代 tag（dev-only） | 绿 | `pages/agents/components/InstanceBadge.tsx:129`；测 `InstanceBadge.f21r8` | 无 | 无 |
| GUI-049 | GUI | 点击 | 顶栏 `HsgEntry`（Homura-s-gun 星座入口） | madokaEnabled 门控；打开星座面板；打开锚点文档交 IDE 面板 jump | 黄 | `components/HsgEntry.tsx:22-45`；测 `HsgEntry.h13b` | 无 | HSG 人类签收未发生（program 未闭合） |
| GUI-050 | GUI | 点击 | 顶栏 `ClusterTreeEntry` 集群树入口 | 点击开关集群树面板；运行呼吸态 | 绿 | `pages/agents/components/ClusterTreeTrigger.tsx:159-200`；测 `ClusterTreeTrigger.*` | case25/case56(委派树) | 无 |
| GUI-051 | GUI | 挂载 | `BlackboxCornerMount` 黑盒生命链 | 顶栏角挂载黑盒生命链/启动演出 | 未测 | `AgentNavbar.tsx:113`；`blackboxHost.ts` | 无 | 无 renderer 单测定位 |
| GUI-052 | GUI | 点击 | 委派会话返回按钮 | 从子会话返回父会话 | 未测 | `AgentChat.tsx:1245`（BackButton onClick=onBack） | case25/case26 | 无 |
| GUI-053 | GUI | 点击 | 委派会话停止按钮 | 停止运行中的子会话 | 未测 | `AgentChat.tsx:1272`（onClick=onStop） | case25/case35-37 | 与 termination 语义需对齐（模块12 终止主出口） |
| GUI-054 | GUI | 点击 | 顶栏隐藏 `SelfIterationTrigger` | 自迭代触发（隐藏按钮，靠 tooltip 诱导） | 绿 | `SelfIterationTrigger.tsx:140-199`；测 `SelfIterationTrigger.f21e5` | 无 | 供后续 live |
| GUI-055 | GUI | 弹窗 | SelfIteration 二次确认 ignite/spare | 确认自迭代点火 / 取消 | 绿 | `SelfIterationTrigger.tsx:181-199`；同上 | 无 | 无 |
| GUI-056 | GUI | 按钮 | `ConnectionRecoveryBar` 重试 | 断连恢复：retry 重连 | 绿 | `ConnectionRecoveryBar.tsx:75-80`；测 `ConnectionRecoveryBar.f17r5b4b5` | case? (F17 断连) | 无 |
| GUI-057 | GUI | 按钮 | `ConnectionRecoveryBar` 停止 | 断连恢复：stop 终止 | 绿 | `ConnectionRecoveryBar.tsx:82-85`；同上 | 无 | 无 |
| GUI-058 | GUI | 点击 | `AgentSidePanelDrawer.show()` + 新增 Agent | 抽屉展示/打开 agent 列表 + 新增 | 绿 | `AgentSidePanel.tsx:179-191`；`Agents.tsx:63`；测 `AgentSidePanel.f18a7` | 无 | 无 |
| GUI-059 | GUI | 点击 | `AgentItem` 主体 / 菜单 | 选中 agent / 打开项菜单 | 绿 | `AgentItem.tsx:76-89` | 无 | 无 |
| GUI-060 | GUI | 列表 | Sessions 显式刷新 `reload` | 重新校验/加载会话列表 | 绿 | `Sessions.tsx:528`；测 `Sessions.*` | 无 | 无 |
| GUI-061 | GUI | 点击 | Sessions 新建默认会话 `createDefaultSession` | 新建并选中默认会话 | 绿 | `Sessions.tsx:551`；测 `Sessions.*` | 无 | 无 |
| GUI-062 | GUI | 点击 | Sessions 加载更多 / 已全部加载 | 分页加载历史会话 | 绿 | `Sessions.tsx:560-573`；测 `Sessions.paging` | 无 | 无 |
| GUI-063 | GUI | 点击 | Sessions 委派区折叠开关 | 折叠/展开委派子会话区 | 绿 | `Sessions.tsx:657-658`；测 `Sessions.f20b3delegationArea` | case25 | 无 |
| GUI-064 | GUI | 点击 | Sessions 委派条目打开 | 打开委派子会话 | 绿 | `Sessions.tsx:756`；测 `Sessions.delegatedFamily` | case25/case56 | 无 |
| GUI-065 | GUI | 点击 | SessionItem 主体 | 打开会话 | 绿 | `SessionItem.tsx:203`；测 `SessionItem.archived` | 无 | 无 |
| GUI-066 | GUI | 菜单 | SessionItem 菜单 / 归档徽标 | 打开项菜单 / 显示已归档 | 绿 | `SessionItem.tsx:70,242-245`；测 `Sessions.archived` | 无 | 无 |
| GUI-067 | GUI | 点击 | `AgentEmpty` 新增 Agent | 空态引导新增 | 绿 | `status/AgentEmpty.tsx:33` | 无 | 无 |
| GUI-068 | GUI | 按钮 | `AgentServerStopped/Disabled` 启动 API 服务 | 启动核 API server / 跳设置 | 未测 | `status/AgentServerStopped.tsx:27-30`；`AgentServerDisabled.tsx:27-30` | 无 | 无单测 |
| GUI-069 | GUI | 剧本 | 新会话→发消息 端到端 | 选 agent→建会→输入→发送→流式回复落地可见 | 绿 | F1 21/21 live（`test_reports/f702` f1fix full21）；`AgentChat`+`AgentSessionMessages` | case1/case2/case3 | 渲染缺口 B5/G20 已修（修在面-B） |
| GUI-070 | GUI | 剧本 | 档位切换链 | 输入栏档位按钮→桥 applyTier→模块7 映射→U3 策略 | 绿 | `permissionModeTool.tsx:84-88`；测 tier | 无 | 桥侧 mode_switch 审计另计（U0） |
| GUI-071 | GUI | 剧本 | 委派钻取链 | 父会话→委派块→子会话详情→返回 | 绿 | `DelegationDrilldownE2E.test.tsx` | case25/case26/case56 | 无 |
| GUI-072 | GUI | 剧本 | 断连恢复链 | 断连→恢复条出现→重试/停止 | 绿 | `ConnectionRecoveryBar.f17r5b4b5` | 无 | 无 |
| GUI-073 | GUI | 剧本 | 多开拉起链 | 顶栏多开→确认→新实例 tag | 绿 | `SpawnInstanceButton.f21e4` | 无 | 资源门 live 另计 |
| GUI-074 | GUI | 点击 | 顶栏搜索图标（窄屏隐藏） | 打开搜索 | 未测 | `AgentNavbar.tsx:115` | 无 | 上游继承 |

---

## §C 消息 / 工具 / 权限 / 请示 / 裁决（GUI-075..GUI-112）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| GUI-075 | GUI | 输入 | `AgentSessionInputbar` 输入框（soul/eureka placeholder） | 依模式显示占位；输入提示词 | 绿 | `AgentSessionInputbar.tsx:614-624`；测 `AgentSessionInputbar.r17j1` | case1 | 无 |
| GUI-076 | GUI | 按钮 | 输入栏 发送 | 提交提示词到核，流式回复 | 绿 | 输入栏发送（ChatInput 集成）；测 r17j1 | case1/case2 | 无 |
| GUI-077 | GUI | 按钮 | 输入栏 停止/Abort | 中断当前回合（canAbort） | 绿 | 测 `AgentSessionInputbar.d4canAbort` | case35-37 | 无 |
| GUI-078 | GUI | 菜单 | 输入栏 slash 命令菜单 | 列出/slash 选择命令 | 未测 | `AgentSessionInputbar.tsx:263-280` | 无 | 上游继承 |
| GUI-079 | GUI | 菜单 | 输入栏 附件/资源/MCP 工具/思考/新话题等 tools | 见 §F 输入栏工具族 | 未测 | `pages/home/Inputbar/tools/*.tsx` | 无 | 上游继承（permissionModeTool 除外，见 GUI-004） |
| GUI-080 | GUI | 按钮 | `AgentSessionMessages` 历史不可用横幅 重试 | 历史加载失败→重试 | 绿 | `AgentSessionMessages.tsx:1060-1066`；测 `historyPaging` | 无 | 无 |
| GUI-081 | GUI | 折叠 | `AgentSessionMessages` 展开/收起块 | 展开 ENTRY 等块 | 绿 | `AgentSessionMessages.tsx:1217`；测 `r15e/r14e` | 无 | 无 |
| GUI-082 | GUI | 菜单 | MessageMenubar 复制 | 复制消息 | 未测 | `MessageMenubar.tsx:394` | 无 | 上游继承 |
| GUI-083 | GUI | 菜单 | MessageMenubar 重新生成 | 重发上一条 | 未测 | `MessageMenubar.tsx`（regenerate） | case2 | 无 |
| GUI-084 | GUI | 菜单 | MessageMenubar 新分支 | 从消息建分支 | 未测 | `MessageMenubar.tsx:402,631` | 无 | 无 |
| GUI-085 | GUI | 菜单 | MessageMenubar 多选 | 进入消息多选 | 未测 | `MessageMenubar.tsx:637` | 无 | 无 |
| GUI-086 | GUI | 菜单 | MessageMenubar 保存到文件/知识库 | 导出到文件/知识库 | 未测 | `MessageMenubar.tsx:645-658` | 无 | 上游继承 |
| GUI-087 | GUI | 菜单 | MessageMenubar 导出（图/plain/md/word/notion） | 多格式导出 | 未测 | `MessageMenubar.tsx:667-719` | 无 | 上游继承 |
| GUI-088 | GUI | 卡片 | `ToolPermissionRequestCard` 运行/取消 | 工具待审批：运行=confirm，取消=cancel | 绿 | `ToolPermissionRequestCard.tsx:80-92`；`useAgentToolApproval`；测 `MessageTool/MessageAgentTools` | case18/case19 | 无 |
| GUI-089 | GUI | 下拉 | `ToolApprovalActions` 自动批准菜单 | autoApprove 一键放行同类工具 | 绿 | `ToolApprovalActions.tsx:90-115` | case19 | 无 |
| GUI-090 | GUI | 单选/勾选 | `AskUserQuestionCard` 选项（radio/checkbox）+ Other 自定义输入 | 单选/多选/自定义文本作答 | 绿 | `AskUserQuestionCard.tsx:106-151,248-256`；测 `AskUserQuestionCard.v7d` | case18 | 无 |
| GUI-091 | GUI | 按钮 | `AskUserQuestionCard` 上一题/下一题 | 多题导航 | 绿 | `AskUserQuestionCard.tsx:52-68,531-557` | case18 | 无 |
| GUI-092 | GUI | 按钮 | `AskUserQuestionCard` 提交 | 组装答案→respondToPermission(allow)→回核 | 绿 | `AskUserQuestionCard.tsx:378-528`；测 e5b3 | case18/case20 | 无 |
| GUI-093 | GUI | 按钮 | `AskUserQuestionCard` 拒绝（核原生 question） | reject→回核让 agent 继续（user dismissed） | 绿 | `AskUserQuestionCard.tsx:457-500,598-608`；测 `KernelQuestionCard.e5b3` | case21 | 无 |
| GUI-094 | GUI | 按钮 | `AskUserQuestionCard` 稍后处理 | 本地折叠待答、核侧保持挂起、可再展开 | 绿 | `AskUserQuestionCard.tsx:502-516,609-616`；测 e5b3 | case18 | 无 |
| GUI-095 | GUI | 单选 | `U6QuestionCard` 选项选择（含 impact/risk） | 治理请示卡单选，展示影响/风险 | 绿 | `u6/U6QuestionCard.tsx:130-160`；测 `U6QuestionCard.test` | case18/case20 | 无 |
| GUI-096 | GUI | 输入 | `U6QuestionCard` 备注输入 | 选填人类备注 | 绿 | `U6QuestionCard.tsx:172-175`；测 `U6CommentPassthrough.e5b1` | case20 | 无 |
| GUI-097 | GUI | 按钮 | `U6QuestionCard` 提交裁决 | 提交治理裁决（advisory/contract/anchor 类） | 绿 | `U6QuestionCard.tsx:192-198`；测 `U6QuestionCard.test` | case20/case23 | 无 |
| GUI-098 | GUI | 芯片 | `U6SignalPresenter` awaiting-human 计数 chip | 显示等待人类的治理项数；点击展开裁决中心 | 绿 | `u6/U6SignalPresenter.tsx:137-146`；测 `U6SignalPresenter.test` | case18 | 无 |
| GUI-099 | GUI | 芯片 | `U6SignalPresenter` governance-status + dismiss | 显示最新治理状态；可 dismiss | 绿 | `U6SignalPresenter.tsx:155-165`；测同 | case20 | 无 |
| GUI-100 | GUI | 面 | `U6AdjudicationCenter` 裁决中心 | 集中裁决/忽略/恢复治理示意 | 绿 | `u6/U6AdjudicationCenter.tsx`；测 `U6AdjudicationCenter/U6AdjudicationIgnore` | case20 | 无 |
| GUI-101 | GUI | 横幅 | `AwaitingElsewhereBanner` | 提示别处有待决/可跳转 | 绿 | `u6/AwaitingElsewhereBanner.tsx`；测 `useU6Awaiting*` | case18 | 无 |
| GUI-102 | GUI | 卡片 | `TaskTool` 委派块（子代理块） | 呈现 task 委派：子会话/状态/治理族视觉 | 绿 | `MessageAgentTools/TaskTool.tsx`；测 `SubagentBlock/Sb6PresentationBatch` | case25/case56 | 无 |
| GUI-103 | GUI | 卡片 | `BashTool`/`BashOutputTool` 终端输出 | 呈现 bash 调用与输出 | 绿 | `MessageAgentTools/BashTool.tsx`、`BashOutputTool.tsx`；测 `MessageTool` | case3 | 无 |
| GUI-104 | GUI | 卡片 | `EditTool`/`WriteTool`/`MultiEditTool` diff 渲染 + `DiffStyleToggle` | 呈现编辑/写入 diff，切换 diff 风格 | 绿 | `MessageAgentTools/EditTool/WriteTool/MultiEditTool/DiffStyleToggle.tsx` | case11/case12 | 无 |
| GUI-105 | GUI | 卡片 | `ReadTool`/`GrepTool`/`GlobTool`/`SearchTool` | 呈现读/搜索工具调用 | 绿 | `MessageAgentTools/ReadTool/GrepTool/GlobTool/SearchTool.tsx`；测 `MessageTool` | case3/case4 | 无 |
| GUI-106 | GUI | 点击 | `ClickableFilePath` | 点击文件路径→在 IDE 面板打开/jump 引用 | 绿 | `MessageAgentTools/ClickableFilePath.tsx`；测 `ClickableFilePath.test` | case38-49 | 无 |
| GUI-107 | GUI | 卡片 | `SkillTool` 技能调用卡 | 呈现 skill 调用 | 未测 | `MessageAgentTools/SkillTool.tsx` | 无 | 无专门单测 |
| GUI-108 | GUI | 卡片 | `WebFetchTool`/`WebSearchTool` | 呈现网取/网搜 | 绿 | `MessageAgentTools/WebFetchTool/WebSearchTool.tsx`；测 `MessageTool` | case13 | 无 |
| GUI-109 | GUI | 卡片 | `UnknownToolRenderer` | 未知工具兜底渲染 | 未测 | `MessageAgentTools/UnknownToolRenderer.tsx` | 无 | 无单测 |
| GUI-110 | GUI | 剧本 | EC-7 请示闭环（L3 选卡→裁决→回传） | 治理请示卡选卡→提交→U1 落账→agent 继续 | 绿 | `U6QuestionCard`+`governance_submit` 通路；测 U6 系列 | case18/case20/case21 | 人类活测签收另计 |
| GUI-111 | GUI | 点击 | `MessageSelect` 消息选择框 | 选中消息区域 | 未测 | `pages/home/Messages/MessageSelect.tsx` | 无 | 上游继承 |
| GUI-112 | GUI | 点击 | `SelectionBox` 选区操作 | 选中文本操作 | 未测 | `pages/home/Messages/SelectionBox.tsx` | 无 | 上游继承 |

---

## §D 模块8 · IDE 协同面板（GUI-113..GUI-142）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| GUI-113 | GUI | 点击 | `IdePanelDock` 面板开关 `ide-panel-toggle` | 展开/收起 IDE 面板 | 绿 | `modules/模块8_IDE协同面/src/IdePanelDock.tsx:67-70`；测 `e2DefaultFace`/`idePanelStore.test` | case38-49/CS-18 | 无 |
| GUI-114 | GUI | 点击 | `IdePanelDock` 宽度档循环 | 切换面板宽度档（多档循环） | 绿 | `IdePanelDock.tsx:75-79` | case38-49 | 无 |
| GUI-115 | GUI | 点击 | `IdePanel` 关闭/收起 | 收起面板 | 绿 | `IdePanel.tsx:1044` | 同上 | 无 |
| GUI-116 | GUI | 按钮 | `IdePanel` 会话 diff | 计算并展示本会话改动清单 | 绿 | `IdePanel.tsx:1055`；测 `m3bDiffCognition/r12a` | case38-49 | 无 |
| GUI-117 | GUI | 面板 | `IdePanel` diff 清单 关闭/round 分组/合并 | 关闭清单；按轮分组折叠；整轮合并 | 绿 | `IdePanel.tsx:1082-1153`；测 `r11gc2*` | case38-49 | 无 |
| GUI-118 | GUI | 按钮 | `IdePanel` diff 折叠 / 最大化 | 折叠或最大化 diff 区 | 绿 | `IdePanel.tsx:1209-1221`；测 `m4aDiffMaximize` | case38-49 | 无 |
| GUI-119 | GUI | 点击 | `IdeEditorPane` 引用选区（quote selection） | 把选区引用进对话 | 绿 | `IdeEditorPane.tsx:285`；测 `refChip.test` | case38-49 | 无 |
| GUI-120 | GUI | 按钮 | `IdeEditorPane` 保存 | 保存编辑内容（dirty 全保存） | 绿 | `IdeEditorPane.tsx:291`；测 `e7SaveAllDirty` | case11/case12 | 无 |
| GUI-121 | GUI | 按钮 | `IdeEditorPane` 预览切换 | 原文↔渲染 Markdown 预览 | 绿 | `IdeEditorPane.tsx:316-320`；测 `e1MarkdownPreview` | 无 | 无 |
| GUI-122 | GUI | 按钮 | `IdeEditorPane` 最大化/还原 | 切换最大化编辑器 | 绿 | `IdeEditorPane.tsx:328-332`；测 `m4aDiffMaximize` | 无 | 无 |
| GUI-123 | GUI | 按钮 | `IdeEditorPane` 加载失败重试（monaco） | 重载 monaco | 绿 | `IdeEditorPane.tsx:346-350`；测 `monacoLoader.test` | 无 | 无 |
| GUI-124 | GUI | 点击 | `IdeFileTree` 根选择 | 切换活动 root | 绿 | `IdeFileTree.tsx:541-544`；测 `r8AddRootAvailability` | 无 | 无 |
| GUI-125 | GUI | 弹窗 | `IdeFileTree` 添加 root / 浏览 | 输入/浏览添加工作区 root | 绿 | `IdeFileTree.tsx:622-662`；测 `e49/e48/r8` | 无 | 无 |
| GUI-126 | GUI | 横幅 | `IdeFileTree` outside 揭示挂载 | 揭示目录树外文件→挂载 | 绿 | `IdeFileTree.tsx:669-676`；测 `e25RevealMatrix/e21Reveal` | 无 | 无 |
| GUI-127 | GUI | 横幅 | `IdeFileTree` 降级/错误横幅 重试 | 树降级/错误→重试 | 绿 | `IdeFileTree.tsx:686-704` | 无 | 无 |
| GUI-128 | GUI | 输入 | `IdeSearchBar` 搜索输入 + 命中跳转 | 输入检索；点击命中→编辑器 jump | 绿 | `IdeSearchBar.tsx:214-254,122-132`；测 `f21R6SearchBar/f21M3/r11gc1` | 无 | 无 |
| GUI-129 | GUI | 标签 | `IdeTerminalTabs` 终端标签 选择/关闭 | 切换/关闭终端标签（单行） | 绿 | `IdeTerminalTabs.tsx`；测 `b1TerminalTabs/r11TerminalTabsSingleRow` | 无 | 无 |
| GUI-130 | GUI | 按钮 | `IdePanel` 终端折叠 / 最大化 | 折叠/最大化终端区 | 绿 | `IdePanel.tsx:1258-1289`；测 `r1aTerminalFold` | 无 | 无 |
| GUI-131 | GUI | 按钮 | `IdePanel` 新建人类终端 | 拉起人类终端 | 绿 | `IdePanel.tsx:1274-1283`；测 `m4bHumanTerminal` | 无 | 无 |
| GUI-132 | GUI | 按钮 | `IdeDiffView` 上一处/下一处差异 | diff 内跳转差异点 | 绿 | `IdeDiffView.tsx:254-271`；测 `m3bDiffCognition` | 无 | 无 |
| GUI-133 | GUI | 按钮 | `IdeDiffRoundView` 退出整轮 | 返回单文件 diff 模式 | 绿 | `IdeDiffRoundView.tsx:60-63`；测 `r11gc2RoundNav` | 无 | 无 |
| GUI-134 | GUI | 芯片 | `IdeStatusBar` 治理状态 chip | 显示最新治理状态 | 绿 | `IdeStatusBar.tsx:88`；测 `govVisual` | case20 | 无 |
| GUI-135 | GUI | 点击 | `IdeStatusBar` awaiting-human（打开面板） | 有待人类项→点击开面板 | 绿 | `IdeStatusBar.tsx:95-97` | case18 | 无 |
| GUI-136 | GUI | 展示 | `IdeStatusBar` watcher 健康 | 展示 watcher 健康时间线 | 绿 | `IdeStatusBar.tsx:108`；测 `watcherHealthTimeline` | 无 | 无 |
| GUI-137 | GUI | 徽标 | `IdeGateBadge` 门控徽标 | 展示门控状态（未知/已知） | 绿 | `IdeGateBadge.tsx:61-82`；测 `r5GateBadge/r9GatePos` | 无 | 无 |
| GUI-138 | GUI | 点击 | `RefChipsBar` 引用芯片 移除 | 移除单个引用 chip | 绿 | `RefChipsBar.tsx:88-92`；测 `refChip.test` | 无 | 无 |
| GUI-139 | GUI | 展示 | `IdeHumanTerminal` 已退出徽标 | 人类终端退出标记 | 绿 | `IdeHumanTerminal.tsx:113-115`；测 `m4bHumanTerminal` | 无 | 无 |
| GUI-140 | GUI | 剧本 | 聊天点击文件→IDE 打开→编辑→保存→diff | 文件引用→IDE 跳转→编辑→保存→diff 反映 | 绿 | `ClickableFilePath`+`IdeEditorPane`+`IdeDiff*`；测 e7/e1/m3b | case38-49 | 无 |
| GUI-141 | GUI | 剧本 | 终端 scope/人类终端 | 新建终端/切换 scope/退出 | 绿 | `IdeTerminal`+`IdeTerminalTabs`+`IdeHumanTerminal`；测 `w3TerminalScope/m4b` | 无 | 无 |
| GUI-142 | GUI | 点击 | `IdePanel` diff 行 条目点击 | 点击 diff 清单条目切到对应文件/整轮 | 绿 | `IdePanel.tsx:890-893`；测 `r12aSessionDiffTreeStability` | 无 | 无 |

---

## §E 模块12 · 集群树 / 终止 / 详情 / 归档（GUI-143..GUI-176）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| GUI-143 | GUI | 点击 | 集群树 trigger 开/关面板 | 开关集群树面板；active 呼吸 | 绿 | `ClusterTreeTrigger.tsx:159-200`；测 `ClusterTreeTrigger.*` | case25/case56 | 无 |
| GUI-144 | GUI | 按钮 | 集群树面板 关闭 | 关闭面板 | 绿 | `ClusterTreeTrigger.tsx:530-532` | 无 | 无 |
| GUI-145 | GUI | 按钮 | 集群树 guard 重试/关闭 | 渲染 guard 错误→重试/关闭 | 绿 | `ClusterTreeTrigger.tsx:620-623` | 无 | 无 |
| GUI-146 | GUI | 点击 | 集群树节点 激活 | 点节点→选中/打开详情 | 绿 | `ClusterTreeCanvas.tsx:443-445`；`ClusterTreeNode.tsx:203`；测 `nodeHitArea`/`r15NodeStates` | case25 | 无 |
| GUI-147 | GUI | 按钮 | 节点 终止按钮（当前及其下级） | 点终止→打开确认弹窗（不可终止则禁用） | 绿 | `ClusterTreeNode.tsx:233-249`；测 `R2TerminationAtomic` | case35-37(停止语义) | 无 |
| GUI-148 | GUI | 下拉 | 终止弹窗 预设原因选择 | 选预设终止原因 | 绿 | `TerminationModal.tsx:161`；测 `f39TerminationModal` | 无 | 无 |
| GUI-149 | GUI | 输入 | 终止弹窗 补充说明（必填/可选，≤120 字） | 输入/校验终止原因备注 | 绿 | `TerminationModal.tsx:170-175` | 无 | 无 |
| GUI-150 | GUI | 按钮 | 终止弹窗 确认 | 确认终止→真实下序 | 绿 | `TerminationModal.tsx:208`；测 `f39TerminationModal/R2TerminationAtomic` | case35-37 | 无 |
| GUI-151 | GUI | 按钮 | 终止弹窗 取消 | 取消终止 | 绿 | `TerminationModal.tsx:216` | 无 | 无 |
| GUI-152 | GUI | 抽屉 | `ReceiptDrawer` 终止回执 关闭 | 查看终止回执；关闭（Esc） | 绿 | `ReceiptDrawer.tsx:166-190`；测 `f39ReceiptDrawer/ReceiptAutoDismiss` | 无 | 无 |
| GUI-153 | GUI | 按钮 | `NodeActionPanel` 打开回执 | 打开终止回执抽屉 | 绿 | `NodeActionPanel.tsx:282-284`；测 `f39NodeActionPanel` | 无 | 无 |
| GUI-154 | GUI | 点击 | `NodeDetailCard` 关闭（Esc） | 关闭节点详情卡 | 绿 | `NodeDetailCard.tsx:443-445`；测 `nodeDetailCardMemo/R2C1DetailSafe` | 无 | 无 |
| GUI-155 | GUI | 按钮 | `NodeDetailCard` 跳转会话 | 跳到该子会话 | 绿 | `NodeDetailCard.tsx:408,570,593`；测 `R4CardJump` | case25 | 无 |
| GUI-156 | GUI | 按钮 | `NodeDetailCard` 终止 | 打开终止流程 | 绿 | `NodeDetailCard.tsx:418,581` | case35-37 | 无 |
| GUI-157 | GUI | 按钮 | `NodeDetailCard` 详情（任务/汇报全文） | 打开 review drawer | 绿 | `NodeDetailCard.tsx:558-559`；测 `R5bChrome` | 无 | 无 |
| GUI-158 | GUI | 抽屉 | `ClusterTreeReviewDrawer` 展开/关闭（Esc） | 展开详情、关闭 | 绿 | `ClusterTreeReviewDrawer.tsx:165,222`；测 `ReviewDrawerOverflow` | 无 | 无 |
| GUI-159 | GUI | 标签 | HUD 顶部 场景 当前回合 | 切到当前回合集群树 | 绿 | `ClusterTreeHudTopBar.tsx:67-75`；测 `R4Hud` | 无 | 无 |
| GUI-160 | GUI | 标签 | HUD 顶部 场景 回合归档 | 切到回合归档（只读） | 绿 | `ClusterTreeHudTopBar.tsx:84-85`；测 `archiveGrouping.r9` | 无 | 无 |
| GUI-161 | GUI | 展示 | HUD 顶部 回合元（起始/耗时/工时/工具数） | 展示回合统计 | 绿 | `ClusterTreeHudTopBar.tsx:111-126`；测 `ClusterTreeTurnMeta/turnTimelineWorkTime` | 无 | 无 |
| GUI-162 | GUI | 按钮 | HUD 顶部 全屏切换 | 紧凑浮窗↔全屏 | 绿 | `ClusterTreeHudTopBar.tsx:135-136`；测 `R4CameraLayout` | 无 | 无 |
| GUI-163 | GUI | 点击 | HUD 底部 状态桶筛选 | 按状态桶（成功/失败/运行…）筛选 | 绿 | `ClusterTreeHudBottomBar.tsx:113-114`；测 `R15NodeStates` | 无 | 无 |
| GUI-164 | GUI | 按钮 | HUD 底部 回到当前回合 | 场景回到 current | 绿 | `ClusterTreeHudBottomBar.tsx:176-177` | 无 | 无 |
| GUI-165 | GUI | 芯片 | HUD 底部 治理成员 chip 开合 dock | 展开/收起治理 dock | 绿 | `ClusterTreeHudBottomBar.tsx:199-200`；测 `R3GovernanceGroup` | case22/23/24 | 无 |
| GUI-166 | GUI | 按钮 | HUD 底部 缩小/放大/适配全图 | 相机缩放/适配 | 绿 | `ClusterTreeHudBottomBar.tsx:215-221`；测 `R4CameraLayout` | 无 | 无 |
| GUI-167 | GUI | 点击 | `GovernanceDock` 治理成员 详情 | 查看治理子会话详情 | 绿 | `GovernanceDock.tsx:131-132`；测 `R5GovernanceActions` | case22/23/24 | 无 |
| GUI-168 | GUI | 点击 | `GovernanceDock` 治理成员 跳转 | 跳到治理子会话 | 绿 | `GovernanceDock.tsx:143-144` | case22/23/24 | 无 |
| GUI-169 | GUI | 点击 | `GovernanceDock` 治理成员 终止 | 终止治理子会话 | 绿 | `GovernanceDock.tsx:156-157` | case22/23/24 | 无 |
| GUI-170 | GUI | 点击 | `ClusterTreeArchive` 回合 origin 展开/选中 | 展开/选中归档回合 | 绿 | `ClusterTreeArchive.tsx:590-620`；测 `archiveGrouping.r9` | 无 | 无 |
| GUI-171 | GUI | 按钮 | `ClusterTreeArchive` 只读回放该回合 | 在舞台回放归档回合 | 绿 | `ClusterTreeArchive.tsx:602-603`；测 `ClusterTreeReplay.r5b2` | no | 无 |
| GUI-172 | GUI | 按钮 | `ClusterTreeIso` 回放返回列表 | 退出回放回归档列表 | 绿 | `ClusterTreeIso.tsx:546-547` | 无 | 无 |
| GUI-173 | GUI | 悬停 | `ClusterIntentGhost` 意图幽灵悬停 | 悬停显示意图 ghost | 绿 | `intentGhosts.ts`/`ClusterIntentGhost.tsx`；测 `ghostHover.r9` | 无 | 无 |
| GUI-174 | GUI | 拖拽 | 集群树相机拖拽/平移（drag guard） | 拖动画布平移相机（防误拖节点） | 绿 | `ClusterTreeCanvas.tsx`；测 `ClusterTreeDragGuard.r5b2/R4CameraLayout` | 无 | 无 |
| GUI-175 | GUI | 剧本 | 委派全生命树呈现 | 根→分支→叶多层树 + 状态/终态 + 归档 | 绿 | 模块12 全族；测 `clusterTree/clusterIso/r15NodeStates` | case25/case56/case57-59 | D7 BFS 截断已修（过程 PASS，点级未闭合） |
| GUI-176 | GUI | 剧本 | 终止语义闭环 | 终止→确认→回执（缺失记录则未知态）→真终态 | 绿 | `TerminationModal`+`ReceiptDrawer`+`preTerminationOverlay`；测 `f39*`/`preTermination*` | case35-37 | 终止归因人类签收（f34）已 program 闭合 |

---

## §F 上游 Cherry 通用基线（继承，非 eureka 语义；无 136 映射）

> 以下为 **Cherry 1.9 继承面**，不承担 eureka 治理语义；状态统一「未测（本基线未纳入 eureka 验证）」、映射「无（136未覆盖）」。**族→代表组件**清单（可复核，非逐按钮）：

| 族 | 代表组件/路径 | 状态 | 备注 |
|---|---|---|---|
| 助手列表/标签/预设 | `pages/home/Tabs/{AssistantsTab,TopicsTab,components/*}` | 未测 | 上游继承 |
| 话题管理（新建/改名/删除/归档） | `pages/home/Tabs/components/TopicManageMode.tsx`、`NewTopicButton.tsx` | 未测 | 上游继承 |
| 输入栏工具族 | `pages/home/Inputbar/tools/{attachment,slashCommands,mcpTools,thinking,newContext,newTopic,mentionModels,knowledgeBase,generateImage,webSearch,urlContext,quickPhrases,resource,clearTopic,createSession,toggleExpand}.tsx` | 未测 | 仅 `permissionModeTool` 属 eureka（GUI-004） |
| 设置页（供应商/MCP/模型/搜索/翻译/记忆/快捷/选择助手等） | `pages/settings/**`（EurekaConfigSettings/ProkaryonSettings 已单列 §A） | 未测 | 上游继承，约 30+ 子页 |
| 消息渲染（图片/视频/翻译/引用/大纲/token） | `pages/home/Messages/{MessageImage,MessageVideo,MessageTranslate,CitationsList,MessageOutline,MessageTokens}.tsx` | 未测 | 上游继承 |
| 多窗口（迷你主窗/翻译/选区工具栏&动作） | `windows/{mini,selection}/**` | 未测 | 上游继承 |
| Agent 设置弹窗（权限模式/模型/灵魂模式） | `pages/settings/AgentSettings/components/{PermissionModeSettings,SoulModeSetting,ModelSetting}.tsx` | 未测 | `PermissionModeSettings` 有测；与档位联动见 GUI-006 |
| 弹窗/搜索/选择器 | `components/Popups/**`、`components/**Search/Popups` | 未测 | 上游继承 |

---

## §G 状态分布 / 136 映射 / 缺口 Top 10

### G.1 统计（本表可复核；见同目录 `sem_GUI_stats.json` 复算）
- 条目总数：**176**（§A 36 + §B 38 + §C 38 + §D 30 + §E 34）
- 状态分布：见 `sem_GUI_stats.json`（由本表机器复算；绿/黄/红/未实现/未测）。
- 映射到 136 的条数：见 `sem_GUI_stats.json`（按「与136案映射」列非 `无` 计数）。
- 说明：§F 上游基线条目**未计入** 176 主表（分组声明，非逐按钮 eureka 语义）。

### G.2 关键缺口 Top 10（一句话/条）
1. **上游 Cherry 通用面未逐按钮纳入**：§F 仅族级清单；是否纳入「全按钮」需统一中层裁决（本叶判定其非 eureka 语义，不阻塞 136 差距）。
2. **EurekaConfigSettings 整组无 renderer 单测**：工程根/global root/scope/migration/mask/initialized/apply/refresh 全 `黄`，仅 f29 通道B 佐证。
3. **EurekaProbeButton 头注释过期（写「未挂载」但已在设置页挂载）**：需订正注释，防后续误判为未落地。
4. **ProkaryonSettings（F701）残差未收口**：ledger 52/25、STILL_NOT_ELIGIBLE；iframe/端口漂移可达性未闭环。
5. **HSG（Homura-s-gun）人类签收未发生**：GUI-049 有测但 program 未闭合。
6. **委派会话内「停止」（GUI-053）与模块12「终止」（GUI-147/150）双出口语义未对齐**：停止是回合中断还是子会话终态？需统一归因（f34 已登记终止归因）。
7. **档位绕过语义可见性**：GUI-006 非贤者强制 `bypassPermissions`，用户是否明确可见/可解释（EC-6）未证。
8. **MessageMenubar 导出/保存/分支族全上游未测**：若属 eureka 会话可见功能，需补 UI 形态验证。
9. **SkillTool/UnknownToolRenderer 无专门单测**：工具渲染兜底路径缺覆盖。
10. **D6/D7/D8 渲染核心点级未闭合（过程 PASS）**：集群树/收敛哨兵/终态消解点级 `未闭合`，影响 GUI 侧 F1/H1/H2 之外的可测门；需独立复核 + 人类终裁。

### G.3 三值/四值提示（不自称面闭合）
- 本文件为**枚举交付**，非闭合声明。状态 `绿` 仅代表「实现+有可定位单测证据」，不代表人类活测签收。
- 建议：由独立方对本表状态/136 映射做盲复核（元纪律：自产枚举不自我确认）。

---

## 三段交接
- **(1) 工程过程**：读组级契约 → 枚举源（Madoka/f26/f30 模式与档位、f29 设置/迁移、F701 Prokaryon、Agent 导航/会话/输入/U6 裁决、消息工具与权限/请示卡、模块8 IDE 面板、模块12 集群树/终止/详情/归档）→ 逐元素按 schema 填 → 与 136（f24 §4.5）语义映射 → 机器复算统计。
- **(2) 交接状态**：枚举完成（176 行）；§F 上游基线为族级声明（待统一中层裁决是否逐按钮展开）。只读，未跑测试/未起进程/未改产品。
- **(3) 最终结果**：`sem_GUI.md`（本文件）+ `sem_GUI_stats.json`（状态/映射计数，机器复算）。未闭合项见 §G.2；不宣称面级闭合。
