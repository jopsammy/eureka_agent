# W6-B 代码 diff 清单（新增文件全量 + 修改文件关键行）

## A. 新增文件（3）

### A1. `cherry-studio-v1.9/src/main/services/EurekaProjectInitService.ts`
关键导出：
- `EUREKA_PROJECT_CHANNELS`（6 个字面量通道）
- `EurekaPairKey` / `EurekaProjectDecision` / `EurekaProjectProbeResult` / `EurekaProjectInitResult` / `EurekaProjectInitOptions` / `EurekaProjectIpcEnvelope`
- `class EurekaProjectInitService`
  - `defaultRoot()` → `EUREKA_PROJECT_ROOT || getProjectRoot()`
  - `async probe(root)` → 顶层 stat、fail-closed（permission/timeout）
  - `async init(root,{force})` → 校验 root / 六标物 / 模板复制（只新增；force 刷新）/ 锁 / 逐条失败
  - `getDecision/setDecision/clearDecision/normalizeRootKey`
- `eurekaProjectInitService`（默认单例）

### A2. `cherry-studio-v1.9/src/main/services/eurekaProjectInitIpc.ts`
- `registerEurekaProjectInitIpc(service = eurekaProjectInitService)`
- 六 handler（probe/init/get-decision/set-decision/clear-decision/default-root），返回 `{success,data}` / `{success:false,error}`。

### A3. `cherry-studio-v1.9/src/main/services/__tests__/EurekaProjectInitService.test.ts`
- 12 条用例（真实 fs/path/os 经 `vi.importActual` 注入）。

## B. 修改文件（2）关键行

### B1. `cherry-studio-v1.9/src/main/index.ts`
```
+// f29 追加波 W6-B：工程仓初始化核心 IPC（probe / init / decision 记忆）
+import { registerEurekaProjectInitIpc } from './services/eurekaProjectInitIpc'
...
     await registerIpc(mainWindow, app)
+    registerEurekaProjectInitIpc()
     localTransferService.startDiscovery({ resetList: true })
```

### B2. `cherry-studio-v1.9/src/preload/index.ts`
```
+import type {
+  EurekaProjectDecision,
+  EurekaProjectInitOptions,
+  EurekaProjectInitResult,
+  EurekaProjectIpcEnvelope,
+  EurekaProjectProbeResult
+} from '../main/services/EurekaProjectInitService'
...
+const unwrapEurekaProject = async <T>(pending: Promise<EurekaProjectIpcEnvelope<T>>): Promise<T> => {
+  const envelope = await pending
+  if (!envelope || envelope.success !== true) {
+    throw new Error(envelope?.error?.message ?? 'eureka-project IPC failed')
+  }
+  return envelope.data as T
+}
...
   eurekaFiles: { ... },
+  eurekaProject: {
+    probe: (root) => unwrapEurekaProject(ipcRenderer.invoke('eureka-project:probe', root)),
+    init: (root, options?) => unwrapEurekaProject(ipcRenderer.invoke('eureka-project:init', root, options)),
+    getDecision: (root) => unwrapEurekaProject(ipcRenderer.invoke('eureka-project:get-decision', root)),
+    setDecision: (root, value) => unwrapEurekaProject(ipcRenderer.invoke('eureka-project:set-decision', root, value)),
+    clearDecision: (root) => unwrapEurekaProject(ipcRenderer.invoke('eureka-project:clear-decision', root)),
+    defaultRoot: () => unwrapEurekaProject(ipcRenderer.invoke('eureka-project:default-root'))
+  },
   localTransfer: { ... },
```

## C. 未触碰
`public/`、`.trae/rules/`、`.trae/specs/f29 四锚`、`AGENTS.md`、`current-note.md`、W6-A / W6-C 面。
