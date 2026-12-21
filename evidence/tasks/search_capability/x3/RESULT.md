# X3 · tool_param_summary 控制字符注入修复

## 问题（R2b）
`transcript.rs` 的 `tool_param_summary`（被 `logical_rows` 的 `:738` 与 `push_tool_block` 的 `:1293` 调用）把模型给的 `pattern/query/url` 原样拼进渲染行：可注入 ANSI 转义、换行、`\r`、`\t`、NUL，破坏 TUI 布局。

## 修法
1. 新增 `sanitize_tool_param(&str) -> String`（`transcript.rs`，位于 `tool_param_summary` 之前）：
   - `\r` / `\n` / `\t` → 单个空格（值无法把摘要拆成多行）；
   - 其余控制字符 `\x00-\x1f`（含 ESC `\x1b`，故 ANSI 序列的 ESC 被直接丢弃）与 `\x7f` → 剔除；
   - 可打印 Unicode（含 CJK）原样保留。
2. `tool_param_summary` 内对每个取值先 `sanitize_tool_param` 再 `truncate_chars(.., 40)`：截断按 `chars` 而非 bytes，UTF-8 安全。两条渲染路径（plain / styled）共用同一函数，故两处都被覆盖。

## 测试（新增 3 个）
- `tool_param_summary_strips_ansi_escapes`：`"\x1b[31mred\x1b[0m"` → plain / styled 行均不含 ESC，`red` 保留。
- `tool_param_summary_newlines_stay_single_line`：`"a\nb"` → 摘要仍为单行（`a b`）。
- `tool_param_summary_cjk_truncation_does_not_panic`：80 字 CJK → 截断为 40 字 + `…`（共 41 字），不 panic。

## 实测数字
`cargo test`（`modules/模块16_TUI终端面`，bin crate `eureka-tui`）：
- `test result: ok. 399 passed; 0 failed; 1 ignored; 0 measured; 0 filtered out; finished in 3.06s`
- 新增 3 个测试全部 ok；既有 `control_chars_are_stripped_before_grid_red_first` 等仍绿。

## 残余
- `truncate_chars` 仍按字符数计而非常规 display width（CJK 每字宽 2），摘要行可能较宽；本任务只要求「按 chars 截断防切坏 UTF-8」，未改宽度口径。非注入风险。
- 其他自由文本字段（assistant / tool output 等）本就走 `sanitize_text`（`cjk::sanitize_line`），不在本次范围。
