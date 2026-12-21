# P1.0 VERDICT — Rust 工程骨架 + 冻结 Cargo/main + 单文件构建

- 判据：**FC1**（承载 P1.0；FC1 横切 P1.0/P1.1/P1.2）
- 三值（P1.0 自身闭合判据，topology §三）：**已闭合**
- 三值（FC1 整体）：**未闭合**（需 P1.1 固定帧回放 + P1.2 CJK 快照齐）
- 时间：2026-11-26

## 1. 判据与命令

| 项 | 命令 | 结果 |
|---|---|---|
| release 构建 | `cargo build --release` | `Finished release profile [optimized] ... in 34.20s` |
| 版本 | `target/release/eureka-tui.exe --version` | `eureka-tui 0.1.0` |
| 单文件分发 | `Get-Item target/release/eureka-tui.exe` | 120320 bytes = 0.115 MB；静态 Rust 二进制、零外部运行时依赖 |
| 冻结令牌 | `Get-FileHash Cargo.toml/main.rs/app.rs` | 见 FREEZE.json |

## 2. 红先证（两跑制）

- 脚本：`verify_p1_0.py`（对 exe 存在性 / `--version` 字符串 / 单文件体积三断言）
- **RED**（反事实：期望版本 `eureka-tui 9.9.9`）→ `AssertionError: version mismatch: got 'eureka-tui 0.1.0' expected 'eureka-tui 9.9.9'`，exit=1（见 `red_run.log`）
- **GREEN**（正向：期望 `eureka-tui 0.1.0`）→ `PASS: P1.0 FC1 assertions satisfied`，exit=0（见 `green_run.log`）
- 结论：判据非恒真（能红），两跑成立。

## 3. 冻结清单（C1）

- `Cargo.toml` sha256 = `35AC5808963DC4CE1137208FC82B08B841B4E11F8B795F59CFD87769836D5AB8`
- `src/main.rs` sha256 = `4BC703B484E43BFC49712E6BB03500056DA7A73EC7CA2513F1F8EB8E8D013F6A`
- `src/app.rs` sha256 = `47417E7EEC098136B7C5FA8A9E58DB5C30F07FE1D4A3CBB89ED6A6B51DC81A9C`
- exe sha256 = `B22A4034F7F6B8DCCBF11A3A09001533408B3689E8E7B1B400DFA7DF15096CDA`
- 依赖：crossterm 0.29.0 / ratatui 0.30.2 / serde 1.0.229(derive) / serde_json 1.0.154 / unicode-width 0.2.3 / ureq 2.12.1（阻塞 HTTP，无 tokio）
- 详见 `FREEZE.json`

## 4. 扩展点（C2）

- 预建全部 `mod` 声明 + 15 个源文件（bridge/ui/surface/decision/glue）。
- `app.rs` 固定调用点（bridge client/drain、ui layout run_terminal/scroll tick、surface server maybe_start、decision mode detect）；后续叶只填自己目录，不改 app.rs/main.rs/Cargo.toml。

## 5. 通道 B

- **当前不可判定**：`ui::layout::run_terminal` 为 no-op stub（P1.2 才实现渲染循环），主界面快照尚不可得；且 8770 桥未运行 + `f42.p11` manifest 未登记。P1.0 通道 B 本来只是"启动→主界面快照"，留待 P1.2 实现后随 FC1 整体验收。

## 6. 证据文件

- `FREEZE.json`、`verify_p1_0.py`、`red_run.log`、`green_run.log`、本文件。
- 构建产物：`modules/模块16_TUI终端面/target/release/eureka-tui.exe`（不在证据目录，按体积不入库）。

## FINAL closure-package block (2026-11-26)
- judgement: FC1
- three_value: CLOSED (point-level: build + single-file + --version + freeze)
- key_command: cargo build --release ; target/release/eureka-tui.exe --version ; cargo test
- red_first: RED wrong-version => fail; GREEN 0.1.0 => pass (p1_0/red_run.log, p1_0/green_run.log)
- evidence: p1_0/FREEZE.json ; p1_0/VERDICT.md ; p1_0/verify_p1_0.py ; p1_0/red_run.log ; p1_0/green_run.log
- residual/unproven: none for the P1.0 point itself
- NOTE: closure = human ruling + G2; this file is NOT a closure declaration. (Supersedes earlier status lines above.)
