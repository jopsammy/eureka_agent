# GL-A · WP-06（冷启动分片）组级契约与冻结基线

- 日期：2026-11-15（W5）
- 角色：GL-A 组级 lead（子代理承载）
- 性质：组级契约 / 冻结基线，不是闭合声明，不产生 PASS
- 上游：`.trae/specs/f37-anchor-discovery/{spec.md §13.2.5/§13.3.7 D6, topology.md §10.4, tasks.md §2 WP-06, checklist.md C-AD-7/10/17}`、`gap/GAP_REPORT.md §2.8/§3.2 GAP-C2/C3`、`gap/wp7_cold/findings.md`
- 只读契约：`public/schema/anchor/shard_manifest.schema.json`（v1.0.0）、`public/schema/anchor/injection_segment.schema.json`（v1.0.0）
- 定位：把 WP7 的冷启动原型产品化到 CUI 基线层——**per-shard ShardManifest + 后台构建 + 断点续跑 + reader `not_ready` 五值**；HTM1 仅作为 reader 契约消费方，不改 WP-03 索引存储。

## 1. 边界

| 项 | 内容 |
|---|---|
| 组级交付物 | ①本契约 ②变更档 ③产品代码 `cui/core/sharding.py` ④组级包（探针/证据/残差）⑤独立核验结论 |
| 消费者 | GL-A 主线程、LAND-VERIFY / GN-004、后续 HTM1 注入接入 |
| 允许写 | `modules/模块14_崔判官系统/cui/core/sharding.py`（新建）、`modules/模块14_崔判官系统/tests/test_cui_sharding.py`（新建）、`impl/wp06/**`、`landing/GL_A/WP06/**`、`.trae/documents/20261115_模块14_WP06_冷启动分片.md` |
| 禁止写 | `public/**`、`.anchors/**`、`.eureka/**`、`cui/core/checkpoint.py`、`cui/root/tree.py`、`u0_anchor_index.py`、`u0_injection_formatter.py`、`storage.py`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、兄弟 WP 证据 |
| 通道 B | `BLOCKED(no_dev_live_boundary)`；本 WP 不使用 dev/live |

## 2. 冻结产品 API（`cui/core/sharding.py`）

```python
SHARDING_VERSION = "1.0.0"
DEFAULT_SHARDS = 10
DEFAULT_BATCH = 5000
MANIFEST_E_FAILED = "CUI-E-920"
MANIFEST_E_TIMEOUT = "CUI-E-921"
MANIFEST_E_CORRUPT = "CUI-E-922"

class ShardingError(Exception): code: str

class ShardedBaseline:
    def __init__(self, root, *, shards: int = DEFAULT_SHARDS,
                 batch: int = DEFAULT_BATCH) -> None
    def build(self, rows: Iterable[Mapping[str, Any]], *,
              generation: int | None = None,
              input_watermark: Mapping[str, int] | None = None,
              resume: bool = False) -> dict
    def start(self, rows, **kwargs) -> dict          # background thread
    def wait(self, timeout: float | None = None) -> dict
    def cancel(self) -> None
    def status(self) -> dict
    def manifest(self) -> list[dict]
    def close(self) -> None

class ShardReader:
    def __init__(self, root) -> None
    # additive（v1.0.0 内向后兼容）：with_items 默认 False = 严格五值 {state,rows}
    def read_shard(self, shard_id: str, *, timeout_s: float | None = None,
                   with_items: bool = False) -> dict
    def read_all(self, *, timeout_s: float | None = None) -> dict
    def coverage(self, *, timeout_s: float | None = None) -> dict
    def is_confirmed_empty(self, result: Mapping[str, Any]) -> bool
    def close(self) -> None
```

> **additive 参数登记（O-2，2026-11-15）**：`read_shard` 的 keyword-only `with_items: bool = False` 为 **additive** 参数，**不改变冻结五值消费面**——默认返回严格 `{state, rows}`（`ok` 分支合规 `definitions.readiness`，无 `items`）；`with_items=True` 时 `ok` 返回 `{state, rows, items}`，**该形状不是 Readiness schema 形状**（`additionalProperties:false` 会拒绝），仅供调用方显式取 items。冻结五值消费方（含 HTM1）一律按默认口径消费；`items` 仅通过 `read_all()` 或**显式 opt-in** `with_items=True` 获取。

## 3. 语义冻结

1. **分片**：`shard_id = "hs:%02d" % (int(sha256(anchor_id.encode("utf-8")).hexdigest()[:8], 16) % S)`；S 默认 10；1e5 使用 10 片。
2. **行**：至少含 `anchor_id`（非空、`^[A-Za-z0-9][A-Za-z0-9._:/-]*$`）；落 `rows(anchor_id TEXT PRIMARY KEY, path TEXT, body_hash TEXT, payload TEXT)`；`payload` 为原 row 的规范 JSON；同片同 `anchor_id` last-wins；跨片由哈希保证唯一。
3. **manifest**：每片一条，字段严格为 `shard_id/generation/rows/max_anchor/status/root_hash/input_watermark`；`status ∈ pending|building|partial|complete|failed`；`failed` 必带 `error_code`；`pending` 必须 `rows=0, max_anchor=null`；`root_hash = "sha256:"+sha256(shard db bytes)`；`input_watermark={q_event,q_write}` 非负整数；每条用真实 schema 校验（探针/测试侧，产品侧手动字段校验 + 探针真 schema 双向）。
4. **publish**：shard DB 先写 `<shard>.db.tmp` → flush+fsync → `os.replace` 到 `<shard>.db`；再写 `manifest_<sid>.json.tmp` → fsync → `os.replace`；全局 `manifest.json.tmp` → fsync → `os.replace`。发布前复制当前 `manifest.json` 到 `manifest.prev.json`（旧代只读回退）。半片只有 `.tmp`，不出现 final DB，manifest 不 `complete`。
5. **resume**：`resume=True` 时读取 `manifest.json`；仅当 `generation`、`input_watermark`、`shards` 与本次一致才复用 `complete` 片；`pending|building|partial|failed` 片整片重建；`complete` 片保留。终态 `rows == unique == N`，`duplicates == 0`；不可恢复时（manifest 缺失/损坏/代不一致）显式新代重建，不静默续跑。
6. **后台**：`start()` 启一个 daemon 线程，逐片构建并原子发布；`wait()` 超时返回 `timeout` 状态并保留 partial 证据，不把超时写成完成；`cancel()` 置停止标志。构建期 reader 只读已完成片，未完成片显式 `not_ready`。
7. **reader 五值**（逐片）：`{"state":"ok","rows":n}` / `{"state":"not_ready","reason":"partial|pending|building|missing_manifest|no_checkpoint","shard_id":...}` / `{"state":"timeout"}` / `{"state":"failed","error_code":"CUI-E-9xx"}` / `{"state":"corrupt","evidence":[...]}`；五分支互不同形，`additionalProperties` 收紧由契约 schema 保证。
8. **I-7 联合判定**：`read_all()` 返回 `items` + `coverage{state,missing_shards,not_ready_count,timeout_count,complete_shard_count}`；`items==0` 且 `not_ready_count>0 || timeout_count>0` 时 `state="partial"`，`is_confirmed_empty=False`；只有全部 `complete` 且 `items==0` 才是 `ok(rows=0)` 确认空。`failed/corrupt` 片计入 `missing_shards` 且不参与；`timeout` 计入 `timeout_count`。
9. **旧代回退**：`read_shard` 读当前 `manifest.json`；若当前全局 manifest 缺失/损坏，读 `manifest.prev.json`（旧代只读），返回行仍按旧代；若两者皆坏 → `corrupt`（evidence 非空）或 `failed`，不得返回空当真。
10. **构建期注入**：reader 查询已完成片；未完成片 `not_ready`；构建期 p95 / 空闲 p95 < 5×；1e5 基线构建 ≤5s。
11. **items 取用口径（O-2，additive）**：`read_shard(shard_id, *, timeout_s=None, with_items: bool=False)`——**默认严格五值**（`ok` 仅 `{state,rows}`）；`with_items=True` 时 `ok` 为 `{state,rows,items}`（**非 Readiness schema 形状**，不得当作冻结五值消费）；`items` 仅通过 `read_all` 或显式 opt-in 取用。该参数为 additive，不改变冻结五值消费面。

## 4. 验收（C-AD-7/10/17）

| 判据 | 证据 |
|---|---|
| C-AD-7 索引可删重建、重启 O(N)、`final==unique==N`、`dup=0` | `resume_final_unique.json` + 子进程 `os._exit` 中断/续跑 |
| C-AD-10 五值；半片≠完整；超时≠空；`items==0+partial` 不判空 | `not_ready_three_way.json`（half/timeout/complete）+ 真 schema 双向 |
| C-AD-17 1e5 baseline ≤5s（1e6 仅分层标注，不跑） | `baseline_1e5.json` + `time_wall.json`；三跑 **1.53–1.78s**（Leaf-2 1.529614 / Leaf-3 1.651203 / GN-004 audit 1.780632，均 ≤5s） |
| 构建期注入 <5× 空闲 | `build_injection.json` |
| 1e4 真实/合成不回归 | `baseline_1e4.json` |
| 发布纪律/旧代回退/半片 | `publish_faults.json` |

## 5. 叶与拓扑

- Leaf-1（general）：产品 `sharding.py` + 单元测试；只写允许面；产出 `impl/wp06/LEAF1_REPORT.md`。
- Leaf-2（general）：F40 探针 + fixture + 红先证 + 九件套/制品；只写 `impl/wp06/**`；产出 `LEAF2_REPORT.md`。
- Leaf-3（general，独立核验）：只写 `impl/wp06/verify/**`；独立复跑 + 数字复算 + 反例；产出 `VERIFY_WP06.md`。
- 拓扑：Leaf-1 → Leaf-2 → Leaf-3 串行（避免自证）；1e5 性能 case 串行；不并行重性能。

### 5.1 子代理台账

| 阶段 | subagent_type | actual_agent_id | 第二落点 | 状态 |
|---|---|---|---|---|
| Leaf-1 产品实现 | general | `ses_e20472d44ffevubTTr25w98VZ3` | `impl/wp06/LEAF1_REPORT.md` | 已完成（待独立核验） |
| Leaf-2 探针/证据 | general | `ses_e203fe846ffexKbGk0oCqgStLC` | `impl/wp06/LEAF2_REPORT.md` | 已完成（复验 PASS；待独立核验） |
| Leaf-3 独立核验 | general | `ses_e203155e3ffeknl9ASr50HejrC` | `impl/wp06/verify/VERIFY_WP06.md` | 已完成（59/59 PASS；两条 P1 closed） |
- 时间墙：case ≤120s、whole ≤300s、step/stall 30s、RSS<1GB、avail≥6144MB、finally 精确清理；>300s 需人类授权。

## 6. 失败回退

- 半片：丢弃未发布代，保留 complete 片；新代重建残留。
- resume 不可用：显式同步重建（标注 `resume_unavailable`），不得假装续跑。
- 性能超门：保留 partial 证据，报红，不删组级包；不得放宽判据。

## 7. 生产接线（2026-11-16）

- `cui/core/runtime.py` `WorkspaceRuntime` 已接 sharding 生产入口：`sharding_root` / `start_sharded_baseline` / `sharded_reader` / `sharding_status` / `read_sharded_entries`；契约 `GROUP_CONTRACT_PRODUCTION.md`。
- 实际 reader 调用点 = `read_sharded_entries()`（HTM1 消费入口）；首调惰性 `resume=True`，不 fallback tree；`close()` 清理。
- F40 canonical `20261116T070233Z_26004`：生产 lazy 1e4 0.477s/10000；1e5 **1.729771s ≤5s**；resume 0.506s、final=unique=100000、10/10 复用；half 90000 `not_ready/partial`；f38 **103/37**。
- 独立核验 `ses_e1cd9db1effexLkyDiS9R36N7o` PASS（run `20261116T065941Z_26868`）。
- 证据：`PRODUCTION_RESULTS.md`、`production/evidence_20261116/**`、`probes/probe_wp06_production.py`；变更档 `.trae/documents/20261116_模块14_WP06_生产接线.md`。
- 未闭合：GN-004 / 人类 `[V]` 未做；**WP-06 专属 MDLT（dev/live）未做**（全局最小 MDLT 不等价）；1e6 未跑。
