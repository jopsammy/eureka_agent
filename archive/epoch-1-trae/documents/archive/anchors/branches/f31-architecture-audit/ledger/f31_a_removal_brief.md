# f31-A · SD-1=A 移除 code / openclaw 两簇（执行叶交付件）

> **锚位**：f31 追加批 **F31-A（执行叶）** 交付件——消费人类二次裁决 `ledger/second_decision_f31.md` **SD-1 = A（移除两簇）** 与 `ledger/w3g_p1_67_triage.md`。
> **性质**：**执行记录 + 证据索引**。本件只登记「删了什么 / 怎么验的 / 残余什么」；**不宣称 f31 闭合、不宣称 CP6 闭合**。
> **对象**：`/code`（外部 CLI）簇 = P1-B-011/016/037/056 + `P1-B-091`（claude-code 选项）；`/openclaw`（第三方 gateway）簇 = P1-B-012/025/039/057。
> **写面（本叶实际）**：`cherry-studio-v1.9/src/renderer/src/{Router.tsx, components/app/Sidebar.tsx, pages/launchpad/LaunchpadPage.tsx, pages/code/**, pages/openclaw/**, store/codeTools.ts, utils/__tests__/lazyWithReload.test.ts}` + `test_reports/f31/snapshots/20261108_code_openclaw/**` + `test_reports/f31/f31a_removal/**` + f31 四锚/note append + `.trae/documents/20261108_模块0_f31移除外部agent入口.md`。
> **禁触（已遵守）**：`CodeToolsService.ts` `run()`（L950 spawn）、claudecode 服务本体、`opencode/**`、`public/**`、23333/共享核/桥、`current-note.md`、`DECISION_SHEET.md`、`modules/**`、`.trae/rules/**`。
> **时间**：2026-11-08。

---

## 〇、三段交接（rules-5 §二）

| 段 | 内容 |
|---|---|
| (1) 工程过程 | 读 SD-1 裁决卷 + w3g triage + cherry 写面 + 四锚原文 + 目标源文件 → **改前快照**（17 文件 + SHA256）→ 编辑 Router/Sidebar/Launchpad/store → 删除两页面目录 → 更新相关契约测试计数 → `tsgo typecheck:web`（exit 0）→ grep 入口 0 可达验证 → 落证据与本件 + 追加四锚/note + 模块变更档。 |
| (2) 交接状态 | **本叶动作 = 已完成（叶级）**；**未越级宣称 f31 / CP6 闭合**。删除 = 2 目录 + 路由/入口；修改 = 5 文件；相关测试 = 1 文件（计数 12→10）。**残余孤儿 = CodeToolsService / OpenClawService(主进程) / store.openclaw / useCodeTools 等**（见 §六）。 |
| (3) 最终结果 | `typecheck:web` exit 0；Router/Sidebar/Launchpad 对 `/code`、`/openclaw`、`code_tools` 命中 **0**；两页面目录 **不存在**；测试引用 = 0；lazyWithReload 契约 12→10。证据 = `test_reports/f31/f31a_removal/{verify_grep.txt,verify_residual.txt,summary.json}` + 快照清单。 |

---

## 一、裁决与授权依据

- **人类二次裁决**：SD-1 = **A（移除两簇）**（`ledger/second_decision_f31.md §三/§四`；§4.11 奠基性取舍）。
- **写面授权**：本叶由主线程以 **F31-A 执行叶**委派，任务包**逐文件列名**了本次写面（Router / Sidebar 145-159 / Launchpad / pages/code / pages/openclaw / store/codeTools / 相关 tests）。此为人类二次裁决后的一次性执行授权；**不外推**到未列名 cherry 文件。
- **s0401 写前闸门**：场景归类 = **受控 cherry 写面 + 跨簇破坏性删除**；判定 = **ALLOWED（人类一次性逐文件列名授权）**；边界 = 仅列名文件/目录；未列名文件（config/sidebar、types、TabContainer、SidebarIconsManager、migrate、main 服务等）**不写**，列为残余。
- **G-f31-1（破坏性门）**：已先做改前快照（§二）兜底；回退 = 从快照恢复（§七）。

---

## 二、改前快照（`test_reports/f31/snapshots/20261108_code_openclaw/`）

- `SHA256_MANIFEST.json`（17 项：relpath + sha256 + bytes），文件按原相对路径保留副本。
- 关键 SHA256（改前）：

| 文件 | SHA256（改前） |
|---|---|
| `Router.tsx` | `E5C84008CA3ACBEDB9735386FB8B13436490C9F5882E0E5C05C359E4DE8B89AB` |
| `components/app/Sidebar.tsx` | `9C1E6931B9218F5859A7C2EB27A496CA765C73832F24AC8439B578EA3A3CD46C` |
| `pages/launchpad/LaunchpadPage.tsx` | `00F9A24C7CD9EA536C8D059994CE23F2EB26C16B1A60FD3404C94ADD246BFCFD` |
| `pages/code/CodeToolsPage.tsx` | `E399B165153731C9BE15E42AF083064BD44FF5FDE37E2AF1803085B290FAEAB3` |
| `pages/code/index.ts` | `4BCBAA16A8EB78B47ACCB3B9AACF8A18A4E9C8BBB3F1550A3502C0433B4C6D2D` |
| `pages/code/__tests__/index.test.ts` | `C5D6D7A7FFEC44A8A8978DD8ED6D65E606D994F946FFC27D849ADEB044007A00` |
| `pages/openclaw/OpenClawPage.tsx` | `3699E2FAA543E055F8654D93A8429172641209820B0054B7E49695D61DADDA3F` |
| `pages/openclaw/index.ts` | `26F1FB3A62C5A1FF799BB9E79E86DA427372D95F55BADD78BA0BDEF66191AB9D` |
| `pages/openclaw/components/UpdateButton.tsx` | `FC7AF851BAA15861FF82A2CC717440A5C178DD9A9747C9EE076F65EB5FF8B288` |
| `store/codeTools.ts` | `4A24C8ED15C0D113FB4416B93BB2B796BA8E1C68D6FE8EF77F6EC3935F46C461` |

- 另附录参考面（store.openclaw / store.index / config.sidebar / types.index / TabContainer / i18n.label / SidebarIconsManager）快照，供残余处置批次使用。
- **回退法**：将快照对应文件复制回 `cherry-studio-v1.9/src/renderer/src/...`；两目录按快照重建。

---

## 三、删除清单（对象实体）

| # | 对象 | 动作 | 证据 |
|---|---|---|---|
| 1 | `cherry-studio-v1.9/src/renderer/src/pages/code/**`（CodeToolsPage.tsx / index.ts / __tests__/index.test.ts） | **整目录删除** | `Test-Path` = False；快照在案 |
| 2 | `cherry-studio-v1.9/src/renderer/src/pages/openclaw/**`（OpenClawPage.tsx / index.ts / components/UpdateButton.tsx） | **整目录删除** | `Test-Path` = False；快照在案 |
| 3 | `Router.tsx` `/code`、`/openclaw` 路由 + 两 lazy import | 删除 | grep 0 |
| 4 | `Sidebar.tsx` `code_tools` / `openclaw` iconMap + pathMap 项 + `Code` / `OpenClawSidebarIcon` import | 删除 | grep 0 |
| 5 | `LaunchpadPage.tsx` code/openclaw 卡片 + `Code` / `OpenClawIcon` import | 删除 | grep 0 |
| 6 | `store/codeTools.ts` `claude-code` 选项（selectedModels / environmentVariables 两处 + fallback） | 最小删除（默认项/环境变量/回退表各去 1 键） | grep `claude` = 0 |

> **P1-B-091 消解**：`CodeToolsPage`（唯一暴露 claude-code 选项的 UI）整页移除；store 内 `claude-code` 键一并移除。`@shared/config/constant` 的 `codeTools.claudeCode` 枚举**保留**（`CodeToolsService` 消费、且任务明令不触 claudecode 服务本体）。

---

## 四、修改清单（保留对象）

| 文件 | 改动 |
|---|---|
| `Router.tsx` | 删 `CodeToolsPage` / `OpenClawPage` lazy import 与两 `<Route>`；其余路由不变。 |
| `components/app/Sidebar.tsx` | 删 `code_tools` / `openclaw` 的 iconMap、pathMap 项；删 `Code`、`OpenClawSidebarIcon` import；`:74` Madoka 挂点**未动**。 |
| `pages/launchpad/LaunchpadPage.tsx` | 删 code / openclaw 两卡片；删 `Code`、`OpenClawIcon` import。 |
| `store/codeTools.ts` | 删 `[codeTools.claudeCode]: null`、`'claude-code': ''`（initialState）、`'claude-code': ''`（setEnvironmentVariables fallback）。 |
| `utils/__tests__/lazyWithReload.test.ts` | Router 契约断言 `12 → 10` 懒加载点；注释同步（f31-A 注明）。 |
| （结果）`CodeToolsService.ts` | **未动**（`run()` L950 禁触；claudecode 服务本体未动）。 |

**改后 SHA256（留痕）**：

| 文件 | SHA256（改后） |
|---|---|
| `Router.tsx` | `1C99D7FDEB22706D9BBA5022BC9034D33ECDE6D5D62FBBA791CCA…`（全值见 `summary.json`） |
| `Sidebar.tsx` | `D05F82A14036C30601DC0D16665067ADF574E30CEF3CA931AEEF8…` |
| `LaunchpadPage.tsx` | `B27968A83685C017D32574345109C0054AE83BAA1C5F5730E81A8…` |
| `store/codeTools.ts` | `7533E0950E9D88D808146D0E12F1FD5A5F4EACC542122F428339B…` |
| `lazyWithReload.test.ts` | `7737BB9B22B0A12ED567B00D62B6DCA8DE9EA9B469308072B94EE…` |

---

## 五、验证（静态；未跑 live）

| 检查 | 命令/取法 | 结果 |
|---|---|---|
| 类型检查（renderer 全量） | `python run_pnpm.py typecheck:web`（`tsgo --noEmit -p tsconfig.web.json`，经 Python→pnpm 绕过 node 拦截） | **EXIT_CODE = 0** |
| 路由入口 | Router 内 `path="/code"` / `path="/openclaw"` / `pages/code` / `pages/openclaw` | **0 / 0 / 0 / 0** |
| 侧栏入口 | Sidebar 内 `code_tools` / `openclaw` / `'/code'` / `'/openclaw'` | **0 / 0 / 0 / 0** |
| 启动台入口 | Launchpad 内 `'/code'` / `'/openclaw'` / `title.code` / `title.openclaw` | **0 / 0 / 0 / 0** |
| 页面目录 | `Test-Path pages/code` / `pages/openclaw` | **False / False** |
| 测试引用 | 全部 `*.test.*`/`*.spec.*` 对 `pages/code|pages/openclaw|CodeToolsPage|OpenClawPage` | **0** |
| lazy 契约 | `lazyWithReload.test.ts` Router 契约 | 已更新 12→10（typecheck 覆盖） |

- 证据：`test_reports/f31/f31a_removal/verify_grep.txt`、`verify_residual.txt`、`summary.json`。
- **未跑 live**：本叶为 UI 面静态删除，无行为链；未启动 dev/实例，未碰核/桥。
- **未跑 jsdom 渲染测试**：`lazyWithReload.test.ts` 属 jsdom `renderer` project（`AGENTS §4.8` 已定论环境级不可用），本叶不投入 jsdom 修复；其类型/断言已由改动 + `typecheck:web` 覆盖，语义计数已同步。

---

## 六、残余（本叶不处置；登记交后续）

> 以下均**不构成 `/code`、`/openclaw` 可达入口**（路由/侧栏/启动台已 0 可达），属孤儿服务/死映射/配置残留：

| # | 残余 | 位置 | 性质 | 建议 |
|---|---|---|---|---|
| R1 | `CodeToolsService`（含 `run()` L950） | `src/main/services/CodeToolsService.ts` | **孤儿服务**（永久禁触 `run()`） | 保留；另批处置（不得改 run） |
| R2 | `OpenClawService` + IPC handlers | `src/main/services/OpenClawService.ts`、`src/main/ipc.ts` | 孤儿主进程服务（无 UI 入口） | 另批评估（供应链/安全面收敛） |
| R3 | `store/openclaw.ts` + `store/index.ts` reducer | 渲染层 | 孤儿 reducer（无消费者） | 另批（连带 migrate 引用） |
| R4 | `hooks/useCodeTools.ts` + `store/codeTools.ts` | 渲染层 | 孤儿 hook/reducer（claude-code 已移除） | 可保留；另批判定是否随 CodeToolsService 一并退役 |
| R5 | `config/sidebar.ts` `code_tools`/`openclaw`、`types` `SidebarIcon` 成员、`i18n/label.ts` 映射、`TabContainer` case、`SidebarIconsManager` 图标、`migrate.ts` 迁移 | 渲染层 | **死映射/死类型**（无入口；Sidebar 渲染防呆过滤） | 另批清理（需各自写面授权） |
| R6 | `pages/home/.../NavigateTool.tsx` `ROUTE_LABELS['/code'|'/openclaw']` | 渲染层 | 导航标签映射（非入口；`/code` 无路由 → 导航无效） | 另批清理 |
| R7 | `SVGIcon.tsx` `OpenClawIcon`/`OpenClawSidebarIcon` | 渲染层 | 图标定义（R5/R6 移除后成孤儿） | 随 R5/R6 清理 |
| R8 | `aiCore/AiProvider.ts` `buildClaudeCodeSystemModelMessage`、`config/providers.ts` claude-code 注释 | 渲染层 | **非 claudecode CLI**（Claude 模型 API 系统消息） | 与本次无关，不处置 |

---

## 七、回退

- 从 `test_reports/f31/snapshots/20261108_code_openclaw/` 恢复对应文件到原相对路径；两目录按快照重建。
- 回退后 `tsgo typecheck:web` 应回到改前基线。
- **不做清理 = 保留现状**（f31 I2）为最终兜底。

---

## 八、不宣称

- **不宣称** f31 闭合；**不宣称** CP6 闭合；**不宣称** P1 67 项整体闭合。
- **不宣称** 构建全绿超出实际：仅登记 `typecheck:web` exit 0；未跑 electron-vite 全量 build、未跑 live。
- 残余 R1–R8 **未处置**；接受 ≠ 闭合。
- **wall**：静态编辑 + 单次 `typecheck:web`；无 live/无 dev/无核桥；无长轮询装置，无 >5min 测试轮次。
