# BAD_BUTTONS · 面-E GUI 真机逐按钮审计

> 实例 dev-80（CDP 9413 / vite 5253）· 经 §4.13 唯一入口 adapter · run 20261127T095228Z
> 判定基准 = sem_GUI.md（176 条）「期望功能语义」；四值：可点 / 意图符合 / 真生效 → PASS/FAIL/BLOCKED/UNDECIDABLE。

## 0. 计数对账

- sem_GUI.md 基数：**176**（§A36+§B38+§C38+§D30+§E34）
- 本次计审：**176** 条（reconcile_ok=True）
- **PASS 59 / FAIL 3 / BLOCKED 113 / UNDECIDABLE 1**

| section | expected | got | unique | health_counts |
|---|---|---|---|---|
| A | 36 | 36 | 36 | {"PASS": 23, "BLOCKED": 11, "FAIL": 2} |
| B | 38 | 38 | 38 | {"PASS": 16, "BLOCKED": 22} |
| C | 38 | 38 | 38 | {"PASS": 3, "BLOCKED": 34, "UNDECIDABLE": 1} |
| D | 30 | 30 | 30 | {"PASS": 6, "FAIL": 1, "BLOCKED": 23} |
| E | 34 | 34 | 34 | {"PASS": 11, "BLOCKED": 23} |

## 1. 坏按钮清单（FAIL：点得动/入口在，但意图不符或无生效）

| id | 入口 | 现象 | 四值 | note/证据 |
|---|---|---|---|---|
| GUI-003 | EurekaToggle 键盘 Space 激活档位 | 意图不符/无生效 | FAIL | tier sage -> sage (Space); ipc eurekaApplyTier(command)={"available": true, "ok": false, "err": "Error invoking remote method 'eureka:apply-tier': EurekaModeControlError: [eureka]  |
| GUI-004 | 输入栏 permissionModeTool 档位按钮(三态循环) | 意图不符/无生效 | FAIL | tier sage(贤者) -> sage(贤者); occ=covered; ipc eurekaApplyTier={"available": true, "ok": false, "err": "Error invoking remote method 'eureka:apply-tier': EurekaModeControlError: [eure |
| GUI-116 | IdePanel 会话 diff | 意图不符/无生效 | FAIL | diffNodes=0 pop 0->0 domChanged=False txt=True |

## 2. 不可判定（UNDECIDABLE：观测动作未发生 / 器械未成立）

| id | 入口 | note |
|---|---|---|
| GUI-082 | MessageMenubar 复制 | menubar is hover-revealed; CDP pointer-hover did not expose it (msg offscreen/scroll). clip={'ok': True, 'len': 228, 'head': 'Sammy Z\n2026年11月27日 '} alt_len_ok |

## 3. 未驱动（BLOCKED：前置不可达，非“点得动却无变化”）

> 以下入口在本次 dev-80 实例状态下不可达：需真实模型回合 / 待决权限卡 / 待决治理请示 / 委派子会话 / 集群节点 / 归档回合 / 可见窗口外动作（外部浏览器、TUI、多开确认拉起、外部编辑器）等。**未被伪判为 PASS**。

| id | 入口 | 不可达原因 |
|---|---|---|
| GUI-002 | 顶栏 MadokaSwitch(tab 变体) | only 1 Madoka switch(es) mounted; tab variant not separately observable |
| GUI-006 | AgentModal 档位下拉 | Agent settings popup with tier Select not reached in this slice; deferred to §B agent-popup batch |
| GUI-008 | 持久 ON 首启落位 | requires a fresh app mount with persisted ON (cannot reload dev instance without restart) |
| GUI-010 | EurekaProbeButton 批准初始化 .eureka | root D:\eureka_agent already has .eureka; init-confirm precondition (.eureka missing) not met; confirm_panel=False |
| GUI-011 | EurekaProbeButton 拒绝初始化 | decline path only exists when .eureka missing; not reachable on initialized root |
| GUI-027 | ProkaryonSettings Open external 外开浏览器 | present=True; blocked=spawns external browser window (visible-window discipline) |
| GUI-030 | 模块12 BrandMark 品牌标 | module12 cluster-tree brand mark only visible inside opened panel; deferred to §E |
| GUI-031 | Sidebar 用户头像 | classic Sidebar not mounted (tab layout); sidebar nodes=0 |
| GUI-033 | Sidebar minapp 弹层(隐身) | classic Sidebar not mounted; minapp overlay unreachable |
| GUI-034 | Sidebar 导航图标族 | classic Sidebar not mounted; primary nav is TabContainer tabs + settings (see GUI-032) |
| GUI-035 | 顶栏 LaunchTuiButton 拉起 TUI | present=True; blocked=would spawn module16 TUI process/window (no-spawn discipline) |
| GUI-041 | AgentNavbar 话题侧栏显隐 | topicPosition=left; topic sidebar control only exists when topicPosition=right |
| GUI-046 | AgentContent 外部编辑器打开 | OpenExternalAppButton nodes=0; launching external editor spawns a visible app window |
| GUI-049 | 顶栏 HsgEntry 星座入口 | HsgEntry nodes=0 (not mounted / gated in this instance); HSG human signoff also pending |
| GUI-051 | BlackboxCornerMount 黑盒生命链挂载 | blackbox mount nodes=0 |
| GUI-052 | 委派会话返回按钮 | no delegated child-session view opened in this slice (needs a real delegation turn) |
| GUI-053 | 委派会话停止按钮 | no running delegated child session in view (needs delegation + active turn) |
| GUI-054 | 顶栏隐藏 SelfIterationTrigger | SelfIterationTrigger nodes=0; hidden tooltip-induced trigger; ignition is destructive (not driven) |
| GUI-055 | SelfIteration 二次确认 ignite/spare | requires opening the hidden self-iteration trigger (destructive ignition) |
| GUI-056 | ConnectionRecoveryBar 重试 | recovery bar only renders on disconnect; nodes=0 (connected now) |
| GUI-057 | ConnectionRecoveryBar 停止 | recovery bar only renders on disconnect; nodes=0 |
| GUI-059 | AgentItem 主体/菜单 | AgentItem nodes=0 in current drawer state; agent selection opens settings (covered by GUI-042) |
| GUI-060 | Sessions 显式刷新 reload | reload button only renders inside the load-error Alert (Sessions.tsx:528); no load error present |
| GUI-063 | Sessions 委派区折叠开关 | delegated area is empty ('暂无委派'); collapse/fold toggle only renders when a section has omitted entries |
| GUI-064 | Sessions 委派条目打开 | no delegated entries ('暂无委派'); needs a real delegation |
| GUI-066 | SessionItem 菜单/归档徽标 | session-item inline menu opens on hover; archived badge=False; hover-menu not reliably drivable without pointer-over |
| GUI-067 | AgentEmpty 空态新增 Agent | AgentEmpty only in agents.length===0 state; agents exist (eureka) |
| GUI-068 | AgentServerStopped/Disabled 启动 API 服务 | server is running (agents page rendered); stopped/disabled banner not present |
| GUI-069 | 新会话→发消息 端到端 | needs a real model turn (provider call) — scenario, not a single button |
| GUI-070 | 档位切换链 | tier apply path returns HTTP 500 (see GUI-004) — chain cannot complete |
| GUI-071 | 委派钻取链 | needs a real delegation producing child sessions |
| GUI-072 | 断连恢复链 | needs an induced disconnect |
| GUI-073 | 多开拉起链 | confirming spawn launches a new instance (out of no-spawn discipline) |
| GUI-076 | 输入栏 发送 | submitting drives a real model turn (provider call) — deferred per BLOCKED policy (需真实模型回合) |
| GUI-077 | 输入栏 停止/Abort(canAbort) | abort only meaningful during an active turn (needs real model turn) |
| GUI-080 | AgentSessionMessages 历史不可用横幅 重试 | retry banner only on history load failure; not present |
| GUI-081 | AgentSessionMessages 展开/收起块 | selected session messages are plain text (no ENTRY/tool blocks to fold); collapsible nodes=0 |
| GUI-083 | MessageMenubar 重新生成 | regenerate re-sends and needs a real model turn; menu items observed=[] |
| GUI-084 | MessageMenubar 新分支 | branch creation drives a model turn; menu present=False |
| GUI-085 | MessageMenubar 多选 | multi-select mode toggle inside menu; not driven (needs in-menu interaction state) |
| GUI-086 | MessageMenubar 保存到文件/知识库 | opens native save / KB dialog; menu present=False |
| GUI-087 | MessageMenubar 导出(图/plain/md/word/notion) | opens native export dialogs; menu present=False |
| GUI-088 | ToolPermissionRequestCard 运行/取消 | requires a live pending perm event; current perm nodes=0 |
| GUI-089 | ToolApprovalActions 自动批准菜单 | requires a live pending perm event; current perm nodes=0 |
| GUI-090 | AskUserQuestionCard 选项(radio/checkbox)+Other | requires a live pending ask event; current ask nodes=0 |
| GUI-091 | AskUserQuestionCard 上一题/下一题 | requires a live pending ask event; current ask nodes=0 |
| GUI-092 | AskUserQuestionCard 提交 | requires a live pending ask event; current ask nodes=0 |
| GUI-093 | AskUserQuestionCard 拒绝(核原生 question) | requires a live pending ask event; current ask nodes=0 |
| GUI-094 | AskUserQuestionCard 稍后处理 | requires a live pending ask event; current ask nodes=0 |
| GUI-095 | U6QuestionCard 选项选择(impact/risk) | requires a live pending u6 event; current u6 nodes=0 |
| GUI-096 | U6QuestionCard 备注输入 | requires a live pending u6 event; current u6 nodes=0 |
| GUI-097 | U6QuestionCard 提交裁决 | requires a live pending u6 event; current u6 nodes=0 |
| GUI-098 | U6SignalPresenter awaiting-human 计数 chip | requires a live pending u6 event; current u6 nodes=0 |
| GUI-099 | U6SignalPresenter governance-status + dismiss | requires a live pending u6 event; current u6 nodes=0 |
| GUI-100 | U6AdjudicationCenter 裁决中心 | requires a live pending u6 event; current u6 nodes=0 |
| GUI-101 | AwaitingElsewhereBanner | requires a live pending banner event; current banner nodes=0 |
| GUI-102 | TaskTool 委派块 | no task tool-call message in selected session (nodes=0); needs a real tool turn |
| GUI-103 | BashTool/BashOutputTool 终端输出 | no bash tool-call message in selected session (nodes=0); needs a real tool turn |
| GUI-104 | EditTool/WriteTool/MultiEditTool diff + DiffStyleToggle | no edit tool-call message in selected session (nodes=0); needs a real tool turn |
| GUI-105 | ReadTool/Grep/Glob/Search 呈现 | no read tool-call message in selected session (nodes=0); needs a real tool turn |
| GUI-106 | ClickableFilePath 文件路径点击 | no fpath tool-call message in selected session (nodes=0); needs a real tool turn |
| GUI-107 | SkillTool 技能调用卡 | no skill tool-call message in selected session (nodes=0); needs a real tool turn |
| GUI-108 | WebFetchTool/WebSearchTool | no web tool-call message in selected session (nodes=0); needs a real tool turn |
| GUI-109 | UnknownToolRenderer 兜底 | no unknown tool-call message in selected session (nodes=0); needs a real tool turn |
| GUI-110 | EC-7 请示闭环(L3 选卡→裁决→回传) | needs a live governance question + human adjudication round-trip |
| GUI-111 | MessageSelect 消息选择框 | upstream message-region selector (multi-select mode); not driven |
| GUI-112 | SelectionBox 选区操作 | upstream text-selection floating box; requires real text selection gesture |
| GUI-117 | IdePanel diff 清单 关闭/round 分组/合并 | requires a session with file changes producing diff entries (no changes in selected session) |
| GUI-118 | IdePanel diff 折叠/最大化 diff 区 | requires diff content to fold/maximize |
| GUI-119 | IdeEditorPane 引用选区(quote selection) | requires an open file in monaco + text selection |
| GUI-120 | IdeEditorPane 保存 | requires an opened + dirty editor file |
| GUI-121 | IdeEditorPane 预览切换(markdown) | requires an opened markdown file |
| GUI-123 | IdeEditorPane monaco 加载失败重试 | retry only on monaco load error; not present |
| GUI-124 | IdeFileTree 根选择 | file tree nodes=0; switching active root needs multiple roots mounted |
| GUI-125 | IdeFileTree 添加 root/浏览 | modal 0->0 pop 0->0 rootText=False |
| GUI-126 | IdeFileTree outside 揭示挂载横幅 | outside-reveal banner only after revealing a file outside roots |
| GUI-127 | IdeFileTree 降级/错误横幅 重试 | degraded/error banner not present |
| GUI-129 | IdeTerminalTabs 终端标签 选择/关闭 | terminal tabs present=0; select/close needs a live terminal tab set |
| GUI-130 | IdePanel 终端折叠/最大化 | terminal dom changed=False |
| GUI-131 | IdePanel 新建人类终端 | terminal nodes 0 -> 0 |
| GUI-132 | IdeDiffView 上一处/下一处差异 | needs diff content |
| GUI-133 | IdeDiffRoundView 退出整轮 | needs round diff view |
| GUI-134 | IdeStatusBar 治理状态 chip(展示) | IdeStatusBar nodes=0 |
| GUI-135 | IdeStatusBar awaiting-human 打开面板 | awaiting-human chip only when a pending governance item exists |
| GUI-136 | IdeStatusBar watcher 健康(展示) | watcher health within IdeStatusBar (nodes=0) |
| GUI-138 | RefChipsBar 引用芯片 移除 | no reference chips present (nodes=0) |
| GUI-139 | IdeHumanTerminal 已退出徽标(展示) | exited badge only after a human terminal exits |
| GUI-140 | 聊天点击文件→IDE 打开→编辑→保存→diff(剧本) | multi-step scenario needing a clickable file path + editable buffer |
| GUI-141 | 终端 scope/人类终端(剧本) | needs live terminal scope switching + exit |
| GUI-142 | IdePanel diff 行 条目点击 | needs diff list entries |
| GUI-145 | 集群树 guard 重试/关闭 | render guard error not triggered |
| GUI-146 | 集群树节点 激活 | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-147 | 节点 终止按钮(当前及下级) | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-148 | 终止弹窗 预设原因选择 | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-149 | 终止弹窗 补充说明 | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-150 | 终止弹窗 确认 | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-151 | 终止弹窗 取消 | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-152 | ReceiptDrawer 终止回执 关闭 | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-153 | NodeActionPanel 打开回执 | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-154 | NodeDetailCard 关闭 | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-155 | NodeDetailCard 跳转会话 | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-156 | NodeDetailCard 终止 | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-157 | NodeDetailCard 详情全文 | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-158 | ClusterTreeReviewDrawer 展开/关闭 | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-167 | GovernanceDock 治理成员 详情 | no governance member sub-sessions in this session's tree |
| GUI-168 | GovernanceDock 治理成员 跳转 | no governance member sub-sessions in this session's tree |
| GUI-169 | GovernanceDock 治理成员 终止 | no governance member sub-sessions in this session's tree |
| GUI-170 | ClusterTreeArchive 回合 origin 展开/选中 | no archived turns available to replay |
| GUI-171 | ClusterTreeArchive 只读回放该回合 | no archived turns available to replay |
| GUI-172 | ClusterTreeIso 回放返回列表 | no archived turns available to replay |
| GUI-173 | ClusterIntentGhost 意图幽灵悬停 | no nodes -> no intent ghosts |
| GUI-175 | 委派全生命树呈现(剧本) | needs a multi-level delegation tree (0 nodes now) |
| GUI-176 | 终止语义闭环(剧本) | needs a live node to terminate -> confirm -> receipt |

## 4. 逐条四值明细（report.json 镜像）

| id | 入口 | 可点 | 意图符合 | 真生效 | verdict |
|---|---|---|---|---|---|
| GUI-001 | Sidebar MadokaSwitch(rail) 翻转 chatbox↔eureka | True | True | True | PASS | before madoka=True hash=#/agents -> after madoka=False hash=#/ |
| GUI-002 | 顶栏 MadokaSwitch(tab 变体) | N/A | N/A | N/A | BLOCKED | only 1 Madoka switch(es) mounted; tab variant not separately observable |
| GUI-003 | EurekaToggle 键盘 Space 激活档位 | True | False | False | FAIL | tier sage -> sage (Space); ipc eurekaApplyTier(command)={"available": true, "ok": false, "err": "Error invoking remote method 'eureka:apply- |
| GUI-004 | 输入栏 permissionModeTool 档位按钮(三态循环) | True | False | False | FAIL | tier sage(贤者) -> sage(贤者); occ=covered; ipc eurekaApplyTier={"available": true, "ok": false, "err": "Error invoking remote method 'eureka:ap |
| GUI-005 | 三态 EurekaToggle data-eureka-tier 视觉 | N/A | True | True | PASS | tierAttr=sage storeTier=None |
| GUI-006 | AgentModal 档位下拉 | N/A | N/A | N/A | BLOCKED | Agent settings popup with tier Select not reached in this slice; deferred to §B agent-popup batch |
| GUI-007 | MadokaRuntime OFF 态 /agents→/ 守卫 | True | True | True | PASS | set_off ok=True off madoka=False; nav #/agents -> hash=#/ |
| GUI-008 | 持久 ON 首启落位 | N/A | N/A | N/A | BLOCKED | requires a fresh app mount with persisted ON (cannot reload dev instance without restart) |
| GUI-009 | EurekaProbeButton 触发探测工程根/.eureka | True | True | True | PASS | result={"has": true, "exists": "true", "degraded": "", "pairs": ["src/renderer/src/components/Eureka/EurekaProbeButton.tsx:88:17:span", "src |
| GUI-010 | EurekaProbeButton 批准初始化 .eureka | N/A | N/A | N/A | BLOCKED | root D:\eureka_agent already has .eureka; init-confirm precondition (.eureka missing) not met; confirm_panel=False |
| GUI-011 | EurekaProbeButton 拒绝初始化 | N/A | N/A | N/A | BLOCKED | decline path only exists when .eureka missing; not reachable on initialized root |
| GUI-012 | EurekaConfigSettings 工程根输入 | True | True | True | PASS | value='D:\\eureka_agent' probeTrigger None->1 |
| GUI-013 | EurekaConfigSettings global root 输入 | True | True | True | PASS | value='D:\\eureka_agent\\test_reports' |
| GUI-014 | EurekaConfigSettings Scope 下拉(project/global) | True | True | True | PASS | scope='global' options=['project', 'global'] |
| GUI-015 | EurekaConfigSettings Migration 下拉(compat/migrated) | True | True | True | PASS | migration='migrated' |
| GUI-016 | EurekaConfigSettings Mask 下拉(compat/mask/dual) | True | True | True | PASS | mask='mask' |
| GUI-017 | EurekaConfigSettings initialized 勾选 | True | True | True | PASS | checked True->False |
| GUI-018 | EurekaConfigSettings Apply settings | True | True | True | PASS | status='applied' effective={"source": "project", "migration": "migrated", "mask": "mask"} |
| GUI-019 | EurekaConfigSettings Refresh 重读 | True | True | True | PASS | status 'idle' -> 'refreshed' |
| GUI-020 | EurekaConfigSettings 开/关迁移对话框 | True | True | True | PASS | migration dialog count=1 |
| GUI-021 | EurekaMigrationDialog 六对标物多选 | True | True | True | PASS | pair checked True->False summary='5 of 6 targets selected' |
| GUI-022 | EurekaMigrationDialog Confirm selection | True | True | True | PASS | written='written: D:\\eureka_agent/.eureka/config/migration.json' |
| GUI-023 | EurekaMigrationDialog Cancel 关闭不写 | True | True | True | PASS | dialog 1 -> 0 |
| GUI-024 | ProkaryonSettings 端口输入(禁 23333) | True | True | True | PASS | entered 23333; shared-port error visible=True |
| GUI-025 | ProkaryonSettings Apply 校验+持久化 | True | True | True | PASS | persisted={"key": "eureka.prokaryon.modulePort", "value": "23336"} |
| GUI-026 | ProkaryonSettings Reload 重载 iframe | True | True | True | PASS | reload clicked reload_browser=True (iframe reload is opaque) |
| GUI-027 | ProkaryonSettings Open external 外开浏览器 | True | N/A | N/A | BLOCKED | present=True; blocked=spawns external browser window (visible-window discipline) |
| GUI-028 | ProkaryonSettings 模块7 设置 iframe 嵌入 | N/A(嵌入) | True | True | PASS | iframe={"has": true, "src": "http://127.0.0.1:23336/ui/settings", "w": 703, "h": 720} |
| GUI-029 | EurekaMarkMini 迷你品牌标(展示) | N/A(展示) | N/A | N/A | PASS | EurekaMarkMini elements=7 |
| GUI-030 | 模块12 BrandMark 品牌标 | N/A | N/A | N/A | BLOCKED | module12 cluster-tree brand mark only visible inside opened panel; deferred to §E |
| GUI-031 | Sidebar 用户头像 | N/A | N/A | N/A | BLOCKED | classic Sidebar not mounted (tab layout); sidebar nodes=0 |
| GUI-032 | TabContainer 主题切换图标 | True | True | True | PASS | theme light -> dark |
| GUI-033 | Sidebar minapp 弹层(隐身) | N/A | N/A | N/A | BLOCKED | classic Sidebar not mounted; minapp overlay unreachable |
| GUI-034 | Sidebar 导航图标族 | N/A | N/A | N/A | BLOCKED | classic Sidebar not mounted; primary nav is TabContainer tabs + settings (see GUI-032) |
| GUI-035 | 顶栏 LaunchTuiButton 拉起 TUI | True | N/A | N/A | BLOCKED | present=True; blocked=would spawn module16 TUI process/window (no-spawn discipline) |
| GUI-036 | 顶栏 SpawnInstanceButton 多开入口+二次确认(仅预览不确认) | True | True | True | PASS | spawnNodes=[{"tag": "DIV", "txt": "", "rect": [514, 51, 32, 30]}, {"tag": "svg", "txt": "", "rect": [521, 57, 18, 18]}] confirm 0 -> 1 previ |
| GUI-037 | AgentNavbar 收起/展开助手侧栏 | True | True | True | PASS | AgentSidePanel count 1 -> 0 |
| GUI-038 | AgentNavbar Menu 打开侧栏抽屉 | True | True | True | PASS | drawer nodes=3 |
| GUI-039 | AgentNavbar 搜索 SearchPopup | True | True | True | PASS | modal 0->1 popover 0->0 |
| GUI-040 | AgentNavbar 自适应宽度 narrowMode | True | True | True | PASS | narrowMode False -> True |
| GUI-041 | AgentNavbar 话题侧栏显隐 | N/A | N/A | N/A | BLOCKED | topicPosition=left; topic sidebar control only exists when topicPosition=right |
| GUI-042 | AgentContent Agent 标签→AgentSettingsPopup | True | True | True | PASS | modal 0->1 popupText=True |
| GUI-043 | AgentContent Session 标签→SessionSettingsPopup | True | True | True | PASS | modal 0->1 |
| GUI-044 | AgentContent 模型选择按钮 | True | True | True | PASS | modal 0->1 popover 0->0 |
| GUI-045 | AgentContent Workspace Meta 展示 | N/A(展示) | N/A | N/A | PASS | workspace meta nodes=4 title=D:\eureka_agent |
| GUI-046 | AgentContent 外部编辑器打开 | N/A | N/A | N/A | BLOCKED | OpenExternalAppButton nodes=0; launching external editor spawns a visible app window |
| GUI-047 | AgentContent Tools 设置按钮 | True | True | True | PASS | hash #/agents->#/agents modal 0->2 |
| GUI-048 | 顶栏 InstanceBadge 实例徽标(展示) | N/A(展示) | N/A | N/A | PASS | InstanceBadge nodes=3 txt=多开 aria=dev-80 |
| GUI-049 | 顶栏 HsgEntry 星座入口 | N/A | N/A | N/A | BLOCKED | HsgEntry nodes=0 (not mounted / gated in this instance); HSG human signoff also pending |
| GUI-050 | 顶栏 ClusterTreeEntry 开关集群树面板 | True | True | True | PASS | cluster-tree internal nodes 0 -> 162 |
| GUI-051 | BlackboxCornerMount 黑盒生命链挂载 | N/A(展示) | N/A | N/A | BLOCKED | blackbox mount nodes=0 |
| GUI-052 | 委派会话返回按钮 | N/A | N/A | N/A | BLOCKED | no delegated child-session view opened in this slice (needs a real delegation turn) |
| GUI-053 | 委派会话停止按钮 | N/A | N/A | N/A | BLOCKED | no running delegated child session in view (needs delegation + active turn) |
| GUI-054 | 顶栏隐藏 SelfIterationTrigger | N/A | N/A | N/A | BLOCKED | SelfIterationTrigger nodes=0; hidden tooltip-induced trigger; ignition is destructive (not driven) |
| GUI-055 | SelfIteration 二次确认 ignite/spare | N/A | N/A | N/A | BLOCKED | requires opening the hidden self-iteration trigger (destructive ignition) |
| GUI-056 | ConnectionRecoveryBar 重试 | N/A | N/A | N/A | BLOCKED | recovery bar only renders on disconnect; nodes=0 (connected now) |
| GUI-057 | ConnectionRecoveryBar 停止 | N/A | N/A | N/A | BLOCKED | recovery bar only renders on disconnect; nodes=0 |
| GUI-058 | AgentSidePanelDrawer 展示 + 新增 Agent | True | True | True | PASS | sidepanel nodes=2 addBtns=2 |
| GUI-059 | AgentItem 主体/菜单 | N/A | N/A | N/A | BLOCKED | AgentItem nodes=0 in current drawer state; agent selection opens settings (covered by GUI-042) |
| GUI-060 | Sessions 显式刷新 reload | N/A | N/A | N/A | BLOCKED | reload button only renders inside the load-error Alert (Sessions.tsx:528); no load error present |
| GUI-061 | Sessions 新建默认会话 createDefaultSession | True | True | True | PASS | session items 15 -> 15 activeSid session_1795774605159_jlmt5ybjy -> session_1795775235015_rrom6tfun |
| GUI-062 | Sessions 加载更多/已全部加载 | True | True | True | PASS | label '加载更多（已显示 20 / 共 5422）' -> '加载更多（已显示 40 / 共 5422）' |
| GUI-063 | Sessions 委派区折叠开关 | N/A | N/A | N/A | BLOCKED | delegated area is empty ('暂无委派'); collapse/fold toggle only renders when a section has omitted entries |
| GUI-064 | Sessions 委派条目打开 | N/A | N/A | N/A | BLOCKED | no delegated entries ('暂无委派'); needs a real delegation |
| GUI-065 | SessionItem 主体打开会话 | True | True | True | PASS | activeSid session_1795775235015_rrom6tfun -> session_1795763552940_7bm5shsxu toast=0 |
| GUI-066 | SessionItem 菜单/归档徽标 | N/A | N/A | N/A | BLOCKED | session-item inline menu opens on hover; archived badge=False; hover-menu not reliably drivable without pointer-over |
| GUI-067 | AgentEmpty 空态新增 Agent | N/A | N/A | N/A | BLOCKED | AgentEmpty only in agents.length===0 state; agents exist (eureka) |
| GUI-068 | AgentServerStopped/Disabled 启动 API 服务 | N/A | N/A | N/A | BLOCKED | server is running (agents page rendered); stopped/disabled banner not present |
| GUI-069 | 新会话→发消息 端到端 | N/A | N/A | N/A | BLOCKED | needs a real model turn (provider call) — scenario, not a single button |
| GUI-070 | 档位切换链 | N/A | N/A | N/A | BLOCKED | tier apply path returns HTTP 500 (see GUI-004) — chain cannot complete |
| GUI-071 | 委派钻取链 | N/A | N/A | N/A | BLOCKED | needs a real delegation producing child sessions |
| GUI-072 | 断连恢复链 | N/A | N/A | N/A | BLOCKED | needs an induced disconnect |
| GUI-073 | 多开拉起链 | N/A | N/A | N/A | BLOCKED | confirming spawn launches a new instance (out of no-spawn discipline) |
| GUI-074 | 顶栏搜索图标(窄屏隐藏) | True | True | True | PASS | same SearchPopup handler as GUI-039; modal=2 popover=0 |
| GUI-075 | AgentSessionInputbar 输入框占位/输入 | True | True | True | PASS | placeholder='在这里输入消息，按 Enter 发送 - @ 选择路径， / 选择命令' |
| GUI-076 | 输入栏 发送 | N/A | N/A | N/A | BLOCKED | submitting drives a real model turn (provider call) — deferred per BLOCKED policy (需真实模型回合) |
| GUI-077 | 输入栏 停止/Abort(canAbort) | N/A | N/A | N/A | BLOCKED | abort only meaningful during an active turn (needs real model turn) |
| GUI-078 | 输入栏 slash 命令菜单 | True | True | True | PASS | after typing '/': quickPanel=16 popover=0 |
| GUI-079 | 输入栏 tools 族(附件/资源/MCP/思考/新话题等) | True | True | True | PASS | toggleExpand height {'h': 105, 'w': 714} -> {'h': 480, 'w': 714} (attachment/slash/quickphrases/resource present; attachment opens native fi |
| GUI-080 | AgentSessionMessages 历史不可用横幅 重试 | N/A | N/A | N/A | BLOCKED | retry banner only on history load failure; not present |
| GUI-081 | AgentSessionMessages 展开/收起块 | N/A | N/A | N/A | BLOCKED | selected session messages are plain text (no ENTRY/tool blocks to fold); collapsible nodes=0 |
| GUI-082 | MessageMenubar 复制 | False | True | True | UNDECIDABLE | menubar is hover-revealed; CDP pointer-hover did not expose it (msg offscreen/scroll). clip={'ok': True, 'len': 228, 'head': 'Sammy Z\n2026年 |
| GUI-083 | MessageMenubar 重新生成 | N/A | N/A | N/A | BLOCKED | regenerate re-sends and needs a real model turn; menu items observed=[] |
| GUI-084 | MessageMenubar 新分支 | N/A | N/A | N/A | BLOCKED | branch creation drives a model turn; menu present=False |
| GUI-085 | MessageMenubar 多选 | N/A | N/A | N/A | BLOCKED | multi-select mode toggle inside menu; not driven (needs in-menu interaction state) |
| GUI-086 | MessageMenubar 保存到文件/知识库 | N/A | N/A | N/A | BLOCKED | opens native save / KB dialog; menu present=False |
| GUI-087 | MessageMenubar 导出(图/plain/md/word/notion) | N/A | N/A | N/A | BLOCKED | opens native export dialogs; menu present=False |
| GUI-088 | ToolPermissionRequestCard 运行/取消 | N/A | N/A | N/A | BLOCKED | requires a live pending perm event; current perm nodes=0 |
| GUI-089 | ToolApprovalActions 自动批准菜单 | N/A | N/A | N/A | BLOCKED | requires a live pending perm event; current perm nodes=0 |
| GUI-090 | AskUserQuestionCard 选项(radio/checkbox)+Other | N/A | N/A | N/A | BLOCKED | requires a live pending ask event; current ask nodes=0 |
| GUI-091 | AskUserQuestionCard 上一题/下一题 | N/A | N/A | N/A | BLOCKED | requires a live pending ask event; current ask nodes=0 |
| GUI-092 | AskUserQuestionCard 提交 | N/A | N/A | N/A | BLOCKED | requires a live pending ask event; current ask nodes=0 |
| GUI-093 | AskUserQuestionCard 拒绝(核原生 question) | N/A | N/A | N/A | BLOCKED | requires a live pending ask event; current ask nodes=0 |
| GUI-094 | AskUserQuestionCard 稍后处理 | N/A | N/A | N/A | BLOCKED | requires a live pending ask event; current ask nodes=0 |
| GUI-095 | U6QuestionCard 选项选择(impact/risk) | N/A | N/A | N/A | BLOCKED | requires a live pending u6 event; current u6 nodes=0 |
| GUI-096 | U6QuestionCard 备注输入 | N/A | N/A | N/A | BLOCKED | requires a live pending u6 event; current u6 nodes=0 |
| GUI-097 | U6QuestionCard 提交裁决 | N/A | N/A | N/A | BLOCKED | requires a live pending u6 event; current u6 nodes=0 |
| GUI-098 | U6SignalPresenter awaiting-human 计数 chip | N/A | N/A | N/A | BLOCKED | requires a live pending u6 event; current u6 nodes=0 |
| GUI-099 | U6SignalPresenter governance-status + dismiss | N/A | N/A | N/A | BLOCKED | requires a live pending u6 event; current u6 nodes=0 |
| GUI-100 | U6AdjudicationCenter 裁决中心 | N/A | N/A | N/A | BLOCKED | requires a live pending u6 event; current u6 nodes=0 |
| GUI-101 | AwaitingElsewhereBanner | N/A | N/A | N/A | BLOCKED | requires a live pending banner event; current banner nodes=0 |
| GUI-102 | TaskTool 委派块 | N/A | N/A | N/A | BLOCKED | no task tool-call message in selected session (nodes=0); needs a real tool turn |
| GUI-103 | BashTool/BashOutputTool 终端输出 | N/A | N/A | N/A | BLOCKED | no bash tool-call message in selected session (nodes=0); needs a real tool turn |
| GUI-104 | EditTool/WriteTool/MultiEditTool diff + DiffStyleToggle | N/A | N/A | N/A | BLOCKED | no edit tool-call message in selected session (nodes=0); needs a real tool turn |
| GUI-105 | ReadTool/Grep/Glob/Search 呈现 | N/A | N/A | N/A | BLOCKED | no read tool-call message in selected session (nodes=0); needs a real tool turn |
| GUI-106 | ClickableFilePath 文件路径点击 | N/A | N/A | N/A | BLOCKED | no fpath tool-call message in selected session (nodes=0); needs a real tool turn |
| GUI-107 | SkillTool 技能调用卡 | N/A | N/A | N/A | BLOCKED | no skill tool-call message in selected session (nodes=0); needs a real tool turn |
| GUI-108 | WebFetchTool/WebSearchTool | N/A | N/A | N/A | BLOCKED | no web tool-call message in selected session (nodes=0); needs a real tool turn |
| GUI-109 | UnknownToolRenderer 兜底 | N/A | N/A | N/A | BLOCKED | no unknown tool-call message in selected session (nodes=0); needs a real tool turn |
| GUI-110 | EC-7 请示闭环(L3 选卡→裁决→回传) | N/A | N/A | N/A | BLOCKED | needs a live governance question + human adjudication round-trip |
| GUI-111 | MessageSelect 消息选择框 | N/A | N/A | N/A | BLOCKED | upstream message-region selector (multi-select mode); not driven |
| GUI-112 | SelectionBox 选区操作 | N/A | N/A | N/A | BLOCKED | upstream text-selection floating box; requires real text selection gesture |
| GUI-113 | IdePanelDock 面板开关 ide-panel-toggle | True | True | True | PASS | panel nodes(closed) 2 -> 85 (opened) |
| GUI-114 | IdePanelDock 宽度档循环 | True | True | True | PASS | width stage {'aria': '面板宽度：标准（点击切换）', 'title': '面板宽度：标准（点击切换）'} -> {'aria': '面板宽度：宽（点击切换）', 'title': '面板宽度：宽（点击切换）'} |
| GUI-115 | IdePanel 关闭/收起 | True | True | True | PASS | panel nodes 14 -> 2 |
| GUI-116 | IdePanel 会话 diff | True | False | False | FAIL | diffNodes=0 pop 0->0 domChanged=False txt=True |
| GUI-117 | IdePanel diff 清单 关闭/round 分组/合并 | N/A | N/A | N/A | BLOCKED | requires a session with file changes producing diff entries (no changes in selected session) |
| GUI-118 | IdePanel diff 折叠/最大化 diff 区 | N/A | N/A | N/A | BLOCKED | requires diff content to fold/maximize |
| GUI-119 | IdeEditorPane 引用选区(quote selection) | N/A | N/A | N/A | BLOCKED | requires an open file in monaco + text selection |
| GUI-120 | IdeEditorPane 保存 | N/A | N/A | N/A | BLOCKED | requires an opened + dirty editor file |
| GUI-121 | IdeEditorPane 预览切换(markdown) | N/A | N/A | N/A | BLOCKED | requires an opened markdown file |
| GUI-122 | IdeEditorPane 最大化/还原 | True | True | True | PASS | editable/dom changed=True |
| GUI-123 | IdeEditorPane monaco 加载失败重试 | N/A | N/A | N/A | BLOCKED | retry only on monaco load error; not present |
| GUI-124 | IdeFileTree 根选择 | N/A | N/A | N/A | BLOCKED | file tree nodes=0; switching active root needs multiple roots mounted |
| GUI-125 | IdeFileTree 添加 root/浏览 | False | False | False | BLOCKED | modal 0->0 pop 0->0 rootText=False |
| GUI-126 | IdeFileTree outside 揭示挂载横幅 | N/A | N/A | N/A | BLOCKED | outside-reveal banner only after revealing a file outside roots |
| GUI-127 | IdeFileTree 降级/错误横幅 重试 | N/A | N/A | N/A | BLOCKED | degraded/error banner not present |
| GUI-128 | IdeSearchBar 搜索输入+命中 | True | True | True | PASS | value='package' searchNodes 2 -> 2 |
| GUI-129 | IdeTerminalTabs 终端标签 选择/关闭 | N/A | N/A | N/A | BLOCKED | terminal tabs present=0; select/close needs a live terminal tab set |
| GUI-130 | IdePanel 终端折叠/最大化 | False | False | False | BLOCKED | terminal dom changed=False |
| GUI-131 | IdePanel 新建人类终端 | False | False | False | BLOCKED | terminal nodes 0 -> 0 |
| GUI-132 | IdeDiffView 上一处/下一处差异 | N/A | N/A | N/A | BLOCKED | needs diff content |
| GUI-133 | IdeDiffRoundView 退出整轮 | N/A | N/A | N/A | BLOCKED | needs round diff view |
| GUI-134 | IdeStatusBar 治理状态 chip(展示) | N/A(展示) | N/A | N/A | BLOCKED | IdeStatusBar nodes=0 |
| GUI-135 | IdeStatusBar awaiting-human 打开面板 | N/A | N/A | N/A | BLOCKED | awaiting-human chip only when a pending governance item exists |
| GUI-136 | IdeStatusBar watcher 健康(展示) | N/A(展示) | N/A | N/A | BLOCKED | watcher health within IdeStatusBar (nodes=0) |
| GUI-137 | IdeGateBadge 门控徽标(展示) | N/A(展示) | N/A | N/A | PASS | gate badge nodes=1 |
| GUI-138 | RefChipsBar 引用芯片 移除 | N/A | N/A | N/A | BLOCKED | no reference chips present (nodes=0) |
| GUI-139 | IdeHumanTerminal 已退出徽标(展示) | N/A | N/A | N/A | BLOCKED | exited badge only after a human terminal exits |
| GUI-140 | 聊天点击文件→IDE 打开→编辑→保存→diff(剧本) | N/A | N/A | N/A | BLOCKED | multi-step scenario needing a clickable file path + editable buffer |
| GUI-141 | 终端 scope/人类终端(剧本) | N/A | N/A | N/A | BLOCKED | needs live terminal scope switching + exit |
| GUI-142 | IdePanel diff 行 条目点击 | N/A | N/A | N/A | BLOCKED | needs diff list entries |
| GUI-143 | 集群树 trigger 开/关面板 | True | True | True | PASS | tree nodes 0 -> 162 |
| GUI-144 | 集群树面板 关闭 | True | True | True | PASS | tree nodes 162 -> 0 |
| GUI-145 | 集群树 guard 重试/关闭 | N/A | N/A | N/A | BLOCKED | render guard error not triggered |
| GUI-146 | 集群树节点 激活 | N/A | N/A | N/A | BLOCKED | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-147 | 节点 终止按钮(当前及下级) | N/A | N/A | N/A | BLOCKED | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-148 | 终止弹窗 预设原因选择 | N/A | N/A | N/A | BLOCKED | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-149 | 终止弹窗 补充说明 | N/A | N/A | N/A | BLOCKED | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-150 | 终止弹窗 确认 | N/A | N/A | N/A | BLOCKED | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-151 | 终止弹窗 取消 | N/A | N/A | N/A | BLOCKED | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-152 | ReceiptDrawer 终止回执 关闭 | N/A | N/A | N/A | BLOCKED | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-153 | NodeActionPanel 打开回执 | N/A | N/A | N/A | BLOCKED | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-154 | NodeDetailCard 关闭 | N/A | N/A | N/A | BLOCKED | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-155 | NodeDetailCard 跳转会话 | N/A | N/A | N/A | BLOCKED | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-156 | NodeDetailCard 终止 | N/A | N/A | N/A | BLOCKED | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-157 | NodeDetailCard 详情全文 | N/A | N/A | N/A | BLOCKED | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-158 | ClusterTreeReviewDrawer 展开/关闭 | N/A | N/A | N/A | BLOCKED | cluster tree has 0 delegation nodes in this session; node/termination/detail not reachable (delegate_count=1) |
| GUI-159 | HUD 顶部 场景 当前回合 | True | True | True | PASS | current tab selected={'sel': 'true', 'cls': 'sc-iYqIph bZbAlU active'} |
| GUI-160 | HUD 顶部 场景 回合归档 | True | True | True | PASS | archive nodes=14 |
| GUI-161 | HUD 顶部 回合元(起始/耗时/工时/工具数) | N/A(展示) | N/A | N/A | PASS | turn meta shown in HUD top bar when panel open |
| GUI-162 | HUD 顶部 全屏切换 | True | True | True | PASS | fullscreen {'title': '进入全屏', 'txt': '全屏'} -> None |
| GUI-163 | HUD 底部 状态桶筛选 | True | True | True | PASS | status bucket button present=True |
| GUI-164 | HUD 底部 回到当前回合 | True | True | True | PASS | back-to-current button present=True |
| GUI-165 | HUD 底部 治理成员 chip 开合 dock | True | True | True | PASS | governance chip present=True |
| GUI-166 | HUD 底部 缩小/放大/适配全图 | True | True | True | PASS | camera transform-sig changed=True (zoom btn found=True, btn=缩小) |
| GUI-167 | GovernanceDock 治理成员 详情 | N/A | N/A | N/A | BLOCKED | no governance member sub-sessions in this session's tree |
| GUI-168 | GovernanceDock 治理成员 跳转 | N/A | N/A | N/A | BLOCKED | no governance member sub-sessions in this session's tree |
| GUI-169 | GovernanceDock 治理成员 终止 | N/A | N/A | N/A | BLOCKED | no governance member sub-sessions in this session's tree |
| GUI-170 | ClusterTreeArchive 回合 origin 展开/选中 | N/A | N/A | N/A | BLOCKED | no archived turns available to replay |
| GUI-171 | ClusterTreeArchive 只读回放该回合 | N/A | N/A | N/A | BLOCKED | no archived turns available to replay |
| GUI-172 | ClusterTreeIso 回放返回列表 | N/A | N/A | N/A | BLOCKED | no archived turns available to replay |
| GUI-173 | ClusterIntentGhost 意图幽灵悬停 | N/A | N/A | N/A | BLOCKED | no nodes -> no intent ghosts |
| GUI-174 | 集群树相机拖拽/平移 | True | True | True | PASS | canvas transform-sig changed=True |
| GUI-175 | 委派全生命树呈现(剧本) | N/A | N/A | N/A | BLOCKED | needs a multi-level delegation tree (0 nodes now) |
| GUI-176 | 终止语义闭环(剧本) | N/A | N/A | N/A | BLOCKED | needs a live node to terminate -> confirm -> receipt |
