# D5b 进度台账（append-only）

> f30 B6 D5b 全切实施（2026-10-18）。断点续接凭本文件。
> 快照 = `d5b/pre_change/`（21 文件 + `SNAPSHOT_MANIFEST.txt` sha256 前 16）。
> 裁决基线：G-A 联动 / 单击翻转 / U13 全局左上区 / 写面扩张授权（assistant.ts 白名单行）/ Q4=③切②接线①留 / i18n 4 key。
> 迁移版本核验：`store/index.ts` = 209（未被占）→ 采用 '210'。

- 2026-10-18 21:58 [α-0] 快照 21 文件完成（d5b/pre_change + manifest）。
- 2026-10-18 21:59 [α-0] 先红：写 3 组测试（migrate '210' 用例 / madokaCore 纯净单测 / madokaStatic 静态断言），先跑红基线。
- 2026-10-18 22:05 [α-0] 红基线取证 = `channelA_red_run1.txt`（madokaCore 收集期红 / madokaStatic 7 红 / migrate 关键 2 红）。
- 2026-10-18 22:20 [α-1] 新件落地：madokaCore.ts / EurekaMarkMini.tsx（U3b 决策=品牌 mini mark）/
  EurekaToggle.tsx（动效实装，spec §1-§4 逐条）/ MadokaSwitch.tsx / MadokaRuntime.tsx /
  hooks：useEurekaEngage.ts（自 EurekaQuickStartButton 抽取）/ useBlackboxBringupWatch.ts（G-A）/ useMadokaMode.ts。
- 2026-10-18 22:22 [α-2] store：settings.madokaEnabled（持久；default false）· runtime.madoka.phase（瞬态）·
  migration '210'（icons 清理 + backfill + tabs 防御）· index.ts version 209→210（核验未被占）。
- 2026-10-18 22:24 [α-3] i18n：`eureka.madoka.*` 4 key × 3 主 locale（zh-cn/en-us/zh-tw；不动 D9/D10 键）。
- 2026-10-18 22:26 [α-4] 挂载：Router 两分支 + MadokaRuntime（守卫/首启）；App U6Gate（OFF 不挂 + 机判锚）。
- 2026-10-18 22:28 [β-1] U1 config/sidebar.ts 去 agents · U2 store/tabs.ts 去初始 agents tab ·
  U3a isClosable 仅 home · U3b tab 图标 = EurekaMarkMini · U3c data-tab-id · U3d 火箭挂点移除 +
  开关顶栏最左落位 + 分隔线。
- 2026-10-18 22:29 [β-2] U4 Sidebar.tsx：iconMap/pathMap 去 agents + Partial 化 + 渲染防呆 + data-sidebar-icon +
  左栏顶开关落位。
- 2026-10-18 22:30 [β-3] U6a/U6b SidebarIconsManager：去 agents 映射 + known* 过滤（渲染与拖拽索引用同一列表）。
- 2026-10-18 22:31 [β-4] EurekaQuickStartButton.tsx → 退役垫片（re-export MadokaSwitch）。
- 2026-10-18 22:33 [γ-1] AgentSidePanel.tsx 改写：双 tab 退役 → AgentRow（切换/新建/设置/删除）+ Sessions；
  data-agent-side-panel / data-agent-row；f18a7 测试 mocks 等价加严改编。
- 2026-10-18 22:34 [γ-2] Q4-② TasksSettings 跳经 enter()；Q4-③ NavigateTool:21 删 + assistant.ts 白名单删 /agents。
- 2026-10-18 22:35 [α/β/γ] 全量改动完成，进入通道 A 绿跑。
- 2026-10-18 22:36 [δ-1] 通道 A：绿跑 26/26（`channelA_green_run2/3.txt`）；typecheck node RC0（`typecheck_node.txt`）+ web RC0（`typecheck_web.txt`，首轮两红已修：垫片导出名 / known* TDZ 位置）。
- 2026-10-18 22:37 [δ-2] 回归：`AgentSidePanel.f18a7`（几何断言等价加严改编后）2/2 绿（`f18a7_run1.txt`）；`AgentPage.f21r8f2` 6/6 绿（`agentpage_f21r8f2_run1.txt`）。
- 2026-10-18 22:24~22:29 [δ-3] offset 30 起栈失败：vite 5203 `EACCES/EADDRINUSE`（幽灵套接字，netstat 无条目；非本树，未触碰）→ 受控终止自树（`dev30_launcher_stdout.log`）；改 **offset 31**（5204/9364/23364 实测 BIND_OK；registry 登记）。
- 2026-10-18 22:32 [δ-4] dev-31 起栈就绪（~20s）；器械自检过：自树 14 进程 / 5204 node∈树 / 9364·23364 electron∈树（= runtime_ports pid 24184）/ 共享核·桥 owner ∉ 树（`machinery_owners.json`）。
- 2026-10-18 22:33 [δ-5] 首轮探针红：渲染层停在 onboarding（新实例 userData）→ 探针加「主 UI 就绪」前置步（localStorage onboarding-completed + reload）；另发现探针自身 bug（HashRouter 应查 `location.hash` 而非 `pathname`）→ 修正（run1 存证 `dom_probe_run1_probe-bug.json`）。
- 2026-10-18 22:38 [δ-6] 探针复跑 **全绿 red-green-ok**（`dom_probe_output.json`）：J1 默认 OFF ✓｜J2 无冗余入口 ✓｜J2b 左模式开关在场 ✓｜J3 守卫重定向 ✓｜J5 U6 门控 off ✓｜J6 真实点开关 engage 实况 ✓（state=eureka + #/agents + AgentRow + 无「智能体」标签 + U6=on）｜J4 持久 ON 首启落位 ✓。
- 2026-10-18 22:40 [δ-7] 反向实况：leaving→searching→to-chatbox→idle 全序列 + 落位 #/ + U6=off（`reverse_live_check.json`，red-green-ok）。
- 2026-10-18 22:42 [δ-8] 清场：自树（launcher 36164 `/T`）全终；5204/9364/23364 CLOSED；共享核/桥仍 OPEN；f24 offset-11 未受扰；registry 释放行已登记。
- 2026-10-18 22:43 [δ-9] 补 spec 一致性微调：arcBreath 加入 scale(1→1.05)（对齐 D5b_animation_spec §3 S1-b）。**D5b 全链完成。**
