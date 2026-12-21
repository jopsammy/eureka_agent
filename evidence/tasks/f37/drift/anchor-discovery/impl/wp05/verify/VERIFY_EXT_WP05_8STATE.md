# WP-05 扩展 · Leaf-3 独立核验（8 态 / 40 合法 / 16 非法 / C-AD-8/12 / 1e4 / f38）

- 角色：WP-05 扩展 **Leaf-3（general，独立核验叶）**；非中层、非产品实现、非 Leaf-1/2 复用。
- 日期：2026-11-16
- 契约：`landing/GL_A/WP05/GROUP_CONTRACT_EXT_8STATE.md`（只读）
- 只读输入：`spec.md §13.3.1-13.3.4 / §13.4 D1-D8`、`lifecycle-plan.md §2.1-2.3`、`topology.md §10.3`、`checklist.md C-AD-8/9/12`
- 独立对象：产品 `cui/core/freshness.py`、`cui/core/runtime.py`（只读，未改）
- 不采信：`LEAF1_EXT_REPORT.md` / `LEAF2_EXT_REPORT.md` / `artifacts/**`（仅第 10 节做数字对照，不抄结论）
- 强制召回：已加载 `G0-zero-mask-meta-discipline-ritual`（leaf ref）；本叶为单闭合单元，未建空壳中层；自建核验器结论外置为独立产物（本文件 + `independent.json`）。
- 性质：**独立核验报告**；不宣称 WP-05 整体闭合、不宣称 GN-004、不改产品/契约。

---

## 1. 独立方法（四要素）

| 要素 | 内容 |
|---|---|
| 独立对象 | `cui/core/freshness.py`（8 态机）与 `runtime.py`（单点接线）；`test_reports/f37/drift/anchor-discovery/impl/wp05/verify/verify_ext_wp05_8state.py` |
| 独立方式 | 自写核验器，**只 import 产品与 stdlib**，不 import Leaf-2 探针、不读其断言；56 对迁移表**按 spec §13.3.2/§13.3.3 文本独立硬编码后与产品比对**，再逐对实跑 |
| 独立复跑 | 全部经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`；`core` + `f38` 两个 case |
| 证据落点 | `verify/independent.json` / `table.json` / `cad8.json` / `cad12.json` / `fingerprint.json` / `f38.json` / `verify_stdout.log` + `verify/runs/{core,f38}_20261116/**` 九件套 |

写面：仅 `impl/wp05/verify/**`。未改产品、`public/**`、`.trae/**`、`.eureka/**`、`.anchors/**`、HTM1、storage/tree/nodes/cbor、cherry、根 `AGENTS.md`、`current-note.md`、其它 WP 证据。未 dev/live、未重启核/桥、未 pip、无弹窗。

## 2. 代码事实（file:line）

| 事实 | 位置 |
|---|---|
| 8 态 `STATES` | `modules/模块14_崔判官系统/cui/core/freshness.py:62` |
| `LEGAL_TRANSITIONS`（40） | `freshness.py:66-75` |
| `ALL_TRANSITIONS`（56 = 8×7） | `freshness.py:77-79` |
| `ILLEGAL_TRANSITIONS`（16 = 56−40，派生非硬编码） | `freshness.py:85-87` |
| `transition_table()` 56 行 `{from,to,allowed}` | `freshness.py:90-96` |
| 模块级 `classify()`（只算候选，不读 state） | `freshness.py:236-307` |
| 唯一写入口 `transition(target, evidence)` | `freshness.py:496-544` |
| `DEGRADED→FRESH` 证据门（blocked=`degraded_fresh_guard`） | `freshness.py:518-523`；`_degraded_fresh_evidence_ok` `570-595` |
| blocked 审计（`state_reason=transition_blocked`，不写状态） | `freshness.py:546-567` |
| `_recompute()`（自动路径 evidence 带 `fields`） | `freshness.py:1215-1241`（payload `1220-1225`） |
| Homura 停/恢复 | `freshness.py:1008-1015` / `1017-1024` |
| integrity / index / repair | `freshness.py:920-947` / `949-980` / `996-1006` |
| Runtime 单点接线 | `runtime.py:41`（import）、`326`（唯一构造）、`378-386`（唯一外部 signal 入口）、`715`/`763`/`942`（attach/close/observe 各 1 处） |

静态扫描：`freshness.py` 无 `adapters`/`htm1` import、无 cherry/electron/vscode 主机名、无 `public/` 引用、无文件写；`self._state =` 仅 `__init__` 与 `transition` 两处。

## 3. 独立命令

```powershell
# 独立核验器（自写；只 import 产品 + stdlib）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/drift/anchor-discovery/impl/wp05/verify/verify_ext_wp05_8state.py `
  --script-arg --phase --script-arg core --whole-timeout-s 120 `
  --evidence-dir test_reports/f37/drift/anchor-discovery/impl/wp05/verify/runs/core_20261116 `
  --case-id core_verify

# f38 定向回归（>30s 风险面持重载锁；实际 16.073s）
python test_reports/_harness/heavy_case_lock.py run --owner GL-A-WP05-EXT-VERIFY --timeout 300 -- `
  python test_reports/_harness/test_entry_adapter.py `
    --script test_reports/f37/drift/anchor-discovery/impl/wp05/verify/verify_ext_wp05_8state.py `
    --script-arg --phase --script-arg f38 --whole-timeout-s 120 `
    --evidence-dir test_reports/f37/drift/anchor-discovery/impl/wp05/verify/runs/f38_20261116 `
    --case-id f38_verify
```

## 4. 关键数字（独立复算，不抄 Leaf-2）

| 判据 | 实测 | 结论 |
|---|---|---|
| `STATES` | 8 | PASS |
| 56 有序对 / `transition_table()` 行 | 56 / 56（结构与 `allowed` 计数一致） | PASS |
| 合法 / 非法 | **40 / 16**（并集 56，无重复） | PASS |
| 产品表 vs spec 文本（每 from 计数 6/6/4/6/5/6/3/4） | 完全一致 | PASS |
| 40 合法逐对实跑 | 40/40 落地目标态（`transitions`+1，blocked 0） | PASS |
| 16 非法逐对实跑 | 16/16 状态不变 + blocked（`reason=illegal`、`state_reason=transition_blocked`） | PASS |
| 表外目标（5 例） | 5/5 blocked（`reason=table_out`），状态不变 | PASS |
| 同态 no-op | 8/8（无 transition、无 blocked、`state_since` 不变） | PASS |
| `classify` 不赋值 | 模块级/实例级均只返回候选；静态 `self._state =` 仅 2 处 | PASS |
| 候选被拦不写状态 + `reasons` 非空 | STALE 保持；`blocked.to=FRESH`；`reasons=["transition_blocked:FRESH"]` | PASS |
| blocked 后 `reasons` 描述当前态 | DEGRADED 保持，`reasons` 含 `homura_down` | PASS |
| `DEGRADED→FRESH` 证据门 | 不完整/partial/watcher 字段 ⇒ blocked（`degraded_fresh_guard`）；完整 ⇒ FRESH；**无 evidence 表驱动仍白名单放行** | PASS |
| 自动 `_recompute` 放入 `fields` | DEGRADED→FRESH 迁移证据 keys = `candidate/fields/reason/reasons` | PASS |
| C-AD-8 | FRESH→`on_homura_stop(missed=5, coverage.candidates=3)` ⇒ **DEGRADED**（非 FRESH，`homura_down=true`）；resume ⇒ FRESH；candidates=0 时仍非 FRESH | PASS |
| 1e4 | `expected=10000`、`observed=10000`、`ratio=1.0`、`op add=10000`、`issue=0` | PASS |
| f38 | **103 passed, 37 subtests passed**，rc=0，16.073s | PASS |
| 指纹 | `freshness.py` sha256 `8d4419…d61e` / mtime_ns `1794759612422210000` / size `49363`，before==after | PASS |
| 数字对照 Leaf-2 | states/rows/legal/illegal/expected/observed 全部 0% 偏差（无 D-T4） | PASS |

C-AD-12（D1–D8，状态层；真实恢复归 WP-08）：D1 root hash mismatch → QUARANTINED →(repair)REBUILDING→FRESH；D2 journal torn_tail → DEGRADED →FRESH；**D3 CAS 缺失 → QUARANTINED，直连 FRESH/DEGRADED/STALE/UNKNOWN 全 blocked（4/4）**；D4 无源/checkpoint 缺 → UNKNOWN；**D5 index corrupt → QUARANTINED，直连 FRESH/DEGRADED blocked，repair→REBUILDING**；**D6 partial(0.5) → DEGRADED →(1.0+reconcile)FRESH**；D7 TRUE+zero overflow → STALE →REBUILDING→FRESH；**D8 torn_tail → DEGRADED →FRESH**。8/8 案齐。

器械自检（全 true）：`table_rows_observed=56`、`transitions_executed=61>0`、`blocked_observed=21>0`、`observed_events=10000`、`d_cases=8`、`homura_injection_invoked>0`、`state_builds=56`。
红先证：**13 条**，RED 反事实全部 `AssertionError`、GREEN 全过（`all_red_ok=true` / `all_green_ok=true`）。

## 5. F40 六值（case 结果，非整体闭合）

| Phase | case | wall_actual | 六值 | 资源 |
|---|---|---:|---|---|
| core | `core_verify` | 1.591s | **PASS** | child RSS max 33.9MB；avail min 9960.7MB；orphans=[] |
| f38 | `f38_verify` | 16.073s | **PASS** | child RSS max 129.5MB（<1024）；avail min 10879.2MB；orphans=[] |

聚合：`verify/independent.json` `status=PASS`，`phases={core:PASS, f38:PASS}`。
诚实登记：f38 **首次**持锁 `heavy_case_lock run` 的 preflight 因 `cpu 100% > 90%` 判 `BLOCKED`（锁已释放，未 spawn）；复跑 PASS。该 BLOCKED 不写作产品红/绿。

## 6. 独立结论

- **PASS 判据组：2 个 F40 case（core / f38）全部 PASS；FAIL 0；UNDECIDABLE 0。**
- 40/16/表外：40 合法全落地、16 非法全 blocked 且状态不变、5 例表外 blocked。
- C-AD-8 / C-AD-12：状态层闭环成立（D3/D5 隔离不可直连 FRESH；D4 UNKNOWN；D6 partial→DEGRADED→恢复；D8 torn_tail→DEGRADED）。
- 1e4：10000/10000、ratio 1.0、op add=10000。
- f38：103 passed + 37 subtests。
- 指纹：`freshness.py` before==after（sha256/mtime_ns/size）；Runtime 单点接线成立。

## 7. 未闭合项 / 风险（供 GN-004 / 人类）

| # | 级别 | 项 | 说明 |
|---|---|---|---|
| R-1 | 契约内残差 | D1/D3/D5 真实检测 | freshness 层无 root hash / CAS / sqlite `integrity_check` 检测；本验用 `on_quarantine`/`on_integrity` 注入状态层，真实隔离/重建/恢复归 WP-08（契约 §6 已声明） |
| R-2 | 口径确认 | `DEGRADED→FRESH` 无 evidence 放行 | 表驱动 40/40（C-AD-9）依赖该豁免；自动 `_recompute` 恒带 `fields` 故自动路径受门控。结构观察：`candidate==FRESH` 的 `classify` 谓词蕴含证据门全部谓词，故自动门不会触发 blocked（冗余但无害）。**需人类确认该豁免为持续口径** |
| R-3 | **P2（spec I-10）** | `transition()` 不校验 `authorized_by` | QUARANTINED→REBUILDING/INITIALIZING/DRAINING 与 `on_repair()` 均可在无 `authorized_by` 时迁出；与 spec §13.3.4(4)/I-10「无授权拒绝任何迁出」有张力。扩展契约 §3.1/§3.5 只冻结「非法方向 blocked」，故本验不判 FAIL；建议 GN-004/人类裁决是否在状态层加授权门（会与 40/40 表驱动口径冲突） |
| R-4 | P2（易用） | `signal("drain")` → `on_close()`（UNKNOWN），`signal("draining")` → DRAINING | `freshness.py:1128-1129`；两个近名信号语义不同，调用方易误用 |
| R-5 | P2（宽松归一） | `transition` 对目标 `strip().upper()` | `"fresh"` / `"FRESH "` 均可落地；非严格小写拒绝口径（不违 40/40，但需知晓） |
| R-6 | 范围注记 | Runtime 未被实例化 | 1e4 在 `FreshnessTracker` 上实测；`Runtime` 经 `runtime.py:942` 单点转发同一 tracker（静态计数=1）。未实例化 Runtime 以避免打开工作区产生副作用 |
| R-7 | 器械 | `independent.json` 中 `rss_mb=None` | 核验器内 psapi 读取失败；F40 `resources.json` 已给 child RSS（33.9MB / 129.5MB），不构成判据缺口 |
| R-8 | 证据小瑕 | `verify_stdout.log` 未含 `RESULT` 行 | `emit` 在写日志之后；F40 `runs/**/stdout.log` 已含 `RESULT phase=… status=PASS` |

> 本报告不宣称 WP-05 闭合、不宣称 C-AD-8/9/12 已被治理层接受；闭合判定归 GN-004 + 人类 [V]。
