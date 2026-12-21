# F2 八段计时（插桩点矫正后 child-stop 真驱动）— SEGMENTS TABLE

> run-scoped: `D:\eureka_agent\test_reports\f702\f\run-20261127T062336Z_faceE-f2corr\f2`
> instance: dev-62 (EUREKA_ISOLATION=full; own kernel 23398 / bridge 8832 / HSG 8841; vite 5235 / cdp 9395 / api 23395)
> recipe: `f702_f2` v1.0.0；入口 `test_entry_adapter.py`（硬 manifest）；驱动 `stop_pilot_r17.py --mode child-stop`（真指针 + 真核 interrupt）

## 一、本波矫正（additive-only 观测点）

- **store-update（补到快路径）**：`subagentTerminal.ts handleSubagentTerminal`，`applyStoreFirstTerminalFacts(...)` 之后（SSE 终态帧→facts-store 真实首更新）→ `window.__eurekaTiming` `{hop:store-update, mode:sse-fast}`。
- **commit（挪到 facts-store 终态提交点）**：`ClusterTreeCanvas.tsx IsoNodeImpl` 新增 `useLayoutEffect`（per-id fact 首次可用、DOM 已 flip）→ `{hop:commit, mode:facts-store}`。legacy `!factsStoreActive` effect 原样保留。

## 二、环缓冲实证（window.__eurekaTiming）

- store-update: sse-fast **4** 条（targets session_1795761135249_yzfqntokk, session_1795761274912_ku2rrwh5b, session_1795761559477_3ekqu8tdq, session_1795761604026_e5189dh20）；deferred **8** 条（off-path，忽略）；commit: facts-store **6** 条。
- **RED→GREEN**：上一波 commit=0 / store-update 仅 deferred(+361..+614ms after t_ui)；本波两者均 **on-path**（4/4 DOM-flip 样本）。

## 三、逐样本 hop 表（ms, epoch）

### s3 — harness=PASS / 8hop=PASS / D_total=271.9
- click=1795761141924.700 | main=1795761141939.000 | bridge=1795761141972.929 | kernel=1795761141974.706 | terminal=1795761141979.000 | store=1795761142070.700 | commit=1795761142168.600 | DOM=1795761142196.600
- spans: {"click->main": 14.3, "main->bridge": 33.929, "bridge->kernel": 1.777, "kernel->terminal": 4.294, "terminal->store": 91.7, "store->commit": 97.9, "commit->DOM": 28.0}
- **Σ_8hop=271.900  Σ−D=0.000  thr=20.000  monotonic=True → PASS**

### s8 — harness=PASS / 8hop=UNDECIDABLE(missing:kernel) / D_total=364.5
- click=1795761566296.100 | main=1795761566331.000 | bridge=1795761566372.586 | kernel=MISSING | terminal=1795761566390.000 | store=1795761566481.000 | commit=1795761566616.200 | DOM=1795761566660.600
- spans: {"click->main": 34.9, "main->bridge": 41.586, "bridge->terminal": 17.414, "terminal->store": 91, "store->commit": 135.2, "commit->DOM": 44.4}

### s9 — harness=PASS / 8hop=UNDECIDABLE(missing:kernel) / D_total=321.2
- click=1795761614855.900 | main=1795761614869.000 | bridge=1795761614910.062 | kernel=MISSING | terminal=1795761614920.000 | store=1795761615012.100 | commit=1795761615131.300 | DOM=1795761615177.100
- spans: {"click->main": 13.1, "main->bridge": 41.062, "bridge->terminal": 9.938, "terminal->store": 92.1, "store->commit": 119.2, "commit->DOM": 45.8}

### s4 — harness=UNDECIDABLE / 8hop=UNDECIDABLE(missing:kernel) / D_total=259.1
- click=1795761292897.400 | main=1795761292909.000 | bridge=1795761292930.680 | kernel=MISSING | terminal=1795761292937.000 | store=1795761293027.300 | commit=1795761293128.000 | DOM=1795761293156.500
- spans: {"click->main": 11.6, "main->bridge": 21.68, "bridge->terminal": 6.32, "terminal->store": 90.3, "store->commit": 100.7, "commit->DOM": 28.5}
