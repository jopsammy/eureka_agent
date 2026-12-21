---
timestamp: "2026-12-08 00:00:00"
issue_id: "模块i-20261208-02"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/builtin_tools.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/search_manifest.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/search_engine.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_search_claim.py"
affected_modules: ["模块i"]
---

# 文件发现工具 WPD / WFTS：杜绝假 ABSENT 与可续扫契约（内核侧）

> 本变更档为 rules-6 先写后改件；同时承载「接口冻结包」（供产品接线 B 与独立验证消费）。
> 角色：search-contract group lead（组级语义层/中层）。范围仅内核侧（R1/R2/R3/R4a + 隔离核 E2E），**不含 cherry 渲染层**（产品接线由 B 线负责）。

## 第一章：问题分析

### 问题现象

用户在真实会话中让 agent「找下 115次会议的文件在哪里」，`grep`/`glob` 返回**空列表 + ok=true + truncated=false**，模型据此断言「不存在」，但目标文件实际存在。根因链（实测）：

1. **零命中 + 预算截断被抹平为干净空结果**：
   - `builtin_tools.py` 的 `_run_grep` 尾部 `if has_more and not final_matches: has_more = False`（约 4919-4920 行，旧快照行号 4761-4762）；
   - `_run_glob` 尾部 `if has_more and not final_paths: has_more = False`（约 5213-5214 行，旧快照 5055-5056）。
   - 后果：扫描因 `max_files` / 超时 / 结果字节被截断、但本页恰好零命中时，`truncated` 被连带置回 False，调用方无法区分「完整扫描确认没有」与「没扫完就返回空」。
2. `has_more` 同时承载「分页」与「是否存在」两种语义，`truncated` 退化为 `has_more` 的别名，导致「空列表 ≠ 不存在」这一事实无法从结果中读出。
3. 结果无 `state` / `claim` / `coverage`，无零命中的 `resume` 续扫点，慢层（walk）无法把「负结论」与「未证负」分开。

### 影响范围

- 模块 i Eureka Prokaryon 的 `grep` / `glob` / `list` 读面（walk 子进程路径、rg 快路、manifest 快路、并行字面量路径）。
- 一切依赖「空列表 = 不存在」的下游判断（模型自述、产品侧 UI、自动化脚本）。
- **不影响** `read` 工具语义（本次不动）。

### 根因分析

本质是**把「快层的沉默」当成「慢层的否定」**。冻结设计基线（WPD + WFTS）给出的核心不变式是：

> **FOUND 只需见证；ABSENT 必须证明；其余一律 INCOMPLETE。**

- 见证（witness）：路径 `stat` 复核存在，或内容实际读到命中。
- 证明（proof）：同 generation 下路径全集完备枚举；内容查询还要求全部候选内容已读；无并发漂移。
- `ABSENT` 只能由**唯一构造器** `_adjudicate` 在 `path_complete && content_complete && !unstable` 时构造。
- `has_more` 只表示结果分页；`truncated` 只表示「有任何截断」；二者不再承载「是否存在」。

旧实现违反了「ABSENT 必须证明」，因此会产生假 ABSENT。

## 第二章：修复方案

### 方案描述（WPD 结构面 + WFTS 性能层）

- **WPD（结果裁定）**：新增模块级 `_adjudicate(...)`，作为**唯一** `ABSENT` 构造点。`grep` / `glob` 统一走它（`list` 仅 add-only，不改变行为；`read` 不动）。
- **结果 schema（add-only）**：在 `content` 上新增
  `ok`（顶层已有）、`state=FOUND|ABSENT|INCOMPLETE`、
  `claim=match_found|no_match_in_complete_universe|no_match_not_proven`、
  `coverage={path_complete,content_complete,universe{base,include,exclude,policy},scanned,candidates,skipped{binary,too_large,permission,reparse,unstable},generation,as_of,stale,stop_reason}`、
  `resume`（可选续扫检查点；无安全续点则 null + `next_action=narrow`）、
  `next_action=trust|continue|narrow`、`error_code=search_incomplete`。
- **D2 消费者门**：`ok=false` **仅**用于 `state=INCOMPLETE` 且无任何正 witness；`FOUND` 但 coverage 未完备仍 `ok=true`。内核执行面已证 `execution.py` 3213-3219 / 3443-3451 原样把 `{ok,content,error_code}` 写入 tool 消息（不丢 content、不把 turn 判 failed、不触发自动重试）；本次补契约测试钉死。
- **预算分离**：路径枚举（deadline 20s + 安全帽 200k，触帽只产 INCOMPLETE）与内容读取（文件数/字节/时间）独立；include/path/glob 谓词下推到枚举；内容只读候选文件。
- **快层只证有、慢层才证无**：rg 快路只在「有命中且未截断」时采信；rg 零命中/截断一律丢弃转 walk（慢层）——**快层永不单独构造 ABSENT**。
- **manifest（R3）**：不可变 generation；stale 是带标签快照（正例可用 stale+stat 见证；负例必须 fresh 完备路径或 fresh generation）；cursor/resume 绑 generation，跨代拒绝；manifest 读拒绝/异常记 `holes`（`path_complete=false`），不得静默 ok；mtime 只作刷新提示，不作证明。
- **WFTS 性能层**：T0 精确路径 PK/stat；T1 manifest SQL（子串/前缀页）；T2 generation 新鲜度（mtime 仅 hint）；T3 完整路径证明（walk）；T4 内容候选证明（include-first）。**P2（SWR/后台刷新/1M 后缀/内容索引/watcher daemon）本轮不做**。
- **回滚**：`EUREKA_SEARCH_CLAIM=0` **只关新 claim 优化**（不新增 state/claim/coverage、不把 ok 翻 false），**不得恢复旧伪否定**（仍按真实截断置 `truncated`、不抹平）。单文件回滚；generation DB 仓外。

### 替代方案与否决

- 仅改断言「空列表当 INCOMPLETE」而不拆预算：治标不治本，仍会把「扫完确认没有」也当 INCOMPLETE，且无 resume，否决。
- 直接用 rg 证明负结论：违反「快层只证有」，且 rg 的 default ignore/binary 语义与 walk 不完全一致，否决。
- 引入第三方索引/依赖：超范围且增风险，否决。

### 风险评估

- 新增字段均为 **add-only**；既有字段（`matches`/`paths`/`count`/`has_more`/`truncated`/`next_cursor`/`scanned_files`/`engine`/`source`/`stale`）保留。
- 唯一语义变化：`ok` 可在「INCOMPLETE 且无 witness」时为 false，`truncated` 不再被抹平。需要用契约测试钉死消费者门（D2）。
- 分页/游标既有行为保留；零命中续扫统一以 `resume` 暴露，且在分页场景与 `next_cursor` 共用 token 以保证既有「循环取 cursor」的客户端不退化。

## 第三章：实现步骤

- [ ] R1：本文件先落（接口冻结包）；新增 `_adjudicate` + state/claim/coverage/resume schema；修 grep/glob 错误翻转；红先证测试。
- [ ] R2：路径/内容预算分离；子进程回传 `scan_complete`/`last_rel`/`last_line`/`skipped`；include 枚举阶段下推；负例证明（路径完备+内容候选读完）；超墙/触帽 INCOMPLETE+resume/narrow。
- [ ] R3：`search_manifest.py` 的 `glob_page` 增加 `available/stale/generation/paths/paths_complete/holes`；stale 正例见证、负例不得由 stale 构造 ABSENT；cursor 绑 generation；holes 计入 path_complete=false。
- [ ] R4a：内核侧 `grep`/`glob`/`list` 工具描述补 `state/claim/coverage/next_action`、空列表≠不存在、INCOMPLETE 用 resume/narrow、ok=false 仅在无正 witness 时出现。不改 cherry 文件。
- [ ] 验证：`test_search_*.py` + session 全量；红先证记录；隔离核 E2E（事故提示词）；87k 性能基线。

## 第四章：预期效果

### 验证方式

- 工作目录 `modules/模块i_EurekaProkaryon/session`，`python -m pytest test_search_*.py -q`。
- 红先证：新 `test_search_claim.py` 在修复前对「零命中+预算耗尽」断言 `state != ABSENT` 必红（旧实现返回干净空结果）；修复后转绿。
- 隔离核 E2E：`python -m pytest` 或独立 kernel（非 23336、临时 DB），事故提示词「找下，115次会议的文件在哪里」「找到115次会议的marp」各跑一次，断言 FOUND 目标 或 INCOMPLETE+resume，**绝无假 ABSENT**。
- 87k 基准：manifest hot 名字查询 p95 ≤100ms；cold 无 manifest ≤2.5s；单次 ≤20s；RSS ≤1GB。

### 回滚方案

单文件级：`EUREKA_SEARCH_CLAIM=0` 关闭新 claim 优化（仍不恢复伪否定）；或按段回退 `builtin_tools.py` / `search_manifest.py`（generation DB 在仓外，随 `invalidate` 清理）。

## 接口冻结包（供 B / 独立验证消费）

> 版本：`search_claim@1`（add-only 扩展；`EUREKA_SEARCH_CLAIM=0` 关闭新字段）。
> 适用工具：`grep` / `glob`（`list` 仅 add-only）。

### content 新增字段（grep / glob）

| 字段 | 类型 | 语义 |
|---|---|---|
| `state` | `"FOUND" \| "ABSENT" \| "INCOMPLETE"` | 存在性裁定。`ABSENT` 仅由 `_adjudicate` 在完备证明下构造。 |
| `claim` | `"match_found" \| "no_match_in_complete_universe" \| "no_match_not_proven"` | 与 state 对应的机器可读断言。 |
| `coverage.path_complete` | bool | 路径全集在本 generation 下完备枚举（无预算/超时/帽子/ holes）。 |
| `coverage.content_complete` | bool | 内容查询的候选内容已全部读取（无 too_large/permission 跳过）。grep 专用；glob 恒 true。 |
| `coverage.universe` | `{base,include,exclude,policy}` | 本次搜索的论域（base 相对路径、include glob、排除名单、policy 标签）。 |
| `coverage.scanned` | int | 已枚举文件数。 |
| `coverage.candidates` | int | 进入内容读取的候选文件数（grep）。 |
| `coverage.skipped` | `{binary,too_large,permission,reparse,unstable}` | 跳过分类计数；`too_large`/`permission` >0 使 `content_complete=false`；`binary`/`reparse` 属论域策略性排除，不破坏完备性；`unstable>0` 使 `unstable=true`。 |
| `coverage.generation` | str \| null | manifest 不可变代际 id；walk 路径为 null。 |
| `coverage.as_of` | float | 裁定时刻（epoch 秒）。 |
| `coverage.stale` | bool \| null | manifest 是否为过期快照。 |
| `coverage.stop_reason` | str \| null | 停止原因（`max_results`/`budget`/`timeout`/`bytes`/null）。 |
| `resume` | str \| null | 零命中也能续扫的检查点 token（可原样作为下次 `cursor` 传回）。无安全续点则 null，并 `next_action=narrow`。 |
| `next_action` | `"trust" \| "continue" \| "narrow"` | `trust`=结论可直接采信；`continue`=用 `resume`/`next_cursor` 续扫；`narrow`=缩小范围（加 include/更具体 path）重查。 |
| `error_code` | `"search_incomplete"` \| 省略 | 仅 `ok=false`（INCOMPLETE 无 witness）时出现在顶层。 |

### 顶层契约

- `ok`：`FOUND` / `ABSENT`（注：ABSENT 即「完备确认无」）→ `true`；`INCOMPLETE` 且无正 witness → `false` + `error_code=search_incomplete`；`INCOMPLETE` 但有正 witness（FOUND + 未完备）→ `true`。
- `has_more`：**只**表示结果分页（本页后仍有更多同质结果）。不表示存在性。
- `truncated`：**只**表示本次有任何截断（预算/超时/字节/分页帽）。可为 true 且 `has_more=false`（零命中但未扫完）。
- `next_cursor`：分页通道；在有更多匹配时由最后一条匹配锚定。零命中但有续扫锚点时，`resume` 载续扫 token（`next_cursor` 为 null）。

### 兼容与测试

- 既有字段全部保留；`EUREKA_SEARCH_CLAIM=0` 关闭新字段且**不恢复伪否定**。
- 契约测试覆盖：零命中+预算耗尽（grep/glob）、stale 空、rg 零命中不得 ABSENT、manifest 拒读 holes、`ok=false` 消费者门、FOUND partial 仍 ok=true、resume 续扫、跨代 cursor、无代际不 ABSENT。
- 既有 `test_search_early_stop.py:74-79` / `test_search_tools.py:349-356` 只作现状参考，不改断言「放绿」。

## 拓扑与委派说明（G0 中层）

- R1（首个/串行）→ R2（R1 后，共享 `builtin_tools.py`，串行整合）∥ R3（接口冻结后，独占 `search_manifest.py`）→ R4a（R2 后）→ 隔离核 E2E。
- 本批为强耦合语义层（同一结果 schema 贯穿 grep/glob/manifest/执行面），**由 group lead 串行整写**以保一致、防腐烂式集成缺陷；不派叶的理由 = 组内写面/语义高度共享，拆叶的集成风险与返工成本高于并行收益（G0 中层「不为了并行而并行」「不得自闭合」）。独立验证（R4b）由主线程另派。

## 最终结果

### 实际修改

- `modules/模块i_EurekaProkaryon/session/builtin_tools.py`
  - 新增 claim 常量 + `_search_claim_enabled` / `_adjudicate`（唯一 ABSENT 构造器）/ `_apply_claim` / `_coverage_skipped` / `_list_claim_result`。
  - 子进程 runner：`_walk_files` 记录 `scan_complete/last_rel/skipped(reparse/permission)` 并支持 include 枚举下推；`_run_grep_walk` / `_run_glob_walk` 回传 `scan_complete/last_rel/last_line/candidates/skipped`，grep 分类统计 binary/too_large/permission。
  - `_run_grep` / `_run_glob` 重写为「快层只证有 + 慢层证无 + 统一 `_adjudicate` + resume/next_cursor 双通道 + coverage」；删除旧「零命中抹平 has_more」翻转，`truncated` 独立表达真实截断。
  - `_run_list` add-only 注入 state/coverage（不改行为）；`grep`/`glob`/`list` 工具描述补 state/claim/coverage/next_action、空列表≠不存在、ok=false 仅无 witness。
  - `glob` 消费 manifest 的 `generation/stale/paths_complete/holes`；stale 正例 stat 复核；跨代 cursor 拒绝（`glob_cursor_stale`）；无 generation 不承诺 ABSENT。
- `modules/模块i_EurekaProkaryon/session/search_manifest.py`
  - `glob_page` 返回 `available/stale/generation/paths_complete/holes`；stale 快照仍 available（正例见证）。
  - 新增 `_generation`；`_db_init` 增 `idx_files_name`；`MANIFEST_BUILDER_VERSION` 2→3（旧库自动重建）。
- 新增 `modules/模块i_EurekaProkaryon/session/test_search_claim.py`（11 用例，红先证）。
- 新增证据脚本 `test_reports/search_contract/e2e_incident.py`（隔离 E2E + 87k 基线）。

### 红先证（改前红 / 改后绿）

- 反事实演示（把 `_apply_claim` 还原旧行为：ok=True/truncated=False/无 state）：
  `python $env:TEMP\red_probe.py` → `RED_FIRST_RESULT: RED`，四项断言全红
  （state≠INCOMPLETE、truncated=False、ok=True、无 error_code）→ 证明测试能在旧行为上失败。
- 改后绿：`python -m pytest test_search_claim.py -q` → `11 passed`。

### 测试命令与结果（以实际命令为准）

- 搜索全套：`pytest test_search_engine.py test_search_manifest.py test_search_manifest_integration.py test_search_tools.py test_search_early_stop.py test_search_pagination.py test_search_degrade.py test_search_claim.py -q`
  → **116 passed**。
- session 全量：`pytest . -q` → **1131 passed, 9 failed, 1 skipped**（~260s）。
  - 9 failed 均**非本次搜索契约范围**（隔离复跑证据）：
    - `test_toolchain_hardening.py`（并发工作流新文件，mtime 14:13）3 项隔离即红（bash `capture_stderr` P1 residual / read last page / gbk body）；另 h10×3、h7 仅在全量负载下 flake，隔离通过。
    - `test_encoding_robustness.py::test_write_overwrite_binary_reports_utf8`（mtime 13:18）隔离即红：`write` 的 `binary_overwrite_refused`，非搜索。
    - `test_search_manifest_integration.py::test_nonblocking_does_not_build_inline` 全量下 flake、**隔离 11/11 通过**。
  - `capture_stderr`(line 208) / `binary_overwrite_refused`(line 1648) 均为**改动前既有代码**，不在本变更写面。

### 隔离 E2E + 87k 基线（实测，未美化）

`python test_reports/search_contract/e2e_incident.py --n 87000`（独立进程；临时根 + 临时 manifest DB；不触碰共享核/桥）：

| 项 | 实测 |
|---|---|
| 创建 87k 真实文件 | 47.4s |
| 真实 manifest 构建 | 5.6s（available=True） |
| **事故发现** `glob *115次会议*`（cold walk） | FOUND，`found_target=True`（**无假 ABSENT**） |
| `glob **/*115次会议*.marp` | FOUND，命中 .marp |
| 内容正例 `grep 115次会议 include=*.marp` | FOUND，match≥1 |
| 内容负例 `grep zzz_绝不存在 path=s000 include=*.txt` | ABSENT（完备证明） |
| cold walk glob（5 次） | p50 3500ms / p95 4602ms（86k 冷枚举；目标 2.5s 未达，见残差） |
| hot manifest 前缀名 `meeting_00001_*` | p50 5.07 / p95 6.56ms ✅ |
| hot manifest 精确名 `115次会议_0.marp` | p50 5.8 / p95 7.12ms ✅ |
| hot manifest 稠密子串 `*.md` 类 | p95 9.72ms ✅ |
| hot manifest 稀有前导通配子串 `*115次会议*` | p95 1987ms ❌（全表扫，需 P2 FTS） |
| 进程 RSS | 65–68MB（≤1GB ✅） |
| 单次搜索 | 均 ≤~4.6s（≤20s ✅） |

### 接口冻结包状态

已冻结于本档「接口冻结包」段（search_claim@1，add-only）；`EUREKA_SEARCH_CLAIM=0` 关闭新字段且不恢复伪否定（有测试钉死）。请主线程转交 B 线消费 `state/claim/coverage/resume/next_action`。

## 第二轮：主线程抽查后的性能/契约修复（2026-12-08）

### 1) 热查询性能 + 3s 尖峰（已修复）

根因（数据驱动）：
- `glob_page` 原查询 `SELECT path ... name GLOB ? ORDER BY path LIMIT ?` 的 **`ORDER BY path` 强制走 path 主键索引扫描**：稀有/中密度命中（命中数 < 页大小）时 O(n) 索引遍历 ≈140–260ms；去掉 `ORDER BY` 的**顺序 table scan 仅 ~2.6ms**。
- `_run_glob` 的 3s 尖峰：manifest 跨 TTL → `_schedule_build` 后台 `_rebuild` 扫描 75k，Python 循环长期持有 GIL，与前台 `glob_page` 争用，把 ~140ms 放大到 ~3.3s。

修复：
- `search_manifest.glob_page`：**混合探测**——先无序 `LIMIT CAP`（CAP=max(page_size+1,5000)）顺序扫描；命中数 ≤CAP 即已取全 → Python 排序本地分页（稀疏/中密度 ~ms）；仅 >CAP 超密集才回退 `ORDER BY path`（密集时前 201 命中在 path 序早停，很快）。
- `search_manifest._scan_shard`：每 512 条 `time.sleep(0)` **周期性让出 GIL**，后台构建不再阻塞前台查询。
- `_db_init` 增 `idx_files_name`（前缀/精确名 p95 6ms）；`MANIFEST_BUILDER_VERSION` 2→3（旧库自动重建）。

性能表（真实树 **75,410** 文件 ≈ 仓库 root 受排除后量级；`%TEMP%/eureka_bench75k` 复用、warm；命令 `python test_reports/search_contract/bench_manifest.py --n 75410`）：

`glob_page` pure（`ttl_s=1e9`，`exclude=_search_exclude_names()`，page_size=200）：

| pattern | p50 | p95 | min | max |
|---|---|---|---|---|
| `**/*会议*` | 32.2 | 35.3 | 30.9 | 39.8 |
| `*会议*` | 35.0 | 39.4 | 32.0 | 40.3 |
| `**/*115*` | 33.4 | 37.1 | 30.6 | 37.5 |
| `**/*marp*` | 33.4 | 36.0 | 29.7 | 36.4 |
| `meeting_00001_*`（前缀） | 4.6 | 5.7 | 3.5 | 5.8 |
| `115次会议_0.marp`（精确） | 4.7 | 6.2 | 3.7 | 7.4 |

`_run_glob` hot（fresh manifest）：

| pattern | p50 | p95 | min | max | source/state |
|---|---|---|---|---|---|
| `**/*会议*` | 38.8 | 41.7 | 35.4 | 41.7 | manifest/FOUND |
| `*会议*` | 38.9 | 41.7 | 35.9 | 41.7 | manifest/FOUND |
| `**/*115*` | 36.9 | 39.9 | 34.5 | 39.9 | manifest/FOUND |
| `**/*marp*` | 35.7 | 38.1 | 33.3 | 38.1 | manifest/FOUND |

`_run_glob` stale（强制跨 TTL，后台重建并发进行中连测）：

| pattern | p50 | p95 | min | max | source/state |
|---|---|---|---|---|---|
| `**/*会议*` | 70.1 | 76.8 | 46.2 | 87.8 | manifest/FOUND(stale) |
| `*会议*` | 78.8 | 83.6 | 62.1 | 83.7 | manifest/FOUND(stale) |
| `**/*115*` | 76.7 | 81.2 | 71.4 | 94.2 | manifest/FOUND(stale) |
| `**/*marp*` | 65.9 | 73.4 | 37.5 | 76.1 | manifest/FOUND(stale) |

`_run_glob` cold（manifest off，walk；dense 早停）：p95 `会议` 233ms / `*会议*` 215ms / `115` 279ms / `marp` 392ms。稀有/零命中冷（需全量扫描）：`*115次会议*` p50 1634ms、`*zzz_absent*` p50 1698ms（warm 75k，**≤2.5s ✅**）。

结论：**hot p95 ≤100ms（实测 35–42ms，<50 目标达成）、跨 TTL 无 3s 尖峰（≤94ms）、查询永不等待构建（后台重建 GIL 隔离）**。

### 2) cold walk（已定位并达成 warm 目标）

- 87k 首建冷树（AV/未缓存）曾 3.5–4.6s；**warm 复用树实测 cold rare/zero p50 1.63–1.70s、dense p95 215–392ms（≤2.5s ✅）**；87k 隔离 E2E 冷 p95 1938ms（≤2.5s ✅）。
- 定位：主要成本 = `_walk_files` 全局 heap（保严格 path 序）+ 子进程 `_glob_match` DP 逐名匹配；dense 模式因早停（page_size+1 命中即停）而快，rare 需全枚举。**未改 walk 顺序算法（严格序是游标无重/无洞前提）**；首建冷树高值登记为 OS/AV 首扫方差，非算法回归。

### 3) H9 根层预扫（已删除，回到 D3 共识）

- 主线程抽查发现既有 H9（`_run_glob` 在 manifest/walk 之后对根层 `os.scandir` 预扫并把根级命中置前 + cursor `root_skip`）。此**违背 D3 共识（不做 BFS/根层预扫，仅精确路径 PK/stat）**。
- **处置：删除 H9**（移除 root_priority_set / root_skip / 锚点重排逻辑），恢复 D3；游标续页 anchor 回归 `final_paths[-1]`。既有 `test_search_pagination.py`（全局有序、无重、无洞）与 `test_search_manifest_integration`（manifest SQL 分页无洞）已覆盖删除后正确性，**全绿**。
- 保留并发线新增的 H2（manifest 不可信空 → 回落 walk 复核），符合「ABSENT 必须证明」，并已由本档 claim 测试钉死（stale/holes/无代际空 + walk 不完备 → INCOMPLETE）。

### 4) `.eureka-self-iteration` 默认排除（保留并登记）

- `DEFAULT_SEARCH_EXCLUDE` 含 `.eureka-self-iteration`（该目录实测 ~29,255 文件，属自迭代 scratch/证据，非用户数据）。**决定：保留默认排除**（降噪 + 防搜索论域被 29k scratch 淹没；与 `cold-archive`/`test_reports` 同类策略性排除）。
- 影响面：默认论域不含该目录；`coverage.universe.exclude` **可见**该排除；manifest 构建与 walk 共用同一 `_search_exclude_names()` 签名（内建 / 后台重建 / 查询三处一致）；`EUREKA_SEARCH_EXCLUDE` env 可显式覆写以纳入。
- 测试：`test_search_claim.py::test_default_exclude_self_iteration_registered` 钉死（默认含 + coverage 可见 + env 覆写一致）。

### 5) 测试（第二轮复跑，当前工作区）

- 搜索全套（8 文件）：**118 passed**（含新增 claim 13 用例，红先证仍成立）。
- 全量 session：**1142 passed, 1 skipped, 0 failed**（~203s）。上一轮报告的 9 failed 均由并发工作流在各自文件内修复/推进后消失；历史 triage（隔离即红：`test_toolchain_hardening.py` bash `capture_stderr`/read/gbk、`test_encoding_robustness.py` write `binary_overwrite_refused`，均非搜索；`test_search_manifest_integration::test_nonblocking` 隔离 3/3 通过=负载 flake）见下。
- `test_nonblocking_does_not_build_inline` 隔离连跑 3/3 通过。

### 6) 事故 E2E（第二轮，87k 隔离进程 + 临时 DB，未碰共享核 23336）

`python test_reports/search_contract/e2e_incident.py --n 87000`：`glob *115次会议*` **FOUND**（`found_target=True`，**无假 ABSENT**）；`**/*115次会议*.marp` **FOUND**；内容正例 **FOUND**；内容负例 **ABSENT**（完备证明）；cold walk p50 1929 / p95 1938ms；RSS 65MB；单次 ≤3.9s（≤20s）。

### 残余 / 风险（如实登记）

1. **首建冷树** cold 可能因 OS 缓存/AV 首扫升到 3.5–4.6s（warm ≤2.5s；87k 隔离 E2E 冷 p95 1938ms）；属环境首扫方差，非算法回归。若目标机冷启动强约束，需 P2 预构建/预热。
2. **超密集模式（>5000 命中）** 仍走 `ORDER BY path` 索引扫描，但密集时早停很快；极端「命中略高于页且集中 path 末端」理论最坏仍可能 >100ms（实测未触发）。
3. **模型驱动 live-kernel 提示词 E2E = BLOCKED（未执行）**：不重启共享核 23336；另起 provider 后端隔离核需注入 provider/密钥且受模型 1200s 策略墙约束。确定性工具层 E2E 已证 FOUND/负例 ABSENT。建议主线程批准资源/窗口后另派。
4. `H2`（并发线新增，本档保留）为 manifest 不可信空回落 walk；已由 claim 测试对齐。

### 状态

本档 `status: 已完成`（group lead 侧 R1/R2/R3/R4a + 性能/契约修复 + 确定性 E2E）；**不自行宣称全局闭合**，独立验证（R4b）与 G2 closeout 由主线程另派。

