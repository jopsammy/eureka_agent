# T9-N6b 波普尔之剑六步留痕（P0-B 模块8 真相面 + 渲染层埋点五指标）

> 任务书指定假闭合风险 = 「埋点是否真的接到渲染层上报链」——必须用**独立观测**证明指标真值随真实 reveal 行为变化（不得只靠单元测试合成注入）。

## ① 定标尺（三选一不变量 + 窗口化）

本边界 = 「渲染层 IDE 活动面计数 → 1Hz 上报帧 → 主进程快照/导出包」跨进程契约。
三选一取 **(c) 对账收口**：

> 注入后 N 窗口内，**导出包/快照 rendererProbe 五指标**（第二证据源）须与 **真实触发行为**（第一证据源）一致；不一致或 NaN/缺失即 FAIL；静默永久 0 = 静默错误。

窗口标定：N = 30s。依据 = 上报链最坏延迟 = 1Hz 上报周期（实测 median 1027ms，见 `t9n6b_calibration.json`）× ~30 余量 + 面板冷启/树加载（大树 2933 节点）余量。注释见 `f13_t9n6b_live.py` 与 `f13_t9n6b_trigger.py`。

## ② 布探针（观测面 + 参照通道）

- 观测面：`snapshot.rendererProbe` 五字段（revealRequests / treeNodesLoaded / editorOpenCount / lastRevealPathTail / lastRevealSource）；`moduleMatrix.M8`；导出包 `snapshot.json`；DOM `ide-panel-editor-toolbar[data-path]`。
- 参照通道（基线）：**点击前**渲染层上报全 0（`obs_baseline`，见 `t9n6b_live.json`）。
- 波形的两路：源1 行为源（真实点击 + 编辑器打开），源2 观测面源（五指标真值随之上报）。

## ③ 证据勘察（file:line，假设先行）

| # | 假设 | 勘察锚点 |
|---|---|---|
| H1 | reveal 请求收口唯一且可计数 | `modules/模块8_IDE协同面/src/idePanelStore.ts:292` requestJump |
| H2 | 编辑器打开次数 = openFile 新路径 | `idePanelStore.ts:333` openFile（`if (!(path in files))` 计一次） |
| H3 | 树节点加载数 = trees 态 | `IdeFileTree.tsx` trees→countTreeNodes effect |
| H4 | 上报帧可携带五指标 | `modules/模块10_黑盒真相感知/src/ui/rendererReporter.ts` buildReport + `readIdeActivity` dep |
| H5 | 链路唯一接线点 = cherry 渲染层 | `cherry-studio-v1.9/src/renderer/src/pages/agents/blackboxHost.ts` import `@ide-panel` + `readIdeActivity: () => ideActivityProbe.snapshot()` |
| H6 | 五指标经 `{...report}` 自动落快照 | `orchestrator.ts` buildSnapshot（`...(report !== null ? { rendererProbe: {...report, reportAgeMs} } : {})`） |
| H7 | M8 第二真相面 | `orchestrator.ts` buildModuleMatrix M8 分支（host.m8 缺席 + 渲染帧 IDE 活动 → 非 UNKNOWN） |

依赖边界（钉死）：模块10 与模块8 **零依赖边**（`depDag.assert.test.ts` 双向静态断言，本批 5/5 绿）→ 接线**必须**走 blackboxHost.ts。

## ④ 注入设计（手法库选型）

- **手法 7 变因对照/消融**：改前（红）rendererProbe 无五字段 + M8 可能 UNKNOWN；改后（绿）真值随真实 reveal 变化 → 差即该实现的作用。
- **手法 2 await 窗口内事件注入**：真实窗口内（页面载入后）注入一次真实 chat_ref 点击（确定性 UI 入口）。
- 探头落点：导出包 `rendererProbe`（结构性触发 = 真实点击；波形 = 五指标 0→真值）。

## ⑤ 先红 + 归因锚（三件套）

- **缺陷栈**：改前 `test_reports/f13_t9n6b_red_m10.txt`（`AssertionError: expected undefined to be 3` / `expected 'UNKNOWN' not to be 'UNKNOWN'`）+ `f13_t9n6b_red_m8.txt`（`AssertionError`/`TypeError: Cannot read properties of undefined`）。
- **日志行/状态快照**：改前 `obs_pre.rpKeys` 不含五字段、`repr` 无 IDE 活动面键（`utils/report` 组帧缺 dep）。
- **归因论证**：红的触发路径 = rendererReporter 无 `readIdeActivity` dep（模块10）+ 模块8 无 `ideActivityProbe` 单例 + blackboxHost 未注入——三件套共同排除测试自身缺陷。

### 归因二次验证：**假闭合的独立性证伪（本批最关键观测）**

程序化触发尝试（`f13_t9n6b_trigger.py`）：页面内 `import('/@fs/.../模块8_IDE协同面/dist/index.js')` 取 store → `requestJump` → **该导入实例** `after.revealRequests=1`，但**应用侧上报真值 `rp.revealRequests=0`（不动）** → 证明**导入实例 ≠ 应用实例**（ESM 按 URL 缓存，URL 不一致即双实例）。

**教训**：若只看「导入模块的快照」会误判「链路已通」——正是「自造观测面真值必须用独立源交叉」的实证。故最终以**应用侧上报的导出包真值 + 真实点击行为**为独立源（不得以导入实例自证）。

## ⑥ 收口验证（红→绿 + 回归 + 入库）

- **绿**：`f13_t9n6b_m8_suite.txt`（102p/12）+ `f13_t9n6b_m10_suite.txt`（299p/23）+ module8/10 `tsc` 0 + cherry blackbox 63p + cherry `typecheck:node/web` 0；depDag 5/5 + noPeriodicTimer 4/4。
- **通道 B（独立观测）**：真实点击 → 五指标 `0 → {revealRequests:1, treeNodesLoaded:2933, editorOpenCount:1, lastRevealPathTail:'t9n6b_probe.md', lastRevealSource:'chat_ref'}`；编辑器打开同文件（`editorPath` 命中 + monaco 挂载）；导出包 `rendererProbe` 携真值；M8=ACTIVE（非 UNKNOWN）；帧预算 41314B≤48KB；隐私 PASS；1Hz 节流标定。
- **永久回归资产入库**：`modules/模块8_IDE协同面/src/__tests__/activityProbe.test.ts`、`modules/模块10_黑盒真相感知/src/ui/__tests__/rendererReporter.ideActivity.test.ts`、`.../collector/__tests__/m8RenderSurface.test.ts`、`.../ui/__tests__/blackboxHostIdeActivityWiring.test.ts`（后者**结构化拦截**「计数器定义但未接线」假闭合）。

## 出口（步骤⑦ 新域候选登记）

- 新判据句式：「跨进程上报面终值断言」——**禁止以导入/重建的对端实例自证链路**；必须以被观测系统的真实产出（导出包/快照）为第二源。
- 新手法：**「同实例校验」**——模块 URL 导入后先比对「导入实例侧计数变化是否传导到应用侧真值」，不传导即为双实例（本批实证）。
