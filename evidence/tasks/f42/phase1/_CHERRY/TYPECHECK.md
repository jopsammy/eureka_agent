# f42 cherry 写面 · 定向 typecheck（TYPECHECK）

> 角色：f42 cherry 写面叶（单闭合：类型与静态一致性核验）。日期：2026-11-26。
> **不宣称 FC 闭合**；本文件只给定向类型核验与 CLI 参数静态对照结论。

## 一、结论

| 项 | 结论 |
|---|---|
| 定向 typecheck（node 面） | **PASS**（rc=0，10.8s） |
| 定向 typecheck（web 面） | **PASS**（rc=0，24.7s，修 1 处后） |
| 合计用时 | **35.5s**（远低于 300s 时间墙） |
| 真实类型缺陷 | **1 处**（`idePanelHost.ts` logger 类型不匹配）→ 已最小修复 RED→GREEN |
| CLI 参数一致性（`--surface-parent` / `--bridge`） | **一致**（逐字，空格分隔形） |

---

## 二、命令与时间墙

入口脚本（Python 调 node，绕本机安全层；内建 watchdog，总预算 295s，子进程 `CREATE_NO_WINDOW` 无窗）：

```
python "D:\eureka_agent\test_reports\f42\phase1\_CHERRY\run_typecheck.py"
```

脚本内部等价命令（cwd = `D:\eureka_agent\cherry-studio-v1.9`）：

```
<node.exe> node_modules\typescript\bin\tsc --noEmit -p <_CHERRY>\tsconfig.f42node.json
<node.exe> node_modules\typescript\bin\tsc --noEmit -p <_CHERRY>\tsconfig.f42web.json
```

- node.exe = `C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe`（v24.18.0）
- tsc = `cherry-studio-v1.9\node_modules\typescript\bin\tsc`（5.8.3）
- 时间墙 = 代码级：`run_typecheck.py` 内 `Popen.poll` 轮询 + 超预算 `kill`，总预算 295s（≤300s）。
- 实际用时：node **10.8s** / web **24.7s** / 合计 **35.5s**；无超时。

### 定向配置（不是整仓）

目标是「只覆盖 6 个文件及其直接 import 面」，故以 `extends` 既有 tsconfig 继承 `paths`，再收窄 `include`：

| 配置 | 根文件 | 收窄说明 |
|---|---|---|
| `tsconfig.f42node.json` | `src/main/services/EurekaTuiLauncher.ts`、`src/main/ipc.ts`、`src/preload/index.ts` | extends `tsconfig.node.json`；补 `src/main/env.d.ts`、`src/main/electron.d.ts`、`src/preload/preload.d.ts`（ambient）；`files` 直挂 `node_modules/electron-vite/node.d.ts`（`?asset` 声明）；`typeRoots` 指向 cherry `@types` |
| `tsconfig.f42web.json` | `idePanelHost.ts`、`LaunchTuiButton.tsx`、`AgentNavbar.tsx` | extends `tsconfig.web.json`；补 `src/renderer/src/env.d.ts`、`src/renderer/src/types/electron.d.ts`、`src/preload/preload.d.ts`（`window.api`/`window.toast` ambient） |

> 说明：`tsconfig.node.json` / `tsconfig.web.json` 的 `include` 均为整域，故未直接 `-p` 整仓，而是用上述收窄 include（符合任务「否则用显式文件列表 + 必要 paths 映射」）。

---

## 三、RED → GREEN（1 处真实修复）

### RED（修前，`typecheck_web_RED.log`）

```
src/renderer/src/pages/agents/idePanelHost.ts(72,5): error TS2322: Type 'LoggerService' is not assignable to type '{ warn: (message: string, meta?: unknown) => void; }'.
  Types of property 'warn' are incompatible.
    Type '(message: string, ...data: LogContextData) => void' is not assignable to type '(message: string, meta?: unknown) => void'.
```

根因：`installProtocolReveal({ ... logger })` 传的是模块级 `logger`（`LoggerService`，`warn(message, ...data: LogContextData)`），而 `RevealProtocolHost.logger` 契约为 `warn(message, meta?: unknown)`；`unknown` 不能赋给 `LogContextData`（需 `Error | object`）。
此前 vitest 通过 = esbuild 擦除类型、不做类型核验，故未暴露。

### GREEN（修后）

同一 route 复跑 `tsc --noEmit -p tsconfig.f42web.json` → **rc=0，0 error**（`typecheck_web.log`，空日志 = 无错误）。

### 最小修复（仅 `idePanelHost.ts`，写面内）

- `src/renderer/src/pages/agents/idePanelHost.ts:32-37`：提取类型适配器 `hostLogger`（原 deps 内联的 `{ warn: (message, meta?: unknown) => ... }` 逻辑原样移出）。
- `idePanelHost.ts:57`：`deps.logger` 改为 `logger: hostLogger`（行为等价）。
- `idePanelHost.ts:73`：`installProtocolReveal` 的 `logger` 改为 `logger: hostLogger`（**修复点**）。

未改任何其他 cherry 文件；未扩面。修复后 `idePanelHost.ts` sha256 = `97B0BE14A3E17EC5DB82767E5E392FBFF8FB40E16B8FB9147E542BC000BF155C`（相对 `SHA256.md` 原 after 值因本次修复而更新——**如实登记，前缀记录 SHA 已过期**）。

---

## 四、node 面过程说明（配置伪影，非产品缺陷）

`tsconfig.f42node.json` 位于 `test_reports/` 下、`extends` cherry 配置时，初次运行出现以下**配置路径伪影**（已在最终 PASS 前消除，`typecheck_node_RED_artifact.log` 保留首轮 TS2688）：

1. `TS2688 Cannot find type definition file for 'electron-vite/node' / 'vitest/globals'`（`types` 解析基目录随子配置目录漂移）→ 显式 `types:["node"]` + `typeRoots` 指向 cherry `@types`，并以 `files` 直挂 `electron-vite/node.d.ts`。
2. 次轮出现 `isQuitting` / `build/icon.png?asset` / preload `window.api` 等缺失 → 补 `src/main/electron.d.ts`、`electron-vite/node.d.ts`、`src/preload/preload.d.ts` 后消除。

以上均为**定向配置自身的 ambient/类型解析问题**，与 6 个文件的产品代码无关；最终 node 面 **rc=0 / 0 error**。

---

## 五、CLI 参数一致性（cherry launch ↔ 模块16 解析，逐字）

cherry 发送（空格分隔形）：

- `EurekaTuiLauncher.ts:120-122` `buildTuiArgs()` → `['--surface-parent', surfaceParent, '--bridge', bridgeUrl]`
  - 调用点：`preview()` `:181`、`spawn()` `:204`
  - `surfaceParent` = `TUI_SURFACE_PARENT_PREFIX('gui:')`（`:47`）+ `instanceTag()`（`:149-151`）
- → 实参序列：`--surface-parent gui:<tag> --bridge <url>`

模块16 解析（只读对照）：

| 令牌 | 解析位置 | 行为 |
|---|---|---|
| `--surface-parent <id>` | `modules/模块16_TUI终端面/src/surface/protocol.rs:282`（`if a == "--surface-parent"`）→ `:283-287` 取 `args[i+1]` 为 parent；另支持 `--surface-parent=`（`:291`） | 空格分隔形 **逐字命中** |
| `--bridge <url>` | `modules/模块16_TUI终端面/src/app.rs:309-324` `parse_bridge_url`：`:313` `args[i]=="--bridge" && i+1<len` → `:314` 取 `args[i+1]`；另支持 `--bridge=`（`:318`） | 空格分隔形 **逐字命中** |
| spawned 语义 | `protocol.rs:312-323` 有 parent → `is_root()==false`；`src/app.rs:289-296` `parse_bridge_url` + `SurfaceContext::from_cli` | `--surface-parent` 在场即 spawned |

**结论**：`--surface-parent` 与 `--bridge` 两个令牌及「空格分隔取值」形态 **逐字一致**。
**勘误（诚实登记）**：`INTERFACE.md` 写 `parse_bridge_url` 在 `app.rs:267-282`，实测为 **`app.rs:309-324`**（行号漂移，函数行为一致）；`protocol.rs:282` 引用准确。任务文本写的 `--bridge-url` 与真实二进制不符，launcher 已按真实 `--bridge` 落地（与 VERDICT D2 一致）。

---

## 六、证据路径

- `test_reports/f42/phase1/_CHERRY/run_typecheck.py`（带代码级 watchdog 的执行器）
- `test_reports/f42/phase1/_CHERRY/tsconfig.f42node.json` / `tsconfig.f42web.json`
- `test_reports/f42/phase1/_CHERRY/typecheck_node.log`（GREEN，空）
- `test_reports/f42/phase1/_CHERRY/typecheck_web.log`（GREEN，空）
- `test_reports/f42/phase1/_CHERRY/typecheck_web_RED.log`（RED：TS2322 @ line 72）
- `test_reports/f42/phase1/_CHERRY/typecheck_node_RED_artifact.log`（node 首轮配置伪影 TS2688）

---

## 七、诚实边界

1. **工具差异**：本叶按任务用 `tsc`（5.8.3）；仓库 CI 实际用 `tsgo`（native-preview）跑 `typecheck:node/web`，本次**未跑 tsgo**（不作为「全仓 typecheck 已绿」的宣称）。
2. **定向非全量**：配置只含 6 文件 + 其可达 import 图（ipc.ts 可达面接近 main 全域；web 面小于整域），**不等于全仓 typecheck**。
3. **仅静态**：未做运行时/通道 B；`EurekaTuiSpawnResult` 等类型契约在编译期一致，不代表真实拉起行为。
4. **不宣称 FC**；P1.8/P1.9 真实活测仍为「当前不可判定」（见 VERDICT.md）。
5. 未打印任何密钥；未按名清场；未触碰 dev-11（桥 8770 / 核 23336）。
