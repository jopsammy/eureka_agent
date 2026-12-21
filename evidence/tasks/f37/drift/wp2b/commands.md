# WP2b 命令记录（原样可复跑）

> 所有正式执行均经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`。
> 单 case 墙 120s、整轮墙 120s（实测 9.9s），无 dev/live、无核/桥、无可见窗。

## 1. 清单事实（只读取证）

```powershell
python "D:\eureka_agent\test_reports\f37\drift\wp2b\manifest_facts.py"
```

输出要点：`sha256=1657001b6f59729c63a9e2858dd4b912031aec555b5cd629a232328efd446af2`、
`claim_count=2`、两条 claim 均 `status=declared` / `authority=none` / `generation=1`。

## 2. 单独预跑（非闭合证据）

```powershell
python "D:\eureka_agent\test_reports\f37\drift\wp2b\wp2b_probe.py"
python "D:\eureka_agent\test_reports\f37\drift\wp2b\wp2b_red_first.py"
python "D:\eureka_agent\test_reports\f37\drift\wp2b\single_point_check.py"
python "D:\eureka_agent\test_reports\f37\drift\wp2b\core_diff.py"
```

## 3. 正式全量（闭合证据）

```powershell
python "D:\eureka_agent\test_reports\_harness\test_entry_adapter.py" `
  --script "D:\eureka_agent\test_reports\f37\drift\wp2b\wp2b_probe.py" `
  --script "D:\eureka_agent\test_reports\f37\drift\wp2b\wp2b_red_first.py" `
  --script "D:\eureka_agent\test_reports\f37\drift\wp2b\single_point_check.py" `
  --script "D:\eureka_agent\test_reports\f37\drift\wp2b\h07a\tools\run_h07a.py" `
  --script "D:\eureka_agent\test_reports\f37\drift\wp2b\h08\tools\run_h08.py" `
  --case-id wp2b-probe --case-id wp2b-red-first --case-id wp2b-single-point `
  --case-id wp2b-h07a-regression --case-id wp2b-h08-regression `
  --evidence-dir "D:\eureka_agent\test_reports\f37\drift\wp2b\adapter_final" `
  --json-out "D:\eureka_agent\test_reports\f37\drift\wp2b\adapter_final\summary.json" `
  --case-timeout-s 120 --whole-timeout-s 120
```

结果：`counts={'PASS': 5, 'FAIL': 0, 'BLOCKED': 0, 'UNDECIDABLE': 0, 'STALL': 0, 'TIMEOUT': 0}`、`exit_code=0`。

> 反例留痕：若把 `--whole-timeout-s` 设为 `300` 而不带 `--approved-overrun`，适配器在 spawn 前即
> `BLOCKED(approval_required)`（见 `adapter/`）。该 BLOCKED 属审批门，不构成产品红/绿。

## 4. 回退

```powershell
# 改前基线（sha256 校验后还原）
Get-FileHash "D:\eureka_agent\test_reports\f37\hsg\h11\tmp\reuse\modules\模块13_Homura-s-gun锚点契约\core\state_vector.py" -Algorithm SHA256
# 期望 1ae5a4ac7b321fe007242a30e1de6a6cd07efb02248d0c8117574d8712dda396
Get-FileHash "D:\eureka_agent\test_reports\f37\hsg\h11\tmp\reuse\modules\模块13_Homura-s-gun锚点契约\core\fold.py" -Algorithm SHA256
# 期望 5b1b27679fa4aa46ca3871834246165a739923eecac95c8f4a8c06c3f86c2fa0
```
