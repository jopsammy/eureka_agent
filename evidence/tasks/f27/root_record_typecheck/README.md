# f27 root record 类型投影适配 · 证据（2026-11-05）

## 改动对象

`cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTreeActions.ts`（f27 §4.2.1 B 组列名）

- `TerminalRecordScope = ClusterTerminateScope | 'root'`
- `RootTerminalRecord`（对齐 `public/schema/subagent/root_terminal_record.schema.json` 1.0.0）
- `TerminalRecordLike = TerminalRecord | RootTerminalRecord`
- `ClusterTerminateResult.record?: TerminalRecordLike | null`
- `terminalDecisionOf` / `applyTerminalToParentBlocks` / `terminalEventDetail` 入参放宽
- 请求侧 `ClusterTerminateScope` 与 `record.scope === 'subtree'` 分支不改（root 落 `[id]`）

## 红先证（两跑制）

| 跑 | 命令 | 结果 |
|---|---|---|
| RED（改前） | `node tsgo.js --noEmit -p tsconfig.json`（仅 `probe_red.ts` 有内容） | RC=2，`probe_red.ts(38,3) TS2322`：`null` 不可赋给 `string`（`red_run.log`） |
| GREEN（改后） | 同命令（`probe_red.ts` + `probe_green.ts`） | RC=0（`green_run.log`）；`probe_green.ts` 用 `@ts-expect-error` 钉住「窄 `TerminalRecord` 仍拒绝 root」，未被使用会报错 |

`probe_red.ts` 在改前失败、改后通过 = 同一断言的方向翻转；`probe_green.ts` 额外证明窄类型仍拒绝根记录（非恒真）。

## 全量 typecheck（实跑）

- `typecheck:web`（`tsconfig.web.json`）→ RC=2（`typecheck_web.log`）。失败全部指向下游窄投影，**hook 文件自身无错**。
- `typecheck:node`（`tsconfig.node.json`）→ RC=2（`typecheck_node.log`）。本改动引起 1 条；另 1 条本轮前无关。

## 闸门（未改，需授权）

1. `modules/模块12_集群树可视化/src/view/types.ts`：结构副本仍窄，需同步 union。
2. `cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts:516-518`：`projectM4` 返回类型仍窄。
3. 前置无关：`R2C1DetailSafe.r2c1.test.tsx:17` 缺 ISO 导出；`EurekaAgentService.R9BusContract.test.ts:140` `service.invoke: unknown`。

## 复算命令

```powershell
python -c "import subprocess,shutil; n=shutil.which('node'); js=r'D:\eureka_agent\cherry-studio-v1.9\node_modules\@typescript\native-preview\bin\tsgo.js'; subprocess.call([n,js,'--noEmit','-p',r'D:\eureka_agent\test_reports\f27\root_record_typecheck\tsconfig.json'])"
python -c "import subprocess,shutil; n=shutil.which('node'); js=r'D:\eureka_agent\cherry-studio-v1.9\node_modules\@typescript\native-preview\bin\tsgo.js'; subprocess.call([n,js,'--noEmit','-p','tsconfig.web.json','--composite','false'],cwd=r'D:\eureka_agent\cherry-studio-v1.9')"
```

---

## 2026-11-05 追加：module12 `src/view/types.ts` 同步 union（叶 2）

> 本节只追加，不覆盖上文（上文 = 叶 1 hook 适配，闸门 1/2 在案）。本节 = 关闭**闸门 1**（module12 结构副本），闸门 2（cherry 主进程契约测试）仍在案。

### 改动对象（module12）

| 文件 | 改动 |
|---|---|
| `modules/模块12_集群树可视化/src/view/types.ts` | 新增 `TerminalRecordScope`（L23-27）/ `RootTerminalRecord`（L62-86）/ `TerminalRecordLike`（L87-88）；`ClusterTerminateResult.record` 放宽为 `TerminalRecordLike \| null`（L102）；`ClusterTreeActions.terminateNode` 返回随之放宽（结果类型已联合，L106） |
| `.../src/view/NodeActionPanel.tsx` | `useState<TerminalRecord>` → `useState<TerminalRecordLike>`（L64 区段） |
| `.../src/view/ReceiptDrawer.tsx` | `ReceiptDrawerProps.record` / `fieldsOf` / `evidenceOf` 入参放宽为 `TerminalRecordLike`（只读投影，无行为变化） |
| `.../src/view/index.ts` | 导出新增 `RootTerminalRecord` / `TerminalRecordLike` / `TerminalRecordScope` |

未改：`TerminalRecord` 15 字段（M13 1.1.0 逐字不变）、请求侧 `ClusterTerminateScope`、`record.scope === 'subtree'` 分支（root 自然落 `[id]`）。

### 红先证（module12 旧类型，两跑制）

| 跑 | 命令 | 结果 |
|---|---|---|
| RED（改前） | `run_module12_probe.py tsconfig.module12.red.json module12_red_run.log` | RC=2，`probe_module12_red.ts(33,3) TS2322`：`null` 不可赋给 `string`（`module12_red_run.log`） |
| GREEN（改后） | `run_module12_probe.py tsconfig.module12.json module12_green_run.log` | RC=0（`module12_green_run.log`）；`probe_module12_green.ts` 用 `@ts-expect-error` 钉住「窄 `TerminalRecord` 仍拒绝 root」 |

### module12 定向校验（实跑）

| 项 | 结果 | 日志 |
|---|---|---|
| `tsc --noEmit` | **RC=0** | `module12_tsc.log` |
| `vitest run` | **20 files / 259 tests passed** | `module12_vitest.log` |
| `vite build`（含 dts） | **RC=0** | `module12_build.log` |

### cherry 全量 typecheck（改后复跑）

| 项 | 结果 | 记录/归因 |
|---|---|---|
| `typecheck:web` | **RC=2，2 条** | 两条均为**本轮前无关**：`R2C1DetailSafe.r2c1.test.tsx(17,10/17,28)` 缺 `ISO_DEPTH_FACTOR` / `ISO_SLOT_FACTOR` 导出。**19 条 record 不兼容已清零**（`typecheck_web_after.log`） |
| `typecheck:node` | **RC=2，2 条** | ①`clusterActionsContract.test.ts(517,12)`：`TerminalRecordLike \| null` 不可赋给 `TerminalRecord \| null`（**闸门 2，本叶写面外**）；②`EurekaAgentService.R9BusContract.test.ts(140,26)` `service.invoke: unknown`（**本轮前无关**）（`typecheck_node_after.log`） |

### 闸门包（cherry 主进程契约测试 · 不直写）

- **文件/行**：`cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts:516-517`
- **现状**：`function projectM4(result: ClusterTerminateResult): { record: TerminalRecord | null } { return { record: result.record ?? null } }`
- **冲突**：`ClusterTerminateResult.record` 已为 `TerminalRecordLike | null`（含 `RootTerminalRecord`），窄返回类型拒绝 `RootTerminalRecord`。
- **补丁建议（二选一）**：
  1. 最小放宽：返回类型改为 `{ record: TerminalRecordLike | null }`，并补 `TerminalRecordLike` 到文件顶部 `import type { ... }`（该测试仍用 `projectM9(record: TerminalRecord)`，调用处已 `as TerminalRecord`，无需改断言）。
  2. 显式收窄（若该测试只覆盖 subagent 记录）：`return { record: (result.record as TerminalRecord | null | undefined) ?? null }`——但会弱化「根记录也走同一投影」的类型保证，不推荐。
- **归属**：该文件不在 f27 §4.2.1 列名面 → 本叶不写；需授权或由 owner 补。

### 复算命令（本节）

```powershell
python "D:\eureka_agent\test_reports\f27\root_record_typecheck\run_module12_probe.py" "tsconfig.module12.red.json" "module12_red_run.log"
python "D:\eureka_agent\test_reports\f27\root_record_typecheck\run_module12_probe.py" "tsconfig.module12.json" "module12_green_run.log"
python "D:\eureka_agent\test_reports\f27\root_record_typecheck\run_module12_checks.py" tsc vitest build
python "D:\eureka_agent\test_reports\f27\root_record_typecheck\run_cherry_typecheck_after.py" web node
```

---

> **2026-11-05 追加：叶 3 关闭闸门 2（cherry 主进程契约测试 `projectM4` 窄返回）**
> 授权：人类 2026-11-05 J 组写面（仅该测试文件 `projectM4` 返回类型 `TerminalRecordLike` 适配）。

### 改动（最小）

| 文件 | 行 | 改动 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts` | L26-34（`import type` 块） | 追加 `TerminalRecordLike`（与 `TerminalRecord` 并列；type-only import，运行时零影响） |
| 同上 | L516-518 `projectM4` | 返回类型 `{ record: TerminalRecord | null }` → `{ record: TerminalRecordLike | null }` |

未改：断言、`projectM9` / `projectM10`（仍为 `TerminalRecord`，调用处已有 `as TerminalRecord`）、其他测试行为。

### 红先证（两跑制 · 全量 typecheck:node）

| 跑 | 命令 | 结果 |
|---|---|---|
| RED（改前） | `run_node_typecheck_leaf3.py typecheck_node_before.log` | RC=2；`clusterActionsContract.test.ts(517,12) TS2322: Type 'TerminalRecordLike \| null' is not assignable to type 'TerminalRecord \| null'`（`typecheck_node_before.log`） |
| GREEN（改后） | `run_node_typecheck_leaf3.py typecheck_node_leaf3_after.log` | RC=2；**record 相关错误 = 0**；仅剩 `EurekaAgentService.R9BusContract.test.ts(140,26) TS18046`（本轮前无关）（`typecheck_node_leaf3_after.log`） |

`typecheck:node` 整体 RC 仍为 2，原因是预存在的无关项 `R9BusContract.test.ts:140`（`service.invoke: unknown`），非本改动；record 面已清零。

### 复算命令

```powershell
python "D:\eureka_agent\test_reports\f27\root_record_typecheck\run_node_typecheck_leaf3.py" typecheck_node_before.log
python "D:\eureka_agent\test_reports\f27\root_record_typecheck\run_node_typecheck_leaf3.py" typecheck_node_leaf3_after.log
```
