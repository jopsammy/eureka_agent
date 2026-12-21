# F21 · E2 调研报告 —— monaco 默认面治理（R.2）

> 日期：2026-10-05 · 阶段 A 调研（零产品改动）· 基准：`.trae/specs/f21-ide-workbench/spec.md` §三 E2 / `tasks.md` R.2
> 纪律：popper-sword-coding（先红后绿 / 器械自检 / 红先证两跑）；探针文件已删，证据全留本目录。

---

## 1. 读证摘要（file:line 全落）

### 1.1 四区布局组件树（实测结构）

```
PanelContainer (IdePanel.tsx:353)
├─ PanelHeader (:355)  ·  IdeStatusBar (:364)  ·  IdeSearchBar (:365)  ·  ToolbarRow (:370)
├─ DiffList (:390-414)  ← E18 sessionDiff 结果，独立条件块，非四区之一
└─ BodySplit (:415, data-editor-maximized)
   ├─ ContentZone (:419, data-workspace-zone="editor-diff-terminal")
   │  ├─ ZoneLabel(editor) (:420)                    ← 恒渲染
   │  ├─ MemoEditorPane (:421-429)                   ← 恒渲染（收 maximized/onToggleMaximize）
   │  └─ {!editorMaximized && (<> … </>)} (:430-443) ← 最大化总开关，内部【无任何数据面条件】
   │     ├─ ZoneLabel(diff) (:432)                   ← 无数据也渲染
   │     ├─ MemoDiffPanel (:433)                     ← files={ctx?.affectedFiles ?? EMPTY_AFFECTED_FILES}
   │     ├─ ZoneLabel(terminal) (:434)               ← 恒渲染（E3 域，本调研不治理）
   │     ├─ MemoTerminal (:435)                      ← frames={terminalFrames}
   │     └─ MemoTraceTimeline (:436-441)             ← traces/watcherHealth 来自 store
   └─ {!editorMaximized && (<TreeZone data-workspace-zone="tree">…MemoFileTree…</TreeZone>)} (:446-462)
```

### 1.2 关键行摘录

| 主题 | 位置 | 事实 |
|---|---|---|
| 四要素同屏纪律头注 | `IdePanel.tsx:6-9` | 「状态条 + 文件树 + diff + 终端同屏可见」原文（T13 13.5）——B1 tab 化与之正面冲突 |
| editorMaximized 状态 | `IdePanel.tsx:76-78` | 本地 useState（纯视图态不入 store；注释明示 EditorPane 始终挂载故 monaco 实例不重建） |
| 最大化切换 | `IdePanel.tsx:306`（toggleEditorMaximized）→ `:427-428` 传入 EditorPane | 稳定引用（C 项 memo 纪律） |
| diff/终端/时间线三区总条件 | `IdePanel.tsx:430-443` | 仅 `!editorMaximized` 一个条件；**内部无数据面判据**——三区在「非最大化且无数据」时仍全量渲染 |
| 树区条件 | `IdePanel.tsx:446-462` | 同 `!editorMaximized` |
| diff 数据源 | `IdePanel.tsx:74`（ctx state）+ `:82`（`idePanelContextBus.subscribe(setCtx)`）+ `:433` | **diff 数据不走 idePanelStore**——来自 `idePanelContextBus`（`idePanelContext.ts:22-26` Ec7AffectedFile / `:29-38` Ec7PanelContext / `:56-59` publishEc7Context）；空值兜底 = 模块级常量 `EMPTY_AFFECTED_FILES`（`IdePanel.tsx:57-58`） |
| traces/watcherHealth 数据源 | `IdePanel.tsx:79`（`useIdePanelStore()` 解构）→ `idePanelStore.ts:114,117` | store 直取，无 selector 层；`addWatcherHealth` 直通 setState（`idePanelStore.ts:249-257`，无 200ms 批窗） |
| diff 空态 | `IdeDiffPanel.tsx:28-31`（active memo：`files.length===0 → null`）+ `:33-35` 空态分支 | testid `ide-panel-diff-empty`；EmptyState 样式 `:72-80` **flex:1 + min-height:80px** = 实打实占位 |
| 时间线空态 | `IdeTraceTimeline.tsx:58-59` + `:61-63` 空态分支 | 判据 `traces.length===0 && health.length===0` 现成；testid `ide-panel-timeline-empty`；EmptyState `:236-244` **flex:1 + min-height:50px**；容器 `TimelineContainer:118-124` 另有 min-height:60px |
| 编辑器创建选项 | `IdeEditorPane.tsx:85-93` | `readOnly:true` / `automaticLayout:true` / `fontSize:12` / `minimap off` / `scrollBeyondLastLine:false` / `wordBasedSuggestions:'off'` / `lineNumbersMinChars:3`；**wordWrap 未设置（默认 'off'）** |
| readOnly 动态化 | `IdeEditorPane.tsx:98` + `:173-176` | `readOnly = gateLocked \|\| !file`（E9 锁即归属）——`readOnly` 不是静态默认值，治理时不得硬钉 |
| 编辑器空态/错误分支 | `IdeEditorPane.tsx:283-292`（monaco load error 面）/ `:293-299`（EditorBody vs EditorEmpty：oversize / 无文件） | EditorPaneContainer `flex:2; min-height:120px`（`:304-310`） |
| 数据面上限 | `idePanelStore.ts:64-69` | TRACE_MAX=500 / TERMINAL_MAX=1000 / WATCHER_HEALTH_MAX=100 / BATCH_WINDOW_MS=200 |

### 1.3 spec 既有事实的修订点（与 spec §一 对照）

- **事实 9 表述精化**：「diff 区、时间线区无数据时仅空态（仍占屏位）」——实测占位是**双层**的：① 父组件 `IdePanel.tsx:430-443` 无条件渲染 ZoneLabel + 面板本体；② 子组件空态 `flex:1 + min-height`（diff 80px / 时间线 50px+60px）。**B3 的最小改动点在父组件层（:430-443 内部加数据判据），不在子组件空态层**——子组件空态可保留作「有判据但边界竞态」的兜底。
- **spec §三 E2 判据 `files.length===0` 的落点精化**：diff 的 `files` 不在 store，在 `ctx?.affectedFiles`（IdePanel.tsx:433）——判据应写为 `(ctx?.affectedFiles?.length ?? 0) === 0`；traces/watcherHealth 的判据 `traces.length===0 && watcherHealth.length===0` 可直接取 store 解构值（:79），**均无需新增 selector**。

---

## 2. 探针记录（R.2.2）

### 2.1 探针设计

- 临时文件：`src/__tests__/f21probe_e2.test.tsx`（9 用例）+ `f21probe_e2_red.test.tsx`（2 用例 RED 直证）——均已删除。
- 手法（手法库 #5 边界 mock + #7 变因对照）：IdePanel 依赖 Monaco/xterm 在 jsdom 不可挂载（e12Zoom.test.tsx:18-21 头注既有工程事实）⇒ **vi.mock 全部子组件为 data-testid 锚点 stub**（stub 不镜像实现逻辑，仅提供 DOM 锚），真实 `deps`/`idePanelContextBus`/`idePanelStore`/`hostApi` 契约形注入；被测对象 = **IdePanel 的条件渲染结构**（消费方契约 = DOM 公开面）。
- 器械自检（I7）：首格断言 `ide-panel`/`stub-editor`/`stub-statusbar` 锚点命中 > 0，证明观测动作确实发生（命中 0 不得报产品红绿——已通过）。
- 数据注入确定性：diff = `publishEc7Context`（真实总线 API）；watcherHealth = `addWatcherHealth`（直通 setState，无批窗）；零 sleep。

### 2.2 红先证两跑证据

| 跑 | 文件 | 结果 | 证据 |
|---|---|---|---|
| **RED 直证跑** | `f21probe_e2_red.test.tsx` | **2 failed（期望失败）**：`RED-a expected <div…> to be null` / `RED-b expected <div…> to be null` | [red_e2_direct.txt](red_e2_direct.txt) |
| **GREEN/包装跑** | `f21probe_e2.test.tsx` | **9 passed**：RED 包装格（`expect(反事实断言).toThrow()` 判定非恒真 ✓）+ 现状 GREEN 格（无数据占位在场 ✓）+ 最大化幂等 2 格 + 有数据格 2 格 + 器械自检 1 格 | [probe_raw_output.txt](probe_raw_output.txt) |
| **基线回归** | `e48LoadOnExpand` + `e12Zoom` | **10 passed**（实施批的改前回归基线） | [baseline_e48_e12.txt](baseline_e48_e12.txt) |
| **清理后全量** | 模块8 全套件 | **14 files / 121 passed**（探针删除后零残留） | [full_suite_after_cleanup.txt](full_suite_after_cleanup.txt) |
| **目录证据** | 删除前 16 项（含 2 探针）/ 删除后 14 项（=开工前） | [dir_before_delete.txt](dir_before_delete.txt) / [dir_after_delete.txt](dir_after_delete.txt) |

红归因锚（三件套）：① 缺陷栈 = RED 直证 FAIL 原文（`expected <div data-testid="stub-diff-panel"…> to be null`——指向 `IdePanel.tsx:433,436-441` 无条件渲染）；② 日志行 = vitest 失败输出（red_e2_direct.txt）；③ 状态快照 = 注入前（ctx=null / store 空）vs 断言时（stub 锚点在场 = 占位实证）。归因论证：红的触发路径为 `IdePanel.tsx:430-443` 的「仅有最大化条件、无数据面条件」这一结构事实；器械自检格证明锚点命中 > 0，排除测试自身缺陷。

### 2.3 现状行为矩阵（实测记录 = B3 改前基线）

| editorMaximized | diff 数据 | traces+health | diff 区 | 时间线区 | 判定 |
|---|---|---|---|---|---|
| false | 无 | 无 | **渲染（占位）** | **渲染（占位）** | 现状；B3 目标 = 不渲染（RED 已证） |
| false | 有 | — | 渲染（count=1） | — | B3 下行为不变（基线格） |
| false | — | 有 | — | 渲染（health=1） | B3 下行为不变（基线格） |
| true | 无 | 无 | 不渲染 | 不渲染 | **幂等格：B3 落地前后行为一致**（最大化优先于数据面，正交无冲突） |
| true→false 往返 | 无 | 无 | 隐藏→回场 | 隐藏→回场 | 现状幂等往返 ✓ |

---

## 3. B1~B4 选型对比表定稿（以 spec §三 E2 表为基线，实测修订）

| 候选 | 代价（实测修订） | 风险 | 结论 |
|---|---|---|---|
| **B1** TAB 化 | **高（实测确认）**：需重写 `BodySplit/ContentZone/TreeZone`（:415-463 整块）+ 重定 E12 maximize 语义（:430-443,:446-462 两处分支作废重设）+ 打破头注「四要素同屏纪律」（:6-9，T13 13.5）+ 与 E37「树居最右」布局裁决冲突；e12Zoom 的编辑器级最大化用例语义需重写 | 高（交互习惯断裂 / 与 maximize 冲突 / 两处既定裁决返工） | **否决（维持 spec 原判）**——除非人类 [V] 明确要 tab |
| **B2** 可折叠分区 | 中：ZoneLabel（:420,:432,:434 + 树 :448）升级为可点击折叠头 + 每区 collapsed 态（纯 UI 态，组件本地或 store 均可，**不入 public 契约**）；折叠态记忆化需设计（未验证项） | 低-中（与 maximize 交互幂等已由探针 R2 格证明正交） | **备选/组合（维持）**——有数据时的二级治理 |
| **B3** 按需浮现 | **低（实测确认）**：改动点 = `IdePanel.tsx:430-443` 一处——diff 区包 `(ctx?.affectedFiles?.length ?? 0) > 0 && …`，时间线区包 `(traces.length > 0 \|\| watcherHealth.length > 0) && …`；**所需值已在 :74/:79 解构现成，零新增 selector、零新文件**；子组件空态（`IdeDiffPanel.tsx:33-35` / `IdeTraceTimeline.tsx:61-63`）保留作兜底不动 | 低（RED/GREEN 矩阵已实测；有数据格行为不变有基线） | **拟采纳（主）（维持并升级 = 定稿）** |
| **B4** 仅修空态文案 | 最低 | 未解决「无数据占位」（探针 RED 已证占位为结构事实，非文案问题） | **否决（维持）** |

**B2×B3 交互矩阵**（叠加可行性）：

| 数据态 | B3 单独 | B2+B3 叠加 |
|---|---|---|
| 无数据 | 区不渲染 | 区不渲染（折叠态无意义，不暴露） |
| 有数据·默认 | 区渲染展开 | 区渲染，按折叠记忆态展开/折叠 |
| 有数据→数据清空 | 区消失 | 区消失；折叠态保留（数据再来时恢复）——需一句设计决策（建议保留记忆） |
| editorMaximized=true | 三区不渲染 | 同左（折叠态被最大化覆盖，还原后恢复）——探针 R2 幂等格已证正交 |

**B1 真实代价补充**：除布局重构外，E12 的「最大化 = 隐藏兄弟区」语义（:430-443,:446-462）在 tab 化后失去指涉（tab 本就单区显示），`editorMaximized` 状态与 `onToggleMaximize` 按钮（`IdeEditorPane.tsx:272-281`）需整体退役或重定义——**沉没成本 = E12 整套（f13 T9-F.2）+ e12Zoom 5 用例**。

---

## 4. 可行性预判

**B3 主 + B2 辅成立（高置信）**。

- B3 最小改动点清单（定稿）：
  1. `IdePanel.tsx:432-433`——diff 区（ZoneLabel + MemoDiffPanel 一并）外包 `(ctx?.affectedFiles?.length ?? 0) > 0 && (…)`；
  2. `IdePanel.tsx:436-441`——MemoTraceTimeline 外包 `(traces.length > 0 || watcherHealth.length > 0) && (…)`；
  3. 无需触碰：store（值已解构）、子组件空态（保留兜底）、`IdeEditorPane.tsx`（E2 不触，归 E1 文件面纪律维持）、`public/**`（零擅动）。
- 与 editorMaximized 幂等的具体设计建议：**B3 判据只加在 `!editorMaximized` 分支内部**（:430-443 之内），不动外层最大化条件——探针 R2 幂等格（maximized 且无数据 → 三区不存在）在 B3 前后行为一致，天然幂等；还原时按当时数据面重新求值（无数据则不出现），语义自洽。
- 实施批回归基线：e48(5) + e12(5) 全绿（baseline_e48_e12.txt）；建议实施批把本探针的两类 RED 断言转正为永久回归（GREEN 化：无数据 → 断言不渲染）。

---

## 5. 编辑器默认面治理建议

| 选项 | 现状（`IdeEditorPane.tsx:85-93`） | 建议 | 依据 |
|---|---|---|---|
| `fontSize: 12` | 12 | **评估提升至 13**（候选，待 [V]；与 E3 终端字号 11→12/13 联动定稿，避免编辑器/终端字号倒挂） | 面板窄（默认档 min(40vw,640px)），12 尚可但偏小；cherry 全局编辑器字号基准**未验证**（列入未验证项） |
| `readOnly` | 动态：`gateLocked \|\| !file`（:98,:175） | **保留**（E9 锁即归属，非静态默认值，治理勿硬钉） | spec 拟采纳一致 |
| `minimap: off` | off | **保留**（窄面板 minimap 无信息量，最小面纪律） | 同上 |
| `wordWrap` | 未设置（默认 'off'） | **建议暂保持 'off'，待 E1 耦合决策**：若 E1 落地「.md 默认预览态」，源码态换行需求大减；若人类常在源码态读长文，再开 'on'（[V] 项） | 编辑器承载代码 + markdown 双用途；'on' 对代码行号对齐有损 |
| `lineNumbersMinChars: 3` / `scrollBeyondLastLine: false` / `wordBasedSuggestions: 'off'` | 现状 | 不动（无舒适度痛点证据） | — |

---

## 6. 未验证项清单（如实标注）

1. **真实 cherry 渲染进程中的观感**（收敛后布局/空态消除的视觉效果）——jsdom stub 级已证结构，真实 Monaco/xterm 下的 DOM 与送显帧归通道 B / F16 复核（e12Zoom.test.tsx:18-21 头注：IdePanel 依赖 Monaco/xterm 在 jsdom 不可机械化为既有工程事实）。
2. **终端区空态**是否同样占位（`IdeTerminal` 空态行为未实读——E3 域，本调研未覆盖）。
3. cherry 全局/其他编辑器的字号基准（fontSize 13 建议的一致性核对对象）。
4. B2 折叠态的持久化位置与记忆化设计（组件本地 vs store vs localStorage）——未设计。
5. `wordWrap` 人类偏好（[V] 待定）。
6. B3 不渲染 diff 区时 `IdeDiffView`（Monaco DiffEditor）的加载收益量化（定性：不渲染即不创建 diff editor，正面；未定量）。
7. E18 `DiffList`（:390-414，sessionDiff 清单块）与 B3 的观感一致性（它有自己的条件块，不受 B3 影响；是否需要同样治理未评估）。

---

## 7. craft 候选（可跨任务复用手法）

| # | 候选 | 作用域标签 | 证据 | 日期 |
|---|---|---|---|---|
| C1 | **jsdom 下布局条件渲染的 stub 隔离手法**：被测容器依赖 Monaco/xterm 等 jsdom 不可挂载子组件时，vi.mock 全部子组件为 `data-testid` 锚点 stub（不镜像实现），真实 deps/contextBus/store 契约形注入——把「布局条件结构」从「子组件渲染能力」解耦出来单测；器械自检首格钉锚点命中 > 0 | `[实现内通用]` | f21probe_e2 9/9 通过（probe_raw_output.txt）+ RED 直证 2 failed（red_e2_direct.txt） | 2026-10-05 |
| C2 | **红先证「双文件」跑法**：主探针文件内 RED 用 `expect(反事实断言).toThrow()` 包装（套件保持绿、可进 CI）+ 独立 `_red` 直证文件裸写目标断言跑出真 FAIL 留原文证据——兼顾「判据非恒真的形式化证明」与「红证据原文留档」两要求 | `[实现内通用]` | 同上两证据文件 | 2026-10-05 |

> 入册路径：按 spec §11.3 通道（craft 候选报告 → GN-004 → H4 人类批准 → 追加至 `.trae/documents/工艺锚点族/10_机器活测与对账手册.md`）——本报告仅登记候选，不入册。

---

## 附：本目录证据清单

| 文件 | 内容 |
|---|---|
| `probe_raw_output.txt` | 主探针 9 用例全绿输出（RED 包装格 + 现状 GREEN 格 + 幂等格 + 有数据格 + 器械自检） |
| `red_e2_direct.txt` | RED 直证跑 2 failed 原文（红证据） |
| `baseline_e48_e12.txt` | e48+e12 基线 10 全绿 |
| `full_suite_after_cleanup.txt` | 探针删除后全量 14 文件 121 全绿（零残留证明） |
| `dir_before_delete.txt` / `dir_after_delete.txt` | 探针删除前后目录（16 项 → 14 项 = 开工前） |
