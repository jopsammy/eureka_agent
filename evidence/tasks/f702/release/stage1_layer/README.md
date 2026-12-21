# Stage1 测试体系新层（release/stage1_layer）

补上反思确诊缺失的「**整机会话状态完整性**」层：clean-env 默认路径硬门 + L4-G 整机黄金路径 e2e + 会话不变量套件 INV（每条 red-first）。

- 计划与口径 → [`PLAN.md`](PLAN.md)
- 真断点 / 就地修 / Stage2 派单 → [`STAGE1_FINDINGS.md`](STAGE1_FINDINGS.md)

## 文件

| 文件 | 作用 |
|---|---|
| `layer_lib.py` | 共享驱动库（offset/clean-env full 隔离起停、prokaryon 方言感知 kernel/桥/DB、CDP 复用、四值/证据、两跑制 red-first、精确清理） |
| `case_gate.py` | Piece1 clean-env 默认路径硬门（桥/核/渲染/DB + 合成 red-first） |
| `case_gate_ablate.py` | Piece1 **真机消融 red-first**（消融 D1 回注 → 桥回落全局账本 RED；默认 per-instance GREEN） |
| `case_e2e.py` | Piece2 整机黄金路径旅程 R1–R7 |
| `case_e2e_restart.py` | Piece2 重启重载 XR1–XR5（INV-4 重启面） |
| `case_inv.py` | Piece3 会话不变量 INV-1..5（红先证） |
| `run_stage1.py` | **人类 / 复跑唯一入口**（编排：起机→逐 case 经 adapter→重启→收口） |
| `_dev/` | 本轮 dev-only 诊断脚本与中间件（非正式证据） |
| `runs/<run_id>/` | 每次 run 的 run-scoped 证据（adapter 唯一入口产物） |

## 最近一次正式结果（run-20261128T162131Z）

| 件 | case | 四值 |
|---|---|---|
| 1 clean-env 硬门 | gate_default_path | **PASS** |
| 1 真机消融 red-first | gate_live_ablation_171 | **PASS** |
| 2 e2e 旅程 | e2e_golden_path | **PASS**（R1–R7） |
| 3 会话不变量 | inv_suite | **PASS**（INV-1..5 red-first 全成立） |
| 2 重启重载 | e2e_restart_reload | **FAIL → 真断点**（BP-1，见 FINDINGS） |

`default_path_green = true`。详见 `runs/run-20261128T162131Z/RUN_SUMMARY.json`。

## 一键复跑

```powershell
cd d:\eureka_agent
$env:PYTHONUTF8='1'
python test_reports\f702\release\stage1_layer\run_stage1.py            # 自动领空闲 full 隔离 offset，全生命周期，跑完自清
python test_reports\f702\release\stage1_layer\run_stage1.py --offset N  # 指定 offset
python test_reports\f702\release\stage1_layer\run_stage1.py --offset N --reuse  # attach 已运行实例，只跑判据
```

约束：§4.13 唯一入口（判据 case 经 `test_entry_adapter.py`）；full 隔离 offset；`start_dev --stop` 精确自清理、不碰共享面/他路；§4.16 资源门（起机后静置 + BLOCKED 单次重试）；真实 provider，key 不落盘。
