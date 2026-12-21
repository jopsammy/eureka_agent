# WP-08 GC / retention / fs 退役 + WP-09 pack 保留/压缩（结果）

- 日期：2026-11-15
- 性质：产品变更结果 + 通道 A/独立核验；不判 PASS/FAIL、不宣称整体闭合。
- 变更档：`.trae/documents/20261115_模块14_WP08_GC保留fs退役_pack.md`
- 证据：`impl/wp08/pack_fs/**`（实现/通道 A）、`impl/wp08/probe/**`、`impl/wp08/verify2/**`（独立）。

---

## 1. GC `CUI-E-226`（pack on 端到端）

| 阶段 | 结果 | 证据 |
|---|---|---|
| **RED（pre-fix）** | `aborted=true, code=CUI-E-226, reason=hash_mismatch`；tombstoned=0/swept=0；dead blob 与旧 root 仍在 | **真 RED = `impl/wp08/pack_fs/LEAF2_SMOKE_RESULT.json#A.red`**（同值；独立复现 `abort_oid` 逐字同）。**注**：`pack_fs/GC_REPRO.json` 为 **post-fix GREEN**（`aborted=false`、tombstoned=2、swept=2、`ok=true`），**不是 RED 证据**（旧引用已更正，O-5） |
| **根因** | ① 适配器 CAS `object_oid=sha256(header‖payload)`，而 `get()` 返回 raw，旧判据 `sha256(raw)==oid` 对真实 blob 恒假；② sqlite 缺 `tombstone_ts/lease_until` GC 访问器 → 永不 sweep；③ GC 盲标 pack 内全部历史节点 → dead 永不回收 | `LEAF2_REPORT.md` |
| **GREEN（post-fix）** | 不中止；`tombstoned=2`（dead blob + 旧 root）→ `swept=2`；dead 消失、live 可读、旧 root 消失、entries=`[b,c,d]`、`verify ok` | 通道 A + 独立一致 |
| **live 拒绝语义** | `sweep(live)` 仍抛 `CUI-E-226`（保留） | 独立复核 |

## 2. pack retention / compaction（保持 pack on）

| 项 | 结果 |
|---|---|
| 无压缩对照（RED） | 12 次 apply 链深 1→**13**（final 13） |
| `CUI_TREE_PACK_MAX_CHAIN=3` | 链深 1,2,3 循环（max **3** / final 1） |
| 显式 `compact_packs` | 13→**1**（另一组 3→1）；`root_hash` **不变**；get/entries/verify 通过；随后 GC 扫除 **38** 个孤立 oid |
| 1e4 | 10,000 entries；10 次 apply 链深 max **8**/final 3；compact 3→1（独立 2→1）；entries=**10000**、verify ok；wall ~7.02s（Leaf-2） |
| 回归 | f38 **103 passed / 37 subtests**；tree（root+sharding）**55 passed / 16 subtests** |

## 3. fs 退役

| 状态 | 结果 |
|---|---|
| `CUI_FS_RETIRED=1`（RED/退役） | fs **可写 open**、已打开实例写、`create_runtime(backend="fs")`、fs runtime `verify`/`rollback` 全部 **`CUI-E-506` + `FS_RETIRED`**；只读检查通道仍可用 |
| 关闭（GREEN/恢复） | `FsStorage` blob/root 往返正常；sqlite 后端在标志=1 下 state=ready、verify 正常（**不受影响**） |
| 独立核验 | 9/9 断言成立；三处 `CUI-E-506`；sqlite 不受影响 |
| api.py 令牌 | **不需要**（fs 自身 guard + runtime fs 单分支；`create_runtime(backend="fs")` 在 `FsStorage.open` fail-closed） |

## 4. 旧 reader v1–v4 兼容

- v1(format1)、v2(format2)、v3(format3/4 descriptors)、v4(format4/1 pack/depth1)：持久化后**只读重开 + 新 `RootTree` 真实读取**，entries/verify/proof 全通过（Leaf-2 8/8 断言 true；独立复核全通过）。

## 5. 红先证 / 器械自检 / 回归

- GC：pre-fix 复现 `CUI-E-226`（红）→ post-fix 端到端绿（不误删 live、能删 dead）；`sweep(live)` 仍红。
- pack：不压缩链深无界（红）→ 压缩有界且 root 不变（绿）。
- fs：退役开 → 显式拒绝（红）→ 关闭恢复（绿）；sqlite 不受影响。
- 回归：`tests/test_cui_storage_native.py` **32 OK**；f38 **103/37**；tree **55/16**；`test_cui_redteam.py` **14 passed / 45 subtests**。
- F40：通道 A `7/7 PASS`；独立 `13/13 PASS`；`FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT=0`；`orphans=[]`；max wall 15.50s（未触 30s 重锁）。

## 6. 残差 / 边界（如实）

| ID | 残差 | 去向 |
|---|---|---|
| GC-KEEP-ROOTS | keep-roots 语义收紧：未保留的旧 root blob 会被回收（retention 语义） | 主线程/人类知悉 |
| PACK-PREV-LIVE | pack `prev` 链在 compaction 前整体保持 live；回收历史链须先 compaction | 运维/后续 |
| TOMBSTONE-NS | sqlite `tombstone_ns` 为 monotonic，跨重启旧时间戳非 wall 稳定（既有存储语义，未改） | 后续 |
| COMPACT-BUDGET | compaction 成本 O(可达节点)，无单次节点预算开关 | 后续 |
| SCALE | 未跑 1e6 / production-scale；1e4 实测 | 后续授权 |
| RATIO-DEF | C-AD-14 ratio 依赖 during 定义（见 `C_AD_14_MEASURED_PRODUCT.md §2`） | 主线程裁决 |
