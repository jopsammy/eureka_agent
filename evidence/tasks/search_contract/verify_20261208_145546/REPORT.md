# R4b 独立验证报告 — search-contract（WPD/WFTS, 模块i 文件发现）

- 验证者角色：独立验证叶 R4b（只读；不修改生产代码；只写 test_reports 证据）
- 证据根：`test_reports/search_contract/verify_20261208_145546/`
- 时间：2026-12-08（本机；**共享机并发运行中**：start_dev dev 栈 + kernel 23336 + bridge + Homura + cui producer + 另一支线 vitest）
- 被验变更档：`.trae/documents/20261208_模块i_文件发现WPD_WFTS.md`
- 被验实现（当前工作区实际内容，MD5 见下）：
  - `builtin_tools.py` MD5 `990C73969E65240603A6266FA4206382`（mtime 2026-12-08 14:56:07）
  - `search_manifest.py` MD5 `2506D57BCE388C294CC4DF787045F40B`（14:38:54）
  - `execution.py` MD5 `363412B6AAD87F4103BC05EEE1E66AF2`（14:01:36，本次未改）
  - `test_search_claim.py` MD5 `3F40B8A16320E06619ED04D912003149`（14:41:50）
- 说明：工作区为**活动态**（`builtin_tools.py` 14:56、`current-note.md` 15:00 均为他人并发写，非本叶）；本报告结论绑定上述 MD5 快照。
- 不自行宣称全局闭合；最终闭合由主线程/人类裁决。

## 逐项判定汇总

| # | 项 | 判定 | 一句话 |
|---|---|---|---|
| 1 | 性能（hot/pure） | **PASS（阈值）** | pure/hot p95 均 ≤70ms（≤100ms 阈值达），无 3s 尖峰；**但 A 报的 32–42ms 未复现（实测 56–66ms，归因当前并发负载）** |
| 2 | stale/后台构建 | **PASS** | stale p95 103–155ms、max 182.8ms，>300ms 尖峰 0、>3s 尖峰 0；查询不等待构建；stale 正例 stat 复核 / 空负例不 ABSENT |
| 3 | 分页正确性 | **PASS** | 5 场景 并集==oracle、0 重、0 洞、全局有序（含 >CAP 5200 走 ORDER BY、小 MAX_FILES+小 page 游标续扫） |
| 4 | ABSENT/INCOMPLETE 契约 | **PASS 11/11** | 零命中+预算耗尽 INCOMPLETE/ok=false/search_incomplete；rg 零命中不 ABSENT；holes/无代际/stale 空均不 ABSENT；跨代 cursor 拒绝 |
| 5 | 执行/消费者门 | **PASS** | execution.py:2673-2680 / 3266-3273 原样写 `{ok,content,error_code}`，不丢 content、不判 turn failed、无自动重试；测试钉死 |
| 6 | H9 根层预扫 | **PASS** | 无 root_skip/root_priority/_root_scan/根层 BFS；D3 注释在 builtin_tools.py:5735 |
| 7 | exclude | **PASS** | DEFAULT_SEARCH_EXCLUDE 含 `.eureka-self-iteration`；glob/grep `coverage.universe.exclude` 运行时可见；manifest/walk 同签名；变更档已登记 |
| 8 | 测试 | **PASS（一致）** | 搜索 8 文件 **118 passed**（精确吻合）；session 分片 **1150 passed, 1 skipped, 0 failed**（A:1142/1/0；+8 系并发新增用例，0-failed 吻合） |
| 9 | 事故 E2E（真实仓） | **PASS** | 真实仓 `*115次会议*`→**FOUND** `彗星计划第115次会议(marp验证).md`（found_target=true，无假 ABSENT）；负例 ABSENT 完备 |
| 10 | 边界 | **PASS** | public/ 2026-12-08 起 0 文件改动；改动落在声明内核文件；变更档元数据/结果/残余完整；current-note 非本叶所写 |
| 11 | 冷路径 | **FAIL(目标)/残差** | 真实仓冷全量 walk（65,754 文件、稀有模式无早停）p50≈2.88s（2.73–3.92s）**> 2.5s 目标**；与 A 自报 cold 3.5–4.6s 残差同向；非正确性缺陷（FOUND、≤20s、RSS 30MB） |

## 详细数字与 file:line

### Item1 性能（证据 `item1_2_perf_stale.json`）
树：`%TEMP%/eureka_bench75k`（walk 75,412 文件；manifest 75,499 行），隔离 `EUREKA_INDEX_DIR=r4b_verify_index`，新建 manifest 3.57s、available=true。

`glob_page` pure（ttl_s=1e9, page_size=200, exclude=_search_exclude_names），n=12：
| pattern | p50 | p95 | min | max | count/has_more |
|---|---|---|---|---|---|
| `**/*会议*` | 56.46 | 64.27 | 47.66 | 65.92 | 200/true |
| `*会议*` | 60.51 | 65.94 | 50.22 | 68.12 | 200/true |
| `**/*115*` | 54.14 | 62.41 | 45.24 | 64.96 | 200/true |
| `**/*marp*` | 58.72 | 62.40 | 45.14 | 71.77 | 200/true |

`_run_glob` hot（fresh manifest），n=12，source=manifest/state=FOUND：
| pattern | p50 | p95 | max |
|---|---|---|---|
| `**/*会议*` | 61.35 | 65.41 | 65.68 |
| `*会议*` | 58.90 | 64.67 | 69.94 |
| `**/*115*` | 61.86 | 64.98 | 67.59 |
| `**/*marp*` | 58.43 | 62.85 | 63.72 |

→ 阈值「hot p95 ≤100ms」达成；「无 3s 尖峰」达成。
→ **A 自报 pure 32.2/35.3、hot 38–42ms 未被复现**：本机同时段并发负载（完整 dev 栈 + vitest）使绝对延迟约 1.5–1.8×，量级一致、阈值仍达。

### Item2 stale/后台构建（同文件）
`builtin_tools/sqlite built_at` 强制置旧、后台重建并发期间连测 n=18：
| pattern | p50 | p95 | max | >300ms | >3000ms |
|---|---|---|---|---|---|
| `**/*会议*` | 87.60 | 111.50 | 150.50 | 0 | 0 |
| `*会议*` | 88.45 | 154.77 | 182.83 | 0 | 0 |
| `**/*115*` | 104.26 | 123.20 | 126.31 | 0 | 0 |
| `**/*marp*` | 82.95 | 103.63 | 104.94 | 0 | 0 |
→ 查询返回 stale 快照，不等待构建；无 >300ms、无 3s 尖峰（后台重建 `_scan_shard` 每 512 条 `time.sleep(0)` 让出 GIL，见 search_manifest.py:476-477 / 518-519）。stale 正例经 `os.path.isfile` stat 复核（builtin_tools.py:5688-5691）。

### Item3 分页正确性（证据 `item3_pagination.json`）
| 场景 | 路径 | pattern | oracle | 收集 | 页数 | 重/洞/额外 | 全局有序 | 判定 |
|---|---|---|---|---|---|---|---|---|
| A_txt `<CAP` | manifest | `**/*.txt` | 65 | 65 | 10 | 0/0/0 | 是 | PASS |
| A_cjk | manifest | `**/*会议*` | 55 | 55 | 8 | 0/0/0 | 是 | PASS |
| A_class | manifest | `**/*[Mm]eet*` | 25 | 25 | 7 | 0/0/0 | 是 | PASS |
| B_dat `>CAP` | manifest(ORDER BY 回退) | `**/*.dat` | 5200 | 5200 | 52 | 0/0/0 | 是 | PASS |
| C_walk_smallpage | walk，MAX_FILES=7/page=3 | `**/*.txt` | 65 | 65 | 24 | 0/0/0 | 是 | PASS |
| C_walk_cjk | walk，MAX_FILES=7/page=3 | `**/*会议*` | 55 | 55 | 23 | 0/0/0 | 是 | PASS |

→ 「无序 LIMIT CAP + Python 排序」未破坏游标/无重/无洞；>5000 命中正确回退 `ORDER BY path`（search_manifest.py:199-213）；walk 续扫（`>cursor_rel` 过滤去重，builtin_tools.py:5723-5724）无洞。

### Item4 契约（证据 `item4_contract.json`，逐项 PASS）
- grep 零命中+预算耗尽：ok=false / error=search_incomplete / state=INCOMPLETE / claim=no_match_not_proven / truncated=true / resume=true。
- glob 零命中+预算：同上 INCOMPLETE/ok=false。
- FOUND partial：ok=true / state=FOUND / truncated=true / match_count=3（预算 3）。
- stale 空（walk 预算小）：INCOMPLETE（非 ABSENT）。
- stale 空 + 完备 walk：ABSENT 且 source=walk（唯一 `_adjudicate` 构造）。
- manifest holes：INCOMPLETE（非 ABSENT）。无 generation：INCOMPLETE（非 ABSENT）。
- rg 零命中：走 walk 见证命中 → FOUND/engine=walk（快层只证有）。
- 跨代 cursor：ok=false / error=glob_cursor_stale（builtin_tools.py:5670-5675）。
- resume 续扫：saw_incomplete=true → 4 轮后 FOUND。
- 回滚 `/claim=0`：ok=true、无 state、truncated=true（不恢复伪否定）。
- 唯一 ABSENT 构造器 `_adjudicate`：builtin_tools.py:4130-4144（`path_complete && content_complete && !unstable`）。

### Item5 消费者门（只读核对 + 测试）
- 执行面写 tool 消息：execution.py:2673-2680 `json.dumps({"ok": result.get("ok"), "content": result.get("content"), "error_code": result.get("error_code")})` —— 保留 content，不把 ok=false 判 turn failed。
- 模型回放：execution.py:3266-3273 同形态 —— ok=false 的 content/resume 原样回放。
- 无「ok=false → 自动重试 / turn failed」分支；工具轮结束后 `_finish_turn` 正常推进。
- 测试 `test_search_claim.py::test_ok_false_consumer_gate_preserves_content` 在 118 中通过。

### Item6 H9
- grep 全文件：无 `root_skip` / `root_priority` / `root_priority_set` / `_root_scan` / 根层遍历；builtin_tools.py:5735 注释「D3 共识：不做 BFS/根层预扫」；continuation anchor 回归 `final_paths[-1]`（bridge 5764-5769）。无 D3 偏离。

### Item7 exclude（证据 `item7_exclude_visibility.json`）
- `DEFAULT_SEARCH_EXCLUDE`（builtin_tools.py:3909-3913）含 `.eureka-self-iteration`。
- 运行时 glob 与 grep 的 `content.coverage.universe.exclude` 均可见该名（诚实暴露）；env `EUREKA_SEARCH_EXCLUDE` 覆写签名一致（`_search_exclude_names` 单点，manifest 构建/查询/子进程 walk 三处同源）。
- 变更档第二轮回 #4 已登记。

### Item8 测试（证据 `item8_search_r1/`、`item8_session_*/`）
- 搜索 8 文件（经 F40 适配器，search8）：**118 passed in 21.33s**（== A 自报）。
- session 全量（86 个 test_*.py，分 5 片经适配器，各片 fresh 进程）：
  - shard0b 226 passed；shard1b 189 passed；shard2b 237 passed/1 skipped；shard3 308 passed；shard4 190 passed
  - 合计 **1150 passed, 1 skipped, 0 failed**。
- 与 A 自报 1142/1/0 对比：**0 failed、1 skipped 吻合**；passed +8 系工作区并发支线新增用例（同工作区 test_search_claim 及新文件持续演进），非回归。
- 过程说明：整库单案经适配器触发 `resource_avail_low`（共享机并发 dev 栈 + vitest 致 avail 瞬时 <6144），按允许的「分片」路径 fresh 进程复核，单轮均 <70s（≤5min）。

### Item9 事故 E2E（真实仓，证据 `item9_11_incident_cold.json`）
- 真实仓 `D:\eureka_agent`，`EUREKA_SEARCH_MANIFEST=0`（纯 walk、不写任何 manifest），`*115次会议*` ×5：state=FOUND、claim=match_found、count=1、found_target=true、命中 `彗星计划第115次会议(marp验证).md`（known_file_present=true）。**无假 ABSENT**。
- `**/*115次会议*.marp` → ABSENT（真实仓无 .marp 版，完备正确）。
- 内容正例 `grep 115次会议 include=*.md` → FOUND（match_count≥20，truncated 因页面）。
- 内容负例 `grep zzz_r4b_absent_zzz include=*.py path=session` → ABSENT，coverage.path_complete=true & content_complete=true。
- RSS 30.1MB（≤1GB）。
- 注：首轮脚本笔误用 `115会议`（漏「次」）导致 ABSENT；更正为 `115次会议`（\\u6b21）后 FOUND——此为我的 harness 笔误，已纠正，非产品缺陷。

### Item10 边界
- `public/` 全树：2026-12-08 起 **0 文件**被改动（最新 mtime 2026-12-07 22:32）。
- 改动落在声明内核文件（builtin_tools.py / search_manifest.py / 新增 test_search_claim.py）；execution.py（14:01）/ search_engine.py（12-07）本次未改。
- 变更档 frontmatter 完整（status 已完成）、第四章预期效果 + 最终结果 + 残余/风险齐备。
- `current-note.md` mtime 15:00:35 由他处更新，本叶未写（符合「子代理不写 current-note」）。

### Item11 冷路径（证据 `item11_cold_scanned.json`）
- 真实仓 65,754 非排除文件；稀有模式 `*115次会议*` 无早停→全量枚举。n=8：2.73 / 2.83 / 2.81 / 2.97 / 2.86 / 2.73 / 3.22 / 3.92 s，**p50≈2.88s**，state=FOUND，scanned=65754，truncated=false。
- 结论：**未达 ≤2.5s**（真实仓冷全量）。与 A 自报「首建冷树 3.5–4.6s / warm ≤2.5s（75k 临时树）」同向；真实仓（D: 盘、65k、较深）稳态亦 ~2.7–2.9s。属性能残差，非正确性缺陷（FOUND、单次 ≤4s、≤20s、RSS 30MB）。

## A 自报 证实 / 证伪 对照

| A 自报 | 本叶结论 |
|---|---|
| hot p95 ≤100ms、无 3s 尖峰 | **证实**（实测 pure/hot p95 ≤70ms；stale max 182.8ms，0 尖峰） |
| glob_page pure 32.2/35.3ms；hot 38–42ms（具体值） | **未复现**（实测 56–66ms；归因当前并发负载，阈值仍达） |
| stale p95 73–84ms | **未复现具体值**（实测 p95 103–155ms；无尖峰成立） |
| cold warm ≤2.5s | **证伪（真实仓）**：真实仓冷全量 p50≈2.88s >2.5s；仅 75k 临时树 warm 可及；属已登记残差 |
| 搜索 118 passed | **证实**（精确 118） |
| session 1142 passed / 1 skipped / 0 failed | **0 failed & 1 skipped 证实**；passed 现有 1150（+8 并发新增，非回归） |
| 事故 FOUND、无假 ABSENT | **证实**（真实仓实际命中原文件） |
| H9 已删除回 D3 | **证实**（无相关符号/逻辑） |
| `.eureka-self-iteration` 默认排除、coverage 可见 | **证实**（运行时可见） |
| 新「无序 LIMIT CAP + 排序」不破坏游标 | **证实**（5 场景 0 重 0 洞，>CAP 正确回退） |
| ABSENT/INCOMPLETE 契约 | **证实**（11/11） |

## 残余 / 风险（交由主线程/人类裁决）
1. **冷路径 >2.5s（真实仓）**：p50≈2.88s、偶尔 ~3.9s（OS/AV/并发负载 + 65k 全量枚举）。目标机若强约束冷启动，需 P2 预构建/预热。**已登记残差，非回归**。
2. **绝对性能数值受并发负载影响**：本验证与完整 dev 栈 + 另一支线 vitest 同机并行，pure/hot 实测较 A 报值高 ~1.5–1.8×，但阈值（≤100ms）仍达；安静环境下应更接近 A 值。建议安静窗复测取 canonical。
3. **工作区活动态**：`builtin_tools.py` 14:56 被并发更新；本报告绑定 MD5 `990C73…`。若主线程有 canonical 快照，请比对 MD5 以确认验的是同一版本。
4. session 全量单案经适配器会因共享机 avail 瞬时 <6144 触发 `resource_avail_low`；本报告以允许的「分片 fresh 进程」复核（0 failed）。建议 canonical 全量在安静窗一次性跑。
5. 真实仓 `**/*115次会议*.marp` 为 ABSENT（实际为 .md）；事故语义以 `*115次会议*` 为准。

## 证据文件清单
- `item1_2_perf_stale.json`、`item3_pagination.json`、`item4_contract.json`
- `item7_exclude_visibility.json`、`item9_11_incident_cold.json`、`item11_cold_scanned.json`
- `item8_search_r1/`（118 passed）、`item8_session_shard0b|1b|2b|3|4/`（1150+1 skipped）
