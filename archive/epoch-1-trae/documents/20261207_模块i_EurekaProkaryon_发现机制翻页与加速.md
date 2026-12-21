---
timestamp: "2026-12-07 21:41:02"
issue_id: "模块i-20261207-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/builtin_tools.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/search_manifest.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/search_engine.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_search_pagination.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_search_early_stop.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_search_degrade.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_search_manifest.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_search_engine.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_bash_recursive_guard.py"
affected_modules: ["模块i_EurekaProkaryon"]
---

# 发现机制翻页与加速（grep/glob/list/read + rg/manifest/bash 软护栏）

> 性质：发现类工具（grep / glob / list / read）与 bash 软护栏的能力升级。核心缺口三项：
> ① 分页/续页缺失（大结果只能一次性截断，模型无法"接着看"）；② 早停不省 walk（`max_results=1`
> 仍扫满全树）；③ 结构化遍历与内容搜索缺少快路（ripgrep / 路径 manifest）。本文件先于代码提交
> （rules-6 §三：先写文档再改代码）。

## 第一章：问题分析

### 问题现象（已实证取证）

1. **无 cursor / offset / next 续页**：`grep` / `glob` / `list` / `read` 命中超上限即一次性截断
   （`truncate_reason=max_results|bytes`），模型拿不到"下一页继续"的入口；`read` 遇超限文件直接
   `file_too_large` 报错、整读大文件（3.4MB≈0.85M tokens 级）。
2. **早停不省 walk**：`grep max_results=1` 仍把整棵树遍历完（实测 `modules/` 2257 文件全部 walk 后才
   在子进程内截断），`max_results` 只截结果不截遍历。参见 `_run_grep` 先 `_search_iter_files` 全量
   收集 files 再交子进程（`builtin_tools.py` `_run_grep`，`_search_iter_files`）。
3. **结构化遍历无快路**：`list` 仅单层；`glob` 无可复用结构索引；bash 递归列举（`-Recurse` / `/s` /
   `find` / `ls -R` / `dir /s`）不受搜索预算约束，易撞 bash 300s 墙。

### 取证数字与 file:line

- 硬预算常量：`SEARCH_MAX_SCANNED_FILES=20000`、`SEARCH_TIMEOUT_S=20.0`（上限 120s）、
  `SEARCH_MAX_FILE_BYTES=2MB`、`SEARCH_RESULT_MAX_BYTES=200KB`（`builtin_tools.py` 搜索常量段）。
- `DEFAULT_BASH_TIMEOUT_S=300.0`；`MAX_READ_BYTES=4MB`（`_run_read` 命中即 `file_too_large`）。
- 子进程硬超时回收：`_run_search_child`（`subprocess.TimeoutExpired` → kill）。
- 现有契约注释（旧）：搜索面"不依赖本机 ripgrep，保证可复现" → 本次人类批准改为"优先 rg / 缺则 walk /
  结果标 engine"（契约变更见第二章）。
- 加速实测（本仓 `modules/`，同日同机）：
  - 串行 1736ms；`ProcessPool(8)` 1074ms；`ripgrep` 280ms（≈6.19×；**不在 PATH**，本机仅 Trae 捆绑路径
    存在 → 部署不可靠，必须 detect + fallback）。
  - FTS5 trigram：2 字中文 `MATCH` 失效；build 37.8s / 122MB → **不采用**（见 T3）。
- 分页先例：`RouterService.list_sessions` 的 `next_cursor` 分页（`session/http_api.py`；
  用例 `test_r3_list_start_wiring.py` 的"逐页取、覆盖全集且不重复"形态）。

### 影响范围

- 模块：`模块i_EurekaProkaryon`（session 内置工具面）。
- 消费者：所有经 `TOOL_SPECS` 调用 grep/glob/list/read/bash 的 agent（eureka / general / GN-004 /
  Geass / Homura）；`execution.py` / `http_api.py` 仅消费 `TOOL_SPECS`，不改。
- 风险面：搜索安全边界（路径权限 / 符号链接逃逸 / ReDoS）、`read` 小文件语义、bash 既有行为。

## 第二章：修复方案（含冻结组级契约）

### 契约变更记录（旧 → 新）

- 旧契约注释：搜索面"不依赖本机 ripgrep，保证可复现"。
- 新契约：**优先 rg、缺则 walk，结果标 `engine: walk|rg`**。回退路径：`detect_rg()` 找不到任何 rg →
  一律 walk；rg 运行失败（非 0/超时/输出不可解析）→ 静默回退 walk，结果正确不抛错。可复现性由
  "walk 始终是兜底且是语义基准 + rg↔walk 等价性测试"保证。

### T0 统一分页与有界（schema 小改、向后兼容）

- **grep**：新增可选 `cursor`(string|null)、`page_size`(int 1..500，default 100；`max_results` 保留为
  `page_size` 兼容别名)。**命中即早停**：达到 page_size 后停止遍历（walk 在子进程内做，天然省 walk）。
  返回新增 `count` / `truncated` / `truncate_reason` / `next_cursor` / `scanned_files` / `elapsed_ms` /
  `budget:{max_files,timeout_s,result_max_bytes}` / `engine`。游标 = base64(json `{v:1,last_rel,last_line}`)。
  下一页从该点之后继续，不重扫已返回文件内容。**无重叠/无空洞**。
- **glob**：新增 `cursor`、`page_size`(1..1000，default 200)。游标 = base64(json `{v:1,last_rel}`)。
  **向后兼容保留全局字典序输出**（既有 `test_search_tools.py` 钉死 `paths == sorted(paths)`）；
  分页按排序后 `> last_rel` 续取。`scanned_files` / `has_more` / `next_cursor` / `elapsed_ms`。
  （注：`DFS 逐目录 sorted` 与"全局 sorted"在既有用例树等价，但全局 sorted 是既有对外契约，本批
   **保留全局 sorted**、把"改为纯 DFS 顺序"列为未采纳项，理由=会破坏既有测试契约；见第四章残差。）
- **list**：新增 `depth`(0..5，default 1；1=单层保持现语义)、`summary`(bool，default false)、`cursor`、
  `page_size`(1..500)。`summary=true` 返回目录树 + 每目录 `{files,dirs,bytes}` 汇总（廉价一跳），
  受预算约束（max_files / deadline / depth）。返回 `next_cursor`。
- **read**：新增 `offset`(行号 0-based，default 0)、`limit`(行数，default 200，cap 2000)。返回
  `{path,text,offset,limit,total_lines,next_offset,truncated}`。**向后兼容**：小文件（≤limit 且
  ≤256KB）仍返回全文；大文件/超 `MAX_READ_BYTES` 不再 `file_too_large`，改为分页可读（返回首页 +
  `next_offset`）。
- **预算头统一**：所有发现类结果带 `scanned_files` / `returned` / `has_more` / `next_cursor` /
  `elapsed_ms`，让模型知道"扫了多少、还有没有"。

### T1 加速-轻

- **并行 walk+scan（T1-par）**：`ProcessPoolExecutor`，`workers=min(4, os.cpu_count())`；小目录
  （<200 文件或 <2MB）自适应回串行；Windows spawn 安全（worker 为 `builtin_tools` 模块级可 picklable
  函数）；进程池只在 grep/glob 大范围且显式开启（`EUREKA_SEARCH_PARALLEL=1`）时启用；失败自动回退
  串行 walk。**默认关闭**（理由：Windows spawn 开销 + 排序/分页确定性在串行路径更简单；开启后
  自动回退仍可被降级测试覆盖）。RSS 与 `avail≥6144MB` 门复用现有资源常量风格。
- **仓外 path manifest（T1-manifest）**：SQLite（stdlib），路径
  `%LOCALAPPDATA%\eureka\index\<root_hash>\manifest.db`（**仓外，绝不写仓库 / `.eureka/**`**）。表
  `meta(key,value)` + `files(path,mtime_ns,size,is_dir)`。用于 `glob` / `list --summary` 结构查询快路径；
  **内容搜索不用它**。一致性：`meta` 存 `schema_version/root_realpath/built_at/builder_version`；
  TTL(默认 120s) + 抽样 K≤32 比对 mtime/size；stale / 缺失 / 损坏 / `SQLITE_BUSY` / 超预算 → **静默
  回退 walk，不抛错**。构建懒触发、单写者 lockfile、后台低优先级（Windows BELOW_NORMAL）、预算
  ≤5万文件 / ≤120s / ≤512MB，超限 park；连续 2 次失败 → disable。结果标 `source: walk|manifest`、`stale`。

### T2 rg 快路（T2-rg，人类已批）

- 探测顺序：`EUREKA_RG_PATH` env → `shutil.which("rg")` → 已知捆绑路径探测；找不到 → walk（**不硬编码
  Trae 路径为唯一依赖**）。
- 用时：`subprocess` arg-list（**禁 shell**）、`creationflags=CREATE_NO_WINDOW`、`--max-filesize`、
  `--max-count`、stdout 读满 200KB 即 kill、只传已授权 root（进程外先做 `_search_path_allowed` 校验 +
  结果逐条再校验）、超时墙复用 `SEARCH_TIMEOUT`。结果标 `engine: walk|rg`。
- **必须有 rg↔walk 等价性测试**（同 pattern/范围命中集合比对，允许已记录口径差异：二进制文件、非 UTF-8
  编码文件）。

### T3（明确不做）

- 不引入 FTS5 / Tantivy / git grep。理由：FTS5 trigram 对 2 字中文 `MATCH` 失效、build 37.8s/122MB；
  Tantivy 过重；git grep 仅 tracked-only。防止后续误加。

### bash 软护栏（自洽、不夺手段）

- 识别递归列举类命令（`-Recurse`、`/s`、`find `、`ls -R`、`dir /s`）：对这类命令用**较短默认墙**
  （60s，`EUREKA_BASH_LIST_TIMEOUT_S` 可覆写），并在结果里附一行
  `hint: 结构列举建议用 glob/list --depth/summary（有分页、有预算，不会撞 300s 墙）`。
  **不硬禁 bash**；普通命令行为不变。

### 替代方案与否决理由

- 纯父进程匹配（去掉子进程）以便早停：否决——牺牲 ReDoS 硬超时安全（`_run_search_child` 的 kill 能力）
  且既有 `test_grep_child_timeout_no_orphan` 依赖子进程。
- FTS5 / Tantivy / git grep：见 T3。
- glob 改纯 DFS 顺序：否决——破坏既有 `test_search_tools.py` 的 `paths == sorted(paths)` 契约。

### 风险评估

- `read` 分页需保证小文件语义逐字不变（小文件全文 + 无 `offset/limit` 时返回全文）。
- 子进程 walk 安全（reparse / junction / 路径归属）必须与父进程旧逻辑等价；父进程对返回 `rel` 再做
  `_search_path_allowed` 与 `_search_within` 纵深校验。
- rg / manifest / 并行三路均为"可失败、失败回退 walk"，任何一路异常不得抛出。
- 既有测试必须全绿（`test_search_tools.py` / `test_r3_list_start_wiring.py` /
  `test_builtin_tools_agent.py` / `test_governance_file_tools.py`）。

## 第三章：实现步骤

- [ ] 1. `search_manifest.py`（Leaf A）：仓外 SQLite manifest，`query_paths(root, exclude_names, ...)`
      返回 `{available, stale, entries|None, reason}`；懒构建、TTL、抽样、失败回退；配套红先证测试。
- [ ] 2. `search_engine.py`（Leaf B）：`detect_rg()` + `rg_search(...)` 返回
      `{engine:'rg', raw|matches, truncated, ...}` 或 `{engine:'unavailable'}`；禁 shell、无窗、超时 kill；
      配套红先证测试 + rg↔walk 等价性测试。
- [ ] 3. `builtin_tools.py`：
      - grep 子进程 walk 化（早停 + 游标续页 + `budget` 头 + `engine`）；
      - glob 加 `cursor`/`page_size`（保留全局 sorted）+ budget 头；
      - list 加 `depth`/`summary`/`cursor`/`page_size`（含 manifest 快路 + walk 回退）；
      - read 加 `offset`/`limit`/`total_lines`/`next_offset`（大文件分页化）；
      - rg 接入（`search_engine`，失败回退 walk）；
      - 并行路径（`EUREKA_SEARCH_PARALLEL`，默认关，失败回退）；
      - bash 递归列举软护栏（短墙 + hint，不硬禁）；
      - schema（`_BASE_TOOL_SPECS`）新增参数；`_BASE_TOOL_SPECS` 的 list/grep/glob/read 描述更新。
- [ ] 4. 新增测试：`test_search_pagination.py`（无重叠无空洞）、`test_search_early_stop.py`
      （早停省 walk）、`test_search_degrade.py`（rg 缺失 / manifest 损坏 / 并行失败 → 回退 walk）、
      `test_bash_recursive_guard.py`。
- [ ] 5. 全量目标测试 + A/B 回归 + 降级验证 + 三值标注。

## 第四章：预期效果与回滚

### 验证方式

- 目标测试：`python -m pytest test_search_tools.py test_r3_list_start_wiring.py
  test_builtin_tools_agent.py test_governance_file_tools.py test_search_pagination.py
  test_search_early_stop.py test_search_degrade.py test_search_manifest.py test_search_engine.py
  test_bash_recursive_guard.py`（单案 ≤120s、整轮 ≤5min；必要时 `-k` 分片）。
- 分页无重叠无空洞：N 条命中、逐页取、断言覆盖全集且不重复（仿 `test_r3_list_start_wiring`）。
- A/B 回归（≥3 样本窗口）：`grep def modules/`、`glob **/*.py 根`、`list --summary 根`、`read 大文件`、
  `grep cursor 逐页取完 modules/`；记录 `scanned_files / elapsed_ms / returned / 首屏延迟 / 取完全部所需页数`。
  early-stop 与并行带来的变化如实写；未改善项不得美化。
- 降级：模拟 rg 不存在、manifest 损坏/过期、并行失败 → 均回退 walk 且结果正确、不抛错。

### 预期效果

- 大结果可分页续取，无重叠无空洞；`read` 大文件不再 `file_too_large`。
- literal/早停路径 `scanned_files` 显著下降（`max_results=1` 不再扫满全树）。
- rg 可用时内容搜索快数倍；manifest 可用时结构查询跳 walk。
- 三条快路均可失败回退 walk，行为正确性不以快路为前提。

### 回滚方案

- 单文件回滚：`git checkout -- builtin_tools.py`（若 Git 不可用，按本仓备份策略恢复改前快照）；
  删除新增 `search_manifest.py` / `search_engine.py` 及新增测试文件。
- 行为级回退：rg / manifest / 并行三路均可通过 env（`EUREKA_RG_PATH` 置空 + 无 PATH rg、
  `EUREKA_SEARCH_MANIFEST=0`、`EUREKA_SEARCH_PARALLEL=0`）关闭，回到纯 walk；`read` 分页在小文件路径
  完全向后兼容。
- 契约级回退：若分页契约引发下游冲突，保留旧字段（`match_count` / `count` / `path` / `text`）与旧行为，
  仅以新增字段（add-only）暴露分页，必要时按规则呈人类裁决。

### 未采纳 / 残差（如实登记）

- glob 纯 DFS 顺序：未采纳（保全局 sorted 以不破坏既有契约）。
- 真并行默认启用：默认关（Windows spawn 开销 + 确定性；opt-in 且可回退）。
- 跨引擎（rg ↔ walk）游标续页：rg 路径仅在首页/无游标时启用；带游标续页统一走 walk 保证顺序一致
  （或游标记录 engine 并在不一致时走 walk 基准）——实现与验证见第三章。

---

## 第五章：实测结果与三值标注（收口）

### 测试（全绿，记录于本机同次运行）

`python -m pytest test_search_tools.py test_r3_list_start_wiring.py test_builtin_tools_agent.py
test_governance_file_tools.py test_search_pagination.py test_search_early_stop.py
test_search_degrade.py test_search_manifest.py test_search_engine.py test_bash_recursive_guard.py
test_task_bash.py test_bash_p0_hardening.py -q`

结果：**204 passed**（≈14.8s）。含新增分页(无重叠无空洞)/早停/降级/bash 护栏用例，及既有四个目标测试全绿。

### A/B 回归（本仓 `modules/`，同日同机；改前=旧「全量 walk 后截断」，改后=早停+分页）

| 查询 | 改前（等价旧行为） | 改后 | 说明 |
|---|---|---|---|
| `grep def modules/` page_size=1 | 扫全树 2285 文件 | scanned=3, 72ms, returned=1 | 早停极大省 walk |
| `grep def` page_size=10 | 2285 | scanned=3, 74ms, returned=10 | 同上 |
| `grep def` page_size=100 | 2285 | scanned=4, 95ms, returned=100 | 同上 |
| `grep def` page_size=500 | 2285 | scanned=363, 236ms, returned=500 | 命中多，扫描增多 |
| `grep cursor` 逐页取完 modules/ | 单次截断，无法取完 | 12 页 / 1136 条 / 总计≈1985ms | 无重叠无空洞（用例钉死）|
| `glob **/*.py modules/` page_size=200 | 全量 walk | scanned=2285, 808ms, has_more | glob 保全局 sorted，未做早停（见残差）|
| `list --summary depth=2 根` | 无此能力 | files=572 dirs=197 scanned=769, 8.9ms | 廉价一跳 |
| `read router.py` 全文 vs 首页 | 126202 字符(~31550 tok) | 首页 6975 字符(~1743 tok, next_offset=200) | 整读→分页，首屏↓约18× |
| rg 小结果查询（6 命中）| walk 702ms, scanned=2285 | rg 310.7ms, scanned=1 | rg≈2.3×（补 excludes 后；早先未套排除致 7.7s，已修）|

**如实说明**：rg 在「命中数超过一页」时被丢弃并回退 walk（保分页顺序一致），故大结果查询无 rg 加速；
rg 加速只对「结果 ≤ 一页」的查询生效。glob 无早停（保全局字典序契约），其 scanned 恒为全树。

### 降级验证（全部回退 walk、结果正确、不抛错）

- rg 缺失 / `rg_search` 返回 unavailable → walk（`test_rg_unavailable_falls_back_to_walk`）。
- rg 返回 truncated（结果超页）→ 丢弃、walk（`test_rg_truncated_is_discarded_for_walk`）。
- rg 完整结果 → engine=rg（`test_rg_complete_fast_path`）。
- manifest 抛异常 / unavailable → walk（`test_manifest_error_falls_back_to_walk`、
  `test_manifest_unavailable_falls_back_to_walk`）；manifest available → source=manifest
  （`test_manifest_available_used`）。
- 并行进程池启动失败 → 回退 walk（`test_parallel_failure_falls_back_to_walk`）。

### 与并发写者的整合说明（重要）

本次实现期间，`builtin_tools.py` 被另一路写者并发改动：`_run_read` 已被升级为 read v2
（offset/limit/line_numbers/encoding，`_slice_read_text`/`_decode_read_bytes` 等），`_run_bash`
已被重构为 argv/script 形态（`_validate_bash_spec`）。本实现**保留其成果**，仅在其上做 additive
整合：`_run_read` 大文件 >MAX_READ_BYTES 改为分页可读（`_read_windowed` 流式 + `next_offset`），
`_run_bash` 增加递归列举软护栏（`recursive_listing` + hint）。未回退/覆盖这些并发改动。

### 连带改的既有测试（连带论证）

- `test_search_tools.py::test_specs_required_fields`：原断言 grep/glob/list 的 schema 属性集**精确相等**；
  本批为分页**新增** `page_size`/`cursor`（list 另加 `depth`/`summary`）。schema 为 add-only 扩展，
  该断言必须随 schema 更新（非放宽语义）。已在测试中改为新属性集。

### 三值标注

- **已绿**：分页（grep/glob/list/read，无重叠无空洞）；grep 早停省 walk；rg 快路（含 excludes，失败回退）；
  manifest 结构快路（失败回退）；并行字面量快路（opt-in，失败回退）；bash 递归列举软护栏；既有四个目标
  测试 + leaf 新增测试全绿（204 passed）。
- **仍缺/未采纳（残差）**：
  1. **rg 默认关闭**（`EUREKA_SEARCH_RG=1` 或显式 `EUREKA_RG_PATH` 启用）。理由：既有 `test_search_tools.py`
     的有界预算用例（`EUREKA_SEARCH_MAX_FILES` 等）与 mbcs/二进制语义钉死 walk 行为，rg 默认开会改变
     scanned/预算截断语义与 GBK 命中。默认开需先扩/改这些用例 → 交人类裁决。
  2. **glob 未做早停**（保留全局 sorted 契约）；分页按排序 `> last_rel`，每页需全量 walk。manifest 启用时
     可跳 walk。
  3. **并行默认关闭**（`EUREKA_SEARCH_PARALLEL=1` opt-in）。真并行提速未在本机默认路径实测；仅验证失败回退。
  4. **read** 首屏分页复用其它写者 read v2；>MAX_READ_BYTES 走 utf-8 流式（不特殊处理 GBK 大文件）。
- **当前不可判定**：无。

### 回滚点

删除 `search_manifest.py` / `search_engine.py` 及新增测试；`builtin_tools.py` 按改前快照/`git checkout`
恢复；行为级回退见第四章 env 开关（rg/manifest/parallel 置空即纯 walk；read 小文件完全向后兼容）。

### 独立复核（另请独立方，不自闭合）与缺陷修复

独立复核（read-only，另一 subagent）结论：**默认路径 PASS；opt-in 快路发现 2 处已复现正确性缺陷**，遂修复并补回归：

- ① 并行 opt-in 丢结果（中高，opt-in）：原 `_parallel_grep_literal` 按 `_search_iter_files` 的非全局顺序在 200 文件处截断收集，父层却按全局 `(rel,line)` 排序写游标 → 漏结果。**修复**：收集**全部**文件（受 max_files 预算）且**不早停截断匹配**，由父层全局排序+分页；engine 标 `parallel`。回归 `test_parallel_collects_all_files_no_gap`（另一子目录文件不丢、分页无空洞）。
- ② manifest 快路忽略请求子目录（中，opt-in）：对 root 建索引却不按 `rel` base 过滤 → 越界返回。**修复**：加 base 前缀收窄（root 时 rel∈{"", "."}）。回归 `test_manifest_respects_requested_base`。
- ③ `_search_fit_bytes` 字节兜底改 cursor（低，潜在）：**修复**：grep/glob 改为 fit 之后基于最终页最后一条重算 `next_cursor`（避免漏页）。
- ④ 大文件 read 忽略 `line_numbers`（低）：**修复**：`_read_windowed(line_numbers=)` 大文件分支加行号前缀（实测 `1: line 0 ...`）。
- ⑤ `READ_LIMIT_CAP=2000` 未强制（低）：**修复**：`_run_read` 对 limit 做 `min(limit, READ_LIMIT_CAP)`。
- ⑥ 文档/实现措辞差异（低）：据实澄清——manifest「过期」为同步 rebuild 后继续用（结果正确，非回退 walk）；manifest 快路本批仅接 `glob`（未接 `list --summary`，list summary 走 walk 且有界）；`<2MB 自适应回串行`未单独实现（并行按文件数≥200 opt-in）；list depth 实现夹取 1..5。

复核后复跑：`test_search_degrade.py`（含两处新回归）+ 全量 12 文件 **206 passed**。

### 第二轮独立复验（③ 修复）与最终状态

上一轮复核将 ③（`_search_fit_bytes` 后游标/字段）判 FAIL（同一 list 别名 + `has_more` 未回置）。**已修复**：
- grep/glob：`original_len` 快照 + fit 后 `len(final) < original_len` → `has_more=True`、`reason="bytes"`、基于最终页最后一条重算 `next_cursor`；`returned`/`count`/`match_count` 同步为最终长度。
- 并行：文件收集若被 `state["truncated"]`（max_files/deadline）截断 → 返回 None 回退 walk（不返回部分结果）。
- 追加修复复核指出的「小 `EUREKA_SEARCH_MAX_FILES` + 续页」静默卡死：`_walk_files` 跳过游标前缀时**不计入 scanned 预算**。
- 新增回归：`test_glob_byte_fit_keeps_cursor_no_gap`、`test_grep_small_budget_with_cursor_still_progresses`、`test_parallel_collects_all_files_no_gap`、`test_manifest_respects_requested_base`。

独立复核复验结论：**① ② ③ ④ ⑤ 全部 PASS**，真实常量（glob 大页长 rel；grep parallel 长行）逐页 1000/1000、430/430 无重复无漏页、字段保真；**「可交主线程验收」**（复核方不代为闭合）。

**最终验收**：12 目标文件 **208 passed**（≈17.1s）。

**遗留残差（复核方认可「低」/默认不可达）**：
- 并行 opt-in 收集全部匹配时 `executor.map` 循环无 deadline 检查（默认关；仅风险，不影响正确性）。
- 其余残差见上「三值标注」：rg 默认关、glob 无早停、并行默认关、manifest 仅接 glob、`<2MB 自适应`未单列。

**三值终态**：已绿=契约 1–7 默认路径 + ①②③④⑤ opt-in 缺陷修复；仍缺=上述默认关闭策略与早期优化项；当前不可判定=无。

---

## 第六章：人类二次裁决落地（manifest 默认开 / glob 早停 / list-summary 接 manifest）

### 决策落地（默认开关表）

| 快路 | 默认 | 显式关闭 | 说明 |
|---|---|---|---|
| manifest（结构索引） | **ON** | `EUREKA_SEARCH_MANIFEST=0/false/no/off` | 人类裁决 2026-12-07 |
| ripgrep（内容快路） | OFF | — | 保持默认关（既有有界预算/编码用例钉死 walk 语义） |
| 并行字面量 | OFF | — | opt-in `EUREKA_SEARCH_PARALLEL=1` |

manifest 默认开仍满足硬约束：**懒构建（import 不建）、后台低优先级（THREAD_PRIORITY_BELOW_NORMAL）、单写者 lockfile、预算（≤5万文件 / ≤120s / ≤512MB）、`avail≥6144MB` 门、TTL+抽样、stale/缺失/损坏/超预算/SQLITE_BUSY → 静默回退 walk、查询主链路从不等待构建**。
实现要点：新增 `query_paths_nonblocking`（新鲜→manifest；否则立即返回 walk + 调度后台构建，绝不内联构建）；per-root 失败/disable + 30s 构建冷却（避免大 root 反复触发注定超预算的构建，且不误伤小 root）；陈旧锁回收（构建进程被杀后 300s 自动回收）；构建期套用默认排除（manifest 视图 == walk 视图，且使有界 root 可建）。root 原始约 9.8 万条目 > 5 万预算 → root 只会 park（walk），小 root 正常。

### glob 语义变更（v2）

`glob` 命中 `page_size` 即**停止遍历**（早停），`next_cursor` 续页；顺序 = **确定性 DFS（全局 rel 有序）**；不再一次返回全部匹配。schema description 已更新。既有断言 `paths == sorted(paths)` 仍成立（本实现全局有序），无需改断言。

### 最新 A/B（本机同日；`REPO_ROOT=/` 与合成树）

- **#1 glob `**/*.py`（根）全量翻页**：walk 总 **3255**、唯一 **3255**、9 页、无重复；与 `os.walk` 计数 3255 一致；manifest 默认开下总 **3255**（root 超预算→walk），`set 相等=True`。
- **#4 glob 早停**：`page_size=1` 首页 scanned=3892 vs 全量 scanned=103812（≈27×↓），has_more=True、cursor 可取完。
- **#3 glob 走 manifest（合成 6400 文件）**：walk 首页 count=1000 scanned=1001 wall=103ms；manifest count=1000 scanned=**0** wall=120ms；全新 root 首查 source=walk 92.8ms（不阻塞构建），后台 ready 后 source=manifest 29.1ms。
- **#3 list --summary（合成 6400 文件 depth=5）**：walk scanned=7072 files=6400 dirs=672 wall=92.4ms；manifest source=manifest files/dirs/bytes **全等** wall=79.8ms（快约14%；小/快盘下 walk 本已廉价）。真实 `modules/` depth=2：walk 5.3ms / manifest 9.6ms（小树，walk 更省；manifest 价值在深/大树的多次查询）。
- **#6 资源**：build `modules/` 2536 条目 74ms；合成 7072 条目 165ms、db≈472KB、进程 RSS 增量≈3.8MB；均远低于预算；查询不阻塞（首查不等构建）。

### 降级复验

- manifest 默认开但 **db 损坏** → glob `source=walk`、结果正确、不抛（ab3 实测 + 测试 `test_corrupt_db_falls_back_without_crash`）。
- manifest 缺失/stale/超预算/SQLITE_BUSY/锁 → `query_paths_nonblocking` 立即 walk（非阻塞）；`test_search_degrade.py` 全绿。
- rg 默认关 / 缺失 → walk；parallel 默认关 / 启动失败 → walk（既有用例）。

### 全量测试（默认 manifest=ON）

`python -m pytest .`（session 目录，整轮 178.8s ≤ 5min）→ **1032 passed, 1 skipped**。

### 连带改的既有测试（如实说明，非放宽）

1. `test_read_v2.py::test_file_too_large_rejected` → `test_large_file_is_paginated_not_rejected`：旧测试钉「>4MB = file_too_large」，与人类批准的「大文件分页可读」契约冲突；改为断言 `large_file=True` + `truncated` + `next_offset`。
2. `test_search_degrade.py`：manifest 快路改走非阻塞 `query_paths_nonblocking`，monkeypatch 目标同步更新（4 处）。
3. `test_search_early_stop.py::test_glob_early_stop_reduces_scanned`：固定 `EUREKA_SEARCH_MANIFEST=0` 以测 walk 早停的 `scanned`（默认开会中途切 manifest，导致比较失效）。
新增：`test_search_manifest_integration.py`（默认 enabled / 非阻塞不内联构建 / glob 与 list-summary 走 manifest 且与 walk 等值）、glob 早停用例。

### 残差（如实）

- 真实仓库 root（≈9.8 万条目）超 5 万预算 → manifest 对 root 仅 park（walk）；manifest 快路径对**有界 root/会话根**生效，对超大 root 不生效（per-root，不误伤小 root）。若需 root 级生效，须扩默认排除集合或提预算——涉及与 walk 视图一致性，交人类裁决。
- glob manifest 首页 wall 在小树 ≈ walk（manifest 读全表）；优势体现在 `scanned=0`（不做 FS 遍历）与深/大树多次查询。
- rg / parallel 仍默认关（既有用例钉死 walk 语义；如需默认开须先改这些用例）。

### 叶 task_id 台账（本批）

- 无新增叶；本批由 group lead 直接整合（manifest 非阻塞化 + glob 早停 + list-summary 接入 + 测试/文档）。
- 历史叶：Leaf A `ses_daf418666ffenZlDgvYBbAfMLF`（manifest）、Leaf B `ses_daf4130afffeZS8eE1X4IGs5Kq`（rg）、独立复核方 `ses_daf218bf3ffewLUjFt9XUhpMv6`。

### 第二轮独立复核（①②）与修复

复核确认 1–5 PASS、全量 1032/1skip；并指出两处 manifest↔walk 一致性差异，已修复：
- **① base 位于排除目录内时分叉（低-中）**：`glob path="node_modules"` 旧会因 manifest 构建已裁掉该目录而返回空，与 walk「显式指向排除目录内仍可搜」冲突。**修复**：新增 `_base_in_excluded(base_rel, exclude)`；glob 与 list-summary 的 manifest 分支若 base 在某排除目录内则**回退 walk**。回归 `test_glob_base_inside_excluded_falls_back_to_walk`。
- **② list-summary 结构不等价（低）**：原 manifest 分支按全局路径排序、dirs 键集与 walk 不同。**修复**：`_list_summary_from_manifest` 改为**逐字模拟 `_list_walk_tree`**（同排序 = 每目录 dirs 先/再 name、同 DFS 栈、同 dirs 键、同 totals）。回归 `test_list_summary_manifest_structure_matches_walk`（tree 顺序 + dirs 键值 + totals 全等）。
- 复核数字更正：根 `**/*.py` 实测 **3256**（与我 os.walk 计数一致；前次 3255 为取样时点差异，非缺陷）。
- 复核澄清（已在残差登记）：glob 的「命中 page_size 即停」**仅 walk 分支**成立；manifest 分支为整表过滤（无 FS 遍历，`scanned=0`）。root 超 5 万预算 → 每 root 两次有界构建后 park→walk（不误伤小 root）。

修复后目标测试（pagination/degrade/tools/early-stop/manifest-integration）**79 passed**。

### 第三轮复核（list-summary 预算口径）修复

复核提出「list-summary 在 20001–50000 条目 root 上 manifest 不受 walk `max_files`(默认2万) 约束 → truncated 语义不一致（更完整、非丢数据）」。**已修复**：`_list_summary_from_manifest` 增 `max_files` 参数，按 `_list_walk_tree` **相同控制流/相同预算截断**（含排队目录空统计行为），返回 `scanned`/`truncated`；`_run_list` manifest 分支透传 `state["max_files"]` 并用其 `scanned`/`truncated`。回归 `test_list_summary_manifest_matches_walk_under_budget`（小 `EUREKA_SEARCH_MAX_FILES` 下 tree/dirs/totals/truncated/scanned 全等）。

全量最终：`python -m pytest .`（默认 manifest=ON）→ **1035 passed, 1 skipped**（≈180s）。

### 最终残差登记（复核认可，低危）

- manifest summary 分支未镜像 walk 的 `deadline`/`halt`（walk 有超时/取消截断，manifest 分支一次读完 ≤5万条目即返回）。条目上界有界、实测毫秒级，极端慢盘/会话取消下建议后续对齐。
- glob manifest 分支为整表过滤、非早停（已在残差登记；walk 分支才「命中即停」）。
- `_list_summary_from_manifest` 的 `exclude` 形参保留未用（纯签名整洁）。
- 根（约 9.8 万原始条目 > 5 万预算）→ manifest 仅 park→walk（per-root，不误伤小 root）。

独立复核最终结论：①② PASS、预算口径 PASS、全量 **1035 passed / 1 skipped**、可交主线程验收（复核方不代为闭合）。

---

## 第七章：glob 全量 O(n²) 修复（manifest 分片 + SQL 游标分页）

### 问题（真实残差）
旧 glob 全量翻页即使走 manifest 也是「读全部 entries 再 Python 过滤/切片」，walk 路径则「从根重走再 `rel<resume_rel continue`」——稀疏匹配 × 大根时**全量枚举 O(n²)**（实测根 `**/*.py`：17 页 / 3256 结果 / scanned_sum=89086 / **15.4s**）。

### 修复
1. **manifest 分片（schema v2）**：`files(path PK, name, mtime_ns, size, is_dir, shard)` + `shards(shard,status,built_at,count)` + `meta(expected_shards/exclude_sig/...)`。**按顶层目录分片**，每片独立预算（`DEFAULT_MAX_FILES=50000`，`EUREKA_SEARCH_MANIFEST_MAX_FILES` 可覆写）。超预算片标 `over_budget` 并**跳过该片**（其余片仍持久化）；>`5万` 根不再整根 park。实测根 31 片全 ok、98,076 条目、build=2072ms、RSS 增量≈49MB。
2. **SQL 有序游标分页** `glob_page`：`SELECT path FROM files WHERE is_dir=0 [AND 前缀] [AND path > :cursor] [AND <pat 谓词>] ORDER BY path LIMIT :page+1`。每页从 cursor 起按 PK 顺序扫描至凑够 page 条 → **每页 O(局部密度)，不随页码线性增长**。`list --summary` 用 `summary_rows`（按 base 取行，`_list_summary_from_manifest` 镜像 walk）。
3. **glob→SQLite 翻译（保守，正确性优先）**：仅翻译 ① 无 `/` 整段模式（`*.py`/`**.py`）② 前导 `**/` 后的单段（`**/*.py`、`**/test_*.py`）→ 对 `name` 列 `GLOB`。**含单层 `/` 的（如 `src/*.py`）不可消除 `*` 跨 `/` 差异 → 回退 walk**。
4. 分片就绪语义：base==root 需**全部片 ok**；base 在某顶层片内需**该片 ok**；未就绪/超预算/stale/损坏/不可翻译 → 该 base **回退 walk**（不阻塞，后台调度构建）。`query_paths` 同步 available 仅在全部片 ok（fail-closed）。

### 逐页 A/B（根 `D:\eureka_agent`，`**/*.py`，page_size=200，manifest ready）

| 路径 | 页数 | 总数 | 唯一 | scanned_sum | 墙钟 | 逐页 elapsed |
|---|---|---|---|---|---|---|
| 旧（walk 重走） | 17 | 3256 | 3256 | 89086 | **11924ms** | 随页码增长 |
| 新（manifest SQL） | 17 | **3256=oracle** | **3256** | **0** | **129.4ms** | 4–15ms **基本持平**（page2..N max−min≈11.5ms） |

manifest 全集 == walk 全集 == `os.walk` 3256（无重复无空洞）。≈**92×** 提速。

### 分片/回退验证（#3/#4）
- `modules/` 以 `max_files=200` 建：**19 片（15 ok / 4 over_budget）**，build 157ms；**ok 片** glob→`source=manifest`、**over 片**→`source=walk`(216)、**根**→`source=walk`（非全 ok）。分片可建 + 子树粒度回退 ✓。
- 不可翻译 `src/*.py` → `source=walk`；`**/*.py`/`*.py` → `source=manifest`；缺失 db → `source=walk`。

### 全量测试
`python -m pytest .`（session，默认 manifest=ON）→ **1035 passed, 1 skipped**（≈177s）。新增 3 回归（SQL 分页无空洞 / 不可翻译→walk / 分片 over→walk）。

### 连带改的既有测试（如实）
- `test_search_manifest.py`：schema 断言随 v2（`files` 增 `name`/`shard`）；`test_budget_exceeded_falls_back` 不再断言「无 db」（分片下 ok 片会持久化，根级仍 walk）。
- `test_search_degrade.py`：4 处 manifest 用例由 `query_paths_nonblocking`/`entries` 迁移到 `glob_page`/`paths`（glob 快路改用 SQL 分页访问器）。

### 残差（如实）
- SQL 用 `name GLOB '*.py'`（前导通配）不能命中 B 树索引前缀，靠「从 cursor 顺序扫描至凑够 page」，每页 ≈ 局部密度线性（实测 4–15ms 持平，非 O(n²)）；非严格 `O(log n)` 索引 seek。
- 含单层 `/` 的 glob 模式（`src/*.py` 等）走 walk（保正确性）。
- 某顶层片单枝 > per-shard 预算 → 该片 over_budget → 根级 walk（真实 repo 最大顶层片 23316 < 50000，根可全 manifest）。要支撑更大单枝需递归再分片（后续）。
- `query_paths` 同步会读全部行（仅 warm/测试用）；`_manifest_nonblocking` / `_glob_match_dp` 现为未使用（dead-code 清理后续）。
- manifest summary 仍读 base 全部行（一次性、有界）；不镜像 walk 的 deadline/halt（低）。

### 第三轮独立复核（O(n²)/分片）与残差

独立复核：#1 全量、#2 逐页持平、#3 无空洞、#4 分片、#5 回退、#6 正确性审查、#7 不破坏——**全 PASS**；实测根 `**/*.py` manifest 逐页 **115.6ms vs walk 11862.9ms（≈102.6×）**，页2..N elapsed 2–12ms 持平、scanned=0、3256=3256=oracle 无重复无空洞；分片 19（15 ok/4 over）ok→manifest、over→walk、根→walk；不可翻译/缺失/损坏/stale→walk。可交主线程验收。

**登记低危残差（复核列出，均不影响稳定树正确性）**：
1. 新顶层目录在 TTL(120s) 内根级 manifest 看不到新增分片（TTL+抽样固有；TTL 到期自愈；子 base 首段片不在 shards 则正确回退 walk）。
2. 含 over_budget 片的 root：incomplete 计 failure→2 次后 per-root disable→ok 片过 TTL 也退化 walk（正确但不快；默认 5万预算下真实 repo 无 over 片）。
3. `_glob_to_sql` 仅 `[!..]`→`[^..]`；直接写 `[^..]` 与 walk 取反口径不同（项目约定 `[!..]`）。
4. 病态 `**/` 单独模式：SQL 规约 `1=1`（全部），walk 为空（正常 `**/*.py`/`*.py` 已验等价）。
5. cursor 仅存 path、未绑定 db 代际；分页中途重建理论上有极小概率漏/多（建议后续把代际写入 cursor）。
