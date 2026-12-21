# _superseded：E0b 之前/无效的运行（不参与判定）

| 目录 | 原路径 | 为什么作废 |
|---|---|---|
| `fake_n20_r1` / `fake_n100_r1` | `run_e0b/treatment/` | A0 **模型面关闭**（`EUREKA_MODEL_RUNNER=off`）但当时口径与最终 A1 不一致；且完成判定未区分 terminal failed → 数值不可比 |
| `real_n20_r1` / `real_n20_r2` | `run_e0b/treatment/` | **密钥未注入 A0**（`DEEPSEEK_API_KEY` 缺失）→ 每次 turn 立即 terminal failed 却被计为 completed → **无效数据** |
| `fake_r1` / `fake_r2` | `run_e0b/baseline/` | N=100 早期尝试（轮询过密导致 adapter 连接拒绝 / completed=0），仅作证据链 |
| `dbg_n2` | `run_e0b/baseline/` | 装置调试 |

**纪律**：这些目录**不得**作为判定输入；正式输入见 `run_e0b/baseline/**`（除本目录）与 `run_e0b/treatment/**`（除本目录）。
