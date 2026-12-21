# VERIFY_WP08 · GL-C / WP-08 独立核验（Leaf-4）

- 日期：2026-11-16
- 角色：GL-C / WP-08 独立核验叶（Leaf-4），叶角色
- 性质：**只核验、只报数字**；**不判 PASS/FAIL、不收口、不改产品、不宣称闭合**
- 强制召回：已加载 `G0-zero-mask-meta-discipline-ritual`（leaf 参考已读）；结论外置独立核验 = 本文件自身
- 独立 harness（本文件目录，均自写、未 import/未复用探针或冒烟脚本的任何断言）：
  - `verify2/independent_wp08.py`（9 个 `--case`：code_facts / preempt / slice / ratio / rss / gc / pack / fs / reader）
  - `verify2/run_regression.py`（3 个回归组，子进程 `CREATE_NO_WINDOW` + 代码级墙 + 仅杀自身 PID 树）
- 输入口径（原文已读）：`landing/GL_C/WP08/GL_C_WP08_WIRING_ADDENDUM.md` §2/§4、`C_AD_14_METRIC_ALIGNMENT.md`、变更档 `20261115_模块14_CAD14产品接线.md` / `20261115_模块14_WP08_GC保留fs退役_pack.md`
- 约束：1e4；**未跑 1e6 / dev / live**；未重启核/桥；未 pip；无弹窗；单案墙 ≤120s（实测最大 15.5s，未触发 `heavy_case_lock`）；全部经 F40 唯一入口适配器

---

## 0. 结论先行（仅「可复现 / 一致 / UNDECIDABLE」；无 PASS/FAIL）

1. **代码事实与自述一致，无功能矛盾**：§1 全部事实项成立（`reconcile_walk` 默认签名、三类 cancel、64 files/4MiB/1s 抢占点、files/bytes/wall 三预算、`iter_oids_interruptible` chunk cancel、`sweep` 仍拒 live `CUI-E-226`、`compact_packs`/链上限、GC digest 修复、fs `FS_RETIRED`/`CUI-E-506`、WP-05/WP-07 未改）。**唯一不一致 = 行号漂移**（Leaf-1 写作后被 Leaf-2 的前置插入推移），属陈旧标签（D-T5），非语义差异。
2. **C-AD-14 产品四指标可复现（1e4 语料、产品 `reconcile_walk`）**：preempt GREEN p50/p95/max = **0.396 / 0.685 / 0.701 ms**（n=20，valid 20/20）；slice 单片 **1 片 / 10000 files / 20,560,000 B / 24.5 ms**；ratio（during=单次在飞产品 walk）**real_full 0.93 / real_bounded 0.89 / proxy_full 1.12 / proxy_bounded 0.85**（p95；两跑 0.79–1.12）；RSS 峰值 **82.3 MB**。
3. **「产品 end-only RED 不可达」被独立证实**：把 `preempt_*` 阈值调到极大再在飞行中置位 cancel，产品仍在 **files=4864 < 10000** 处停下（storage 256-chunk cancel）→ 「产品只末端检查」的 RED 不可达；RED 只能用参考 end-only 循环作反事实（p95 13.2ms）。
4. **WP-08 可复现**：GC RED `CUI-E-226 / hash_mismatch`（abort_oid 与 Leaf-3 逐字相同）、GREEN tombstoned 2 / swept 2 且 live 可读、`sweep(live)` 仍 `CUI-E-226`；pack RED 1→13、GREEN 1/2/3（max 3）、显式 13→1 且 root_hash 不变、GC swept 38、1e4 max 8；fs 退役 9/9 断言成立；旧 reader v1–v4 真读通过。
5. **ratio 2.17 → 1.07 的根因 = during 定义变了，不是产品门变了**：上一轮 during 是 **CPU-bound 参考循环**（`file_work(..., work_rounds)` 逐行烧 CPU），本轮是 **单次在飞产品 `reconcile_walk`（sqlite I/O，释放 GIL）**。我的 CPU-spin 对照把同一判据重新拉回 **2.06–2.64**，方向复现。两组数字**不可跨定义互比**。
6. **UNDECIDABLE（口径边界，非测量缺陷）**：① production-scale（1e6 / 稳定多 walker）下的 ratio 未测；② 旧 reader v2 是**重建**的 legacy root，不是历史真实产物；③ slice/RSS 仅 1e4，不能外推 1e6。

---

## 1. 代码事实（`file:line`，独立扫描）

> 方法：`ast` 解析 `reconcile_walk` 默认参数（非字符串匹配）+ 关键控制流 substring + 文件哈希/mtime。全部命中（35/35 事实项 `ok=true`）。

| # | 事实 | 位置 |
|---|---|---|
| 1 | `reconcile_walk` 冻结默认值 `slice_files=20000 / slice_bytes=67108864 / slice_wall_s=20.0 / preempt_files=64 / preempt_bytes=4194304 / preempt_wall_s=1.0` | `cui/core/runtime.py:2159`（ast 解析通过） |
| 2 | `_cancel_requested` 兼容 `None` / callable / `Event.is_set` | `runtime.py:142`（`is_set` 分支、`callable` 分支均在） |
| 3 | 抢占点三条件「先到」 | `runtime.py:2268`（files≥64）/ `:2269`（bytes≥4MiB）/ `:2270`（wall≥1s） |
| 4 | slice 三预算「先到」 | `runtime.py:2281`（files）/ `:2282`（bytes）/ `:2283`（wall） |
| 5 | `stop_reason` 三态 `preempted/completed` | `runtime.py:2304` |
| 6 | `iter_oids_interruptible` chunk cancel + files/bytes 计量 | `cui/adapters/sqlite/storage.py:1159`；`while not _cancel_requested(cancel)` `:1175`；`fetchmany(step)` `:1176`；SQL `:1173` |
| 7 | `sweep` 仍拒 live `CUI-E-226` | `storage.py:1043` |
| 8 | GC 时相访问器 `tombstone_ts` / `lease_until` | `storage.py:1080` / `:1097` |
| 9 | pack 链上限 + 显式压缩 | `cui/root/tree.py:142`（`_pack_max_chain`）/ `:114`（`CUI_TREE_PACK_COMPACT`）/ `:1877`（apply 处超限即重打包）/ `:544`（`compact_packs`） |
| 10 | GC digest 修复 + pack 可达性 | `tree.py:2448`（`_cas_digest_ok`）/ `:2564`（`_mark_pack_chain`）/ `:2475`（`gc_mark_sweep`） |
| 11 | fs 退役 `FS_RETIRED` / `CUI-E-506` | `cui/adapters/fs/retirement.py:19/3/5`；`fs/storage.py:66`（`guard_open`）；`fs/cas.py`（`guard_open`+`guard_write`） |
| 12 | runtime fs 单分支 fail-closed | `runtime.py:923`（`_require_fs_branch`），`verify`/`rollback` 调用点均在 |
| 13 | WP-05 未改 | `freshness.py` SHA-256 = `8d4419…d61e`，与 `impl/wp05/artifacts/code_fingerprint.json` 的 before/after **逐字相同** |
| 14 | WP-07 锁未改 | `lock.py` SHA-256 = `7f7201…cc09`；mtime `2026-11-04` < runtime/storage/tree 的 `2026-11-16`；无 WP-08 符号；`_writer_lock` / `BEGIN IMMEDIATE` 原样 |

**与自述的差异（仅标签）**

| 项 | 自述 | 实测 | 判定 |
|---|---|---|---|
| `reconcile_walk` 行号 | Leaf-1 `:2114-2266` | `:2159-2310` | 陈旧：Leaf-2 的 fs 分支（`:97/:903/:923`）插在其前，整体下移 ~45 行 |
| `iter_oids_interruptible` 行号 | Leaf-1 `:1125-1147` | `:1159-1180` | 陈旧：Leaf-2 新增 `tombstone_ts`/`lease_until` 插在其前 |
| Leaf-2 其余行号 | `tree.py:2448/2523-2620/130/142/438/468/492/497/529/544`、`storage.py:1080/1097` | 全部逐项命中 | 一致 |

---

## 2. C-AD-14 独立数字 vs Leaf-3（并列，不挑选）

> 同一 1e4 合成语料（每 blob payload 2048B，stored≈2056B）；GREEN 全部走**产品** `CuiRuntime.reconcile_walk`。

### 2.1 preempt（触发 → 停在抢占点，ms）

| 系列 | Leaf-3（n=20）p50/p95/max | Leaf-4（n=20）p50/p95/max |
|---|---|---|
| GREEN（产品 64 files/4MiB/1s） | 0.411 / 0.621 / 0.670 | **0.396 / 0.685 / 0.701** |
| RED（参考 end-of-scan only） | 9.029 / 12.486 / 14.390 | **6.981 / 13.202 / 15.193** |

- 我的器械自检：valid **20/20**；`t_start < t_trigger < t_stop` 20/20；GREEN 全部 `preempted=true` 且 `files<10000`；RED 全部扫满 10000；baseline walk 25.28ms；参考全扫 20.20ms。
- **「产品 end-only RED 不可达」独立验证**：`preempt_files=1e9 / preempt_bytes=1e18 / preempt_wall_s=1e9 / slice 全开` + 飞行中 cancel → `preempted=true, files=4864, stop_reason=preempted`（<10000）→ 产品无法只末端检查（storage 256-chunk + runtime 64-file 双保险）。因此 RED 只能用参考循环作反事实，**不是产品红**。

### 2.2 slice budget

| 运行 | Leaf-3 | Leaf-4 |
|---|---|---|
| gate（默认 caps） | 1 片 / 10000 / 20,560,000 B / 27.61 ms | **1 片 / 10000 / 20,560,000 B / 24.50 ms** |
| sensitivity（`slice_files=1000`，仅诊断） | 10 片 × 1000 | **10 片 × 1000** |
| nobudget（files ∞ / bytes 0 / wall 0） | 1 片 / 10000 | **1 片 / 10000** |

- 我的断言：三列长度对齐、`sum(slice_bytes)==bytes`、单片 files≤20000、单片 wall≤20s、`source=storage.iter_oids_interruptible`、全 10000 行 —— 全部成立。
- **口径提醒**：24.5ms ≪ 20s，说明 1e4 下单片预算根本未触 wall；`slice≤20s` 在 1e4 上**没有区分力**（D-T1），不能当 1e6 的 headroom 证据。

### 2.3 ratio = `injection_p95_during / injection_p95_idle`

REAL = `u0_injection_formatter.build_segment`（bounded ids=100 / full ids=10000）；PROXY = `u0_injection_index.MemoryIndex.range_query`（bounded `scope='seg005'` / full）。

| 工作负载 | Leaf-3 ratio(p95) | L4 run1 ratio(p95 / p50) | L4 run2 ratio(p95 / p50) |
|---|---:|---|---|
| proxy_bounded | 0.882 | **0.854 / 0.961** | **0.786 / 0.953** |
| proxy_full | 0.848 | **1.119 / 0.961** | **1.094 / 0.915** |
| real_bounded | 1.040 | **0.893 / 0.957** | **0.981 / 1.003** |
| real_full | **1.069** | **0.928 / 0.920** | **0.926 / 0.958** |

- during 定义（本轮，产品）：独立线程上**单次在飞产品 `reconcile_walk`** 循环；实测 `iters=1`、`last_files=10000`、`elapsed 0.59–0.73s` vs 采样窗 `0.49–0.60s`（`overlapped=true`）——walk 主要被 sqlite I/O 与采样线程的 GIL 交错拉长，**不是稳定重负载**。
- 对照：无后台 ≈1（p50 0.94–1.01）；**CPU-spin 对照**（复现上一轮 CPU-bound during）把 real_full 拉到 **2.061 / 2.639**（p95），proxy_full **3.088 / 3.843**。
- **判据非恒真**：同一公式在同一语料上可 ≈0.8、可 >2.6，取决于 during 定义。

### 2.4 RSS

| 项 | Leaf-3 | Leaf-4 |
|---|---|---|
| peak | 102.168 MB | **82.309 MB**（before 27.66） |
| avail | 11,765 MB | 11,240 MB |

- psutil 可用、样本非空；1e4 下远低于 1GB（同样属 D-T1 的「结构性绿」）。

---

## 3. WP-08 独立复跑

### 3.1 GC（pack-on 端到端）

| 侧 | 数据（Leaf-4） |
|---|---|
| RED（monkeypatch 回旧判据 `sha256(raw)==oid`） | `gc1_aborted=true, code=CUI-E-226, reason=hash_mismatch, abort_oid=bd08d43f6f5f41485dc855936062208df00fd35b7dd467545c1ef37a497fc9bc`；tombstoned 0、swept 0；dead blob 与旧 root 仍在 |
| GREEN（现行 `_cas_digest_ok`） | 不中止；tombstoned 2（dead blob + 旧 root）；swept 2；`dead_blob_present=false`、`live_blob_present=true`、live 内容可读；entries `[b,c,d]`；`verify_ok=true` |
| live 拒绝 | `storage.sweep(live_oid)` → **`CUI-E-226`**（保留原语义） |

- 与 Leaf-3 逐项一致，**`abort_oid` 逐字相同**（同一确定性 fixture）。

### 3.2 pack 链有界 + 压缩

| 侧 | 数据（Leaf-4） |
|---|---|
| RED（`CUI_TREE_PACK_COMPACT=0`，max_chain=3，12 applies） | depths `1..13`，final **13** |
| GREEN（auto，max_chain=3） | depths `1,2,3,1,2,3,…`，max **3**，final **1** |
| 显式 `compact_packs`（对 13 链） | chain_before 13 → after **1**；**root_hash 不变**；verify ok；entries `[a,b,c,d]`；get 全通过；随后 GC swept **38**，旧 pack head 不存在 |
| 1e4 规模（默认 max_chain=8，build+10 applies） | depths `1..8,1,2,3`，max **8**；`compact_packs` 3→1，root_hash 不变，verify ok，entries **10000** |

- 与 Leaf-3 语义一致。差异仅：我的 1e4 fixture 是 build+10 applies（11 个深度采样）、touch 路径为 `n00000.txt`，故 final depth 3 vs Leaf-3 报 2；上限 8 与压缩行为一致。

### 3.3 旧 reader v1–v4（真读：持久化 → 关闭 → `read_only=True` 重开 → 新 `RootTree`）

| 形状 | format | pack_oids | entries | verify | proof |
|---|---:|---:|---|---|---|
| v1（无 vector） | 1 | 0 | a,b,c,d | ok | 1027 B |
| v2（ShardVector，leaves=ShardRoot oid） | 2 | — | a,b,c,d | ok | 1027 B |
| v3（vector descriptors，per-node CAS） | 3 | 0 | a,b,c,d | ok | 1027 B |
| v4（descriptors + pack，默认） | 4 | 1 | a,b,c,d | ok | 1027 B |

### 3.4 fs 退役

| 项 | 结果 |
|---|---|
| 标志关：blob / root 往返 | 真 |
| 标志开：可写 open / 已开实例写 / `create_runtime(backend="fs")` | 三处均 `CUI-E-506` + `FS_RETIRED` |
| 只读检查通道 | 允许，root 往返成立 |
| fs runtime `verify` / `rollback`（退役态） | 均 `CUI-E-506` + `FS_RETIRED`；关标志后 `verify` 正常 |
| sqlite（标志=1） | `state=ready`、`verify` 正常、无 `FS_RETIRED` |

---

## 4. 回归（经 F40 唯一入口；子进程 `CREATE_NO_WINDOW`）

| 组 | 结果 | 证据 |
|---|---|---|
| `tests/test_cui_storage_native.py` | `Ran 32 tests` / `OK` | `evidence_f40/reg_storage/` |
| f38 四文件 | **103 passed, 37 subtests passed** | `evidence_f40/reg_f38/` |
| tree 相关（`test_cui_root.py` + `test_cui_sharding.py`） | **55 passed, 16 subtests passed** | `evidence_f40/reg_tree/` |

---

## 5. ratio 定义变化核对（2.17 → 1.07）

| 维度 | 上一轮（`preempt_slice` / `verify`） | 本轮（Leaf-3 / Leaf-4） |
|---|---|---|
| during 实现 | `reference_loop`（**NOT wired product**） | 产品 `CuiRuntime.reconcile_walk` |
| 每行成本 | `file_work(acc, size, work_rounds)` 纯 Python **烧 CPU**（`probe_cad14.py:212-260`） | sqlite `fetchmany` + 轻量计数（**I/O-bound，释放 GIL**） |
| real_full ratio | **2.1346**（另两跑 2.2404 / 2.1676） | **0.93**（Leaf-3 1.069；我两跑 0.928/0.926） |
| 对照证据 | heavy 对照 2.1725 | 我的 CPU-spin 对照 **2.061 / 2.639** |

**结论（只描述）**：两组数字不是同一口径；阈值 `≤2.0` 未变。**2.17 属「参考循环 + CPU-bound during」下的值，1.07 属「单次在飞产品 walk（I/O）+ 1e4」下的值**。我的 CPU-spin 对照在同一 harness 内把 real_full 拉回 2.06–2.64，说明差异由 during 负载形态解释，而非实现回归。

---

## 6. 反 D-T 审计（是否影响解释）

| 类别 | 观察 | 是否影响解释 |
|---|---|---|
| **D-T1** 判据恒真/恒假 | slice wall 24.5ms≪20s、RSS 82MB≪1GB 在 1e4 上是**结构性绿**，无区分力；`live_sweep_reject` 依赖错误码而非消息 | **影响 headroom 结论**（不能外推 1e6）；不影响方向：slice 用 sensitivity(10×1000)/nobudget 区分，ratio 用 no-bg≈1 与 CPU-spin>2 区分，GC/pack 用 RED/GREEN 区分 |
| **D-T2** 器械缺陷 | p95 在 n=25 上是**次大值**，噪声大；已补 p50。psutil 可用；回归子进程 `CREATE_NO_WINDOW` + 文件重定向 + 仅杀自身 PID 树；无端口/CDP 依赖 | 有影响：ratio p95 在 run 间可差 ~0.3；已用 p50（0.92–1.00）+ 两跑稳态收敛 |
| **D-T3** fixture/环境 | 1e4 合成语料；GC/reader 为**合成持久化形状**；`modules/` 在 git 中未跟踪（`?? modules/`），无 diff 基线 → 用 SHA-256 + mtime | 有影响：属 bounded-proxy，不是真实工作区证据；v2 尤其只是**形状级**兼容 |
| **D-T4** flake/负载敏感 | **暖机偏差实测存在**：首跑（未暖机）proxy_full 0.425 / real_full 0.717；加 8 轮暖机后 1.119 / 0.928（首跑证据目录被暖机复跑覆盖，仅作 D-T4 观察，不作为可复算数字）。后台单 walk 被 GIL 拉到 0.6–0.7s，`iters=1` | **有影响**：ratio 必须同时声明 during 定义 + 是否暖机；跨定义/跨暖机状态不可互比 |
| **D-T5** stale/契约漂移 | Leaf-1 行号（`2114→2159`、`1125→1159`）；Leaf-3 1e4 pack 深度序列长度/末值；上一轮 `preempt_p95` 实为查询延迟标签 | **不影响语义**：均为陈旧标签；本轮产品接线后 preempt 标签已由真实「触发→停」测量取代 |

---

## 7. F40 六值 / 证据

- 唯一入口：`test_reports/_harness/test_entry_adapter.py`；参数 `--case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref "GL_C_WP08_VERIFY2" --cwd D:\eureka_agent`。
- 六值计数：**PASS 13 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0**；`max wall_actual = 15.50s`（<30s，未持 `heavy_case_lock`；所有子进程 `CREATE_NO_WINDOW`；`finally` 清理临时目录）。
- 每案证据：`verify2/evidence_f40/<case>/**`（`result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt / resources.json / orphans.json`），`orphans.json` 均为空。
- **F40 的 `PASS` 仅表示脚本墙内自然结束（exit 0），不是产品 PASS/FAIL。**

---

## 8. 实际写过路径（全部在授权写面内）

- `test_reports/f37/drift/anchor-discovery/impl/wp08/verify2/independent_wp08.py`
- `test_reports/f37/drift/anchor-discovery/impl/wp08/verify2/run_regression.py`
- `test_reports/f37/drift/anchor-discovery/impl/wp08/verify2/VERIFY_WP08.md`
- `test_reports/f37/drift/anchor-discovery/impl/wp08/verify2/independent_result.json`
- `test_reports/f37/drift/anchor-discovery/impl/wp08/verify2/results/*.json`
- `test_reports/f37/drift/anchor-discovery/impl/wp08/verify2/evidence_f40/**`
- `test_reports/f37/drift/anchor-discovery/impl/wp08/verify2/logs/*.log`

**未写**：产品 `modules/**`、`tests/**`、`public/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、根锚点、其它 impl 子目录（`wiring/`、`pack_fs/`、`probe/`、`preempt_slice/`、`verify/` 只读）。

---

## 9. 残差 / 建议（只建议，不判 PASS/FAIL）

1. **ratio 若要作门判定**，必须先裁定 during 定义（参考 CPU-bound vs 产品 I/O-bound、单 walk vs 稳定多 walker）并固定暖机；否则同一产品可在 0.8–2.6 间取值（D-T4 已实证）。
2. **1e6 未测**：slice 20s / RSS / ratio 的 1e4 数字不能外推；`UNDECIDABLE(scope=1e4)`。
3. **旧 reader v2** 建议以真实历史产物（而非重建形状）补一次只读兼容，消除 D-T3 对 v2 的限定。
4. 建议主线程把「Leaf-1 行号陈旧」登记为文档性 D-T5 修正，不触发产品改动。
