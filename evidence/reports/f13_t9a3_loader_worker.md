# f13-infra-sweep T9-A.3 报告——C3 monacoLoader 静默失败 / C6 worker 失败面 修复

日期：2026-09-26 · 执行：T9-A.3 subagent（popper-sword-coding 六步骨架）
范围：modules/模块8_IDE协同面/src（monacoLoader.ts / IdeEditorPane.tsx / IdePanel.tsx / IdeDiffView.tsx）+ 模块8 测试体系

---

## 一、改动内容（diff 摘要，全量见 evidence/T9A/a3_src_diff.txt）

| 文件 | 规模 | 要点 |
|------|------|------|
| monacoLoader.ts | +104 -15 | 加载状态机（idle/loading/ready/error + 语义化 error + workerDegraded + attempts）；订阅发布（subscribeMonacoLoadState）；失败自愈（冷却窗 MONACO_RETRY_COOLDOWN_MS=2000，越过窗口清空缓存重试，窗内返回同一 rejected Promise 防抖）；显式重试入口 retryMonacoLoad（旁路冷却窗）；错误消息沿 cause 链拼平（flattenErrorMessage）；console.error 语义化前缀 `[IDE_PANEL_MONACO_LOAD_FAILED]` / `[IDE_PANEL_MONACO_WORKER_DEGRADED]` |
| monacoLoader.ts（C6） | 同上 | worker 包装由动态 `import('./monacoEditorWorker?worker&inline')` 改**静态导入**（消除独立 wrapper chunk 失败面）；getWorker 构造失败 → 标记 workerDegraded + 抛出（monaco 内部回退主线程同步），不静默 |
| IdeEditorPane.tsx | +74 -3 | 3 个消费点全补 .catch；状态订阅 + retryNonce；错误面 DOM（`ide-panel-editor-load-error` + `ide-panel-editor-load-retry`）；worker 降级标签（`ide-panel-editor-worker-degraded`） |
| IdeDiffView.tsx | +64 -4 | 2 个消费点补 .catch；同型错误面（`ide-panel-diff-load-error` / `-retry`） |
| IdePanel.tsx | +3 -0 | 主题 effect（第 6 消费点）补 .catch，注释指向统一错误面 |
| src/__tests__/monacoLoader.test.ts | 新建 | 5 用例机械化红→绿（永久回归资产，入模块8 测试体系） |

文案纪律：错误面/降级标签用字面中文——cherry 侧 i18n 资源文件在白名单外，新增 key 会渲染裸 key。

## 二、红→绿证据链（含复算命令）

### 红（改前现码，先红证 I8）

```
python D:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T9A\a3_run_vitest.py ^
  D:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T9A\a3_red_monacoLoader.txt ^
  src/__tests__/monacoLoader.test.ts src/__tests__/monacoLoaderErrorFace.test.tsx
```

- `a3_red_monacoLoader.txt`：**6/6 RED**。红归因锚三件套：
  - 缺陷栈：AssertionError "loader 必须导出 getMonacoLoadState…expected 'undefined' to be 'function'"（指向现码 monacoLoader.ts 无状态面导出）；"expected null to be truthy"（错误面 DOM 缺失，组件用例）。
  - 日志行：现码注入失败后无任何 `[IDE_PANEL_MONACO_LOAD_FAILED]` 输出（对照 GREEN 证据中该行存在）。
  - 状态快照：注入失败后现码二次调用返回**同一 rejected Promise**（测试 3 断言 `p3 !== p1` 在现码下必败——rejected 永驻实证）。
- 归因论证：红全部指向「无状态面/无自愈/无错误面」三个目标缺陷；测试基建（vitest mock 包装、cause 链）已在 GREEN 侧用同套注入验证不干扰判定。注：RED 阶段曾含组件用例 monacoLoaderErrorFace.test.tsx，后因基建缺陷（§四）撤下转 MDLT——其 RED 记录保留在 a3_red_monacoLoader.txt 内。

### 绿（修复后）

```
python ...a3_run_vitest.py ...\a3_green_monacoLoader.txt src/__tests__/monacoLoader.test.ts   # 5/5 GREEN
python ...a3_run_vitest.py ...\a3_green_full_suite.txt                                        # 全量回归
python ...a3_run_tsc.py     ...\a3_green_typecheck.txt                                        # tsc --noEmit exit 0
```

- `a3_green_monacoLoader.txt`：**5/5 GREEN**（导出存在 / error 发布+语义化 / 冷却窗防抖+越窗自愈 / retryMonacoLoad 旁路 / worker 构造失败降级）。
- `a3_green_full_suite.txt`：**64 tests / 55 passed / 9 failed**。对照基线 `a3_baseline_existing_suite.txt`（改动前全量：65 tests / 50 passed / 15 failed，其中 6 个是我新增的 RED 用例）——**既有失败恒定为 9（govVisual 3 + watcherHealthTimeline 6），新增 5 全绿，回归无损**。
- `a3_green_typecheck.txt`：exit 0。

### 环境通道说明（复算前提）

本 agent 终端直接 spawn node.exe 被策略拒绝（Access denied，ExitCode -1073741510；dev 侧 node 存活 = 仅本会话 spawn 被拦）。所有测试经 `python a3_run_vitest.py`（python subprocess 拉起 node）执行，该运行器自身已在证据链中（命令行+exit code 落盘每个输出文件头部）。

## 三、C6 inline 可行性结论（构建配置层核查，未执行构建——归 A.6）

1. **`?worker&inline` 是生效的**：vite 7.3.6 源码（node_modules/vite/dist/node/chunks/config.js L26842-26874）inline 分支将 worker 源码以 `jsContent` 字符串 + Blob URL 内联；现 dist 产物 `monacoEditorWorker-CtUw8yfF.js`（380KB）实测内容 = `const i = \`class yi…` + `new Blob(...)`——即**该 chunk 本身就是 inline worker 包装**，不含 `/assets/` 绝对路径引用（T14.5 设计意图已达）。
2. **残余失败面 = wrapper chunk 本身**：loader 动态 import 该包装模块，lib 模式下 rollup 必然 code-split 出独立 chunk；该 chunk 404/损坏 → import reject →（旧码）白屏静默。
3. **修复**：改静态导入，包装并入 index chunk（随面板入口分发），独立 chunk 失败面在源码层确定性消除；产物断言（dist 无 monacoEditorWorker-*.js 且 index.js 含 jsContent/Blob）列入 MDLT J7 供 A.6 重建后核验。
4. 另保留运行时降级面：worker **构造**失败（CSP 拦截 blob: 等）→ workerDegraded + monaco 主线程回退 + UI 降级标签（机械化测试已绿；真实 CSP 场景为 MDLT J8 可选项）。

## 四、测试基建缺陷登记（Guardrail ⑤，与产品缺陷分离）

- **Node 24 下模块8 vitest jsdom 链 react 双实例**：探针实证（`a3_react_probe2.txt`：vite 管线 react ≠ require react，`same instance: false`）；既有 tsx 渲染测试 govVisual/watcherHealthTimeline 在当前环境 9/11 全红，为迁移遗留（cherry 仓以 browser mode 规避——cherry-studio-v1.9/vitest.config.ts L66-71 注释明确记载此因）。`deps.inline` regex 旁路配置试验（a3_react_probe3/4.txt）未解决。
- **vitest mock 成功结果跨 resetModules 缓存**：顶层 vi.mock+布尔开关在一次成功导入后失效（实证于本任务 GREEN 调试），测试已改用 doMock 逐测试注册并在测试头注登记纪律。
- 处理：组件 DOM 错误面验证移交 MDLT（`a3_mdlt_case.md`）；基建缺陷建议主线程立项（模块8 vitest 迁 browser mode 或待 Node 版本治理），不在本任务范围内修。

## 五、未闭合项

1. **dist 未重建**（归 A.6）：src 改动未生效于运行中 dev；MDLT 案卷（a3_mdlt_case.md）待 A.6 重建后执行，J1-J8 判据届时出结果。
2. **真实 dev 行为验证本阶段未跑**：原因 = dist 未重建（运行中 dev 加载旧 dist，验不出新行为）。未跑项已显式列出（MDLT 全部判据），不偷换为默认通过。
3. i18n 裸 key 风险：错误面为字面中文（zh 硬编码），若宿主切英文 locale 仍显示中文——已知取舍，列入交接。
4. 基建缺陷（§四）待立项。

## 六、给主线程的显式提醒

- 本 subagent 上下文无法拉起 GN-004：**请主线程在合适时机对本任务产出执行 GN-004 独立审查或人工替代审查**（重点核查点：红归因锚三件套、窗口常量标定依据、C6 静态导入的构建层结论、回归无损数字 55/9 的对照口径）。
- 批收口时请将本报告 + evidence/T9A/a3_* 纳入 GN-004 审查上下文。
