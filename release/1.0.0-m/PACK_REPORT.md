# Eureka Agent 1.0.0-m 打包报告（PACK_REPORT）

- **日期**：2026-12-22
- **版本**：`1.0.0-m`
- **版本变更**：`cherry-studio-v1.9/package.json` 的 `version` 由 `1.0.0-k` 改为 `1.0.0-m`（仅此字段；本叶未改业务源码逻辑）
- **旧 dist 归档**：原 `cherry-studio-v1.9/dist`（`1.0.0-k` 构建，2,447 files / 3,228,341,002 bytes，setup `13c00168ff6b192200c24e3aaab51336b31e0e48560e6e018a178f0949781453`）已整目录移动至 `D:\eureka_agent_archive_20261222\external\cherry-artifacts\dist-1.0.0-k-20261222\`

## 包含的 dev 恶性 bug 修复摘要（基于 1.0.0-k + 工作区修复）

1. **幽灵 `eureka` 清理**：无标题/无 kernel 的历史 `eureka` 目录幽灵行在 heal 阶段 tombstone；mirror 无 title 回退中性占位名 `未命名`；真实有 kernel 用户会话与自定义名不误伤。
2. **mirror 命名与共享目录复用**：幂等命中安全补名并同步目录；共享目录已有同 kernel live root 行时复用目录行，不插本地 mirror；占位名自愈（`healPlaceholderMirrorNamesOnce`）。
3. **目录重复与错仓收敛**：同 kernel 重复组跨实例确定性选 keeper，tombstone 其余目录行并收敛本地 id（重指引用、合并/克隆后删除旧 id）；错仓行自证自愈、列表防御过滤、upsert 一致性守卫。
4. **`getSession` 多仓可打开**：增加 `workspaceKey` hint/候选链（显式 → 本地行 → agent 默认仓 → 本地 distinct workspace），支持非默认仓/跨实例/TUI-only 行物化；shadow id 收敛到请求目录 id。
5. **404 重选防护**：记录 404 失败 session，自动重选排除失败/archived 行；工作仓切换后解除失败拉黑；`effectiveTotal/effectiveHasMore` 统一分页与过滤。
6. **`AgentChat` 空态 shell**：无 active session 不再早退，保留 Navbar、右侧 Sessions、IDE Dock 外壳与空态提示，输入栏等会话相关块条件渲染。
7. **IDE roots 守卫**：`useAccessiblePathsIdeSync` 以 sessionId/baseline/desired roots 守卫旧订阅与重建 echo；空会话时清理 IDE roots，避免旧 roots 回写导致跳仓。

## 独立复核结论（按实现者 / 复核记录）

- 记录来源：`archive/epoch-1-trae/documents/20261222_模块0_dev幽灵会话与工作仓跳转修复.md` §六 / §七。
- **两轮独立复核均无 BLOCKER / P1 / P2**；首轮 P1/P2 逐项回修，二轮复核确认无 BLOCKER/P1/P2；二轮收尾的 P3 项（legacy 无 kernel `eureka` 幽灵清理、目录占位改名条件收窄、repair 重试计数、converge 保留本地额外 IDE roots）已处理并补测试。
- **测试数字（按记录实写）**：
  - main：目标集 5 文件 **167 passed / 0 failed**（`EXIT_CODE=0`：SessionService.sessionDirectory 68 / doubleProjection 13 / BuiltinAgentBootstrap 5 / workspaceSessionDirectory 30 / SessionService.test 51）；目标 + 邻域回归 10 文件 **225 passed / 0 failed**（回修后）。
  - renderer：Sessions / hooks / api 等 13 文件 **103 passed / 0 failed**；AgentChat 6 文件 **87 passed / 0 failed**；最终回修相关 4 文件 43 passed / 0 failed。
  - 红先证（main）：新增/更新用例在实现前失败（末段失败索引 `[13/13]`），实现后全绿；复核回修批未单独保留旧代码复跑 RED 日志（已在变更档说明）。
  - typecheck 基线：`typecheck:node` 20 errors、`typecheck:web` 9 errors（均既有，本次改动/新增测试零新增；另有历史 web 23 errors 口径，未在本叶重跑）。
- 本叶未重新执行测试，以上数字引用实现者/复核记录，不冒充本叶独立测试结果。

## Preflight（`node.exe scripts/packaging-preflight.js`，cwd `cherry-studio-v1.9`）

- 执行方式：Python subprocess（`creationflags=0x08000000`，timeout 600s）
- 结果：`rc=0`，耗时 3.22s
- 汇总：**PASS=329 WARN=3 FAIL=0**
- WARN（均为过滤断言源不存在提示，非阻断）：
  - `modules/模块0_核适配层/data/cui/ROOT`
  - `modules/模块14_崔判官系统/cui/native/target/release/deps`
  - `modules/模块17_anyaforger-system/.pytest_cache/v/cache/lastfailed`
- 完整日志：`release/1.0.0-m/preflight.log`

## 打包

- 方式：`python run_pnpm.py pack:win:x64`（仓库根；标准路径一次成功，未使用 `ELECTRON_BUILDER_COMPRESSION_LEVEL=5` 降级，未重试）
- 返回码：`PACK_RC=0`
- 耗时：`384.66s`
- 日志：`release/1.0.0-m/pack.log`（含 `EXIT_CODE = 0`；无 7za 内存失败）

## 产物验证

- 路径：`D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-m-x64-setup.exe`
- 大小：`806,599,078 bytes`
- mtime：`2026-12-22T15:06:11.2084267+08:00`
- sha256：`e59f5f4aecabc32fa16e24b43313469ea5ef8dc858fb8622a739434ea782d5a7`
- VersionInfo：`FileVersion=1.0.0-m`、`ProductVersion=1.0.0-m`、`ProductName=Eureka Agent`、`CompanyName=Eureka Agent`、`FileDescription=A powerful AI assistant for producer.`
- `dist` 顶层：`Eureka-Agent-1.0.0-m-x64-setup.exe`、`builder-debug.yml`、`win-unpacked`；共 2,447 files / 3,228,400,702 bytes
- `win-unpacked/Eureka Agent.exe`：FileVersion `1.0.0-m`（ProductVersion `1.0.0.0`，大小 222,939,136 bytes）

## out / staged 核对

- `cherry-studio-v1.9/out/main/index.js`：27,389,587 bytes，mtime `2026-12-22T14:59:55+08:00`，sha256 `bf57289dc1339dbeea0f5db858f8399e6da84cf05042e0a8418bafb1457bdf47`
  - 命中新修复标记：`healPlaceholderMirrorNamesOnce`、`chooseDuplicateKeeperId`、`convergeLocalSessionIdToKeeper`、`normalizeCacheDirPath`、`eureka:tier-changed`
  - 未在 main 命中 `agent-chat-empty-session`（renderer 专属标记）
- `cherry-studio-v1.9/out/renderer/assets/AgentChat-BANIrL_4.js`（308,023 bytes）：命中 `agent-chat-empty-session`
- staged `resources/runtime` 已由 before-pack 刷新：`manifest.json` mtime `2026-12-22T15:00:28`，`generatedAt=2026-12-22T07:00:28.270Z`（UTC），sha256 `f417b534fa6b2601938fad30802b511ec0a25ab5bd630f978bcfcf62dc09aee9`；`python313._pth` mtime `2026-12-22T15:00:17`
- staged 与 dist `resources/runtime/manifest.json` 同 sha；组件版本：`bridge_guardian=1.0.0-m`、`templates=1.0.0-m`、`modules=1.0.0-m`、`public=1.0.0-m`；`modulesMirror` 20 模块 / 920 文件 / 31,350,642 bytes
- `dist/win-unpacked/resources/app.asar`：224,257,658 bytes，sha256 `69cc64077724bfb7e06059e1be3523f117356a2402a8d3f101825bbf90e0aa1e`；raw 扫描命中 `healPlaceholderMirrorNamesOnce`、`agent-chat-empty-session`、`1.0.0-m`
- 旧归档校验：`D:\eureka_agent_archive_20261222\external\cherry-artifacts\dist-1.0.0-k-20261222\Eureka-Agent-1.0.0-k-x64-setup.exe` 保留（806,575,014 bytes，sha256 `13c00168ff6b192200c24e3aaab51336b31e0e48560e6e018a178f0949781453`）

## 仓库状态 / 边界

- `cherry-studio-v1.9/dist/`、`out/` 为 ignored，未跟踪构建产物；未 commit / push。
- `git status --short` 非 evidence 部分包含：本次 dev 修复源码/测试（SessionService、workspaceSessionDirectory、BuiltinAgentBootstrap、sessions API、renderer 会话/空态/roots 相关及测试）、`cherry-studio-v1.9/package.json`、变更档 `archive/epoch-1-trae/documents/20261222_模块0_版本号1.0.0-m.md`、本 release 目录；未发现密钥写入。
- 无关脏改动保留未动：`.eureka/config/mode_switch.jsonl`、`modules/模块i_EurekaProkaryon/contracts/provider_contract.json`、`.eureka/documents/20261222_模块0_修复本机opencode启动与桌面批处理.md`、`evidence/README.md` 等；未触碰 `public/`、`.eureka/` 源、未杀/重启 dev / 核 / 桥。
- **`test_reports/` 核对说明**：实际顶层为 `.gitkeep` + 既有 `instances/`（13 个运行态文件，最新 mtime `2026-12-22T13:04:10`，早于本次打包开始 14:59；为既有活跃 dev 运行态、git ignored，非本次生成）。本叶未删除/移动该目录，遵守不触碰运行态/无关状态；本次打包未新增 `test_reports` 测试产物。严格「仅 `.gitkeep`」因既有 `instances/` 不成立，如实登记。

## 残余 / 待人类

- 跨实例 child relay 多实例 live 待验；多实例共享目录收敛需重启 Cherry GUI/加载新代码后生效。
- `typecheck` 既有基线未在本叶重跑：node 20 errors / web 9 errors（另历史 web 23 errors 口径）。
- 目标机安装 `1.0.0-m`、首启、实机 UI（幽灵会话/旧仓残留/404 卡死/跳仓/空态 shell）验收、干净机、签名信任链均待人类执行。
- 未执行 git commit/push。
