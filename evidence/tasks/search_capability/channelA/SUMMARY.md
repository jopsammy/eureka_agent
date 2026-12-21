# 通道 A 正式执行汇总 · 新核搜索能力

- 角色：叶（通道 A 正式执行者）
- 时间：2026-11-30（UTC run dir `run-20261130T063747Z`）
- 唯一入口：`test_reports/_harness/test_entry_adapter.py`（每套件一次 adapter run，run-scoped 证据目录）
- 结论口径：四值 `PASS/FAIL/BLOCKED/UNDECIDABLE`（adapter `result.json.status`，无脚本 verdict 文件时为 rc 映射）
- 资源门：全部 `avail_min ≥ 12211 MB`（门限 6144）；全部 case `orphans=0`

## 总览

| 指标 | 值 |
|---|---|
| adapter case 数 | 18 |
| 四值 | **PASS 16 / FAIL 1 / BLOCKED 0 / UNDECIDABLE 0** |
| 测试用例 | **802 passed / 1 failed / 1 ignored**（含 TUI Rust 399；pytest+vitest 403 passed） |
| avail_min（全程最小） | 12211.3 MB（`fe_eurekaSearchSettings`）|
| 与各 RESULT.md 自述 | 一致（见「自述比对」；`test_u0_http_bridge` 为口径差异，非数字错误）|

## 逐套件结果

| 套件 (case_id) | 文件 / 命令 | 四值 | rc | passed | failed | ign/skip | wall(s) | avail_min | childRSS max | rss_limit |
|---|---|---|---|---|---|---|---|---|---|---|
| kernel_search_tools | `test_search_tools.py` | PASS | 0 | 49 | 0 | 0 | 6.33 | 13524.5 | 91.9 | 1024 |
| kernel_web_tools | `test_web_tools.py` | PASS | 0 | 41 | 0 | 0 | 2.65 | 13505.0 | 73.4 | 1024 |
| kernel_attachments | `test_attachments.py` | PASS | 0 | 17 | 0 | 0 | 2.13 | 13496.8 | 76.0 | 1024 |
| kernel_attach_file | `test_attach_file.py` | PASS | 0 | 9 | 0 | 0 | 5.30 | 13493.9 | 74.7 | 1024 |
| kernel_task_bash | `test_task_bash.py` | PASS | 0 | 27 | 0 | 0 | 7.41 | 13485.0 | 91.4 | 1024 |
| kernel_tool_intent | `test_tool_intent.py` | PASS | 0 | 35 | 0 | 0 | 1.61 | 13514.0 | 52.3 | 1024 |
| kernel_execution | `test_execution.py` | PASS | 0 | 20 | 0 | 0 | 4.76 | 13475.7 | 118.5 | 1024 |
| kernel_governance_file_tools | `test_governance_file_tools.py` | PASS | 0 | 22 | 0 | 0 | 1.60 | 13479.8 | 68.2 | 1024 |
| bridge_search_tool_frames | `test_search_tool_frames.py` | PASS | 0 | 21 | 0 | 0 | 1.60 | 13407.8 | 81.6 | 1024 |
| bridge_bridge_files | `test_bridge_files.py` | PASS | 0 | 9 | 0 | 0 | 3.20 | 13363.7 | 94.9 | 1024 |
| bridge_f37_w1_d2_prokaryon_tool | `test_f37_w1_d2_prokaryon_tool.py` | PASS | 0 | 15 | 0 | 0 | 1.60 | 13354.0 | 80.2 | 1024 |
| bridge_u0_http_bridge | `test_u0_http_bridge.py` | **FAIL** | 1 | 78 | **1** | 0 | 42.17 | 13291.5 | 136.8 | 1024 |
| fe_toolNameAlias | cherry `@renderer` 项目 | PASS | 0 | 16 | 0 | 0 | 3.23 | 13022.0 | 1228.9 | 2048 |
| fe_eurekaSearchSettings | cherry `@renderer` 项目 | PASS | 0 | 12 | 0 | 0 | 20.07 | 12211.3 | 1934.4 | 2048 |
| fe_EurekaFilesService | cherry `@main` 项目 | PASS | 0 | 8 | 0 | 0 | 2.69 | 12954.6 | 1184.2 | 2048 |
| fe_traceAggregator | cherry `@main` 项目 | PASS | 0 | 22 | 0 | 0 | 2.69 | 12929.9 | 1171.4 | 2048 |
| m8_traceKindWidening | 模块8 `vitest run` | PASS | 0 | 2 | 0 | 0 | 2.70 | 13156.0 | 939.1 | 1024 |
| tui_cargo_test | 模块16 `cargo test` | PASS | 0 | 399 | 0 | 1 ignored | 3.76 | 13545.2 | 62.3 | 1024 |

## 关键执行口径（复跑必须还原）

1. **统一调用形态**：pytest 经 `--script python --script-arg -m --script-arg pytest --script-arg <file> --script-arg -q`；前端经 `--script node --script-arg node_modules/vitest/vitest.mjs --script-arg run ...`（node 由 adapter 内 Python subprocess 拉起，满足 AGENTS 本机 node 约束）；TUI `--script cargo --script-arg test`。均 `--cwd` 指向对应根，`--case-timeout-s 120 --whole-timeout-s 120 --no-window`（整轮 ≤120s、单案 ≤120s，未触发 >120 审批档）。
2. **cherry 前端 RSS**：4 例使用 `--rss-limit-mb 2048 --approval-ref AGENTS-4.16-renderer-logic-2048-2026-11-26`（§4.16 纯逻辑 renderer 2048 例外；默认 1024 会 `BLOCKED(resource_rss_high)`）。`fe_eurekaSearchSettings` 在 forks 池峰值 child≈2018MB，adapter+child 越过 2048，故追加 **`NODE_OPTIONS=--max-old-space-size=1600`** 使 child 降至 1934MB 通过；改用 `--pool=threads` 会以 `0xC0000005` 崩溃（已知 rolldown/vitest 线程池问题），未采用。
3. **模块8**：默认 1024 门时 child≈1018+adapter≈1050 越门（`BLOCKED`）；追加 **`NODE_OPTIONS=--max-old-space-size=768`** 使 child 降至 939MB，通过（未越 1024，未用 2048 例外）。
4. 无效/失败取证均落 `*.adapter.log`（含 BLOCKED 的两次校准尝试），未伪报。

## FAIL 归属与既有基线

- `bridge_u0_http_bridge` 唯一失败：`TestHumanWaitKeepsSseAlive::test_live_client_survives_many_silent_check_cycles`（`u0_http_bridge.py:946`），报 `WARNING ... '_Handler' object has no attribute 'server'`。
- 判定：**既有基线失败**（替身 `_Handler` 缺 `.server`），与 w2a §4 / w2b 记录同源；本批未改 `u0_http_bridge.py`（不在写面），**不计本批回归**。
- 任务提示的「2 例」= 本文件 1 例 + `test_u0_bridge_sse_pool.py::519` 1 例（后者不在本批范围，未执行）。
- 最小复现（单例）：
  `python test_reports/_harness/test_entry_adapter.py --script python --script-arg -m --script-arg pytest --script-arg "modules/模块0_核适配层/test_u0_http_bridge.py::TestHumanWaitKeepsSseAlive::test_live_client_survives_many_silent_check_cycles" --script-arg -q --cwd D:\eureka_agent --evidence-dir <fresh> --case-timeout-s 120 --whole-timeout-s 120 --no-window`

## 自述比对

| 套件 | 本次实测 | RESULT.md 自述 | 一致 |
|---|---|---|---|
| test_search_tools | 49 passed | 49（f1） | ✅ |
| test_web_tools | 41 passed | 41（x1；g2 早期 40） | ✅ |
| test_attachments | 17 passed | 17（x1） | ✅ |
| test_attach_file | 9 passed | 9（w1d） | ✅ |
| test_task_bash | 27 passed | 27（w1a） | ✅ |
| test_tool_intent | 35 passed | 35（w1a） | ✅ |
| test_execution | 20 passed | 20（x1/w1a） | ✅ |
| test_governance_file_tools | 22 passed | 22（w1a） | ✅ |
| test_search_tool_frames | 21 passed | 21（f2） | ✅ |
| test_bridge_files | 9 passed | 9（w2b） | ✅ |
| test_f37_w1_d2_prokaryon_tool | 15 passed | 仅组合数（f2 51/72）；无单独自述 | N/A |
| test_u0_http_bridge | 78 passed + 1 failed | 「95 passed + 1 failed」（w2b） | ⚠ 口径差异：95 = 本文件 78 + `test_u0_blackbox` 17；w2b 合并跑标注为单文件。单文件应为 78+1，**一致** |
| fe_toolNameAlias | 16 passed | 16（g1） | ✅ |
| fe_eurekaSearchSettings | 12 passed | 12（g4；g2 早期 8） | ✅ |
| fe_EurekaFilesService | 8 passed | 8（g3a） | ✅ |
| fe_traceAggregator | 22 passed | 22（g1） | ✅ |
| m8 traceKindWidening | 2 passed | 2（x2） | ✅ |
| TUI cargo test | 399 passed / 0 failed / 1 ignored | 399 / 1 ignored（x3） | ✅ |

## 证据路径

- run 根：`test_reports/search_capability/channelA/run-20261130T063747Z/`
- 每 case 子目录：`<case_id>/<case_id>/`（`result.json` / `time_wall.json` / `resources.json` / `orphans.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log`）
- adapter 控制台：`<case_id>.adapter.log`
- 解析清单：`_parsed.json`（本 run 汇总机读）
- 本汇总：`test_reports/search_capability/channelA/SUMMARY.md`

## 残余 / 未闭合

1. `bridge_u0_http_bridge` 1 例既有基线失败未修（不在本批写面；归 u0_http_bridge 替身缺陷，需该线 owner 处置）。
2. cherry `fe_eurekaSearchSettings` 运行需 `--rss-limit-mb 2048 + NODE_OPTIONS=--max-old-space-size=1600`；其自然峰值（forks）逼近 2048 门上限，长期建议降载或拆 setup 依赖（store/xterm 侧），否则易在更忙机器上触 BLOCKED。
3. `fe_*` / `m8` 的内存参数（heap cap）已按 §4.16 记录实际 RSS 与审批引用，但 **NODE_OPTIONS heap cap 属运行期调参**，未改测试语义；如需固化应入该套件的运行说明。
