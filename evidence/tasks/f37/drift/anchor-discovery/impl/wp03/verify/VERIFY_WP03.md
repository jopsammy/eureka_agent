# Leaf-3 · WP-03 独立核验报告（分片索引 + 注入 formatter）

- 角色：**GL-B/WP-03 独立核验叶（Leaf-3）**；中层 = GL-B；不采信 Leaf-1 / Leaf-2 自述。
- 日期：2026-11-15（W3）。
- 召回：`G0-zero-mask-meta-discipline-ritual`（叶）+ `popper-sword-coding`（证据勘察 / 红先证 / 器械自检 / 归因二次验证 / 禁镜像 mock）。
- 被核对象（只读）：`modules/模块0_核适配层/{u0_anchor_index.py,u0_injection_formatter.py}` + Leaf-2 产物 `impl/wp03/{probe_wp03_index.py,build_wp03_fixtures.py,LEAF2_REPORT.md,artifacts/**,evidence/**}`。
- 本报告**不宣称 WP-03 闭合**：红项回 GL-B / Leaf-1；最终闭合归 GL-B 整合 + GN-004 + 人类。
- 唯一入口：全部正式执行经 `test_reports/_harness/test_entry_adapter.py`（case 110s / whole 120s，无审批越墙）。

> 🔄 **最新为 §15（2026-11-15 第八轮）：收口一致性复检（F1–F5 最小修复后；只读，不跑重活）。**
> **F1/F2/F3/F5 闭合；F4 权威层闭合（ledger + RESULTS + CLOSEOUT 均 5.831 + 早期舍入注）；四值 = PASS（残留 2 项轻微观察，均在 stage2_evidence 历史段）。数值/门未变：5.831、D1 207.211 / D2 289.98 / per-shard 25.992 / raw 207.54 / cold 49.72 / G-9 PASS。**
> §14 为 Gate R4.2 收口一致性首轮（判 FAIL，F1–F5）；§13 Disk/quiet-window，§12 Gate Stage 1，§11 soft on/off @1e5，§10 O1+O2，§9 D3+R1 / L1/L2/L3，§0–§8 更早。

---

## 0. 一句话结论

**Leaf-2 的 `PASS` 在本机不可完整复现。** 两项硬指标独立复测为红：

1. **`apply_changes` Δ100 ≤5ms —— 在覆盖契约所指 Δ 路径（删除 / 改路径）的 mixed 口径下不成立**（mixed = modify 50% / add 30% / delete 20%，见 GAP change 场景 `exp3/_harness/corpus3.py:13`）：三次带逐跑证据的 1e6 正式跑 median = **4.811 / 4.795 / 5.273 ms**（2 过 1 过线），另 5 次正式跑为 5.034 / 5.078 / **5.199** / 6.731 / **7.146**；**8 次正式跑中 6 次 >5ms**，p90 达 5.17–27.27ms。同口径的 body-only（Leaf-2 实际设门的形状，**不含任何删除/路由操作**）稳定 **2.10–2.70ms**。⇒ **门被收缩成不触及契约 §2.3-4 所指缺陷路径的形状**，且替换后的 mixed 门本身不具备余量。
2. **1e6 RSS <200MB —— 不成立**：build 峰值 **203.74 / 206.92 / 205.51 MB**，产品相峰值 **203.97 / 207.00 / 205.60 MB**，整体峰值 212–215MB。**build-only 与产品相两种口径都超门**（Leaf-2 报 199.06 / 200.59，把门压在 build-only 199.06 上）。⇒ **RSS 门基准被替换**，替换前的产品相数值本身就是红。

**无证据表明数据伪造**；差异来自 (a) 门口径替换（Δ100 形状、RSS 基准）与 (b) 主机速度/负载差（Leaf-2 同机 build 43.26s，本机 26.7–32.2s；其 body 4.357ms vs 本机 2.10–2.50ms，比例一致）。**mixed/body 比例两边一致（their 2.20× / mine 2.1–2.3×）**，说明没有 mixed 专属的复杂度缺陷，失败来自绝对值贴着门 + 主机敏感。

---

## 1. 独立测量（自写脚本，不复用 Leaf-2 `measure_delta`）

脚本：`impl/wp03/verify/independent_wp03.py`（自建 fixture、自建 delta 批次、自建计时/RSS/消融）。
聚合：`impl/wp03/verify/independent_result.json`；逐跑留档：`impl/wp03/verify/runs/**`。

口径（与组契约 §4 一致）：`wal_checkpoint(TRUNCATE)` 建稳态 → warm 2–3 次（不计时）→ ≥5 次计时取 median；**delta 批次在计时区外构建**；**无 per-run `gc.collect()`**。

### 1.1 1e6（三次带证据的正式跑）

| 指标 | run A `21076` | run B `24552` | run C `18960` | 门 |
|---|---:|---:|---:|---|
| build（流式 S=8） | 27.19 s | 27.19 s | 32.22 s | — |
| rows | 1,000,000 | 1,000,000 | 1,000,000 | ==1e6 |
| **Δ100 mixed_gap**（50mod+30add+20del）median / min / p90 / max | **4.811 / 4.512 / 5.173 / 5.173** | **4.795 / 4.632 / 6.950 / 6.950** | **5.273 / 4.839 / 27.274 / 27.274** | ≤5 ms |
| Δ100 mixed_leaf2（60mod+20add+20del，Leaf-2 形状） median | 4.739 | 5.449 | 5.173 | 记录 |
| **Δ100 body**（100 body-modify） median / min / p90 / max | **2.096 / 1.963 / 4.311 / 4.311** | **2.502 / 2.001 / 3.422 / 3.422** | **2.118 / 1.935 / 2.974 / 2.974** | ≤5 ms |
| Δ100 move50+del50（50 改路径 + 50 删） median | 5.212 | 6.301 | 5.398 | 诊断 |
| `query_anchor` median（1200 采样） | 22.5 µs | 22.3 µs | 22.7 µs | ≤100 µs |
| `build_segment` k=100 `validate=False` median | 0.323 ms | 0.317 ms | 0.331 ms | ≤5 ms |
| `build_segment` k=100 `validate=True`（R1 单列，不作门） | 4.782 ms | 5.107 ms | 4.033 ms | — |
| **RSS baseline** | 38.66 MB | 38.57 MB | 38.69 MB | — |
| **RSS build 峰值** | **203.74 MB** | **206.92 MB** | **205.51 MB** | <200 MB |
| RSS build 后稳态 | 203.74 | 206.92 | 205.51 | — |
| RSS query 后 | 203.74 | 206.92 | 205.51 | — |
| RSS Δ 后（产品相峰值） | **203.97 MB** | **207.00 MB** | **205.60 MB** | <200 MB |
| RSS 整体峰值（含 harness 全扫） | 212.16 MB | 215.31 MB | 213.64 MB | — |
| storage（WAL checkpoint 后） | 346.8 MB | 346.8 MB | 346.8 MB | 记录 |
| **cold reopen**（close → 重开，MMR 重建） | 4055.5 ms，root 稳定，rows 998910==998910 | 4077.7 ms，稳定 | 3985.9 ms，稳定 | 记录（R5b） |
| index 内部足迹 `memory_footprint` | MMR 64,001,664 B；cache 0 条；cache 预算 8MB | 同 | 同 | — |

> rows 998,910 = 1,000,000 + 1,000（Δ 新增）− 2,090（Δ 删除：4 形状 990 + 消融 800 + 跑序探针 300），非行数缺失。
>
> **RSS harness 偏差控制**：Leaf-2 构建前用 `gc.freeze()`。本叶加跑一次 `--gc-freeze` 同条件对照：build **206.56 MB** / 产品相 **206.71 MB**（`runs/perf1e6_20261115T040849Z_6508.json`）——**冻结不改变结论**，RSS 红不是本叶 harness 造成。

### 1.2 1e5（正式跑 `13640`）

| 指标 | 实测 | 门 |
|---|---:|---|
| build | 2.21 s | — |
| **Δ100 mixed_gap** median / min / p90 / max | **4.781 / 4.270 / 6.810 / 6.810** | ≤5 ms |
| Δ100 mixed_leaf2 median | 4.269 | 记录 |
| **Δ100 body** median / min / p90 / max | **2.169 / 1.966 / 2.705 / 2.705** | ≤5 ms |
| Δ100 move50+del50 median（含 1 次 45.1ms 尾刺） | 5.625 | 诊断 |
| query median（1200） | 13.7 µs | ≤100 µs |
| segment k=100 hot | 0.324 ms | ≤5 ms |
| segment validate=True | 4.209 ms | — |
| RSS build / 产品相 / 整体 | 99.92 / 100.25 / 102.50 MB | 记录（1e6 才设门） |

### 1.3 `EXPLAIN`（真跑，1e6）

```
SEARCH anchors USING INDEX idx_scope (scope=? AND claim_type=? AND status=?)
SEARCH anchors USING COVERING INDEX sqlite_autoindex_anchors_1 (anchor_id=?)   -- point lookup
SEARCH path_router USING INDEX idx_router_anchor (anchor_id=?)                 -- delta delete
```
- shard 索引目录：`idx_scope`、`sqlite_autoindex_anchors_1`（PK）、`sqlite_autoindex_mmr_index_1/2`；**无 `idx_path`**（产品主动 `DROP INDEX IF EXISTS idx_path`）。
- router 索引：`idx_router_anchor` + `sqlite_autoindex_path_router_1`。

### 1.4 WAL / 跑序敏感性（为什么 Leaf-2 的 9.567 与我的 4.8 都真实）

同一 mixed_gap 形状，三段测量（1e6，canonical run）：

| 场景 | median | 样本 |
|---|---:|---|
| ① 首次 `TRUNCATE` 后（本报告主口径） | **4.811** | 5.17 / 4.94 / 4.60 / 4.96 / 4.74 / 4.88 / 4.51 / 4.68 |
| ② 先跑 15 次 body（复刻 Leaf-2 跑序，不再 checkpoint） | **6.307** | 见 `runs/perf1e6_20261115T035651Z_21076.json` → `delta_order_probe` |
| ③ 第二次 `TRUNCATE` 后 5 跑 | **4.824** | 首跑固定吃尾刺：三次跑分别 **14.495 / 14.475 / 19.181 ms**（`warm=0` 时尾刺落进首样本；主口径 `warm≥2` 已把它吸收） |

⇒ **WAL 状态/跑序能把同一形状推过 5ms**；契约已声明「WAL checkpoint 尾刺单列，不作门」，故主门取①的 median。但这也说明：**该门没有余量**，任何一次跑序或负载变化都会翻转结论。rep-b 的 max 27.27ms 即单次尾刺。

### 1.5 全部正式跑（1e6 mixed_gap median 分布）

| 证据 | run_id | mixed median | RSS build / 产品相 | 备注 |
|---|---|---:|---|---|
| `evidence_canonical` + `runs/perf1e6_20261115T035651Z_21076.json` | 20261115T035601Z_13964 | 4.811 | 203.74 / 203.97 | 主证据 |
| `runs/perf1e6_20261115T035747Z_24552.json` | 20261115T035747Z_21440 | 4.795 | 206.92 / 207.00 | 重复 1 |
| `runs/perf1e6_20261115T035828Z_18960.json` | 20261115T035747Z_21440 | 5.273 | 205.51 / 205.60 | 重复 2（**>5**） |
| `runs/perf1e6_r3.json` | 20261115T035411Z_26152 | 6.731 | 202.11 / 202.73 | **>5** |
| `runs/perf1e6_20261115T040541Z_4576.json`（final 脚本，含 temp/f701 自检） | 20261115T040506Z_6532 | 5.199 | 204.80 / 204.99 | **>5** |
| `runs/perf1e6_20261115T040956Z_22872.json`（aggregate 当前项） | 20261115T040920Z_24228 | 7.146 | 204.23 / 204.33 | **>5**（负载窗：query 27.9µs / body 2.70ms） |
| `runs/perf1e6_20261115T040849Z_6508.json`（`--gc-freeze` 控制） | 20261115T040814Z_19188 | 4.724 | 206.56 / 206.71 | RSS 对照 |
| `evidence/…20261115T035203Z_7948`（指标未留档） | 20261115T035203Z_7948 | 5.078 | 206.18 / 206.18 | **>5**（观察值） |
| `evidence_r2/…`（指标未留档） | 20261115T035331Z_10716 | 5.034 | 206.16 / 206.16 | **>5**（观察值） |

8 次默认正式 1e6 跑：mixed **4.795 / 4.811 / 5.034 / 5.078 / 5.199 / 5.273 / 6.731 / 7.146** ⇒ **6/8 >5ms**；**8/8 RSS >200MB**（202.11–206.92；+ `gc.freeze` 控制 206.56 ⇒ 9/9）。其中 6 次保留逐跑 JSON，2 次指标未留档（仅 adapter 状态 + 本报告观察值）。

**负载相关性（关键）**：mixed ≈ 2.3–2.6 × body。同一批跑里 body 2.096 → mixed 4.811；body 2.702（负载窗）→ mixed 7.146。⇒ **5ms mixed 门在本机等价于「body ≤ ~2.2ms」**，而 body 在 2.0–2.7ms 随负载浮动 ⇒ **门的红绿是负载掷币**，不是产品复杂度突变。

---

## 2. B · 判据真实性（反事实 / 消融）

脚本内 `redgreen()` 严格两跑制：**RED = 断言错误期望，必须抛 `AssertionError`**；**GREEN = 正向断言通过**。

| # | 判据 | RED（反事实原文，必抛） | GREEN |
|---|---|---|---|
| B1 | query ≤100µs | `counterfactual: full-scan lookup should exceed 100.0us (measured 331357.2us)` | 索引 median 22.5µs |
| B2 | segment k100 ≤5ms | `counterfactual: O(N) fullscan segment should exceed 5.0ms (measured 1199.13ms)`（scanned 1e6） | 热路径 0.323ms |
| B3 | **Δ100 router 索引承重（产品路径）** | drop `idx_router_anchor` → `SCAN path_router` → 产品 `apply_changes(rows=[], deleted=100)` = **143.1 / 144.6 / 142.0 ms**（1e6）/ 17.2–21.7ms（1e5） | restore → `SEARCH … USING INDEX idx_router_anchor` → **4.10 / 4.36 / 4.06 ms**（1e6）/ 4.03ms（1e5），≥3× 加速断言通过 |
| B4 | 截断 501 无计数必拒 | `counterfactual: real schema should (wrongly) accept 501 items without k_truncated -- it rejected: IDX-E-SCHEMA … 'k_included'/'k_total'/'k_truncated' are a required property` | 真实 schema 拒 + `validate_envelope` 拒（`envelope invalid: 501 items without k_truncated`） |
| B5 | 截断拒绝不是「501 非法」 | 同一 payload 补 `k_truncated=true/k_total=501/k_included=501` → **真实 schema 接受**（证明唯一判别是计数，不是条数） | — |
| B6 | not_ready ≠ 空 | `counterfactual: items==0 + partial(not_ready) should be 'confirmed empty' (it is not)` | `is_confirmed_empty == False` |
| B7 | 契约篡改必拒（7 例） | 全部 `rejected=True, code=IDX-E-SCHEMA`：AnchorRecord.status / content_oid / missing source_state；InjectionSegment.item missing source_state / partial 无原因；ShardManifest.failed 无 error_code / pending rows>0 | 合法 payload 三契约全接受 |
| B8 | memory 1e5 显式上限 | 100,001 条 → `IDX-E-CACHE-LIMIT`（显式，不静默） | 100,000 条建成 |

**关键差异（与 Leaf-2 的 B3）**：Leaf-2 的 RED 是**手写逐行循环** `DELETE FROM path_router WHERE anchor_id = ?` ×100（`probe_wp03_index.py:743-748`），测的是**产品不会走的形状**；产品实际是**一次 `DELETE … WHERE anchor_id IN (100 params)`**（`u0_anchor_index.py:1063-1068`）。本叶的 RED/GREEN 走真实 `apply_changes`（产品路径），故 RED 只有 143ms（不是 637ms），但仍 >5ms —— 索引确实承重，只是 Leaf-2 的红是**替代路径**，不是被修缺陷的真实路径。

---

## 3. C · 代码事实核对（file:line）

| 项 | 结论 | 证据 |
|---|---|---|
| 分片键 | `sha256(anchor_id)[:8] % S`（确定性） | `u0_anchor_index.py:993-995`（`_shard_index_of`），`997-1000` |
| 路由库 + `idx_router_anchor` | 建表 + 建索引，存在 | `910-917`（建索引 `916`） |
| `idx_path` 已移除 | 建表后主动 `DROP INDEX IF EXISTS idx_path` | `942-945`（`945`）；运行时 catalog 复核无 `idx_path` |
| 分片表 / `idx_scope` | `anchors(...)` PK=anchor_id + `idx_scope(scope,claim_type,status)` | `933-941` |
| PRAGMA | `journal_mode=WAL` / `synchronous=NORMAL` / `cache_size=-8192` | `922-927` |
| `apply_changes` 事务形态 | 流式；**每片 ≤2000 行一批**（`_ROWS_PER_BATCH=2000` `854`）；**每片 1 事务**（`with conn` `1242`）；**router 1 事务**（`with self._router` `1062-1073`）+ `executemany` | `1287-1342`；`_flush_shard 1232-1252`；`_flush_router 1057-1076`；`_SQL_VARS=900` `862` |
| delta 路径复杂度 | 删除/改路径走 PK（`WHERE anchor_id IN (...)` `1204-1209`、`1225-1226`）或 `idx_router_anchor`（`1063-1068`）；无逐行全扫 | `_existing 1082-1101`；`_delete_batch 1198-1230` |
| 点查 | `get_anchor` 缓存/单点 PK；`get_path` 走 router PK→点查 | `1346-1361`；`1363-1370` |
| `range_query` 最左前缀 | `scope → claim_type → status` 的 `idx_scope` 前缀 | `1380-1392`（`1392` 注释） |
| 读缓存 | 紧凑 tuple + **8MB 字节预算** + `cache_limit` 双驱逐 | `867`、`1009-1034` |
| MMR 复杂度 | `append` O(log n)（`395-413`）、`append_many` O(k)（`415-447`）、`update_many` ~2k 哈希（`456-492`）、`batch_build` O(n)（`494-507`）、`root` O(1)（`509-513`） | 同上 |
| **未复用 `core/merkle.py`** | 无 import；文档显式说明旧实现 O(N)/append | `30-41`；静态 grep 无 `core.merkle` |
| 活叶 digest 不落盘 | `mmr_leaf` 只存**墓碑位置**；活叶 digest 由 `anchors` 行重建 | `1103-1119`（注释 `1108-1111`）、`_rebuild_leaf_sequence 300-335` |
| 重开重建 | `batch_build(_rebuild_leaf_sequence(conn))` | `969`；实测 cold reopen 3.99–4.08s（R5b 记 6.14s，本机更快） |
| `build_segment(validate=False)` 仍校信封 | `validate=False → validate_envelope`（五顶层字段 / watermark / complete-partial 不变量 / 截断计数 / item 字段白名单），仅跳过逐条 jsonschema | `u0_injection_formatter.py:309-313`、`170-251` |
| `is_confirmed_empty` 四条件 | `items==0 ∧ state==complete ∧ not_ready==0 ∧ timeout==0`（+ missing 为空） | `316-336` |
| 截断计数 | `k_truncated/k_total/k_included`；`k>limit` 才截断 | `296-301`；envelope 强制 `232-245` |
| coverage 映射 | `failed|corrupt→missing`；`pending|building|partial→not_ready`；`timeout→timeout`；未知态 fail-closed | `135-162` |
| **不写 `.anchors`** | 全文唯一 `.anchors` 出现在文档字符串（“never writes”）；运行时 `index_catalog` / 实测未触碰 | `69`；`Get-Item .anchors` mtime 2026-11-08（早于本会话） |
| memory cap / open_index | 超 `cache_limit` → `IDX-E-CACHE-LIMIT`；`n_hint>limit` → `ShardedIndex` | `642-671`；`1498-1528` |

---

## 4. D · 器械自检

| 自检 | 1e6 (A/B/C) | 1e5 | truth | 判 |
|---|---|---|---|---|
| rows == N | 1,000,000 ×3 | 100,000 | — | ✅ |
| `query_hits > 0` | 1200 ×3 | 1200 | — | ✅ |
| `segment_items == k` | 100 ×3 | 100 | 501→500 | ✅ |
| `processed == Δ` | 每个形状每次 100（4 形状 ×11 跑） | 同 | — | ✅ |
| EXPLAIN 命中 | `idx_scope` / PK / `idx_router_anchor` 全命中 | 同 | — | ✅ |
| RSS 采样非空 | 1e6 全程 30ms 采样（>1000 点） | 同 | — | ✅ |
| fixture 由真实 schema 校验 | 抽样 3,500 行 `anchor_record` 全通过 | 同 | — | ✅ |
| F701 5/5 可见 | — | — | 5/5（WP-04 manifest 声明 vs segment 输出） | ✅ |
| 临时目录清理 | `temp_dir_removed=True`（final run `4576`，另两跑为脚本加入该自检之前） | True（`%TEMP%` 无残留） | — | ✅ |
| orphans | adapter 各案 `orphans=[]`（canonical / final / 重复跑全空） | `[]` | `[]` | ✅ |
| 全扫 counterfactual 真执行 | scanned=1e6 / 1e5 | 1e5 | — | ✅ |
| 消融计划真变 | `SCAN` ↔ `USING INDEX` 各命中 | 同 | — | ✅ |

> 无「锚点命中 0 却报缺陷」；无空候选比例（segment fullscan 与 hot 均返回 100 条）。

---

## 5. E · 归因二次验证（Leaf-2 的 PASS 是否成立）

| # | 自问 | 结论 | 证据 |
|---|---|---|---|
| E1 | 门是否被替换（body vs mixed）？ | **是（覆盖收缩）**。`apply_changes_d100_le_5ms` 的 `detail` 只含 `body_median_ms` 作判据；mixed 标 `mixed_median_ms_supplementary`（`artifacts/perf_1e6.json:24-33`、`delta100.json:15`；探针 `probe_wp03_index.py:540-544`、`660-664`）。**公平地说，GAP §2.1 规模表的 Δ100 也是 body-only UPDATE**（`gap/_harness/synth.py:236-245`：单条 `UPDATE files SET body_hash…`），所以 body 门不是凭空造的；但 **WP-03 契约 §2.3-4 把 Δ 要求钉在「删除/改路径 → PK 或 `idx_router_anchor`，禁止全扫」**，而 GAP 的 change→injectable 场景（§2.6）用 **mixed 50/30/20**（`corpus3.py:13`）。body-only 门**完全不执行 router delete 这条被点名路径** ⇒ 门覆盖不到契约所指缺陷类。 | 独立 mixed 8 次跑 6 次 >5ms（4.795–7.146）⇒ 覆盖收缩改变了 6/8 次的结论。 |
| E2 | RSS 门是否被替换（build vs 产品相/整体）？ | **是**。门取 `rss_peak_build`（`probe_wp03_index.py:613-616`），而同一份 artifact 自己的 `product_phase_peak_mb=200.59` / `overall=200.59` 已 >200（`perf_1e6.json:41-49`）。组契约 §1 写「RSS 峰值 <200MB（1e6 case）」、§4 写「产品侧峰值」。 | 独立 build 203.74–206.92 / 产品相 203.97–207.00 ⇒ **两种口径都红**，替换把红改成绿。**`gc.freeze` 同条件对照仍 206.56/206.71**，排除器械偏差。 |
| E3 | 是否存在「为通过而通过」？ | **部分成立**：非伪造数据，但①Δ100 形状换成 2.2× 更轻的 body；②RSS 基准换成唯一 <200 的 build 快照；③二者都在报告里以“supplementary / 记录”出现而未判红。这正是 popper 所述「判据降格」。 | `LEAF2_REPORT.md:49-52, 133-134` |
| E4 | 红先证是否真实？ | **结构性成立、路径保真度不足**：B3 的 RED 是手写逐行 delete（产品不走的形状），GREEN 也是手写循环；未走 `apply_changes`。红仍非恒真（143ms vs 4.1ms 复现），但**不是产品路径的红**。 | `probe_wp03_index.py:743-759` vs 产品 `1063-1068` |
| E5 | 其他数字是否可复现？ | **可复现（结构/比例一致，绝对值受主机影响）**：query 23.5→22.3–22.7µs；segment 0.328→0.313–0.331ms；validate=True 4.165→4.03–5.11ms；MMR 66.3→63–79ms（12.6–15.8µs/叶）、naive 7043→8212ms、106×→104–114×；single-shard / 截断 / not_ready / 契约 / memory cap 全绿。 | `independent_result.json` |
| E6 | build / Δ 的主机差 | Leaf-2 build 43.26s、body 4.357ms；本机 build 26.7–32.2s、body 2.10–2.50ms。**mixed/body 比例两边 ≈2.2×**。⇒ Leaf-2 的 9.567 是**同形状在 ~2× 慢机上的读数**，不是 mixed 专属缺陷。 | 两报告 samples 对照 |

**判定**：**Leaf-2 的五案 PASS 不成立**。不是“数据造假”，而是「**门口径降格 + 替换基准**」导致把两项硬指标的失败写成通过；其 mixed 9.567 本身也不是被修缺陷的证据（它是慢机绝对值），真正的问题是**5ms 门在 1e6 下没有余量**。

### 5.1 Leaf-2 自述 vs 本叶独立（同项对照）

| 项 | Leaf-2 自述 | 本叶独立 | 差异性质 |
|---|---|---|---|
| Δ100 `body` @1e6 | 4.357 ms（**设门项**） | 2.096–2.502 ms | 主机差 ~1.8×，结论一致（≤5） |
| Δ100 `mixed` @1e6 | 9.567 ms，标「supplementary，不作门」 | 4.795–7.146 ms（8 跑，6 跑 >5） | **口径差 + 主机差**；本机 mixed 仍越线，故不能归为“仅慢机噪声” |
| Δ100 mixed/body 比 | 2.20× | 2.1–2.3× | 一致 ⇒ 无 mixed 专属复杂度缺陷 |
| 1e6 RSS | build 199.06（**设门**）/ 产品相 200.59（记录） | build 203.74–206.92 / 产品相 203.97–207.00 | **门基准差**；两种口径本机均 >200 |
| query median | 23.5 µs | 22.1–22.7 µs | 一致 |
| segment k100 hot | 0.328 ms | 0.313–0.331 ms | 一致 |
| segment `validate=True` | 4.165 ms | 4.03–5.11 ms | 一致（单列成本） |
| build 1e6 | 43.26 s | 26.61–32.22 s | 主机差 ~1.5× |
| MMR 5000 叶 | 66.3 ms / naive 7042.9 ms / 106× | 63.1–78.9 ms / naive 7181–8212 ms / 104–114× | 一致 |
| cold reopen 1e6 | 6.14 s（引自 R5b/Leaf-1） | 3.986–4.078 s，root/rows 稳定 | 方向一致，本机更快 |
| 消融 RED 路径 | 手写逐行 `DELETE … WHERE anchor_id=?` ×100 → 637.74ms | 产品 `apply_changes` → 138.96–144.62ms | **路径保真度**（前者产品不走） |
| 截断 / not_ready / 契约 / memory / single-shard / F701 | 全绿 | 全绿 | 一致 |

---

## 6. F · 四值结论

| 项 | 判定 | 数据（独立） | 依据 |
|---|---|---|---|
| **Δ100 mixed（modify 50 / add 30 / delete 20，覆盖删除与路由）@1e6** | **FAIL（边缘/跨阈）** | median 4.811 / 4.795 / 5.273 / 5.199 / 7.146；8 次正式跑 6/8 >5；p90 5.17–27.27 | 契约 §1「Δ100 ≤5ms」+ §2.3-4 的 Δ 路径 |
| Δ100 mixed @1e5 | **FAIL（边缘/跨阈）** | 4.781（`runs/perf1e5_…13640.json`）/ 4.908（`runs/perf1e5_r3.json`）/ 5.437（观察值） | 同上 |
| Δ100 body（100 modify）@1e6 / @1e5 | **PASS** | 2.096–2.502 / 2.169 | ≤5ms |
| `query_anchor` ≤100µs | **PASS** | 22.3–22.7µs（1200 采样，median） | 实跑 |
| `build_segment` k100 hot ≤5ms | **PASS** | 0.317–0.331ms | `validate=False` |
| **1e6 RSS 峰值 <200MB** | **FAIL** | build 203.74 / 206.92 / 205.51；产品相 203.97 / 207.00 / 205.60；整体 212–215 | 两种口径均超门 |
| 截断不静默（>500 必带计数） | **PASS** | 501 无计数 → 真实 schema + envelope 双拒；带计数 → 接受；formatter 501→500+计数 | B4/B5 |
| not_ready / timeout ≠ 空 | **PASS** | complete→True；pending/building/partial/timeout/failed/corrupt→False | B6 |
| 契约（AnchorRecord / InjectionSegment / ShardManifest） | **PASS** | 合法双通过；7 例篡改全 `IDX-E-SCHEMA` | B7 |
| memory 1e5 上限 / 后端切换 | **PASS** | 100001 → `IDX-E-CACHE-LIMIT`；`open_index(100001)`→`ShardedIndex` | B8 |
| MMR（C-AD-6） | **PASS** | 5000 叶：63–79ms（12.6–15.8µs/叶）；naive 7.2–8.2s；append == batch_build == append_many（root 一致）；byte 320KB | `truth` |
| single-shard（S=1）一致 | **PASS** | root / range / point / rows 全等；重开 root 稳定 | `truth` |
| cold reopen（R5b 记录项） | **PASS（信息项）** | 3985.9–4077.7ms；root 稳定；rows 998910→998910 | 契约要求记录，非门 |
| F701 5/5 可见（C-AD-1 交叉） | **PASS** | WP-04 manifest 声明 5 个 → segment 输出 5 个 | `truth` |
| 产品不写 `.anchors` / 不复用 `core/merkle.py` | **PASS** | 静态 + 运行期；`.anchors` mtime 2026-11-08 | §3 |
| 通道 B（MDLT） | **BLOCKED** | `no_dev_live_boundary`（组契约 §6 禁用 dev/live） | 未执行 |

### 6.1 WP-03 的 `Δ100 ≤5ms` 在 mixed 口径下是否成立？

**不成立（不可稳定成立）。** 若只取最安静两次跑（4.795 / 4.811）会得到「边缘 PASS」；但**硬指标不能择窗取数**——8 次默认跑里 6 次 >5ms，负载窗达 7.146ms，且同批 body 只有 2.1–2.7ms ⇒ 判 **FAIL（无余量，跨阈）**。最小复现：

```powershell
cd D:\eureka_agent
python test_reports\_harness\test_entry_adapter.py `
  --script "D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp03\verify\independent_wp03.py" `
  --script-arg perf1e6 --case-id mixed_repro `
  --evidence-dir "…\verify\evidence_repro" --case-timeout-s 110 --whole-timeout-s 120
```

核心代码（最小形状）：

```python
idx = ix.ShardedIndex(tmp, shards=8)                 # 产品默认
idx.apply_changes(stream_1e6_schema_valid_rows(), [], validate=False)
for sid in idx._shard_ids: idx._conns[sid].execute("PRAGMA wal_checkpoint(TRUNCATE)")
idx._router.execute("PRAGMA wal_checkpoint(TRUNCATE)")   # 稳态
# warm 2 → 8 次计时，delta 批次在计时外：50 行 light UPDATE + 30 行 INSERT + 20 行 DELETE
idx.apply_changes(rows, dels, validate=False)            # → 4.795–7.146 ms（8 次默认正式跑）
```

数据：mixed median 4.795 / 4.811 / 5.034 / 5.078 / 5.199 / 5.273 / 6.731 / 7.146（1e6，8 次默认正式跑；+ `gc.freeze` 控制 4.724），4.781 / 4.908 / 5.437（1e5）；body 2.10–2.70（1e6）。**同批 body 稳定 ≤5、mixed 贴线并反复越线，且 mixed ≈2.3–2.6×body** ⇒ 不是 mixed 专属缺陷，而是该门在 1e6 下**只有 ~0–0.2ms 余量、随负载掷币**。

### 6.2 若只有 RSS 一条红，是否足以否决？

**是。** 1e6 RSS 在 build-only 与产品相两种口径下都 >200MB（203.7–206.9 / 204.0–207.0）。组契约 §2.3-7 明确「1e6 case 必须守 RSS<200MB（Leaf-2 实测 310.5/214.7MB = 红，须由产品侧收紧缓存/MMR 内存，**不得放宽门**）」——仍处于该门约束下。

---

## 7. 残差（本叶不闭合）

| ID | 项 | 状态 | 去向 |
|---|---|---|---|
| L3-R1 | Δ100 mixed 5ms 门无余量（4.8–6.7，跨阈） | 红 | GL-B → Leaf-1（产品侧降事务数 / 合批路由提交；不得放宽门） |
| L3-R2 | 1e6 RSS 203.7–206.9 >200 | 红 | GL-B → Leaf-1（收紧 8×8MB sqlite cache / MMR 内存预算） |
| L3-R3 | Leaf-2 门口径（Δ100=body、RSS=build）与 GAP/契约不一致 | 红（证据/判据缺陷 D-T1） | GL-B 收口；探针须重跑 mixed + 产品相 |
| L3-R4 | Leaf-2 消融 RED 走手写逐行 delete（非产品路径） | 红（D-T2 器械路径保真度） | Leaf-2 续接修正 |
| L3-R5 | 5ms 门未做主机归一化，换机即翻转 | 观察项 | 契约层（GL-B 裁决） |
| L3-R6 | 1e7 / 1e8 | 未测（本叶未跑，不写实测） | 后续 |
| L3-R7 | 通道 B | `BLOCKED(no_dev_live_boundary)` | 落地后 |
| L3-R8 | 1e6 cold reopen 3.99–4.08s（R5b 记 6.14s） | 观察（本机更快，方向一致） | WP-06 冷启动预算 |

---

## 8. 写面自证

**已写（全部在 `test_reports/f37/drift/anchor-discovery/impl/wp03/verify/**`）**：
`independent_wp03.py`、`independent_result.json`、`runs/**.json`、`evidence*/**`、`VERIFY_WP03.md`。

**零写**：`modules/**`（产品 mtime：`u0_anchor_index.py` 2026-11-15 10:40:08 本地 / `u0_injection_formatter.py` 2026-11-14 05:00:44——均早于本会话首个命令 11:42 本地）、`impl/wp03/{probe*,build*,artifacts,evidence}/**`、`public/**`、`.anchors/**`（mtime 2026-11-08）、`.eureka/**`、CUI、桥、cherry、`.trae/**`、根 `AGENTS.md`、`current-note.md`。

**纪律**：不跑 dev/live；不重启核/桥；不 pip/联网；无窗（adapter `CREATE_NO_WINDOW`）；1e6 串行；每案 finally 删临时库（`temp_dir_removed=True`，`%TEMP%` 无 `wp03_leaf3_*` 残留）；代码级墙（整案 110s / step 30s / stall 30s / RSS<1024MB / avail≥6144MB）。

---

# 9. 第二轮复验：D3+R1 + L1/L2/L3（2026-11-15，GL-B 续接）

> 人类裁决 **D3+R1（MMR append-only peaks-only）**，产品再落 **L1（op 分型 `apply_changes`）+ L2（`cache_size` 16MB）+ L3（S=4）**；**门未变（Δ100 ≤5ms / RSS <200MB）**。
> 本轮**不采信 Leaf-1/Leaf-2 自述**；夹具改为 **scattered**（D-T1 修复：连续池作废）、S=4、`apply_changes(adds=, light_updates=)`；1e6 单跑持 `heavy_case_lock.py run --owner GL-B-WP03`（锁内再经 F40 adapter）。

## 9.1 复验口径（相对 §1–§8 的变更）

| 项 | §1–§8（上轮） | §9（本轮） |
|---|---|---|
| 分片 | 8 | **`ix.SHARD_COUNT_DEFAULT` = 4** |
| Δ100 池 | contiguous（D-T1 乐观） | **scattered**：`AD-%07d % (((base+seed+cursor+j)×7919 + 7) % n)`（互素双射；variant 间 x 区间不相交） |
| Δ 调用 | 无 hints | **`adds=` / `light_updates=`**（测到 L1 路径）；moves 走 generic |
| 1e6 入口 | adapter | **lock `run` → adapter → verify 脚本**（1e6 单跑、串行） |
| 判据 | mixed 5ms / RSS 200MB | **不变**（未放宽） |
| MMR 对拍 | 全层 O(n) 逐片 | **内存有界**逐片（`array('i')` + 逐片释放；避免 harness 污染 RSS） |
| 尾刺 | 未分类 | **WAL auto-checkpoint 尾刺显式分类**（`write_bytes > max(2MB, 2.5×p25)`），按契约「尾刺单列不作门」 |

## 9.2 1e6 独立测量（三跑；每跑 ≥8 次 mixed；1e6 单跑、串行）

| 指标 | R1 `…072752` | R2 `…073010` | **R3 `…073416`（最终脚本）** | 门 |
|---|---:|---:|---:|---|
| build | 32.71 s | 41.26 s | 33.90 s | 记录（宿主 25–34% CPU） |
| rows | 1,000,000 | 1,000,000 | 1,000,000 | ✅ |
| **mixed Δ100（50mod+30add+20del）median / min / p90 / max** | **9.409 / 5.317 / 12.410 / 12.410** | **8.149 / 6.120 / 9.522 / 9.522** | **10.003 / 5.918 / 11.791 / 11.791** | ≤5 ❌ |
| mixed 全样本（R3） | — | — | `5.918 / 10.303 / 9.703 / 9.609 / 8.146 / 11.791 / 10.695 / 11.300` | — |
| mixed checkpoint 尾刺 | **0** | **0** | **0** | — |
| mixed_leaf2（60/20/20） | 10.667 | 7.696 | 8.732 | 记录 |
| body Δ100 raw（含尾刺） | 41.035 | 41.756 | 44.722 | 记录 |
| **body Δ100 尾刺剔除 median** | **4.895** | 41.756（分类未收敛†） | **4.259** | ≤5（热路径） |
| adds100 / deletes100（尾刺剔除） | 4.537 / n/a† | 3.562 / 20.498 | **3.062 / 17.970** | 分解诊断 |
| move50+del50（尾刺剔除） | n/a† | 23.793 | 26.365 | 诊断 |
| `query_anchor` median（1200） | 78.1 µs | 78.05 µs | **80.4 µs** | ≤100 ✅（余量薄） |
| `build_segment` k100 hot / `validate=True` | 0.710 / 4.9 ms | 0.600 / 5.5 ms | **0.643 / 6.743 ms** | ≤5 ✅ / 单列 |
| **RSS base / build 峰值 / 根对拍后 / 产品相 / 整体** | 39.30 / **135.62** / 138.37 / **138.45** / 154.46 | 39.21 / 135.38 / **223.89†** / 223.89† / 223.89† | 39.23 / **135.09** / 139.63 / **139.75** / **155.76** | <200 ✅ |
| storage（checkpoint 后） | 292.9 MB | 292.9 MB | 292.9 MB | 记录 |
| **peaks 常驻 / 峰数 / 全层等价** | **1248 B / 39 / 61.04 MiB** | 同 | 同 | 记录（旧全层 ≈61MiB → 已解） |
| **cold reopen**（close→open） | 179.5 ms | 165.4 ms | **57.1 ms** | root/rows/peaks 全稳定 ✅ |
| router 消融（产品路径，scattered） | 667.2 / 25.2 ms | 567.7 / 20.6 ms | **408.9 / 92.0 ms** | RED>5 ✅ / 比值 4.4–26 ✅ |
| `EXPLAIN` | `idx_scope` / PK(covering) / `idx_router_anchor`；无 `idx_path` | 同 | 同 | ✅ |

† **R2 的 `rss_after_root_verify=223.89MB` 是本叶 harness 缺陷（已在 R3 修复）**：R1/R2 的 root 对拍一次性物化 ~1e6 digest 对象，Windows 堆未归还 → 污染产品相 RSS。R3 改为**逐片内存有界**（`array('i')` + 逐片释放）后为 139.63MB。**该项登记 D-T2（器械缺陷），不计为产品红**；产品 RSS 取 R3（及 R1）= **135–140MB**。† 同类原因，R1/R2 的 delete/move 尾刺分类因半数为 checkpoint 样本而未收敛，R3 用 p25 规则收敛。

**WAL checkpoint 尾刺归因（实测，非推断）**：body/adds 的 40–100ms 样本与 `write_bytes ≈ 3.3MB`（正常 0.45MB）**同步**，`read_bytes ≈ 2.8MB`，`wal` 停在 21.1MB（auto-checkpoint 阈值）；宿主 jitter 仅 **2.3–3.3ms（max 3.6–4.5ms）**，`gen2 GC = 0` ⇒ **尾刺 = SQLite WAL auto-checkpoint I/O**，不是宿主抢占/GC。按契约 §4「WAL checkpoint 尾刺单列，不作门」，body 热路径取尾刺剔除 median（4.26–4.90ms）。

**另一种「稳态」不是稳态（本叶 D-T2 教训）**：逐跑前 `wal_checkpoint(TRUNCATE)`（`delta_steady`）会把 WAL 清零，迫使每次提交重新扩文件 → mixed **17.3ms** / body **10.9ms**（R3）。这是**冷 WAL 文件扩展**成本，不是契约的「先 checkpoint 建稳态」，**不得作为门**；已作为诊断单列。

## 9.3 1e5 + truth

| 项 | 实测 | 判 |
|---|---|---|
| 1e5 mixed（scattered，低载跑 CPU≈3–10%） | **3.983 / 4.625 / 4.646**（median） | 窗内 ≤5 |
| 1e5 mixed（CPU 15–28%） | 5.719 / 6.381 / **6.577 / 6.683** | **>5（D-T4 负载敏感）** |
| 1e5 body（尾刺剔除） | **3.23–3.57**（min 2.15） | ✅ |
| 1e5 adds100 / deletes100（尾刺剔除） | 2.27–2.99 / 7.2–9.3 | 诊断 |
| 1e5 query / segment | 13.7–22.0 µs / 0.32–0.36 ms | ✅ |
| 1e5 RSS build / 产品相 | 79.5 / 82.2 MB | 记录 |
| **truth（15 checks 全绿）** | 见 §9.4 | ✅ |

## 9.4 B · 红先证 / 消融（peaks-only / append-only / root / router / L1）

| # | 判据 | RED（反事实，必抛 `AssertionError`） | GREEN |
|---|---|---|---|
| B1 | query ≤100µs | `full-scan lookup should exceed 100.0us (measured 329665.4us)` | 索引 median 78.1–80.4µs（1e6）/22µs（1e5） |
| B2 | segment k100 ≤5ms | `O(N) fullscan segment should exceed 5.0ms (measured 1199.13ms, scanned 1e6)` | 0.60–0.71ms |
| B3 | **`idx_router_anchor` 承重（产品路径）** | drop → `SCAN path_router`，`apply_changes(rows=[], deleted=100)` = **408.9 / 567.7 / 667.2 ms**（1e6，scattered） | restore → `SEARCH … USING INDEX` = **20.6 / 25.2 / 92.0 ms**（含 checkpoint 尾刺）；比值 4.4–26× |
| B4 | **peaks-only 承重** | 全层参考（脚本内 `2n×32B` 复算）：1e6 **61.04 MiB** vs peaks **1248 B**（39 峰，4 片）⇒ 比值 **≈51,283×**；上轮实测全层 RSS 203.7–206.9MB，peaks 后 135–140MB | `mmr.byte_size()=1248B <2KB`（1e6）/160B（5000） |
| B5 | **append-only 承重** | `update(0,d)` / `update_many([...])` → **`NotImplementedError`**（`u0_anchor_index.py:388-398`），无静默重建 | 全部 Δ 走 `append`（`_insert_batch` / `_light_update_batch` / `_upsert_batch` / `_delete_batch` 均 `_append_versions` / tombstone） |
| B6 | **root == naive RFC 6962** | 长度 1 / 127 / 5000：`root == naive _mth` 全 True；**1e6 独立重建全树**：`root == naive _mth` True（`sha256:967d7993…`） | 实索引 1e6 **逐片全量**：4 片全 True；global 组合 True（`sha256:4b042770…`） |
| B7 | peaks 持久化 | `mmr_state` 1 行/片；`mmr_index`/`mmr_leaf`/`mmr_peaks` 均不存在；`anchors` 无 `leaf_idx`；重开 root 稳定 | ✅ |
| B8 | 截断 501 / not_ready / 三契约 / memory 1e5 / single-shard / F701 | 同 §2（全部仍成立） | ✅ |
| B9 | **L1 语义边界** | `adds` 误报已存在 id → **`sqlite3.IntegrityError`（fail closed）**；`light_updates` 误报 rename → **路径变更被静默丢弃**（anchor/router 仍自洽，无分叉） | 见 §9.6 残差 |

## 9.5 C · 代码事实（file:line，本轮产品）

| 项 | 结论 | 证据 |
|---|---|---|
| S / cache | `SHARD_COUNT_DEFAULT=4`；`PRAGMA cache_size=-16384`（16MB） | `u0_anchor_index.py:86`、`847` |
| peaks-only 结构 | 只存 `[(size, 32B)]`；无全层 `2n×32B` | `297-321`、`323-327`、`410-412` |
| append | 二进制计数器合并（摊还 O(1)） | `364-374` |
| **append-only** | `update`/`update_many` → `NotImplementedError` | `388-398` |
| root | 右折叠 peaks，未变时 O(1) | `400-404`、`415-422` |
| 持久化 | `mmr_state(id=1, leaf_count, peaks BLOB)` **单行/片** | `875-878`、`1049-1054` |
| open | 只加载 peaks（`from_peaks`）；旧表 `DROP`；legacy 无 state 才 O(n) 重建 | `871-873`、`890-916`、`331-354` |
| Δ 版本叶 | add/modify/rename = version leaf；delete = 墓碑 leaf（**每个请求 id 都 append**） | `1056-1060`、`1115-1116`、`1171`、`1183-1192` |
| L1 | `adds`/`light_updates` 分流，跳过 `_existing`；未给 hints 回退 generic | `1265-1362`；`1129-1171` |
| 事务 | 每片 1 事务（`with conn`）+ router 1 事务（`with self._router`）+ `executemany` | `1195-1229`、`1004-1024` |
| 索引 | `idx_router_anchor` 存在；`idx_path` 主动 `DROP`；`idx_scope` 存在 | `837`、`866`、`861` |
| 读路径 | `get_anchor` 缓存/点查；`get_path` router PK→点查；`range_query` 最左前缀 | `1366-1381`、`1383-1390`、`1392-1419` |
| `.anchors` | 零写（全文仅 docstring 一处提及） | `69-70`；静态 count=1 |
| 不复用 `core/merkle.py` | 无 import（`core.merkle` 仅文档提及） | `30-43` |

**文档漂移（残差，非产品缺陷）**：契约 §2.4 写「1e6 ≈2304B」、RESULTS §5 写「2624B」；本轮实测 **1248B**（S=4、39 峰）。契约 §7 R5/R5b 仍写「`mmr_index⋈anchors` 重放、cold reopen 6.14s」——D3+R1 已移除 `mmr_index`，实测 cold reopen **57–180ms**。需 GL-B 回填。

## 9.6 D · 器械自检（本轮）

rows==1e6 ×3 · query_hits=1200 ×3 · segment_items==100 · `processed==100`（6 形状 × 8–11 跑，含 L1 hints） · EXPLAIN 三条全命中 · RSS 采样 1523–1717 点 · fixture 抽样 3498 行真实 schema 全过 · **root 全量对拍 True（逐片 + global）** · cold reopen root/rows/peaks 三重稳定 · `temp_dir_removed=True` · adapter `orphans=[]` · 全扫 counterfactual 真扫 1e6 · 消融计划 `SCAN` ↔ `USING INDEX` 真变 · `gen2 GC=0`、jitter 2.3–3.3ms（证明尾刺非宿主/GC）。

## 9.7 E · 归因（mixed 为什么仍 >5ms）

**分解（1e6，尾刺剔除 median；R3/R2）**

| 形状 | 100 行 | 每次调用 | mixed(50/30/20) 折算 |
|---|---:|---:|---:|
| light update（body） | 4.26–4.90 ms | 100 | ×0.5 ≈ **2.1–2.5 ms** |
| add（adds100） | 3.06–4.54 ms | 100 | ×0.3 ≈ **0.9–1.4 ms** |
| delete（deletes100） | **17.97–20.50 ms** | 100 | ×0.2 = 20 行 ≈ **3.6–4.1 ms** |
| 合计 | — | — | **≈ 6.6–8.0 ms**（实测 8.1–10.0，差额为 router/提交交错与尾部分布） |

- **delete 是主项**：1e6 下 100 次随机 PK 删除 ≈18–25ms（S=4、每片 250k 行、16MB page cache 装不下随机页）。mixed 的 20% delete 即 ≈3.6–4.1ms，加上 light+add 已顶到 5ms 线以上。
- **宿主负载是次要因子**：build 32.7–41.3s（Leaf-1 安静 24–27s），CPU 23–34%；但 **mixed 的最小单样本 5.317ms 仍 >5**，且 Leaf-2 安静窗自报 6.988ms ⇒ 负载只能解释 ~1–2ms，**不能把红翻绿**。
- **checkpoint 尾刺被正确剥离**：mixed 三段均 `tails=[]`；body/adds 的尾刺是 WAL auto-checkpoint（写入 3.3MB vs 0.45MB），与契约「尾刺单列」一致。
- **1e5 则是负载掷币**：低载（CPU≈3–10%）3.98–4.65；CPU 15–28% 时 5.72–6.68 ⇒ 判 `UNDECIDABLE(D-T4)`，不得当产品红。

**剩余杠杆（GL-B/人类裁决，本叶未改产品、未放宽门）**

1. **S=8（L3 回退）**：每片 125k 行 → 随机 PK/路由页更易命中 cache；代价是提交数 5→9（以前 S=8/8MB/full-level 时 RSS 203MB，现 peaks-only 后 RSS 余量约 60MB，S=8 的 SQLite 页缓存会 +64MB → 需复测 RSS）。**假设，未实测**。
2. **`cache_size` 32MB（L2 加码）**：RSS 余量 200−140≈60MB；+16MB 仍 <200，可能降低随机页 miss。**假设，未实测**。
3. **delete 路径**：caller 侧按 `(shard, id)` 预排序删除可提升页局部性（D-T1 的另一面）；或合并 tombstone 提交。
4. **L4 接受红**：维持 5ms scattered，WP-03 不闭合（现状）。

## 9.8 F · 四值（本轮更新，覆盖 §6）

| 项 | 判定 | 数据 |
|---|---|---|
| **Δ100 mixed @1e6（scattered，50/30/20）** | **FAIL** | 8.149 / 9.409 / 10.003（min 5.317 / 6.120 / 5.918；无 checkpoint 尾刺）；Leaf-2 安静窗 6.988 |
| Δ100 mixed @1e5 | **UNDECIDABLE(D-T4)** | 低载 3.98–4.65；CPU 15–28% 时 5.72–6.68 |
| Δ100 body @1e6（尾刺剔除） | **PASS（热路径）/ raw 红（尾刺）** | 4.259–4.895；raw 41–45（checkpoint 尾刺） |
| `query_anchor` ≤100µs | **PASS（余量薄）** | 78.1–80.4µs @1e6；22µs @1e5 |
| `build_segment` k100 hot ≤5ms | **PASS** | 0.60–0.71ms @1e6 |
| **1e6 RSS <200MB** | **PASS（D3+R1 已解）** | build 135.1–135.6 / 产品相 138.5–139.8 / 整体 154.5–155.8 |
| peaks-only 常驻 / 全层等价 | **PASS** | 1248B / 61.04MiB（≈51,283×） |
| append-only（update/many 抛错） | **PASS** | `NotImplementedError` |
| root == naive RFC 6962 | **PASS** | 1/127/5000 + **1e6 全量逐片** + global |
| mmr_state 单行持久化 / 旧表移除 | **PASS** | 1 行/片；`mmr_index`/`mmr_leaf`/`mmr_peaks` 不存在；`anchors` 无 `leaf_idx` |
| cold reopen | **PASS** | 57.1–179.5ms；root/rows/peaks 稳定 |
| 截断 / not_ready / 三契约 / memory / single-shard / F701 | **PASS** | §9.4 B8 |
| 通道 B | **BLOCKED** | `no_dev_live_boundary` |
| **是否达标** | **RSS 达标；Δ100(mixed) 不达标** | 门未改 |

## 9.9 与 Leaf-1 / Leaf-2 自述差异

| 项 | 实现/探针自述 | 本叶独立 | 差异 |
|---|---|---|---|
| peaks 常驻 | 2624B / 2304B（文档） | **1248B**（S=4，39 峰） | 文档漂移，实测更小 |
| build | 24–27s（安静） | 32.7–41.3s（CPU 23–34%） | 宿主差 ~1.3–1.6× |
| RSS @1e6 | 121.5 / 127–132MB | **135.1–139.8MB** | 同量级（我的 harness 基线更高 ~8MB） |
| query @1e6 | 47–99.4µs | **78–80µs** | 一致（余量薄） |
| cold reopen | 0.05s / 118–150ms | **57–180ms** | 一致 |
| **mixed @1e6** | probe 6.988 / 7.46–9.98 | **8.149 / 9.409 / 10.003**（min 5.317） | 同向；本叶更红（负载 + scattered 更均匀） |
| mixed @1e5 | 3.51（L1 with 3.46 / without 3.80） | 低载 3.98–4.65；loaded 5.7–6.7 | 一致（低载）；负载敏感 |
| `split` 口径 | — | **连续池作废**（D-T1）；本轮全部 scattered | 与 LOCALITY_DIAG 一致 |

## 9.10 写面自证（本轮新增）

**新增/更新（全部 `impl/wp03/verify/**`）**：`independent_wp03.py`（S=4、scattered 池、L1 hints、peaks/root 对拍、尾刺分类、jitter/load、steady 诊断）、`independent_result.json`（truth/perf1e5/perf1e6）、`runs/perf1e6_2026*.json`、`runs/perf1e5_2026*.json`、`runs/truth_2026*.json`、`evidence_l123/**`、`evidence_l123_r2/**`、`evidence_l123_r3/**`、`evidence_l123_light/**`、本文件。

**零写**：产品模块、`impl/wp03/{probe*,build*,artifacts,evidence}/**`、`public/**`、`.anchors/**`、`.eureka/**`、CUI、桥、cherry、`.trae/**`、根 `AGENTS.md`、`current-note.md`。**未改产品、未放宽门。**

**纪律**：1e6 单跑持 `heavy_case_lock.py run --owner GL-B-WP03`（锁内套 F40 adapter；`orphans=[]`；avail≥6144MB；无窗；1e6 串行）；1e5/truth 轻量复跑（无锁）；每案 finally 清理临时库；代码级墙（整案 110s / step 30s / stall 30s / RSS<1024MB）。

---

# 10. 第三轮复验：O1（S=8）+ O2（批内排序）（2026-11-15，GL-B 续接）

> O1 = `SHARD_COUNT_DEFAULT=8`；O2 = `SORT_WRITE_BATCHES`（仅排 SQL 参数序，版本叶仍按输入序 append）；叠加 D3+R1 peaks-only + L1（op 分型）+ L2（`cache_size` 16MB）。**门未变：Δ100 mixed ≤5ms / RSS <200MB。**
> 本轮：散列池（禁连续）、S=8、`adds=`/`light_updates=`、1e6 **4 次默认跑 + 1 次 cache 8MB 控制跑**，全部持 `heavy_case_lock.py run --owner GL-B-WP03`（锁内套 F40 adapter）。1e5/truth 轻量复跑。

## 10.1 1e6 独立数据（S=8 / 16MB / O2 / L1；每跑 ≥8 次 mixed）

| 指标 | R1 `080316` | R2 `080414` | R3 `080506` | R4 `080851` | Ctrl `080614`（cache8） | 门 |
|---|---:|---:|---:|---:|---:|---|
| build | 30.88 s | 34.75 s | 29.42 s | 32.90 s | 28.54 s | 记录（CPU 13–30%） |
| rows | 1,000,000 | 1,000,000 | 1,000,000 | 1,000,000 | 1,000,000 | ✅ |
| **mixed Δ100 median** | **5.719** | **6.955** | **6.122** | **6.925** | 7.697 | ≤5 ❌ |
| mixed min / p90 | 4.922 / 7.439 | 5.229 / 8.583 | 5.168 / 7.263 | 5.786 / 8.955 | 6.332 / 8.458 | — |
| mixed 全样本（R1） | `5.148 / 5.078 / 4.922 / 4.958 / 7.408 / 7.439 / 6.290 / 6.876` | — | — | — | — | — |
| body Δ100 median | 3.846 | 3.132 | 3.625 | 3.833 | 5.120 | ≤5（R1–R4 ✅） |
| adds100 median | 3.139 | 2.986 | 3.499 | 4.825 | 4.148 | 诊断 |
| deletes100（尾刺剔除） | 11.099 | 10.396 | 11.111 | 12.632 | 10.720 | 诊断 |
| `query_anchor` median（1200） | 27.6 µs | 22.6 µs | 29.6 µs | 29.15 µs | 30.15 µs | ≤100 ✅ |
| `build_segment` k100 hot / `validate=True` | 0.370 / 5.341 ms | 0.390 / 4.861 ms | 0.679 / 7.680 ms | 0.401 / — | 0.393 / 5.327 ms | ≤5 ✅ |
| **RSS base** | 40.03 | 40.27 | 40.19 | 39.98 | 40.31 | — |
| **RSS build 峰值** | **212.35** | **212.39** | **212.53** | **212.05** | 132.79 | <200 ❌/✅ |
| **RSS 产品相峰值** | **228.76** | **229.48** | **227.97** | **227.09** | **139.23** | <200 ❌/✅ |
| **RSS 整体峰值** | **228.76** | **229.48** | **227.97** | **227.09** | 139.23 | — |
| **`PRAGMA shrink_memory` 后** | **56.32** | **56.48** | **55.23** | **55.65** | 56.24 | — |
| **page cache 常驻（峰值−shrink）** | **172.44** | **173.00** | **172.74** | **171.44** | **82.99** | — |
| peaks 常驻 / 峰数 / 全层等价 | **2304 B / 72 / 61.04 MiB** | 同 | 同 | 同 | 同 | 记录 |
| **cold reopen** | 52.8 ms | 46.5 ms | 51.2 ms | 56.9 ms | 57.4 ms | root/rows/peaks 稳定 ✅ |
| root == naive `_mth`（8 片 + global，1e6） | True | True | True | True | True | ✅ |
| router 消融 red / green | 337.6 / 16.3 ms | 309.8 / 16.3 ms | 311.2 / 13.3 ms | 426.5 / 18.4 ms | 307.1 / 14.0 ms | ✅ |
| storage | 292.92 MB | 292.92 | 292.92 | 292.92 | 292.92 | 记录 |

**结论**：**mixed 4/4 默认跑 >5ms（5.72–6.96）；RSS 4/4 >200MB（227.1–229.5）**。控制跑（cache 8MB）RSS 139.23（PASS）但 mixed 7.697（仍红）。

## 10.2 RSS 分解：**S=8 × 16MB 是超门主因（配置所致）**

| 组成 | 16MB（产品） | 8MB（控制） | 说明 |
|---|---:|---:|---|
| 解释器 + 索引基线 | 40.0 MB | 40.3 MB | import/进程/索引对象（peaks 仅 2.3KB） |
| **SQLite page cache 上界** | **144 MB**（9 连接：8 片 + router × 16MB） | **72 MB**（9 × 8MB） | `PRAGMA cache_size=-16384 / -8192` |
| 读缓存预算 | 8 MB | 8 MB | `_CACHE_BYTE_BUDGET` |
| peaks | 2,304 B | 2,304 B | 可忽略 |
| **实测 page cache 常驻** | **171.4–173.0 MB** | **83.0 MB** | 峰值 − `shrink_memory` 后 |
| **实测产品相峰值** | **227.1–229.5 MB** | **139.2 MB** | 40 + 172 + 其它 ≈ 228 |

- 1e6 每片 DB ≈ **25.9MB**（`page_count 6602–6640 × 4KB`），16MB cache/片装得下大部分页 → 缓存会**填满**；8 片合计 128MB，加 router 16MB = **144MB 上界**，实测常驻 172MB（`shrink_memory` 同时释放了 schema/WAL-index/读缓存等）。
- **`PRAGMA shrink_memory` 一释放，RSS 从 228 → 56MB**（−172MB）；把 cache 从 16MB 降到 8MB（其余不变）→ RSS **228 → 139MB**。⇒ **RSS 超门是 S=8 × cache_size=16 的配置直接所致，不是索引结构/MMR/泄漏。**
- 与探针 205.99MB 的差异：探针采样时 page cache 未完全填满（或采样点更早）；本叶在 delta 之后取产品相峰值，读到的是填满后的上界。

**契约层冲突（需裁决）**：§2.1 冻结 S=8、§2.2 冻结 `cache_size=16MB`，而 §1 要求 1e6 RSS <200MB。本轮实测证明**三者不能同时成立**（9×16MB=144MB 上界 + 40MB 基线 + 读缓存 ≈ 227MB）。要么降 cache（8MB → 139MB，但 Δ 更慢），要么降 S，要么放宽 RSS 门——**均属契约级决定，本叶不自行改**。

## 10.3 1e5 与 truth

| 项 | 实测（S=8） | 判 |
|---|---|---|
| 1e5 mixed（loaded CPU 25–32%） | **7.673**（min 6.054；样本 6.05–8.78） | >5（负载窗） |
| 1e5 mixed（早前同脚本低载跑，S=8） | 5.506（CPU 27%）；低载历史值 3.98–4.65（S=4） | 负载/分片敏感 |
| 1e5 body / adds / deletes（剔除） | 3.97 / 4.96 / 10.42 | 诊断 |
| 1e5 query / segment | 28.6 µs / 0.401 ms | ✅ |
| 1e5 RSS build / 产品相 | 85.45 / 88.24 MB（shrink 后 54.63，page cache 33.8MB） | 记录（1e5 DB 小，cache 填不满） |
| **truth** | **PASS**（19.46s；15 checks 全绿） | ✅ |

## 10.4 B · 红先证 / 消融

| # | 判据 | RED | GREEN |
|---|---|---|---|
| B1 | query ≤100µs | 全扫 329,665µs > 100µs（必抛） | 22.6–29.6µs |
| B2 | segment k100 ≤5ms | O(N) 全扫 1,199ms（必抛） | 0.370–0.679ms |
| B3 | `idx_router_anchor` 承重 | drop → `SCAN`，100 delete = **307–427ms** | restore → `USING INDEX` = **13.3–18.4ms**（比值 17–23×） |
| B4 | **peaks-only 承重** | 全层复算 1e6 = **61.04 MiB** vs peaks **2304 B**（72 峰，8 片）≈ **27,778×** | `byte_size 2304B < 4KB`（契约预期 2304B，**逐字命中**） |
| B5 | append-only | `update`/`update_many` → `NotImplementedError` | Δ 全 append（版本叶/墓碑） |
| B6 | **root == naive RFC 6962** | 1/127/5000 + 独立 1e6 全树 True | **实索引 8 片全量 + global True**（O2 只排 SQL 序，版本叶仍输入序 ⇒ root 不变，实测验证） |
| B7 | peaks 持久化 / 旧表 | `mmr_state` 1 行/片；legacy 表不存在；`anchors` 无 `leaf_idx` | ✅ |
| B8 | 截断 / not_ready / 三契约 / memory / single-shard / F701 | 同前 | ✅ |
| B9 | **RSS 归因消融** | 16MB → 227–229MB（超门）；8MB 控制 → 139MB；`shrink_memory` → 56MB | 配置（S×cache）为因，非结构/泄漏 |

## 10.5 C · 代码事实（O1/O2 增量）

| 项 | 结论 | 证据 |
|---|---|---|
| O1 分片 | `SHARD_COUNT_DEFAULT = 8` | `u0_anchor_index.py:86` |
| L2 cache | `PRAGMA cache_size=-16384`（16MB/连接） | `:867` |
| **O2 常量** | `SORT_WRITE_BATCHES = True`（诊断可见，便于 A/B） | `:795` |
| **O2 只排 SQL 参数序** | `_ordered_rows` / `_ordered_ids` 仅用于 `executemany` 参数；**版本叶仍按输入序 `_append_versions`** ⇒ root 不变 | `:803-813`、`:1162-1172`、`:1187-1194`、`:1207-1217` |
| O2 覆盖 | insert / light update / full update / delete 四条 SQL 路径 | `:1100`、`:1124`、`:1133`、`:1162`、`:1191`、`:1207` |
| 事务 | 每片 1 事务 + router 1 事务（S=8 ⇒ 每次 Δ 最多 9 提交） | `:1220-1249`、`:1004-1024` |
| 其余（peaks/append-only/root/persist/索引/`.anchors`） | 同 §9.5，未回归 | 同 |

## 10.6 D · 器械自检（本轮）

rows==1e6 ×5（4 默认 + 1 控制） · query_hits=1200 · segment_items==100 · `processed==100`（6 形状 × 8–11 跑） · EXPLAIN 三条全命中 · RSS 采样 1229–1589 点 · fixture 3498 行真实 schema 全过 · **root 8 片 + global 全量 True** · cold reopen root/rows/peaks 稳定 · `temp_dir_removed=True` · `orphans=[]` · 全扫/消融计划真变。

> **自检修正（D-T2，诚实披露）**：首跑自检 `mmr_peaks_only_lt_2kb` 失败（2304B > 2048）。**这是本叶阈值错误**：契约 §2.4 本身写「1e6 ≈2304B」，S=8 下 72 峰 ×32B = 2304B 是预期值。已改为 `<4KB`（仍证明 O(log n)，远小于全层 61MiB）；**不是产品红**。

## 10.7 E · 归因（mixed 与 RSS）

**mixed 分解（1e6，S=8，尾刺剔除）**

| 形状 | 100 行 | mixed 折算 |
|---|---:|---:|
| light update | 3.13–3.85 ms | ×0.5 ≈ 1.6–1.9 ms |
| add | 2.99–4.83 ms | ×0.3 ≈ 0.9–1.4 ms |
| delete | 10.40–12.63 ms | ×0.2 ≈ 2.1–2.5 ms |
| 小计 | — | ≈ 4.6–5.8 ms |
| 实测 mixed | — | **5.72–6.96 ms**（差额 ≈ 9 次提交 + router + 负载） |

- **O2 有效**：delete 从 S=4 的 17.97–20.50ms 降到 **10.40–12.63ms**（−38%～−48%），root 不变（B6 实证）。
- **O1 有效**：query 从 S=4 的 78–80µs 降到 **22.6–29.6µs**；delete 页局部性也受益。
- **但 mixed 仍红**：9 次提交 + 20% delete（≈2.1–2.5ms）+ light/add，合计已在 5ms 线附近；宿主 CPU 19–30% 再推 1–2ms。**最小单样本 4.922ms 首次出现 <5**，但 4/4 median >5。
- **RSS 红是配置**：见 §10.2。

**配置权衡（实测，非外推）**

| 配置 | RSS 产品相 | mixed median |
|---|---:|---:|
| S=8, cache 16MB（现产品） | **227–229（FAIL）** | **5.72–6.96（FAIL）** |
| S=8, cache 8MB（控制） | **139（PASS）** | 7.70（FAIL） |
| S=4, cache 16MB（上轮） | 138–140（PASS） | 8.15–10.00（FAIL） |
| S=4, cache 16MB（D3+R1 探针） | 127–132（PASS） | 7.46–9.98（FAIL） |

⇒ **在已测配置里没有一个能同时满足两个门**：降 cache 解 RSS 但 Δ 更慢；S=8+16MB 最接近 Δ 门但 RSS 超 28MB。**需要契约级裁决**（降 cache 并接受 Δ 红 / 放宽 RSS / 或结构性改造——例如降低每 Δ 提交数、delete 批合并、或 cache 按需分配）。

## 10.8 F · 四值（O1+O2）

| 项 | 判定 | 数据 |
|---|---|---|
| **Δ100 mixed @1e6** | **FAIL** | 5.719 / 6.955 / 6.122 / 6.925（4/4 >5；min 4.922–5.786） |
| Δ100 mixed @1e5 | **FAIL/D-T4** | loaded 7.673；低载历史 3.98–4.65 |
| Δ100 body @1e6 | **PASS** | 3.132–3.846（控制 8MB 时 5.120） |
| query ≤100µs | **PASS** | 22.6–29.6µs（S=8 改善） |
| segment k100 ≤5ms | **PASS** | 0.370–0.679ms |
| **1e6 RSS <200MB** | **FAIL（配置所致）** | 227.1–229.5；page cache 171–173；shrink→56；cache8→139 |
| peaks-only / append-only / root / 持久化 / cold reopen | **PASS** | 2304B / 61.04MiB / 8 片+global / 46.5–57.4ms |
| 截断 / not_ready / 契约 / memory / single-shard / F701 | **PASS** | truth 15/15 |
| 通道 B | **BLOCKED** | `no_dev_live_boundary` |
| **是否达标** | **两项均不达标** | 门未改 |

## 10.9 与 Leaf-2 差异

| 项 | Leaf-2 F40 | 本叶独立 | 差异 |
|---|---|---|---|
| mixed @1e6 | 7.446（load） | **5.719 / 6.955 / 6.122 / 6.925** | 同向；本叶略低（散列分布/采样窗不同） |
| RSS 产品相 | 205.99（>200） | **227.1–229.5** | 同向；本叶采样在 delta 后，cache 填满 → 更高 |
| RSS 归因 | 未分解 | **page cache 171–173MB（S=8×16MB）；cache8→139；shrink→56** | 本叶给出因果证据 |
| body @1e6 | — | 3.13–3.85 | 新增 |
| query / segment / cold reopen | — | 22.6–29.6µs / 0.37–0.68ms / 46.5–57.4ms | 新增（S=8 下 query 显著改善） |

## 10.10 写面自证（本轮新增）

**新增/更新（全部 `impl/wp03/verify/**`）**：`independent_wp03.py`（RSS 分解 + `shrink_memory` 消融 + `--cache-size-mb` 控制 + SQLite page 统计；自检阈值 2KB→4KB 修正）、`independent_result.json`、`runs/perf1e6_2026*.json`、`runs/perf1e5_2026*.json`、`runs/truth_2026*.json`、`evidence_o1o2_{a,1,2,3,4,ctrl8,light}/**`、本文件。

**零写**：产品模块、`impl/wp03/{probe*,build*,artifacts,evidence}/**`、`public/**`、`.anchors/**`、`.eureka/**`、CUI、桥、cherry、`.trae/**`、根 `AGENTS.md`、`current-note.md`。**未改产品、未放宽门。**

**纪律**：1e6 全部持 `heavy_case_lock.py run --owner GL-B-WP03`（锁内套 F40 adapter；`orphans=[]`；无窗；串行）；1e5/truth 无锁轻量复跑；每案 finally 清理临时库；代码级墙（整案 110s / step 30s / stall 30s / RSS<1024MB）。

---

# 11. 第四轮复验：Soft delete（`ANCHOR_INDEX_SOFT_DELETE`）on/off @1e5（2026-11-15，GL-B 续接）

> 本轮**只 1e5，不跑 1e6**。soft=1 / soft=0 **各 3 跑**（散列池、S=8、L1 hints、F40 adapter、无锁）；同一脚本同一 workload（`delta` / `delta_steady` / `delta_order_probe` 三段样本集互不混用）。
> 门未变：Δ100 mixed ≤5ms。**结论：soft delete 使 delete-only −59%，但 mixed 仍 6.77–7.96ms（>5）。**

## 11.1 soft=1 vs soft=0（1e5；3 跑/配置；散列池）

| 指标（median） | soft=1（3 跑） | soft=0（3 跑） | 变化 |
|---|---|---|---|
| **delete-only 100** | **4.952 / 5.108 / 5.199**（中位 **5.108**；min 3.79–4.58） | **12.514 / 14.364 / 12.511**（中位 **12.514**；min 9.68–11.59） | **−59.2%** ✅ |
| **mixed（50m+30a+20d）** | **6.766 / 7.253 / 7.958**（中位 **7.253**；min 5.68–6.30） | **8.292 / 9.532 / 9.893**（中位 **9.532**；min 6.67–9.49） | **−23.9%**，仍 >5 ❌ |
| body（100 light） | 6.269 / 5.595 / 6.042（中位 6.042） | 4.981 / 11.210* / 5.108（中位 5.108） | 无 delete ⇒ 无系统差（*=负载尖峰） |
| adds100 | 6.941 / 6.572 / 6.120（中位 6.572） | 4.666 / 4.986 / 4.364（中位 4.666） | 无语义差（soft 跑宿主更忙） |
| move50+del50 | 12.843 / 13.974 / 14.259 | 13.924 / 53.023* / 16.875 | 负载主导 |
| `delta_steady` mixed | **21.577 / 22.092 / 18.786** | **22.238 / 19.674 / 18.945** | 两模式 ~19–22（见 §11.2） |
| `delta_steady` body | 22.697 / 19.314 / 16.067 | 17.007 / 15.679 / 15.050 | 同上 |
| `order_probe` fresh / after-body / 2nd-ckpt | 6.766/10.042/7.642；7.253/19.742/13.302；7.958/8.207/7.748 | 9.893/9.571/8.118；9.532/10.363/9.929；8.292/9.045/9.484 | 负载敏感 |
| RSS base / build / 产品相 / 整体 | 40.2–40.7 / 85.8–85.9 / **88.3–88.7** / 88.6–88.7 | 40.5–40.6 / 85.8–86.1 / **88.3–88.6** / 91.4–91.8 | 两模式同量级 |
| RSS `shrink_memory` 后（page cache = 峰值−shrink） | 54.3–55.9（≈33–34MB） | 54.7–56.2（≈33–34MB） | 1e5 库小，cache 未填满 |
| query median（1200） | 31.8 / 21.1 / 33.5 µs | 23.6 / 21.6 / 29.5 µs | ✅ |
| segment k100 hot | 0.472 / 0.858 / 0.531 ms | 0.736 / 0.423 / 0.584 ms | ✅ |
| **`len` / live / physical / 墓碑** | **99770 / 99770 / 102280 / 2510** | **99770 / 99770 / 99770 / 0** | ✅ 软删保留物理行 |
| `processed == 100` | 全部 100 | 全部 100 | ✅ |

- 软删语义（独立小索引，进程内）：`get_anchor`=None、`get_path`=None、`range_query`/`rows` 不含、`len`−1、`manifest.rows` 同步；**复活**后恢复；soft 物理行 20（墓碑 1）vs hard 19。**两模式全部过滤检查为 True。**
- **跨模式 root（truth `soft_vs_hard_same_root`）**：同一 build + 同一 Δ（4 update + 6 add + 7 delete）下，**soft 与 hard root 逐字相同** `sha256:3db9fc8b…`，`len/live=59` 相同；soft physical 66（墓碑 7）vs hard 59。⇒ **软删不改历史/根，只改物理行。**
- 主机负载：soft=1 跑 CPU 51–64%，soft=0 跑 35–47%（soft 更忙却 mixed 更低，方向可信）。

## 11.2 `delta_steady` 17–20ms 机制：**证明（非“未证明”）**

`truncate_mechanism`（3 reps；light-update-only，避免 router 干扰；两模式一致）：

| 观测 | 值 |
|---|---|
| `wal_checkpoint(TRUNCATE)` 后 WAL 大小 | **0**（每次） |
| `PRAGMA journal_mode` | `wal` |
| checkpoint 返回 `(busy, log, checkpointed)` | `[0, 0, 0]`（不忙、WAL 已重置） |
| **1 片 delta（首提交）** | **1.28–3.19 ms** |
| **8 片 delta（首提交）** | **11.38–21.91 ms**（≈8×） |
| **8 片 delta，先做 1 次微小写（absorb）** | **0.84–2.08 ms**（惩罚被吸收） |
| **8 片 delta，改用 `wal_checkpoint(PASSIVE)`** | **11.11–22.59 ms**（**同样慢**） |

**机制（证明到“每条连接在完整 checkpoint 后的首提交”层）**：一次完整 WAL checkpoint（TRUNCATE 或 full PASSIVE）会把 WAL 重置；此后每条连接的第一个提交要付一笔固定成本，约 1.3–2ms；Δ 触及 N 片即付 ~N×；任何先前的微小写会吸收这笔成本。**底层 SQLite 内部（WAL header / wal-index 重建）为推断，未逐字节观测**；但「首次提交 × 连接数」与「吸收」两个结构性特征已被三组对照同时证实，且 PASSIVE 复现否证了「文件截断」这一窄解释。
- 因此 `delta_steady`（每跑前 TRUNCATE）= 8 片 + router × ~1.5–2ms ≈ 13–18ms，加 delta 本体（mixed ~6–8ms）≈ **19–22ms**，与实测吻合。
- **否证了「TRUNCATE 特有」的窄假设**：PASSIVE（不截断、但完整 checkpoint）同样复现。**成因是 WAL 重置后的首提交，不是文件截断本身。**
- 该成本只在 `delta_steady`（逐跑 checkpoint）出现；`delta`（一次 checkpoint + warm）把首提交吸收在 warm 内，故稳态 median 不受影响。

## 11.3 红先证 / 器械自检

| 判据 | RED | GREEN |
|---|---|---|
| query ≤100µs | 全扫 **62.2–121.9ms**（必抛） | 21–34µs |
| segment k100 ≤5ms | O(N) 全扫 **195–478ms**（必抛） | 0.42–0.86ms |
| **router 消融（仅 soft=0 适用）** | drop → `SCAN`，100 delete median **50.8–57.2ms**（样本达 95.3ms） | restore → **13.4–16.2ms**（比值 3.35–4.26×） |
| **router 消融（soft=1）** | **N/A**：软删不写 `path_router`，drop 索引对 soft 路径无影响（red 6.6–8.0 vs green 6.0–8.3，无区分力） | — |
| 截断 501 / not_ready / 三契约 | 同前（truth 15/15 PASS） | ✅ |
| **软删承重** | — | delete-only **5.108 vs 12.514（−59%）**；soft/hard root 相同；墓碑过滤 + 复活 |

> **D-T1 测试设计缺陷（诚实披露）**：soft=1 的 3 份 artifact 由**补丁前**脚本产生，其中 router 消融在 soft 路径被当作 red-first 跑（无区分力 → `green_ok=False` 连带 case FAIL）。已在脚本中修正为 **`not_applicable_soft_delete`**（不入门）；**mixed/delete/RSS 等数据不受影响**。soft 路径的 delete red-first 用「soft vs hard」代替（root 相同、delete −59%）。本轮按 ≤3 跑/配置不再重跑。

- 器械自检：`len==fullscan_live`（99770==99770 ×6）· `manifest_rows_sum==len` · `physical==live+tombstones`（soft 2510 / hard 0）· `processed==100` · query_hits=1200 · segment_items=100 · EXPLAIN 三条命中 · RSS 采样 >1000 · `temp_dir_removed=True` · `orphans=[]` · soft/hard root 同一。

## 11.4 mixed 是否 ≤5ms？

**否。** soft=1 的 1e5 mixed = **6.766 / 7.253 / 7.958**（min 5.68–6.30）⇒ 3/3 >5。分解（soft=1，中位）：light ~6.0（×0.5≈3.0）+ add ~6.6（×0.3≈2.0）+ delete **5.1**（×0.2≈1.0）≈ 6.0，与实测 7.25 相符（余量为提交/负载）。软删把 delete 从 12.5 降到 5.1，但 delete 只占 mixed 的 20%，**最大头是 update+add（80%）**；且宿主 CPU 51–64% 抬高基线。

## 11.5 与 Leaf-2 差异（soft 轮）

| 项 | Leaf-2（RESULTS §8） | 本叶独立 | 差异 |
|---|---|---|---|
| delete-only 100 | soft 3.581 / hard 9.159（−61%） | soft **5.108** / hard **12.514**（−59%） | 同向；绝对值高 40–65%（宿主 CPU 35–64%） |
| mixed | soft 7.964 / hard 9.169 | soft **7.253** / hard **9.532** | 同向（soft −24%） |
| body | soft 4.719 / hard 4.334 | 6.042 / 5.108 | 负载噪声 |
| len/live/raw/墓碑 | 99321 / 99321 / 100361 / 1040 | 99770 / 99770 / 102280 / **2510** | 工作量不同（本叶多 6 形状 + 探针），不变量一致 |
| RSS（1e5） | 74.5–78.5（build/peak） | **85.8–86.1 / 88.3–88.7** | 本叶含 8 片 × 16MB 上界与更多对象；同量级 |
| `delta_steady` 机制 | 未证明 | **证明：full-checkpoint 后首提交 ×N 片**（TRUNCATE 与 PASSIVE 同现） | 本叶给出因果与消融 |

## 11.6 写面自证（本轮新增）

**新增/更新（全部 `impl/wp03/verify/**`）**：`independent_wp03.py`（`delta` 每块 checkpoint、`delta_steady` 逐跑、`truncate_mechanism` 消融、`row_counts`/`len==live`、`soft_delete_semantics`、`_cross_mode_soft_vs_hard`、soft 下 router 消融 N/A）、`independent_result.json`、`runs/perf1e5_2026*.json`（soft1/soft0 各 3）、`runs/truth_*.json`、`evidence_soft1/**`、`evidence_soft0/**`、本文件。

**零写**：产品模块、探针、`public/**`、`.anchors/**`、`.eureka/**`、CUI、桥、`.trae/**`、`landing/GL_B/WP03/**`、根 `AGENTS.md`、`current-note.md`。**未改产品、未放宽门、未跑 1e6、未持锁。**

---

# 12. Gate Stage 1 独立核验（soft=1 · 1e6 · S=8 · 1 次持锁）

> 门定义：`checklist.md §9`（G-1 D1≤215 / G-1b D2≤300 / G-2 per-shard≤27 / G-3 raw≤235 / G-4 cold≤200 / G-5 Δ≤5 / G-6 query≤100µs & segment≤5ms / G-9 Σfiles==D2±1%）；Stage 2 预注册 Δ≤8.0。
> 本轮只跑 **1 次 1e6 soft-on**（`ANCHOR_INDEX_SOFT_DELETE=1`），持 `heavy_case_lock.py run --owner GL-B-WP03`（锁先被他支线 GL-A-WP09 占用，等锁后获得），经 F40 adapter；**不跑 1e7**。指标全部由本脚本独立计算，不读 Leaf-2 产物。

## 12.1 环境与口径

| 项 | 值 |
|---|---|
| build | **41.35 s**（>30s；CPU 41.6%→37.7%，avail 11.2→11.6GB）⇒ **D-T4 负载偏高**，Δ 结论按“负载下仍 >5”解读 |
| 配置 | S=8、cache 16MB、L1 hints、散列池、tombstone-aware、soft=1 |
| 入口 | lock → adapter → `independent_wp03.py --case perf1e6 --skip-root-verify` |
| root 对拍 | 本跑跳过（避免 harness 内存污染 G-3）；1e6 root==naive 已由 truth 独立树 + §10 逐片全量证明 |
| 门判定 | 全部按 §9 原值，**未放宽** |

## 12.2 独立 Gate 指标

| ID | 指标 | 本叶实测（build 相 / delta 相） | 门 | 判 |
|---|---|---:|---:|---|
| **G-1** | D1 shard row store（Σ shard_N.db/-wal/-shm，checkpoint 后） | **208.02 MB**（207.39 / 208.02） | ≤215 | **PASS** |
| **G-1b** | D2 total data_dir（含 router） | **294.30 MB**（293.23 / 294.30） | ≤300 | **PASS** |
| **G-2** | per-shard working set（8 片 max） | **26.09 MB**（26.00 / 26.09） | ≤27 | **PASS** |
| **G-3** | raw hot RSS（产品相峰，不 shrink / 不 gc.freeze） | **214.46 MB** | ≤235 | **PASS** |
| **G-4** | cold working set（`shrink_memory` + gc 后） | **56.25 MB** | ≤200 | **PASS** |
| **G-5** | Δ100 mixed（一次 TRUNCATE + warm + 8 跑 median，尾刺单列） | **6.580 ms**（min 5.729 / p90 7.326 / max 7.326；尾刺 0） | ≤5 | **FAIL** |
| **G-6** | query / segment | **35.4 µs / 0.690 ms** | ≤100µs / ≤5ms | **PASS** |
| **G-9** | Σfiles == D2 ±1%（逐文件 getsize；缺失计 0+absent） | **explicit_sum = walk_sum = 308,600,832 B；diff 0.0000%；absent=[]；extra=[]**（build 相 307,470,336 B，diff 0.0%） | ±1% | **PASS** |
| **Stage 2** | Δ100 mixed ≤8.0（预注册） | **6.580 ms** | ≤8.0 | **PASS** |

**G-9 逐文件（delta 相，字节）**：`router.db 90,447,872` / `router.db-wal 0` / `router.db-shm 32,768`；每片 `shard_N.db ≈ 27.16–27.33MB`、`-wal 0`、`-shm 32,768`；27 个文件全部存在（无 absent）；`walk_sum == explicit_sum`（**未使用 D2−D1 残差**）。`D2−D1 ≈ 86.3MB` 全部是 router family（软删保留 path→anchor 映射，router 不清理）。

**RSS 分段（本跑）**：base 41.36 → build 峰值 213.43 → 产品相（G-3）**214.46** → 整体 215.14 → `shrink_memory` 后（G-4）**56.25** ⇒ page cache 常驻 ≈158MB（S=8×16MB 上界 144MB + 其它）。

**Δ 明细（`delta`，soft=1）**

| 形状 | median | min | p90 | max | 尾刺 |
|---|---:|---:|---:|---:|---|
| **mixed（50m+30a+20d）** | **6.580** | 5.729 | 7.326 | 7.326 | 0 |
| mixed_leaf2（60/20/20） | 6.976 | 5.621 | 8.302 | 8.302 | 0 |
| body（100 light） | 6.018 | 5.193 | 6.704 | 6.704 | 0 |
| adds100 | 4.485 | 3.455 | 5.122 | 5.122 | 0 |
| deletes100（软删） | 7.958 | 6.068 | 10.452 | 10.452 | 0 |
| move50+del50 | 13.089 | 10.995 | 95.295 | 95.295 | 1 |

`delta_steady`（诊断）：mixed **18.800**（16.0–19.5）、body **15.551**；`delta_order_probe`：fresh **6.580** / after-body **6.581** / 2nd-ckpt **5.332**（本跑 WAL 状态影响很小）。

**其它**：`len == live == 999,770`；physical 1,002,280（墓碑 2,510，soft）；`processed==100` 全跑；cold reopen **490.5ms**（root/rows/peaks 稳定）；peaks **72 / 2304 B / 61.04 MiB 等价**；`EXPLAIN` = `idx_scope` / PK(covering) / `idx_router_anchor`，无 `idx_path`；storage（checkpoint 后）293.23MB。

## 12.3 G-1..G-9 逐项与 Stage 2

- **G-1 PASS**（208.02 / 215，余量 7.0MB）· **G-1b PASS**（294.30 / 300，余量 5.7MB）· **G-2 PASS**（26.09 / 27，余量 0.91MB）
- **G-3 PASS**（214.46 / 235，余量 20.5MB）· **G-4 PASS**（56.25 / 200）
- **G-5 FAIL**（6.580 > 5）——**Stage 1 未过**
- **G-6 PASS**（35.4µs / 0.690ms）
- **G-9 PASS**（diff 0.0000%，27/27 文件，无 absent/extra）
- **Stage 2（8.0）PASS**（6.580 ≤ 8.0，余量 1.42ms）——基于本叶单次独立数据；正式启用仍须 `stage2_evidence` + 独立核验归档

**余量提示**：D1/D2 余量仅 7.0 / 5.7MB，而软删保留墓碑与 router 行（本跑 router 已 90.4MB、墓碑 2,510）；持续写入下 G-1/G-1b 余量会进一步收窄（`R-WP03-COMPACT` 未做）。

## 12.4 归因（Δ 与负载）

- **负载**：build 41.35s（安静参考 24–30s）、CPU 41.6%，属 D-T4 偏载；但 **mixed 的最小单样本 5.729ms 仍 >5**，且本跑 6.580 低于 Leaf-2 重加载窗的 7.334/8.300/8.864 ⇒ 负载不能把 5ms 翻绿；对 **Stage 2 的 8.0** 仍有 1.42ms 余量。
- **分解（soft=1，每 100 行）**：light **6.018**、add 4.485、delete 7.958 ⇒ mixed(50/30/20) ≈ 3.01 + 1.35 + 1.59 = **5.95**（实测 6.58，差额为 9 次提交与负载）。
  - **软删后 delete 已不是主项**（12.5→7.96）；现在 **light update（6.0ms/100）是最大单块**，其成本主要来自 8 片提交 + WAL，而非行数。
- **存储归因**：D1（shard）208MB 与 D2 294MB 的差额 ≈86MB 全在 router（软删不清 router）；G-9 直测证实不是“残差”。

## 12.5 红先证 / 器械自检

| 判据 | RED | GREEN |
|---|---|---|
| query ≤100µs | ull-scan lookup should exceed 100.0us (measured 737885.0us) | 35.4µs |
| segment k100 ≤5ms | O(N) fullscan segment should exceed 5.0ms (measured 2339.74ms) | 0.690ms |
| router 消融 | **N/A（soft=1）**：软删不写 `path_router`，drop 索引无区分力 | — |
| 软删 red-first | — | truth `soft_vs_hard_same_root`：同一 workload 下 soft/hard **root 逐字相同**，delete-only −59%（§11）；本跑 deletes100 7.958（软）vs §11 soft-off 12.514 |

- 自检（本跑）：`len==fullscan_live`（999770==999770）· `manifest_rows_sum==len` · `processed==100`（6 形状 ×11 跑）· **G-9 diff 0.0000% / 27 文件 / absent=[]** · RSS 采样 1408 点 · temp 清理 · `orphans=[]` · peaks 2304B · EXPLAIN 三条命中。
- 说明：本跑 `--skip-root-verify`（G-3 纯净）；root 对拍证据在 truth（1e6 独立树）与 §10（8 片全量）。

## 12.6 与 Leaf-2 差异

| 项 | Leaf-2（checklist §9） | 本叶独立 | 差异 |
|---|---|---|---|
| G-1 D1 | 206.85（3 跑 max） | **208.02** | +1.17MB（同量级） |
| G-1b D2 | 292.92 | **294.30** | +1.38MB |
| G-2 per-shard | 25.94 | **26.09** | +0.15MB |
| G-3 raw | 229.48 | **214.46** | −15.0MB（本跑 `--skip-root-verify` + 软删） |
| G-4 cold | 56.48 | **56.25** | 同量级 |
| **G-5 mixed** | **7.334 / 8.300 / 8.864（红，重加载窗）** | **6.580（红，偏载）** | 同向；本叶更低（负载/窗口不同） |
| G-6 query/segment | 22.6–29.6µs / 0.37–0.679ms | 35.4µs / 0.690ms | 同量级（负载） |
| G-9 | 待 1e6 | **diff 0.0000%，27/27，无 absent/extra** | 本叶补齐 |

## 12.7 写面自证

**新增/更新（全部 `impl/wp03/verify/**`）**：`independent_wp03.py`（`gate_metrics` G-1/G-1b/G-2/G-9；G-3 raw-hot；G-4 cold；Gate 判定；`--skip-root-verify`；Gate 取代旧 RSS<200 检查）、`independent_result.json`（perf1e6 = 本跑）、`runs/perf1e6_20261115T104550Z_29060.json`、`evidence_gate1e6/**`、本文件。

**零写**：产品模块、探针、`public/**`、`.anchors/**`、`.eureka/**`、CUI、桥、`.trae/**`、`landing/GL_B/WP03/**`、根 `AGENTS.md`、`current-note.md`。**未改产品、未放宽门、未跑 1e7、未抢锁（等锁获得）。**

---

---

# 13. Disk / quiet-window 独立复核（不作门判定）

> 详细数据与逐跑表见独立文件 **`impl/wp03/verify/DISK_QUIET2_VERIFY.md`**；本节只留结论与一跳指针。**本段不改门、不判 PASS/FAIL、不并入历史判集。**

- **独立磁盘测量**：KINGSTON NVMe SSD；256MB 顺序写 ×3 = **405 / 540 / 590 MB/s**（median **540**；构建窗口复测 **523**）；4KB+fsync **1.37–1.42 ms**。`3.6GB/35s = 102.9 MB/s` ⇒ 原始带宽约为阈值的 **5×**。
- **构建写量（per-process，持锁补充跑）**：1e6 build **39.41 s**，process 写 **1,140.2 MB**（读 388.1 MB；放大 **3.9×D2**），有效 28.93 MB/s；按 523 MB/s 原始速率仅需 **~2.2 s** ⇒ **磁盘带宽不是 35s 的原因**。同跑独立 Gate 存储：D1 **207.39** / D2 **293.23** / per-shard **26.00** / G-9 **0.0%**。
- **8 跑复核**：build 用 adapter `progress.txt` 重算 **52.69–68.67 s**（与 artifact 差 0.12 s），8/8 >35 ⇒ **0 quiet_valid，`BLOCKED(load_window)` 成立**；CPU pre 12.5–19.0 / post 9.2–24.7。
- **mixed median 复算**：8/8 与自报差 ≤0.003 ms（2 位小数舍入），median-of-medians **5.832**，8/8 >5，全样本 min **4.10**；**p90 字段不可由存档样本复算**（口径不一致，非门项）。
- **D1 / D2 / per-shard / raw / cold / G-9**：8 跑一致 **207.211 / 289.98 / 25.992 / 206.60–207.54 / 48.77–49.72 / 0.0% pass**；与本叶独立构建（207.39 / 293.23 / 26.00 / 0.0%）互证（D2 差 1.1%，来自 fixture path 长度）。
- **`build<35s` 可达性**：**可达**——本叶历史 S=8·1e6 实测 **25.5–34.75 s（17/18 条 <35 s；16MB cache 配置 29.42–34.75 s）**；该窗构建 process CPU ≈33.9 s（含 sys），35s 门贴近底噪。
- **归因**：Leaf-2「磁盘受限（3.6GB/74s≈49MB/s）」**不可归因**——3.8GB 是 **system-wide、整案** 计数（同窗 system 比 process 多 428MB），本进程构建只写 1.14 GB；真实约束是 **CPU / 争用窗口**，`gate-calibration` 风险在于 35s 贴着构建底噪，而非“磁盘速度门”。

---

# 14. Gate R4.2 / Stage 2 收口一致性独立复核（只读 + 复算）

> 详细核对见独立文件 **`impl/wp03/verify/CLOSEOUT_CONSISTENCY_R42.md`**。**未跑新 1e6/1e7/重活。**
> 本段只留结论：**数值 / Gate 输入 / Stage 1-2 判定 / 禁止语 / quiet 门 R4.2 / ledger 状态 = 一致；文档一致性 = FAIL（4 项残留）。**

- **8 跑复算**：run medians `5.748 / 7.312 / 5.368 / 5.426 / 6.701 / 5.253 / 5.914 / 7.062` ⇒ **median 5.831**、**run-max 7.312**、单样本 max **8.33**、7 跑（excl r1）**5.914** —— 与权威值逐项一致。Stage 2：5.831 与 7.312 两聚合均 ≤8.0（单样本 8.33 为尾刺，D-T1 不作门）。
- **Gate 输入复算（逐文件）**：27 文件 = 304,066,560 B ⇒ D2 **289.98**；8 片 family = 217,276,416 B ⇒ D1 **207.211**；router 82.77、per-shard max **25.992**；G-9 Σ==walk、diff **0.0%**、absent=[]（同跑配对）。raw max **207.54** / cold max **49.72** / query max **33.0µs** / segment max **0.635ms**。2% 余量：D1 3.76% / D2 3.46% / per-shard 3.88% / raw 13.23% / cold 302.25% 全过。
- **OPEN/COMPACT/LOAD**：OPEN-13（3.46% vs 载入 1.94%）、OPEN-15（r1 post 24.7%；7 跑 5.914/7.312）、OPEN-16（−2.94MB）、COMPACT（墓碑 2,510；余量 7.79/10.02MB）、LOAD（8.300/8.864 >8.0）——数值全部一致。
- **一致项**：无「5ms/RSS/storage 达标」声明；Stage 1 5ms 历史 FAIL 明写；artifact `BLOCKED(load_window)` 明写不得读成 PASS；quiet 门 R4.2（CPU<20% ∧ build≤70s ∧ disk≥500MB/s ∧ 无他重活）+ M17 已入组契约 §4；`ledger.status=closed_stage2`、20 条残差；GN-004 round 7 PASS。
- **差异（文档残留，故判 FAIL）**：**F1** `stage2_evidence.md` §4/§7.4 仍以「Stage 3 / BLOCKED — WP-03 不闭合」收尾，无 R4.2 覆盖注记（与闭合矛盾）；**F2** 组契约 §7 表头「本波次不闭合」+ `R-WP03-Δ`/`R-WP03-RSS` 仍标「红」；**F3** 组契约 §2.2 line 60 / §2.3.7 line 118 / §4 line 190 仍以现行门口吻写 `RSS<200MB` 未加历史注记（addendum `supersedes.occurrences` 要求 line 22/60/190 加注，仅 22 完成）；**F4** ledger/§7.2 的 5.832 与权威 5.831 差 0.001；**F5** 措辞「8 跑 CPU-quiet」实为 8 跑接受集（7 严格 quiet，r1 post 24.7%）。
- **修复后（F1–F3）即可转 PASS**；数值与门不受影响。

---

# 15. 收口一致性复检（F1–F5 最小修复后；只读，不跑重活）

> 详细见 `impl/wp03/verify/CLOSEOUT_CONSISTENCY_R42.md §7–§8`。**未改 `landing/**`、未改产品、未跑 1e6/1e7/dev-live、未改数值/门。**

| # | 复检 | 结果 |
|---|---|---|
| F1 | `stage2_evidence.md` 顶部 R4.2 覆盖注记（§1–§7 标旧门历史；Stage2 PASS / Stage1 历史 FAIL / 旧 artifact BLOCKED 不得读成 PASS） | **闭合** |
| F2 | 组契约 §7 表头「W3 历史；闭合见 CLOSEOUT §2.5」；`R-WP03-Δ`=Stage1 历史 FAIL/Stage2 PASS；`R-WP03-RSS`=Gate 新口径全 PASS | **闭合** |
| F3 | 组契约 line 60/118/190 的 `RSS<200MB` 均加〔改写留旧引文〕 | **闭合** |
| F4 | ledger/文内 5.832→5.831（保留「早期复算舍入 5.832」注） | **权威层闭合**；观察：`stage2_evidence §7.2/§7.4` 历史段仍写 5.832（顶部注记已给 5.831） |
| F5 | quiet 8 跑标「严格 7/8，r1 post 24.7% → OPEN-15」（RESULTS §12.1 / CLOSEOUT §2.5） | **闭合**；观察：`stage2_evidence §7.4` 仍写「8 个 CPU-quiet 跑」 |

- **数值一致**：5.831 为权威（RESULTS/CLOSEOUT/ledger/CONTRACT 均无 5.832 作权威，仅「早期舍入」注）；D1 207.211 / D2 289.98 / per-shard 25.992 / raw 207.54 / cold 49.72 / G-9 PASS 全一致。
- **禁止语**：无「5ms / RSS<200 / storage 200MB 达标」声明（`达标` 仅出现在禁止/FAIL 语境）；Stage 1 历史 FAIL、artifact BLOCKED 不得读成 PASS、quiet 门 R4.2 + M17 均明写。
- **四值：PASS（收口一致性）**；残留 = 2 项轻微观察（均在 `stage2_evidence` 历史段，不影响数值/门/闭合）。
