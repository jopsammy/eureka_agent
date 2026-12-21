# MB-1 N 扫描 fixture（合成样本）

> ⚠️ **scope = `fixture`**：本目录全部 JSON 均为**合成样本**，仅用于验证
> `analyze_n_scan.py` 的复算与红先证（RED/GREEN 两跑制）。**不是 live 基线，
> 不是产品红/绿，不得被 MB-4/IS/INT/final manifest 当作实测数据消费。**
> 每个 fixture 内部都带 `measurement_scope: "fixture"` 与 `fixture_meta.warning`。

## 一、文件

| 文件 | 内容 |
|---|---|
| `fixture_samples_N{10,20,50,100,160,200}.json` | 六档，每档 7 个样本（`rep` = 0..6），符合 `test_reports/f701a/mb/schema/n_scan.schema.json` |
| `make_fixtures.py` | 生成器（确定性，可重跑复算） |

## 二、合成规则（可复算，唯一真相源 = `make_fixtures.py`）

```
seed(N) = 701000 + N
rng     = random.Random(seed(N))          # 顺序敏感：先 rep0..6，再依次取数
noise   = 1.0 + rng.uniform(-0.02, +0.02) # 每个指标独立取样
env_id  = "483ce87b"                      # 冻结基线 env（fixtures 共用，便于 env 一致性判定可测）
```

成本模型（ml，对应"全树重渲"旧基线，一个样本 = 20 次 state-only tick）：

| 字段 | 规则 |
|---|---|
| `tree_shape` | `N<=100` → `d4f3`；`N>100` → `d3-adaptive`（spec §3.1 同形约束） |
| `dirty_nodes_expected` | `1` |
| `dirty_nodes_actual` | `N`（每次 tick 全树重建 → 与期望 1 不等，是审计发现而非 bug） |
| `vm_rebuild_count` / `commit_count` / `label_solve_count` | `20` |
| `vm_rebuild_ms` | `20 * (0.02*N + 0.15) * noise` |
| `commit_ms` | `20 * (0.01*N + 0.10) * noise` |
| `label_ms` | `20 * 1.4 * noise` |
| `frame_to_paint_ms` | `(6.0 + 0.01*N) * noise` |
| `fps` | `max(18, 60 - 1.2*sqrt(N)) * noise` |
| `dom_nodes` | `6*N + 40` |
| `long_tasks_ms` | `N>=100` 加 1 条（52+0.05N）、`N>=160` 再加 1 条（61+0.06N） |
| `camera_resets` | `0` |
| `clock_skew_ms` | `rng.uniform(0.2, 1.0)` |

## 三、复算命令

```powershell
# 重新生成（幂等：同 seed、同输出）
python test_reports/f701a/mb/n_scan/fixtures/make_fixtures.py

# 从 samples[] 复算统计（不读任何预计算 summary）
python test_reports/f701a/mb/n_scan/analyze_n_scan.py `
  --fixture-dir test_reports/f701a/mb/n_scan/fixtures `
  --out test_reports/f701a/mb/n_scan/n_scan_summary.json `
  --csv test_reports/f701a/mb/n_scan/n_scan_summary.csv
```

## 四、失效条件

- 若 N 档位/字段契约变更（`n_scan.schema.json` 变 MUST/新增必填字段）→ 本 fixture 需按新 schema 重新生成。
- 若真实 live 数据落地 → **fixture 不得与 live 合并统计**；`env_id` 相同也仅表示同一冻结 env 记录，scope 仍是 fixture。
