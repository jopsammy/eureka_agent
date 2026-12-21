# WP-06 Leaf-1 报告（产品分片基线 + 单元测试）

- 日期：2026-11-15
- 角色：WP-06 Leaf-1（general 执行叶；非中层、非独立核验）
- 上游：`landing/GL_A/WP06/GL_A_WP06_GROUP_CONTRACT.md`（冻结契约）、`public/schema/anchor/shard_manifest.schema.json`（只读）、`spec.md §13.2.5/§13.3.7 D6/I-7`、`topology.md §10.4`
- 性质：**实现 + 自测报告，不是闭合声明**。不自宣 PASS / F40 / 全局闭合；独立核验归 Leaf-3，F40 九件套归 Leaf-2。

## 1. 完成 / 未完成

| 项 | 状态 |
|---|---|
| `cui/core/sharding.py` 实现（API/语义按契约 §2/§3） | 完成 |
| `tests/test_cui_sharding.py`（14 案） | 完成，14 passed |
| f38 既有四套件回归（只读复跑） | 完成，103 passed + 37 subtests |
| 1e5 基线实测（契约 C-AD-17） | 仅本叶 ad-hoc 手测（§6.1），**非正式证据**；正式 `baseline_1e5.json` 归 Leaf-2 |
| 构建期注入 <5× 空闲（契约 §3.10） | **未跑**（归 Leaf-2 / 需双进程 reader 探针） |
| 红先证（每判据 RED+GREEN 两跑） | **未跑**（本叶只做单元测试；归 Leaf-2 探针与 Leaf-3 复核） |
| 子进程 `os._exit` 真实中断续跑（C-AD-7 证据形态） | **未跑**（本叶用「半片 manifest + 缺 final DB + 残留 `.tmp`」模拟，见 §4.2；真进程归 Leaf-2） |

## 2. 交付 API（与契约 §2 逐项一致）

```python
SHARDING_VERSION = "1.0.0"
DEFAULT_SHARDS = 10
DEFAULT_BATCH = 5000
MANIFEST_E_FAILED = "CUI-E-920"
MANIFEST_E_TIMEOUT = "CUI-E-921"
MANIFEST_E_CORRUPT = "CUI-E-922"

class ShardingError(Exception): code / details / to_dict()
class ShardedBaseline(root, *, shards=10, batch=5000)
    build(rows, *, generation=None, input_watermark=None, resume=False) -> dict
    start(rows, **kwargs) -> dict        # daemon thread
    wait(timeout=None) -> dict           # timeout => {"status":"timeout","timed_out":True}
    cancel() -> None
    status() -> dict
    manifest() -> list[dict]
    close() -> None
class ShardReader(root)
    read_shard(shard_id, *, timeout_s=None) -> dict      # 五值 + items
    read_all(*, timeout_s=None) -> dict                  # items + coverage + status + fallback_used
    coverage(*, timeout_s=None) -> dict
    is_confirmed_empty(result) -> bool
    close() -> None
```

## 3. 关键实现位置

| 语义 | 位置 |
|---|---|
| 常量 / 错误码 | `modules/模块14_崔判官系统/cui/core/sharding.py:27-32` |
| `ShardingError` | 同上 `:52` |
| 分片键 `hs:%02d`（sha256 前 32bit % S） | `:78` |
| fsync / 原子写 / 原子复制 | `:95` / `:113` / `:122` / `:127` |
| 真 schema 形状的手工校验（entry / manifest） | `:154` / `:215` |
| 当前 manifest → prev manifest 读回退 | `:265` |
| 行分组（anchor_id 校验、last-wins、unique/duplicates） | `:296` |
| `ShardedBaseline.build/start/wait/cancel/status/manifest/close` | `:365` / `:401` / `:422` / `:434` / `:439` / `:461` / `:474` |
| 构建主循环（逐片 pending→building→complete，原子发布） | `:555` |
| resume 代/水位/片数一致性 + 复用判定 | `:686` |
| 单片 DB 构建（`.tmp` → fsync → `os.replace`，批提交，cancel 早停） | `:775` |
| 旧代 DB 保留（`shard_NN.prev.db`） | `:828` |
| 每片 manifest / 全局 manifest 发布 | `:848` / `:856` |
| Reader 五值（`read_shard`） | `:892` |
| `read_all` / `coverage` / `is_confirmed_empty` | `:918` / `:1019` / `:1106` |
| 单片读（root_hash 校验、行数校验、payload 解码） | `:1143` |
| 旧代回退 DB 解析（`shard_NN.db` 校验失败 → `shard_NN.prev.db`） | `:1226` |

## 4. 测试输出（逐字）

### 4.1 本叶单元测试

命令（工作目录 `D:\eureka_agent`）：

```powershell
python -m pytest "D:\eureka_agent\modules\模块14_崔判官系统\tests\test_cui_sharding.py" -q --no-header -p no:cacheprovider
```

结果：

```text
..............                                                           [100%]
14 passed in 3.15s
```

覆盖：1e4 构建 `sum(rows)=N`/`unique=N`/`duplicates=0` + 每片/全局 manifest 真 schema 校验 + `root_hash == sha256(db bytes)`；resume 保留 complete（其余 DB `st_mtime_ns` 不变）并重建半片（缺 final DB + 残留 `.tmp`）；resume 不可恢复/片数不一致 → 新代且 `resume_used=False`；五值互不同形且 `definitions.readiness` 投影逐条通过；半片 not_ready → complete 后同一 reader ok；I-7（items==0 + partial 不判空 / complete+0 判空）；旧代回退（当前 manifest 写坏 → prev 成功，`fallback_used=True`）；双坏不返回空；`start/wait(timeout=0)/cancel`。

### 4.2 f38 既有回归（只读，未改既有文件）

```powershell
python -m pytest "...\tests\test_cui_core.py" "...\tests\test_cui_root.py" "...\tests\test_cui_adapters.py" "...\tests\test_cui_anti_disaster.py" -q --no-header -p no:cacheprovider
```

```text
.......................................... [ 40%]
.............................................................     [100%]
103 passed, 37 subtests passed in 15.26s
```

与组级契约期望一致（103 passed + 37 subtests）。

## 5. 实现口径（契约未逐字规定处的取舍，供 GL-A/Leaf-3 裁决）

1. **文件名不含 `hs:`**：Windows 文件名禁止 `:`，故 `shard_id="hs:00"` 映射为 `shard_00.db` / `shard_00.tmp` / `manifest_00.json`（取 `hs:` 后两位数字）。`shard_id` 字段本身严格为 `hs:%02d`。
2. **旧代回退的真实可读性**：在新代发布前把旧代 complete 片复制为 `shard_NN.prev.db`；reader 仅在 `fallback_used` 时先用当前 DB 校验 `root_hash`，不匹配才读 `.prev.db`。`manifest.json → manifest.prev.json` 只在**代变化**时复制一次（若每次发布都复制，prev 会被同代中间态覆盖，旧代回退点丢失）。
3. **`read_shard` 的 `ok` 携带 `items`**：任务 §2 明确要求 `read_shard` 返回 items；而冻结 `Readiness.ok` 变体是 `additionalProperties:false` 的 `{state,rows}`。本叶按任务返回 `{state,rows,items}`，并在测试中用「去掉 items 的投影」对真 schema 校验。**遗留张力**：若 Leaf-3 要求五值原样过 schema，需 GL-A 裁决（`items` 另置字段或放宽 schema）。
4. **`fallback_used` 不在 `read_shard` 五值内**：同为 `additionalProperties:false` 约束，回退标志放在 `read_all()/coverage()` 的 `fallback_used` 与 `ShardReader.last_fallback_used`，保持五值可过 schema。
5. **manifest 级故障的 `missing_shards` 哨兵**：全局 manifest 缺失/损坏时 `read_all` 的 `coverage.missing_shards=["manifest"]`（非空以表达 partial 原因；无片 id 可用）。
6. **`generation` 单调**：非 resume 重建时若请求代 ≤ 现存代，自动取 `现存代+1`（不静默覆盖同代）；resume 代/水位/片数任一不一致即新代重建、`resume_used=False`。
7. **`read_shard` 读校验**：complete 片校验 `root_hash`（sha256 of final DB bytes）与 manifest `rows` 计数；不一致 → `corrupt(evidence)`。complete 但无 final DB：有 `.tmp` → `not_ready(partial)`，无 `.tmp` → `corrupt`。
8. **cancel 半片**：仅留 `.tmp`，manifest 记 `partial`（rows 为已提交行数），`root_hash` 保持空哈希占位（不声明 complete）。

## 6. 已知残差 / 未跑项

1. **性能**：本叶 ad-hoc 手测（临时目录、非 F40、不进证据）——1e5 / 10 片 / batch 5000：`build=1.342s`、`read_all=0.461s`、DB 合计 33.67MB、进程 RSS ≈180.8MB（含 10 万行 dict 常驻）。满足 C-AD-17 的「1e5 ≤5s」量级，但**不作为闭合证据**；正式 `baseline_1e5.json` / `time_wall.json` 归 Leaf-2。
2. **构建期注入 <5× 空闲**：未跑（需双进程 reader + 结构性 gate；Leaf-2）。
3. **真子进程崩溃续跑**：未跑（本叶仅模拟半片；`os._exit` 中断归 Leaf-2）。
4. **红先证**：本叶测试为常规正/反断言（含 corrupt/failed/timeout/partial 反例路径），但未按 F40「RED 反事实必 AssertionError + GREEN」两跑制留证；归 Leaf-2/Leaf-3。
5. **未跑 1e6**：契约只要求 1e5；1e6 分级标注归 Leaf-2。
6. **未加锁/多写者**：reader 与 builder 假定不同进程/不同对象；同 DB 并发读写不在本叶范围（WP-07）。
7. **`.eureka`/`public`/`.anchors`/`.trae` 零写入**；未启动 dev/live、未重启核/桥、未 pip、未弹窗。
8. **自审不自证**：本文件为自建代码的作者自述，结论需 Leaf-3 独立复跑与反例核验后方可采信。

## 7. 改动文件清单（仅 3 个，均为允许写面）

- `modules/模块14_崔判官系统/cui/core/sharding.py`（新建）
- `modules/模块14_崔判官系统/tests/test_cui_sharding.py`（新建）
- `test_reports/f37/drift/anchor-discovery/impl/wp06/LEAF1_REPORT.md`（本文件）
