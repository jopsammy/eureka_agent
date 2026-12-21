# F701-a-IS · N 浏览器 1600 分片验证叶（无 live）报告 — 2026-11-16

> 叶：N 浏览器 1600 分片验证叶（无 live）→ 向 F701-a-PL 汇报。
> 召回（每节点显式）：**G0-zero-mask-meta-discipline-ritual（Zero/lelouch）** → **popper-sword** → **popper-sword-coding**。
> 写面：`test_reports/f701a/is/n_fix/browser_1600_20261116/**`；`.eureka/specs/F701-a/subs/F701-a-IS/{tasks,checklist}.md`（append）。
> 唯一入口：`python test_reports/_harness/test_entry_adapter.py`；时间墙 `case 120 / whole 300 / step 30 / stall 30`；
> 资源门 **`--rss-limit-mb 1600 --approval-ref human-20261116-f701a-n-browser`**（人类专项授权；**未用 2048**）。

## 0. 结论（一句话）

- 10 个 N-surface browser 文件**逐片全部** `BLOCKED(resource_rss_high)`；**`covered_files/total_files = 0/10`**。
- 1600 门**实际配置值确为 1600.0**（每片 `resources.json.rss_limit_mb=1600.0`），**未使用 2048**；各片**采样总峰值 1605.5–1779.9MB 均 >1600**（门判定 = adapter + child），故按授权规则停片、**不重试、不降墙**。
- 最小片（`s10_sessions_r14e`）**总峰值 1605.488MB**（仅超 5.488MB）；瓶颈仍是 **renderer-browser/Chromium 启动底座**。
- **`U-23` = `仍 BLOCKED`**；**无 browser 用例 PASS/FAIL**；不写产品红/绿。
- 器械自检（资源门能红/能绿 + 失败不误记 PASS）**全部成立**。

## 1. 环境与命令（只读）

| 项 | 值 |
|---|---|
| node / vitest | `v24.18.0` / `3.2.4`（`cherry-studio-v1.9/node_modules/vitest/vitest.mjs`） |
| renderer-browser project | `cherry-studio-v1.9/vitest.config.ts`（`name:'renderer-browser'`；`include` 条目数 135） |
| adapter 资源门 | `--rss-limit-mb 1600 --avail-floor-mb 6144`；`--approved-overrun --approval-ref human-20261116-f701a-n-browser` |
| 时间墙 | `case 120s / whole 300s / step 30s / stall 30s`（由适配器代码级执行） |
| 共享端口 | `4096 / 8770 / 23333` **本叶未触碰**（未起 dev、未访问） |
| 本叶 dev 实例 | **未起（0）**；未碰共享核/桥 |
| avail（各片 preflight） | 约 **15436–15837MB**（≥6144）；各片 `avail_min` ≥13796MB |
| runner | `browser_1600_20261116/run_browser_shard.py`（自 `browser_shards_20261116/` **逐字复制**；MD5 `464F3F26780C9E683877879B0AC3B5F3` 一致） |

运行配方（每片一个独立 adapter case / 独立 evidence-dir）：

```
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f701a/is/n_fix/browser_1600_20261116/run_browser_shard.py \
  --script-arg --out --script-arg .../runs/<shard>/work \
  --script-arg --file --script-arg <cherry 相对测试文件> \
  --case-id <shard> \
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 \
  --approved-overrun --approval-ref human-20261116-f701a-n-browser \
  --rss-limit-mb 1600 --evidence-dir .../runs/<shard>/adapter
```

> 说明①：`--approved-overrun` 是适配器对 `whole=300s (>120s)` 的**硬性审批要求**，缺失即 preflight `BLOCKED(approval_required)`、**不 spawn**。首片首次调用即因此被拒（证据保留于 `runs/s01_r3_whole/adapter_attempt0_approval_reject/`），补该标志后按原墙值运行——**未降墙**。
> 说明②：runner 直接 `vitest run <file> --project renderer-browser --reporter=json`，**不注入 alias/include、不改 `vitest.config.ts`、不改产品代码**。

## 2. 枚举复核（引用上一轮 + 路径仍存在）

- 引用：`browser_shards_20261116/enumeration.md` / `enumeration.json`（`n_surface_browser = 10`）。
- 本轮复核：10 个文件**全部存在**（`file_recheck.json`，`all_exist=true`）。
- 排除项不变：`useChildSessions.e19` / `Sessions.e19`（jsdom `renderer` glob 面，不进 browser 分母）。

## 3. 逐片结果（10 个 N-surface browser 文件）

> RSS 门判定 = `adapter_rss + child_rss`（适配器纯函数 `evaluate_resources`）；`child/total` 均为**采样峰值**（采样间隔约 0.52s，阻塞后即停采）。

| # | 测试文件 | 分片 | 六值 | 峰值 child | 峰值 adapter | **峰值 total** | wall | passed/failed | 九件套 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `services/subagent/__tests__/R3TruncationOrphan.r3.test.ts`（主 N 用例） | `s01_r3_whole` | **BLOCKED(resource_rss_high)** | 1710.715 | 27.414 | **1738.129** | 5.656s | N/A（未执行） | `runs/s01_r3_whole/adapter/s01_r3_whole/` |
| 2 | `hooks/agents/__tests__/useChildSessions.test.tsx` | `s02_usechildsessions` | **BLOCKED(resource_rss_high)** | 1670.121 | 27.477 | **1697.598** | 4.076s | N/A | `runs/s02_usechildsessions/adapter/s02_usechildsessions/` |
| 3 | `hooks/agents/__tests__/useDelegatedSessions.test.tsx` | `s03_usedelegatedsessions` | **BLOCKED(resource_rss_high)** | 1676.695 | 27.301 | **1703.996** | 4.019s | N/A | `runs/s03_usedelegatedsessions/adapter/s03_usedelegatedsessions/` |
| 4 | `pages/agents/components/__tests__/Sessions.test.tsx` | `s04_sessions_whole` | **BLOCKED(resource_rss_high)** | 1612.199 | 27.410 | **1639.609** | 4.054s | N/A | `runs/s04_sessions_whole/adapter/s04_sessions_whole/` |
| 5 | `.../Sessions.f18a2.test.tsx` | `s05_sessions_f18a2` | **BLOCKED(resource_rss_high)** | 1690.824 | 27.402 | **1718.226** | 4.087s | N/A | `runs/s05_sessions_f18a2/adapter/s05_sessions_f18a2/` |
| 6 | `.../Sessions.f18a3.test.tsx` | `s06_sessions_f18a3` | **BLOCKED(resource_rss_high)** | 1733.535 | 27.406 | **1760.941** | 4.595s | N/A | `runs/s06_sessions_f18a3/adapter/s06_sessions_f18a3/` |
| 7 | `.../Sessions.f18a5.test.tsx` | `s07_sessions_f18a5` | **BLOCKED(resource_rss_high)** | 1649.910 | 27.457 | **1677.367** | 4.063s | N/A | `runs/s07_sessions_f18a5/adapter/s07_sessions_f18a5/` |
| 8 | `.../Sessions.f21w6.test.tsx` | `s08_sessions_f21w6` | **BLOCKED(resource_rss_high)** | 1737.066 | 27.273 | **1764.339** | 5.192s | N/A | `runs/s08_sessions_f21w6/adapter/s08_sessions_f21w6/` |
| 9 | `.../Sessions.f20b3delegationArea.test.tsx` | `s09_sessions_f20b3` | **BLOCKED(resource_rss_high)** | 1752.586 | 27.285 | **1779.871**（最大） | 4.607s | N/A | `runs/s09_sessions_f20b3/adapter/s09_sessions_f20b3/` |
| 10 | `.../Sessions.r14e.test.tsx` | `s10_sessions_r14e` | **BLOCKED(resource_rss_high)** | 1578.254 | 27.234 | **1605.488**（最小） | 4.171s | N/A | `runs/s10_sessions_r14e/adapter/s10_sessions_r14e/` |

- 10/10 片 `wall_trigger=resource`、`orphans=[]`、九件套齐（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`）。
- 10/10 片**无 `work/vitest.json`** ⇒ **未进入任何用例执行**，无 passed/failed 计数、无失败断言原文。
- 每片在 `t≈4.0–5.2s` 被资源门拦下；child RSS 采样呈单调爬升（backend 启动/插件链加载阶段），非用例规模决定。

## 4. 覆盖汇总

- **`covered_files / total_files = 0 / 10`**。
- **PASS 清单：无（0）**。
- **FAIL 清单：无（0）**（无用例执行，故无断言失败）。
- **BLOCKED 清单（10/10）**：`s01_r3_whole`、`s02_usechildsessions`、`s03_usedelegatedsessions`、`s04_sessions_whole`、`s05_sessions_f18a2`、`s06_sessions_f18a3`、`s07_sessions_f18a5`、`s08_sessions_f21w6`、`s09_sessions_f20b3`、`s10_sessions_r14e`。
- **未跑清单：无（0）**；10 个分母文件均至少跑过 1 个文件级分片。
- **失败用例清单：空**（**未进入用例执行**；非「全绿」）。
- 聚合证据：`coverage_summary.json`（含逐片 total/limit/avail/orphans/九件套/`vitest_report_present=false`）。

## 5. `U-23` 状态

**`U-23` = `仍 BLOCKED`**。

- 10/10 分片在 **1600** 门下仍 `BLOCKED(resource_rss_high)`；采样总峰值 **1605.488–1779.871MB**，全部 >1600。
- 最小片总峰值 **1605.488MB**（child 1578.254 + adapter 27.234），**仅超 5.488MB**；其余片超 39.6–179.9MB。
- 结论：**1600 仍未覆盖 renderer-browser 启动底座**；按授权**停片、未重试、未降墙**，未改判据。

## 6. 器械自检 / 红先证（actual run；F40 唯一入口）

| # | 检查 | 脚本 | 参数 | 实际结果 | 证据 |
|---|---|---|---|---|---|
| ① | **资源门能红** | `probes/probe_hold_exit0.py` | `--rss-limit-mb 1` | **`BLOCKED(resource_rss_high)`**（exit 1；total 37.106 > 1） | `selfcheck/sc_resource_red/` |
| ② | **资源门能绿（同脚本反向）** | 同上 | `--rss-limit-mb 1024` | **`PASS`**（exit 0；total 46.847 < 1024） | `selfcheck/sc_resource_green/` |
| ③ | **失败不误记 PASS** | `probes/probe_exit7.py` | `--rss-limit-mb 1024` | **`FAIL` / `nonzero_exit:7`**（exit_code=7；adapter exit 1） | `selfcheck/sc_fail_mapping/` |

- ①/②：**同脚本、仅阈值不同** ⇒ 资源门有区分力（非恒红/恒绿）。
- ③：非零退出映射 `FAIL`，**未**被误记为 `PASS`。
- 三 case 九件套齐、`orphans=[]`；汇总 `selfcheck/selfcheck_summary.json`。

**1600 门实际峰值证明（①口径校正）**：

- 配置事实：10/10 片 `resources.json.rss_limit_mb = 1600.0`（**无 2048**）。
- 观测事实：采样总峰值最小 **1605.488MB**、最大 **1779.871MB**（`coverage_summary.json`）。
- 因此**不能声称「观测未超 1600」**；能成立的是：**门限确为 1600（未用 2048）、且正是因 total>1600 才被拦**。通道外结论（超出 1600 的部分）仅作下轮授权依据，不作为产品红/绿。

## 7. task_id 链

- 本叶自身 `task_id`：**`当前不可判定`**（由拉起方 F701-a-PL 从 task 工具结果逐字捕获并登记；本叶不可见）。
- 本叶**未向下拉起子代理** ⇒ 无下级 `task_id` 链。

## 8. 三值

| 项 | 三值 |
|---|---|
| **N 修正** | **`未闭合`**（无 browser 用例证据；Node/静态仅旁证，不替代） |
| `U-23` | **`仍 BLOCKED`** |
| **IS 子支线** | **`未闭合`** |

## 9. 边界声明（明确）

- **未起 live**；**未改产品 / 契约 / public / `.anchors` / current-note / 主锚**；**未改判据**。
- **未重试**（每片仅 1 次运行；首片 attempt0 为适配器审批 preflight 拒绝，非超墙重试）；**未降墙**；**未用 2048**；**未跑 N=200**。
- **BLOCKED / FAIL 不得写 PASS**；**不以 Node/静态证据替代 browser 绿**。
- **F701-a 未闭合；R14 未跑。**
- 共享 `4096/8770/23333` 未触碰；清理仅按适配器记录的本 PID 树（`taskkill /PID /T /F`）；`orphans=[]`，运行后无残留 `browser_1600/vitest` 进程。

## 10. 证据索引

- 覆盖聚合：`coverage_summary.json`；文件复核：`file_recheck.json`。
- 逐片九件套：`runs/<shard>/adapter/<shard>/`（10 片，路径见 §3）。
- 器械自检：`selfcheck/sc_resource_red/`、`selfcheck/sc_resource_green/`、`selfcheck/sc_fail_mapping/`、`selfcheck/selfcheck_summary.json`。
- runner / probes：本目录逐字复制自 `browser_shards_20261116/`（MD5 一致，见 §1）。
- 锚点回填：`.eureka/specs/F701-a/subs/F701-a-IS/tasks.md` §二十一、`checklist.md` §二十一（append-only）。
