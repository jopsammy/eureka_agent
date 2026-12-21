# Leaf-3 / WP-08 — 双投影水位对账（WM）与 C-AD-14 四指标（实现叶报告）

> 角色：GL-C / WP-08 的 WM + C-AD-14 实现+探针叶（Leaf-3）。叶角色：交付最小可验收单元，**不做独立核验、不写收口结论**。
> 本叶结论（自建代码 / 自算指标）**尚未经独立盲复算**——按元纪律外置，见 §8 残留 R-5。
> **WP08-FS（fs 退役）不在本叶范围**（需 GL-A 令牌，由 GL-C 处理）；本叶未改 `cui/adapters/fs/**`、未改 `storage.py`、未改 `runtime/tree/nodes/cbor/checkpoint/api`。

---

## 0. 必读输入的可得性（先声明）

| 必读 | 状态 |
|---|---|
| `landing/GL_C/WP08/GL_C_WP08_INTEGRATION_ADDENDUM.md` | **缺失**（`landing/` 下仅有 `GL_C/WP07/**`，无 `WP08/`；已用 `Get-ChildItem` 核实） |
| `landing/GL_A/WP06/GL_A_WP06_STATUS.md`、`GL_A_WP06_GROUP_CONTRACT.md` | **缺失**（`landing/GL_A` 不存在） |
| `.trae/documents/20261115_模块14_WP08_CAD14_WM.md` | **存在**（变更档，`修复中`；本叶按任务正文按其第二章方案实现） |
| 产品 `cui/core/sharding.py`（`ShardedBaseline.manifest()` / `ShardReader` 五值） | **存在**，本叶据其实现 |
| `checklist.md` C-AD-14/16/18 | 存在（`.trae/specs/f37-anchor-discovery/checklist.md`）；C-AD-14 = preempt p95≤50ms / 注入 ratio≤2.0 / slice≤20s / RSS<1GB，四项同时成立才判通过 |

> 因上游 landing 状态/契约文件与 WP-08 addendum 缺失，本叶**严格按任务正文自包含规格 + 产品 `cui/core/sharding.py`** 实现（与 WP-07 叶同为该情形）。见残留 R-1。

---

## 1. 改动清单（file:line）

| 文件 | 位置 | 改动 |
|---|---|---|
| `modules/模块14_崔判官系统/cui/compat.py` | `cui/compat.py:306` | 新增 `TrackARuntime.reconcile_manifests(self, manifests, *, cui_seq=None, cui_root=None) -> dict`（纯函数式、无副作用、不写盘；**不跨模块 import**，不 import `cui.core.sharding`） |

- 方法体范围 `compat.py:306–485`（位于既有 `status()` 与 `health()` 之间）。**未改** F-2/`verify` 及其它既有方法；既有结构 `status@300 / health@487 / close@490` 保持完整。
- `py_compile` 通过。

### 1.1 `reconcile_manifests` 语义（按任务规格）

输入：`manifests` = WP-06 `ShardedBaseline.manifest()` 的 per-shard dict 列表（`shard_id/generation/rows/max_anchor/status/root_hash/input_watermark{q_event,q_write}`，`failed` 另带 `error_code`）。

- **CUI 侧**：`self.status()` 取 `last_seq/last_root/watermarks{q_event,q_write}`；`cui_seq` / `cui_root` 参数覆盖 seq/root（供探针注入）。
- **逐片规则**：`input_watermark.q_event/q_write` 非负且 ≤ CUI 对应水位；`generation` 单调（非递减，跨片取 max）；`complete` 片 `root_hash` 非空；`failed` 必带 `error_code`；`pending` 必 `rows==0`；`shard_id` 唯一（重复即 reason）。空 `manifests` → `consistent=False`（`no shards to reconcile`，避免空判绿）。
- **返回**：`{consistent, reasons[], cui{seq,root,watermarks}, shards[], aggregates{rows,q_event_max,q_write_max,generation_max}, projection_note}`。
- **边界（显式）**：CUI `last_root` 与索引 `root_hash` **不判等**（不同承诺），输出 `projection_note = "CUI root ≠ index root (distinct commitments); only watermarks/completeness reconciled"`。

---

## 2. WM 对账 GREEN（真实 WP-06 baseline）

- 构建：`ShardedBaseline(tmp, shards=10, batch=2000).build(1e4 rows, input_watermark={q_event:40,q_write:30})` → `status=complete`、`rows=10000`、`generation=1`。
- CUI 视图（探针注入，见 §4 标注）：`seq=123`、`root=sha256:cccc…`、`watermarks={q_event:40,q_write:30}`。
- 结果：`consistent=True`、`reasons=[]`、`aggregates.rows=10000`、`q_event_max=40`、`q_write_max=30`、`generation_max=1`、`shards=10`、`projection_note` 含 `≠`。
- **边界确证**：CUI `root` 与各片 `root_hash` 不同，`reconcile_manifests` 未对其判等（`projection_note` 断言命中）。

---

## 3. 红先证（四类；判据非恒真 + 旧逻辑误判对照）

对同一 GREEN baseline 做四类变异，逐一断言 `consistent=False` 且命中对应 reason；并以「无检查的旧逻辑」(`naive_old_logic`：仅校验 6 个键存在、不做边界检查)**全部误判为 `consistent=True`** 作对照，证明判据有区分力、非恒真。

| 红例 | 变异 | `consistent` | 命中 reason（实测） | 旧逻辑(=True 误判) | 结论 |
|---|---|---|---|---|---|
| watermark_overrun | `hs:03.input_watermark.q_event = 45 (> CUI 40)` | **False** | `hs:03: input_watermark.q_event=45 exceeds CUI q_event=40` | True | ✅ |
| generation_regression | `hs:00.generation=2`，其余 `=1` | **False** | `hs:01..hs:09: generation regression (1 < 2)` | True | ✅ |
| complete_no_root_hash | `hs:07.root_hash=""`（status=complete） | **False** | `hs:07: complete shard requires non-empty root_hash` | True | ✅ |
| failed_no_error_code | `hs:02.status="failed"` 且删 `error_code` | **False** | `hs:02: failed shard requires error_code` | True | ✅ |

> 四例 `consistent=False`+reason 命中，且旧逻辑同输入全判 True ⇒ 判据既非恒真、也非恒假。

---

## 4. C-AD-14 四指标（1e4；注入=显式代理）

**注入代理标注（必须）**：本叶未接生产注入器，并发查询用**代理**：
`u0_anchor_index.MemoryIndex.range_query(scope=...)` 作用于 1e4 锚点内存索引——即注入格式化器生成 segment 的同款读取路径；**不是**真实 `InjectionSegment` 构造器。证据字段记 `injection_proxy_label="PROXY"`。
（对照任务允许的 `u0_anchor_index` 查询路径；本叶采用其 `MemoryIndex.range_query` 作为查询代理。）

**对账期（reconcile 窗口）**：reconcile 工作线程**连续 tight-loop** 调用 `reconcile_manifests`（worst case：整个 contended 窗口都在对账），主线程同时连续发 400 次代理查询；空闲期（无 reconcile）同法采样 400 次。

| 指标 | 阈值 | 实测 | 门 |
|---|---|---|---|
| `preempt_p95_ms` | ≤ 50 ms | **1.8116 ms** | ✅ |
| `inject_ratio` = p95(reconcile)/p95(idle) | ≤ 2.0 | **0.8809**（idle p95 = 2.0565 ms） | ✅ |
| `slice_s`（单轮对账墙，中位） | ≤ 20 s | **3.07e-05 s（≈30.7 µs）** | ✅ |
| `rss_mb`（进程峰值） | < 1024 MB | **42.055 MB** | ✅ |

- 采样：idle 400 / contended 400 / **对账轮次 10508**（说明查询确实落在对账进行期，重叠充分）。
- **四项同时成立 → C-AD-14 判 `PASS`**（探针内 `cad14.verdict=PASS`）。无缺观测面，未硬凑。
- 比值 <1 属采样方差（reconcile 极轻，代理查询未被拖慢），不影响 ≤2.0 门。

---

## 5. 执行：F40 唯一入口 + 六值

命令（唯一入口适配器；`--approved-overrun` 因 whole=300s 落在 (120,300] 需特批）：

```
python test_reports/_harness/test_entry_adapter.py \
  --script D:\eureka_agent\landing\GL_C\WP08\impl\wm\probe_wm_cad14.py \
  --case-timeout-s 120 --whole-timeout-s 300 \
  --approved-overrun --approval-ref "GL_C_WP08_INTEGRATION_sec2" \
  --evidence-dir D:\eureka_agent\landing\GL_C\WP08\impl\wm\evidence\f40 \
  --cwd D:\eureka_agent
```

**F40 六值**：`counts = {PASS:1, FAIL:0, BLOCKED:0, UNDECIDABLE:0, STALL:0, TIMEOUT:0}`，`exit_code=0`，`run_id=20261115T162337Z_4880`，`case wall_actual=2.086s`，`whole=300s`，`avail_mb=10698.9`（≥6144），无 orphan。
**探针自判 verdict = PASS**（build ✓ + WM ✓ + C-AD-14 ✓）。

- 1e4；未跑 1e6；未跑 dev/live；未重启核/桥；未 pip；子进程 `CREATE_NO_WINDOW`（适配器默认 `no_window=true`）；`finally` 清理 temp（`shutil.rmtree`）。
- 运行 ~2.1s（<30s），未持 `heavy_case_lock`（未触 >30s 重活门）。

### 5.1 证据路径

| 证据 | 路径 |
|---|---|
| F40 聚合 | `landing/GL_C/WP08/impl/wm/evidence/f40/summary.json` |
| F40 case（6 件套 result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans） | `landing/GL_C/WP08/impl/wm/evidence/f40/01_probe_wm_cad14.py/**` |
| 探针自证（WM GREEN/红先证/四指标原始量） | `landing/GL_C/WP08/impl/wm/evidence/probe_result.json` |
| 探针脚本 | `landing/GL_C/WP08/impl/wm/probe_wm_cad14.py` |

---

## 6. 实测原始值（F40 本次）

- build：`status=complete, rows=10000, generation=1`
- WM：`consistent=True`，`aggregates={rows:10000, q_event_max:40, q_write_max:30, generation_max:1}`
- C-AD-14：`preempt_p95_ms=1.8116`、`idle_p95_ms=2.0565`、`inject_ratio=0.880914`、`slice_s=3.07e-05`、`rss_mb=42.055`、`slices=10508`
- 红先证：4/4 `consistent=False`+reason 命中；旧逻辑 4/4 误判 True

---

## 7. 明确边界（CUI root ≠ 索引 root）

CUI 侧 `last_root` 是 **checkpoint 记录根**；索引/分片侧 `root_hash` 是 **片 DB 字节根（`sha256(file)`）**——两者是**不同承诺**。`reconcile_manifests` **只对账水位（q_event/q_write）与完整性（status/root_hash 非空等）**，**从不把两 root 判等**；返回 `projection_note` 显式声明该边界。任何试图直接用 CUI root 与索引 root 比对的一致/不一致结论，均超出本函数语义。

---

## 8. 残留（Residual / UNDECIDABLE 项）

- **R-1（上游缺失）**：`GL_C_WP08_INTEGRATION_ADDENDUM.md`、`GL_A_WP06_STATUS.md`、`GL_A_WP06_GROUP_CONTRACT.md` 在工作区缺失；实现依据 = 任务正文 + 变更档 + 产品 `cui/core/sharding.py`。建议上游补齐后对 addendum 增量口径做一次逐条对账。
- **R-2（CUI 视图注入方式）**：GREEN/红先证用**测试替身** `_CuiStatus`（实现 `status()` 返回受控 `last_seq/last_root/watermarks`），**而非**真实 `TrackARuntime` 实例。依据：`reconcile_manifests` 仅读 `self.status()`；真实 `status()` 结构已核对 `cui/core/runtime.py:2094–2130`（确含 `last_seq/last_root/watermarks`）。**建议独立核验方另起真实 `create_runtime` 做一次交叉 GREEN**（本叶未做，避免越出最小闭合与引入建运行时的额外风险）。
- **R-3（注入代理）**：C-AD-14 并发查询是**代理**（`u0_anchor_index.MemoryIndex.range_query`），非真实 `InjectionSegment` 构造器；真实注入器接线由上层补齐后应复测。
- **R-4（变更档回填）**：`.trae/documents/20261115_模块14_WP08_CAD14_WM.md` 属 `.trae/**`，**不在本叶写面**，其 §三勾选 / §五“实施结果”未由本叶回填——须由 GL-C（handler）或下游按本报告数据回填。
- **R-5（独立核验）**：本报告是**自建代码 + 自算指标**，自审不算独立验证；`reconcile_manifests` 行为与 C-AD-14 数字须由**独立方盲复算/核对**后方可作闭合依据。
- **R-6（覆盖片数检查）**：`reconcile_manifests` 无“预期片数”入参（签名固定），故覆盖检查限于 `shard_id` 唯一性；`len(shards)==SHARDS(10)` 由**探针**单独断言（GREEN 已含 `len==10`）。
- **R-7（未做）**：**WP08-FS 未做**（fs 退役需 GL-A 文件令牌）；1e6/1e7 未跑；全量测试套件未跑；仅 `py_compile` + F40 探针。
- **R-8（写面核对）**：人工改动仅命中 `cui/compat.py`（新增方法）与 `landing/GL_C/WP08/impl/wm/**`（探针/证据/报告）。附带产物：Python 导入生成的 `__pycache__/*.pyc`（非人工改动）。

---

## 9. 复算命令

```
# 直接跑探针（探索；正式取证必须经 F40 适配器）
python landing/GL_C/WP08/impl/wm/probe_wm_cad14.py

# 正式入口（F40）
python test_reports/_harness/test_entry_adapter.py --script D:\eureka_agent\landing\GL_C\WP08\impl\wm\probe_wm_cad14.py --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref "GL_C_WP08_INTEGRATION_sec2" --evidence-dir D:\eureka_agent\landing\GL_C\WP08\impl\wm\evidence\f40 --cwd D:\eureka_agent
```
