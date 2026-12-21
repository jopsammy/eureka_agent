# R17-TREE-FIX 复跑配方（offset-77）

> 目的：让 case artifact 可复跑；补 GN-004 OBS-8（`R17_V2=1` 等 env 未进 case JSON）。
> 唯一入口 = `test_reports/_harness/test_entry_adapter.py`；本配方不构成闭合证据本身。

## 1. bringup（启动脚本未改）

```powershell
$env:R17_OFFSET='77'; $env:R17_INSTANCE_TAG='dev-77'
$env:R17_VITE_PORT='5250'; $env:R17_CDP_PORT='9410'; $env:R17_API_PORT='23410'
$env:R17_BRIDGE_PORT='8788'; $env:R17_KERNEL_PORT='23349'
$env:R17_USER_DATA_DIR='D:\eureka_agent\test_reports\r17\arms\clean\userData-77'
$env:R17_KERNEL_DATA='D:\eureka_agent\test_reports\r17\arms\clean\kernel-data-77'
python test_reports\r17\_harness\run_r17.py --arm clean --provision
python test_reports\r17\_harness\run_r17.py --arm clean --start
python test_reports\r17\_harness\run_r17.py --arm clean --readiness
```

## 2. case（C2 ON；C2 OFF 用 `--preboot-c2 off`）

```powershell
$env:R17_OFFSET='77'; $env:R17_INSTANCE_TAG='dev-77'
$env:R17_VITE_PORT='5250'; $env:R17_CDP_PORT='9410'; $env:R17_API_PORT='23410'; $env:R17_API_PLUS1='23411'
$env:R17_BRIDGE_PORT='8788'; $env:R17_KERNEL_PORT='23349'
$env:R9_CDP_PORT='9410'; $env:R9_VITE_PORT='5250'; $env:R155F_ARM='clean'
$env:R155F_AGENTS_DB='D:\eureka_agent\test_reports\instances\dev-77\userData\Data\agents.db'
$env:F34_KERNEL_BACKEND='prokaryon'; $env:F34_KERNEL_BASE='http://127.0.0.1:23349'
$env:F34_KERNEL_DB='D:\eureka_agent\test_reports\r17\arms\clean\kernel-data-77\truth_eureka.db'
$env:R17_V2='1'; $env:R17_TREE_PROMPT='longwindow'
$env:R17_SCENE_SWITCH='current'; $env:R17_PANEL_REFRESH='kernel'; $env:R17_TD_WALL_S='100'

python test_reports\_harness\test_entry_adapter.py `
  --script test_reports\r17\_harness\timing_decomp_r17.py `
  --script-arg --case-id --script-arg tf-d03-c2on-fast `
  --script-arg --out-dir --script-arg test_reports/r17_tree_fix/measure/cases/tf-d03-c2on-fast `
  --script-arg --mode --script-arg root-stop `
  --script-arg --preboot-c2 --script-arg none `
  --script-arg --order-index --script-arg 1 `
  --script-arg --leaf-ping-n --script-arg 2 `
  --case-timeout-s 112 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 `
  --evidence-dir test_reports/r17_tree_fix/measure/cases/f40_tf-d03-c2on-fast `
  --json-out test_reports/r17_tree_fix/measure/cases/f40_tf-d03-c2on-fast/summary.json
```

## 3. 必记 env（case artifact 未含，复跑前核对）

- `R17_V2=1`（启用 `w16_v2_prompt.py::tree_prompt_longwindow_v2`；`stop_pilot` 5 个 prompt 为 stub，缺此会 RuntimeError）。
- `R17_TREE_PROMPT=longwindow`（**不是** `longwindow_v2`；后者直达 stub）。
- `R155F_AGENTS_DB` / `F34_KERNEL_DB` 必须指向 per-offset（`userData-77` / `kernel-data-77`），否则 `root_k`/`db_nodes` 伪 null。
- `R17_BRIDGE_PORT=8788` / `R17_KERNEL_PORT=23349`（否则 preflight 查 8781/23342 → BLOCKED）。

## 4. 清场

```powershell
# 同一组 env
python test_reports\r17\_harness\run_r17.py --arm clean --stop
```

## 5. 已知限制

- `node=10` 为 one-shot（1 poll），探针 close/open refresh 会造成 `node=1↔10` 振荡；**未建立稳态**。
- `build_tree_r17.py:48` 的 `CHERRY_DB` 仍硬编码基库 → case 内 `db_nodes=0`；用 `R17_PANEL_REFRESH=kernel` 绕开，独立对账用正确 DB。
- 稳定性补样受 `avail≥6144MB` 硬门约束；不足即 `BLOCKED(resource)`。
