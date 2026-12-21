# 第二批② 工作区根 UX A+B —— 实现/测试证据

> 角色：product-wiring group lead（组级语义层/中层）。时间：2026-12-08。
> 授权：人类 2026-12-08「②工作区根 UX A+B」。只写授权文件；不改内核/public/.eureka/rules；未重启共享栈。
> 说明：本节点为**重试**（上次派发因服务过载失败）；以下为最终实现与证据。

## 0. 三项纪律召回（本节点）

- **翁法罗斯之环（M4-ringofamphoreus）**：我是 product-wiring group lead；节点=②工作区根 UX A+B 落地；执行 M4 §五修复拓扑 + §八证据留痕；产物=本 RESULTS + 快照 + 变更档；证据=本目录。
- **石心十人（TSL = cross-branch-coordination）**：执行 §五步0 检测 + 授权边界（逐文件/区段）；禁碰 `Sessions.tsx`/`SessionService.ts`/`EurekaAgentService.ts:1513`；未越界、未启共享栈。
- **lelouch（G0）**：角色=中层（组过小收缩为叶直接执行）；自建产物须独立核对，本文件不自闭合。

## 1. 逐文件改动（均在人类授权内）

| 文件 | 改动 | 授权 |
|---|---|---|
| `src/renderer/src/hooks/agents/useAgents.ts` | 新增导出纯函数 `pickDefaultAgentId(agents, defaultAgent)`：defaultAgent(命中) → eureka agent → agents[0] | 逐文件 ✔ |
| `src/renderer/src/pages/agents/AgentPage.tsx` | import `pickDefaultAgentId`；`useSettings` 取 `defaultAgent`；默认选择 effect 由「盲取 agents[0]」改为确定性 `pickDefaultAgentId` | 逐文件 ✔ |
| `src/renderer/src/pages/agents/components/AgentChatNavbar/SessionWorkspaceMeta.tsx` | 显性化：加「工作目录」标签（复用既有 `agent.session.accessible_paths.label`）+ 整块可点（role=button）+ `data-workspace-root/kind`；data-dir/空根显示警示（TriangleAlert + `data-workspace-warn`，tooltip 复用 `default_hint`） | 逐文件 ✔ |
| `src/renderer/src/pages/agents/__tests__/workspaceRootUX.test.tsx`（新） | A: pickDefaultAgentId 5 用例；B: SessionWorkspaceMeta 4 用例（path/data-fallback/empty/切换同步） | 测试（见 §5 闸门说明） |
| `src/renderer/src/pages/agents/__tests__/AgentPage.f21r8f2.test.tsx` | **测试替身必要同步**：`useAgents` mock 补 `pickDefaultAgentId`（AgentPage 新增该 import；tests agents=[] 不调用） | 测试（见 §5 闸门说明） |

**未改**（授权但判定不必要，理由见变更档）：`AgentService.ts`、`BaseService.ts`、`AgentContent.tsx`、`AgentSessionInputbar.tsx`。

## 2. A：默认 `#/agents` 根=项目根（机制）
- eureka agent 建行即 `accessible_paths:[projectRoot]`，`projectRoot = EUREKA_PROJECT_ROOT || getProjectRoot()`（`AgentService.initEurekaAgent`，既有代码）。
- `AgentPage` 默认选择优先 eureka agent（`pickDefaultAgentId`）→ 默认 `#/agents` 新会话继承项目根，**不再落 `Data/Agents/t-default`**。
- 未改 BaseService 兜底语义（避免把内建模板 provision 到仓库根、且不"粗暴改所有 agent"）；code-agent 空根仍按既有 data-dir 兜底 + B 的 UI 警示。

## 3. B：选择器显性化
- 显示：「工作目录: <末段目录名>」，tooltip=完整路径；整块可点（可切换）。
- 空根：显示「添加目录」+ 警示；data-dir 兜底：显示警示（`data-workspace-kind="data-fallback"`）。
- 切换：点击 → `window.api.file.selectFolder` → `updateSession({accessible_paths: promoteAccessiblePath(...)})`（所选前置为 [0]；workspacePathsSync 同步既有逻辑不变）。
- 不触碰附件/`@` 语义（未改输入区；`@` 仍为附件/引用路径）。

## 4. 测试与 typecheck（命令 + 结果）

命令（经 Python subprocess，cwd=cherry）：`node node_modules/vitest/vitest.mjs run --project <p> <file>`；`tsgo -p tsconfig.web.json --composite false`。

| 套件 | project | 结果 |
|---|---|---|
| `workspaceRootUX.test.tsx`（新） | renderer(jsdom) | **9/9 PASS** |
| `SessionWorkspaceMeta.test.tsx`（既有回归） | renderer(jsdom) | **4/4 PASS** |
| `AgentPage.f21r8f2.test.tsx`（既有回归，含 mock 同步） | renderer-browser(Chromium) | **6/6 PASS** |
| typecheck:web | — | **改动/新增文件 0 错误**（仅 4 条既有无关：SemGuiSidebar/SemGuiInputbarTools/remarkClickableFilePaths） |

**DOM 断言（B，来自 workspaceRootUX.test.tsx）**：
- 项目路径 → `[data-workspace-kind="path"]`、`[data-workspace-root="D:/repo/project"]`、无 `[data-workspace-warn]`；
- data-dir 路径 → `[data-workspace-kind="data-fallback"]` + `[data-workspace-warn="1"]`；
- 空根 → `[data-workspace-kind="empty"]` + 「添加目录」+ `[data-workspace-warn="1"]`；
- 切换 → `selectFolder` 调用 1 次 + `updateSession({accessible_paths:['D:/repo/project', 原路径]})`。

**A 断言**：`pickDefaultAgentId([codeAgent+eureka]) === eureka id`；`defaultAgent` 命中优先；不命中回退 eureka；无 eureka→agents[0]；空→null。

## 5. 闸门/合规说明（测试文件）
- 人类授权为**生产逐文件**（5 文件 + 2 区段令牌），**未单列测试文件**。为满足需求 4 的测试项，新增 `workspaceRootUX.test.tsx` 并对既有 `AgentPage.f21r8f2.test.tsx` 做**必要 mock 同步**（否则该既有套件因 AgentPage 新增 `pickDefaultAgentId` import 而 ESM link 失败）。
- 两项均为**测试-only、最小、可回退**；若审阅方认定需另行授权，请裁决保留或回退（回退方式：删新测试文件 + 还原 f21r8f2 的 mock 一行）。

## 6. 残余 / 未闭合（如实）
1. **真机 dev 端到端：BLOCKED**——kernel 23336 / bridge 8770 可能在线，但 cherry vite 5173 / CDP 9333 未起；按规则不启新栈、不重启共享面；A 的“新会话真实核 workspace_root=项目根”未在真机跑通（本轮以纯函数 + 组件级 DOM + typecheck 取证）。
2. **`EUREKA_PROJECT_ROOT` 显式非法路径未在主进程校验**——`initEurekaAgent` 仍用 `env||getProjectRoot()`（正常情况 getProjectRoot 为有效仓库根）；env 指向不存在目录时未自动回退。未改 AgentService（避免 provision 副作用/最小变更）。建议后续在 `initEurekaAgent` 加 `existsSync+isDirectory` 校验并回退，或由人类确认可接受。
3. **自定义 agent 不受影响**：未改 BaseService/AgentService；自定义 code-agent 根语义不变；默认选择仅在无 activeAgentId 且列表含 eureka 时切到 eureka（用户手动选择仍即时生效）。
4. **测试文件授权**：见 §5（新增/同步测试文件需审阅确认）。

## 7. 改后 SHA256
- `AgentPage.tsx` `2c60d62d081df04bc5af4f795390718d7429c3deffb30a91e807d46e1091f557`
- `SessionWorkspaceMeta.tsx` `4801f1d8e05371d3c6c8ea4836b6895cec069c56173e616162be2234ac1be20c`
- `useAgents.ts` `f3e966cfb0c8af5f6782e592431d736f9b103651a8ed049a98f1c8fcd8b1eede`
- `workspaceRootUX.test.tsx` `d0c8ad0d85107c49dc43738c0d8bf4ede30476b7a7f22dacc2c265d338b40449`
- `AgentPage.f21r8f2.test.tsx` `f0d5441b8891f9515cd8d5bd78a2ed97a7fb22b3113675c343a61e738fae2c56`
- 改前快照：`test_reports/search_contract/workspace_root_ux_impl_20261208T170414Z/snapshots/`（含 SHA256SUMS）
