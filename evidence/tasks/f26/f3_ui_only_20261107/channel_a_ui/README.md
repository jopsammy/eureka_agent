# F3-A 通道 A（UI IPC）证据索引（2026-11-08）

> 主题：渲染层只走 IPC → 主进程读机器令牌 → 带 `X-Eureka-Mode-Token` POST 桥；失败回滚。
> 本轮**未启动 dev**、**未重启共享桥**；MDLT 由后续叶执行。
> 变更档：`.trae/documents/20261108_模块0_F3UI唯一模式通道与测试计划.md` §六。

## 结果

| 项 | 值 |
|---|---|
| 唯一入口 | `test_reports/_harness/test_entry_adapter.py` |
| GREEN | `run_green.py` = PASS（main 14 passed / 1 skipped；renderer 17 passed / 1 skipped） |
| RED | `run_red.py` = PASS（AssertionError 2/2；`RED_FIRST_EXPECTED_FAILURE_OK[main|renderer]=True`） |
| 证据目录 | `adapter_green3/`（GREEN）、`adapter_red/`（RED） |
| 墙 | case 120s / whole 120s / step 30s / stall 30s |
| 资源 | child tree RSS max ≈399MB（≤1024）；avail min ≈7888MB（≥6144） |
| 运行器 | 直连 `node node_modules/vitest/vitest.mjs` + `NODE_OPTIONS=--max-old-space-size=768` + `--maxWorkers=1`（仅压内存，不改判据/墙） |
| typecheck | `run_typecheck.py node` / `run_typecheck.py web` 均 exit 0 |

## 资源门历史（诚实留痕）

- `adapter_run/`：首跑使用 `npm-cli` 包装，进程树 RSS 峰值 ≈1136MB > 1024 → 适配器 `BLOCKED(resource_rss_high)`。
- `adapter_green/`：改直连 vitest 后仍短暂越过 1024（≈1156MB），未放宽门。
- `adapter_green2/`：修正 renderer 测试语法后复跑（含渲染层文件），转 PASS。
- `adapter_green3/` / `adapter_red/`：最终 GREEN / RED 证据（RSS ≈399MB）。

> 本叶**未使用** `--rss-limit-mb 1536` 放宽门；改由运行器侧压低内存后复跑通过。

## 复现

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f26/f3_ui_only_20261107/channel_a_ui/run_green.py `
  --cwd "D:\eureka_agent" `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir "test_reports/f26/f3_ui_only_20261107/channel_a_ui/adapter_green3"

python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f26/f3_ui_only_20261107/channel_a_ui/run_red.py `
  --cwd "D:\eureka_agent" `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir "test_reports/f26/f3_ui_only_20261107/channel_a_ui/adapter_red"

python test_reports/f26/f3_ui_only_20261107/channel_a_ui/run_typecheck.py node
python test_reports/f26/f3_ui_only_20261107/channel_a_ui/run_typecheck.py web
```

## 用例矩阵（vitest）

- renderer `config/__tests__/agentTier.test.ts`：走 IPC / 不调 fetch / IPC reject 上抛 / `window.api` 缺失 fail-closed / 非法 tier 不调用。
- main `services/__tests__/EurekaModeControlService.test.ts`：临时令牌文件 + header POST / 缺令牌 fail-closed / 403 / 网络错 / 令牌不泄漏 / 每次重读 / 路径优先级 sidecar→工程根。

## 未闭合

- 共享桥未重启（旧 8770 进程仍在；新码桥 + UI IPC 须同批受控重启）。
- 通道 B MDLT 未执行（本轮不启 dev）。
- F3-A 整体未闭合（缺真实 dev 端到端证据）。
