# F3-A 修复叶 · 通道 A 证据（2026-11-08）

> 主题：MDLT 两缺陷 P0（令牌 ACL 时序 + 错误语义）/ P1（`governance_submit` 按实例桥址寻址）。
> 本轮**未启动 dev**；MDLT（通道 B）由后续叶重跑。
> 变更档 = `.trae/documents/20261108_模块0_F3UI唯一模式通道与测试计划.md` §七。

## 用例与脚本

| case | 脚本 | 判据 |
|---|---|---|
| GREEN | `run_green.py` | `test_u0_mode_control.py` 全量正常断言（14 passed / 3 skipped） |
| RED（P0） | `run_red.py` | 反事实「restrict 先于 replace」→ 1 failed `AssertionError`（翻转退出 0） |
| P1 GREEN | `run_p1_bridge_addr.py` | `resolveGovernanceBridgeBase` 5/5 等值 + 源码无 8770 直连 |
| P1 RED | `run_p1_bridge_addr_red.py` | 反事实「源码仍含硬编码直连」→ `AssertionError` |
| 回归 | `run_regression.py` | routes + sink + mode_runtime + e22 = 37 passed / 5 skipped |

P1 行为探针 = `governance_bridge_addr_probe.ts`（bun 实际执行导出函数）。

## 复现

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f26/f3_ui_only_20261107/channel_a_fix/run_green.py `
  --script test_reports/f26/f3_ui_only_20261107/channel_a_fix/run_red.py `
  --script test_reports/f26/f3_ui_only_20261107/channel_a_fix/run_p1_bridge_addr.py `
  --script test_reports/f26/f3_ui_only_20261107/channel_a_fix/run_p1_bridge_addr_red.py `
  --script test_reports/f26/f3_ui_only_20261107/channel_a_fix/run_regression.py `
  --cwd "D:\eureka_agent" `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir "test_reports/f26/f3_ui_only_20261107/channel_a_fix/adapter_run"
```

## 结果

run_id = `20261107T012103Z_33884`；`summary.json`：exit_code=0，PASS 5 / 其余 0；child_rss_max ≈85MB、avail ≈15599MB、orphans=[]。
