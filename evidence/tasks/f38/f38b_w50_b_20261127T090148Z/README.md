# W50-b 证据目录（run-scoped）

> 叶 W50-b（价值加权三档 v 下的策略对比计算）交付。**纯离线**（只读 JSONL 轨迹）；未起实例 / 端口，未碰核 / 桥 / Cherry。

## 三项纪律召回记录（本节点 = 叶 W50-b）
- **G0-zero-mask-meta-discipline-ritual（lelouch）**：叶角色，读 `references/leaf.md`；结论对象 = **自建指标/脚本直算** ⇒ 已按叶纪律**请求独立盲复算**（不自行宣称闭合）。
- **M4-ringofamphoreus（翁法罗斯之环）**：单支线可写面；无跨支线修复 / 共享面冲突；未建权威代表。
- **cross-branch-coordination / TSL（石心十人）**：共享面（v2 器械 / w48 / w49）**只读**；未启实例 / 端口 / 核桥 / Cherry。

## task_id
**由拉起方（group lead W50 中层）从 `task` 工具返回结果捕获并逐字落盘**。叶自身看不到自己的 `task_id`（`actual_agent_id` 由每级拉起方捕获），**不伪造**；本目录不写猜测值。

## 产物
| 文件 | 说明 |
|---|---|
| `w50b_results.json` | 全量结果（顶层含 status/claim_cap/seeds_fixed/qhat_protocol/value_definitions/budget_check/cov_table/cells/pairwise/pareto_S3/red_green/instrument_selfcheck/elapsed_s/wall_ok） |
| `SUMMARY.md` | 人读摘要 |
| `RED.log` / `GREEN.log` | 红先证两跑制证据（P0 / P1 / P2 / REPRO） |
| `value_loss.py` / `run_w50b.py` | 复算副本（正本在 `modules/模块14_崔判官系统/bench/f38b/v2/w50/`） |

## 复算
```powershell
cd D:\eureka_agent
$env:PYTHONIOENCODING="utf-8"
python modules\模块14_崔判官系统\bench\f38b\v2\w50\run_w50b.py --out <新目录>
```

## 关键结论（一句话）
`model-conditional`：v=const 下 `q_weighted` 复现 W48 `.5302`；其相对 `value_oracle`（干净基线）的 q 增量 ≈ +3.4pp **不显著**（bootstrap LB 0），且全 864 格中 `q_weighted` **从未显著优于** `value_oracle`；v=bytes/graded 下 `value_oracle`/`full_oracle` 已吸收 v 信号。**不宣称闭合**（待独立盲复算 + 上级验收）。
