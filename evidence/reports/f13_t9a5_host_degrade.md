# f13-infra-sweep T9-A.5 报告：E1 W4 watcher 宿主死 → IDE 面板降级可读（韧性加固）

> 任务性质：韧性加固（T9-A.1 取证已确认当前环境 W4 不活跃），非活跃 bug 修复。
> 通道归属：通道 B（行为/UI 类），主进程改动需重启 dev 才可活测——本阶段交付
> 红→绿单测 + MDLT 案卷，活测归 T9-A.6 统一重启后执行。**本报告不判活测绿。**

## 一、改动（diff 摘要）

仅 1 个源文件 + 1 个测试文件，最小改动：

### [idePanelIpc.ts](file:///d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/idePanelIpc.ts)

1. **新增 `IdePanelDegraded` 接口**（L73-85 附近，`IdePanelError` 之后）：
   `{ capability: 'fingerprint-seed' | 'watch', reason: string }`——新增可选字段，
   既有 `{content,stat,hash}` / `{tree}` 返回契约不变。
2. **readFile handler**（原 L291-293）：`seedFingerprint(path)` 单独包 try/catch——
   宿主失败时 `logger.warn` 锚行 + `degraded: {capability:'fingerprint-seed', reason}`
   附在返回值，**不再 reject**；宿主正常时无 `degraded` 字段（行为零变更）。
3. **listTree handler**（原 L307-309）：`watchRoot(root)` 单独包 try/catch——
   宿主失败时 `logger.warn` 锚行 + `degraded: {capability:'watch', reason}`，
   目录树照常返回；宿主正常时行为零变更。

### [idePanelIpc.test.ts](file:///d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/__tests__/idePanelIpc.test.ts)

新增 describe「watcher 宿主不可用降级（f13 T9-A.5 · E1 W4）」3 条用例：
readFile 宿主失败降级 / listTree 宿主失败降级 / 宿主正常零降级标记（反向钉）。

## 二、红绿链（先红后绿 I8 + 红归因锚三件套）

### RED（改前，`a5_red_vitest.txt`，exit 1，2 failed / 23 passed）

```yaml
red_attribution_anchor:
  defect_stack:
    - "readFile：IdePanelError: [IDE_PANEL_IO_ERROR] 读取失败: Error: watcher host dead: utilityProcess exited"
    - "栈帧 idePanelIpc.ts:300（产品代码 generic catch，非测试代码）"
    - "listTree：IdePanelError: [IDE_PANEL_IO_ERROR] 枚举失败: Error: watcher host dead: utilityProcess fork failed"
    - "栈帧 idePanelIpc.ts:315（产品代码 generic catch）"
  log_line:
    - "vitest FAIL 行 ×2：'→ [IDE_PANEL_IO_ERROR] 读取失败/枚举失败: Error: watcher host dead'"
  state_snapshot:
    - "注入前：文件内容/目录树均已成功读取（fingerprintFile/listTree 先于宿主调用成功）"
    - "注入后：已读出的内容被宿主增强调用连坐 discard → IPC reject → 渲染层 tree-empty + EditorEmpty + toast（白屏路径）"
  attribution_argument: >
    红的触发路径为 idePanelIpc.ts:292 seedFingerprint / :308 watchRoot 与 fs 读取共用同一
    try 块、宿主失败被 generic catch 归并为 IO_ERROR reject 的隐含前提（宿主可用性被
    默认假设）；同跑既有 23 测试全绿证明注入未破坏测试基建，红来自目标缺陷而非测试自身。
```

归因二次验证（换视角自审）：两栈帧均落在产品代码行；错误 message 逐字含注入串
`watcher host dead`，无第二解释（非载荷非法、非文件不存在、非基建报错）。**红可归因。**

### GREEN（改后）

- 目标文件：`a5_green_vitest.txt`——**25/25 passed**（exit 0），含 3 条新降级用例。
- 复算命令：
  `python .trae/documents/f13-infra-sweep/evidence/T9A/a5_run_vitest.py <out> src/main/services/idepanel/__tests__/idePanelIpc.test.ts`
  （全量对账把末参换成 `src/main/services/idepanel`）。

## 三、通道 A 对账（受影响 vitest 套件，零劣化）

| 跑次 | 范围 | 结果 | 落盘 |
|---|---|---|---|
| 改前基线 | `src/main/services/idepanel`（23 文件） | 242 passed / 1 failed（243） | `a5_baseline_idepanel_suite.txt` |
| 改后 | 同上 | 245 passed / 1 failed（246） | `a5_green_full_idepanel_suite.txt` |

- Δ = +3 passed（新增降级用例），**唯一 failed 两次完全相同**：
  `watcherHealthVisibility.test.ts > 层二 host.onHealth → webContents.send` —
  `TypeError: app.getPath is not a function`（栈在 `utils/index.ts:35` ← `config.ts` ←
  `ThemeService.ts`，electron app mock 缺 getPath）。
  **基建缺陷单独归因登记（Guardrail ⑤）**：改前基线即红、栈不触 idePanelIpc、与本改动
  无因果链，非产品缺陷、非本次引入，留主线程/批收口处置。
- typecheck（`a5_green_typecheck.txt`）：tsgo node 工程存在大量**既有**报错
  （`@watcher-host` dist 未构建的 TS2307、SessionService/sessionBaseline 测试既有错等）；
  与本任务相关的唯一条目是 `idePanelIpc.test.ts(49,10) TS6133 'captureBaseline' unused`
  ——L49 为**既有 import 行**（captureBaseline 全文仅此一处，本次未触碰该段）；
  **源码 idePanelIpc.ts 零 typecheck 报错**。本改动未引入任何新类型错误。

## 四、渲染层兼容性结论

- readFile/listTree 消费侧在 `@ide-panel` 包（模块8 dist，经 `window.api.idePanel`
  preload），解构 `{ content, stat, hash }` / `{ tree }`。
- `degraded` 为**新增可选字段**：既有解构不受影响，契约前向兼容；宿主正常时字段
  缺省，消费侧零感知。
- **本任务未改渲染层**（遵守默认约定 + 白名单）。degraded 的 UI 提示（"监听不可用，
  编辑只读/手动刷新"）留消费侧后续任务；降级在主进程侧已可观测（warn 锚行 +
  `IdePanel_WatcherHealth` 既有健康推送通道，attachHost L153）。

## 五、未跑真实活测的登记（不据此判绿）

- **未跑**：dev 活测（注入真杀宿主进程 → 面板不白屏 + degraded 提示）。
- **原因**：主进程改动需重启 dev 生效；运行中的 dev（5173/8770/9333）为批内共享
  环境，本任务禁止重启，归 T9-A.6 统一重启后执行。
- **承接物**：MDLT 案卷 `a5_mdlt_case.md`（七要素齐备：触发路径/注入方式（杀宿主
  进程 or 构建失败两形态）/机判判据 5 条/观测面/陷阱规避/器械自检 I7/红先证 I8）。

## 六、未闭合项

1. **MDLT 活测**（归 T9-A.6）：按 `a5_mdlt_case.md` 执行，判据全过才闭合 W4 活测段。
2. **渲染层 degraded 提示**：消费侧展示降级态（只读/手动刷新引导）未实现，留后续任务。
3. **reveal handler 同类暴露面**（观察项，非本次范围）：`idePanelIpc.ts` reveal
   （原 L403）`watchRoot(parent)` 同样在宿主死时会 reject；任务范围限定 readFile/
   listTree（284-317），此处仅登记，建议批收口时评估是否同法加固。
4. **watcherHealthVisibility 层二既有红**（基建，见 §三）：与本任务无关，登记待处置。
5. **rules-6 变更文档未落 `.trae/documents/` 根目录**：本支线白名单不含该路径，
   变更留痕由本报告 + MDLT 案卷承担，请主线程/批收口决定是否补登记。

## 七、给主线程的显式提醒

- 本 subagent 上下文无法拉起 GN-004——请主线程在合适时机对本产出执行 **GN-004
  独立审查**（重点：红归因锚三件套、通道 A 对账数字、基建红归因分离、typecheck
  既有红归因）或人工替代审查，并在批收口纳入 GN-004 范围。
- 改动文件清单（绝对路径）：
  - `d:\eureka_agent\cherry-studio-v1.9\src\main\services\idepanel\idePanelIpc.ts`
  - `d:\eureka_agent\cherry-studio-v1.9\src\main\services\idepanel\__tests__\idePanelIpc.test.ts`
  - 证据：`d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T9A\a5_*`
    （baseline / red / green / green_full / typecheck / mdlt_case / run_vitest.py / run_tsc.py）
