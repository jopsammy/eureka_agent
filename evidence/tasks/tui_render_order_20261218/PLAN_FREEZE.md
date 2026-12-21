# TUI 渲染错位与历史/工具顺序修复 — 组级冻结（2026-12-18）

- 变更档：`.trae/documents/20261218_模块16_TUI渲染错位与历史顺序修复.md`
- Cherry 写面登记：`.trae/specs/s5-finalization/cherry-write-surface.md` §BL
- 证据目录：`test_reports/tui_render_order_20261218/`
- 组级 lead：本目录协调（子代理承载；task_id 由拉起方捕获）
- 不改 `current-note.md`（主线程 G2）；不重启 live 共享核/桥/Cherry/TUI；不 git commit。

## 组级契约（冻结）

### K1 宽度一致性
- 每个可见 grapheme 宽度：Rust（ratatui-core 0.1.2 + unicode-width 0.2.3 + unicode-segmentation 1.13.3，`UnicodeWidthStr::width(grapheme)`）== xterm v6 自定义 `IUnicodeVersionProvider`。
- 折行/截断永不切开 grapheme；每行显示宽度 ≤ 视口内宽；滚动/search/clamp 与渲染同一宽度上下文（width-aware 逻辑行）。
- xterm：`allowProposedApi: true`、`convertEol: false`、首次写入前注册并激活 provider。
- 共同语料：ASCII / CJK / emoji / VS16 / VS15 / ZWJ / skin-tone / flags(RI) / keycap / combining；两侧实测对照出证据。

### K2 顺序 / 身份
- 消息按内核消息创建序（seq 升序）；消息内 parts 按**首次创建序**（修 `seq=excluded.seq` 覆盖；存量库读面尽量正确并写清边界）。
- TUI 初始历史：有界多页加载全部页（after_seq/limit≤200，参考上限 25 页/5000 条，truncated 可续），不得只显示最旧一页；后续页按时间序归位不 prepend。
- 去重键 = `(message_id, part_id)`；工具 part 带 message_id/part_id 挂所属消息；`part_index` 按 `(message_id, part_id)` 作用域；历史/实时同一 part 不重复不乱序。
- 两端测试（readmodel + TUI），红先证→绿；工具顺序/消息顺序在重启→切换→长会话(>100)→工具交错+中英文/emoji 场景正确。

## 写面隔离 / 拓扑

| 叶 | 写面 | 依赖 |
|---|---|---|
| R（general，并行） | `modules/模块16_TUI终端面/{Cargo.toml,Cargo.lock}`、`src/ui/{cjk.rs,transcript.rs(渲染/折行/宽度/styled_len/search),markdown.rs,layout.rs,scroll.rs}`、`src/app.rs`（仅渲染/滚动/搜索宽度上下文） | 无（先动 app.rs/transcript.rs 渲染区） |
| X（general，并行） | `cherry-studio-v1.9/src/renderer/src/tuiTerminal/{main.ts,xtermUnicodeProvider.ts,__tests__/xtermUnicodeProvider.test.ts}` | 无 |
| K（general，并行） | `modules/模块i_EurekaProkaryon/readmodel/{projector.py,query.py,test_readmodel.py,test_part_order.py(新)}`；仅证据充分时 `modules/模块0_核适配层/u0_http_bridge.py` + 新增测试 | 无 |
| O（general，R 完成后） | `src/bridge/{client.rs,event_adapter.rs}`、`src/app.rs`（历史区）、`src/ui/transcript.rs`（身份区）、相关测试 | R 完成（严格先后） |

证据子目录：`evidence_R/`、`evidence_X/`、`evidence_K/`、`evidence_O/`、`build/`。

## task_id 台账（由组级 lead 逐字回填）

| 叶 | subagent_type | actual_agent_id (task_id) | 状态 |
|---|---|---|---|
| R | general | ses_d7aac5460ffe254W4V8FozXa3l | 已完成 |
| X | general | ses_d7aac2ed3ffecFeBjsLf9kaZPt | 已完成 |
| K | general | ses_d7aac0fa8ffeT3UV4sCXt2nQAk | 已完成 |
| O | general | ses_d7aa1d9e1ffefYGDFyBTpaM0aN | 已完成 |
