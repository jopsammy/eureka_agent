# 协同通告 · 共享核 prokaryon@23336 provider 恢复重启（F702 面-D · 核冷面修复组）

- 时间：2026-11-26（本地）
- 事由：共享核 23336 缺 provider 凭据（`DEEPSEEK_API_KEY` / `EUREKA_MODEL_RUNNER` 未注入 → D7 补齐组 preflight 见 `model_credential_missing`）。受控重启以注入 provider 凭据（**只读注入、不打印/落盘/进日志**）。
- 授权：人类 2026-11-26（越面修 + 协调重启共享核）；本重启即修复 D7 补齐组所报 R-1。
- 影响面：**共享核 23336 被 attach 的支线会话面会重置**（进行中的轮次被打断，已持久化会话不丢）。共享桥 8770 / HSG 8779 进程**不杀、不替换**（仅核重启）。
- 并行现状核查（§4.15，查 `OFFSET_REGISTRY.md` / `runtime_ports*.json`）：
  - `offset 13`（F702 face-E F1 live）**IN USE**，但用**独立**专用 kernel 23349 + 桥 8783 + 自有 truth DB → **不受本次 23336 重启影响**。
  - `offset 30`（F702 D7 live channel-B）**IN USE**，attach 共享核 23336 / 桥 8770 → **会被本次重启短暂打断**；此重启正是解除其 `model_credential_missing` 阻断的前置（D7 期望 provider 绑定）。
  - 空闲内存 avail ≈ 13.7GB ≥ 6144MB。
- 动作（仅本组，按自身 guard/kernel PID 精确停启，不按名杀）：
  1. 从 `~/.config/opencode/opencode.json` 只读取 provider（`<redacted>`），经 `start_dev.build_prokaryon_kernel_env` 构造 env（含 `DEEPSEEK_API_KEY` / `EUREKA_MODEL_RUNNER=active`），**env 继承注入，不经 CLI / 不落盘**。
  2. `u0_kernel_standalone --stop` → 以**绝对** `--truth-db` / `--provider-contract` 重启 prokaryon@23336。
- 验证：`:23336/healthz=200`、provider 绑定（极小真实调用无 `model_credential_missing`）、桥 `kernelChannel=up`、`COLD_TERMINAL_DUPLICATE=0`。
- 关联已知项：guardian `event_append_lag_ms`（=闲置时长）>30s 判 half_dead 会误杀**空闲**共享核 → pid 漂移（详见 RECOVERY.md；属既有策略缺陷，另呈裁决，不静默改）。
