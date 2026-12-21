# W6-B 交付报告（f29 追加波 W6 · 工程仓初始化核心 · Cherry 主进程）

日期：2026-12-02
角色：W6-B 工作包负责人（叶级闭合）
召回：G0-zero-mask-meta-discipline-ritual（Zero / lelouch）已逐节点召回。

## 1. 改了什么

### 新增
| 文件 | 作用 |
|---|---|
| `cherry-studio-v1.9/src/main/services/EurekaProjectInitService.ts` | 初始化核心：`probe` / `init` / 决策记忆 / 同 root 进程内锁 / 依赖注入（fs、path、userData、templateRoot、now） |
| `cherry-studio-v1.9/src/main/services/eurekaProjectInitIpc.ts` | 六个字面量通道 IPC 注册，统一 `{success,data}` / `{success:false,error}` 信封 |
| `cherry-studio-v1.9/src/main/services/__tests__/EurekaProjectInitService.test.ts` | 12 条单测（含 RED 先证） |

### 修改
| 文件 | 改动 |
|---|---|
| `cherry-studio-v1.9/src/main/index.ts` | 新增 `import { registerEurekaProjectInitIpc }`，在 `await registerIpc(mainWindow, app)` 之后调用一次 `registerEurekaProjectInitIpc()` |
| `cherry-studio-v1.9/src/preload/index.ts` | 新增类型导入 + `unwrapEurekaProject` 拆包助手 + `api.eurekaProject` 对象（`probe/init/getDecision/setDecision/clearDecision/defaultRoot`） |

### 冻结契约落实
- Preload：`window.api.eurekaProject.{probe,init,getDecision,setDecision,clearDecision,defaultRoot}`，**返回纯结果**（preload 拆主进程信封，失败抛 `Error`），与 W6-C 冻结签名逐字一致。
- 通道（main+preload 同值，改的是字面量，未动 `IpcChannel.ts/.js`）：`eureka-project:probe|init|get-decision|set-decision|clear-decision|default-root`。
- `WindowApiType = typeof api`（`preload.d.ts` 已据此推导），新增对象自动进入 `window.api` 类型，无需另改 global.d.ts。

## 2. 关键行为

### probe（top-level only，不递归、不读内容，fail-closed）
- 只 `stat`：根目录、`.eureka`、六对标物（rules/skills/agents/specs/config/documents）、`.trae`/`.opencode`（**点前缀目录**）。
- 根不存在（ENOENT）= 权威缺失（`exists:false`，无 degraded）；根/标物不可读（EACCES 等）= `degraded:'permission'`（`exists`/`pairs` 不具权威）。
- 内置 `probeTimeoutMs`（默认 2000ms）→ 超时 `degraded:'timeout'`。

### init（root=目标工程仓，templateRoot=应用模板根）
- 校验：字符串非空、无 `\0`、绝对路径、无 `..`、目标存在且为目录；任一不满足 → `ok:false, degraded:'unsafe-root'`，**零落盘**。
- 六对标物缺失才建；`specs/config/documents` 建时补 `.gitkeep`；`created` 记录新建目录/文件。
- 模板 `<templateRoot>/.eureka/{rules,skills,agents}` 递归复制：默认**只新增不覆盖**（已存在文件进 `skipped`）。
- `force:true`：覆盖刷新模板内 rules/skills/agents 文件（进 `refreshed`），**不删除**用户额外文件，**只补缺不覆盖** specs/documents/config。
- 模板中名为 `settings.json` 的文件**一律不复制**（`settings.example.json` / `*.schema.json` 允许）。
- 绝不主动触碰 `config/settings.json`、`sessions.index.*`、`documents/**`、`.eureka/.anchors/**`。
- 同 root 进程内串行锁；逐条失败记录进 `failed`，不吞。
- `defaultRoot()` = `EUREKA_PROJECT_ROOT || getProjectRoot()`（空串回落）。

### 决策记忆
- 文件：`<userData>/eureka-project-init-decisions.json`。
- key = 规范化 root（`path.resolve` + win32 统一 `/` + 盘符大写 + 去尾斜杠）；value = `agent-only|initialized`。
- 读容错：缺失/损坏/非法值 → 空表不崩；写：临时文件 + `renameSync` 原子替换，残留 temp 清理。

## 3. 怎么验证

命令经 Python subprocess 调 `node.exe`（本机安全层约束）：

```
node node_modules/vitest/vitest.mjs run --project main \
  src/main/services/__tests__/EurekaProjectInitService.test.ts --reporter=verbose
node node_modules/@typescript/native-preview/bin/tsgo.js --noEmit -p tsconfig.node.json --composite false
```

结果（证据文件见同目录）：
- `vitest_main_run.txt`：**RC 0，12/12 通过**，Duration 1.7s。
- `typecheck_node.txt`：本批新增/改动文件 **0 类型错误**；仅剩 1 条**既存**错误 `src/main/services/idepanel/traceAggregator.ts:308`（与本包无关，未触碰）。

### 单测覆盖
probe（无 `.eureka` / 全量存在 / 不可读 degraded）· init 首次复制（六标物齐、模板一致、`settings.json` 不复制、`settings.example.json` 复制、`.gitkeep`）· 只新增不覆盖 · force 刷新+保留用户额外文件/config/documents · 非法 root 零落盘 · 决策记忆（set/get/clear、规范化、损坏容错、无 temp 残留）· IPC 六通道注册 + probe 信封 · **RED 先证**（直接复制会改变内容，证明「不覆盖」断言非恒真）。

## 4. 残余 / 未闭合

1. **既存类型错误**（非本包）：`traceAggregator.ts:308`，下游如需全绿 typecheck 需另案修复。
2. `probe` 的 `timeout` 分支已实现但未做确定性单测（同步 stat 极难稳定触发超时）；`permission` 分支已测。
3. 未走 `test_entry_adapter.py`（本包为通道 A 开发期单元测试，任务书明确要求直接落 vitest 输出）；单次 1.7s，远低于 ≤5min / RSS 门。
4. 未接真实 Cherry UI（属 W6-C）；本包只保证主进程服务 + IPC + preload 面。
5. 模板根默认 `getProjectRoot()`；打包态若 `EUREKA_PROJECT_ROOT` 缺失由该函数向上探测，未在打包产物上验证。

## 5. 回退点

- 删除 3 个新增文件（Service / IPC / test）。
- `src/main/index.ts`：删 import 行与 `registerEurekaProjectInitIpc()` 调用行。
- `src/preload/index.ts`：删 `EurekaProject*` 类型导入、`unwrapEurekaProject` 助手、`eurekaProject` 对象块。
- 无 `public/`、`.trae/rules/`、`AGENTS.md`、`current-note.md`、f29 四锚改动。

## 6. task_id

本次为上级直接委派；未见 task 工具返回的 `task_id`，**缺失 / 当前不可判定**（未编造）。
