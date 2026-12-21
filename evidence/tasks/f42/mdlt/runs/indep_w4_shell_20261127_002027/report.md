# f42 W4 shell — 独立复核报告（只读叶）

- run 目录：`test_reports/f42/mdlt/runs/indep_w4_shell_20261127_002027/`
- 待核产物：`recipes/shell_w4_a.yaml` + `shell_w4_b.yaml`（29 case）、`WAVES/W4_shell_cases.json`、原证据 `runs/w4_shell_leaf_20261127_001600/`、`WAVES/W4_shell_gaps.json`
- 复跑命令（同一 harness）：
  ```
  $env:PYTHONPATH="D:\eureka_agent\test_reports\f42\mdlt"; $env:PYTHONIOENCODING="utf-8"
  python test_reports\f42\mdlt\harness\runner.py \
    --cases test_reports\f42\mdlt\recipes\shell_w4_a.yaml \
    --cases test_reports\f42\mdlt\recipes\shell_w4_b.yaml \
    --out test_reports\f42\mdlt\runs\indep_w4_shell_20261127_002027 --deadline-s 90
  ```
- 真实桥 8770：`healthz` 200；仅用于 `startup_connected_real` 已连接检查，**未发起 provider 回合**。
- 资源/时限：单案 deadline 90s；整轮 150.93s（<300s）；无共享桥/核重启、无按名清场、无 git、无密钥打印。

## 1. 复跑四值统计

| PASS | FAIL | BLOCKED | UNDECIDABLE | cases |
|---|---|---|---|---|
| 29 | 0 | 0 | 0 | 29 |

（证据：`summary.json`、`stdout.log`）

## 2. 29 case 声明 ↔ 原证据 ↔ 独立复跑 比对

逐 case 比对 `W4_shell_cases.json`(declared) / 原 `harness_result.json`(original) / 本次 `harness_result.json`(rerun) 的 `verdict / passed / total`：

- **一致 29 / 29，无不一致项**（见 `compare.json` 全表）。
- 抽查关键数值亦逐字相同：`startup_spinner_motion` sampled_change `change_count=4, unique_hashes=5 (13 samples)`（原/本次均同）；`error_event_toast` 命中坐标 `ERRTOAST42@(1,95)`、`提示@(0,99)`、`会话错误@(2,3)`、`⚠@(29,79)`（原/本次均同）。

结论：**声明结果与实测、与原证据三者完全一致**。

## 3. 三类关键语义抽查（不只看 PASS）

### 3.1 SH-002 spinner 运动 + 真实桥已连接 — 真覆盖（阈值偏松）
- spinner：`sampled_change(load,min_changes=1)` 实测 `change_count=4 / unique=5 / 13 samples`；源码 `layout.rs:126`(SPINNER)、`:272`(用 `started_at`)、`:513`(100ms/phase) 证明相位真在推进 → **真实运动，非恒真**。
- 真实桥：`startup_connected_real` 断言 `● 连接` + `已连接桥服务`（仅 `view.connected=true` 时渲染，`layout.rs:264-277,474-479`），bridge 指向真 `127.0.0.1:8770`，无 prompt → 真连接检查。
- 弱点：`min_changes=1` 松（一次偶发重绘即可过）；`within_ms connected_resp_ms<=10000` 近乎恒真（wait 起于 startup_ms=900 后，实测 3ms）。建议 `min_changes>=3` 或 `unique_hashes>=3`、连接用时阈值收紧并把计时起点移到 spawn。
- 证据：`sh4.startup_spinner_motion/harness_result.json`、`sh4.startup_connected_real/harness_result.json`。

### 3.2 SH-009 回放流式渲染（busy→delta→idle）+ switch keyed — 真覆盖（增量步未直接钉）
- `sh_route_stream.json`：status busy → delta `ROUTE` → delta `HELLO` → idle；`ROUTEHELLO` 仅来自两条 SSE delta，final 断言命中 → **delta 合并路径为真**；busy 断言 `streaming`、final 断言 `idle`+`not streaming` → 状态迁移为真。
- switch keyed：标题由 `eureka-tui · sh_parent` 变 `eureka-tui · sh_child`，侧栏 `▸ 子会话` 与 `父会话` 区分当前项 → 切换重建为真（文本级代理；即时模式 ratatui 无 widget key，属合理代理）。
- 弱点：无中间态断言（未在第一条 delta 后观测到 `ROUTE` 而无 `HELLO`），"增量"由事件顺序推断而非直接观测。建议在两 delta 之间加 observe。
- 证据：`sh4.route_stream_render/harness_result.json`、`sh4.route_switch_keyed/harness_result.json`、`screen`。

### 3.3 SH-056 session.error toast 出现 + 5s 消失 — 真覆盖（5s 边界未钉死）
- `sh_error_event.json` 在 prompt gate 后发 `session.error(message=ERRTOAST42)`；出现断言：右上 `提示`(region_bounds)+body+转写 `会话错误: ERRTOAST42`+footer `⚠` → **端到端错误路径为真**。
- 过期：源码 TTL 精确 5s（`app.rs:68-72`、`layout.rs:229-233`）；用例在 ~0.2–0.5s 见 toast、在 ~5.6s 断言消失、转写错误行仍保留 → 与 5s 一致。
- 弱点：未在 ~2–3s 处校验 toast 仍在，**1s/3s TTL 也会通过**，未钉死"5s"边界。建议加中段 present 检查 + >5s absent。
- 证据：`sh4.error_event_toast/harness_result.json`、`sh4.error_toast_expires/harness_result.json`、`screen`。

## 4. 候选"需中层修源码" file:line 核对（只读，均正确）

| 语义 | 候选 GAP 描述 | 定位（file:line） | 结论 |
|---|---|---|---|
| SH-031 | 全局 which-key `Ctrl+Alt+K` 未实现，仅 leader 前缀 which-key | `layout.rs:924-1134`(handle_key 无 Ctrl+Alt+K；Ctrl+K@992-995=删到行尾)、`:226-228,672-713`(仅 leader_armed 时渲染)、`app.rs:350-396`(leader_action) | **正确**（功能缺失属实，非行号偏移/不存在） |
| SH-036 | Help 标题为"信息"非"Help"；无 leader/键位内容、无滚动、无面板提示 | `layout.rs:595-597`(标题 ` 信息 · Enter/Esc 关闭 `)、`app.rs:747-756`(help_text 仅命令 usage)、`modal.rs:34-108`(无 scroll) | **正确** |
| SH-049 | Ctrl+D 未绑定；退出无会话 epilogue | `layout.rs:960-963`(仅 Ctrl-Q→quit)、`:1128-1132`(Ctrl+d 落 Char 分支 no-op)、`app.rs:102-104`(quit 仅置 running=false)、`layout.rs:744-779`(退出仅还原终端) | **正确** |
| SH-024 | undo/redo/selection/全选/删整行未实现 | `composer.rs:32-415`(公开方法无 undo/redo/selection)、`layout.rs:984-1012`(仅 word/line 编辑) | **正确** |
| SH-056 | MessageAbortedError 未忽略；toast 无去重/排队 | `event_adapter.rs:156-166`(任何 error→push_error+banner+toast，无 aborted 特判)、`:63-70`(仅按 frame id 去重) | **正确** |

> 说明：`W4_shell_gaps.json` 未自带行号；上表为本次只读定位结果，均与描述相符，无"偏移""不存在"。

## 5. 其他问题与加强建议

1. **EV-1（中）中间观测帧未落盘**：`runner.py:331-345` 仅 `write_capture` 最终快照；`screens[load/busy/typed/help/...]` 只在内存。断言 detail 在，但无法从证据直接查看 busy/load 帧（可复跑复现，本次两跑数值一致）。建议把每个 observe 的 `screen.txt` 落 `case_dir/screens/<label>.txt`。
2. **EV-2（低）弱阈值**：`sampled_change min_changes=1`、`within_ms 10000` 见 §3.1。
3. **EV-3（低）缺中间步断言**：见 §3.2 / §3.3。

## 6. G0 元纪律自查 / 拓扑复核

- G0 已显式加载；角色 = 上级显式指定的**复核叶（只读）**，不越级、不宣称上游闭合。
- 拓扑复核：本次为单一只读核对闭包（复跑 → 比对 → 三语义抽查 → 源码核对），无共享写面、无组级契约、无并行拆分净收益 → **不建层、不派子节点**；无新信息推翻前提。
- 只读保证：仅写 `test_reports/f42/mdlt/runs/indep_w4_shell_20261127_002027/`；未动 `modules/**`、`public/**`、`.eureka/**`、`recipes/**`、`WAVES/**`、`current-note.md`；未 git；未重启共享桥/核；未按名清场；未打印密钥。

## 7. 结论

**可信**。29/29 声明=原证据=独立复跑（verdict/passed/total 全等）；三类关键语义为真覆盖（非伪绿）；5 个候选源码 GAP 与实现相符。残差 = 弱阈值与中间帧未持久化（已给加强建议，不影响本次 PASS 结论）。

产物：`report.json`、`compare.json`、`summary.json`、`stdout.log`、`compare.py`、`build_report.py`、逐 case 证据目录。
