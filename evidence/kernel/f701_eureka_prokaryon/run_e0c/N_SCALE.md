# N=50 / N=100（real，deepseek-flash）：**BLOCKED / 未跑**（不静默降 N）

## 结论
| N | 状态 | 依据 |
|---|---|---|
| **20** | **已测**（E0c 判定用） | real baseline 0.6/0.4 cps；A0 fixed 22.4/22.4、adaptive 22.0 |
| **50** | **BLOCKED（baseline 不可承载）** | E0b fake 实测：baseline N=50 → **0 完成**（queue=50，turn 超过 5s 窗 + 8s drain）；real 只会更慢（每 turn 需真实模型往返） |
| **100** | **未跑 → OVERRUN_REQUEST** | 同上（baseline fake N=100 = 0 完成、queue=100）；A0 fake N=100 = 44.8 cps；**real N=100 需人类授权** |

## OVERRUN_REQUEST（N=100 real；未执行，待批）
```json
{
  "request": "E0c-real-N100",
  "target": "N=100, closed-loop, steady 5000ms, warmup 1000ms, drain 8000ms",
  "expected_case_wall_s": "240–420（baseline 侧多为排队；A0 侧受 provider 延迟）",
  "adapter_limit_s": 120,
  "overrun_needed": ">300s → 需 --human-approved；120–300s → 需 --approved-overrun",
  "cost_estimate": "A0 ~100 会话/5s × provider 延迟 1.5–3s ⇒ 每案 150–250 次调用；两臂 × 2 reps ⇒ 约 600–1000 次",
  "reason": "v47 要求 real 只用 deepseek-flash；N=100 在该延迟下无法在 ≤120s/案 完成，且 baseline 在 N≥50 已无可测完成",
  "cleanup": "每案按 arm_env 记录 PID 精确终止；端口释放；_superseded 隔离失败运行",
  "status": "PENDING_HUMAN_APPROVAL"
}
```
> 纪律：**不降 N、不改窗口、不改判据**；未获批准不跑。
