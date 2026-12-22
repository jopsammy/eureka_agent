# Eureka Agent 1.0.0-n 打包报告（PACK_REPORT）

- **日期**：2026-12-22
- **版本**：`1.0.0-n`
- **版本变更**：`cherry-studio-v1.9/package.json` 的 `version` 由 `1.0.0-m` 改为 `1.0.0-n`（仅此字段；本叶未改业务源码逻辑）
- **旧 dist 归档**：原 `cherry-studio-v1.9/dist`（`1.0.0-m` 构建，2,447 files / 3,228,400,702 bytes，setup `806,599,078 bytes` / sha256 `e59f5f4aecabc32fa16e24b43313469ea5ef8dc858fb8622a739434ea782d5a7`）已整目录移动至 `D:\eureka_agent_archive_20261222\external\cherry-artifacts\dist-1.0.0-m-20261222\`；源路径已不存在，归档 setup 保留且 sha256 一致。

## 修复摘要

### 1.0.0-m 基座（会话 / 工作仓 / 404）

1. **幽灵 `eureka` 清理**：无标题/无 kernel 的历史 `eureka` 目录幽灵行在 heal 阶段 tombstone；mirror 无 title 回退中性占位名 `未命名`；真实有 kernel 用户会话与自定义名不误伤。
2. **mirror 命名与共享目录复用**：幂等命中安全补名并同步目录；共享目录已有同 kernel live root 行时复用目录行，不插本地 mirror；占位名自愈。
3. **目录重复与错仓收敛**：同 kernel 重复组跨实例确定性选 keeper，tombstone 其余目录行并收敛本地 id；错仓行自证/列表过滤/upsert 守卫。
4. **`getSession` 多仓可打开**：增加 `workspaceKey` hint/候选链，支持非默认仓/跨实例/TUI-only 行物化与 shadow id 收敛。
5. **404 重选防护**：记录失败 session，自动重选排除失败/archived 行；工作仓切换后解除拉黑。
6. **`AgentChat` 空态 shell**：无 active session 保留 Navbar、右侧 Sessions、IDE Dock 与空态提示；输入栏等会话相关块条件渲染。
7. **IDE roots 守卫**：`useAccessiblePathsIdeSync` 以 sessionId/baseline/desired roots 守卫旧订阅与重建 echo，空会话清 roots。

### 1.0.0-n 幽灵会话根治

1. **root kernel mirror 门禁**：`registerKernelMirrorSession` 仅允许显式 fork 信号（`sessionKind='fork'` / `forkParentSessionId` 非空 / fork 标题形态）的新 root 创建本地 mirror 与目录行；非 fork root 事件/reconcile 直接 skip（不插本地、不写目录、不 sync）；已有 live 行幂等复用，tombstone 永不复活。
2. **ghost 用 tombstone 而非改名**：`healGhostMirrorSessionsOnce` 对 ghost 目录 root 行执行 tombstone；占位名不再以改成 `未命名` 的方式伪装清理；旧随机 id / deterministic ghost 按证据规则清理或保守保留。
3. **本地隐藏与打开拒绝**：本地列表/门控 `excludeGhostRootMirrorSql` 无条件排除 ghost root mirror；`getSession` / `materializeDirectoryShadow` 对 ghost root mirror 与 ghost 目录行拒绝，不造 shadow；`listGateSessions` 同步过滤。
4. **真实行 / fork / TUI 保留**：真实 UI `未命名`、显式 fork 标题与无 title fork 信号（配置持久化 + 后续补名）、TUI deterministic 且 `agent_id=''` 行按各自规则保留；TUI `eureka` 仅改善为 `未命名`。
5. **fork 字段全链路透传**：`EurekaAgentService` 提取并映射 `session_kind` / `fork_parent_session_id`，事件、map、sparse 补字段、reconcile、gap heal 全链路保留。
6. **桥默认名与 agent_id**：`u0_http_bridge.py` 无 title 新建目录行默认名改为 `未命名`；目录行 `agent_id` 统一为空（含自定义 `agent_*`），`agent_type` 保留原 agent 参数，TUI 自定义 agent 可列出且互不串行。

## 独立复核结论（按记录实写）

- 记录来源：`archive/epoch-1-trae/documents/20261222_模块0_幽灵会话根治.md` §六 / §七。
- **第五轮独立复核无 BLOCKER / P1 / P2**；P2-A/P2-B/P3 收口项已回修并补测试。
- **主线程独立复跑**：`138 + 23 + 43 + 38 = 242 tests` 通过（不采信子代理自述）。
- **实现者侧记录**：main `235 passed`、renderer `82 passed`、Python `23 tests OK`。
- **live DB 副本 dry-run（三仓只读副本）**：`eureka` live=0；fork live 保留 40；视频仓真实 `未命名` 会话保留（`session_1797914551923_t2xadjkt1` live+visible，旧 mirror 目录行 tombstone 且本地 mirror 收敛剥离）；旧随机 ghost `getSession` 放行 0（checked 1092）；可见目录引用本地 ghost id / 孤儿=0；可见重复 kernel=0；残留 live ghost=0。
- 本叶未重新执行测试，以上数字引用实现者/复核记录，不冒充本叶独立测试结果。

## Preflight（`node.exe scripts/packaging-preflight.js`，cwd `cherry-studio-v1.9`）

- 执行方式：Python subprocess（`creationflags=0x08000000`，timeout 600s）
- 结果：`rc=0`，耗时 `2.16s`
- 汇总：**PASS=329 WARN=3 FAIL=0**
- WARN（均为过滤断言源不存在提示，非阻断）：
  - `modules/模块0_核适配层/data/cui/ROOT`
  - `modules/模块14_崔判官系统/cui/native/target/release/deps`
  - `modules/模块17_anyaforger-system/.pytest_cache/v/cache/lastfailed`
- 完整日志：`release/1.0.0-n/preflight.log`；未发现旧 stage 版本告警，打包由 before-pack 刷新 staged runtime。

## 打包

- 方式：`python run_pnpm.py pack:win:x64`（仓库根；标准路径一次成功，未使用 `ELECTRON_BUILDER_COMPRESSION_LEVEL=5` 降级，未重试）
- 返回码：`PACK_RC=0`
- 耗时：`376.10s`
- 日志：`release/1.0.0-n/pack.log`（含 `EXIT_CODE = 0`；无 7za / timeout 失败记录）

## 产物验证

- 路径：`D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-n-x64-setup.exe`
- 大小：`806,608,458 bytes`
- mtime：`2026-12-22T16:58:42.7553266+08:00`
- sha256：`066d5ee2db8c2489d3eee7703a22077bee480c2416ca9f52aa5bb1bda6f72f1f`
- VersionInfo：`FileVersion=1.0.0-n`、`ProductVersion=1.0.0-n`、`ProductName=Eureka Agent`、`CompanyName=Eureka Agent`、`FileDescription=A powerful AI assistant for producer.`
- `dist` 顶层：`Eureka-Agent-1.0.0-n-x64-setup.exe`、`builder-debug.yml`、`win-unpacked`；共 2,447 files / 3,228,431,486 bytes
- `win-unpacked/Eureka Agent.exe`：FileVersion `1.0.0-n`、ProductVersion `1.0.0.0`、大小 `222,939,136 bytes`
- 旧归档校验：`dist-1.0.0-m-20261222/Eureka-Agent-1.0.0-m-x64-setup.exe` 保留，sha256 `e59f5f4aecabc32fa16e24b43313469ea5ef8dc858fb8622a739434ea782d5a7`

## out / staged 核对

- `cherry-studio-v1.9/out/main/index.js`：`27,410,599 bytes`，mtime `2026-12-22T16:52:36.907154`，sha256 `027882bf9cb1ed7726d0717af33cc0a2f5b78d508720f716f4ddd473f8c07616`
  - 命中根治标记：`healGhostMirrorSessionsOnce`、`isForkSessionTitle`、`isForkMirrorSignal`、`isForkConfigurationSignal`、`stripMirrorStructureFromConfiguration`、`isGhostRootMirrorLocalRow`、`isGhostDirectoryMirrorRow`、`excludeGhostRootMirrorSql`、`ghostRootMirrorSql`、`findRootSessionByKernelIdIncludingDeleted`
  - 同时命中 `1.0.0-m` 基座标记：`chooseDuplicateKeeperId`、`convergeLocalSessionIdToKeeper`
- `cherry-studio-v1.9/out/renderer/assets/AgentChat-CxS8oYvG.js`（`308,023 bytes`，sha256 `2bdbc8e1d1cb8856da3d779ec33dc98bec6580372c107f7a975fc360d0c77628`）：命中 `agent-chat-empty-session`
- staged `resources/runtime` 已由 before-pack 刷新：`cherry-studio-v1.9/resources/runtime/manifest.json` mtime `2026-12-22T16:53:07.692565`，`generatedAt=2026-12-22T08:53:07.670Z`（UTC），sha256 `a0502ea26dc4e04e7d08079fff0930101cc6546d64d7b3aadbd7541c2910cb07`
- staged 与 dist `resources/runtime/manifest.json` 同 sha；组件版本：`bridge_guardian=1.0.0-n`、`templates=1.0.0-n`、`modules=1.0.0-n`、`public=1.0.0-n`；`modulesMirror` 20 模块 / 920 文件 / 31,351,050 bytes
- `dist/win-unpacked/resources/app.asar`：`224,278,654 bytes`，mtime `2026-12-22T16:54:22.674116`，sha256 `def919c5f080a0782a9dfe033ec41ca74121f6567bf9c9a2ba6777fa8cb49725`；raw 扫描命中 `healGhostMirrorSessionsOnce`、`isForkSessionTitle`、`isForkMirrorSignal`、`excludeGhostRootMirrorSql`、`agent-chat-empty-session`、`1.0.0-n`

## 仓库状态 / 边界

- `cherry-studio-v1.9/dist/`、`out/`、`resources/runtime/` 均为 ignored，无跟踪构建产物；未 commit / push。
- `git status --short` 包含：本次幽灵会话根治源码/测试（`SessionService.ts`、`workspaceSessionDirectory.ts`、`EurekaAgentService.ts`、7 个相关测试文件、`u0_http_bridge.py`、`test_u0_session_catalog.py`）、`cherry-studio-v1.9/package.json`、变更档 `archive/epoch-1-trae/documents/20261222_模块0_版本号1.0.0-n.md` 与 `20261222_模块0_幽灵会话根治.md`、`release/1.0.0-n/`；未发现构建产物跟踪或密钥。
- **`test_reports/` 核对**：顶层为 `.gitkeep`（tracked、未修改）与既有 ignored `instances/`（既有运行态，早于本次打包，`git status --short -- test_reports` 为空）；本次打包未新增/修改 `test_reports/` 文件。
- 无关脏改动保留未动：`.eureka/config/mode_switch.jsonl`、`modules/模块i_EurekaProkaryon/contracts/provider_contract.json`、`.eureka/documents/20261222_模块0_修复本机opencode启动与桌面批处理.md`、`evidence/README.md`、`evidence/_preserved_raw_20261222/`；未触碰 `public/` 与 `.eureka/` 源，未杀/重启 dev / 核 / 桥。

## 残余 / 待人类

- 真实 UI `eureka` + 同 kernel 本地 mirror 重复边界仍由保守证据规则约束；若出现更复杂真实用户证据形态需后续任务加严。
- 远端无本地 mirror 证据的随机 `eureka` 行按保守策略保留（不误删/误拒）；如需区分无证据 ghost 需引入更强 origin 字段。
- 无 location 的 TUI 行不进 GUI（既有设计边界）；跨实例 live 清理/收敛待目标机或实际重启后观察验证。
- `typecheck` 既有基线未在本叶重跑：node 20 errors / web 9 errors（另历史 fresh web 23 errors 口径）。
- 目标机安装 `1.0.0-n`、首启、实机 UI 验收、干净机与签名信任链待人类执行。
- 未执行 git commit/push。
