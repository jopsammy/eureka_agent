# F701-a-IS · N 浏览器分片验证叶（无 live）报告 — 2026-11-16

> 叶：N 浏览器分片验证叶（无 live）→ 向 F701-a-PL 汇报。
> 召回（每节点显式）：**G0-zero-mask-meta-discipline-ritual（Zero/lelouch）** → **popper-sword** → **popper-sword-coding**。
> 写面：`test_reports/f701a/is/n_fix/browser_shards_20261116/**`；`.eureka/specs/F701-a/subs/F701-a-IS/{tasks,checklist}.md`（append）。
> 唯一入口：`python test_reports/_harness/test_entry_adapter.py`；时间墙 `case 120 / whole 300 / step 30 / stall 30`；资源门 **`--rss-limit-mb 1536`（未 >1536）**。

## 0. 结论（一句话）

- **覆盖分母 10 个 N-surface browser 文件，全部 `BLOCKED(resource_rss_high)`；`covered_files/total_files = 0/10`**。
- 即使收窄到**单个测试用例**（`-t`）仍 `BLOCKED`：最小 child 峰值 **1537.484MB**（>1536，仅超 1.484MB），说明本轮瓶颈是 **renderer-browser 启动底座**而非用例规模。
- **`U-23` = `仍 BLOCKED`**；不写产品红/绿；**不得以 Node/静态证据替代 browser 绿**。
- 器械自检（资源门能红/能绿 + 失败不误记 PASS）**全部成立**。

## 1. 环境与命令（只读）

| 项 | 值 |
|---|---|
| node / vitest | `v24.18.0` / `3.2.4`（`cherry-studio-v1.9/node_modules/vitest/vitest.mjs`） |
| renderer-browser project | `cherry-studio-v1.9/vitest.config.ts`（`name:'renderer-browser'`；`include` 条目数 135） |
| adapter 资源门 | `--rss-limit-mb 1536 --avail-floor-mb 6144`；`--approved-overrun --approval-ref "AGENTS-4.13-reloader-1536;PL-brief-20261116-shards"` |
| 共享端口 | `127.0.0.1:4096 / 8770 / 23333` 由他方 PID 监听（13844/13364/27940），**本叶未触碰** |
| 本叶 dev 实例 | **未起（0）**；未碰共享核/桥 |
| avail（各片 preflight） | 约 **11088MB**（≥6144）；各片 avail_min 均 ≥9565MB |

运行配方（每片一个 adapter case）：

```
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f701a/is/n_fix/browser_shards_20261116/run_browser_shard.py \
  --script-arg --out <runs>/<shard>/work \
  --script-arg --file <cherry 相对测试文件> \
  [--script-arg --test-name --script-arg <ASCII 安全过滤>] \
  --case-id <shard> \
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 \
  --approved-overrun --approval-ref "AGENTS-4.13-reloader-1536;PL-brief-20261116-shards" \
  --rss-limit-mb 1536 --evidence-dir <runs>/<batch>/adapter
```

> runner = `run_browser_shard.py`（本目录）：直接 `vitest run <file> --project renderer-browser --reporter=json`，**不注入 alias/include、不改 `vitest.config.ts`、不改产品代码**；代码级 wall + 30s stall + `taskkill /PID /T /F` 本 PID 树。

## 2. 覆盖分母与逐文件结果（10 个 N-surface browser 文件）

枚举见 `enumeration.md` / `enumeration.json`（12 个引用 N 符号的 renderer 测试；其中 **10** 属 browser include；2 个属 jsdom `renderer` glob 面，不计入 browser 分母）。

| # | 测试文件 | 分片 | 六值 | 峰值 child RSS | wall | 触发点 | 九件套 |
|---|---|---|---|---|---|---|---|
| 1 | `services/subagent/__tests__/R3TruncationOrphan.r3.test.ts`（主 N 用例） | `s01_r3_whole` | **BLOCKED** | **1586.109MB** | 7.156s | t=6.509s | `runs/batch1/adapter/s01_r3_whole/` |
| 2 | `hooks/agents/__tests__/useChildSessions.test.tsx` | `s02_usechildsessions` | **BLOCKED** | **1632.848MB** | 7.016s | t=6.383s | `runs/batch1/adapter/s02_usechildsessions/` |
| 3 | `hooks/agents/__tests__/useDelegatedSessions.test.tsx` | `s03_usedelegatedsessions` | **BLOCKED** | **1643.305MB** | 7.359s | t=6.381s | `runs/batch1/adapter/s03_usedelegatedsessions/` |
| 4 | `pages/agents/components/__tests__/Sessions.test.tsx` | `s04_sessions_whole` | **BLOCKED** | **1576.398MB** | 7.391s | t=6.400s | `runs/batch2/adapter/s04_sessions_whole/` |
| 5 | `.../Sessions.f18a2.test.tsx` | `s05_sessions_f18a2` | **BLOCKED** | **1647.539MB** | 7.467s | t=6.823s | `runs/batch2/adapter/s05_sessions_f18a2/` |
| 6 | `.../Sessions.f18a3.test.tsx` | `s06_sessions_f18a3` | **BLOCKED** | **1555.414MB** | 7.070s | t=6.291s | `runs/batch2/adapter/s06_sessions_f18a3/` |
| 7 | `.../Sessions.f18a5.test.tsx` | `s07_sessions_f18a5` | **BLOCKED** | **1665.508MB** | 7.189s | t=6.577s | `runs/batch3/adapter/s07_sessions_f18a5/` |
| 8 | `.../Sessions.f21w6.test.tsx` | `s08_sessions_f21w6` | **BLOCKED** | **1537.484MB**（最小） | 6.777s | t=5.750s | `runs/batch3/adapter/s08_sessions_f21w6/` |
| 9 | `.../Sessions.f20b3delegationArea.test.tsx` | `s09_sessions_f20b3` | **BLOCKED** | **1621.473MB** | 7.210s | t=6.455s | `runs/batch3/adapter/s09_sessions_f20b3/` |
| 10 | `.../Sessions.r14e.test.tsx` | `s10_sessions_r14e` | **BLOCKED** | **1555.457MB** | 7.402s | t=6.422s | `runs/batch3/adapter/s10_sessions_r14e/` |

**补充：单用例收窄分片（证明「不是用例规模问题」）**

| 分片 | 目标 | 过滤 | 六值 | 峰值 child RSS | wall |
|---|---|---|---|---|---|
| `s00_r3_single_n160` | R3TruncationOrphan | `-t 默认界真实采集 160`（中文过滤在传输中被字节化，未进入执行） | **BLOCKED** | **1551.344MB** | 7.316s |
| `s13_r3_single_nextparents` | R3TruncationOrphan | `-t nextParents`（ASCII 安全） | **BLOCKED** | **1602.941MB** | 7.266s |
| `s11_usedelegated_single` | useDelegatedSessions | `-t agentId=null`（ASCII 安全） | **BLOCKED** | **1680.188MB** | 7.271s |
| `s12_f21w6_single_t4` | Sessions.f21w6 | `-t T4`（ASCII 安全） | **BLOCKED** | **1569.090MB** | 7.190s |

> 全部 14 片均 `wall_trigger=resource`、`orphans=[]`、九件套齐（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`）。聚合：`coverage_summary.json`（`summarize_shards.py`）。
> 每片都在 `t≈5.75–6.82s` 被资源门拦下；child RSS 采样单调爬升（例：9.6 → 127 → 296 → 540 → 906 → 1285 → 1551MB），vitest/vite 插件链已启动（work/stderr 有 vite/SWC 输出），但**未进入任何用例执行**、无测试结果 JSON。

## 3. 覆盖汇总

- **`covered_files / total_files = 0 / 10`**。
- **有 browser PASS 的文件：0**。
- **BLOCKED 的文件：10/10**（上表全部）。
- **未跑的文件：0**（10 个分母文件全部至少跑过 1 个文件级分片；额外 4 个单用例分片为补充证据）。
- **该 10 个文件的浏览器证据缺失**：均未获得任何用例级 PASS/FAIL。

## 4. `U-23` 状态

**`U-23` = `仍 BLOCKED`**。

- 原因：10 个 N-surface browser 文件 + 4 个单用例分片**全部** `BLOCKED(resource_rss_high)`；**最小峰值 1537.484MB 仍 >1536**（仅超 1.484MB），说明瓶颈在 renderer-browser/Chromium 启动底座，**再按用例切分无法降到 1536 以下**。
- 仅增加证据：静态 N 事实（上一叶已核）与 Node 红先证**不替代** browser 绿；本轮**未新增** browser 用例结果。

## 5. 红先证 / 器械自检（actual run；F40 唯一入口）

> 目的：证明「资源门能红且能绿」与「用例失败不会被误记 PASS」。均为**适配器判据**的对抗自检（小 case），不冒充产品结论。

| # | 检查 | 脚本 | 参数 | 实际结果 | 证据 |
|---|---|---|---|---|---|
| ① | **资源门能红** | `probes/probe_hold_exit0.py` | `--rss-limit-mb 1` | **`BLOCKED` / `resource_rss_high`**（exit 1） | `selfcheck/sc_resource_red/sc_resource_red/` |
| ② | **资源门能绿（同脚本反向）** | `probes/probe_hold_exit0.py` | `--rss-limit-mb 1024` | **`PASS`**（exit 0） | `selfcheck/sc_green_fail/sc_resource_green/` |
| ③ | **失败不误记 PASS** | `probes/probe_exit7.py` | `--rss-limit-mb 1024` | **`FAIL`**（`exit_code=7`，adapter exit 1） | `selfcheck/sc_green_fail/sc_fail_mapping/` |

- ①/② 同脚本、仅资源门阈值不同 ⇒ 资源门**非恒红/恒绿**，有区分力。
- ③ 非零退出被记为 `FAIL`，**未**被误记为 `PASS`。
- 九件套：三 case 均齐；`orphans=[]`。

## 6. task_id 链

- 本叶自身 `task_id`：**当前不可判定**（由拉起方 F701-a-PL 从 task 工具结果逐字捕获并登记；本叶不可见）。
- 本叶**未向下拉起子代理** ⇒ 无下级 `task_id` 链。

## 7. 三值

| 项 | 三值 |
|---|---|
| **N 修正** | **`未闭合`**（无 browser 用例证据；Node/静态仅作旁证） |
| `U-23`（browser 全量/分片证据） | **`仍 BLOCKED`** |
| **IS 子支线** | **`未闭合`** |

## 8. 边界声明（明确）

- **未起 live**；**未改产品 / 契约 / public / `.anchors` / current-note / 主锚**；**未改判据**。
- **未重试超墙**；**未降墙**；**RSS 上限未 >1536**；**未跑 N=200**。
- **BLOCKED 不得写 PASS**；**不以 Node/静态证据替代 browser 绿**。
- **F701-a 未闭合；R14 未跑**。
- 本叶未触碰共享 `4096/8770/23333`；清理仅按适配器记录的本 PID 树（`taskkill /PID /T /F`），`orphans=[]`。

## 9. 证据索引

- 枚举：`enumeration.md` / `enumeration.json`；生成器 `enumerate_n_browser_tests.py`。
- 分片 runner：`run_browser_shard.py`；聚合器：`summarize_shards.py` → `coverage_summary.json`。
- 逐片九件套：见 §2 路径（`runs/.../adapter/<case>/`）。
- 器械自检：`selfcheck/sc_resource_red/`、`selfcheck/sc_green_fail/`。
- 锚点回填：`.eureka/specs/F701-a/subs/F701-a-IS/tasks.md` §二十、`checklist.md` §二十（append-only）。
