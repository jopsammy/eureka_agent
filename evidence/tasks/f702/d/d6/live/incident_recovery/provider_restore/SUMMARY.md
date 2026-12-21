# provider_restore · 共享核 provider 恢复 + pid 漂移核实（F702 面-D · 核冷面修复组）

- 时间：2026-11-26（本地）
- 授权：人类 2026-11-26（越面修 + 协调重启共享核）
- run-scoped：`test_reports/f702/d/d6/live/incident_recovery/provider_restore/run-20261126T154318Z/`

## ① 共享核 provider 现状核实（修前）

- 启动 shell `DEEPSEEK_API_KEY_present=False`、`EUREKA_MODEL_RUNNER=` 空 → 此前 `u0_kernel_standalone` 重启未注入 provider。
- `~/.config/opencode/opencode.json`：`api_key_present=True`（long）、`base_url=https://api.deepseek.com/v1`（只读探测，未打印 key）。
- 结论：核未 provider-bound（D7 preflight `model_credential_missing` 与之一致）。

## ② 修复（注入方式，不含 key 明文）

- 经 `start_dev.read_provider_config()` 只读取凭据；经 `start_dev.build_prokaryon_kernel_env(...)` 构造核 env：
  `DEEPSEEK_API_KEY`(**env 注入**)/`EUREKA_MODEL_RUNNER=active`/`F701_MODEL_STREAM=1`/`EUREKA_PROVIDER_CONTRACT`/`EUREKA_MODEL_REF`/`EUREKA_KERNEL_DEFAULT_MODEL`。
- **env 继承注入**（launcher→guardian→kernel）；key 绝不经 CLI/日志/落盘。绝对 `--truth-db`/`--provider-contract` 重启。
- 附：`EUREKA_KERNEL_WRITE_LAG_MS_MAX=1800000`（pid 漂移缓解，见 ③）。
- 证据：`relaunch_out.txt` / `relaunch_out2.txt`（`env_injected DEEPSEEK_API_KEY_present=True EUREKA_MODEL_RUNNER=active`）。

## ③ pid 漂移根因（非 provider）

- guardian events：每次 respawn 前为 `half_dead:event_append_lag_ms_exceeded`（连 3 miss）。
- prokaryon `event/gateway.py:281-285`：`event_append_lag_ms = now - last_append_at_ms`（**空闲也增长**；prokaryon `test_event_append_lag_ms_null_then_grows_when_idle` 明确如此）。
- guardian `write_plane_ok`（`kernel_guardian.py:1382-1395`）仅凭 `lag>30s` 判 half_dead，未区分空闲/卡死 → 空闲共享核反复 respawn。
- `queue_depth` 计数器实测**滞留 1**（不归零），不适合作在途判据（曾试 `queue_depth` 门控 → 因 depth 滞留不成立，已回退，`git diff` 零残留）。
- 处置：官方 env 旋钮 `EUREKA_KERNEL_WRITE_LAG_MS_MAX=1800000`（30min，可回退去掉即恢复 30s）；`accept_health(ok/ready)`+`truth_db_writable` 仍兜底。
- **实测**：注入后 75s 纯空闲 **pid 稳定(38896)、0 次 half_dead/respawn**（修前 ~50s 空闲必 respawn）。

## ④ 验证结果

| 项 | 结果 |
|---|---|
| `:23336/healthz` | **200** |
| provider 绑定 | **成立**：两次独立真实调用均 assistant 文本 `"OK"` + `terminal_reason=completed` + `terminal_error_code=None`（无 `model_credential_missing`） |
| 桥 `:8770` | `kernelChannel=up`、`backend=prokaryon` |
| `COLD_TERMINAL_DUPLICATE` | **0**（自重启偏移起） |
| pid 稳定性 | 注入 knob 后 75s 空闲 pid 稳定、0 respawn |
| 密钥安全 | 仅 env；未打印/落盘/进日志 |

- provider 调用证据：`provider_verify_out.txt` / `provider_verify_out2.txt` / `provider_verify_raw.txt` / `provider_verify_raw2.txt`（含 assistant `"OK"`）。
- guardian 回归：`guardian_test.txt`（16 passed；本次对 guardian 的临时改动已回退，`git diff` 空）。

## ⑤ 证据 / 留痕

- 本目录 `**`；协同通告 `provider_restore/NOTICE.md`；`RECOVERY.md` §八/§九已更新。

## ⑥ 残差 / 闸门包

1. **pid 漂移的正确修法（呈人类裁决 · §4.11 架构级）**：应为「写平面确有在途 append 且挂起 >阈值才判 half_dead」——需 gateway 侧 per-append 计时或可靠 busy 信号；触及 prokaryon metric 契约（test 明确 grows-when-idle）与 guardian 共享 liveness 策略，本组**未静默改**。当前以官方 env 旋钮（30min）缓解；共享核**长时间彻底空闲（>30min）仍会 respawn**（阈值可再调）。
2. `queue_depth` 计数器滞留 1：疑独立缺陷（depth 未归零），本组仅记录，未修。
3. key 持久性：本次注入在 guardian 进程 env；若他人以**不注入 provider** 的方式重启共享核，provider 会再次缺失（建议后续统一走 `start_dev` prokaryon 路径或收敛共享核启动入口）。

- verdict：**待独立复核**（provider 恢复 PASS；pid 漂移根因已核实并缓解，深度策略修复待人类裁决）。
