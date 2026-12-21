# G2 面板 R3 · 静态选择器 / 消费链复核（S-A1）

> 状态：**静态复核，未跑 live**。B01-G01 / CS-03 仍为 `UNDECIDABLE(g2_panel_dom_zero_R3)`；
> 本文给出证据与消除方案，**不把 UNDECIDABLE 改写成 PASS**。

## 1. 消费链（原文锚）

| 环节 | 位置 | 事实 |
|---|---|---|
| 挂载 | `cherry-studio-v1.9/src/renderer/src/pages/agents/AgentChat.tsx:61,983` | `import { PinnedTodoPanel }` + `{!isSubagentView && <PinnedTodoPanel topicId={buildAgentSessionTopicId(activeSessionId)} />}` |
| 选择器 | `.../home/Inputbar/hooks/useActiveTodos.ts` | `useAppSelector(state => selectActiveTodoInfo(state, topicId))` |
| 组件 | `.../home/Inputbar/components/PinnedTodoPanel.tsx:35` | `const [isCollapsed, setIsCollapsed] = useState(true)`（默认折叠） |
| 空态 | 同文件 `:52-54` | `if (!activeTodoInfo) return null` |
| 头部分支 | 同文件 `:64-73` | 折叠且 `activeTodo` 存在 → 显示 `activeTodo.activeForm/content`；否则显示 i18n title |
| 列表 | 同文件 `:79-88` | `todos.map(...)` 始终渲染；折叠时 `max-height:0`（文本仍在 DOM） |
| 消息流排除 | `.../MessageAgentTools/index.tsx:245-248` | `if (tool?.name === AgentToolsType.TodoWrite) return null`（TodoWrite 永不在消息流渲染） |
| i18n title | `i18n/locales/zh-cn.json:676-679` | title 含「个任务」；en-us 为 `{{completed}}/{{total}} tasks completed` |

## 2. 探针判据

`run_b2_todo.py:39-46` 的 `PANEL_JS` 只用 `panel_title = /个任务/.test(document.body.innerText)`；
`:180-182` 的 `6_ui_render.ok = panel_title && len(key_hits) >= 1`。

`evidence/b2-todo-g2/probe_result.json` 实测：

- `key_hits = [阅读作业3L1I, 检查配置WNHI, 总结发现VJE8]`（3/3 命中）
- `dom_body_has_nonce = true`
- `panel_title = false`
- 其余 7 环 PASS；`selfcheck.ok = true`；`red_first.pair_ok = true`

## 3. 判定

由 `index.tsx:245-248` 静态排除 TodoWrite 消息流渲染，**3 个 key 只能来自 PinnedTodoPanel**；
且 `isCollapsed=true` + 首条 `in_progress` → 头部走 `activeTodo` 分支，**i18n title「个任务」必然不显示**。
因此 `panel_title=false` 是**预期行为**，不是面板缺席，也不是产品红。

**结论：R3 = 器械/判据失配（D-T2 selector + D-T1 oracle 恒假分支），不得据此判产品红/绿。**
当前 `UNDECIDABLE` 保持诚实登记。

## 4. 消除方案（供 L-1 live，执行前须红先证）

### 方案 A（测试侧，无产品改动；首选）

把 ring 6 的 panel 存在性判据改为：

```
panel_present = (panel_title) OR (len(key_hits) >= 1 AND todowrite_excluded_from_message_stream)
```

其中 `todowrite_excluded_from_message_stream = true` 由静态锚 `index.tsx:245-248` 固定。
建议探针同时记录 `panel_title / key_hits / dom_body_has_nonce` 三项，保留原始观测。
**红先证（L-1 执行）**：RED = 注入一个不在 DOM 的 ghost key → `key_hits=0` → ring6 false（期望）；
GREEN = 真实 key → `key_hits>=1` → ring6 true。

### 方案 B（产品侧，owner = f27 UI owner；本轮不改）

在 `PinnedTodoPanel` 的 `Container` 或 `PanelHeader` 加稳定 `data-testid="pinned-todo-panel"`，
探针改用 `querySelector('[data-testid=pinned-todo-panel]')`。更耐久，但属产品改动，需 owner 执行。

### 方案 C（辅助，不单独判绿）

在执行时先点击 `PanelHeader` 展开（`isCollapsed=false`）再读 title；需 UI 动作读回闭环，
且仍受「UI 点选 ≠ 行为链」纪律约束，不能单独作为 PASS 依据。

## 5. 残余

- 本复核为静态；方案 A 的探针补丁与红先证必须在下一次 L-1 live 真实执行后才可判 `PASS`。
- 当前不得宣称 B01-G01 / CS-03 闭合。
