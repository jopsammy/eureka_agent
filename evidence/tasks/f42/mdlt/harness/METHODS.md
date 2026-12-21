# f42 TUI MDLT · harness 手法与坑（METHODS）

> 角色：W0 验证基建。适用于 `harness/` 下 pty_driver / vt / screen / assertions / runner。
> 纪律：无窗（ConPTY）；只按自身 pid 收尸；不按名清场；不启停共享核/桥；不打印密钥。

## 1. 能力一览

| 能力 | 实现 | 说明 |
|---|---|---|
| 无窗真实控制台 | `pty_driver.PtyDriver`（pywinpty ≥3.1 ConPTY） | crossterm 直开 `CONIN$/CONOUT$`，管道 stdin 不可用；ConPTY 无可见窗 |
| 设置尺寸 | `resize(cols, rows)` | 注意 `winpty.set_size(cols, rows)` 参数序 |
| 注入文本 | `send_text` | 逐字符写，可配 `char_delay_ms` |
| 注入按键 | `send_key` | Enter/Esc/Tab/方向/PageUp/Home/End/Backspace/Delete/Ctrl-A..Z/Ctrl-J/Ctrl-O/Ctrl-Q… |
| 注入鼠标滚轮 | `send_mouse_wheel` | SGR：`ESC[<64;x;yM`=上、`ESC[<65;x;yM`=下（1-based 坐标） |
| 注入点击 | `send_mouse_click` | SGR press(`M`)+release(`m`)，button 0=左键 |
| 括号粘贴 | `send_bracketed_paste` | `ESC[200~ … ESC[201~` |
| 屏幕模型 | `vt.VT` + `screen.Screen` | 真正字符网格：行列、光标、SGR（fg/bg/bold/reverse/underline）、宽字符占 2 格 |
| 读屏 | `snapshot()` / `write_capture(base)` | 生成 `base`(网格文本+光标)、`base.txt`(去 ANSI)、`base.raw`(原始流) |
| 帧差分 | `sample_frames(ms, interval)` | 返回 samples / change_count / unique_hashes / max_diff_cells |
| 有界等待 | `wait_until(pred, timeout)` | 内置 deadline，无无界循环 |
| 精确清理 | `close()` | 先 Ctrl-C，再仅按本 PTY pid `TerminateProcess`；不树杀 |

## 2. 如何判「流式真的在动」

1. 先等出现流式反馈锚点：`wait until regex "streaming|生成中"`（真实桥回合中状态行出现 `streaming… Ns`，footer 出现 `生成中… Esc 中断`）。
2. 再 `observe {sample_ms: 1500, interval_ms: 120}`，断言 `sampled_change {label, min_changes: 1}`（帧 hash 变化次数 ≥1）。
3. 辅助：`frame_changed` 比对两个 observe 快照（`min_diff` 单元格数）。
4. **防自证陷阱**：不要把「期望的模型输出 token」写进 prompt（用户消息回显会被误判为助手输出）。流式用例只断言反馈与帧运动；内容断言用「prompt 中不出现的 token」。

## 3. 如何判「不动不刷新」

- 在**静置窗口**内 `sample_frames`，断言 `change_count == 0`（或 `sampled_change min_changes:0` 的反面）即「无刷新」。
- 实测发现：加载态 `⠋ 连接桥服务 · 加载中…` 的 braille 字形**存在但不推进**（1.6s/13 帧 hash 唯一值=1）→ 这是真缺陷（等待态看起来静止），不是器械问题（同窗口其它 case 帧会变）。
- 注意：`sample_frames` 是全网格；若同窗口有别的动画（流式/时钟）会掩盖「局部不刷新」。要判局部，用 `region_bounds` 比对两次 observe 的区域文本/属性。

## 4. 如何注入滚轮（已实测有效）

- 序列：`ESC[<64;x;yM`（滚轮上）× N；`x,y` 1-based，默认屏幕中心。
- 实测：初始状态行 `FOLLOW(100%)` → 注入 3 格滚轮上 → `MANUAL` → `End` → `FOLLOW`。说明当前 TUI **已捕获鼠标滚轮**（区别于旧 GAP 的「未 EnableMouseCapture」）。
- 若 TUI 未开鼠标捕获，注入不会崩溃但无效果 → 断言 `MANUAL` 失败即为产品红（本 case 现为 PASS）。

## 5. 如何避免 durable 回放误判

- 桥 `/api/event` 会做 durable store-tail 回放；空闲时也可能有历史帧进入 TUI（转写非空、侧栏会话数 ≠0）。
- **纯 UI 用例用 dead bridge** `--bridge http://127.0.0.1:1`：连接失败但界面完整，隔离回放（本仓库多数 shell/prompt/chrome/dialog 用例如此）。
- **真实帧用例用 real bridge `8770`**：只断言反馈/运动，不假设 `lines=0` / 会话数固定；用 `line_regex "会话 \\(\\d+\\)"` 而非固定数字。

## 6. 多实例 / 多会话隔离

- 每个 case 一个独立 ConPTY pid + 独立证据子目录（run-scoped）；不共享终端。
- 纯 UI 用 dead bridge；真实用例复用共享桥/核（只读、不重启）。
- 不连 baseline 端口（4096/9333）；本基建默认连 dev-11 的 8770/23336。

## 7. 坑（实现层必读）

1. **pywinpty 返回 str 不是 bytes**；`raw.raw` 是其 UTF-8 再编码（非管道原始字节）。
2. **CJK 宽字逐字定位**：ConPTY 输出 `命 ESC[..H 令`；必须用 VT 网格还原（strip-ANSI 拍平会丢布局）。
3. **空读 ≠ 进程死**：判死用 `isalive()`/`get_exitstatus()` 并持续泵读。
4. **Ctrl-C 是按键**（`0x03`），不是 SIGINT；空输入时 TUI 走「再按 Ctrl-C 退出」二次确认；有输入时清空。安全退出用 `Ctrl-Q`（实测 exit 0）。
5. **adapter `--parallel>1` 有 PyYAML 惰性初始化竞态**：并发首次加载时 `_YAML_MODULE` 仍为 None → `manifest_invalid:yaml_unavailable` 假阻断。**本基线用 `--parallel 1`**。属适配器缺陷（见 DEFECT_TRIAGE「适配器扩展需求」）。
6. **adapter 会覆盖脚本的 `result.json`**：runner 因此写 `harness_result.json`（adapter 模式），本地批跑才写 `result.json`。
7. **runner 退出码即四值**：PASS=0 / FAIL=2 / BLOCKED=3 / UNDECIDABLE=4，供 adapter 的 resolve_verdict 对账（否则 rc=0+FAIL 会被判 UNDECIDABLE 冲突）。
8. **`--whole-timeout-s >120 且 ≤300` 需 `--approved-overrun --approval-ref`**，否则 adapter rc=2 拒跑。

## 8. 复算命令

```powershell
# 本地批跑（非正式证据，用于 triage）
$env:PYTHONPATH="D:\eureka_agent\test_reports\f42\mdlt"; $env:PYTHONIOENCODING="utf-8"
python test_reports\f42\mdlt\harness\runner.py --cases test_reports\f42\mdlt\recipes `
  --out test_reports\f42\mdlt\runs\local --deadline-s 80

# 单案复现（正式入口 = adapter）
python test_reports\f42\mdlt\run_baseline_via_adapter.py   # 逐域重跑全套

# 单案直接（调试）
python test_reports\f42\mdlt\harness\runner.py --cases test_reports\f42\mdlt\recipes\prompt.yaml `
  --case-id pr.newline_multiline --out test_reports\f42\mdlt\runs\dbg --deadline-s 80
```

## 9. 覆盖与登记

- 覆盖矩阵：`test_reports/f42/mdlt/COVERAGE.md`（自动生成，缺口显式）。
- recipe 登记：`f42_tui_{shell,session_view,stream_sync,prompt,dialog,chrome}`（manifests + recipes.yaml）。
- 基线：`BASELINE_RESULTS.md` / `defects.json`；分诊：`DEFECT_TRIAGE.md`。
