# C-AD-19 独立核验报告（Leaf-V）

- 角色：GL-C / C-AD-19 **独立核验叶（Leaf-V）**。**不采信测试叶（Leaf-T）自述**；自写 harness 复算。
- 日期：2026-11-16
- 依据：`.trae/documents/20261115_模块14_CAD19_验证与注册.md`（矩阵）+ `landing/GL_C/WP07/C_AD_19_REGISTRATION.md`（判据冻结建议）。
- 性质：**独立核验证据**。本报告**不判产品 PASS/FAIL、不宣称 C-AD-19 闭合**。

## 0. 结论（先行）

结论仅限四类措辞：**数字可复现 / 一致 / RED 非恒真 / UNDECIDABLE**。

**VERDICT = 数字可复现 ∧ 一致 ∧ RED 非恒真。**（无 UNDECIDABLE）

- 六个矩阵 case 的独立数字与期望**逐一相符**，且与 Leaf-T 报告数字**逐一相同**（§2）。
- GREEN root 与「独立单实例同序 replay」**逐字相等**；rows raw == API == 期望（§3）。
- RED_OLD **21** 与 CONTROL_RELOAD **41** 在**同一构造（仅 reload 开关不同）**下得到，RED **非恒真**（§5.4）。
- **产品未被本核验修改**（哈希 + mtime 前后一致，§4.4）。
- `product_pass_fail = NOT_JUDGED_BY_LEAF_V`；是否闭合归 GL / GN-004 / 人类。

harness：`verify/independent_cad19.py`（自写，**不 import `probe_cad19.py`**，不复用其断言；真值一律 raw sqlite / 单实例 replay）。
结构化结果：`verify/independent_result.json`。

## 1. 核验方法（独立）

| 真值面 | 独立取法（不经被测 Index API 判真） |
|---|---|
| 持久叶数 | raw sqlite：逐片 `SELECT leaf_count FROM mmr_state WHERE id = 1` 求和 |
| 行真值 | raw sqlite：逐片 `SELECT COUNT(*) FROM anchors WHERE deleted = 0` 求和 |
| root 真值 | 持久库重开 `root_hash()` vs 另建临时目录「单实例同序 replay」 `root_hash()` |
| 观测发生性 | green：`_writer_lock` 非 None 且非 Noop + `.writer.lock` 存在；red：A/B 均 open 且均持 Noop |

## 2. 独立数字 vs 测试叶（并列）

| case | 期望 | **Leaf-V 独立（raw sqlite）** | Leaf-T（results_*.json） | 一致 |
|---|---|---|---|---|
| GREEN_EMPTY | leaf 40 | **40**（rows 40 / API 40） | 40（40 / 40） | ✅ |
| GREEN_SEED | leaf 41 | **41**（rows 41 / API 41） | 41（41 / 41） | ✅ |
| RED_OLD | leaf 21 | **21**（rows 41 / API 41 / tail_delta 20） | 21（41 / —） | ✅ |
| CONTROL_RELOAD | leaf 41 | **41**（rows 41 / API 41 / tail_delta 40） | 41（41 / —） | ✅ |
| BUSY | IDX-E-BUSY / CUI-E-206 | **IDX-E-BUSY / CUI-E-206** | 同 | ✅ |
| SCALE_1E4 | 10000 / 10001 | **空库 10000 / seed 10001**（rows 同） | 同 | ✅ |

- Leaf-T 未记录 RED_OLD / CONTROL_RELOAD 的 `api_rows`（表内为 —）；Leaf-V 独立补记二者重开 `rows()==41`。
- SCALE 8 片逐片 `leaf_count == 该片 live rows`（独立逐片校验通过）。

## 3. root / 行真值

| case | root（持久重开） | root（独立单实例同序 replay） | 相等 |
|---|---|---|---|
| GREEN_EMPTY | `sha256:2cc93339118b71fcdc988408b446e598a79d6d9da46bf5bc7fa5cea4f9f02900` | 同值 | ✅ |
| GREEN_SEED | `sha256:8c0e97d27fadbb8ee4d9875ebade7f94d70a0e008429f9f1decc150a8fb9253c` | 同值 | ✅ |

- replay 顺序：GREEN_EMPTY = A20→B20；GREEN_SEED = seed1→A20→B20。
- 行真值三层一致：raw `deleted=0` 计数 == Index `rows()` == 期望（GREEN_EMPTY 40 / GREEN_SEED 41）。

## 4. 代码事实（file:line，独立读取源码）

产品只读；以下为 Leaf-V 从源码独立定位（非采信报告）：

| 事实 | 位置 |
|---|---|
| `_WriterFileLock`（非阻塞 OS 锁）存在 | `u0_anchor_index.py:125`；`storage.py:143` |
| OS 锁原语（`msvcrt.locking` / `fcntl.flock`） | `u0_anchor_index.py:130`；`storage.py:148` |
| `_acquire_writer_lock` 存在；busy 码 | index `u0_anchor_index.py:975`（`IDX_E_BUSY` 常量 :96）；storage `storage.py:296`（`CUI-E-206` 字面 :297/:304/:330/:449/:472） |
| `_reload_mmr` 定义 | `u0_anchor_index.py:1275` |
| `_reload_mmr` 被 `_flush_shard` 调用 | `u0_anchor_index.py:1544`（`_flush_shard` 范围 1517–1569） |
| `_reload_mmr` 被 `delete` 调用 | `u0_anchor_index.py:1606`（`ShardedIndex.delete` 范围 1592–1619；注意 `MemoryIndex.delete`:692 不匹配） |
| storage durable `BEGIN IMMEDIATE` | `storage.py:445` |

### 4.1 测试叶 monkeypatch 在 finally 恢复（源码事实 + 运行期自检）

- 源码：`probe_cad19.py` 对 `_acquire_writer_lock` / `_reload_mmr` 的反事实在 `finally` 恢复——RED/CONTROL 共用 helper `:519-528`（恢复行 `:521-522`）；BUSY index-red `:651`；BUSY storage-red `:705` 与外层 `:739`。
- 运行期独立自检：Leaf-V 自身的 RED_OLD / CONTROL_RELOAD 在同一构造下于 `finally` 恢复后断言
  `ShardedIndex._acquire_writer_lock is orig ∧ _reload_mmr is orig` → `monkeypatch_restored=true`（`independent_result.json.cases.*.selfcheck`）。

### 4.2 产品未被修改（哈希 / mtime）

baseline（任何 case 运行前）vs assemble（全部运行后），两文件 sha256 + mtime_ns + size **完全一致**：

| 文件 | sha256 | mtime_ns | size | 一致 |
|---|---|---|---|---|
| `u0_anchor_index.py` | `01eb97f8…1ac257` | 1794759205977730200 | 80493 | ✅ |
| `cui/adapters/sqlite/storage.py` | `a6e82162…903c04` | 1794789149817957300 | 47472 | ✅ |

## 5. 反 D-T（测试缺陷类别）

### 5.1 D-T3：storage 反事实是否被 durable `BEGIN IMMEDIATE` 污染

独立实验（`--case DT3`，同进程对照）：

- **durable 模式** + 锁 Noop：第一个可写 open 持长 `BEGIN IMMEDIATE`；第二个可写 open **失败** → `CUI-E-206: database is busy: database is locked`（**DB 级**，非写者锁）。
- **legacy 模式** + 锁 Noop：第二个可写 open **成功**（两写者可写共存）。
- 结论：`durable_second_open_polluted=true`、`legacy_second_open_ok=true` → **D-T3 成立**；测试叶以 `CUI_DURABLE_MODE=legacy` 隔离、使唯一判别因子 = OS 写者锁，**做法正确、非静默**。
- 本核验 BUSY storage 段同样以 legacy 隔离并取得 `CUI-E-206` 精确命中。

### 5.2 证据目录复用 / 覆盖

- Leaf-T 的 `evidence_f40/**` 以**固定 case 名目录**组织（`BUSY`、`GREEN_EMPTY`、…、`run_all_final` 并列），`BUSY/` 仅含单次运行（`BUSY/` 下只有一份 `summary.json` + `01_probe_cad19.py/`，无时间戳 run 子目录）——与 Leaf-T 自述「首次 BUSY 失败的证据被后一次覆盖」**结构上一致**，属**流程残差**（不影响数字），已如实登记。
- Leaf-V 自身证据采用**独立命名运行目录**（`baseline` / `matrix` / `meta` / `meta2` / `assemble` / `assemble2`）；首次 `meta` 运行中 CODEFACTS FAIL（见 §7）**保留未覆盖**，修正后另存 `meta2`。

### 5.3 temp / 锁清理

- `%TEMP%` 残留：`cad19v_*` = **0**，`cad19_*`（Leaf-T 前缀）= **0**（每个 case `finally` 清理）。
- 锁释放（非 wedge）：BUSY 在释放后重开并成功写入（`index_reopen_after_close_ok=true`）。

### 5.4 RED 非恒真（21 vs 41）

RED_OLD 与 CONTROL_RELOAD 由**同一 helper** `_seed_then_lockoff_two_open` 构造（同 seed、同 A20/B20、同「A/B 先 open 后写」、同 lock-off），**唯一差异 = reload 开关**：

- reload **off** → 持久叶 **21**（旧覆盖，RED）
- reload **on** → 持久叶 **41**（reload 救回）

⇒ 21 可复现，且 41 非恒真、reload 为有效救因（`red_non_tautology.confirmed=true`）。各 case 另有反事实「故意断错必抛 AssertionError」红先证（`red_first` 全命中）。

## 6. F40 六值 / 证据 / 时间墙

全部经唯一入口 `test_reports/_harness/test_entry_adapter.py`；`CREATE_NO_WINDOW`（默认）；`finally` 清理。

| 运行 | evidence-dir | run_id | counts | exit |
|---|---|---|---|---|
| baseline | `verify/evidence/baseline` | 20261116T040732Z_21588 | PASS=1 | 0 |
| 六矩阵 | `verify/evidence/matrix` | 20261116T040737Z_25188 | **PASS=6** / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0 | 0 |
| DT3+CODEFACTS（首次） | `verify/evidence/meta` | 20261116T040745Z_19440 | PASS=1 / **FAIL=1**（CODEFACTS） | 1 |
| DT3+CODEFACTS（修正后） | `verify/evidence/meta2` | 20261116T040811Z_16756 | PASS=2 | 0 |
| assemble | `verify/evidence/assemble2` | 20261116T040837Z_25292 | PASS=1 | 0 |

- 墙：`case=120s / whole=300s / step=30s / stall=30s`；`--approved-overrun --approval-ref GL-C-CAD19-VERIFY`；`wall_violation=false` 全绿；总 wall ≈ 4.231s（矩阵）。
- 每 case 证据齐：`result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt / resources.json / orphans.json`；`orphans=[]`。
- 未跑 1e6 / dev / live（按指令仅 1e4）；无 >30s 用例，故未启用 `heavy_case_lock`。

## 7. 诚实登记：Leaf-V 自身一次器械缺陷（已修正）

- 首次 CODEFACTS 运行 FAIL（`verify/evidence/meta/CODEFACTS/result.json`，exit 1）：根因 = Leaf-V harness 的函数范围解析器把 `delete` 匹配到 `MemoryIndex.delete:692`，误判「`_reload_mmr` 未在 `ShardedIndex.delete` 调用」——属**器械假红（D-T1 判据缺陷）**，非产品问题。
- 修正：范围解析限定到 `ShardedIndex` 类（`:919`）之后 ⇒ 定位到 `ShardedIndex.delete:1592`，命中调用 `:1606`；最小作用域修正后逐字定位正确。
- 修正后 `meta2` 两 case PASS。首次 FAIL 证据**保留**，未覆盖。

## 8. 残差 / 不承诺

1. **不承诺真实并发多写者**：全部为顺序两实例 + 测试内 lock-off / reload-off 反事实；未测真实并发进程。
2. **R4 跨片 2PC**（`router.db` ↔ `shard_n.db`）不在 C-AD-19 覆盖范围；本核验未涉及。
3. **root 真值仅覆盖 GREEN 两 case**（矩阵要求）；RED/CONTROL 记录 rows/leaf，不主张 root 承诺。
4. 本报告**不构成产品 PASS/FAIL**，**不宣称 C-AD-19 闭合**。

## 9. Leaf-V 实际写过路径

- `impl/wp07/cad19/verify/independent_cad19.py`
- `impl/wp07/cad19/verify/independent_result.json`
- `impl/wp07/cad19/verify/VERIFY_CAD19.md`
- `impl/wp07/cad19/verify/out/*.json`（逐 case 中间结果）
- `impl/wp07/cad19/verify/evidence/**`（F40 证据）

未写入：产品、测试叶文件、`tests/**`、`public/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、根锚点。

## 10. 复算命令（节选）

```text
python test_reports/_harness/test_entry_adapter.py \
  --script <abs>\verify\independent_cad19.py --script-arg=--case --script-arg=GREEN_EMPTY \
  --script <abs>\verify\independent_cad19.py --script-arg=--case --script-arg=GREEN_SEED \
  --script <abs>\verify\independent_cad19.py --script-arg=--case --script-arg=RED_OLD \
  --script <abs>\verify\independent_cad19.py --script-arg=--case --script-arg=CONTROL_RELOAD \
  --script <abs>\verify\independent_cad19.py --script-arg=--case --script-arg=BUSY \
  --script <abs>\verify\independent_cad19.py --script-arg=--case --script-arg=SCALE_1E4 \
  --case-id GREEN_EMPTY --case-id GREEN_SEED --case-id RED_OLD \
  --case-id CONTROL_RELOAD --case-id BUSY --case-id SCALE_1E4 \
  --case-timeout-s 120 --whole-timeout-s 300 \
  --approved-overrun --approval-ref "GL-C-CAD19-VERIFY" \
  --cwd D:\eureka_agent --evidence-dir <abs>\verify\evidence\matrix
```

`--case` ∈ {baseline, GREEN_EMPTY, GREEN_SEED, RED_OLD, CONTROL_RELOAD, BUSY, SCALE_1E4, DT3, CODEFACTS, assemble}。
