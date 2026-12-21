# E0c · AEP（secondary_aep 独立门）

- 轮次：E0c ｜ 源：`run_e0c/{aep_fixed,aep_adaptive}/AEP.*.json` ｜ 状态：**`undecidable`（4/8 键不可判；通过项不劣化）**

## 1. 结果

| 键 | fixed | adaptive | 说明 |
|---|---|---|---|
| **AEP-1** 一 session 一 active executor | **PASS** | **PASS** | `max_active_per_session=1` |
| **AEP-2** 缩容不丢 session | **PASS** | **PASS** | `survivors=3/3` |
| **AEP-3** 无 split-brain | UNDECIDABLE | UNDECIDABLE | 需注入并发抢占 + write token（`EUREKA_PROKARYON_WRITE_TOKEN` 未暴露给探针） |
| **AEP-4** OOM 护栏 | **PASS** | **PASS** | `min≤n≤max`；越界请求 400 |
| **AEP-5** 迁移幂等 | **PASS** | **PASS** | 重放一致、`seq` 无空洞 |
| **aep_migration** | **PASS** | **PASS** | 同上 |
| **aep_scale_events** | UNDECIDABLE | UNDECIDABLE | `counters.scale_events_total` 在 `/healthz` 不可观测 |
| **aep_oom** | UNDECIDABLE | UNDECIDABLE | 未注入内存压力（前置缺失，非产品红） |
| **aep_split_brain** | UNDECIDABLE | UNDECIDABLE | 未注入并发抢占 |

`undecidable_keys = [AEP-3, aep_oom, aep_scale_events, aep_split_brain]`；`selfcheck` 全 OK → **覆盖缺口**，不是器械失败。

## 2. secondary_aep manifest
`run_e0c/threshold_manifest.secondary_aep.json`（由 `treatment_fixed` 派生）：
`aep_scale_events.relative_threshold=3`（fallback：`stream_events`，因 counter 不可观测）、`aep_migration.relative_threshold=5`、
`aep_oom/aep_split_brain.boolean_invariants=true`；时序断言 `fixed.end < manifest.mtime < adaptive.start` = **true**。

## 3. 回退纪律（AEP 失败 → fixed，不硬推）
- 若后续注入下 AEP-3/4/5 任一破 → **回退 `fixed` 池**、登记、不启动 F；**不得**以「adaptive 吞吐更高」为由忽略不变量。
- 本轮未触发回退（adaptive 未出现 thrash/OOM/split-brain 证据；但也**未被证明**）。

## 4. 缺口（AR 项）
① 探针需拿到 write token（或 gateway 暴露受控只读 lease 视图）；② `/healthz` 暴露 `scale_events_total`；③ 内存压力注入夹具；④ 并发抢占注入夹具（AEP-3/`aep_split_brain`）。
