# f42 语义分析 · 组级契约（冻结 v1 · 2026-11-26）

> 持有者：f42 语义分析中层（analysis lead）。叶必须按本契约产出，不得自创字段/域/优先级。
> 目的：把 opencode TUI（`opencode/packages/tui`，SolidJS + @opentui）的**全部用户可见语义**枚举为可机读清单，再与 eureka-tui（`modules/模块16_TUI终端面`，Rust/ratatui）逐条比对。

## 一、只读边界

- 只读：`D:\eureka_agent\opencode\packages\tui\**`（基线零改动）；必要时只读 `opencode/packages/{ui,protocol,session-ui}` 中 TUI 直接消费的类型/语义。
- 只读（供比对，叶 L8 用）：`D:\eureka_agent\modules\模块16_TUI终端面\**`。
- 写面（叶唯一可写）：`D:\eureka_agent\test_reports\f42\semantics\domains\<PREFIX>.md` 与 `domains/<PREFIX>.json`。
- 禁止：改产品代码、改 opencode、跑长测试、跑 dev/核/桥、按名清场、重启共享面。

## 二、逐文件读，不得只 grep

每个叶必须**逐文件完整读**其负责的文件（用 Read，必要时分段），证据用 `file:line`（相对 `opencode/packages/tui/` 或 `modules/模块16_TUI终端面/`）。

## 三、域与编号前缀（冻结，不得改）

| 域 key | 前缀 id | 语义域 | 负责叶 |
|---|---|---|---|
| shell | `SH` | app shell / 路由 / 键位系统 / 命令面板 / which-key / help / 启动 | L1 |
| session-view | `SV` | 会话视图：消息列表、流式渲染、滚动/跟随/虚拟化、消息部件(reasoning/tool/code/markdown/diff) | L2 |
| stream-sync | `SS` | 事件流/sync 数据模型/会话生命周期/消息 part 增量/取消中断/错误 | L3 |
| prompt | `PR` | 输入编辑器/composer（多行、光标、撤销、历史、粘贴、IME、附件、autocomplete、stash） | L4 |
| dialog | `DG` | 对话框（权限/提问/模型/agent/会话列表/重命名/fork/timeline/help/主题/状态/MCP/provider…）+ toast + 通知 | L5 |
| chrome | `CH` | 侧栏(sidebar)/footer/状态栏/遥测(token/成本/模型/LSP/MCP)/主题/语法高亮/宽字符/home 与 tips/终端集成(resize/suspend/剪贴板/通知)/插件 | L6 |

> eureka 侧能力基线（非 opencode item）由 L8 产出，前缀 `EC`，写入 `domains/eureka_capability.{md,json}`。

## 四、item 字段（冻结，JSON 数组每元素必须含全部键）

```json
{
  "id": "SV-014",
  "domain": "session-view",
  "semantic": "一句话用户可见行为（做什么，不是怎么实现）",
  "trigger": "键位/命令/事件/自动/鼠标（具体，如 `PgUp`、`ctrl+p`、`message.part.delta`、自动滚动）",
  "expected": "可见结果；含边界行为（空态/溢出/断线/长文本/取消/无权限/Windows 差异）",
  "data_source": "sdk SSE 事件名 / sync store / local state / bridge HTTP；无法确定写 `未确认` 并说明",
  "opencode_evidence": ["src/routes/session/index.tsx:123"],
  "priority": "P0|P1|P2",
  "platform": "win32/ConPTY/IME/mouse/suspend 等；无则 `none`",
  "source_leaf": "L2"
}
```

## 五、优先级定义（冻结）

- **P0 = 「看上去可以用」的最低集**：打开即见正确布局；模型回复**增量流式上屏**（不必等整段）；转写可键盘+鼠标滚动且跟随；composer 可多行编辑（光标左右/退格/删除/换行/粘贴）并提交；footer 有键位与上下文提示；右侧栏（会话/集群）正确渲染不畸变；能新建/切换会话；错误与等待态可见（spinner/status）。
- **P1 = 完整复刻必需**（日常可用的全部语义）：消息部件分型（assistant/user/tool/reasoning/code/markdown/diff 折叠）、权限/提问对话框、命令面板/slash 自动补全、输入历史、取消/中断、toast、会话列表/重命名/新建、帮助、主题切换。
- **P2 = 锦上添花/平台相关**：主题库/动画、音频/注意提示、插件体系、workspace/share/fork/timeline、导出、MCP/LSP 详情、终端标题、suspend、遥测细节。

> P0 判定准绳：人类验收原话「至少应该是一个**看上去可以用**的 tui」。拿不准时归 P1，不轻易归 P0；但**流式/滚动/刷新/footer/右栏/会话切换/错误可见**必须 P0。

## 六、完整性要求

- **不得用「其他」兜底**。每个用户可见语义必须落为 item。宁可条目多。
- 每个域先写出该域的**语义子面清单**（md 顶部），再逐条 item。
- 若某语义在源码中确实没有（例如某快捷键不存在），不要臆造；只记录源码中真实存在的语义。
- 边界/平台差异（Windows ConPTY/IME/mouse/宽字符/无颜色终端）单列 item 或写进 `expected`。

## 七、叶返回（给中层的短摘要，≤40 行）

1. 域 key + 产出文件路径；
2. 条目总数与 P0/P1/P2 分布；
3. 该域内**最影响可用性**的 3–5 条（id + 一句）；
4. 平台/终端依赖项清单；
5. 诚实边界：未读到的文件 / 不确定的数据源 / 疑似测试覆盖但无实现；
6. `task_id`（你的拉起方会捕获）。

## 八、md 表格列（与 json 对齐）

`| id | semantic | trigger | expected | data_source | priority | platform | evidence |`

## 九、红线

- 不得把「opencode 有」写成「eureka 有」（本阶段只做 opencode 清单；比对归中层）。
- 不得把未读文件标记为已读。
- 证据 `file:line` 必须真实可核；中层会抽查。
