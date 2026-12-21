# V23b · dev 深链注册补 `--user-data-dir=<本实例 userData>`

- 日期：2026-11-26
- 角色：f42 cherry 叶（单闭合：让 dev 下的 OS 深链命中**运行中的本实例**）
- 写面：`cherry-studio-v1.9/src/main/services/ProtocolClient.ts`（第 8 文件）+ `test_reports/f42/**` + 变更档（本轮只改 1 个源码文件）
- 人类授权：2026-11-26 追加授权第 8 文件 `ProtocolClient.ts`

## 1. 问题（已实测）

E1 已修：注册表带 app 路径
`"...\electron.exe" "d:\eureka_agent\cherry-studio-v1.9\out-offset-11\main\index.js" "%1"`。
但 **OS 深链仍 FAIL**：`cmd /c start "" "eurekaagent://reveal?..."` 拉起的 electron **不带本实例 `--user-data-dir`**，
在「多开浅隔离（各实例 userData 各异）」下不加入运行中的 `dev-11`，`second-instance` 不被触发，
renderer 收不到 `protocol-data`。
对照实测：同 handler/同命令 + 匹配实例 env + `--user-data-dir=<dev-11 userData>` → renderer 收 1 帧、DOM `deep_link.rs` false→true（链路本身通）。

## 2. 改动面（`ProtocolClient.ts`）

- `resolveProtocolClientPlan` 增可选参数 `userDataDir?: string`：**仅 dev 且 argv≥2** 时，`args = [argv[1], '--user-data-dir=' + userDataDir]`；userDataDir 缺省/空 → 保持 `[argv[1]]`（**不写死路径**）。**packaged 分支不变**（仍单参、不加开关）。
- 新增私有 `resolveUserDataDir(app)`：首选 `app.getPath('userData')`；抛错/为空时回退到等价来源 `process.env.EUREKA_DEV_USER_DATA`；两者皆缺 → `undefined`。
- `registerProtocolClient(app)`：把 `resolveUserDataDir(app)` 传入 plan。scheme `eurekaagent`、`handleProtocolUrl`（mcp/providers/兜底 `protocol-data`）**均不变**。

diff：`V23b_protocolclient.diff`（同目录）。

## 3. 单测 / 红先证（两跑制）

GREEN（`run_f42_tests.py green`，日志 `V23b_green_run.log`）：

```
✓ protocolClient.f42.test.ts (9 tests)   ← 原 7 → 9（新增 V23b 断言）
✓ idePanelHost.reveal.f42.test.ts (7)
✓ eurekaTuiLauncher.f42.test.ts (8)
Test Files 3 passed · Tests 24 passed · rc=0 · 1.3s
```

新增/更新断言（dev）：
- pure：dev + userDataDir → `args === [appPath, '--user-data-dir=<instance>']`；dev 无 userDataDir → `[appPath]`；packaged 即便给 userDataDir 仍 `{execPath:null,args:[]}`。
- wiring：dev 只注册 1 次且 `args` **含** `--user-data-dir=<本实例 userData>`（`toContain`）；并断言通过 `app.getPath('userData')` 取值；packaged 只单参、`args.length===1`（不含开关）。

RED 红先证（`run_f42_tests.py red`，**必须失败**，日志 `V23b_red_run.log`）：

```
× V23b counterfactual: dev args WITHOUT --user-data-dir (old broken) → must fail
    expected [...] to deeply equal [ 'D:/proj/out/main/index.js' ]   (received 含 --user-data-dir)
× V23b counterfactual: packaged DOES carry --user-data-dir (wrong) → must fail
    expected [] to deeply equal [ '--user-data-dir=D:/instances/dev-11/userData' ]
× E1 counterfactual: dev double-registers(2) → must fail (got 1)
× E5 counterfactual: detached===true → must fail (false)
×（其余 4 条既有反事实同样按预期红）
Test Files 1 failed · Tests 8 failed · rc=1 · 1.3s
```

结论：反事实「dev 不带 user-data-dir」实测 `FAIL`（received 含开关）⇒ GREEN 正面断言非恒真。

## 4. 重建与产物 grep（offset 11）

- 命令：`python run_build_11.py`（env `EUREKA_SPECTRUM_OFFSET=11`，`windowsHide`=CREATE_NO_WINDOW，deadline 300s）。
- 结果：`BUILD timed_out=False rc=0 elapsed=15.1s`（`V23b_build.log`）。
- 产物 `out-offset-11/main/index.js`：mtime **2026-11-26 13:25:01**，size 26676212。
- grep（`V23b_build_check.txt`）：
  - `--user-data-dir` ⇒ **count=1**，命中构建块 `if (params.userDataDir) args.push(\`--user-data-dir=${params.userDataDir}\`);`
  - 构建块另含 `function resolveUserDataDir(app$42){ ... app$42.getPath("userData") ... process.env.EUREKA_DEV_USER_DATA ... }` 与 `registerProtocolClient` 传入 `userDataDir: resolveUserDataDir(app$42)`。
  - `resolveProtocolClientPlan` ⇒ 2；`EUREKA_DEV_USER_DATA` ⇒ 5（含 config 侧既有）。
- 改前同产物 `--user-data-dir` **count=0**（见构建前上下文核对）。

## 5. 定向 typecheck（仅改主进程文件）

`python run_typecheck.py`：`node PASS(rc=0,errors=0,11.2s)` + `web PASS(rc=0,errors=0,24.3s)`。

## 6. 诚实边界（重点：userData 获取时机）

1. **userData 获取时机（已核对，可用）**：`@main/config`（`index.ts` 顶部 `import '@main/config'`，先于 `app.whenReady()`）在 `isDev || isSelfIteration()` 时执行
   `app.setPath('userData', resolveDataRoot('user_data', { userData: base }))`（E59：`EUREKA_DEV_USER_DATA` 优先，否则 `<userData>Dev`）。
   `registerProtocolClient(app)` 在 `whenReady` 回调内（`index.ts:373`）调用 ⇒ 此刻 `app.getPath('userData')` 已是被重定向的**本实例目录**。
   dev-11 实测目录 = `d:\eureka_agent\test_reports\instances\dev-11\userData`（`start_dev_state.json.configSeed.path` 佐证）。
2. **dev 无后续覆盖**：`bootstrap.ts:8` 的 `initAppDataDir()` 仅在 `app.isPackaged` 时运行，dev 不执行 ⇒ 无「注册后再改 userData」的时序竞态。
3. **注册表未由本叶改写**：`registerProtocolClient` 在 GUI 启动时才写注册表；本叶**不重启 GUI/桥/核**。故当前 `HKCU\...\eurekaagent\shell\open\command` **仍无** `--user-data-dir`
   （实测：`"...electron.exe" "...out-offset-11\main\index.js" "%1"`）。**重启后**应由运行实例写成含
   `--user-data-dir=d:\eureka_agent\test_reports\instances\dev-11\userData` 的形态；OS 深链端到端复测归装置支。
4. **链路闭合前提（机制已读核）**：`index.ts` 有 `requestSingleInstanceLock()` + `app.on('second-instance', (_e, argv) => { showMainWindow(); handleOpenUrl(argv) })`；
   `handleOpenUrl` → `handleProtocolUrl` → `mainWindow.webContents.send('protocol-data', …)`。故唤起进程与本实例**同 userData** 时走单例 → 转发 → renderer 收帧。
5. **未跑全量测试 / GUI / 未改注册表**：证据止于 定向 vitest（GREEN 24 / RED 8）+ 单文件构建（rc=0，产物含开关）+ 定向 typecheck（node/web rc=0）。
6. **未越界**：未动其他 cherry 文件、`IpcChannel.ts/.js`、`modules/**`、`public/**`、`.eureka/**`、`current-note.md`；未 git；未打印密钥；未按名清场；未启/停桥·核·GUI。
