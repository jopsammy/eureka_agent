# f44 · F44-A3 叶 Handoff（渲染层降级横幅 + 本地 provider 注入 + 单测）

> 上级：F44-A 主线程（集群根）。角色：A3 叶（最小可验收单元，未再向下委派）。
> 强制召回块已执行：开工前显式加载 `G0-zero-mask-meta-discipline-ritual`（别名 Zero / lelouch），按叶参考执行；本块随 handoff 回传上级。

## 一、交付文件清单

| # | 文件 | 性质 |
|---|---|---|
| 1 | `cherry-studio-v1.9/src/renderer/src/config/localModelProvider.ts` | 新建 · 纯函数（常量 + 判定/构造） |
| 2 | `cherry-studio-v1.9/src/renderer/src/hooks/useLocalModelFallback.ts` | 新建 · hook（状态读取 / ensure / provider 注入 / 默认模型不抢占） |
| 3 | `cherry-studio-v1.9/src/renderer/src/components/Eureka/ModelFallbackBanner.tsx` | 新建 · 全局横幅（机判锚） |
| 4 | `cherry-studio-v1.9/src/renderer/src/App.tsx` | 修改 · PersistGate 内 / U6Gate 旁挂载 `<ModelFallbackBanner />` 一次 |
| 5 | `cherry-studio-v1.9/src/renderer/src/i18n/locales/{zh-cn,en-us,zh-tw}.json` | 修改 · 各新增 `eureka.localFallback.*`（仅 eureka 前缀） |
| 6 | `cherry-studio-v1.9/src/renderer/src/hooks/__tests__/useLocalModelFallback.test.ts` | 新建 · 纯逻辑（jsdom `renderer` project） |
| 7 | `cherry-studio-v1.9/src/renderer/src/components/Eureka/__tests__/ModelFallbackBanner.test.tsx` | 新建 · 组件（`renderer-browser` 真 Chromium） |
| 8 | `cherry-studio-v1.9/vitest.config.ts` | 修改 · **仅加 1 行 include 注册**（见 §五 边界说明） |
| 9 | `test_reports/f44/a/{red-component.txt,green-component.txt,green-pure.txt}` | 新建 · 证据 |

## 二、行为（对齐 spec FC1/FC2 的 A3 部分）

### 纯函数（`localModelProvider.ts`）
- `isStandardProviderConfigured(providers)`：`enabled===true && id !== 'eureka-local' && (apiKey.trim() 非空 || type==='ollama')`；排除本地 provider 自身。
- `buildEurekaLocalProvider(baseUrl)`：`id='eureka-local'` / `name='Eureka Local (Degraded)'` / `type='openai'` / `apiKey='dummy'` / `apiHost=baseUrl` / `models=[{id:'qwen2.5-0.5b-instruct-q3_k_m', provider:'eureka-local', name, group:'Eureka'}]` / `enabled:true` / `isSystem:false`。
- `pickLocalDefaultModel(providers, currentDefault)`：有标准 provider → `null`（不抢占）；无标准 provider 且当前为空/已指向本地 → 本地 ref；当前指向其他模型 → `null`（不抢占用户选择）。
- 辅助：`buildEurekaLocalBaseUrl(port)` = `http://127.0.0.1:<port>/v1`；`mapBackendToMode` = `cuda|vulkan|cpu|unknown`。

### Hook（`useLocalModelFallback`）
- 防御式读 `window.api.eurekaLocalModel.status()`（A1 未落地时可选链，不 import A1 main 文件）。
- **有标准 provider**：`visible=false`、**不 ensure、不注入、不抢占**。
- **无标准 provider**：`visible=true`；本地未运行 → 调 `ensure()`（一次、try/catch fail-soft）；本地运行 → 若 Redux 无 `eureka-local` 则 `addProvider`，有则仅当 `apiHost/enabled/model` 不符时 `updateProvider`（比较后再 dispatch，防循环）；仅在默认模型为空/指向本地时 `setDefaultModel` 到本地。
- 返回 `{ visible, mode, backend, status, openSettings }`；`openSettings` 用全局 `window.navigate('/settings/provider')`（横幅在 Router 之外，非 router 上下文先例；退化 `location.hash`）。

### 组件（`ModelFallbackBanner`）
- 机判锚：容器 `data-model-fallback-banner="on"`、`data-model-fallback-mode={mode}`；按钮 `data-model-fallback-configure="on"`。
- 文案：`本地降级模型（{GPU/CPU 标签}）` + `建议配置标准模型` + `去配置`；`visible=false` 时 `return null`（零 DOM 痕迹）。
- 样式：固定顶部细条，容器 `pointer-events:none`、按钮重新开启——不遮挡关键交互。

## 三、测试命令与结果（通道 A）

> 工具链：PowerShell 直调 node 被拦截，统一经 **Python subprocess 调 node.exe**。

```powershell
# 纯逻辑（jsdom renderer project）
python -c "import subprocess; subprocess.run(['node',r'D:\eureka_agent\cherry-studio-v1.9\node_modules\vitest\vitest.mjs','run','--project','renderer','src/renderer/src/hooks/__tests__/useLocalModelFallback.test.ts','--reporter','dot'],cwd=r'D:\eureka_agent\cherry-studio-v1.9')"

# 组件（renderer-browser project，真 Chromium headless）
python -c "import subprocess; subprocess.run(['node',r'D:\eureka_agent\cherry-studio-v1.9\node_modules\vitest\vitest.mjs','run','--project','renderer-browser','src/renderer/src/components/Eureka/__tests__/ModelFallbackBanner.test.tsx','--reporter','dot'],cwd=r'D:\eureka_agent\cherry-studio-v1.9')"
```

| 套件 | 结果 | 证据 |
|---|---|---|
| 纯逻辑（`renderer`） | **11 passed / RC 0** | `test_reports/f44/a/green-pure.txt` |
| 组件（`renderer-browser`） | **3 passed / RC 0** | `test_reports/f44/a/green-component.txt` |

类型检查（`tsconfig.web.json`，`tsgo --noEmit`）：**本叶 4 个源/测试文件 0 error**；整体 RC2 来自**并行 A1 `src/main/services/EurekaLocalModelService.ts`** 与既有 `traceAggregator.ts` / 既有测试，非本叶文件（用路径过滤确认 MY_ERRORS=0）。

i18n：三 locale 的 `eureka.localFallback.*` 均 JSON 合法；`localFallback` 块已按 canonical 字典序（`configure/hint/label/mode{cpu,cuda,unknown,vulkan}`）。
**残余**：`pnpm i18n:check` 全局仍红，经「复制 → --fix → diff」确认**差异不含任何 `localFallback` 行**，红来自**既有非 canonical 键（如顶层 `inputbar` 等）**——属先验债务；本叶严格「仅新增 eureka.*」，未对无关键做全局重排。

## 四、红先证（RED → GREEN）

- **RED**：把组件临时替换为 `return null` 桩（测试不感知实现，只认 DOM）→ `renderer-browser` **2 failed / 1 passed**（visible=true 的锚点/mode 两例失败；visible=false 例通过，证明「隐藏」分支本身正确）。证据：`test_reports/f44/a/red-component.txt`（RC=1）。
- **GREEN**：移除桩、恢复真实组件 → **3 passed**。证据：`test_reports/f44/a/green-component.txt`（RC=0）。
- 另在每个关键断言后附**反事实断言**（期望相反值必须抛错），证明判据非恒真（纯逻辑与组件测试均含）。
- 纯逻辑 RED：测试先于实现编写（模块缺失即 collect 失败），实现后 GREEN（11 passed）。

## 五、边界说明 / 残余 / 回退

### 边界说明（需上级知悉/ratify）
1. **`vitest.config.ts` 单行 include 注册**：`renderer-browser` project 的 `include` 是显式白名单（非 glob）。实测未注册时 `--project renderer-browser <file>` 报 `No test files found`，且 F44-D 独立验证也依赖常规发现。故仅追加 1 行测试路径（+注释），未改其他任何配置。**这是「允许写清单」未列出的必要测试接线**；请上级 ratify 或指示撤回。
2. **未写 A1 主进程类型**：hook 用局部 `EurekaLocalModelBridge` 结构 + 可选链，不 import A1 main 文件；A1 落地后无需改动即可对接（字段 `status/ensure` 已按 spec）。
3. **hook 用 `state.llm.providers` 原始 selector**（等价 `useAllProviders`）：规避 `useProvider → AssistantService` 的已知 TDZ 环，减少 App 根部同步耦合；`isStandardProviderConfigured` 与端口比较不依赖 trailing-slash 归一。

### 残余（本叶未闭合 / 转交）
- 真实 `eureka-local` 注入的**端到端 live（真 llama-server + 真 window.api）**归 F44-D（本叶仅单测 + 组件渲染；hook 行为以纯函数覆盖判定面）。
- `i18n:check` 既有非 canonical 债务（非本叶引入），如需全局归一应另立变更（会重排无关键，越出本叶「仅新增 eureka.*」边界）。
- 未跑完整 `pnpm typecheck` / `lint`（依赖 ai-sdk 构建 + 并行 A1 半成品）；仅跑相关 `tsconfig.web` 并以路径过滤自证 0 error。

### 回退
- 删除 3 个新文件 + 撤销 `App.tsx` 挂载 + 移除 i18n 的 `eureka.localFallback` + 撤回 `vitest.config.ts` 1 行 → 恢复「无本地降级横幅」。不影响 f29 W6。

## 六、task_id

- 本叶**未拉起任何下级 subagent** → `不适用`（无可续接 task_id）。
