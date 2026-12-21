# LAND-GN004 · 只读取证叶 C · WP-06（生产接线）与 WP-07（C-AD-19）证据提取

- 日期：2026-11-16
- 角色：GN-004 独立审查（LAND-GN004）下的**只读取证叶 C**（不实现、不跑测试/探针/dev/live、不启停进程、不 pip、不弹窗）
- 唯一写入：本文件
- 证据根（下称 `AD/`）：`D:\eureka_agent\test_reports\f37\drift\anchor-discovery\`
- 说明：本叶只做**原文读取 + file:line 摘录 + 一致性对账**；所有数值均来自磁盘产物，**未复跑、未独立测量**（见 §7）。
- 重要路径更正：任务书写 `...\gn004\LAND\landing\GL_A\WP06` 与 `modules\模块0_核适配层\runtime.py`；实际 landing 根为 `AD/landing/`，WP-06 产品 runtime 为 `modules/模块14_崔判官系统/cui/core/runtime.py`（模块0 无 runtime.py）。本报告按**实际存在**的文件取证，并如实标注路径偏差。

---

## 0. 结论速览（只陈述证据，不判闭合）

- **WP-06**：生产入口 API 已写入 `WorkspaceRuntime`（惰性 `resume=True`、不 fallback tree、五值透传、`fallback_used` 字段），1e4/1e5/resume/half/f38 数字齐全且 canonical 全 ≤5s；**但「生产接线」只到 API 定义处，全仓无任何生产消费者调用 `read_sharded_entries()`**（唯一调用者在 test_reports 探针/smoke）。整体状态=**未闭合**（GN-004 / 人类 `[V]` / WP-06 专属 MDLT / 1e6 均未做）。
- **WP-07**：C-AD-19 判据=**顺序两实例 + 锁关闭反事实**；GREEN 40/41、RED_OLD 21、CONTROL 41、BUSY `IDX-E-BUSY`/`CUI-E-206`、1e4 10000/10001，独立核验数字逐一一致；**GREEN 承重 = RED↔CONTROL（仅 reload 开关）**；**不承诺真实并发多写者**；R4 跨片 2PC 残差。C-AD-19「PASS（判据）」、GN-004 R4=CAUTION-PASS，**WP-07 整体未闭合**（待人类 `[V]`）。
- **状态词**：未发现把 BLOCKED/UNDECIDABLE/PARTIAL 直接写成 PASS；但有 4 处**措辞/状态歧义**需注意（§3.4、§5.3）。
- **一致性**：发现 1 项**实证级矛盾**（WP-06 runtime.py 现态 mtime/行号已晚于其独立核验基线）与若干数字/指针/台账级不一致（§4、§5）。

---

## 1. 读面清单（实际打开的文件）

### 1.1 WP-06（`AD/landing/GL_A/WP06/`）

| 文件 | 是否读到 | 说明 |
|---|---|---|
| `GL_A_WP06_GROUP_CONTRACT.md` | 全文 | 任务书写的 `GROUP_CONTRACT.md` **不存在**，实际名为此 |
| `GROUP_CONTRACT_PRODUCTION.md` | 全文 | 生产接线契约 |
| `GL_A_WP06_STATUS.md` | 全文 | 状态 |
| `PRODUCTION_IMPL_REPORT.md` | 全文 | 实现叶报告 |
| `PRODUCTION_RESULTS.md` | 全文 | 探针/证据结果 |
| `WP06_O1_O4_VERIFY.md` | 全文 | O-1/O-4 收口核验 |
| `ledger.json` | **不存在** | 任务书标「若存在」→ 无 |
| `production\production_results.json` | **该路径不存在** | 实际在 `production\evidence_20261116\production_results.json`（已读） |
| `production\evidence_20261116\production_results.json` | 全文 | 探针固定产物（canonical 值） |
| `production\evidence_20261116\resume_final_unique.json` | 全文 | resume/并集 |
| `production\SMOKE_RESULT.json` | 全文 | 非正式 smoke |
| `production\evidence_20261116\f40_canonical_20261116T070232Z\summary.json` | 全文 | F40 canonical 六值 |
| `production\evidence_20261116\independent_verify_20261116T065926Z\VERIFY_REPORT.md` | 全文 | 独立核验 |
| `production\evidence_20261116\independent_verify_20261116T065926Z\verify_summary.json` | 全文 | 独立核验 JSON |
| `...\independent_verify_20261116T065926Z\postrun_production_results.json` | 部分（字段检索） | status=GREEN、failed_checks=[]、baseline 2.289093、half 90000 |
| `...\independent_verify_20261116T065926Z\postrun_resume_final_unique.json` | 关键字段 | final=unique=100000、resume_used、root/db mtime 全等 |
| `AD/impl/wp06/artifacts/summary.json`（919 行） | **部分**（1-90、820-879、关键字段检索） | overall=PASS、7 phase、3 条 fixed-verified、redfirst_all_non_tautological |
| `AD/impl/wp06/verify/independent.json`（836 行） | **部分**（summary/tail + 字段检索） | criteria_pass=59 / fail=0 / redfirst_all_non_tautological=true |
| `AD/gn004/WP06/GN004_WP06_REVIEW.md` | 全文 | O-1..O-9、未验证项 |
| `AD/gn004/WP06/evidence_f40/gn004_wp06/summary.json` + `01_probe.../result.json` | 全文 | run 20261115T161257Z_24408 PASS |

### 1.2 WP-07（`AD/landing/GL_C/WP07/`）

| 文件 | 是否读到 | 说明 |
|---|---|---|
| `GL_C_WP07_GROUP_CONTRACT.md` | 全文 | 组契约 |
| `GL_C_WP07_LOCK_ADDENDUM.md` | 全文 | 单写者锁增量 |
| `GL_C_WP07_CLOSEOUT.md` | 全文 | 收口/闸门包 |
| `RESULTS.md` | 全文 | 数据 |
| `LOCK_ROUND.md` | 全文 | 锁轮结果 |
| `C_AD_19_REGISTRATION.md` | 全文 | 判据注册 |
| `C_AD_19_RESULT.md` | 全文 | 判据结果 |
| `WP07_OBSERVATIONS_DISPOSITION.md` | 全文 | O-1..O-7 处置 |
| `ledger.json` | 全文 | 台账 |
| `impl\verify\VERIFY_WP07.md` | 全文 | Leaf-3 独立核验 |
| `impl\verify\independent_result.json` | 全文 | 独立核验 JSON |
| `impl\verify\results\{naive,twowriter,busy,kill,idem,scale1e4,wp03}.json` | 全 7 个 | 逐案结果 |
| `impl\lock\verify\VERIFY_LOCK.md` | 全文 | Leaf-4 锁核验 |
| `impl\lock\verify\independent_result.json` | 全文 | 锁核验 JSON |
| `impl\evidence_f40\20261115T141500Z_wp07_full\summary.json` | 全文 | WP-07 通道 A 六值 |
| `AD/impl/wp07/cad19/results_*.json`（6 个） | 全 6 个 | C-AD-19 矩阵 |
| `AD/impl/wp07/cad19/verify/VERIFY_CAD19.md` | 全文 | C-AD-19 独立核验 |
| `AD/impl/wp07/cad19/verify/independent_result.json` | 全文 | C-AD-19 独立 JSON |
| `AD/impl/wp07/cad19/evidence_f40/run_all_final/summary.json` | 全文 | run 20261116T035833Z_13116 PASS=6 |
| `AD/gn004/WP07/GN004_WP07_REVIEW.md` | 全文 | 原 WP-07 审查（O-1..O-7） |
| `AD/gn004/WP07/evidence_f40/gn004_wp07/summary.json` + `.../result.json` | 全文 | GN-004 独立复算 run 20261115T145803Z_30400 |
| `AD/gn004/WP07_R4/GN004_WP07_R4_REVIEW.md` | 全文 | R4 窄复审 |

---

## 2. WP-06 证据提取

### 2.1 「生产接线」判据原文

- 目标判据（`AD/landing/GL_A/WP06/GROUP_CONTRACT_PRODUCTION.md:49-57`）：
  > `生产路径实际走 sharding | read_sharded_entries() 启动 builder、返回 coverage/五值；禁止仅模块单测`
  > `1e5 baseline | start_sharded_baseline(rows, background=False) ≤5s（1e4/1e5；不跑 1e6）`
  > `resume | 中断后 resume=True，final==unique==N、dup=0、complete 片复用`
  > `reader not_ready | 半片 ≠ complete；timeout ≠ empty；items==0+partial 不判空`
  > `f38 | 103 passed + 37 subtests`
  > `红先证 | 未启动/半片/坏 manifest/winner 必红`
- 本叶注意：判据文字本身已限定「禁止仅模块单测」，但**没有要求存在真实生产消费者**；实际验收由探针驱动（见 §2.5）。

### 2.2 数字与文件对照

| 判据 | 数值 | 证据（file:line / 文件） |
|---|---|---|
| 生产 lazy 1e4 首调 | `not_ready` + builder `state=building`、`rows_count_hint=10000` | `production/evidence_20261116/production_results.json:263-285`（first_ready false、builder_status building、items 0）；`VERIFY_REPORT.md:30` |
| 生产 lazy 1e4 收敛 | **0.4767s** → `ok`、items=10000、coverage complete、`fallback_used=false` | `production_results.json:249-261`（elapsed_to_ok_s 0.4767 / items 10000 / status ok / fallback false） |
| 1e5 baseline | **1.729771s**（builder elapsed 1.699895），rows=unique=100000、dup=0、10/10 complete | `production_results.json:73-87`；`PRODUCTION_RESULTS.md:103-106` |
| resume | **0.506396s**、`resume_used=true`、100000/100000、dup=0、10/10、`root_hashes_equal=true`、`db_mtimes_equal=true` | `resume_final_unique.json:3-7,9-24`；`production_results.json:116-131` |
| half（篡改 `hs:03=partial`） | `status=not_ready`、coverage `partial`（complete=9 / not_ready=1）、items=**90000**、`fallback_used=false`；恢复后 ok/100000 | `production_results.json:94-115`；`PRODUCTION_RESULTS.md:120-131` |
| f38 | **103 passed + 37 subtests** | `PRODUCTION_RESULTS.md:19,136`；canonical `summary.json:38-44`（case PASS，wall 10.852）；断言 `verify_summary.json:16-20` |
| F40 canonical | run_id `20261116T070233Z_26004`；`PASS=2 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`；wall 20.17s | `f40_canonical_20261116T070232Z/summary.json:2,30-53` |
| 独立核验 | run `20261116T065941Z_26868`：PASS=2；1e5 **2.289093s**、lazy **0.5787s**、resume **0.612193s**、half 90000、f38 103/37 | `VERIFY_REPORT.md:22-40`；`verify_summary.json:22,32-40,56-76,98-107` |
| 探针自评 | checks 54/54、failed_checks=[]、machinery 6/6、红先证 4/4 | `production_results.json:2-60,233-243`；`PRODUCTION_RESULTS.md:21` |

### 2.3 「fallback_used=false」原文

- 代码：`runtime.read_sharded_entries()` 早退分支硬编码 `"fallback_used": False`——`modules/模块14_崔判官系统/cui/core/runtime.py:2453`；`sharding_status()` 默认 coverage 亦 `"fallback_used": False`——`runtime.py:2414`。
- 正常路径：`runtime.py:2455` `result = self.sharded_reader.read_all()`，`fallback_used` 由 reader 返回（非本函数计算）。
- 产物原文：`production_results.json:258,282,404,449,106,113` 等均为 `"fallback_used": false`；`resume_final_unique.json` 无该字段（resume 面）。
- **语义澄清（关键）**：`sharding.py` 的 `fallback_used` 指**旧代 `manifest.prev.json` 回退**（`sharding.py:916,919-920,936-938`；`MANIFEST_PREV_NAME` 见 `:36`），**不是 tree 回退**。文档把它写成「`fallback_used=false`（无 fallback tree）」（如 `PRODUCTION_RESULTS.md:129-130`、`VERIFY_REPORT.md:48`）属**语义合并表述**：`fallback_used=false` 只证明未用旧代 manifest；「不 fallback tree」需由代码证明——当前 `read_sharded_entries()`（`:2427-2467`）确实**无任何 `tree.entries` 调用**（该函数体内 `tree.entries` 零命中；`runtime.py` 的 4 处 `tree.entries` 在 `:2038,2254,2339,2631`，均不在本函数）。
- 原始判据原文：「不 fallback 到 tree：未完成片返回 `not_ready`/`partial`…只有全部 complete + items==0 才是确认空」——`GROUP_CONTRACT_PRODUCTION.md:33`。

### 2.4 HTM1 真实调用方边界（原文说法）

- 契约原文：`实际 reader 调用点 = read_sharded_entries()`（HTM1 消费入口）；首调惰性 `resume=True`，不 fallback tree；`close()` 清理 —— `GL_A_WP06_GROUP_CONTRACT.md:109`。
- 契约原文：`消费者：CUI runtime 调用方 / HTM1 reader（只消费 read_sharded_entries/ShardReader 契约；本轮不改 HTM1 代码）` —— `GROUP_CONTRACT_PRODUCTION.md:5`。
- 自述边界：`HTM1 真实调用方链路止于 read_sharded_entries() 出口（HTM1 源码未改，按硬边界）` —— `GL_A_WP06_STATUS.md:43`。
- 独立核验原话：`未验证 .cui/shards 在真实 CUI 生产调用方（HTM1）链路上的接线；本核验止于 WorkspaceRuntime.read_sharded_entries() 出口` —— `VERIFY_REPORT.md:81`。

**本叶实测的调用点清单（整个 `modules/` 树，PowerShell Select-String + ripgrep）**：

| 文件:行 | 内容 | 性质 |
|---|---|---|
| `modules/模块14_崔判官系统/cui/core/runtime.py:2427` | `def read_sharded_entries(self, prefix: str | None = None)` | **唯一定义** |
| `modules/模块14_崔判官系统/cui/core/runtime.py:2439` | `status = self.start_sharded_baseline(resume=True)` | 内部自调（同一函数内） |
| `modules/模块14_崔判官系统/cui/core/runtime.py:2455` | `result = self.sharded_reader.read_all()` | 内部 reader 调用 |
| `modules/模块14_崔判官系统/cui/core/runtime.py:2318` | `def start_sharded_baseline(...)` | 定义 |
| `modules/模块14_崔判官系统/cui/core/runtime.py:2393` | `def sharded_reader(...)` | 定义 |
| `modules/模块14_崔判官系统/cui/core/runtime.py:2399` | `def sharding_status(...)` | 定义 |
| `AD/landing/GL_A/WP06/probes/probe_wp06_production.py:257,344,459,516,583,618` | `runtime.read_sharded_entries()` | **测试探针** |
| `AD/landing/GL_A/WP06/production/smoke_sharding.py:106,122,158,230,258` | `rt.read_sharded_entries()` | **非正式 smoke** |

**判定**：`modules/**` 内**没有任何生产代码调用 `read_sharded_entries(`**（全树唯一命中=定义处 `runtime.py:2427`）；`cui/api.py` 未暴露该方法；HTM1（`modules/模块0_核适配层/u0_anchor_index.py`）无该调用。→ 「生产接线」当前事实=**API 已挂到 `WorkspaceRuntime`、消费者未接**；「实际 reader 调用点」的措辞应读作**约定入口**而非已存在的生产调用。另：探针使用 `create_runtime(backend="memory", ...)`（`PRODUCTION_RESULTS.md:85`），即**内存 backend**，非持久化生产后端。

### 2.5 `can_close` / 整体状态

- **`can_close` 字段不存在**：在 WP-06 / WP-07 / gn004 WP06 / WP07_R4 的 md/json 中检索 `can_close` = 0 命中。
- 整体状态原文：`状态：产品接线 + 1e4/1e5 生产证据 + f38 + 独立核验完成；未闭合（待 GN-004 / 人类 [V]）` —— `GL_A_WP06_STATUS.md:3`。
- 未闭合项原文：`未闭合：GN-004 / 人类 [V] 未做；WP-06 专属 MDLT（dev/live）未做（全局最小 MDLT 不等价）；1e6 未跑` —— `GROUP_CONTRACT_PRODUCTION.md:70`、`GL_A_WP06_GROUP_CONTRACT.md:113`。
- GN-004 WP-06 审查等级：`警示放行（CAUTION-PASS）；无 HARD 阻断、无 SOFT_BLOCK`，且明写 `不宣称 WP-06 已闭合` —— `gn004/WP06/GN004_WP06_REVIEW.md:10-11`。

### 2.6 C-AD-17 是否仅 1e5

- **是。** 契约原文：`C-AD-17 1e5 baseline ≤5s（1e6 仅分层标注，不跑）` —— `GL_A_WP06_GROUP_CONTRACT.md:79`。
- 三跑值：`1.529614`（`AD/impl/wp06/artifacts/baseline_1e5.json:19`）/ `1.651203`（`impl/wp06/verify/independent.json` numbers）/ `1.780632`（`gn004/WP06` audit 附录 A）→ 口径整理为 `1.53–1.78s（三跑，均≤5s）`（`WP06_O1_O4_VERIFY.md:61-77`）。
- 生产接线轮的 1e5 另计：**1.729771s**（`production_results.json:75`）、独立 **2.289093s**（`verify_summary.json:34`）。1e6 全部标注「未跑」。

### 2.7 WP-06 状态词核查

- 通道 B：`BLOCKED(no_dev_live_boundary)` —— `GL_A_WP06_GROUP_CONTRACT.md:18`；GN-004 `通道 B（dev/live）= BLOCKED(no_dev_live_boundary)` —— `gn004/WP06/GN004_WP06_REVIEW.md:118`。**未写成 PASS**。
- half 的 `partial`：作为 coverage 状态被如实记录（`production_results.json:96-108`），而「half not_ready 判据」判 PASS 是**判据级**（验证系统能否正确报 partial），不是把 partial 当完整。**未见把 PARTIAL 写成 PASS**。
- 未发现 `UNDECIDABLE` 被改写为 PASS（WP-06 文档中未出现把该词转写为通过）。
- 但见 §2.5/§3.4 的措辞歧义（「实际调用点」「实际走 sharding」）。

---

## 3. WP-07 证据提取

### 3.1 C-AD-19 判据原文（GREEN / RED / CONTROL / BUSY 的含义）

冻结建议原文（`AD/landing/GL_C/WP07/C_AD_19_REGISTRATION.md:17-24`）：

> **C-AD-19（WP-07/08 · W-VERIFY-1）**：顺序两实例（`ShardedIndex`）A 写 20、B 写 20：
> - **顺序/读侧前提**：GREEN 的「顺序」= **A 写完并 `close()` 后 B 才 `open()`**。`ShardedIndex` 构造即取写锁，因此首写者存活期间**第二实例（含被当作"读者"的实例）也会 `IDX-E-BUSY`**——本判据不提供"只读并发实例"。
> - **GREEN**：开锁 + reload；持久 `mmr_state.leaf_count` == 并集（**空库 40 / seed 1 时 41**）；行真值与 root 与单实例同序 replay 一致。
> - **RED_OLD**：lock **off** + reload **off**；seed 1；**A、B 均先 `open()`（同一 base）后写**；A 写 20、B 写 20 ⇒ 持久 `leaf_count` == **21**。
> - **CONTROL_RELOAD**：与 RED_OLD **同构造、仅 reload 开关不同** ⇒ **41**。
> - **GREEN 承重说明**：**GREEN 单独不证明 reload**——锁开且顺序时 B 的 `_open_shard` 已载入 A 的 tail；reload 的**承重证据是 RED↔CONTROL（仅 reload 开关）21 vs 41**。
> - **BUSY**：开锁时第二写者显式 busy（index `IDX-E-BUSY`；storage 侧 `CUI-E-206`）。
> - **不承诺真实并发多写者**；跨片 2PC（R4）仍残差。

**数字含义**（与 §3.2 表一致）：

| 数字 | 含义 | 证据 |
|---|---|---|
| **40** | GREEN_EMPTY：空库，A(20) → close → B(20) → close，持久 `leaf_count` = 并集 40 | `impl/wp07/cad19/results_GREEN_EMPTY.json`（leaf_count 40 / raw_live_rows 40 / api_rows 40） |
| **41** | GREEN_SEED：seed 1 + A20 + B20 = 41；**CONTROL_RELOAD** 也为 41（lock off + reload on，reload 单独可救） | `results_GREEN_SEED.json`（41/41/41）；`results_CONTROL_RELOAD.json`（41/41/41） |
| **21** | RED_OLD：lock off + reload off + **A/B 均先 open 后写**，seed 1 ⇒ 后提交者覆盖前者，只剩「1 + 20」= 21，而行真值仍 41 | `results_RED_OLD.json`（leaf_count 21 / raw_live_rows 41 / load_tail_delta 20 / `both_open_before_write=true`） |
| **41（对照）** | CONTROL_RELOAD：与 RED_OLD **同构造，仅 reload=on** ⇒ 41（证明 RED 非恒真、reload 是有效救因） | `results_CONTROL_RELOAD.json`；`VERIFY_CAD19.md:106-113` |
| **BUSY** | 开锁时第二写者：index `IDX-E-BUSY`、storage `CUI-E-206` | `results_BUSY.json` |
| **10000/10001** | SCALE_1E4（shards=8，A5000→close→B5000→close）：空库 10000 / seed 10001 | `results_SCALE_1E4.json` |

### 3.2 独立核验与测试叶一致性

- `C_AD_19_RESULT.md:14-23` 矩阵：GREEN_EMPTY 40/40、GREEN_SEED 41/41、RED_OLD leaf 21 / rows 41、CONTROL 41/41、BUSY、SCALE 10000/10001；「测试叶与独立核验**逐一相同**」。
- 结构化逐项：`impl/wp07/cad19/verify/independent_result.json:5-17`（expected_match 全 true、red_non_tautology red_leaf 21 / control_leaf 41 / confirmed true）、`:18-98`（compare_with_leaf_t 六案一致）。
- F40：测试叶 `run_all_final/summary.json:2,74-84`（`20261116T035833Z_13116`，PASS=6，wall 4.232s）；独立核验五轮 run（`VERIFY_CAD19.md:119-127`），含一次自报 FAIL（CODEFACTS 器械假红，已保留）。
- 原 WP-07 通道 A/独立：`AD/landing/GL_C/WP07/impl/evidence_f40/20261115T141500Z_wp07_full/summary.json:2,74-84`（PASS=6，6.389s）；`VERIFY_WP07.md:73-79,132-136`（PASS=7，5.383s，`20261115T141957Z_31368`）。

### 3.3 root 与 replay 逐字一致的证据

- `C_AD_19_RESULT.md:27-28`：
  > `GREEN_EMPTY root sha256:2cc93339…f02900 = 独立单实例同序 replay（A20+B20）逐字相等。`
  > `GREEN_SEED root sha256:8c0e97d2…b9253c = replay（seed+A20+B20）逐字相等。`
- 全值（非省略）可在 `impl/wp07/cad19/results_GREEN_EMPTY.json`（`root_ab` 与 `root_replay` 均为 `sha256:2cc93339118b71fcdc988408b446e598a79d6d9da46bf5bc7fa5cea4f9f02900`，`root_equal_replay=true`）与 `results_GREEN_SEED.json`（`sha256:8c0e97d27fadbb8ee4d9875ebade7f94d70a0e008429f9f1decc150a8fb9253c`，`true`）核对。
- 独立侧：`independent_result.json:100-152`（root_replay_truth 两案 `root_persisted == root_replay`，`root_equal_replay=true`）；`VERIFY_CAD19.md:46-54`（同样逐字相等 + 行真值三层一致）。
- RED/CONTROL 不主张 root（`VERIFY_CAD19.md:141`）。

### 3.4 「不承诺真实并发多写者」原文（多处）

- `C_AD_19_RESULT.md:48`：`C-AD-19-NO-MW | 不承诺真实并发多写者 | 本判据仅覆盖「单写者（开锁）+ 顺序两实例 reload」与「旧覆盖反事实」；真实并发 / 多写者 root/MMR 安全不在此判据`
- `C_AD_19_REGISTRATION.md:24`：`不承诺真实并发多写者；跨片 2PC（R4）仍残差。`
- `C_AD_19_REGISTRATION.md:49`：范围 = 单写者（开锁）+ 顺序两实例 reload 与旧覆盖反事实。
- `GL_C_WP07_LOCK_ADDENDUM.md:22-23`：作用域=ShardedIndex（CAS 调用方）+ storage journal 幂等单列；`W-WP07-DEFAULT-CAS：默认路径（expected_versions=None）多写者下可丢；由单写者锁缓解，多写者不承诺。`
- `GL_C_WP07_CLOSEOUT.md:8`：`WP-07 整体仍未闭合——不承诺真实并发多写者；R4 跨片 2PC 未解`。
- `ledger.json:16,45`：`no real concurrent multi-writer promise; R4 cross-shard 2PC; human [V] pending`。

### 3.5 Lock round 结论

- 机制（`LOCK_ROUND.md:10-17`）：storage `<db>.writer.lock` 排他 OS 锁（`open` non-read_only 取、`close` 释放）；index `<data_dir>/.writer.lock`（`__init__` 取、`close` 释放）；第二写者 `CUI-E-206` / `IDX-E-BUSY`；只读不取锁；崩溃由 OS 释放；底层 `BEGIN IMMEDIATE`/`busy_timeout`/`row_version`/`expected_versions` 保留为二级保护；**不承诺**多写者 root/MMR + 跨片 2PC。
- 行为面（`VERIFY_LOCK.md:78-114`）：
  - 第二写者 storage `CUI-E-206` / index `IDX-E-BUSY`（PASS）；
  - 只读 `read_only=True` 成功且 `_writer_lock is None`，写者仍被拒（PASS）；
  - 跨进程崩溃释放：子进程被 kill → 父重开成功（PASS）；
  - 顺序 A→B 并集：空库 **leaf=40 / live=40 / present=40**；root `sha256:bf223b875f340037d566c3c325db9a539d0575672ce4d275fe29d5915438d1c8` 与单实例同序 replay 逐字一致；反事实 `==39`、`==41` 均 AssertionError（PASS）；
  - C-AD-15 非恒真：`applied_total=10`、`gen 2→12 Δ=10`、`rv 0→10 Δ=10`；RED `delta==applied-1` 两红；journal 幂等 1 行（PASS）。
  - 最终 F40：`run_id=20261115T163410Z_30640`，`PASS 8 / 其余 0`，`exit 0`，whole 10.114s（`VERIFY_LOCK.md:80,185`）；`independent_result.json:284-324`（order_union）、`:325-370`（cad15）。
- 口径结论（`VERIFY_LOCK.md:103,149`）：**空库并集 = 40，不是 41**；`==41` 是必红反事实。这与 C-AD-19 的「空库 40 / seed 41」一致（不矛盾）。

### 3.6 WP-07 状态词核查

- 未发现把 `BLOCKED`/`UNDECIDABLE`/`PARTIAL` 改写成 PASS 的直接证据。
- **歧义点**：
  1. `ledger.json:44` `"verdict": "WP-07 = 已闭合（叶级 + 通道 A + 独立核验，限 C-AD-15 范围；不宣称整体闭合，待主线程/GN-004/人类）"` —— 字面含「已闭合」，虽同句限定且 `verdict_current`（`:45`）明写未闭合、`status_prior`（`:7`）标 `closed_single_writer_lock_leaf_level`，但该 `verdict` 字段**未标「历史」**，易被单独消费。
  2. `VERIFY_LOCK.md:15-17,148,195` 依据「`GN004_WP07_REVIEW.md` 全仓不存在」将 O-1..O-7 对账判为 `UNDECIDABLE`；**该文件实际存在**（`AD/gn004/WP07/GN004_WP07_REVIEW.md`，228 行，已读），后由 `LOCK_ROUND.md:4` 与 `WP07_OBSERVATIONS_DISPOSITION.md:3` 说明为「独立核验叶的工作目录解析问题」。这是**证据/前提失真**，不是把 UNDECIDABLE 写成 PASS，但其 `UNDECIDABLE` 本身应视为**已失效**。
  3. `C-AD-19 = PASS（判据）` 与 `WP-07 整体未闭合` 并存（`CLOSEOUT.md:8`、`GN004_WP07_R4_REVIEW.md:18-21`）——属**作用域化 PASS**，GN-004 R4 明写「不得写 C-AD-19 已闭合」。若下游只截取「PASS」会误读，需保留「（判据）」限定。

---

## 4. 一致性矛盾（ledger vs RESULTS vs CLOSEOUT vs verify）

### 4.1 实证级（需上报）

| # | 矛盾 | 证据 |
|---|---|---|
| **X-1（WP-06）** | 独立核验记录的产品基线 mtime=`2026-11-16 14:40:28`（`VERIFY_REPORT.md:56`、`verify_summary.json:6`）；**本叶现测 runtime.py mtime=`2026-11-16 16:58:52`（UTC 08:58:52），长度 109910B**，且行号整体下移（`read_sharded_entries` 现 `:2427`，核验报告引用 `:2356-2396`）。⇒ **被核验的 runtime.py 已不是当前文件**；现有证据不能为当前文件背书（无 diff，无法判定改动性质；sharding 区段语义经本叶重读仍为惰性 `resume=True`/不 fallback tree/`fallback_used` 透传，但这是本叶阅读而非复跑证明）。 | `VERIFY_REPORT.md:56,49`；`Get-Item runtime.py` 实测 |
| **X-2（WP-06）** | 「生产接线 / 实际 reader 调用点 = `read_sharded_entries()`（HTM1 消费入口）」：全 `modules/**` 无任何调用点（唯一命中=定义 `runtime.py:2427`）；调用者仅 probe/smoke（§2.4 表）。且探针 backend=`memory`（`PRODUCTION_RESULTS.md:85`），HTM1 源码未改（`VERIFY_REPORT.md:81`）。⇒ 「实际调用点」目前=**API 契约入口**，不是已存在的生产消费者。 | §2.4；`GL_A_WP06_GROUP_CONTRACT.md:109`；`GROUP_CONTRACT_PRODUCTION.md:5,40` |

### 4.2 数字/指针/台账级（不改变判据，但影响可追溯）

| # | 矛盾 | 证据 |
|---|---|---|
| C-1（WP-06） | `PRODUCTION_RESULTS.md:73` 把 run2 的锁记录指向 `f40_locked_20261116T065649Z/`，实际文件 `heavy_case_last_run_run2_transcribed.json` 位于 `.../canonical_20261116T070232Z/`（同文 §9 也这样写）。指针位置自相矛盾。 | `PRODUCTION_RESULTS.md:73` vs `:185`；目录实测 |
| C-2（WP-06） | 重跑表 run1 `20261116T065549Z_3824` 与 run2 `20261116T065650Z_13868` 的 1e5/0.5589 数字**完全相同**（2.459452 / 0.5589 / 103/37 16.26s），疑似复制/转录重复。 | `PRODUCTION_RESULTS.md:43-44` |
| C-3（WP-06） | task_id 冲突：`STATUS.md:36-38` 记「生产接线实现 `ses_e1cf576…` / 生产探针/证据 `ses_e1ce60a8…` / 独立核验 `ses_e1cd9db…`」；而 `PRODUCTION_RESULTS.md:193` 把探针叶 task_id 写成 `ses_e1cd9db1effexLkyDiS9R36N7o`（与独立核验同 ID）。同 ID 不能同时是两个叶。 | `GL_A_WP06_STATUS.md:36-38` vs `PRODUCTION_RESULTS.md:193-194` |
| C-4（WP-06） | 首调耗时口径：`PRODUCTION_RESULTS.md:91` 写 0.12–0.16s；canonical `production_results.json:281` `elapsed_s=0.086`（另一跑 0.119/0.156 ，见 `VERIFY_REPORT.md:30`）。区间未覆盖 0.086。 | `PRODUCTION_RESULTS.md:91` vs `production_results.json:281` |
| C-5（WP-06） | 「`fallback_used=false`（无 fallback tree）」的语义合并（见 §2.3）：字段实义=旧代 manifest 回退；tree 不 fallback 是独立代码事实。 | `sharding.py:36,916-938`；`runtime.py:2427-2467` |
| C-6（WP-06/根） | GN-004 WP-06 审查 O-9「无生产接线」为 11-15 结论，11-16 已新增 runtime 生产 API；O-9 现只在「无 HTM1 端到端 / 无 dev-live 通道 B」意义上成立。文档未显式标注 O-9 部分过时。 | `GN004_WP06_REVIEW.md:134` vs `GROUP_CONTRACT_PRODUCTION.md`（11-16） |
| C-7（WP-07 数字） | 1e4 计时三值并存：`RESULTS.md:41` R6=0.191s；`LOCK_ROUND.md:29`=0.203s；`ledger.json:69` independent=0.171s；`CLOSEOUT.md:37` 写成「0.17–0.19s」（漏 0.203）。属不同轮次，但汇总口径不一致。 | 各文件行如上 |
| C-8（WP-07 root） | `LOCK_ROUND.md:37` 顺序并集 root=`sha256:bf223b87…`（lock 轮）；`C_AD_19_RESULT.md:27` GREEN_EMPTY root=`sha256:2cc93339…`（C-AD-19 轮）。两处均为「并集 40」，但 fixture/分片不同，文档未并列说明，易被当作同一测量。 | `LOCK_ROUND.md:37`；`results_GREEN_EMPTY.json` |
| C-9（WP-07 行号） | `VERIFY_WP07.md:62` / `independent_result.json:132` 引 `ROW_FIELDS L136-147`；当前 `u0_anchor_index.py` 的 `ROW_FIELDS` 在 `:191`（因 WP-08 增 `_reload_mmr` 行号下移）。当前文件 sha256=`01eb97f8…` 与 C-AD-19 `product_unchanged` 快照一致 ⇒ 行号引用**相对当前文件已陈旧**。 | `u0_anchor_index.py:191`；`cad19/verify/independent_result.json:235-246` |
| C-10（WP-07 状态串） | `ledger.json:44` `verdict` 字面「已闭合」与 `:45` `verdict_current`「NOT closed」共存；`RESULTS.md:3-6` 与 `CLOSEOUT.md:3-6` 加了 O-R3-5 限定注，但 `ledger.verdict` 未加「历史」标记。 | `ledger.json:44-45` |
| C-11（WP-07 上游） | `VERIFY_LOCK.md:15-17` 判 `GN004_WP07_REVIEW.md` 全仓不存在→O-1..O-7 `UNDECIDABLE`；实际文件存在（`gn004/WP07/`，已读），后续文件已改为「存在/工作目录解析问题」。 | `VERIFY_LOCK.md:15-17` vs `LOCK_ROUND.md:4` |
| C-12（WP-07 汇总时间） | `RESULTS.md:31`：F40 目录标签 `20261115T141500Z_wp07_full` 但 summary 真 run_id=`20261115T141420Z_27704`（GN-004 O-7 已记）。属命名漂移。 | `RESULTS.md:31`；`impl/evidence_f40/.../summary.json:2` |

### 4.3 ledger vs RESULTS vs CLOSEOUT vs verify 对照（WP-07 核心数字）

| 项 | ledger.json | RESULTS.md | CLOSEOUT.md | verify（independent / VERIFY_WP07 / VERIFY_LOCK / cad19） | 一致？ |
|---|---|---|---|---|---|
| 通道 A F40 | `20261115T141500Z_wp07_full`，PASS 6，6.389s（`:51-55`） | 同（`:31`） | 「PASS:6」（`:39`） | summary.json：run_id `…141420Z_27704`，PASS 6，6.389s | ✅（命名漂移，见 C-12） |
| 独立 F40 | `20261115T141957Z_31368` PASS 7，5.383s（`:58-61`） | 同（`:49`） | 「PASS:7」（`:39`） | `VERIFY_WP07.md:132-133` 同 | ✅ |
| 两写者 | final_generation=40，final_row_version=40，applied_total=40（`:63`） | 40（`:50`） | 40（`:32`） | `independent_result.json:49-61`（40/40） | ✅ |
| C-AD-15 等式 | `43==40+3`、`10000==10000+0`（`:64`） | 同（`:43,67`） | 同（`:35,67`） | 独立注：等式结构性（D-T1），承重=raw truth | ✅（承重口径已澄清） |
| 1e4 时间 | 0.171（`:69`） | R6=0.191（`:41`）/独立 0.171（`:54`） | 0.17–0.19（`:37`） | `scale1e4.json` 0.171 | ⚠️ 三值并存（C-7） |
| 空库并集 | LOCK 轮 40（`:39`） | — | — | `VERIFY_LOCK.md:99-103` 40；`independent_result.json:284-324` 40 | ✅ |
| C-AD-19 矩阵 | 40/41/21/41/10000/10001（`:24`） | — | — | `results_*.json` 全同；`cad19/verify` 全同 | ✅ |
| 整体状态 | `status=cad19_pass_r4_caution_pass_leaf_level_pending_human`（`:6`） | 「WP-08 首发」历史 + O-R3-5 注（`:3-6`） | 「整体未闭合」（`:8`） | R4「CAUTION-PASS，不得写已闭合」（`:120-127`） | ⚠️ `ledger.verdict` 字面已闭合（C-10） |

---

## 5. 残差照录

### 5.1 WP-06 · GN-004 观察项 O-5..O-9（`gn004/WP06/GN004_WP06_REVIEW.md:130-134`）

| ID | 原文要点 |
|---|---|
| **O-5** | 零片 manifest 边界（代码审读，未实测）：`_manifest_problems` 不要求 `shards` 非空；被篡改成 schema-valid 空片 manifest 时 reader 可能把「无片」当「确认空」 |
| **O-6** | half-shard 是术后构造状态，不是真实写到一半的崩溃（先完整 build，再删 final DB/写 `.tmp`/改 manifest partial/`os._exit`）；`child_partial` 才是真实 shard 边界 abrupt exit |
| **O-7** | 一次历史未加锁 >30s 运行（37.5s，已披露）；之后全部改用 F40 + 全局重活锁 |
| **O-8** | 无 git 机械 diff（仓库 `main` 无提交，均 untracked；只能 mtime + grep + AST） |
| **O-9** | 无生产接线 / 无 dev-live 通道 B（11-15 时点；见 C-6 部分过时） |
| O-1..O-4 | 锚点状态未传播 / `with_items` 未登记 / aggregate 未合流 / 1e5 第三跑 1.78s 超记录区间（`:126-129`）；后续 `WP06_O1_O4_VERIFY.md:13,149` 判 5 项全 PASS、O-1 仅留主线程建议 |

WP-06 生产轮新增未闭合：`GN-004 / 人类 [V] 未做`、`WP-06 专属 MDLT（dev/live）未做`、`1e6 未跑`（`GROUP_CONTRACT_PRODUCTION.md:70`）；`首调可能先返回 not_ready`、`sharding_status() 读全片 hash 较重`、`.cui/shards 为运行期产物`（`GL_A_WP06_STATUS.md:44-46`）。

### 5.2 WP-07 · 残差（`RESULTS.md:75-79`、`GL_C_WP07_GROUP_CONTRACT.md:130-133`、`independent_result.json:162-172`、`C_AD_19_RESULT.md:46-52`、`VERIFY_LOCK.md:195-199`）

| ID | 状态/内容 |
|---|---|
| **W-VERIFY-1** | 两写者并发持久化 MMR 被按实例覆盖（persisted `leaf_count=21` vs 期望 `41`）；行数据正确、C-AD-15 不受影响；**已于 WP-08 `_reload_mmr` 修复**，验收=C-AD-19；仍不承诺真实并发多写者 |
| **R4** | `router.db ↔ shard_n.db` 跨库非原子（无 2PC），承接 GL-B 残差，归 WP-08；C-AD-19 未覆盖 |
| **WP07-SEQ** | `row_version`/`seq` 为单库内保护；跨库原子性不在本叶 |
| **WP07-BUSY** | busy 超时默认 5000ms（env 可调），运维 |
| **W-WP07-DEFAULT-CAS** | 默认路径（`expected_versions=None`）多写者可丢；单写者锁缓解，多写者不承诺 |
| **D-T1** | 通道 A R2/R6 的 `accepted==applied(+rejected)` 为结构性恒真；承重证据=独立 raw truth |
| **D-T4** | 探针 R2 `go` 握手不强制重叠（可能无真实争用仍 PASS）；本轮实测确有争用（rejected=3 / conflict=15） |
| **R3-infinite-wait** | 「无限等待」路径未采样（会 stall）；以无争用不报 busy 证明区分力 |
| **C-AD-19-NO-MW** | 不承诺真实并发多写者（判据仅覆盖单写者开锁 + 顺序两实例 reload + 旧覆盖反事实） |
| **CAD19-LEGACY** | storage 反事实需 `legacy` 隔离（durable `BEGIN IMMEDIATE` 会在 DB 级拒绝第二写者） |
| **CAD19-EVID** | 测试叶证据目录复用（固定 case 名目录），独立已用独立 run 目录 |
| **SCALE** | 未跑 1e6/production；本轮 1e4 |
| **VERIFY_LOCK R-1..R-5** | R-1 `GN004_WP07_REVIEW` 原判缺失（后证存在，失效）；R-2 锁语义仅 NTFS+msvcrt 实证，SMB/NFS 未测；R-3 未跑 1e6/1e7/dev/live、未重启核/桥；R-4 独立核验叶只建议不收口、未更新 current-note；R-5 该叶曾修自身 D-T1 假绿（已重跑） |

### 5.3 WP-07 · R4 窄复审观察（`gn004/WP07_R4/GN004_WP07_R4_REVIEW.md:14-21,106-114`）

| ID | 原文要点 | 是否阻断 |
|---|---|---|
| **O-R4-1** | checklist C-AD-19 行为**缩写合入**：断言列未带「A close 后 B open」「A/B 均先 open 后写」「GREEN 承重=RED↔CONTROL」「构造即取写锁/无只读并发实例」「R4 残差」；证据列非可解析路径 | 非阻断（traceability） |
| **O-R4-2** | `tasks.md L62` 状态滞后（仍「四锚待修」），实际四锚已补 | 非阻断 |
| **O-R4-3** | C-AD-15 断言标题仍「多写者零静默丢写」未内联 scope（单写者 + CAS，不承诺多写者） | 建议 |
| O-R3-1..6 | 悬空指针删除、RED both-open 前置、GREEN 承重、组包矛盾（O-R3-5 注）、读侧前提——均判「实质闭合」 | 已闭合 |
| 等级 | **CAUTION-PASS / HARD=0 / SOFT_BLOCK=0**；`不得写 C-AD-19 已闭合`（仍待人类 `[V]`） | — |

---

## 6. 关键原文摘录（WP-06 / WP-07 判据一句话版）

1. WP-06 生产 API 原文：`sharding_root = <host.workspace_root()>/.cui/shards`；`read_sharded_entries(prefix=None)` 若未启动先 `start_sharded_baseline(resume=True)`；返回 `{status, items, coverage, fallback_used}`；`不 fallback 到 tree` —— `GROUP_CONTRACT_PRODUCTION.md:22,30-34`。
2. WP-06 实现要点（现文件）：`sharding_root` `runtime.py:2258-2267`（workspace_root，异常/空回退 `os.getcwd()`）；`start_sharded_baseline` `:2318-2390`（rows=None→`tree.entries`、read_only 无现成 shards→`not_ready/read_only`、锁内 cancel/close 旧 builder、`background`→`start`/否则 `build`）；`sharded_reader` `:2393-2397`（惰性）；`sharding_status` `:2399-2425`；`read_sharded_entries` `:2427-2467`（惰性 `resume=True`、前缀过滤、无 tree 回退）；`_close_sharding` `:2469-2488`。
3. WP-06 `resume=True` 原文：`runtime.py:2439` `status = self.start_sharded_baseline(resume=True)`；契约 `GROUP_CONTRACT_PRODUCTION.md:41`「冷启动：首次 reader 调用惰性启动后台构建；`resume=True` 从 `manifest.json` 复用 complete 片」。
4. WP-07 C-AD-19 一句话：`顺序两实例 + 锁关闭反事实（W-VERIFY-1）：开锁+reload（A close 后 B open）持久 MMR 叶数==并集（空库 40 / seed 41）、root/行真值一致；lock off+reload off（A/B 均先 open）seed=21（RED）；仅 reload 开 →41（CONTROL，GREEN 承重）；开锁第二写者 busy；不承诺真实并发多写者；R4 跨片 2PC 残差` —— `C_AD_19_REGISTRATION.md:44`（spec §13.5 建议文本）。
5. WP-07 C-AD-15 口径：`不再以 accepted==applied+explicitly_rejected 作唯一信号（构造恒真）`；`非恒真判据 = final_generation == applied_total ∧ final_row_version == applied_total`；`强制单写者后默认路径在单写者下安全；不承诺多写者` —— `GL_C_WP07_LOCK_ADDENDUM.md:20-23`；`LOCK_ROUND.md:44-46`。

---

## 7. 未读到项 / 未独立验证项（不得伪装为已证）

### 7.1 未读到（或只读部分）

1. WP-06 每个 case 的 F40 九件套明细（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`）未逐份打开；只读了 `summary.json` 与 probe 固定产物 JSON。canonical 六值来自 `summary.json`。
2. `AD/impl/wp06/artifacts/summary.json`（919 行）与 `impl/wp06/verify/independent.json`（836 行）**只读部分**（首段/尾段/关键字段），不是全文逐行。
3. `AD/landing/GL_A/WP06/ledger.json` **不存在**；`production\production_results.json`（根）**不存在**。
4. `AD/impl/wp07/cad19/LEAF_T_REPORT.md`、`AD/landing/GL_C/WP07/impl/lock/{LEAF1_REPORT.md,probe/LEAF2_REPORT.md}` 未读。
5. `AD/gn004/WP07_R2/**`、`WP07_R3/**`（及 HARD/SOFT 明细）未读；本叶仅按任务读 `WP07_R4` 与原 `WP07`。
6. `AD/impl/wp06/artifacts/{baseline_1e4,baseline_1e5,build_injection,not_ready_three_way,publish_faults,contracts,f38,manifest_set}.json` 未逐份读（数值经 `summary.json` 与报告转引）。
7. `AD/landing/GL_C/WP07/impl/verify/results/*.json` 已读 7 个（全）；`impl/lock/verify/evidence_f40/**` 九件套明细未逐份读。

### 7.2 未独立验证（本叶只读，不跑）

1. **未复跑任何测试/探针/F40**；所有数字为磁盘产物**转录**，非本叶测量。凡「判据成立」均为文档/JSON 自述，本叶**未给产品性 PASS/FAIL**。
2. **未重算** 1e5 时间、resume 复用、half items、f38 通过数、C-AD-19 六案矩阵。
3. **未做代码级 diff**；仓库无受控提交（`VERIFY_REPORT.md:54` 亦记 `git status` 全 `??`），WP-06/07「未改 protected」只能靠 mtime + hash + grep。本叶仅实测：storage.py `sha256=a6e82162…`、u0_anchor_index.py `sha256=01eb97f8…`（与 C-AD-19 `product_unchanged` 快照**一致**）；runtime.py `sha256=3cc29712…`、sharding.py `sha256=e1615102…`（**无外部快照可比**）。
4. **未验证 HTM1 端到端**（实际无调用点，§2.4）；未跑 dev/live / MDLT / 1e6；未验证 SMB/NFS 锁语义。
5. **未复核 `heavy_case_lock` 当次持有**；WP-06 记录称 run3 锁记录被他线覆盖、run2 有转录件；本叶未核锁日志。
6. **未复核 `GN004_WP07_R4_REVIEW` 之外的 R2/R3 原文**；未复核 `.trae/specs/**` 四锚正文（R4 引用其行号，本叶未读原文件）。
7. **task_id 未独立回填**：本叶不采信自述 task_id，仅转引（§C-3 已标冲突）。

---

## 8. 本叶实测调用点清单（WP-06「生产接线」核心取证）

> 命令：`Select-String -Pattern 'read_sharded_entries\('` / `-Pattern 'read_sharded_entries|sharded_reader|start_sharded_baseline'`，范围 `D:\eureka_agent\modules`（递归 `*.py`）。

**生产代码（`modules/**`）内唯一命中 = 定义处，无任何调用点：**

- `D:\eureka_agent\modules\模块14_崔判官系统\cui\core\runtime.py:2427` → `def read_sharded_entries(self, prefix: str | None = None) -> dict[str, Any]:`

**同一类内的辅助引用（非外部消费者）：**

- `...\runtime.py:2439` → `status = self.start_sharded_baseline(resume=True)`
- `...\runtime.py:2455` → `result = self.sharded_reader.read_all()`
- `...\runtime.py:2318` → `def start_sharded_baseline(`
- `...\runtime.py:2347` → `coverage = self.sharded_reader.coverage()`
- `...\runtime.py:2393` → `def sharded_reader(...)`
- `...\runtime.py:2399` → `def sharding_status(...)`

**唯一的实际调用者均在 test_reports（非生产）：**

- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\landing\GL_A\WP06\probes\probe_wp06_production.py:257,344,459,516,583,618`
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\landing\GL_A\WP06\production\smoke_sharding.py:106,122,158,230,258`

**结论**：`read_sharded_entries(` 在 `modules/**` 的调用点 = **0**；「HTM1 消费入口」目前只是契约名，**不是**已接线的生产调用。

---

（本报告到此结束；除本文件外未写任何路径，未运行任何测试/探针/dev/live，未启停任何进程。）
