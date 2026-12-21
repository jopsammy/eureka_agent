# F701-a-IS · N 浏览器 runner off-heap 修复叶（无 live）报告 — 2026-11-16

> 叶：N 浏览器 runner off-heap 修复叶（无 live）→ 向 F701-a-PL 汇报。
> 召回（每个节点显式）：**G0-zero-mask-meta-discipline-ritual（Zero/lelouch）** → **popper-sword** → **popper-sword-coding**。
> 写面：`test_reports/f701a/is/n_fix/runner_r2_20261116/**`；`.eureka/specs/F701-a/subs/F701-a-IS/{tasks,checklist}.md`（append）。
> 唯一入口：`python test_reports/_harness/test_entry_adapter.py`；时间墙 `case 120 / whole 300 / step 30 / stall 30`；
> 资源门 **`--rss-limit-mb 1800 --approval-ref human-20261116-f701a-n-browser-1800`**（**未用 2048、未降墙、未改判据**）。

## 0. 结论（一句话）

- **re-optimize 反复失效的机制已查清并实测坐实**：vitest 把 `renderer-browser` 的 dep 缓存固定为唯一目录 `cherry-studio-v1.9/node_modules/.vite/vitest/<sha1('renderer-browser')>=6ef37589…/deps`；任何一次 `optimizeDeps` 配置不同的 run（上一轮候选矩阵）都会把 `configHash` 改写；native 配置下一次 run 读到不匹配即 **`rm -rf deps` 并全量重优化**；而**被 1800 门在 ~6s 打断的 run 永远不会 commit**，只留 `deps_temp_*` 孤儿 ⇒ **自我强化的冷缓存死循环**。实测：`deps_temp` **56 → 57 → 58**（2 次 run 各 +1），`deps/_metadata.json` 从「存在但 configHash=775e83ed（异配置）」变为**不存在**，且首跑 stdout 逐字出现 `[vite] (client) Re-optimizing dependencies because vite config has changed`。
- **一次性暖缓存（build 步）在 1800 门下不可完成**：预跑峰值 **child 2416.4 / total 2443.9MB**（t=6.39s 仍在上冲）。按任务纪律**先停**，未用更高上限跑任何正式测试。
- **1 片自检（s10）**：`BLOCKED(resource_rss_high)`，total **1818.3MB**；**无 `vitest.json`、未进入用例执行**（`passed/failed` 不存在，非 0 也叫不出），语义项（`react-is`/`aria-query`/`shallowequal`）**当前不可判定**。
- **判 `BLOCKED(runner_capacity)`**；`U-23` = `仍 BLOCKED`；**`U-32` 由「1800/2048 可能均不足」升级为「2048 亦不足（已实测冷优化下界 2443.9MB）」**。
- **未扩 10 片**（1 片未过，且 build 步超门）；**N 修正 = 未闭合**；**IS 子支线 = 未闭合**。

## 1. 目标 1：`deps_temp_*` / `Re-optimizing … vite config has changed` 反复失效的机制（file:line + 实测）

### 1.1 缓存目录位置与写法（静态，file:line）

| 环节 | 位置 | 事实 |
|---|---|---|
| 缓存根 = `.vite/vitest/<sha1(projectName)>` | `cherry-studio-v1.9/node_modules/vitest/dist/chunks/cli-api.BkDphVBG.js:5385-5387` | `resolveCacheDir(root, dir, projectName) = resolve(root, dir \|\| 'node_modules/.vite', 'vitest', sha1(projectName))` |
| 实际落位（按 project 名） | 同文件 `:6641` | `viteConfig.cacheDir = resolveCacheDir(..., label)`，label = `test.name` |
| sha1 对照（实测算出） | — | sha1(`'renderer-browser'`) = **`6ef375893d59a022b230d9df3d7d993f036ea8c9`**（磁盘上唯一有 deps 的目录）；sha1(`''`)=`da39a3ee…` |
| deps 正式目录 / 处理目录 | `vite/dist/node/chunks/node.js:31280-31287` | `depsCacheDir = <cacheDir>/deps`；`processingCacheDir = <cacheDir>/deps_temp_<hash(pid:now:rand)>` |
| 命中判定 | `node.js:30984-30985` | `lockfileHash` 变 → 「lockfile has changed」；否则 `configHash` 变 → **「Re-optimizing dependencies because vite config has changed」** |
| 失效动作 | `node.js:30992-30995` | 直接 **`fsp.rm(depsCacheDir, {recursive,force})`** —— 连旧 deps 一并删掉 |
| configHash 组成 | `node.js:31479-31507` | `define / root / resolve / assetsInclude / plugins(names) / optimizeDeps(include±exclude±rolldownOptions) / optimizeDepsPluginNames`（去插件函数体） |
| commit 协议 | `node.js:31061-31090` | `commit()`：写 `_metadata.json` → 旧 `deps` rename 成 **另一个** `deps_temp_*` → `deps_temp_<本次>` rename 成 `deps` → 删旧 temp |
| **孤儿根因** | `node.js:31046-31057` | `cleanUp()` 里 `fs.rmSync(processingCacheDir)` **只在 `cancel()` 时执行**；进程被 `taskkill /T /F` 杀掉时既不 commit 也不 cancel ⇒ `deps_temp_*` 永久残留 |

### 1.2 为什么「每次 run 都重新构建」（配置层成因，file:line）

| 环节 | 位置 | 事实 |
|---|---|---|
| web 优化器默认开启 | `cli-api.BkDphVBG.js:5743`（另 `coverage.DL5VHqXY.js:3644-3648`） | `optimizer.web.enabled ??= true` |
| **`noDiscovery` 被 vitest 硬编码** | `cli-api.BkDphVBG.js:6528-6560` | `newConfig.optimizeDeps = { ...viteOptions, ...testOptions, noDiscovery: true, entries: [], exclude, include }` —— 浏览器侧**不做入口爬取**，成本 = `include` 清单本身 |
| exclude 硬编码 | 同处 `:6542-6551` | `exclude = ['vitest','react','vue', …exclude, …*jsx-runtime]` |
| 生效点 | 同文件 `:6636-6644` | `viteConfig.optimizeDeps = webOptimizer.optimizeDeps`（**整体替换**，再叠加 cacheDir） |
| 项目 include 清单（13 项） | `cherry-studio-v1.9/vitest.config.ts:122-148` | jest-dom/vitest、jest-styled-components/serializer、**monaco-editor/editor/editor.api.js**、react、react-dom、react-dom/client、@testing-library/react、framer-motion、i18next、react-i18next、uuid、axios、react-infinite-scroll-component |
| browser project | `vitest.config.ts:149-157` | `name:'renderer-browser'`、`provider:'playwright'`、`headless:true`、`instances:[{browser:'chromium'}]`、**无 launchOptions** |
| 未用的降内存旋钮 | `node.js:31218-31225` | `bundle.write({ ...rolldownOptions.output, format:'esm', **sourcemap: true**, dir: processingCacheDir })` —— `sourcemap` 在展开之后硬置 true，**config 无法关掉**（所以「关 sourcemap 省内存」这条路在本版本不成立） |

⇒ 三个叠加事实：
1. **缓存目录全局唯一**（按 project 名 sha1），多支线/多实验共用；
2. **任何 optimizeDeps 变更都会改写 configHash**，下一跑即 `rm deps`；
3. **1800 门在优化完成前就杀进程**，于是永远 commit 不了 —— 既删掉了「别人的缓存」，也留不下「自己的缓存」。

### 1.3 实测（actual run，本轮）

**run A（预热 build case）**：`runs/prewarm_r3/`，native 配置（**不传 `--config`**，即用仓库 `vitest.config.ts`），目标 `src/renderer/src/services/subagent/__tests__/R3TruncationOrphan.r3.test.ts`（曾于 2026-11-15 PASS 698MB 的最轻文件）。

- 结果：`BLOCKED(resource_rss_high)`；wall 6.948s；**child 2416.395MB / adapter 27.469MB / total 2443.864MB**；`rss_limit_mb=1800.0`；`orphans=[]`。
- **逐字日志**（`runs/prewarm_r3/work/stdout.log`）：
  ```
  [vite] (client) Re-optimizing dependencies because vite config has changed
  ```
- 说明：**连最轻文件都触发全量重优化** ⇒ 成本与测试文件无关（因为 `noDiscovery:true`，见 §1.2），**由 include 清单决定**。

**run B（1 片正式候选）**：`runs/s10_native/`，native 配置，目标 `src/renderer/src/pages/agents/components/__tests__/Sessions.r14e.test.tsx`（最轻 N 片）。

- 结果：`BLOCKED(resource_rss_high)`；wall 6.852s；**child 1791.207 / adapter 27.102 / total 1818.309MB**；无 `vitest.json`。

**缓存目录前后盘点**（`cache_inventory.py`，逐目录 file/temp/metadata）：

| 时点 | `deps` 存在 | `deps_temp_*` 数 | `_metadata.json` | configHash |
|---|---|---|---|---|
| before（本轮起点） | **true**（50 文件） | **56** | **present** | `775e83ed`（= 上一轮候选配置留下的**异配置**缓存） |
| after prewarm_r3 | **false** | **57** | **absent** | — |
| after s10_native | **false** | **58** | **absent** | — |

⇒ 两次 run 各留 1 个孤儿、且把唯一 deps 目录删掉；**从第二次 run 起已无任何可复用缓存**，这就是「每次 run 都重新构建」的直接证据。

> 对比参考（非本轮实测）：`runner_20261116/report.md §2` 记录的 2026-11-15 15:07 browser PASS（24/24, wall 3.53s, 峰值 698MB）＝**暖缓存形态**。本轮的 2443.9MB 是**冷优化形态**。

**方差提示（方法学）**：同一 native 配置在不同轮次观测到 1791 / 1818 / 2099.9 / 2416.4MB，差异来自「门在抬升段上的哪个采样点截断」——因此**上一轮候选矩阵的单跑对比（2095 vs 2221 等）不可作为强弱判据**；本轮不据此重下结论，只登记该口径风险。

## 2. 目标 2：一次性暖缓存（同一装置内）

### 2.1 设计

1. **同一装置**：同一个 `run_browser_shard.py`、同一个 `cherry-studio-v1.9` cwd、native `vitest.config.ts`、同一个 cacheDir（sha1('renderer-browser')）。
2. **预热步 = 独立 build case**（本轮已执行、已如实记录 RSS，见 §1.3 run A）。
3. **正式 run 仍 1800**（不得 2048）——**但本轮未进入正式跑**，因为 build 步先超门。

### 2.2 实测结论：build 步 >1800 ⇒ 按纪律停手

- build 步 total **2443.864MB > 1800**（t=6.39s 采样仍在上升，**非平台期**）。
- 因此**真实需求下界 = 2443.9MB，上界当前不可判定**（未被允许跑到 commit）。
- **未申请、未使用任何更高上限**；**未用 2048 跑正式测试**；未偷偷提墙。
- 需要 PL/人类裁决项：**仅给「预热/构建步」一个更高上限**（建议一次性 ≥4096MB，且该步不计入 browser 覆盖率证据），正式 10 片仍 1800。

### 2.3 暖缓存之后是否一定够（诚实的残余风险）

- 已知暖缓存形态峰值 ~698MB（最轻文件）；但 **s10 这类重文件在暖缓存下的峰值没有任何实测**。
- 若做授权 build 步，建议先验：`prewarm` → `s10`（1800）→ 若 s10 仍 >1800，则说明**重文件的源码 transform 侧**（浏览器按需请求整条 `Sessions.tsx` 图）另有峰值，暖缓存不足以覆盖 —— 这必须在扩 10 片前判明，不得默认成立。

## 3. 目标 3：1 片自检（s10，最轻片）

| 判据 | 结果 | 证据 |
|---|---|---|
| ① total < 1800 | **不成立**：total **1818.309MB**（child 1791.207 + adapter 27.102） | `runs/s10_native/adapter/s10_native/resources.json` |
| ② 语义完整（`react-is`/`aria-query`/`shallowequal` 等 export 正常；`passed>0`） | **当前不可判定**：未进入用例执行，无任何 import/export 观测面 | 无 `work/vitest.json`；`work/stdout.log` 空；`work/stderr.log` 仅 vite 弃用/警告 4 行 |
| ③ 进入用例执行（有 `vitest.json`） | **否**：`work/vitest.json` 不存在 | 同上 |

- 与上一轮 1800 分片一致性：同门、同 runner、同文件 → `BLOCKED(resource_rss_high)`（上轮 1820.1MB / 本轮 1818.3MB，同量级）。
- **不写 PASS、不写产品红/绿**：本片是 runner 容量事实，不是用例结论。

## 4. 目标 4：判 `BLOCKED(runner_capacity)` + 3 个可执行策略

**未扩 10 片**（1 片未过 + build 步超门）。三策略（按推荐序）：

### 策略 1（首选）· 授权一次性暖缓存 + 缓存写面隔离

- **做法**：① 人类批「仅构建步」上限（≥4096MB，单次，不计证据）；② 用 native 配置跑一次 `prewarm`（最轻文件即可，成本与文件无关，见 §1.2）直到 `deps/_metadata.json` 落盘；③ **立即校验** `_metadata.json.configHash` 与随后正式 run 的 `configHash` 一致（用 `DEBUG=vite:deps` 或前后 `deps` mtime 判「Hash is consistent. Skipping.」）；④ 正式 10 片回到 **1800**。
- **同时要修的防复发项（技术上必做，否则暖缓存留不住）**：给**任何实验/候选** run 指定**独立 `cacheDir`**（`test.cache.dir` 或项目 `cacheDir`，如 `.vite/vitest/exp-<label>`），使候选配置**不再污染** canonical `renderer-browser` 缓存；并把 `deps_temp_*` 清理纳入收尾（只删自己 label 目录下的 temp，禁全局删）。
- **残余风险**：重文件在暖缓存下的峰值未实测（§2.3）。

### 策略 2 · 独立 Chromium/Playwright 通道 + 预构建 dep cache

- **做法**：绕开 vitest 的 client/ssr 双 server 优化器，自建 browser harness（真实 Chromium、`connect`/`launch` 直连），dep 产物用一次离线 rolldown 构建产出后**只读挂载**；断言与 `Sessions*.test.tsx` 现有语义一一对应。
- **优点**：优化器内存不再进测试进程；**缺点**：等于重建一层 runner，需把 `vi.mock`/alias/setup 语义复刻，工作量大且易出「自审自己的 harness」。
- **不违反**：仍真实 Chromium，未用 Node 替代。

### 策略 3 · 分层：纯逻辑迁 Node，UI/布局留 browser

- **做法**：把 N-surface 文件拆成「不依赖真实布局/浏览器语义」的纯逻辑断言（可在 `main`/`shared` 项目跑，零浏览器内存）与「必须真实 Chromium」的 UI 断言（保留 browser）。
- **约束**：**Node 证据不得替代 browser 证据**；迁移必须逐文件判定，迁移后 browser 分母同步收缩并留痕（不得靠缩分母变绿）。
- **预期**：N-surface 里 `Sessions*.test.tsx` 多数依赖真实布局/样式，可迁比例有限。

## 5. `U-23` / `U-32` 状态

| 项 | 状态 | 依据 |
|---|---|---|
| **`U-23`** | **`仍 BLOCKED`** | native s10 total 1818.3MB > 1800；build 步 2443.9MB > 1800；无 browser 用例证据 |
| **`U-32`** | **升级：`2048 亦不足`（已证）** | 冷优化 build 步实测 **2443.864MB**（t=6.39s 仍上冲）⇒ 2048 也过不了；真实需求上界 `当前不可判定` |
| N 修正 | **`未闭合`** | 无 browser 绿；Node/静态仅旁证 |
| IS 子支线 | **`未闭合`** | — |

## 6. task_id 链

- 本叶自身 `task_id`：**`当前不可判定`**（由拉起方 F701-a-PL 从 task 工具结果逐字捕获并登记；本叶不可见）。
- 本叶**未向下拉起任何子代理** ⇒ 无下级 `task_id` 链。
- 上游链（PL 台账登记，非本叶捕获）：`N-RUNNER`（上一轮）= `ses_e1e23e15effeBAELHmrxHixYEs`；`N-1800` 分片 = `ses_e1e3f8a39ffebFtKkyKIdyq2lV`。

## 7. 三值

| 项 | 三值 |
|---|---|
| **N 修正** | **`未闭合`** |
| **`U-23`** | **`仍 BLOCKED`** |
| **IS 子支线** | **`未闭合`** |

## 8. 器械自检 / 红先证（本轮 fresh，F40 唯一入口）

| # | 检查 | 参数 | 实际结果 | 证据 |
|---|---|---|---|---|
| ① | 资源门能红 | `probes/probe_hold_exit0.py`，`--rss-limit-mb 1` | **`BLOCKED(resource_rss_high)`**（total≈36MB > 1；exit 1） | `selfcheck/sc_resource_red/` |
| ② | 资源门能绿（同脚本反向） | 同上，`--rss-limit-mb 1024` | **`PASS`**（natural exit rc=0；3.116s） | `selfcheck/sc_resource_green/` |
| ③ | 失败不误记 PASS | `probes/probe_exit7.py`，`--rss-limit-mb 1024` | **`FAIL`**（natural exit rc=7 → exit_code=1） | `selfcheck/sc_fail_mapping/` |
| ④ | 门限值未被偷换 | 两次 browser run 的 `resources.json` | `rss_limit_mb=1800.0`（2/2），**无 2048** | `runs/prewarm_r3/…`、`runs/s10_native/…` |
| ⑤ | 观测动作真实发生 | 预热 stdout 命中 `Re-optimizing … vite config has changed`；`deps_temp` 56→58；`deps` 由存在变不存在 | 成立（非「0 命中报缺陷」） | §1.3 表 + `runs/prewarm_r3/work/stdout.log` |

- ①/② 同脚本仅阈值不同 ⇒ 资源门有区分力；③ 非零退出未被误记 PASS。
- 所有 run `orphans=[]`；运行后无残留 chromium/node（仅 4 个 0.1MB 常驻 node，非本叶拉起）。

## 9. 边界声明（明确）

- **未起 live；未改产品 / 契约 / public / `.anchors` / current-note / 主锚；未改仓库 `vitest.config.ts`；未改判据；未降墙；未用 2048 跑正式测试；未用 Node 替代 browser；未跑 N=200；未跑 R14。**
- **F701-a 未闭合**；**BLOCKED 不得写 PASS**。
- 共享 `4096(26108)/8770(13364)/23333(27940)` **未触碰**；未起 dev；清理仅按适配器记录的自身 PID 树（`taskkill /PID /T /F`）。
- **副作用如实登记**：本轮两次 native run 使 `cherry-studio-v1.9/node_modules/.vite/vitest/6ef37589…/deps` 从「异配置缓存（configHash=775e83ed）」变为**不存在**、并新增 2 个 `deps_temp_*`。这是**构建缓存状态**变化（非产品/契约/源码变更）；对 native 配置而言该缓存本来就不可复用（configHash 不匹配）。后续任何 browser run 会再次冷优化（同 §1 循环），**直到策略 1 授权 build 步为止**。
- 仅写入：本目录 + `.eureka/specs/F701-a/subs/F701-a-IS/{tasks,checklist}.md`（append）。

## 10. 证据索引

| 内容 | 路径 |
|---|---|
| 报告 | 本文件 |
| runner（逐字复制，MD5 `464F3F26780C9E683877879B0AC3B5F3` 与 `browser_1800_20261116/run_browser_shard.py` 一致） | `run_browser_shard.py` |
| 缓存盘点工具 / 快照 | `cache_inventory.py`、`cache_before.json`、`cache_after.json` |
| 预热 build case 九件套 | `runs/prewarm_r3/adapter/prewarm_r3/{result,time_wall,preflight,cmd,stdout,stderr,progress,resources,orphans}.json` + `runs/prewarm_r3/work/*` |
| 1 片自检九件套 | `runs/s10_native/adapter/s10_native/…` + `runs/s10_native/work/*` |
| 器械自检 | `selfcheck/{sc_resource_red,sc_resource_green,sc_fail_mapping}/` |
| 机制佐证（跨轮） | `../runner_20261116/report.md §2`（off-heap 归因、2026-11-15 暖缓存 698MB 对照） |
| 锚点回填 | `.eureka/specs/F701-a/subs/F701-a-IS/tasks.md §二十四`、`checklist.md §二十四`（append-only） |
