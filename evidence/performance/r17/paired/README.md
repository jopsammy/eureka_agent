# R17-A · W3 测量脚本（`test_reports/r17/paired/`）

> 只读产品代码；只写 `test_reports/r17/**`。所有正式执行走 F40 唯一入口
> `test_reports/_harness/test_entry_adapter.py`。

| 文件 | 作用 |
|---|---|
| `01_paired_stop_r17.py` | 主臂（root-stop）包装：**pre-boot C2 override** + 复用 W2 `stop_pilot_r17.run`（原逻辑不改）；记录 preboot 自检与红先证 |
| `02_child_stop_r17.py` | 辅助臂（child-stop）副本：node≥10 ∧ busy 后代 gate；kernel-status 选目标；目标子节点 terminal 自检；末叶长任务制造忙窗口 |
| `90_aggregate.py` | 只读汇总所有 case JSON → `cases.json` |
| `91_redfirst_analysis.py` | 分析判据红先证（双跑，确定性回放）→ `redfirst_analysis.json` |
| `99_diag_case.py` | 只读诊断（truth DB 事件回放，非 live 探针） |

## 用例命令（主臂）

```powershell
python test_reports\_harness\test_entry_adapter.py --script test_reports\r17\paired\01_paired_stop_r17.py `
  --script-arg --arm --script-arg clean --script-arg --case-id --script-arg w3-pNN-c0 `
  --script-arg --out-dir --script-arg test_reports/r17/paired/w3-pNN-c0 `
  --script-arg --mode --script-arg root-stop --script-arg --leaf-ping-n --script-arg 1 `
  --script-arg --c2 --script-arg off --script-arg --order-index --script-arg NN `
  --case-timeout-s 118 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 `
  --evidence-dir test_reports/r17/paired/f40_w3-pNN-c0 --json-out test_reports/r17/paired/f40_w3-pNN-c0/summary.json
```

## 用例命令（辅助臂，非产品 KPI）

```powershell
python test_reports\_harness\test_entry_adapter.py --script test_reports\r17\paired\02_child_stop_r17.py `
  --script-arg --arm --script-arg clean --script-arg --case-id --script-arg w3-aNN-child `
  --script-arg --out-dir --script-arg test_reports/r17/paired/w3-aNN-child `
  --script-arg --mode --script-arg child-stop --script-arg --leaf-ping-n --script-arg 1 `
  --case-timeout-s 118 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 `
  --evidence-dir test_reports/r17/paired/f40_w3-aNN-child --json-out test_reports/r17/paired/f40_w3-aNN-child/summary.json
```

## 注意

- **不 retry 同号**；invalid 不计分母；clean/storm 不混。
- adapter 的 `status` 来自子进程退出码（非 0 → FAIL）；**四值判决以 case JSON 的 `verdict` 为准**（脚本对 UNDECIDABLE 也返回 1，属约定）。
- pre-boot 脚本按 target 累积；新脚本后添加、后执行 → 覆盖旧值；每次 case 用 `flag==requested` 验证。
