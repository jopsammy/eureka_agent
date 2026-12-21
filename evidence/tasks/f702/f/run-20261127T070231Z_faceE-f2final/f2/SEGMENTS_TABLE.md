# F2 八段计时（kernel-recv 补插 ExecutionService.interrupt 后，child-stop 真驱动）

> run-scoped: `D:\eureka_agent\test_reports\f702\f\run-20261127T070231Z_faceE-f2final\f2`
> instance: dev-63 (EUREKA_ISOLATION=full; own kernel 23399 / bridge 8833 / HSG 8842; vite 5236 / cdp 9396 / api 23396)
> recipe: `f702_f2` v1.0.0；入口 `test_entry_adapter.py`（硬 manifest）；驱动 `stop_pilot_r17.py --mode child-stop`

## 一、本波修（additive-only）

- `modules/模块i_EurekaProkaryon/session/execution.py`：`ExecutionService.interrupt` 入口记录 `recv_epoch`，200/202 return 前调用 `_emit_kernel_recv_timing`，格式与 `router.py:interrupt` **逐字同格式**。
- `router.py:interrupt` 既有打点**未改动**（两路都覆盖）。shard stderr 被 `aep/pool.py` 排空 → 在测试隔离实例（truth_db 命中 `test_reports/instances/dev-`）额外追加 `kernel-data/kernel_recv_timing.log`；生产路径仅 stderr。

### s4 — harness=PASS / 8hop=PASS / D_total=284.9 / kernel_src=sink
- click=1795763409081.300 | main=1795763409094.000 | bridge=1795763409127.351 | kernel=1795763409129.792 | terminal=1795763409133.000 | store=1795763409230.400 | commit=1795763409334.900 | DOM=1795763409366.200
- spans: {"click->main": 12.7, "main->bridge": 33.351, "bridge->kernel": 2.441, "kernel->terminal": 3.208, "terminal->store": 97.4, "store->commit": 104.5, "commit->DOM": 31.3}
- **Σ_8hop=284.900  Σ−D=0.000  thr=20.000  monotonic=True → PASS**

### s8 — harness=UNDECIDABLE / 8hop=PASS / D_total=236.4 / kernel_src=sink
- click=1795763601924.700 | main=1795763601932.000 | bridge=1795763601950.310 | kernel=1795763601953.109 | terminal=1795763601957.000 | store=1795763602046.700 | commit=1795763602135.800 | DOM=1795763602161.100
- spans: {"click->main": 7.3, "main->bridge": 18.31, "bridge->kernel": 2.799, "kernel->terminal": 3.891, "terminal->store": 89.7, "store->commit": 89.1, "commit->DOM": 25.3}
- **Σ_8hop=236.400  Σ−D=0.000  thr=20.000  monotonic=True → PASS**

### s11 — harness=PASS / 8hop=PASS / D_total=428.6 / kernel_src=sink
- click=1795763812162.200 | main=1795763812173.000 | bridge=1795763812206.035 | kernel=1795763812208.830 | terminal=1795763812254.000 | store=1795763812467.900 | commit=1795763812558.700 | DOM=1795763812590.800
- spans: {"click->main": 10.8, "main->bridge": 33.035, "bridge->kernel": 2.795, "kernel->terminal": 45.17, "terminal->store": 213.9, "store->commit": 90.8, "commit->DOM": 32.1}
- **Σ_8hop=428.600  Σ−D=0.000  thr=21.430  monotonic=True → PASS**

### s12 — harness=PASS / 8hop=PASS / D_total=290.3 / kernel_src=sink
- click=1795763853217.700 | main=1795763853231.000 | bridge=1795763853257.482 | kernel=1795763853261.783 | terminal=1795763853270.000 | store=1795763853390.500 | commit=1795763853478.400 | DOM=1795763853508.000
- spans: {"click->main": 13.3, "main->bridge": 26.482, "bridge->kernel": 4.301, "kernel->terminal": 8.217, "terminal->store": 120.5, "store->commit": 87.9, "commit->DOM": 29.6}
- **Σ_8hop=290.300  Σ−D=0.000  thr=20.000  monotonic=True → PASS**
