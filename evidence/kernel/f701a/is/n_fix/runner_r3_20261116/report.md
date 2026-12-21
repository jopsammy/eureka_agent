# F701-a-IS · N 浏览器 prewarm（build-only 4096）验证叶（无 live）报告 · 2026-11-16

> 叶：N 浏览器 prewarm（build-only 4096）验证叶（无 live）→ 向 F701-a-PL 汇报。
> 召回（每节点显式）：**G0-zero-mask-meta-discipline-ritual（Zero/lelouch）** → **popper-sword** → **popper-sword-coding**。
> 写面：`test_reports/f701a/is/n_fix/runner_r3_20261116/**`；`.eureka/specs/F701-a/subs/F701-a-IS/{tasks,checklist}.md`（append）。
> 唯一入口：`python test_reports/_harness/test_entry_adapter.py`；时间墙 `case 120 / whole 300 / step 30 / stall 30`。
> 资源门：**预热/初始化步 `--rss-limit-mb 4096 --approval-ref human-20261116-f701a-n-prewarm-4096`**；**正式用例分片 `--rss-limit-mb 1800 --approval-ref human-20261116-f701a-n-browser-1800`**（未用 2048、未降墙、未改判据）。

## 0. 结论（一句话）

- **一次 4096 的 build-only 预热即把「自我强化冷循环」打断并稳定住**：`deps/_metadata.json` commit（configHash `232579dc`，185 优化条目 / 1305 文件 / 140.3MB），峰值 **total 2537.8MB**、wall **10.61s**；**同配置二次初始化 3.23s 且 `_metadata.json` sha256 逐字不变、deps 文件数不变、无 re-optimize 标记** → 暖缓存被真正保住。
- **s10 正式片在 1800 门内 PASS**：total **915.0MB**、wall 5.17s、**2/2 passed / 0 failed**、语义清洁。
- **其余 9 片全部 PASS**：**10/10 片 PASS，88/88 用例通过，0 failed**；逐片 total 峰值 **696.1–919.8MB**（远低于 1800）；**10/10 语义清洁**（无 `react-is`/`aria-query`/`shallowequal` 等 export 缺失）。
- **隔离 cacheDir 生效且无污染**：全部 12 次运行只写本证据目录 cache；canonical `node_modules/.vite/vitest/6ef37589…` 前后逐项一致（`deps` 仍不存在、既有 58 个 `deps_temp_*` 未动），非 vitest 的 `node_modules/.vite/deps` 6269 文件 / 150.6MB 未动；本次隔离目录 `deps_temp` 前后均 0。
- **额外决定性证据（cacheDir 独立性）**：另起一个「仅 cacheDir 不同」的隔离目录冷预热，得到**同一 configHash `232579dc` / 同一 hash `94c8354f`** → **cacheDir 不进 configHash**，故「隔离目录预热」对仓库 native 配置同样有效（可直接迁移为 canonical 预热）。
- **`U-23` = 已闭合（runner 容量 + 语义面）**；**`U-32` = 已闭合（口径澄清：冷 build 步需 ~2.5GB，正式片 1800 足够）**。**N 修正 = 已闭合（本叶证据面）**；**IS 子支线 = 未闭合**（F701-a 未闭合、live/R14 未跑）。
- **未起 live；未改产品/契约/public/.anchors/current-note/主锚；未改仓库 `vitest.config.ts`；未用 2048 跑用例；未用 Node 替代 browser；F701-a 未闭合；R14 未跑。**

## 1. 目标 1：隔离 cacheDir + 一次性预热（build-only，4096）

### 1.1 装置

| 项 | 值 |
|---|---|
| 装置 | `prewarm_isolated.py`（collect-only 过滤器 `-t __f701a_prewarm_never_matches__ --passWithNoTests`；oracle = `oracle_prewarm.build_ok/stable_ok`） |
| 配置 | `vitest.isolated.config.ts`：import 仓库 native `cherry-studio-v1.9/vitest.config.ts`，**逐字沿用** projects/plugins/resolve/optimizeDeps/include，**仅在每个 project 的 `test.cache.dir` 改到隔离目录**（`cli-api.BkDphVBG.js:6641`；cacheDir 不进 configHash，见 §2.3） |
| 隔离 cacheDir | `test_reports/f701a/is/n_fix/runner_r3_20261116/cache` → 实际 project cache = `<...>/cache/vitest/6ef37589…/` |
| cwd | `cherry-studio-v1.9`（同装置、同 include 清单：`vitest.config.ts:96-148`，13 项） |
| 命令 | `python test_reports/_harness/test_entry_adapter.py --script …/prewarm_isolated.py --script-arg --mode build … --rss-limit-mb 4096 --approval-ref human-20261116-f701a-n-prewarm-4096 --approved-overrun` |

### 1.2 实测（`runs/prewarm_build/`）

| 判据 | 结果 |
|---|---|
| 适配器状态 | **PASS**，`exit_code=0`，`wall_trigger=natural_exit`，`wall_actual=10.611s` |
| **peak RSS** | **child 2510.316MB / adapter 27.520MB / total 2537.836MB**（≤4096；avail before 9773.5 → min 7356.0，floor 6144 未触） |
| `_metadata.json` | **生成**：sha256 `193c3ca2…0179ff`，mtime `2026-11-16T02:52:19Z`，**configHash `232579dc`**，hash `94c8354f`，browserHash `b4510f6d`，**optimized 185 / chunks 507** |
| `deps` 目录 | **生成**：1305 文件 / 140,296,433 B（此前 `exists=false`） |
| `deps_temp_*` | **before 0 / after 0**（本次预热干净 commit，无孤儿） |
| 是否跑了用例 | **否**：`-t` 过滤器把所有 27 个用例置 `skipped/pending`，`numPassed=0 / numFailed=0`（build-only 合规） |
| 残留清理 | `cleanup_isolated_temps.py` 定向只清本隔离目录：before 0 / removed 0 / after 0，`canonical_touched=false`（`deps_temp_cleanup.json`） |

> 诚实登记（器械缺陷 D-T2，已修复）：首个 build run 的 `--outputFile` 为相对路径，vitest 以 `cwd=cherry-studio-v1.9` 解析，把 `vitest.json` 写到了 `cherry-studio-v1.9/test_reports/…`。已读取其内容（27 total / 27 pending / 0 passed / 0 failed，确证未执行用例）后**删除该 stray 目录恢复 cherry 基线**，并把两个 runner 的 `--out` 改为绝对路径（后续 stable/9 片运行全部落在证据目录内，无复发）。

## 2. 目标 2：configHash 稳定性（二次初始化不 rm）

### 2.1 二次同配置启动（`runs/prewarm_stable/`）

| 判据 | 结果 |
|---|---|
| 适配器状态 | **PASS**，`exit_code=0`，`wall_actual=3.623s`（inner 3.23s；对比 build 10.33s ⇒ 无重建） |
| peak RSS | child 711.637 / adapter 27.445 / **total 739.082MB** |
| `_metadata.json` 是否被 rm | **否**：before/after 同时存在，**sha256 逐字相同**（`193c3ca2…`） |
| configHash 一致 | **是：`232579dc` → `232579dc`**；hash `94c8354f`、optimized 185 均不变 |
| deps 文件集 | **1305 → 1305**（未重建、未删） |
| re-optimize 标记 | **无**（stdout/stderr 均无 `Re-optimizing dependencies because vite config has changed`） |
| `deps_temp_*` | 0 → 0 |
| 用例执行 | 27 total / 27 pending / **0 passed / 0 failed**（仅初始化） |

### 2.2 结论

**同配置下 vitest 走「Hash is consistent / 复用」路径，不再 `rm -rf deps`**。上一轮「每跑必冷」的自我强化循环被切断的关键条件（cacheDir 稳定 + 允许 build 步跑完 commit）已同时满足。

### 2.3 决定性补充：cacheDir 不进 configHash（`runs/probe_confighash_native/`）

- 装置：`vitest.isolated.config.probe.ts`（与主配置**逐字相同**，仅 `CACHE_DIR` 指向 `cache_probe_native`），冷缓存 build-only，4096。
- 结果：**PASS**，wall 7.51s，child 2456.172 / adapter 27.520 / **total 2483.692MB**；**configHash `232579dc`、hash `94c8354f`、optimized 185、deps 1305 文件** — 与主隔离 cache **完全一致**。
- 推论（已实证）：`cacheDir` 不参与 configHash（源码 `node.js:31479-31507` 一致），因此**该预热产物对仓库 native `vitest.config.ts` 同样可复用**；迁移方式 = 预热时只改 `test.cache.dir`，跑时仍可走 native 配置。
- 探针 cache（140,296,601 B / 1306 文件）在取证后删除（证据保留在 `prewarm.json` 与本节）。

## 3. 目标 3：s10 正式片（1800）

| 判据 | 结果 | 证据 |
|---|---|---|
| 状态 | **PASS**（exit 0） | `runs/s10_sessions_r14e/adapter/s10_sessions_r14e/result.json` |
| **total RSS** | **915.0MB**（child 887.488 + adapter 27.492）≤1800 | 同上 `resources.json` |
| wall | **5.17s**（audit 5.04s） | `work/audit_step.json` |
| 进入用例执行 | **是**（`vitest.json` 存在，2 用例） | `work/vitest.json` |
| passed / failed | **2 / 0** | `work/audit_step.json` |
| **语义完整** | **清洁**：`react-is` / `aria-query` / `shallowequal` / `Named export … not found` / `SyntaxError` 全无命中 | `work/stdout.log` + `work/stderr.log` |
| 门限值 | `rss_limit_mb=1800.0`（非 2048） | `resources.json` |

## 4. s10 PASS 且 <1800 → 扩其余 9 片（每片 1800，各 1 次）

| 片 | 文件 | 状态 | total RSS | wall | passed/total | 语义 |
|---|---|---|---|---|---|---|
| s10 | `…/components/__tests__/Sessions.r14e.test.tsx` | **PASS** | 915.0MB | 5.17s | 2/2 | clean |
| s01 | `…/services/subagent/__tests__/R3TruncationOrphan.r3.test.ts` | **PASS** | 779.6MB | 3.62s | 27/27 | clean |
| s02 | `…/hooks/agents/__tests__/useChildSessions.test.tsx` | **PASS** | 849.4MB | 4.67s | 12/12 | clean |
| s03 | `…/hooks/agents/__tests__/useDelegatedSessions.test.tsx` | **PASS** | 696.1MB | 3.66s | 11/11 | clean |
| s04 | `…/components/__tests__/Sessions.test.tsx` | **PASS** | 919.8MB | 5.72s | 9/9 | clean |
| s05 | `…/components/__tests__/Sessions.f18a2.test.tsx` | **PASS** | 896.7MB | 5.17s | 6/6 | clean |
| s06 | `…/components/__tests__/Sessions.f18a3.test.tsx` | **PASS** | 903.2MB | 5.67s | 8/8 | clean |
| s07 | `…/components/__tests__/Sessions.f18a5.test.tsx` | **PASS** | 914.8MB | 5.19s | 5/5 | clean |
| s08 | `…/components/__tests__/Sessions.f21w6.test.tsx` | **PASS** | 919.6MB | 5.18s | 4/4 | clean |
| s09 | `…/components/__tests__/Sessions.f20b3delegationArea.test.tsx` | **PASS** | 903.1MB | 5.15s | 4/4 | clean |

**汇总**（`coverage_summary.json`）：`covered_files/total_files = 10/10`；`tests_passed/tests_total = 88/88`；`failed=0`；`semantic_clean_files = 10/10`；`total_rss_mb_max = 919.774`；`min = 696.141`；逐片 `rss_limit_mb=1800.0`；逐片 `orphans=[]`；逐片九件证据齐（9/9）。

> 口径提示（不可拿本轮做「单跑对比」）：冷 build 峰值本轮两次实测 2537.8 / 2483.7MB（采样点差异），差异来自采样相位；暖缓存片峰值集中在 696–920MB，量级稳定。

## 5. 目标 6：器械自检（本轮 fresh，F40 唯一入口）

| # | 检点 | 参数 | 实际结果 | 证据 |
|---|---|---|---|---|
| ① | 预热判据**能红**（红先证） | `probe_oracle_two_run.py`：12 个反事实 + 2 个正向 + 1 反事实断言 | **PASS**（13/13；反事实全 False、正向全 True、断言可抛） | `selfcheck/sc_oracle_two_run/` |
| ② | 资源门**能红** | `probe_hold_exit0.py`，`--rss-limit-mb 1` | **BLOCKED(resource_rss_high)**，exit 1 | `selfcheck/sc_resource_red/` |
| ③ | 资源门**能绿**（同脚本反向） | 同上，`--rss-limit-mb 1024` | **PASS**（rc=0，3.112s） | `selfcheck/sc_resource_green/` |
| ④ | 失败不误记 PASS | `probe_exit7.py`，`--rss-limit-mb 1024` | **FAIL**（rc=7） | `selfcheck/sc_fail_mapping/` |
| ⑤ | **实际 `rss_limit_mb`** | 预热/初始化/probe = **4096.0**；10 片 = **1800.0** | 逐份 `resources.json` 一致；**未出现 2048** | `runs/**/resources.json` |
| ⑥ | 资源门红/绿 | avail before 9773.5–10232.1；min 7356.0 | 全部 ≥6144（绿）；无 BLOCKED | `resources.json` |
| ⑦ | `orphans` | 13 次 case 全 `[]` | 无残留 chromium/node | `orphans.json` |
| ⑧ | 观测动作真实发生 | 首次 build 有 deps 从无到有 + metadata 落盘；稳定跑 metadata mtime 不变 | 成立（非「零命中报缺陷」） | §1.2 / §2.1 |

## 6. 目标 5：`U-23` / `U-32` 更新

| 项 | 状态 | 依据 |
|---|---|---|
| **`U-23`** | **`已闭合`（runner 容量 + 语义面）** | 10/10 片 PASS；88/88 用例；0 failed；语义清洁 10/10；峰值 919.8MB ≤1800；九件证据齐、`orphans=[]` |
| **`U-32`** | **`已闭合`（口径澄清）** | 真实需求分两段：**冷优化 build 步**峰值 **2537.8MB**（>2048，4096 内 10.6s 完成 commit）；**暖缓存正式片**峰值 **≤919.8MB**（1800 足够，2048 冗余） |
| **N 修正** | **`已闭合`（本叶证据面）** | browser 覆盖与语义均获真实证据；**残余**：未跑 live/人类活测、未跑 N=200、未跑 R14（不属本叶授权） |
| **IS 子支线** | **`未闭合`** | F701-a 未闭合；本叶仅闭合 runner/prewarm 证据面 |

## 7. task_id 链（逐字）

- 本叶自身 `task_id`：**`当前不可判定`**（由拉起方 F701-a-PL 从 task 工具结果逐字捕获并登记；本叶不可见）。
- 本叶**未向下拉起任何子代理** → 无下级 `task_id` 链。
- 上游链（PL 台账登记、非本叶捕获）：`N-RUNNER`（上一轮）= `ses_e1e23e15effeBAELHmrxHixYEs`；`N-1800` 分片 = `ses_e1e3f8a39ffebFtKkyKIdyq2lV`。

## 8. 三值

| 项 | 三值 |
|---|---|
| **N 修正** | **`已闭合`（本叶证据面；live/R14 不在授权内）** |
| **`U-23`** | **`已闭合`** |
| **`U-32`** | **`已闭合`** |
| **IS 子支线** | **`未闭合`** |

## 9. 边界声明（明确）

- **未起 live；未改产品/契约/public/.anchors/current-note/主锚；未改仓库 `cherry-studio-v1.9/vitest.config.ts`（mtime 仍 2026-11-09 21:41:45）；未改任何判据/未降墙；未用 2048 跑用例；未用 Node 替代 browser；未跑 N=200；未跑 R14；F701-a 未闭合。**
- 共享 `4096(26108)/8770(13364)/23333(27940)` **未触碰**；未起 dev；清理仅按适配器记录的自身 PID 树。
- **未删/未改 canonical 缓存**：`node_modules/.vite/vitest/6ef37589…` 前=后（deps 不存在、既有 58 个 `deps_temp_*` 未动）——那 58 个不是本叶产物，按纪律**不代为清理**；非 vitest 的 `node_modules/.vite/deps`（6269 文件 / 150,622,597 B）前=后。
- **副作用如实登记**：① 首个 build run 的相对 `--outputFile` 曾在 `cherry-studio-v1.9/test_reports/…` 生成 1 个 `vitest.json`（已读取取证后删除，cherry 基线恢复；两 runner 已改为绝对输出路径）；② `vitest.isolated.config.probe.ts` 首版由 PowerShell 文本改写导致 UTF-8 注释行吞掉 `import base`（`base is not defined`，D-T2 器械缺陷），改用 UTF-8 正确写入后复跑通过；③ 探针 cache 140MB 取证后删除。
- 仅写入：`test_reports/f701a/is/n_fix/runner_r3_20261116/**` + `.eureka/specs/F701-a/subs/F701-a-IS/{tasks,checklist}.md`（append）。

## 10. 证据索引

| 内容 | 路径 |
|---|---|
| 报告 | 本文件 |
| 预热/初始化 runner + 判据 | `prewarm_isolated.py`、`oracle_prewarm.py`、`vitest.isolated.config.ts` |
| 分片 runner（与原 1800 runner 语义一致，+`--config`/`--label`/绝对输出） | `run_browser_shard_iso.py` |
| 缓存盘点 / 收尾 | `cache_inventory.py`、`cleanup_isolated_temps.py`、`cache_before.json`、`cache_after_prewarm.json`、`cache_after_all.json`、`deps_temp_cleanup.json`、`deps_temp_cleanup_probe.json` |
| 聚合 | `summarize_shards.py`、`coverage_summary.json` |
| 预热 build 九件 | `runs/prewarm_build/adapter/prewarm_build/*` + `runs/prewarm_build/work/{prewarm.json,stdout.log,stderr.log}` |
| 二次初始化九件 | `runs/prewarm_stable/adapter/prewarm_stable/*` + `runs/prewarm_stable/work/*` |
| cacheDir 独立性探针 | `runs/probe_confighash_native/*`、`vitest.isolated.config.probe.ts` |
| 10 片九件 + work | `runs/s01…s10/*` |
| 器械自检 | `selfcheck/{sc_oracle_two_run,sc_resource_red,sc_resource_green,sc_fail_mapping}/` |
| 判据红先证复算 | `python test_reports/f701a/is/n_fix/runner_r3_20261116/probes/probe_oracle_two_run.py` |
| 锚点回填 | `.eureka/specs/F701-a/subs/F701-a-IS/tasks.md §二十五`、`checklist.md §二十五`（append-only） |
