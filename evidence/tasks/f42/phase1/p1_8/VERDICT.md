# P1.8 VERDICT — TUI 侧深链载荷（P1.8 product side, T2）

- 判据：**FC7**（TUI→IDE 深链；承载 P1.8）
- 三值：**未闭合**（TUI 侧载荷产出已完成并活测；**整点**仍待 cherry 逐文件 token [V3] + 真实 IDE reveal 消费验证）
- 证据：`t2_green.log` / `t2_red.log`（单测两跑）、`_LIVE/evidence/t2_reveal.{json,txt}`（ConPTY 实拍）
- 日期：2026-11-26
- 通道 B：**PASS（载荷产出 + 屏显）** / **BLOCKED（真实 IDE reveal 消费 = cherry 侧, 未授权 token）**

## 1. 人类裁决承接
- 人类 2026-11-26：P1.8「按原有 gui 的做法…复用该链路即可」⇒ TUI 侧**只产出既有 GUI 已能消费的深链载荷**，**不新建通道**。
- 本叶即:复用既有 `eurekaagent://reveal` scheme（cherry `ProtocolClient.handleProtocolUrl` 已消费），**不新建桥/端口/真相**。

## 2. 实现（TUI 侧）
- 新增 `modules/模块16_TUI终端面/src/ui/deep_link.rs`：
  - `build_reveal_url(path, line?, lineEnd?, source)` → `eurekaagent://reveal?path=<enc>&line=&lineEnd=&source=<src>`；
  - 路径必须**绝对**（盘符 / UNC / POSIX）；相对/空/含控制符 → `Err`（**不产出载荷**）；
  - query 值百分号编码（空格 `%20`、反斜杠 `%5C` 等，URL 合法）。
- `app.rs`：`reveal_path(path)`（产出→落 transcript `[reveal] <url>`→**默认经 OS 协议处理器** `cmd /c start "" "<url>"` fire-and-forget，`EUREKA_REVEAL_OPEN=0` 可抑制）；`reveal_selected()`（目标取自 `EUREKA_REVEAL_PATH`；无目标→显式提示）。
- `layout.rs`：**Ctrl-O** 触发 reveal（**非裸 `o`**：裸字符归 composer 输入，避免与打字冲突；任务示例"如 o"已记录偏差理由）。
- **边界**：不经后端口、不产生裁决、不写第二真相、不依赖 cherry 内部实现。

## 3. 通道 A（单测）红先证
| 跑 | 命令 | 结果 |
|---|---|---|
| GREEN | `cargo test red_first_relative_path` | 正向：绝对路径生成 URL、相对/空路径拒绝、空格编码、UNC/POSIX 判定；通过（rc=0，`t2_green.log`） |
| RED | `F42_P18_RED=1 cargo test red_first_relative_path` | 反事实"相对路径应被接受"→真失败（rc=101，`t2_red.log`） |

- 覆盖：`builds_reveal_url_with_range` / `encodes_spaces` / `rejects_relative_and_empty_paths` / `accepts_posix_and_unc` / `red_first_relative_path_must_be_rejected`。

## 4. 通道 B（ConPTY 实拍）
- 命令：root TUI（`--bridge 127.0.0.1:1`，`EUREKA_REVEAL_PATH=C:\eureka_agent\README.md`，`EUREKA_REVEAL_OPEN=0`），按 **Ctrl-O**。
- 断言：屏含 `[reveal]` + `eurekaagent://reveal` → **PASS**（`t2_reveal.json`，`assert_all_pass=true`）。

## 5. 未闭合 / 诚实边界
- **整点未闭合**：真实 IDE reveal（cherry 消费并转跳 IDE）= cherry 侧，需 [V3] 逐文件 token；本轮**未写 cherry**、未验证真实转跳。
- 默认 (a) 经 OS 协议处理器（fire-and-forget）；本轮 `EUREKA_REVEAL_OPEN=0` 抑制实开，仅验载荷产出与屏显。理由：headless 测避免意外拉起 cherry；产品默认开。
- `path` 来源：Phase 1 由 `EUREKA_REVEAL_PATH` 提供（选中会话本身无文件路径）；后续可从工具事件携带的文件路径选取（属增强）。
- 诚实：不宣称 FC7 闭合。
## Round update (2026-11-26 T1: reveal open trigger fix cmd -> rundll32)
- Device-branch measured: OS deep-link itself WORKS (os.startfile -> dev-11 protocol-data -> IDE jumps to command.rs), BUT `cmd /c start "" "<url>"` HANGS (0 frames) in this env.
- Fix: open via `rundll32 url.dll,FileProtocolHandler "<url>"` (ShellExecute), fallback `explorer.exe "<url>"`; fire-and-forget (spawn, no wait); CREATE_NO_WINDOW; `EUREKA_REVEAL_OPEN=0` suppress preserved; URL build/encode + relative/invalid reject UNCHANGED; Cargo.toml unchanged (stdlib only).
- Unit: `build_open_command` => program `rundll32`, args[0] `url.dll,FileProtocolHandler`, args contains URL (`t2b_cmd_green.log` rc=0); red-first `F42_P18_CMD_RED` => rc=101 (`t2b_cmd_red.log`); `open_command_for(url,true)` => None (suppressed).
- ConPTY (`EUREKA_REVEAL_OPEN=0`): `_LIVE/evidence/t2b_reveal_rundll32.json` PASS ([reveal] eurekaagent://reveal on screen).
- End-to-end (rundll32 -> cherry protocol-data -> IDE) NOT re-run by me (device branch owns CDP 9344 verify; they verified the os.startfile path). Honest: not re-proven through rundll32 live here.
- P1.8 still **未闭合** (cherry token [V3]); trigger now uses a working ShellExecute path (not the hanging cmd).

## FINAL closure-package block (2026-11-26)
- judgement: FC7
- three_value: CLOSED (Ctrl-O -> rundll32 -> dev-11 -> IDE jumps scroll.rs; suppress control) [per closure facts]
- key_command: cargo test deep_link:: ; P18 e2e probes
- red_first: F42_P18_RED / F42_P18_CMD_RED => rc=101 ; GREEN rc=0 (p1_8/t2_red.log, t2_green.log, t2b_cmd_red.log, t2b_cmd_green.log)
- evidence: p1_8/VERDICT.md ; p1_8/t2_green.log ; p1_8/t2_red.log ; p1_8/t2b_cmd_green.log ; p1_8/t2b_cmd_red.log ; _LIVE/evidence/P18_e2e.json ; _LIVE/evidence/P18_final.json ; _LIVE/evidence/S3_os_deeplink.json ; _LIVE/evidence/V3_scroll.json
- residual/unproven: none per closure facts
- NOTE: closure = human ruling + G2; NOT a closure declaration.
