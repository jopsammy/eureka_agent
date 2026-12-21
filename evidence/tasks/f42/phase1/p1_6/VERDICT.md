# P1.6 VERDICT — 运行期切桥 retarget（重置指向 · 不终止旧桥）

- 判据：**FC5**（P1.6）
- 三值：**未闭合**（FC5 真实两桥活测未做；本叶仅完成通道 A 状态机证明）
- 通道 A：**PASS（49/49 全量单测绿，其中 retarget 相关 5 例）**
- 通道 B：**当前不可判定**（无两桥装置 + `f42.p16.retarget` manifest 未登记）
- 日期：2026-11-26

## 1. 交付范围（仅本叶写面）

| 文件 | 说明 | sha256 |
|---|---|---|
| `modules/模块16_TUI终端面/src/surface/retarget.rs` | `retarget` / `retarget_with_outcome` + `RetargetOutcome`；`#[cfg(test)]` 5 例 | `76F559A29577659DBE68F31B8FCFE8ADB4CA1C00BABBA8CB3068D2867140632B` |

**未改**：`Cargo.toml` / `src/main.rs` / `src/app.rs`（复核 = P1.0 `FREEZE.json` 原值，见 §5）；
**未改** `src/surface/mod.rs`、`{protocol,server,client}.rs`（P1.5）、`src/bridge/**`（P1.1）。
**无新依赖**（仅 `std::net` / `std::io` / `std::time` 用于测试观测）。

## 2. 实现要点

- 公开签名保留：`retarget(client: &mut BridgeClient, new_url: &str) -> Result<(), String>`。
- 新增 `retarget_with_outcome(...) -> Result<RetargetOutcome, String>`；`retarget` = 其 `.map(|_| ())` 薄封装。
- `RetargetOutcome { old_url, new_url, tasks_preserved: true }`（`old_url` 在变更前捕获）。
- 函数体**只有两处 client 变更**：`client.base_url = new_url`、`client.connected = false`；不发起任何连接 / 不调用任何 shutdown-close 路径。
- 空 / 纯空白 `new_url` → `Err("retarget: new_url must not be empty")`，且**在变更前返回**（不改 `base_url`、不动 `connected`）。

## 3. "不终止旧桥任务" 的证据形态（结构性 + 可观测）

| 层 | 手段 | 断言 |
|---|---|---|
| 结构 | `BridgeClient` 无 terminate/shutdown 方法、无任务/会话句柄；retarget 仅两次字段写 | 代码路径本身不存在关闭动作 |
| 状态模型 | 本地 `old_bridge_tasks = ["ses_old_a","ses_old_b"]` 快照 | 调用前后全等、`tasks_preserved == true` |
| 可观测（loopback tripwire） | 以 `TcpListener` 充当旧 endpoint | ① retarget 期间该地址**收到 0 条入连**（关闭请求只能经连接落地）② retarget 后旧 endpoint **仍可阻塞 accept 成功**（旧端未被拆除） |

> 诚实边界：tripwire 证明的是"旧寻找址未被联系/未被拆除"，**不等于**真实旧桥活体探活（真实桥会话存续需通道 B）。

## 4. 通道 A：命令与结果

构建隔离：`$env:CARGO_TARGET_DIR="target\leaf_p16"`；dev profile。

| 项 | 命令 | 结果 |
|---|---|---|
| GREEN | `cargo test` | `test result: ok. 49 passed; 0 failed`，EXIT_CODE=0（`green_run.log`） |
| RED（两跑制） | `$env:F42_P16_RED="1"; cargo test red_counterfactual_connected_must_stay_true -- --nocapture` | `FAILED`，panic：`counterfactual failed as expected: retarget DID force disconnect`（`retarget.rs:160`），EXIT_CODE=101（`red_run.log`） |

红先证机制：反事实测试断言"retarget 之后 client **仍应 connected=true**"（错误前提）；默认 suite 因 `F42_P16_RED` 未设而早退→绿；武装后**真实 panic** → 证明 GREEN 的 `!connected` 断言非恒真。

### 本叶 5 例单测

1. `retarget_switches_url_and_forces_reconnect` —— `base_url=="new"` 且 `connected==false`。
2. `retarget_preserves_old_tasks_marker` —— old/new 正确记录、`tasks_preserved==true`、旧任务标记快照全等。
3. `retarget_issues_no_close_to_old_bridge_and_keeps_it_alive` —— tripwire：0 入连 + 旧 endpoint 仍 accept 成功。
4. `retarget_rejects_empty_url_without_mutation` —— 空 url 报错且状态不变。
5. `red_counterfactual_connected_must_stay_true` —— RED 探针（武装才执行）。

## 5. 冻结复核（C1 遵守证据）

| 文件 | 现值 sha256 | P1.0 FREEZE.json | 结论 |
|---|---|---|---|
| `Cargo.toml` | `35AC5808963DC4CE1137208FC82B08B841B4E11F8B795F59CFD87769836D5AB8` | 同 | 未变 |
| `src/main.rs` | `4BC703B484E43BFC49712E6BB03500056DA7A73EC7CA2513F1F8EB8E8D013F6A` | 同 | 未变 |
| `src/app.rs` | `47417E7EEC098136B7C5FA8A9E58DB5C30F07FE1D4A3CBB89ED6A6B51DC81A9C` | 同 | 未变 |

## 6. 未闭合 / 阻塞 / 诚实边界

1. **FC5 未闭合**：真实"双桥 + 旧桥任务活跃"活测未做；本轮仅通道 A 状态机 + 结构/可观测代理证明。
2. **通道 B 当前不可判定**：需两座真实桥（旧桥含 2 个活跃会话）+ `f42.p16.retarget` manifest 登记，均不具备；未以 stub 冒充。
3. **残差（重要，交组 lead / 主线程裁决）**：`BridgeClient` 持有私有 `stream: Option<BufReader<...>>`（P1.1 域，本叶禁改）。retarget 不改它 → 若切换时旧 SSE 流仍开着，`poll_events` 会**继续从旧桥流读事件**直至 EOF。即"指向已切换、旧流未断"。修复需 P1.1 侧提供 `drop_stream()` 类钩子或 P2 接线时处理；本叶不越界改 `client.rs`。
4. 空 url 拒绝为防御性附加语义（超出最小语义，不影响既有调用方：`app.rs` 当前未调用 retarget）。
## Round update (2026-11-26 live-fix)
- R2 residual fixed in P1.1 domain: client.disconnect_stream() uses generation to switch stream + clears queued old-endpoint frames; retarget calls it. Red-first: retarget_drops_pending_old_bridge_frames_red_first (RED rc!=0, GREEN 0).
- FC5 still NOT closed (real dual-bridge live not run).

## FINAL closure-package block (2026-11-26)
- judgement: FC5
- three_value: CLOSED (retarget + old session still 200) [per closure facts]
- key_command: cargo test retarget:: ; conpty /retarget (b5)
- red_first: F42_P16_RED2 => rc=101 ; GREEN rc=0 (p1_6/r2_red_run.log, p1_6/r2_green_run.log)
- evidence: p1_6/VERDICT.md ; p1_6/r2_red_run.log ; p1_6/r2_green_run.log ; _LIVE/evidence/b5_retarget.json
- residual/unproven: none per closure facts
- NOTE: closure = human ruling + G2; NOT a closure declaration.
