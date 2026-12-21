# F3-A 证据索引（2026-11-07）

> 主题：UI 唯一模式通道——机器令牌 + 最简审计（桥侧）。
> 本轮**未启动 dev**；MDLT 由后续叶执行。
> 变更档 / 测试计划：`.trae/documents/20261108_模块0_F3UI唯一模式通道与测试计划.md`
> 闸门包：`./gate_package.md`

## channel_a（通道 A，F40 适配器）

| 项 | 值 |
|---|---|
| 适配器 | `test_reports/_harness/test_entry_adapter.py` |
| run_id | `20261107T004603Z_29880` |
| 用例 | `run_green.py` = PASS（pytest 10 passed + 2 skipped）；`run_red.py` = PASS（红先证 2/2 AssertionError） |
| 聚合 | `channel_a/adapter_run/summary.json`（exit_code=0，PASS 2 / 其余 0） |
| 墙 | case 120s / whole 120s / step 30s / stall 30s |
| 资源 | preflight avail 6971.3MB（≥6144） |

**红先证说明**：`run_red.py` 运行 `-k red_first`，预期 pytest 失败且输出含 `AssertionError` + `2 failed`；脚本据此翻转退出码为 0，代表「判据可红」。原始 pytest 输出见 `adapter_run/02_run_red.py/stdout.log`。

## 复现

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f26/f3_ui_only_20261107/channel_a/run_green.py `
  --script test_reports/f26/f3_ui_only_20261107/channel_a/run_red.py `
  --cwd "D:\eureka_agent" `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir "test_reports/f26/f3_ui_only_20261107/channel_a/adapter_run"
```

## 未闭合

- UI IPC（cherry 主进程 + preload）与 `R/config/agent.ts` IPC 化：闸门 1/2；
- `.eureka/config/mode_switch.jsonl` 写权：闸门 3；
- 通道 B MDLT：未执行（本轮不启 dev）。
