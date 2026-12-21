# F701-a-IS · N 浏览器 1800 分片验证叶（无 live）报告 — 2026-11-16

> 叶：N 浏览器 1800 分片验证叶（无 live）→ 向 F701-a-PL 汇报。
> 召回（每节点显式）：**G0-zero-mask-meta-discipline-ritual（Zero/lelouch）** → **popper-sword** → **popper-sword-coding**。
> 写面：`test_reports/f701a/is/n_fix/browser_1800_20261116/**`；`.eureka/specs/F701-a/subs/F701-a-IS/{tasks,checklist}.md`（append）。
> 唯一入口：`python test_reports/_harness/test_entry_adapter.py`；时间墙 `case 120 / whole 300 / step 30 / stall 30`；
> 资源门 **`--rss-limit-mb 1800 --approval-ref human-20261116-f701a-n-browser-1800`**（人类本批专项授权；**未用 2048**；**未改判据**）。

## 0. 结论（一句话）

- 10 个 N-surface browser 文件**逐片再次全部** `BLOCKED(resource_rss_high)`；**`covered_files/total_files = 0/10`**。
- 1800 门**实际配置值确为 1800.0**（10/10 片 `resources.json.rss_limit_mb=1800.0`，**无 2048**）；采样总峰值 **1820.125–2431.422MB**，全部 >1800，故按授权**停片、不重试、不降墙**。
- 关键事实：门限从 1600 放宽到 1800 后，拦截时点从 `t≈4.1s` 后移到 `t≈11.4s`，**观测到的峰值随之升高**（1600 轮的 1605–1780 是对更早启动阶段的截断观测，不是启动底座真实上界）。本轮最小片仍超 20.1MB、最大片超 631.4MB。
- **`U-23` = `仍 BLOCKED`**；**无 browser 用例 PASS/FAIL**；不写产品红/绿。
- 器械自检（资源门能红/能绿 + 失败不误记 PASS + 10 片 1800 实测）**全部成立**。

## 1. 环境与命令（只读）

| 项 | 值 |
|---|---|
| node / vitest | `v24.18.0` / `3.2.4`（`cherry-studio-v1.9/node_modules/vitest/vitest.mjs`） |
| renderer-browser project | `cherry-studio-v1.9/vitest.config.ts`（`name:'renderer-browser'`；`include` 条目数 135） |
| adapter 资源门 | `--rss-limit-mb 1800 --avail-floor-mb 6144`；`--approved-overrun --approval-ref human-20261116-f701a-n-browser-1800` |
| 时间墙 | `case 120s / whole 300s / step 30s / stall 30s`（由适配器代码级执行） |
| 共享端口 | `4096 / 8770 / 23333` **本叶未触碰**（未起 dev、未访问；共享核当前 DOWN，本叶不依赖） |
| 本叶 dev 实例 | **未起（0）**；未碰共享核/桥 |
| avail（各片 preflight） | 约 **12502–13425MB**（≥6144）；各片 `avail_min` ≥10292MB |
| runner | `browser_1800_20261116/run_browser_shard.py`（自 `browser_shards_20261116/` **逐字复制**；MD5 `464F3F26780C9E683877879B0AC3B5F3` 一致） |

运行配方（每片一个独立 adapter case / 独立 evidence-dir）：

```
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f701a/is/n_fix/browser_1800_20261116/run_browser_shard.py \
  --script-arg --out --script-arg .../runs/<shard>/work \
  --script-arg --file --script-arg <cherry 相对测试文件> \
  --case-id <shard> \
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 \
  --approved-overrun --approval-ref human-20261116-f701a-n-browser-1800 \
  --rss-limit-mb 1800 --evidence-dir .../runs/<shard>/adapter
```

> 说明①：`--approved-overrun` 是适配器对 `whole=300s (>120s)` 的**硬性审批要求**（缺失即 preflight `BLOCKED(approval_required)`、不 spawn）。任务书入口行未含该标志，此处按适配器契约补齐；**未降墙、未改判据**。
> 说明②：runner 直接 `vitest run <file> --project renderer-browser --reporter=json`，**不注入 alias/include、不改 `vitest.config.ts`、不改产品代码、不用 Node 替代 browser**。
> 说明③：每片**仅运行 1 次**；本轮无 attempt0 审批拒绝、无超墙重试。

## 2. 枚举复核（引用同一清单 + 路径仍存在）

- 引用：`browser_shards_20261116/enumeration.md` / `enumeration.json`（`n_surface_browser = 10`）与 `browser_1600_20261116/file_recheck.json`（同一 10 文件清单）。
- 本轮复核：10 个文件**全部存在**（`browser_1800_20261116/file_recheck.json`，`all_exist=true`，`count=10`）。
- 排除项不变：`useChildSessions.e19` / `Sessions.e19`（jsdom `renderer` glob 面，不进 browser 分母）。

## 3. 逐片结果（10 个 N-surface browser 文件；1800 门）

> RSS 门判定 = `adapter_rss + child_rss`（`evaluate_resources`）；`child/total` 为**采样峰值**（采样间隔约 0.3–0.5s，阻塞即停采）。

| # | 测试文件 | 分片 | 六值 | 峰值 child | 峰值 adapter | **峰值 total** | wall | passed/failed | 九件套 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `services/subagent/__tests__/R3TruncationOrphan.r3.test.ts`（主 N 用例） | `s01_r3_whole` | **BLOCKED(resource_rss_high)** | 1801.449 | 27.355 | **1828.804** | 12.483s | N/A（未执行） | `runs/s01_r3_whole/adapter/s01_r3_whole/` |
| 2 | `hooks/agents/__tests__/useChildSessions.test.tsx` | `s02_usechildsessions` | **BLOCKED(resource_rss_high)** | 2169.258 | 27.180 | **2196.438** | 11.346s | N/A | `runs/s02_usechildsessions/adapter/s02_usechildsessions/` |
| 3 | `hooks/agents/__tests__/useDelegatedSessions.test.tsx` | `s03_usedelegatedsessions` | **BLOCKED(resource_rss_high)** | 2371.598 | 27.188 | **2398.786** | 11.907s | N/A | `runs/s03_usedelegatedsessions/adapter/s03_usedelegatedsessions/` |
| 4 | `pages/agents/components/__tests__/Sessions.test.tsx` | `s04_sessions_whole` | **BLOCKED(resource_rss_high)** | 2143.773 | 27.172 | **2170.945** | 11.384s | N/A | `runs/s04_sessions_whole/adapter/s04_sessions_whole/` |
| 5 | `.../Sessions.f18a2.test.tsx` | `s05_sessions_f18a2` | **BLOCKED(resource_rss_high)** | 2312.203 | 27.387 | **2339.590** | 12.090s | N/A | `runs/s05_sessions_f18a2/adapter/s05_sessions_f18a2/` |
| 6 | `.../Sessions.f18a3.test.tsx` | `s06_sessions_f18a3` | **BLOCKED(resource_rss_high)** | 2403.949 | 27.473 | **2431.422**（最大） | 11.898s | N/A | `runs/s06_sessions_f18a3/adapter/s06_sessions_f18a3/` |
| 7 | `.../Sessions.f18a5.test.tsx` | `s07_sessions_f18a5` | **BLOCKED(resource_rss_high)** | 1867.160 | 27.371 | **1894.531** | 10.926s | N/A | `runs/s07_sessions_f18a5/adapter/s07_sessions_f18a5/` |
| 8 | `.../Sessions.f21w6.test.tsx` | `s08_sessions_f21w6` | **BLOCKED(resource_rss_high)** | 2361.043 | 27.328 | **2388.371** | 11.906s | N/A | `runs/s08_sessions_f21w6/adapter/s08_sessions_f21w6/` |
| 9 | `.../Sessions.f20b3delegationArea.test.tsx` | `s09_sessions_f20b3` | **BLOCKED(resource_rss_high)** | 2379.480 | 27.203 | **2406.683** | 11.266s | N/A | `runs/s09_sessions_f20b3/adapter/s09_sessions_f20b3/` |
| 10 | `.../Sessions.r14e.test.tsx` | `s10_sessions_r14e` | **BLOCKED(resource_rss_high)** | 1792.805 | 27.320 | **1820.125**（最小） | 11.453s | N/A | `runs/s10_sessions_r14e/adapter/s10_sessions_r14e/` |

- 10/10 片 `wall_trigger=resource`、`orphans=[]`、九件套齐（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`）。
- 10/10 片**无 `work/vitest.json`** ⇒ **未进入任何用例执行**，无 passed/failed 计数、无失败断言原文。
- 与 1600 轮的对照（同一 runner、同一文件、同一墙）：拦截时点自 `≈4.1s` 后移至 `≈11.4s`，峰值由 1605.5–1779.9MB 升到 1820.1–2431.4MB —— **门限放宽使观测覆盖到更晚的启动阶段，早期读数偏低**。

## 4. 覆盖汇总

- **`covered_files / total_files = 0 / 10`**。
- **PASS 清单：无（0）**。
- **FAIL 清单：无（0）**（未进入用例执行，故无断言失败）。
- **BLOCKED 清单（10/10）**：`s01_r3_whole`、`s02_usechildsessions`、`s03_usedelegatedsessions`、`s04_sessions_whole`、`s05_sessions_f18a2`、`s06_sessions_f18a3`、`s07_sessions_f18a5`、`s08_sessions_f21w6`、`s09_sessions_f20b3`、`s10_sessions_r14e`。
- **未跑清单：无（0）**；10 个分母文件均跑过文件级分片。
- **失败用例清单：空**（**未进入用例执行**；非「全绿」）。
- 聚合证据：`coverage_summary.json`（含逐片 total/limit/avail/orphans/九件套/`vitest_report_present=false`）。

## 5. `U-23` 状态

**`U-23` = `仍 BLOCKED`**（非「部分」、非「已解除」）。

- 10/10 分片在 **1800** 门下仍 `BLOCKED(resource_rss_high)`；采样总峰值 **1820.125–2431.422MB**，全部 >1800。
- 最小片（`s10_sessions_r14e`）总峰值 **1820.125MB**（child 1792.805 + adapter 27.320），超门 **20.125MB**；最大片（`s06_sessions_f18a3`）超门 **631.422MB**。
- 结论：**1800 仍未覆盖 renderer-browser 启动底座**；按授权**停片、未重试、未降墙**，未改判据。下一档授权（如 ≥2560）应由 PL/人类裁决，本叶不自行提升。

## 6. 器械自检 / 红先证（actual run；F40 唯一入口）

| # | 检查 | 脚本 | 参数 | 实际结果 | 证据 |
|---|---|---|---|---|---|
| ① | **资源门能红** | `probes/probe_hold_exit0.py` | `--rss-limit-mb 1` | **`BLOCKED(resource_rss_high)`**（exit 1；total 36.215 > 1） | `selfcheck/sc_resource_red/` |
| ② | **资源门能绿（同脚本反向）** | 同上 | `--rss-limit-mb 1024` | **`PASS`**（exit 0；total 46.805 < 1024） | `selfcheck/sc_resource_green/` |
| ③ | **失败不误记 PASS** | `probes/probe_exit7.py` | `--rss-limit-mb 1024` | **`FAIL` / `nonzero_exit:7`**（exit_code=7；adapter exit 1） | `selfcheck/sc_fail_mapping/` |
| ④ | **1800 实测证明（未用 2048）** | 10 片 `resources.json` | `--rss-limit-mb 1800` | **`rss_limit_mb = 1800.0`（10/10）**；`coverage_summary.json.config.rss_limit_mb_values_observed = [1800.0]` | `runs/<shard>/adapter/<shard>/resources.json` |

- ①/②：**同脚本、仅阈值不同** ⇒ 资源门有区分力（非恒红/恒绿）。
- ③：非零退出映射 `FAIL`，**未**被误记为 `PASS`。
- ④：配置层 **1800.0** 与观测层峰值独立记录；因峰值均 >1800，"未超 1800"**不成立**，成立的是「门限=1800、未用 2048、因 total>1800 被拦」。
- 四 case 九件套齐、`orphans=[]`；汇总见 `coverage_summary.json` 与各 `result.json`。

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
- **未重试、未降墙、未用 2048、未用 Node 替代 browser、未跑 N=200**。
- **BLOCKED / FAIL 不得写 PASS**；**不以 Node/静态证据替代 browser 绿**。
- **F701-a 未闭合；R14 未跑。**
- 共享 `4096/8770/23333` 未触碰；清理仅按适配器记录的本 PID 树（`taskkill /PID /T /F`）；`orphans=[]`，运行后无残留 chromium/electron 进程。

## 10. 证据索引

- 覆盖聚合：`coverage_summary.json`；文件复核：`file_recheck.json`；聚合脚本：`summarize_shards_1800.py`。
- 逐片九件套：`runs/<shard>/adapter/<shard>/`（10 片，路径见 §3）。
- 器械自检：`selfcheck/sc_resource_red/`、`selfcheck/sc_resource_green/`、`selfcheck/sc_fail_mapping/`。
- runner / probes：本目录逐字复制自 `browser_shards_20261116/`（MD5 一致，见 §1）。
- 锚点回填：`.eureka/specs/F701-a/subs/F701-a-IS/tasks.md` §二十二、`checklist.md` §二十二（append-only）。
