# h14/g 组报告 · 锚点星座真实管线（稳定语料复跑）

- 生成日期：2026-11-16（UTC `2026-11-16T15:07Z` 适配器复跑）
- 证据根：`test_reports/f37/hsg/h14/g/`
- 组契约：`GROUP_CONTRACT.md` §9（稳定语料 oracle v2）
- 当前数据快照：`modules/模块13_Homura-s-gun锚点契约/ui/data/real_snapshot.json`（schema `hsg-real-snapshot/v1`）
- 固定 oracle：`test_reports/f37/hsg/h14/g/oracle_frozen.json`（schema `hsg-oracle/v1`）
- 独立审计源：`test_reports/f37/anchor_audit/full44/state44.json`

本报告只陈述可复算数字；所有结论可由列出的命令与证据文件重新计算。

## 1. 目标

把已冻结样张 `test_reports/f37/hsg/h14/e/sample/index.html` 产品化为模块13 的真实数据页，数据只来自真实 `anchor-header` 扫描链，UI 只读，独立复算与机器测试覆盖数据、状态语义、拒绝路径与页面冒烟。

## 2. 架构链

```
anchor-header 文档（44 篇）
  -> extractors.header_declared.extract_declared
  -> core.api.AnchorLeaf（claim={}，content_hash=整文档字节 sha256）
  -> core.state_vector.StateVectorFolder.from_leaves
  -> core.fold.fold_constellation / core.merkle.merkle_root
  -> views.registry.build_view（五视图）
  -> ui/data/real_snapshot.json（producer 唯一写者）
  -> ui/constellation.html + ui/src/real_model.js + ui/src/constellation.js（只读消费者）
```

- producer：`modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py`
- UI 数据源唯一：`./data/real_snapshot.json`（`fetch(..., {cache:'no-store'})`）
- 独立复算：`test_reports/f37/hsg/h14/g/run_g5.py`，不导入 producer，直接复用 core/extractors/views 从 44 篇重新计算。

## 3. 44 篇语料（稳定语料复跑后）

| 指标 | 值 |
|---|---|
| documents / claims | 44 / 44 |
| carrier | header 44 / anchor 0 / dual 0 / none 0 |
| position_ok | 44 |
| claim_type | closure 30 / evidence 14 |
| status | closed 32 / declared 11 / unverified 1 |
| families | state 36 / craft 5 / structural 3 |
| authority | human 35 / gn004 8 / none 1 |
| settled | settled 32 / open 11 / unknown 1 / conflict 0 |
| evidence_present | 44 |

整树 state（`from_leaves(44)`）：

```json
{"I":"intact","V":"suspect(1)","C":"complete","S":"open(1)"}
```

state_counts（按 leaf 归一化 token 统计）：

```json
{
  "I": {"intact": 43, "unknown": 1},
  "V": {"valid": 32, "suspect": 12},
  "C": {"complete": 44},
  "S": {"settled": 32, "open": 11, "unknown": 1, "conflict": 0}
}
```

clusters（来自 `fold_constellation`）：

| cluster | members | state | critical | critical_reasons |
|---|---|---|---|---|
| `f37/homura-s-gun::closure` | 30 | `intact/valid/complete/settled` | false | `[]` |
| `f37/homura-s-gun::evidence` | 14 | `intact/suspect(1)/complete/open(1)` | true | `["authority:insufficient"]` |

root：`sha256:874ec35b5d2330d410c391aa4cf0f785c001a90da2194447c5c03c4aa2d309a8`

views（nodes / edges）：

| view | nodes | edges |
|---|---|---|
| constellation | 46 | 44 |
| task | 47 | 46 |
| evidence | 101 | 228 |
| time | 46 | 87 |
| responsibility | 50 | 95 |

## 4. oracle v2（pin + state44 双源，drift = 0）

producer `--selfcheck` 现在硬断言两件事：

1. pinned oracle：`g/oracle_frozen.json` 的 `expected` 与 live 快照逐字段相等（`oracle.status == "match"`）；
2. 独立审计交叉核对：`full44/state44.json` 的 44 行逐篇 `status / generation / document_bytes_sha256 / state_vector`，以及 `counts / state_counts / folder_state` 与快照一致（`audit_crosscheck.status == "match"`，diff 为空）。

实测（`selfcheck.json`）：

- producer exit 0；`oracle.status = match`，`diff_count = 0`；
- `audit_crosscheck.status = match`，`rows = 44`，`diff_count = 0`；
- `ui/data/real_snapshot.json` 内的 `oracle` / `audit_crosscheck` 块与 producer 输出一致（harness 检查 `snapshot_agrees_with_producer = true`）。

oracle 变更纪律：语料再变化时重新钉 pin（记录 before/after diff），不得让 drift 静默，不得按 live 改 pin 而不留痕。

## 5. UI 状态矩阵（O2 独立验证）

证据：`ui_state_matrix.json`（schema `hsg-ui-state-matrix/v1`），验证对象是最终快照（`root sha256:874ec35b...`，`generated_at 2026-11-16T14:57:13Z`）。

| 项 | 结果 |
|---|---|
| 状态分组（只读 `member.state.S`） | closed 32 / open 11 / undecidable 1（合计 44） |
| `status` 与分组不一致 | 0 |
| V 分布 | valid 32 / suspect 12 / unknown 0 |
| V 非 valid 数 | 12（closed 0；declared 11；unverified 1） |
| families（来自 members） | state 36 / craft 5 / structural 3 |
| craft 行 | 5（4 closed settled；`unfreeze-tune-anchor-purification.md` declared open(1)） |
| `counts` 派生一致性 | documents/claims/families/groups/authority/views 全部一致；groups 合计 44 |
| 假象检查 | `supported_hits = 0`；declared 被标「已闭合」= 0 |
| 静态检查 | 唯一数据源；legacy 0；硬编码计数 0 |
| audit 交叉核对 | `matched = true`（原始 token 含 `suspect(1)` / `open(1)`，归一化后 I/V/C/S 全 agree） |
| node 纯函数 | 40 tests / 40 pass / 0 fail |
| 快照稳定性 | 运行前后 sha256 不变 |

注：`audit_state_counts_agree` 中原始 V/S 两键为 false 是 token 表示差异（`suspect(1)` / `open(1)` 对 `suspect` / `open`），`normalized_agree` 的 I/V/C/S 全为 true；该矩阵文件同时保留两套字段，未把差异掩饰成一致。

## 6. 测试证据

### 6.1 独立复算（第二证据源）

`run_g5.py` 不导入 producer，从 44 篇文档重建：

- 结构相等（9 项）：`counts / state / state_counts / clusters / members / views / root / member_state / state_eq_fold_state`；
- claim 覆盖率（3 项）：`one_claim_per_document`、`total_claims_is_44`、`claims_cover_members`；
- 文档路径唯一（1 项）：`document_paths_unique`；
- oracle v2（2 项）：`oracle_expected_matches_snapshot`（pin.expected 子集逐项 ==，覆盖 documents/claims/carrier/position_ok/claim_type/status/families/authority/settled/evidence_present/state/state_counts/clusters/views/root）、`audit_rows_match_snapshot`（state44 44 行逐篇 status/state/hash/generation + counts/folder_state）。

结果：15 / 15 全部 true（`selfcheck.json::independent_recompute`）。

### 6.2 红先证（11 / 11，两跑制）

证据：`red_first.json`（`case_count = 11`、`passed_count = 11`、`red_passed_count = 11`、`green_passed_count = 11`）。

| 案 | RED 期望 | GREEN |
|---|---|---|
| red-1-legacy-carrier | producer `LEGACY_CARRIER`（exit 2） | — |
| red-2-header-position | producer `HEADER_POSITION_INVALID`（exit 2） | — |
| red-9-multi-claim-header | producer `HEADER_CLAIM_COUNT`（detail.claims = 2） | — |
| red-3-counts-documents | 复算断言失败（44 vs 43） | — |
| red-4-whole-state-settled | 复算断言失败（open(1) vs settled） | — |
| red-5-open-not-closed | `stateGroup({S:settled})` != 未闭合 | 真实 open member = 未闭合 |
| red-6-member-v-valid | 单 member V 桶改写被 member_state 断言捕获 | — |
| red-7-root-and-view | root 改一字符 + 删 time 视图，两断言均失败 | — |
| red-8-static-not-tautological | 注入 `hsg_snapshot` + `documents = 44` 均被检出 | 真实文件 0 命中 |
| red-10-oracle-drift-detected | 内存深拷贝 pin 改坏 `root` 与 `status.closed` 后，oracle 比对报 `root` + `counts.status.closed` 两项 diff | 真实 pin diff = 0 |
| red-11-entry-redirect-detected | 临时副本删掉 `location.replace(...)` 行后入口审计 FAIL（`location_replace_targets_product=false`） | 真实 `ui/index.html` 审计 PASS |

red-10 只改内存深拷贝，不写仓库 pin；red-11 只读 `ui/index.html` 到内存副本，不写仓库文件。

### 6.3 node 纯函数

`node --test modules/模块13_Homura-s-gun锚点契约/ui/tests/real_model.test.mjs`（经 Python subprocess 调 node.exe）：

- tests 40 / pass 40 / fail 0 / cancelled 0 / skipped 0；exit 0（`node_tests.txt`）。

### 6.4 静态审计

`static_check.json`：

- legacy token 命中 0（`hsg_snapshot` / `h14/e/snapshot.json` / `build_snapshot` / `anchor/v1` / `.anchors` / `window.HSG`）；
- 唯一 `fetch()` 目标 `./data/real_snapshot.json`；
- 硬编码计数命中 0；
- `stateGroup` 函数体不引用 `.status`，只读 `state.S`；
- 入口页审计（`entry_page`）：`ui/index.html` 的 meta refresh 指向 `./constellation.html`、`location.replace("./constellation.html"...`、可见 fallback 链接均在，且无 `src/main.js`、无 `data-app="hsg-ui"`、无 legacy token（7/7 true）；
- 产品页标记：`ui/constellation.html` 含 `REAL` 与 `真实管线`（2/2）。

### 6.5 serve 冒烟

`serve_smoke.json`（真实 HTTP，127.0.0.1 随机口 `13254`，`finally` 自 PID 清理；原始请求用 `http.client` **不跟随**重定向，以看到真实 302）：

| 请求 | 结果 |
|---|---|
| `GET /` | **302** → `Location` = `/modules/<模块>/ui/constellation.html` |
| `GET .../ui/index.html` | **302** → 产品页（不再 200 渲染旧页） |
| `GET .../ui/index.html?x=1` | **302** → 产品页 |
| `HEAD .../ui/index.html` | **302** → 产品页 |
| `GET` 产品页 | 200；含 `REAL`/`真实管线`；`data-app="hsg-ui"` 与 `src/main.js` 命中 0；legacy/supported 命中 0 |
| `GET data/real_snapshot.json` | 200；`schema = hsg-real-snapshot/v1`；`documents = 44` |

- 快照 `counts.status = {closed:32, declared:11, unverified:1}`；`state_counts.V = {valid:32, suspect:12}`；
- `views` 五键齐备，且五视图 node/edge 与 pin 完全一致（46/44、47/46、101/228、46/87、50/95）；
- 三个 claim 逐条核对（`gets.snapshot.claims`，`ok=true`）：
  - `h14.task.f37-homura-s-gun`：family `state` / status `closed`；
  - `h14.task.f27-agent-cluster-tree`：family `state` / status `declared`；
  - `h14.task.popper-sword`：family `craft` / status `closed`。
- 两个 JS（经 HTTP 取回）中 `supported` 与 legacy 命中 0；
- 断言 24 / 24 true。

### 6.6 总汇总

`summary.json::overall = PASS`，`exit_code = 0`：

| 步骤 | 状态 |
|---|---|
| selfcheck | PASS（exit 0；oracle match 0；audit match 44 行 / 0 diff） |
| independent_recompute | PASS（15 / 15） |
| red_first | PASS（11 / 11） |
| static_check | PASS（含入口页 7/7、REAL 标记 2/2） |
| node_tests | PASS（40 / 40 / fail 0） |
| serve_smoke | PASS（24 / 24） |

## 7. F40 adapter（唯一入口）

**入口修复复跑（最新，2026-11-16T23:28Z）**：

```text
python test_reports/_harness/test_entry_adapter.py --script test_reports/f37/hsg/h14/g/run_g5.py --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref "entry-fix-h14-g:whole-wall-300s" --evidence-dir test_reports/f37/hsg/h14/g/adapter_run_entry
```

- run_id：`20261116T232808Z_12940`
- 六值：`PASS=1 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`，exit 0
- `wall_actual = 5.224s`（整轮 `wall_actual_total = 5.237s`；case 墙 120s、整轮墙 300s，`wall_trigger = natural_exit`，`wall_violation = false`）
- `child_rss_mb_max = 123.02`，`adapter_rss_mb_max = 27.094`，`avail_mb_min = 11423.5`（阈值 1024MB / 6144MB）
- `orphans = []`（`recorded_pids = [25648]`，`kill_method = null`）
- 证据：`adapter_run_entry/summary.json`、`adapter_run_entry/01_run_g5.py/result.json`、`time_wall.json`、`preflight.json`、`cmd.json`、`stdout.log`、`stderr.log`、`progress.txt`、`resources.json`、`orphans.json`、`adapter.log`

**stable 复跑（历史）**：

```text
python test_reports/_harness/test_entry_adapter.py --script test_reports/f37/hsg/h14/g/run_g5.py --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref "stable-h14-g:whole-wall-300s" --evidence-dir test_reports/f37/hsg/h14/g/adapter_run_stable
```

- run_id：`20261116T150740Z_33664`
- 六值：`PASS=1 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`，exit 0
- `wall_actual = 5.235s`，`wall_actual_total = 5.248s`（case 墙 120s，整轮墙 300s，均未触墙）
- `child_rss_mb_max = 100.371`，`adapter_rss_mb_max = 27.145`，`avail_mb_min = 11747.4`（阈值 1024MB / 6144MB）
- `orphans = []`（`recorded_pids = [18504]`，`kill_method = null`）
- 证据：`adapter_run_stable/summary.json`、`adapter_run_stable/01_run_g5.py/result.json`、`time_wall.json`、`preflight.json`、`cmd.json`、`stdout.log`、`stderr.log`、`progress.txt`、`resources.json`、`orphans.json`、`adapter.log`

未出现 `BLOCKED(resource)`，未放宽任何墙或资源阈值。

## 8. dev 试用

```powershell
python modules/模块13_Homura-s-gun锚点契约/ui/serve.py --port 3192
```

打开输出中的产品页 URL（`/modules/<模块目录>/ui/constellation.html`）；旧入口 `/` 与 `/modules/<模块目录>/ui/index.html` 现在都是 **302 → 产品页**（`ui/index.html` 自身也带 meta refresh + `location.replace` 兜底，直接以 file 方式打开也会跳转）。数据异常时重跑：
`python modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py`（只刷新快照，不改任何运行态）。

## 9. 残余与未闭合项

1. `f24-beta-final-freeze` 的 `unverified` / `unknown` 语义：当前如实显示为「当前不可判定」，其状态推进属 f24 侧语料与治理语义，不在本组处理。
2. `craft` 仅为文档分类（5 篇），不参与闭合判定；`unfreeze-tune-anchor-purification.md` 为 craft/open，不得因分类而视为特例。
3. oracle 复钉条件：语料再次变化（新增/修改文档、变更 claim/status/authority）时，需重钉 `g/oracle_frozen.json` 并记录 before/after diff；在此之前 drift 必须为 0，出现非 0 即 FAIL。
4. `audit_state_counts` 原始 token 差异（`suspect(1)` / `open(1)`）由归一化比较处理；审计源若改 token 表示，需同步归一化口径。
5. 本组不覆盖 dev / live / Electron / Cherry / 真实浏览器 / 1e6；页面观感与体感属人类活测。
6. 入口 302 **不保留 query string**（`Location` 固定为产品页路径）；`ui/index.html` 内的 `location.replace(... + location.search)` 在纯静态打开时保留 query，但经 `serve.py` 的 302 时 query 被丢弃（见 §10.5）。
7. 已启动的旧 `serve.py` 进程需重启才能获得 302 行为（服务端代码变更不热载）；静态文件（`index.html` / `constellation.html` / JS）本身无构建步骤。

## 10. 入口迁移修复（旧 URL → 产品页）

背景：产品页上线后，旧入口 URL 仍会直接渲染旧 H-10 页面（`ui/index.html` 原为独立旧应用入口），存在「同一模块两套入口、两套事实」的分叉风险。修复目标 = **入口单点化**：所有入口最终只有产品页一个落点。

### 10.1 修复内容（由 E1 / E2 叶完成，本叶独立验证）

| 文件 | 变更 |
|---|---|
| `modules/模块13_Homura-s-gun锚点契约/ui/index.html` | 改为跳转页：`<meta http-equiv="refresh" content="0; url=./constellation.html">` + `location.replace("./constellation.html" + location.search)` + 可见 fallback 链接 `<a href="./constellation.html">`；旧脚本引用清空 |
| `modules/模块13_Homura-s-gun锚点契约/ui/serve.py` | `/` 与 `H10_PATH`（`.../ui/index.html`）一律 **302** 到产品页（GET / HEAD 同；含 query 同）；删除「H-10 unchanged」口径 |
| `modules/模块13_Homura-s-gun锚点契约/ui/constellation.html` | 顶部静态 `REAL · 真实管线` badge + `<title>` 标识 |
| `modules/模块13_Homura-s-gun锚点契约/ui/src/constellation.js` | chip 文本前缀 `REAL 真实管线 · ` |
| `modules/模块13_Homura-s-gun锚点契约/ui/README.md` | 入口事实同步（唯一入口 = 产品页） |

### 10.2 旧 URL 302 证据（`serve_smoke.json`，随机口 13254）

| 请求 | 状态 | `Location` |
|---|---|---|
| `GET /` | 302 | `/modules/%E6%A8%A1%E5%9D%9713_Homura-s-gun%E9%94%9A%E7%82%B9%E5%A5%91%E7%BA%A6/ui/constellation.html` |
| `GET .../ui/index.html` | 302 | 同上 |
| `GET .../ui/index.html?x=1` | 302 | 同上（query 不保留） |
| `HEAD .../ui/index.html` | 302 | 同上 |
| `GET` 产品页 | 200 | — |
| `GET data/real_snapshot.json` | 200 | — |

页面侧：产品页 HTML 含 `REAL` 与 `真实管线`；`data-app="hsg-ui"` / `src/main.js` 命中 0，legacy token 命中 0。`ui/index.html` 静态审计 7/7（meta refresh 目标、`location.replace` 目标、可见 fallback、无旧脚本、无旧 app 标记、无 legacy token）。

### 10.3 三个 claim 的位置 / family / 状态

数据落点：`ui/data/real_snapshot.json` → `members[]`（每条 = 一篇文档的一个 claim，`id` 即 anchor id）。

| anchor id | family | status | `state.S` |
|---|---|---|---|
| `h14.task.f37-homura-s-gun` | `state` | `closed` | `settled` |
| `h14.task.f27-agent-cluster-tree` | `state` | `declared` | `open(1)` |
| `h14.task.popper-sword` | `craft` | `closed` | `settled` |

**事实校正**：任务描述中「structural=f27」与数据不符——`h14.task.f27-agent-cluster-tree` 的 family 实为 **`state`**（不是 `structural`）。本报告按数据实际值记录：f37 = `state`、f27 = `state`、popper-sword = `craft`；`structural` 类（3 篇）为其他文档，不含 f27。

**family 查看路径**：

1. 数据侧：`ui/data/real_snapshot.json` → `members[i].family`（权威来源 = `test_reports/f37/hsg/h14/b/classification.json`，producer 只读消费）；
2. harness 侧：`serve_smoke.json` → `gets.snapshot.claims[<anchor id>].{family,status,ok}`（本次 3/3 `ok=true`）；
3. 页面侧：产品页族筛选条来自 `counts.families`（`state 36 / craft 5 / structural 3`），点击族名可按族过滤成员。

### 10.4 F40 adapter（`adapter_run_entry`）

- 命令见 §7；run_id `20261116T232808Z_12940`；
- 六值 `PASS=1 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`，exit 0；
- `wall_actual = 5.224s`，`wall_actual_total = 5.237s`，`wall_violation = false`；
- `child_rss_mb_max = 123.02`、`adapter_rss_mb_max = 27.094`、`avail_mb_min = 11423.5`；`orphans = []`；
- 证据：`adapter_run_entry/summary.json`、`adapter_run_entry/01_run_g5.py/result.json`。

### 10.5 入口修复的残余

1. 302 不保留 query string（`serve.py` 的 `Location` 固定为产品页路径）；`index.html` 的 `location.replace(... + location.search)` 只在静态直开路径上保留 query。
2. 已在运行的旧 `serve.py` 需重启才生效（服务端代码非热载）。
3. 本叶不改 `ui/**`：以上 UI/serve 变更均来自 E1 / E2，本叶只做独立验证与 harness/文档收口，不做自证式闭合。

## 11. dev app 入口接入（iframe overlay）

### 11.1 问题

dev app（Cherry 渲染层 `http://127.0.0.1:5231/#/agents`）上的「星座」入口仍走**旧 H-10 前端**：`@eureka/hsg-ui` 的 dist 还是改版前产物，点开是旧五视图 React 星座（`[data-hsg-view-tab]` / `[data-hsg-stage]`），看不到已经产品化的真实管线页（8779 / `constellation.html`）。结果 = **同一模块两套入口、两套事实**：产品页的 44 篇真实快照在浏览器里看不到，dev app 里看到的仍是历史演示数据。

### 11.2 改法（模块13 侧，不动 Cherry 主壳）

| 文件 | 变更 |
|---|---|
| `modules/模块13_Homura-s-gun锚点契约/ui/react/src/components/HsgEntry.tsx` | overlay 由「旧五视图 React 星座」改为 **iframe 覆盖层**：`data-hsg-overlay`（`position:fixed; inset:0; z-index:2100`）+ 顶栏（标题 / 「新窗口」外链 `target=_blank rel=noreferrer` / 关闭按钮）+ `iframe[data-hsg-frame][src="http://127.0.0.1:8779/"]`；Esc 关闭；打开锁 `body.overflow=hidden`，关闭恢复并在同步阶段归还焦点到 trigger。不再 import `HsgOverlay`（旧组件保留导出仅供历史测试）。 |
| `modules/模块13_Homura-s-gun锚点契约/ui/dist/**` | 重建产物（`index.js` 667294 B，sha256 `d6c714e0678660eda028ab193f254191c3a3911ee9b014548142eb8cd427bca9`）。 |
| `modules/模块13_Homura-s-gun锚点契约/ui/react/src/__tests__/**` | 38 案 vitest + `tsc`（R1 运行，本轮未复跑） |

不改 cherry 主壳、不改 `ui/src/**`（产品页 JS）、不改 producer 与 `data/**`：入口只是把产品页「装进来」，产品页本身仍是唯一数据消费者。

### 11.3 环境事实（本轮独立实测，非引用）

| 端口 | 用途 | LISTEN owner（pid） |
|---|---|---|
| 5231 | vite（dev app renderer） | node 20952 |
| 9391 | CDP | electron 7436 |
| 23391 | dev app api | electron 7436 |
| 23336 | **共享核（他路持有）** | python 29576 |
| 8770 | 共享桥（他路持有） | python 30180 |
| 8779 | 模块13 静态服务（本组依赖） | python 35020 |
| 4096 | 核默认口 | **absent**（本机核实际在 23336） |

- dev-58 实例当前由**另一支线**持有（`test_reports/instances/OFFSET_REGISTRY.md` → 「58 (PERSIST default-prokaryon 20261117_091600)」，IN USE (PERSIST)）；`test_reports/runtime_ports_dev-58.json` 与实测一致（pid 7436 / offset 58）。本轮**未重启、未 kill、未启核/桥**。
- 共享桥 `/healthz` 自报 `kernelBaseUrl=http://127.0.0.1:23336`、`kernelChannel=up`；核 `GET 23336/session` → 200 `{"sessions":[]}`。
- `8779` 是 dev app 入口的**硬依赖**：不运行则 iframe 白屏（页面侧只会显示加载失败文案）。

### 11.4 CDP 实测（R5 首验 + 本轮独立二次复核）

同一 dev-58 实例，`connect_over_cdp(9391)` → 选 `5231` 页 → `#/agents` → 点 `[data-hsg-trigger]`：

| 观测项 | 实测 |
|---|---|
| trigger | 命中 1、可见（R6）；`aria-expanded` false→true（R5 记录，R6 未复采） |
| overlay | `data-hsg-overlay=true`、`position=fixed`、`z-index=2100`、`role=dialog`、`aria-modal=true` |
| iframe | `iframe[data-hsg-frame]` 命中 1，`src=http://127.0.0.1:8779/`，渲染区 962×561 |
| frame 落地 | 最终 URL 含 `.../ui/constellation.html`；`REAL` + `真实管线` 命中；`.real-badge` 可见（`REAL · 真实管线`） |
| 旧五视图 | `[data-hsg-view-tab]=0`、`[data-hsg-stage]=0` |
| 关闭 | 关闭按钮 → overlay=0、`body.overflow` 恢复 `""`、焦点回 trigger |
| Esc | 重开后再 Esc → overlay=0、焦点回 trigger |
| 错误卡 | 无可见错误（`#loadError` / `#dataWarn` 均不可见；HTML 里的错误**模板**存在但不可见——见 §11.5 的 D-T1） |
| 截图 | `g/independent_check/overlay.png`、`g/independent_check/iframe.png` |

### 11.5 独立复核结论（R6，本叶）

- 脚本：`test_reports/f37/hsg/h14/g/independent_entry_check.py`（自建，不读 R5 结论当证据）
- 结论文件：`test_reports/f37/hsg/h14/g/independent_check.json`
- **F40 唯一入口**（`test_reports/_harness/test_entry_adapter.py`）：run_id `20261117T013504Z_28140`，`PASS=1 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`，exit 0；`wall_actual=3.109s`（case 墙 120s、整轮 240s，`wall_trigger=natural_exit`、`wall_violation=false`）；`child_rss_mb_max=126.055`、`adapter_rss_mb_max=27.336`、`avail_mb_min=10499.9`；`orphans=[]`；证据 `g/adapter_run_independent/**`
- 四值：**PASS**（`checks 34/34 = true`，`failed_checks=[]`，`elapsed 2.655s`，整案墙 240s / 单步 20s / stall 30s 均未触）
- 器械自检：`trigger_count=1`、`iframe_count=1`、`frame_text_hit=true`、`overlay_zero_after_close=true` → 观测动作确实发生（4/4）
- 红先证：7/7 `RED_AS_EXPECTED`（含「iframe src 误期望 9999」「旧 tab 应 >0」「关闭后 overlay 应为 1」「焦点不应回 trigger」「dist 不应含 8779」等反事实断言，以及 **D-T1 复证**：frame 序列化 DOM 内含隐藏错误模板 `无法加载真实快照`（105403 字符），若用「文本扫描」判错就会假红——沿用 R5 的 D-T1 教训，判据只认**可见性**）
- 静态面：`dist/index.js` 含 8779 URL / `data-hsg-frame` / `data-hsg-close`；`HsgEntry.tsx` **不含** `HsgOverlay` import；`HsgOverlay` 仍从 `src/index.ts` 导出
- 8779 面：`/` → 302 到 `constellation.html`；产品页 200 且含 `REAL`/`真实管线`；`data/real_snapshot.json` 200、`members=44`，三个样本 claim 与数据一致（`f37-homura-s-gun`=state / `f27-agent-cluster-tree`=state / `popper-sword`=craft）

### 11.6 dev 使用与限制

```powershell
# 1) 先起静态服务（8779，必须常驻；不起则入口 iframe 白屏）
python modules/模块13_Homura-s-gun锚点契约/ui/serve.py
# 2) 起 dev app（他路实例可用时直接复用；自起须先领 offset）
#    打开 http://127.0.0.1:5231/#/agents -> 点右上「星座」
```

1. **8779 必须运行**，且必须与 dev app **同机**（iframe 走 `http://127.0.0.1:8779/`，跨机不成立）。
2. iframe 内是独立文档：入口的样式隔离，但产品页的「新窗口」链接会离开 dev app（`target=_blank`）。
3. dev app 的 dist 已重建；**cherry 侧不需要重新构建**（它只经 alias 消费 `@eureka/hsg-ui` dist）。
4. 实例归属：本轮复用的是他路 PERSIST 的 dev-58；自起实例须按 `AGENTS §4.15` 领 offset 并登记，不得占用 58。
5. 本节的 CDP 结论只覆盖 dev app + 同机 8779 路径；**Electron 打包态、跨机、离线**未覆盖。
