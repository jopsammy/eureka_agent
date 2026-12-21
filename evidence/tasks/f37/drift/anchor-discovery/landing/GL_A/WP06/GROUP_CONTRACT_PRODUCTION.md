# WP-06 production wiring（人类裁决：生产接线必须做）

- 日期：2026-11-16
- 性质：在 `cui/core/sharding.py` 冻结 API 之上，增加 **CUI runtime 生产入口**；不改变 sharding 的 manifest/五值语义。
- 消费者：CUI runtime 调用方 / HTM1 reader（只消费 `read_sharded_entries`/`ShardReader` 契约；本轮不改 HTM1 代码）。
- 写面：`cui/core/sharding.py`、`cui/core/runtime.py`、`landing/GL_A/WP06/**`、变更档 `20261116_模块14_WP06_生产接线.md`。

## 1. 生产 API（`WorkspaceRuntime`）

```python
class WorkspaceRuntime:
    @property
    def sharded_reader(self) -> ShardReader           # actual reader view
    def start_sharded_baseline(self, rows=None, *, background=True, resume=False,
                               generation=None, input_watermark=None) -> dict
    def read_sharded_entries(self, prefix: str | None = None) -> dict
    def sharding_status(self) -> dict
    @property
    def sharding_root(self) -> str
```

- `sharding_root = <host.workspace_root()>/.cui/shards`（workspace 隔离；不写 public/storage/tree）。
- `start_sharded_baseline(rows=None)`：
  - `rows=None` 时从当前 checkpoint 的 `tree.entries(root)` 构造行；
  - 行：`anchor_id = path`（若匹配 `^[A-Za-z0-9][A-Za-z0-9._:/-]*$`），否则 `cui:<sha256(path)[:32]>`；`path` 保留原路径；`body_hash` 取 entry content_oid/hash，缺省 `sha256(path)`；payload 保留 `path/content_oid/size/body_hash`；
  - `input_watermark = {q_event: seq, q_write: seq}`；`generation = seq or 1`；
  - `background=True` 调 `ShardedBaseline.start`，否则 `build`；`resume=True` 支持崩溃后复用 complete 片；
  - 返回 `ShardedBaseline.status()`；无 checkpoint root → `{"status":"not_ready","reason":"no_checkpoint"}`；
  - 先取消/关闭旧 builder；thread-safe；read_only runtime 不启动构建。
- `read_sharded_entries(prefix=None)`（HTM1 reader 的实际调用点）：
  - 若尚未启动，先按当前 checkpoint 启动后台 `resume=True`（惰性冷启动）；
  - 用 `ShardReader.read_all()` 返回 `{status, items, coverage, fallback_used}`；`prefix` 过滤 `path`；
  - **不 fallback 到 tree**：未完成片返回 `not_ready`/`partial`，半片/超时/损坏按五值；只有全部 complete + items==0 才是确认空；
  - 无 checkpoint → `status=not_ready, reason=no_checkpoint`，不得返回空当真。
- `sharded_reader`：返回绑定 `sharding_root` 的 `ShardReader`（实际消费者入口）。
- `sharding_status`：builder status + reader coverage；未启动返回 `not_ready`。

## 2. 调用点与生命周期

- 生产 reader：`runtime.read_sharded_entries()` / `runtime.sharded_reader`（HTM1 消费）。
- 冷启动：首次 reader 调用惰性启动后台构建；`resume=True` 从 `manifest.json` 复用 complete 片。
- `close()`：取消/关闭 sharding builder 与 reader；不得遗留线程/句柄。
- `attach()` 不自动构建（避免 f38 正常路径额外负载）；生产冷启动由实际 reader 触发。
- 显式运维入口：`start_sharded_baseline(..., background=False)` 可同步重建/复跑。
- `checkpoint()` 不改变 sharding 语义；新快照由调用方/后续 reader 刷新（resume 按 generation/watermark）。

## 3. 验收

| 判据 | 门槛 |
|---|---|
| 生产路径实际走 sharding | `read_sharded_entries()` 启动 builder、返回 coverage/五值；禁止仅模块单测 |
| 1e5 baseline | `start_sharded_baseline(rows, background=False)` ≤5s（1e4/1e5；不跑 1e6） |
| resume | 中断后 `resume=True`，final==unique==N、dup=0、complete 片复用 |
| reader not_ready | 半片 ≠ complete；timeout ≠ empty；items==0+partial 不判空 |
| f38 | 103 passed + 37 subtests |
| 红先证 | 未启动/半片/坏 manifest/winner 必红 |
| 证据 | `landing/GL_A/WP06/production/**` + F40 九件套 |

## 4. 边界

- 不改 `public/**`、`storage.py`、`tree.py/nodes.py/cbor.py`、HTM1、`.trae/**`、`current-note.md`。
- 不跑 1e6/dev/live；不重启核/桥；不 pip。

## 5. 实测 / 证据（2026-11-16）

- F40 canonical `20261116T070233Z_26004`：生产 lazy 1e4 0.477s / 10000 items；1e5 **1.729771s ≤5s**；resume **0.506396s**、final=unique=100000、10/10 root/mtime 复用；half `hs:03=partial` → `not_ready/partial`、items=90000、无 fallback；f38 **103/37**。
- 独立核验 `ses_e1cd9db1effexLkyDiS9R36N7o` run `20261116T065941Z_26868`：PASS；1e5 2.289s、lazy 0.579s、resume 0.612s、half 90000、f38 103/37。
- 证据：`production/evidence_20261116/f40_canonical_20261116T070232Z/**`、`PRODUCTION_RESULTS.md`、`probes/probe_wp06_production.py`。
- 变更档：`.trae/documents/20261116_模块14_WP06_生产接线.md`（叶报告另见 `PRODUCTION_IMPL_REPORT.md`）。
- 未闭合：GN-004 / 人类 `[V]` 未做；**WP-06 专属 MDLT（dev/live 边界）未做**（全局最小 MDLT 不等价）；1e6 未跑。
