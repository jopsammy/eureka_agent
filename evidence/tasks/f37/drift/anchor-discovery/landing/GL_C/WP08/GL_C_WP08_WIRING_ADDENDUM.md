# GL-C · WP-08 增量契约（C-AD-14 产品接线 + GC/retention/fs + pack）

- 日期：2026-11-15
- 依据：人类裁决「C-AD-14 做产品接线再测；WP-09 pack on + WP-08 retention」；令牌已给（runtime C-AD-14/fs 区段、storage、tree/nodes、fs）。
- 变更档：`.trae/documents/20261115_模块14_CAD14产品接线.md`、`.trae/documents/20261115_模块14_WP08_GC保留fs退役_pack.md`
- 口径：`C_AD_14_METRIC_ALIGNMENT.md`（ratio=during/idle≤2.0；slice=单片预算 files≤20k/bytes≤64MiB/硬墙20s；preempt=触发→停 p95≤50ms；RSS<1GB）

## 1. 写面（本轮）

**允许写**：
- `cui/core/runtime.py`：**C-AD-14 区段**（reconcile 预算循环 + 抢占点）、**fs 单分支**（退役）；不改 WP-05 freshness / WP-07 锁 / 其它语义
- `cui/adapters/sqlite/storage.py`：`iter_oids_interruptible`（chunk 级 cancel + files/bytes 计量）+ GC `CUI-E-226` 修复（storage 侧）
- `cui/root/tree.py`、`cui/root/nodes.py`：pack 链 retention/compaction（保持 pack on、root/verify/f38/tree 契约、旧 reader v1–v4 兼容）
- `cui/adapters/fs/**`：fs 退役开关/只读/显式 reason
- `impl/wp08/**`（探针/证据）、`landing/GL_C/WP08/**`

**禁止写**：`public/**`、`cui/cbor.py`、`cui/api.py`、`cui/compat.py`（本轮不动）、HTM1（`u0_anchor_index.py` 等）、`.eureka/**`、`.anchors/**`、cherry、`.trae/rules/**`、`.trae/specs/**`、根 `AGENTS.md`、`current-note.md`。

## 2. C-AD-14 产品 API（冻结）

```python
# cui/core/runtime.py (C-AD-14 区段；不改既有 status/freshness/lock 语义)
CuiRuntime.reconcile_walk(
    *, cancel=None,                      # callable() -> bool 或 threading.Event
    slice_files=20000, slice_bytes=64*1024*1024, slice_wall_s=20.0,
    preempt_files=64, preempt_bytes=4*1024*1024, preempt_wall_s=1.0,
) -> dict
# 返回: {slices, files, bytes, wall_ms, preempted, stop_reason,
#        slice_walls_ms:[], slice_files:[], slice_bytes:[], preempt_checks, source}
```

```python
# cui/adapters/sqlite/storage.py
SqliteStorage.iter_oids_interruptible(*, cancel=None, chunk=256) -> Iterator[tuple[str,int]]
```

## 3. 本轮产品叶拓扑（串行，避免同文件冲突）

| 叶 | 文件 | 交付 |
|---|---|---|
| Leaf-1 | `runtime.py`(C-AD-14) + `storage.py`(中断迭代) | C-AD-14 reconcile 预算循环 + 抢占点 + storage 可中断；`impl/wp08/wiring/**` |
| Leaf-2（Leaf-1 后串行） | `storage.py`(GC) + `tree.py`/`nodes.py`(pack retention) + `fs/**` + `runtime.py`(fs 单分支) | GC `CUI-E-226` 端到端 + pack 链有界压缩 + fs 退役；`impl/wp08/pack_fs/**` |
| Leaf-3 | landing/impl 探针 | C-AD-14 产品四指标 + GC/retention/fs 探针；F40 |
| Leaf-4 | landing/impl 独立核验 | 独立 harness 复跑 + 代码事实 |

## 4. 不变量 / 红线

- 不改 WP-05 freshness 语义；不改 WP-07 单写者锁（`_writer_lock` / `BEGIN IMMEDIATE` 保留）。
- pack **保持 on**（默认）；root/verify/f38/tree 契约不破；旧 reader v1–v4 只读兼容登记。
- 若某改动必须触 `cui/api.py` / `cui/cbor.py` / `public/**` / HTM1 → **停手回报闸门包**，不越权。
- 1e4；不跑 1e6/dev/live；不重启核/桥；不 pip；代码级时间墙；不弹窗；F40；重活持锁。
- real full ratio 若 >2.0 → 如实记压力残差，不改门、不宣称 PASS。

## 5. 叶台账（task_id 由 GL-C 逐字捕获）

| 叶 | task_id | 状态 | 第二落点 |
|---|---|---|---|
| Leaf-1 C-AD-14 接线 | `ses_e1e4e0a19ffedFLvB0O5i56Zi2` | 已完成（reconcile_walk/iter_oids_interruptible；f38 103/37 绿） | `impl/wp08/wiring/LEAF1_REPORT.md` |
| Leaf-2 GC/pack/fs | `ses_e1e42d3f2ffeEcEWR4asGcJw4O` | 已完成（GC 红→绿；pack 13→1；fs 退役；f38 103/37） | `impl/wp08/pack_fs/LEAF2_REPORT.md` |
| Leaf-3 探针 | `ses_e1e2f3759ffeYgKcxxxvvUZpY5` | 已完成（F40 7/7；preempt p95 0.62ms；slice 1×10000） | `impl/wp08/probe/LEAF3_REPORT.md` |
| Leaf-4 独立核验 | `ses_e1e22e446ffedthiHUjPQQSLl3` | 已完成（代码事实 35/35；F40 13/13；ratio 定义敏感） | `impl/wp08/verify2/VERIFY_WP08.md` |
