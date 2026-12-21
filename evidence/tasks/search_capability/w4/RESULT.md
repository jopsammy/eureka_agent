# W4 · TUI 工具参数可见 + websearch 图标 + 同名合并保真 — RESULT

日期：2026-11-29　角色：叶（实现 + 自测）
可写面：`modules/模块16_TUI终端面/src/**`、本文件。

## 一、工程过程（改了哪些文件/函数）

| 文件 | 变更 |
|---|---|
| `src/ui/transcript.rs` | `Part` 新增 `tool_input: Option<String>`；`insert_part(...)` / `upsert_tool(...)` 各新增末位可选参数 `tool_input: Option<&str>`（旧调用点统一补 `None`）；`logical_rows` / `styled_logical_lines_opts` 的同名合并分支改为按顺序渲染每次 output；`push_tool_block` 在工具名行后追加参数摘要行；`tool_icon` 增 `websearch/web_search/search => "❖"`；新增 `tool_param_summary` / `truncate_chars`；新增 4 个单测 |
| `src/bridge/event_adapter.rs` | `handle_tool` 读取参数并写入模型；新增 `extract_tool_input`（优先 `input`，回退 `arguments` 字符串，解析成功规范化/失败保留原串，均不 panic）；`merge_history` 两处 `insert_part` 透传 `tool_input`；`HistoryPart` 测试字面量补 `tool_input: None`；新增 2 个单测 |
| `src/bridge/client.rs` | `HistoryPart` 新增 `tool_input: Option<String>`；新增 `value_input` 辅助；native/legacy 两条工具解析路径填充 `tool_input`（文本/非工具路径为 `None`） |
| `src/app.rs` | 测试用 `HistoryPart` 字面量补 `tool_input: None`（仅编译补齐，无行为变更） |
| `src/ui/layout.rs` | 测试调用点按新签名补 `None`（仅编译适配） |

## 二、参数摘要格式（count==1，工具名行下置一紧凑 dim 行）

- `grep` → `pattern="..." path="..." include="..."`（仅显示存在项）
- `glob` → `pattern="..." path="..."`
- `webfetch` → `url="..."`
- `websearch` → `query="..."`
- 其它工具 → 不显示（保持现状）
- 每项值按字符（char-safe，CJK 安全）截断至 40 字符，超出补 `…`；`.fg(theme.muted())` 渲染为次要行，与输出行同为缩进两格，计入既有行数/滚动模型。

## 三、图标选择

`websearch | web_search | search => "❖"`（U+2756）。与 `grep|rg => "⌕"` 明确区分；不与既有图标（`$ ✎ ✍ ▤ ⌕ ⌗ ⛓ ↯ ☑ ⚙`）重复。

## 四、同名合并保真（W7M-D）

`count>1` 时标题保持 `[工具] name ×N`（含 `· 失败k` / `· 进行k`），其下按 part 顺序渲染**每一次**非空 output（plain 与 styled 两路一致，styled 用 muted 色、经 `sanitize_text` 清洗）。不再静默丢弃。测试 `merged_same_name_tools_preserve_all_outputs`：三次 grep 的 `hit-one/hit-two/hit-three` 在 plain 与 styled 输出中均可检索到，且标题含 `×3`。

## 五、测试（真实数字）

命令：`cargo test`（模块目录 `modules/模块16_TUI终端面`）

```
test result: ok. 396 passed; 0 failed; 1 ignored; 0 measured; 0 filtered out; finished in 3.09s
```

- 本任务新增 6 个用例（全部 ok）：
  - `bridge::event_adapter::tests::tool_frame_input_captured_into_model`
  - `bridge::event_adapter::tests::arguments_string_parsed_or_preserved_without_panic`
  - `ui::transcript::tests::tool_input_summary_renders_grep_params`
  - `ui::transcript::tests::tool_input_summary_truncates_and_ignores_unknown_tools`
  - `ui::transcript::tests::merged_same_name_tools_preserve_all_outputs`
  - `ui::transcript::tests::websearch_tool_has_distinct_icon_and_query`
- 基线说明：契约所述“基线 327 passed”在本工作区快照中已偏旧；本次变更前实际约 390，变更后 396（+6），0 失败、1 ignored 不变。`cargo build` 亦通过。

## 六、残余风险

1. 参数摘要仅覆盖 grep/glob/webfetch/websearch 四类；bash/edit/write 等按契约保持不显示。
2. `input` 若为非 JSON 的裸字符串（如 bash 命令），`tool_param_summary` 解析失败即不显示——符合预期且不 panic，但该工具本就无摘要。
3. 历史接口若单帧 overhead 未带 `input`/`arguments`，则 `tool_input=None`，历史回放不显示参数（add-only，优雅降级）。
4. 合并渲染把多个 output 顺序并列，未加可视分隔符；仅保证不丢内容，未做逐次标号（契约允许）。
5. 编辑期间一次 PowerShell `Set-Content` 误将 `transcript.rs` 以 ANSI 重写导致 UTF-8 损坏；已从 `test_reports/instances/dev-155/.../transcript.rs` 基线快照（MD5 比对一致）恢复，并仅用保留 UTF-8 的编辑工具重做全部改动；最终 `cargo test` 全绿、无替换字符残留。

## 七、交接状态

状态：**已完成**（本叶闭合）。代码 + 测试证据 + 本 RESULT 已就位。
接续入口：如需扩展参数摘要覆盖面，改 `src/ui/transcript.rs::tool_param_summary` 的 `keys` 分支即可。
