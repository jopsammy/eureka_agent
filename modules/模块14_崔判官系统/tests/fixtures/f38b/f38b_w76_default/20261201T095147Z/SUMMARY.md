# W76 evidence SUMMARY — F1-v2 default-on (real stack, product-path)

- **Run**: 2026-12-01T09:51:47Z → 2026-12-01T09:52:18Z (UTC) · `elapsed_s=30.5`
- **Verdict**: `PASS(product-path, model-conditional)` — NOT product closure.
- **Preflight**: `avail_mb=4429` · `bridge 8770 healthz=18.98ms` · `kernel 23336 healthz=11.16ms` · model `Cherry-deepseek/deepseek-v4-flash`. Full electron `start_dev` boot = `BLOCKED(resource_avail_low <6144)`.

## Key results
| 环 | 证据 |
|---|---|
| 产品栈拉起 producer（`start_dev._spawn_cui_producer`） | `data_product_spawn/f1_arm_state.json`: arm=F1-v2, active=true, v2=true, version=f1-policy-v2/2.0.0 |
| live 真实回合 | sid=`ses_dfwelyg4zl6tsn6of5laif3p`, prompt=200, boundaries=1, decisions=3 (arm_id=F1-v2), **step_points=1**, turn=`turn:…:1` |
| 固定点不减 | `s0_turn ⊆ f1_turn`, fixed_points_preserved=true; f1 step=1 / s0 step=0 |
| 关掉回 S0 | `data_disabled/f1_arm_state.json`: arm=S0, disabled=true, active=false |
| 红先证 | redfirst 7/7 all_ok=true |
| 存储字段 | `data_f1v2/checkpoints.jsonl`: step row arm_id=F1-v2/decision_rule=f1_probability/seed=20261201/propensity="0.0638"/verified=null/counted=null；turn row decision_rule=window_close |

## Files
`preflight.json` · `summary.json` · `redfirst.json` · `report_f1v2.json` · `raw_f1v2.jsonl` · `data_product_spawn/` · `data_f1v2/` (checkpoints.jsonl, f1_arm_state.json) · `data_disabled/` · `data_s0/`.

## Shared-face note (observed, pre-existing)
- Kernel healthy during the run (preflight healthz 11.16ms; live round real). Afterwards lease `pid=48304` went `degraded` (`lease_pid_dead`), then guardian/self-heal brought up a new kernel at 17:58:16 (`pid=11224, generation=1, state=ready, healthz=200`). `kernel.log` shows recurring `listening … state=ready` since 17:01 (pre-existing flapping; W75 also saw `shard-3` blips). **This branch did not start/stop/restart the shared kernel/bridge** (only healthz GET + a session round via the bridge + own-producer PID stop).

## Boundary (three-value)
- 已确认：product spawn arm / live arm=F1-v2 + 打点 / 固定点不减 / disable→S0 / red-first。
- BLOCKED：全 electron dev 实例（资源门）。
- UNDECIDABLE：UI/Cherry 链路、人类回合起点级固定点、真实密度。
- 不宣称：产品可用 / 九成 / causal / 已闭合。
