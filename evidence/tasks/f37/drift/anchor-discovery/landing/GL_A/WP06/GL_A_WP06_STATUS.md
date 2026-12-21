# GL-A · WP-06 状态（2026-11-16 生产接线）

- 状态：**产品接线 + 1e4/1e5 生产证据 + f38 + 独立核验完成；未闭合（待 GN-004 / 人类 `[V]`）**
- 产品：`cui/core/sharding.py`（既有冻结模块，语义未改）+ `cui/core/runtime.py`（`WorkspaceRuntime` 单点接线）
- 生产 API：`sharding_root` / `start_sharded_baseline(...)` / `sharded_reader` / `sharding_status()` / `read_sharded_entries(prefix=None)`
- 实际调用点：`read_sharded_entries()`（HTM1 reader 消费入口）惰性启动 `resume=True` 后台构建；**不 fallback tree**
- 契约：`GL_A_WP06_GROUP_CONTRACT.md` + `GROUP_CONTRACT_PRODUCTION.md`
- 变更档：`.trae/documents/20261116_模块14_WP06_生产接线.md`
- 组包：`landing/GL_A/WP06/PRODUCTION_RESULTS.md`、`PRODUCTION_IMPL_REPORT.md`、`production/**`

## 生产验收

| 判据 | 结果 |
|---|---|
| 生产路径实际走 sharding | reader 前 `not_started` → 首调 `not_ready` + builder `building` → 0.477s `ok`，items=10000，coverage complete，`fallback_used=false` |
| 1e5 baseline | **1.729771s ≤5s**；rows=unique=100000、dup=0、10/10 complete |
| resume | `resume_used=true`；final=unique=100000、dup=0；10/10 片 root_hash/db mtime 全等（0.506s） |
| reader not_ready | `hs:03=partial` → `not_ready/partial`，items=90000≠100000；恢复后 ok/100000；无 fallback tree |
| f38 | **103 passed + 37 subtests** |
| 生产 1e4 | 惰性 production reader 0.477s；items=10000 |
| F40 canonical | `20261116T070233Z_26004`（PASS=2/FAIL=0；heavy lock；whole 20.17s） |
| 独立核验 | `ses_e1cd9db1effexLkyDiS9R36N7o` run `20261116T065941Z_26868` PASS；1e5 2.289s、lazy 0.579s、resume 0.612s、half 90000、f38 103/37 |

## 既有 WP-06 机制判据（保持）

| 判据 | 结果 |
|---|---|
| C-AD-7 可删重建 / O(N) resume / final==unique==N / dup=0 | PASS（此前 3/3、9/9 复用；生产 resume 10/10 复用） |
| C-AD-10 五值 / 半片≠完整 / timeout≠空 | PASS（生产 half=90000 not_ready；I-7 双向） |
| C-AD-17 1e5 baseline ≤5s | PASS（生产 1.729771s） |
| 构建期注入 <5× 空闲 | PASS（既有 1.086–2.612；race 0/4） |
| 产品单测（sharding） | 16 passed（既有） |

## 叶 task_id

- 生产接线实现：`ses_e1cf576ccffeTu28i0pBD6q5um`
- 生产探针/证据：`ses_e1ce60a8cffeB6vHbtGyb32NE9`
- 独立核验：`ses_e1cd9db1effexLkyDiS9R36N7o`
- 既有 WP-06：Leaf-1 `ses_e20472d44ffevubTTr25w98VZ3`；Leaf-2 `ses_e203fe846ffexKbGk0oCqgStLC`；Leaf-3 `ses_e203155e3ffeknl9ASr50HejrC`

## 残差 / 未做

- **未跑 1e6/dev/live**；**WP-06 专属 MDLT 未跑**（全局最小 MDLT 已于 `mdlt/RUN_20261116T092540Z` PASS，属全局最小注入、**不等价于 WP-06 专属 MDLT**）；HTM1 真实调用方链路止于 `read_sharded_entries()` 出口（HTM1 源码未改，按硬边界）。
- 首调 `read_sharded_entries()` 可能先返回 `not_ready`（惰性后台构建未完成），消费方必须按五值轮询，不得当空。
- `sharding_status()` 会读全片 hash（较重）；`status()` 仅放轻量 `sharding_started`。
- `.cui/shards` 为 workspace 运行期产物；不写 public/storage/tree。
- 未做 GN-004 / LAND-VERIFY / 人类验收；**不得视为整体闭合**。

## 证据

- `landing/GL_A/WP06/production/evidence_20261116/f40_canonical_20261116T070232Z/**`（F40 九件套）
- `landing/GL_A/WP06/production/evidence_20261116/independent_verify_20261116T065926Z/**`
- `landing/GL_A/WP06/PRODUCTION_RESULTS.md`、`production/evidence_20261116/production_results.json`、`resume_final_unique.json`
- `probes/probe_wp06_production.py`
