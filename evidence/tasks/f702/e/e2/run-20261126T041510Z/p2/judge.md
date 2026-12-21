# P2 · 判定（E2/G06）

> 判定只消费 `p0/`、`p1/` 证据；不改判据、不改阈值凑绿。

## 判据逐条四值
| 判据 | 目标 | 机制结果 | 机制四值 | LIVE 四值 | 证据 |
|---|---|---|---|---|---|
| 首可见 p50 | ≤424.5ms | legacy 553ms → delta 200ms（首 token→首 durable 文本，代理） | **PASS(代理)** | **BLOCKED(provider_key_absent)** | `p1/p1_verify.json:first_visible_proxy` |
| 短回复 ≈0 额外 delta | 0 | 短回复单条形、delta 事件 0 | **PASS** | BLOCKED（无 key） | `p1/p1_verify.json:delta_short` |
| 写放大 | ≤+10% | 10短+1长：事件 +9.09% / 字节 +6.95% | **PASS** | BLOCKED（无 key） | `p1/p1_verify.json:write_amp_workload` |
| fencing | =0 | 流式回合 fencing_stale=0 | **PASS** | BLOCKED（无 key） | `p1/p1_verify.json:fencing_stale_total` |

> 说明：p50 的 424.5ms 是 **live UI** 判据；机制代理只证「管道能早出可见文本、且早于 end-of-stream」，**不冒充 live PASS**。因此整体对 E2 点级：机制面达标，live 面 BLOCKED；**点级三值 = 未闭合**。

## 红先证两跑（CP-iter-red）
- RED（反事实）：`delta_sink=False/off` 长回复 → `has_lifecycle=false`、`delta_events=0`、首文本 553ms（=end-of-stream）。**复现**。
- GREEN（实现）：`delta_sink=True` 长回复 → started/delta×4/ended 齐、首文本 200ms、生命周期形无单条 part.text。**通过**。
- 结论：判据非恒真（两跑同时成立）。

## P2 纪律自检
- P2 只判不改实现、不改阈值（CP-iter-P2 OK）。
- 阈值：`thresholds=UNMEASURED` + `threshold_source_plan` 在 prereg；本轮依据 spec 硬目标（424.5/+10%/0/0）复核，未事后编辑判据。
- prereg.mtime(04:15:23Z) < P1.start(04:22:18Z)（CP-iter-G1 OK）。
