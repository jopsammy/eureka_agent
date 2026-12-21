# f28 I4 · 实现叶证据（2026-11-05）

> 范围：能力语义 consumer 路径（模块3 生产者 → public schema → 模块0 消费者 → 桥端点）。
> 边界：未写 public/cherry/opencode/current-note/S5；未重启共享核/桥；未启 dev；未 git。
> 三值状态：**f28 I4 = 未闭合**（本叶实现/定向测试全绿；待独立核验、合流与其余 I4 残项另批）。

## 一、修改文件

| 文件 | 动作 | 关键位置 |
|---|---|---|
| `modules/模块3_控制面闸门/capability_semantics_projection.py` | 新增 | `build_projection` / `write_projection` / `check_projection` / `main` |
| `modules/模块3_控制面闸门/data/capability_semantics.projection.json` | 新增 artifact | 12 项 / `schemaVersion=1.0.0` / `semanticVersion=1.1.0` |
| `modules/模块3_控制面闸门/test_capability_semantics_projection.py` | 新增 | 生产值/schema/写盘/漂移/fail-closed/artifact 新鲜 |
| `modules/模块0_核适配层/u0_capability_semantics_consumer.py` | 新增 | `load_projection` / `validate_payload` / `get_projection`（mtime 缓存 + 深拷贝 + fail-closed） |
| `modules/模块0_核适配层/u0_http_bridge.py` | 修改 | L164-175：删除 `from 模块3... import capability_semantics`，委托 consumer；路由/handler 不变（L4093） |
| `modules/模块0_核适配层/test_f28_capability_semantics_consumer.py` | 重写 | 子进程无模块3导入 / 正反例 / 回路 / 缓存 / 真实 HTTP 200/12/1.0.0 / 红先证 |

## 二、红先证

1. **实现前（集合期红）**：`red_producer_collection.txt`、`red_consumer_collection.txt` —— 生产/消费模块尚不存在，测试收集即 `ModuleNotFoundError`（记录“红”起点）。
2. **套内反事实红**（`TestRedFirst`）：
   - `enforce_semantic_guards=False` 时 count=11 被接受（RED），开启守卫后被拒（GREEN）；
   - 同 id 不同文本在关守卫时被接受（RED），开守卫时以 `/capabilities/1/capability` 拒绝（GREEN）。
3. **漂移门禁红**：生产者测试把磁盘 `count` 改成 11，`check_projection` 抛 `AssertionError`；CLI `--check` 返回非零。

## 三、绿测结果

| 命令 | 结果 |
|---|---|
| `pytest modules/模块3_控制面闸门/test_capability_semantics_projection.py -q` | **7 passed** |
| `pytest modules/模块0_核适配层/test_f28_capability_semantics_consumer.py -q` | **23 passed** |
| `pytest modules/模块3_控制面闸门/test_capability_semantics.py test_capability_keys.py test_capability_semantics_projection.py -q` | **43 passed, 3 skipped** |
| `pytest modules/模块0_核适配层/test_f28_route_coverage.py test_u0_capability_exposure.py test_f28_capability_ledger.py test_f28_cross_layer_idempotency.py test_u0_bridge_f26_f28_routes.py -q` | **57 passed, 8 skipped, 32 subtests passed** |
| `pytest modules/模块0_核适配层/test_u0_http_bridge.py -q` | **72 passed** |
| `pytest modules/模块3_控制面闸门/test_undo_semantics_boundary.py -q` | **6 passed, 2 skipped** |
| `python modules/模块3_控制面闸门/capability_semantics_projection.py --out ... --check` | `OK capability semantics projection is fresh` |

关键断言：
- 子进程 fresh interpreter 导入 `u0_http_bridge` 后 `模块3_控制面闸门.capability_semantics not in sys.modules`；
- 真实 HTTP `GET /api/capability/semantics` → 200 / `count=12` / `schemaVersion=1.0.0` / `semanticVersion=1.1.0`；
- 端点每次返回深拷贝，调用方改返回值不污染缓存。

## 四、残余 / 未完成

- I4 仅闭合“能力语义”这一条 `模块0 → 模块3` 路径；`u0_capability_ledger → capability_keys`、`u0_governance_consumer → module3` 等其它跨模块 import 不在本叶范围，**未冒充闭合**。
- 未执行独立核验/GN-004、未合流、未重启共享桥 8770；生产面生效仍需协同窗口。
- 因此本叶只登记为“实现与定向回归完成”，**f28 I4 状态 = 未闭合**。
