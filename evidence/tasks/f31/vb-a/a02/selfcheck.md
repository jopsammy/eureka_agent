# f31 · A-02 器械自检记录（selfcheck.md）

> 依据：`AGENTS.md §4.13` 器械自检纪律（观测动作发生性断言——「红/绿」唯有在「观测动作确实发生」前提下才等于被测对象的红/绿）。
> 结论先行：**本次全部自检项成立，无降级项**（无一相关项需判「当前不可判定」）。

## 一、观测动作发生性自检

| # | 自检项 | 回执（实测） | 成立 |
|---|---|---|---|
| 1 | 基准指纹复算（探针动作发生） | `SHA256: 298B7B5B11132726B2096FFA07BA95584E27A6C84FD4DBA9D8C10E6377B9171C` → **MATCH**（与 A-00 §3.1 逐字一致） | ✅ |
| 2 | 顶层枚举非空 | `tree_v19.txt`：`FILES=35 DIRS=42`；`tree_nonv19.txt`：`FILES=33 DIRS=19`（均 > 0） | ✅ |
| 3 | 逐项 diff 脚本输出 | `check_top_counts.txt`：`V19_ADDED=['out-offset-11']`、`NONV19_ADDED=[]`、`STATUS=OK` | ✅ |
| 4 | 授权文件确被读取（回显行数/片段） | 行数：EurekaAgentService.ts=6724 / SessionMessageService.ts=719 / BaseService.ts=360 / AgentService.ts=677 / CodeToolsService.ts=1499（`async run(` L950 命中）；实体行片段 = `key_service_lines.txt`（12,113 bytes，含 15 段 Lx-y 回显） | ✅ |
| 5 | 扫描命令 FILES_SCANNED > 0 | xterm=2354 / monaco=2354 / monaco-imports=2355 / idepanel=2212 / module8-imports=2355 / watcherhost=2210 / parcel=2210 / claudesdk=2355 / claudeplugins=2354 / anthropic-sdk=2355 / nonv19-eureka=4482 / nonv19-refs=439 / nonv19-specs-docs=1631 / auth-deps=12 / auth-deps-docs=1409 / idepanel-tests-docs=1409（全部 > 0；各 STATUS=OK） | ✅ |
| 6 | git 回执 | `git status --porcelain`（v1.9 工作树 vs 上游 v1.9.13）= 495 行（`git_status_v19.txt`）；`git worktree list` = 双条；`git -C cherry-studio status` = 0 行（全净）；`git check-ignore -v` = `.gitignore:58:.trae/*` 命中；`git diff -- package.json` = 60 行（`git_diff_packagejson.txt`） | ✅ |
| 7 | 红先证两跑（判据区分力） | RED×4 全部 `AssertionError`（exit=1，红因逐一对应设计预期）；GREEN `STATUS=ALL_PASS`（exit=0）→ 见 `red.txt` / `green.txt` / `red1_raw.txt`…`red4_raw.txt` / `green_raw.txt` | ✅ |

## 二、通道与纪律核对

- **只读核验**：cherry 两目录（`cherry-studio-v1.9/**`、`cherry-studio/**`）本次未执行任何写入/移动/删除；未运行任何 cherry git 写操作（仅 `status`/`diff`/`log`/`ls-files`/`check-ignore`/`worktree list` 只读子命令）。
- **写面**：仅 `ledger/loc_A02_presentation.md` + `test_reports/f31/vb-a/a02/**`（与本 WP 授权写面一致）。
- **单点工具**：引用扫描一律经 `test_reports/f31/tools/f31_tools.py`（E12 单点资产）；未另写竞争性扫描脚本（`check_top_counts.py`/`dump_key_lines.py`/`assert_a02.py`/`make_red_fixtures.py` 为对账/取证/断言/变异工具，非扫描实现第二套）。
- **护栏**：脚本均有限循环（无无界循环/长 sleep）；扫描内建 deadline（tool 默认 180s，实测各跑 0.0~3.0s）；总耗时远低于单次 5min 上限。
- **器械假红排查**（本轮）：曾出现 1 次器械侧缺陷——断言脚本机读块正则 `([A-Z_]+)` 未含数字致 `V19_TOP` 键解析失败（恒红）。**处置：当场修复为 `([A-Z0-9_]+)` 并全量重跑两跑制**（修复后 GREEN 过、RED×4 红因与设计预期吻合）。该缺陷记录在案（防后续复现）。
