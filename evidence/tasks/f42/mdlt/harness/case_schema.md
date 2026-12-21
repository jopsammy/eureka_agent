# f42 TUI MDLT —— case schema（v1.0）

> 用例格式消费方 = `harness/runner.py`；断言库 = `harness/assertions.py`；屏幕模型 = `harness/vt.py`+`screen.py`。
> 每个 case 必须同时包含：**功能可运作断言**（结果状态）+ **显示断言**（哪里出现什么）+ **反馈断言**（spinner/耗时/footer/颜色）。

## 顶层字段

```yaml
id: "SV-018.stream.agg"        # 唯一；建议 "<语义id或簇>.<面>.<变体>"
domain: "stream_sync"          # shell|session_view|stream_sync|prompt|dialog|chrome
semantic_ids: ["SV-018","SV-019","SS-028"]   # 覆盖的 inventory item（可多条，一 case 覆盖同行为簇）
priority: "P0"                 # P0|P1|P2
bridge: "dead"                 # dead(隔离/纯UI) | real(8770，需真实帧) | "<url>"
# 可选：
exe: "<override>"              # 默认 eureka-tui.exe
args: "--bridge {bridge}"      # {bridge} 会被替换
cols: 100
rows: 30
startup_ms: 1000               # spawn 后首读窗口
env: {EUREKA_REVEAL_OPEN: "0"}
preconditions: {notes: "..."}
steps: [ ... ]
assertions: [ ... ]
expected: {status: "PASS"}      # 或 {status: "BLOCKED(Phase2)", blocked_if: {contains: "..."}}
cleanup: {ctrl_c: true}
```

## steps（顺序执行；未显式 spawn 则自动 spawn）

| type | 字段 | 语义 |
|---|---|---|
| `spawn` | cols/rows/args/env/startup_ms | 启动 ConPTY（无窗）；通常省略（自动） |
| `resize` | cols/rows/settle_ms | `set_size(cols,rows)` |
| `wait` | ms 或 `until`+timeout_ms | 有界等待；`until` = `{contains|not_contains|regex|nonblank_rows_min}` |
| `send_text` | text, enter?, char_delay_ms?, label?, response?, timeout_ms? | 键入文本；`enter` 追加回车；`response` 记录 `<label>_resp_ms` |
| `send_key` | key, label?, response?, timeout_ms? | 键名见 `pty_driver.KEYMAP`（Enter/Esc/PageUp/Ctrl-C/Ctrl-J/Ctrl-O…） |
| `send_mouse` | kind:"wheel"\|"click", direction, count, x, y | SGR 鼠标：滚轮 `ESC[<64/65;x;yM`；点击 press+release |
| `observe` | label, sample_ms?, interval_ms?, settle_ms? | 快照（可选整窗采样帧变化）→ 供断言引用 |
| `assert` | assertions[] | 即时求值（调试用；最终判定仍看顶层 assertions） |

## assertions（对快照求值；默认 latest / `final`）

| type | 字段 | 判什么 |
|---|---|---|
| `contains_at` | text, row?, col?, screen? | 文本存在（可精确到行列） |
| `not_contains` | text | 文本不存在 |
| `contains_count` | text, min?, max? | 出现次数区间 |
| `line_regex` | regex, row? | 某行匹配正则 |
| `region_bounds` | r0,c0,r1,c1, mode: empty\|nonempty\|contains\|not_contains, text? | 区域空/非空/含文本 |
| `attr_is` | text?/row,col, attr: fg\|bg\|bold\|reverse\|underline, value | 颜色/反色/加粗（`value` 可为 `not_default`/`default`） |
| `ordered` | texts[] | 文本按 (row,col) 递增出现 |
| `within_ms` | name, ms | 命名的耗时 ≤ ms（如 `<label>_resp_ms`、`spawn_ms`） |
| `frame_changed` | a,b,min_diff | 两快照差异单元格 ≥ min_diff（"流式真的在动"） |
| `frame_unchanged` | a,b,max_diff | 两快照差异 ≤ max_diff（"静置不刷新"） |
| `sampled_change` | label, min_changes | `observe.sample_ms` 采样窗内帧变化次数 ≥ min（spinner/流式动画） |
| `nonblank_rows` | min?, max? | 非空行数区间 |
| `cursor_at` | row,col | 光标位置（composer 光标模型） |

## 四值语义（runner 内建）

- `BLOCKED`：spawn 失败 / pywinpty 缺失 / exe 缺失 / 前置不满足（未进入被测路径）。
- `UNDECIDABLE`：无 PTY 输出 / 用例超时 / 内部异常（器械自检不成立）。
- `PASS`：`expected.status==PASS` 且全部断言 ok。
- `FAIL`：器械自检成立且某断言不满足。
- `BLOCKED(Phase2)` 项：`expected.blocked_if` 命中 → `BLOCKED`（**不得当 PASS**）；未命中 → `FAIL`（与预期相反）。

## 运行

```powershell
# 单案（正式入口经 adapter）：
python test_reports/_harness/test_entry_adapter.py --script <abs runner.py> `
  --script-arg=--cases --script-arg=<case.yaml> --script-arg=--case-id --script-arg=<id> `
  --script-arg=--out --script-arg=<run_dir> --case-id <id> --evidence-dir <run_dir> `
  --mdlt-gate hard --manifest <manifest.md> --case-timeout 120 --whole-timeout 290

# 批跑（本地聚合，非正式证据）：
python harness/runner.py --cases recipes --out runs/<run_id>
```
