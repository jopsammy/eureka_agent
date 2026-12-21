# R17-CLEAN 冻结配方（offset-77）

> 角色：R17-CLEAN 新中层（独立，非旧 R17 lead、非 TREE-FIX）。
> 唯一入口 = `test_reports/_harness/test_entry_adapter.py`（F40）。本配方不构成闭合证据本身。
> 冻结项（人类派单）：**offset 77 / per-offset userData-77 / kernel-data-77 / bridge 8788 / kernel 23349**；不得回落 8781/23342；每次启动 `--provision`。

## 1. bringup（启动脚本未改；offset 77 五口检查后串行启动）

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

- 启动前硬门：`avail≥6144MB`（§4.16）；不足即不 spawn。
- 共享核/桥只读 attach、不重启；offset-59（5232/9392/23392）不碰。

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
# R17-CLEAN 稳定性（本次 harness 振荡修复，opt-in；默认 legacy 行为不变）：
$env:R17_GATE_STABLE_POLLS='3'; $env:R17_SUPPRESS_REFRESH_AFTER_BIG='1'

python test_reports\_harness\test_entry_adapter.py `
  --script test_reports\r17\_harness\timing_decomp_r17.py `
  --script-arg --case-id --script-arg tf-clean-c2on-01 `
  --script-arg --out-dir --script-arg test_reports/r17_clean/measure/cases/tf-clean-c2on-01 `
  --script-arg --mode --script-arg root-stop `
  --script-arg --preboot-c2 --script-arg none `
  --script-arg --order-index --script-arg 1 `
  --script-arg --leaf-ping-n --script-arg 2 `
  --case-timeout-s 112 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 `
  --evidence-dir test_reports/r17_clean/measure/cases/f40_tf-clean-c2on-01 `
  --json-out test_reports/r17_clean/measure/cases/f40_tf-clean-c2on-01/summary.json
```

## 3. 必记 env（case artifact 未含时复跑前核对）

- `R17_V2=1`（启用 `w16_v2_prompt.py::tree_prompt_longwindow_v2`）。
- `R17_TREE_PROMPT=longwindow`（**不是** `longwindow_v2`）。
- `R155F_AGENTS_DB` / `F34_KERNEL_DB` 必须指向 per-offset（`userData-77` / `kernel-data-77`），否则 `root_k`/`db_nodes` 伪 null。
- `R17_BRIDGE_PORT=8788` / `R17_KERNEL_PORT=23349`（否则 preflight 查 8781/23342 → BLOCKED）。
- `R17_GATE_STABLE_POLLS=3` / `R17_SUPPRESS_REFRESH_AFTER_BIG=1`：**R17-CLEAN 新增**——门只在连续 3 个 wanted poll 稳定成立时触发；大树立后停止 close→open 自扰刷新，消除 `node=1↔10` 振荡。legacy 默认（未设 env）行为不变。

## 4. 清场（按自起 PID 树，精确；禁按名/端口）

```powershell
# 同一组 env
python test_reports\r17\_harness\run_r17.py --arm clean --stop
# 清后复核：5250/9410/23410/8788/23349 全 FREE；record_only_unchanged 共享面 true；residue=[]
```

## 5. 已知限制（承 TREE-FIX / RERUN3）

- `build_tree_r17.py:48` 的 `CHERRY_DB` 仍硬编码基库 → case 内 `db_nodes=0`；用 `R17_PANEL_REFRESH=kernel` 触发面板刷新，`db_nodes` 作为残差。独立对账须用 per-offset 正确 DB。
- `node=10` 若仍 one-shot：本轮已加 `R17_GATE_STABLE_POLLS=3` 强稳定窗；`node=1↔10` 不再累计为有效。
- 资源门：1.5s 确认窗（RERUN3 修复）；真实不足才 `BLOCKED`；不得降低 6144。
