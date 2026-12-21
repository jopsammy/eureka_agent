# WP-06 Leaf-3 独立核验报告（冷启动分片）—— 修复后复验（Round 2）

- 日期：2026-11-15（初验 + GL-A 修复后独立复验）
- 角色：WP-06 **Leaf-3（独立核验叶，general）**；非产品作者、非探针作者、非中层
- 写面：仅 `test_reports/f37/drift/anchor-discovery/impl/wp06/verify/**`；**未改产品 / `public/**` / `.anchors/**` / `.eureka/**` / `.trae/**` / 兄弟证据 / 根 `AGENTS.md` / `current-note.md`**
- 独立性：**不采信 Leaf-1/Leaf-2 自述**；数字全部由 `verify/verify_wp06.py` 独立构造/复跑/复算；**未 import** Leaf-2 探针断言（探针仅以隔离包装复跑作交叉核对）。只 import 产品 `cui.core.sharding` + stdlib + `jsonschema`。
- 性质：独立核验结论，**不是闭合声明**；不宣称 WP-06 合流 / GN-004 / 阶段闭合 / 人类验收。

> **修复后结论：59/59 独立判据 PASS，0 FAIL，0 UNDECIDABLE。两条 P1 均经独立证据判定 closed。**
> 修复前红证据完整保留：`verify/independent.pre_fix.json`、`verify/schema.pre_fix.json`、`verify/race.pre_fix.json`、`verify/VERIFY_WP06.pre_fix.md`、`verify/runs/{verify_core,probe_all,probe_f38}/**`。

---

## 0. 四要素速览

| 要素 | 内容 |
|---|---|
| **工程过程** | 初验发现 2 条 P1（resume 跨进程不复用、`read_shard(ok)` 带 `items` 违反冻结 schema）→ GL-A 修复（只读确认）→ 本叶独立复验：`repro_resume` 复现 → 独立 verifier 经 F40+全局锁重跑 → 探针 `--phase all/f38` 经 F40 重跑 → 直接跑产品单测 16 案 → 更新证据/报告。 |
| **交接状态** | 复验完毕；**57→59 条判据全 PASS**；两条 P1 = **closed**；无新 FAIL；无新 P1/P2。 |
| **最终结果** | 1e5≤5s、resume final/unique/dup 正确且**跨进程复用 complete 片**、`read_shard(ok)` **默认原样**过 `Readiness` schema、`read_all` 仍带 items、五值/I-7/旧代回退/发布竞态/静态 review 全 PASS；f38 103+37；产品单测 16 passed。 |
| **残差** | 1e6 未跑（按要求）；性能 ratio/idle-p95 与 Leaf-2 差 >20% 判 D-T4/环境负载（比值仍 <5）；Python 字节码缓存可能被 import 刷新（非源码）；`__pycache__` 已尽量抑制。 |

---

## 1. 证据落点（复验轮）

| 类别 | 路径 |
|---|---|
| 独立 verifier | `verify/verify_wp06.py` |
| 独立输出（本轮） | `verify/independent.json` / `verify/schema.json` / `verify/race.json` / `verify/verify_stdout.log` |
| 修复前红证据（保留） | `verify/independent.pre_fix.json` / `schema.pre_fix.json` / `race.pre_fix.json` / `VERIFY_WP06.pre_fix.md` |
| 最小复现 | `verify/repro_resume.py` + `verify/repro_resume.log` |
| 探针隔离复跑 | `verify/rerun_probe_isolated.py` → `verify/rerun/**`（**未写** Leaf-2 的 `artifacts/**`/`runs/**`） |
| F40 九件套（本轮） | `verify/runs/verify_core_refix/**`、`verify/runs/probe_all_refix/**`、`verify/runs/probe_f38_refix/**` |
| F40 九件套（修复前红） | `verify/runs/verify_core/**`、`verify/runs/probe_all/**`、`verify/runs/probe_f38/**` |
| 产品单测补充 | `verify/pytest_sharding.log` |

---

## 2. 独立复跑命令（正式证据经 F40；>30s 经 heavy_case_lock）

### 2.1 独立 verifier（`verify_core_refix`）

```powershell
python test_reports/_harness/heavy_case_lock.py run --owner GL-A-WP06-VERIFY --timeout 300 -- `
  python test_reports/_harness/test_entry_adapter.py `
  --script "D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp06\verify\verify_wp06.py" `
  --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun `
  --approval-ref "GL-A-WP06-VERIFY:independent-refix" --stall-s 30 `
  --evidence-dir "D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp06\verify\runs\verify_core_refix"
```
结果：adapter **exit 0**，`{PASS:1}`，`wall=14.988s`，九件套齐全；verifier `59/59 PASS`、`selfcheck 20/20`、`red_first 10/10 non_tautological`。

### 2.2 探针 `--phase all` / `--phase f38`（隔离包装）

```powershell
# all
... --script ".../verify/rerun_probe_isolated.py" --script-arg --phase --script-arg all `
    --approved-overrun --approval-ref "GL-A-WP06-VERIFY:probe-all-refix" `
    --evidence-dir ".../verify/runs/probe_all_refix"
# f38
... --script ".../verify/rerun_probe_isolated.py" --script-arg --phase --script-arg f38 `
    --approved-overrun --approval-ref "GL-A-WP06-VERIFY:probe-f38-refix" `
    --evidence-dir ".../verify/runs/probe_f38_refix"
```
结果：两轮 adapter **exit 0**，`{PASS:1}`；`probe_all_refix wall=32.42s`（7 phase 全 PASS：baseline_1e4/1e5、resume、nonblocking、publish_faults、contracts、aggregate），`probe_f38_refix wall=15.5s`（**103 passed + 37 subtests**）。探针聚合（含本轮更新新增的 `resume_reuses_complete_shards`、`readiness_ok_no_items` 判据）**`red_first 17/17 non_tautological`、`selfcheck 41/41 passed`**。

### 2.3 产品单测补充（直接跑，按要求；无 cache/bytecode 写）

```powershell
$env:PYTHONDONTWRITEBYTECODE=1
python -m pytest "D:\eureka_agent\modules\模块14_崔判官系统\tests\test_cui_sharding.py" -q --no-header -p no:cacheprovider
```
结果：**`16 passed in 3.81s`**（含新增 `test_resume_fresh_object_reuses_complete_shards`，`test_cui_sharding.py:208-229`，断言 fresh 对象 resume 后各片 mtime 不变）。

---

## 3. 独立结论表（PASS/FAIL/UNDECIDABLE）

**总计：59 PASS / 0 FAIL / 0 UNDECIDABLE**（逐条 `verify/independent.json.criteria`）。

| 判据面 | 结论 | 关键证据 |
|---|---|---|
| 1e5 baseline（build/行数/唯一/dup/manifest schema/root_hash） | **PASS** | 1.651s≤5；rows=items=unique=100000；dup=0 |
| resume 数据（fresh 子进程 `os._exit(7)`；final/unique/dup） | **PASS** | A/B final=unique=10000、dup=0 |
| **resume 复用（跨进程 complete 片不重建）** | **PASS（P1-1 closed）** | A/B mtime/root_hash 全不变 |
| 五值互异（ok/not_ready/timeout/failed/corrupt） | **PASS** | state 逐值 + key-set 两两不同 |
| **`read_shard(ok)` 默认过 `Readiness` schema** | **PASS（P1-2 closed）** | `schema.json.readiness.ok.valid=true`，无 items |
| `read_all` 仍返回 items | **PASS** | items=800，status=ok |
| I-7（partial 不判空 / complete 判空 / timeout≠empty / 半片≠complete） | **PASS** | 见 §6 |
| publish race（并发紧读下 build complete、0 failed） | **PASS** | 37552 次紧读 + 1077 次 reader 查询，build complete |
| 旧代回退（prev 精确旧代、双坏 corrupt 不返回空） | **PASS** | 见 §7 |
| 静态 review（retry 覆盖、原子序、resume 一致性门、覆盖计数、错误码、stdlib-only、非 mock、无 protected 写） | **PASS** | 见 §8 |
| 性能 ratio<5 | **PASS** | ratio 2.612 |
| 数字复算 | **PASS（2 项 D-T4）** | 见 §4 |

---

## 4. 关键数字（独立复算；不抄 Leaf-2）

| 指标 | 独立值（复验轮） | Leaf-2 | 差异 | 归类 |
|---|---:|---:|---:|---|
| 1e5 build 秒数 | **1.651s** | 1.652s | 0.05% | within-20% |
| 1e5 read_all 秒数 | **0.549s** | 0.505s | 8.7% | within-20% |
| 1e5 rows / items / unique / dup | **100000 / 100000 / 100000 / 0** | 同 | — | — |
| resume_started_from | **3** | 3 | — | — |
| resume A/B final·unique·dup | **10000·10000·0** | 同 | — | — |
| **resume 复用（fresh）重建片数** | **0 / 10** | 未测（原缺陷=10/10） | — | — |
| race 紧读 / reader 查询 | **37552 / 1077** | 12万+ / 391 | 频率不同 | 负载不同 |
| build p95 | **28.339 ms** | 33.3 ms | 14.9% | within-20% |
| idle p95 | **10.851 ms** | 30.7 ms | **64.7%** | **D-T4/环境** |
| p95 ratio | **2.612** | 1.086 | **140%** | **D-T4/环境** |

> **D-T4 归因（非产品红）**：ratio/idle-p95 属负载敏感时序量，本轮空闲后紧邻采样、机器负载与线程调度不同（idle p95 降到 10.85ms → 比值抬升）。**比值 2.612 ≪ 5.0 阈值**，判据通过；不转写为产品红/绿。

---

## 5. 两条 P1 的独立复验（closed）

### 5.1 WP06-RESUME-NO-REUSE → **closed**

- **修复（只读确认）**：`cui/core/sharding.py:_shard_matches` 改为接收 `generation, watermark` 形参（`:787-803`），`_plan` 在 `:749` 传入 `candidate_gen/candidate_watermark`，不再读尚未赋值的 `self._generation/self._watermark`。
- **独立证据（本轮）**：
  - `verify/repro_resume.py`：`same_object` 重建 **0/10**；`fresh_object` 重建 **0/10**，`mtime_changed_shards=[]`。
  - verifier `resume_a_complete_not_rebuilt=PASS`、`resume_b_complete_not_rebuilt=PASS`（fresh 子进程中断后续跑，complete 片 mtime 与 root_hash 全不变）。
  - 探针新增判据 `resume_reuses_complete_shards` 通过（17/17 red-first 之一）。
- **对照（保留红证）**：修复前 `verify/independent.pre_fix.json` 记录 fresh 对象重建 3/3（及 9/9）complete 片；`repro` 当时为 10/10。

### 5.2 WP06-READ_SHARD-OK-ITEMS → **closed**

- **修复（只读确认）**：`ShardReader.read_shard(..., with_items: bool = False)`（`:922-927`）默认返回 `{state,rows}`；`read_all` 仍 `with_items=True`（`:1008`）。
- **独立证据（本轮）**：`verify/schema.json` → `readiness.ok.valid=true`、`ok_default_has_items=false`、`read_all_items=800`；且**旧 bug 形状仍被独立检出**：`ok_with_items_invalid=true`（同一 schema 对 `{state,rows,items}` 判 invalid，red-first 非恒真）。
- **对照（保留红证）**：修复前 `verify/schema.pre_fix.json` 中 `readiness.ok.valid=false`（`items` 触发 `additionalProperties:false`）。

---

## 6. 五值 / schema / I-7（复验）

- 五值：`ok`(rows>0 默认 `{state,rows}`) / `not_ready(partial)` / `timeout` / `failed(CUI-E-920)` / `corrupt(evidence)`，state 逐值正确、key-set 两两不同。
- schema：`ok` **默认原样** valid；`not_ready/timeout/failed/corrupt` 原样 valid；`ok+items`（旧形状）独立判 invalid（保留探测器非恒真）。
- I-7：`items==0+pending` → `is_confirmed_empty=False`；`items==0+complete` → `True`；`timeout` → `False`；半片≠complete；`InjectionSegment` 拒 partial-无因、收 complete-0。

## 7. publish race + 旧代回退（复验）

- race：后台 build（`shards=10,batch=1`）+ 2 紧读 manifest + 3 `read_shard` 读者；构建期紧读 **37552**、reader **1077**；build 最终 **complete**、0 failed；ratio 2.612<5。静态确认 `os.replace` 唯一出现在 `_replace_with_retry`（`:129`），`_atomic_write_bytes`（`:144`）与 shard DB 替换（`:846`）均走 retry，无旁路。
- 旧代回退：gen1(1000,`old:*`)→gen2(1500,`new:*`)，破坏当前 manifest → `fallback_used=True`、旧代 1000 行逐 id 精确、status=ok；当前+prev 双坏 → `corrupt`、`is_confirmed_empty=False`。

## 8. 代码审查（复验，file:line）

| 项 | 结论 | file:line |
|---|---|---|
| resume 一致性门 + 复用判定（传参而非读 self） | PASS | `_plan :711-755`（`:749` 传参），`_shard_matches :787-803` |
| `read_shard` 默认 `with_items=False`；`read_all` 带 items | PASS | `:922-952`（`:927` / `:952`），`read_all` `:954`、`:1008` |
| `_replace_with_retry` 覆盖唯一 `os.replace` | PASS | `:120-135` / `:129` / `:144` / `:846` |
| DB 原子序 `tmp→fsync→replace→manifest` | PASS | `:805-860` 区段、`_write_shard_manifest`、`_publish_global` |
| `read_all` 覆盖计数；错误码 `CUI-E-920/921/922` | PASS | `:1013-1027` 区段；`:31-33` |
| stdlib-only、无 protected 写、非 mock | PASS | imports 顶部；1296 行实实现 |

## 9. 红先证 / 器械自检（复验）

- 红先证：verifier **10/10 non_tautological**（含 1e5≤5s、rows==N、unique==N、resume final/unique/dup、half≠complete、`read_shard_ok_conforms`（RED=ok+items 必 invalid / GREEN=默认 ok valid）、p95ratio<5、race complete、fallback prev、double-bad≠empty）。
- 器械自检：verifier **20/20 passed**（manifest 回读、items=1e5、root_hash 回算、子进程 exit=7、complete 片 3/9 捕获、半片 `.tmp`/final、race 紧读/查询、overlap、idle≥200、schema 计数、prev 文件等）。
- 探针：**17/17 red-first non_tautological**、**41/41 selfcheck passed**（含新增 `resume_reuses_complete_shards`、`readiness_ok_no_items`）；f38 纳入后合计。

## 10. 未闭合项 / 残差

1. **1e6 未跑**（任务要求）。
2. 性能 ratio/idle-p95 与 Leaf-2 差 >20%，判 **D-T4（环境/负载）**，非产品红；比值满足 `<5`。
3. 探针复跑为隔离包装（避免改写兄弟只读证据），逻辑未改，产物落 `verify/rerun/**`。
4. Python `__pycache__` 字节码缓存可能被 import 刷新（非源码/非证据）；verifier/wrapper 已设 `sys.dont_write_bytecode=True`；直接 pytest 用 `PYTHONDONTWRITEBYTECODE=1 -p no:cacheprovider`。
5. `test_cui_sharding.py` 其余非 WP-06 套件未在本报告内复跑（f38 四套件已 103+37）。
6. F40/heavy-lock 的 `heavy_case_last_run.json`/`.heavy_case.lock` 为工具状态（强制入口），非本叶 authored 证据。

## 11. 明确不宣称

- 不宣称 GN-004 通过、不宣称 WP-06 合流/闭合、不宣称整体/阶段闭合、不宣称人类验收。
- 两条 P1 已 **closed**（独立证据），可供 GL-A / LAND-VERIFY / GN-004 / 人类消费；最终合流裁决仍归治理与人类。
