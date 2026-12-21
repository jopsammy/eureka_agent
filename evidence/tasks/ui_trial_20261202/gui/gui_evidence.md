# GUI 修复批（2026-12-02）通道 A 证据

> 范围：人类条目 3 / 5 / 6 / 7 / 8 / 9 / 10 / 11 / 12（条目 4 由另一溯源线处理，不在本批）。
> 执行者：GUI 组级 lead + 4 叶（L-Shell / L-Tools / L-Plan / L-Search）。
> 环境：cherry-studio-v1.9，Vitest v3.2.4，`--project renderer`（jsdom），node 经 python subprocess 调用。
> 未起停 dev/核/桥；未写 current-note。

## 一、新增测试（GREEN）

命令（工作目录 `D:\eureka_agent\cherry-studio-v1.9`）：

```powershell
python -c "import subprocess,sys; sys.exit(subprocess.call(['node','node_modules/vitest/vitest.mjs','run','src/renderer/src/pages/agents/components/AgentChatNavbar/__tests__/AgentContent.trim.test.tsx','src/renderer/src/pages/home/Messages/Blocks/__tests__/ToolBlockGroup.repeat.test.tsx','src/renderer/src/pages/agents/components/__tests__/AgentSessionInputbar.planMode.test.tsx','--project','renderer'], cwd=r'D:\eureka_agent\cherry-studio-v1.9'))"
```

结果：`Test Files 3 passed (3) / Tests 19 passed (19)`

| 测试文件 | 用例数 | 覆盖 |
|---|---|---|
| `AgentContent.trim.test.tsx` | 3 | 条目 12 顶栏精简（无 agent/session 名、保留星/模型/工程仓）+ 条目 5 滚动按钮 `pointer-events:none` |
| `ToolBlockGroup.repeat.test.tsx` | 6 | 条目 3 同名连续工具归并 / thinking 断开 / 不同名断开 / 未完成不合并 / 委派排除 / 名回退 |
| `AgentSessionInputbar.planMode.test.tsx` | 10 | 条目 6/7/8 marker 包裹+metadata、marker 回退解析、runtime arm/disarm/request/consume 幂等 |

## 二、回归（GREEN）

```powershell
python -c "import subprocess,sys; sys.exit(subprocess.call(['node','node_modules/vitest/vitest.mjs','run','src/renderer/src/pages/agents/components/__tests__/AgentSessionInputbar.r17j1.test.tsx','src/renderer/src/pages/agents/components/__tests__/AgentSessionInputbar.d4canAbort.test.tsx','src/renderer/src/pages/home/Messages/Blocks/__tests__/MainTextBlock.test.tsx','src/renderer/src/components/Eureka/__tests__/eurekaProjectInitStatic.test.ts','--project','renderer'], cwd=r'D:\eureka_agent\cherry-studio-v1.9'))"
```

结果：`Test Files 4 passed (4) / Tests 40 passed (40)`

- `AgentSessionInputbar.r17j1` 5/5
- `AgentSessionInputbar.d4canAbort` 6/6
- `MainTextBlock.test` 16/16
- `eurekaProjectInitStatic` 13/13（强制初始化按钮保留 `onClick={() => onForceInit()}` 字面量；二次确认改由 MadokaSwitch 的 Modal.confirm 承接）

附加：`AgentContent.hsg.test.tsx` 3/3 passed。

## 三、i18n（GREEN）

```powershell
python -c "import subprocess,sys; sys.exit(subprocess.call(['node', r'node_modules/tsx/dist/cli.mjs', r'scripts/check-i18n.ts', '--fix'], cwd=r'D:\eureka_agent\cherry-studio-v1.9'))"
# 再跑一次（无 --fix）确认
```

结果：三语（zh-cn / en-us / zh-tw）canonical 规范化完成，`i18n 检查已通过`。

最终按人类要求的入口复跑（python subprocess 调 pnpm）：

```powershell
python -c "import subprocess,sys; sys.exit(subprocess.call('pnpm i18n:check', cwd=r'D:\eureka_agent\cherry-studio-v1.9', shell=True))"
```

输出：`i18n 检查已通过`。

新增/修改 key：

| key | 三语 |
|---|---|
| `eureka.f25.alignEntry.label` | 整理进展 / Tidy progress / 整理進展 |
| `eureka.f25.alignEntry.tooltip` | 人类给定原文（三语对应） |
| `eureka.f25.planEntry.badge` | 规划模式 / Plan mode / 規劃模式 |
| `eureka.f25.planEntry.tooltip` | 更新为「点击凹入直到发送 / 输入框标识」 |
| `eureka.forceInit.confirmCancel/confirmOk/confirmTitle/tooltip` | 三语齐 |
| `message.tools.repeatCount` | `×{{count}}`（三语同） |

## 四、类型检查（仅记录，不宣称全绿）

```powershell
python -c "import subprocess,sys; sys.exit(subprocess.call(['node', r'node_modules/@typescript/native-preview/bin/tsgo.js','--noEmit','-p','tsconfig.web.json','--composite','false'], cwd=r'D:\eureka_agent\cherry-studio-v1.9'))"
```

本批改动文件**无 TS 报错**。现存报错均属其他 owner 文件：
`src/main/services/idepanel/traceAggregator.ts`、`src/renderer/src/services/messageStreaming/callbacks/textCallbacks.ts`（WP1b）、`SemGui*.f702.test.tsx`。

## 五、RED → GREEN 证据（红先证）

| 判据 | RED（实现前） | GREEN（实现后） |
|---|---|---|
| 条目 12 顶栏精简 | session 名仍在 DOM；AgentLabel 未收 `name:'hidden'`；滚动按钮 `pointer-events` = `auto`（3 failed） | 3 passed |
| 条目 3 同名折叠 | `groupRepeatToolRuns is not a function`（6 failed） | 6 passed |
| 条目 6/7/8 规划 marker/reducer | `buildPlanModeMessage / parsePlanModeContent is not a function`（5 failed，reducer 5 通过） | 10 passed |

## 六、残余 / 风险

1. **条目 5 elementFromPoint**：jsdom 无布局，无法真实 `elementFromPoint`；已用 computed `pointer-events:none` 红先证。真实「最右 tab 的 x 可点」需通道 B 真机确认。
2. **reload 后 marker**：metadata 缺失时只能回退显示 marker 内合并文本（userText + prompt 不可再拆）。
3. **armed 跨 session**：`sessionId=null` 时刻意不 disarm（lead 先建会话窗口）；非空且不匹配才 disarm。
4. **自动发送与 loading**：整理进展按契约直接发送，不拦「回合在飞」；若 apiServer 禁用，请求会被 consume 但 sendMessage 短路（无反馈）。
5. **全局跨 agent 历史搜索**不在本批（仅恢复聊天流内 ContentSearch）。
6. **AgentContent 仍保留 AgentSidePanelDrawer 的 Menu 按钮**（与 AgentNavbar Menu 语义相近）；不在人类条目 9 明列范围，留待裁决。
