# 面-E · F1 核验（S2 H1/H2 可达率）— SUMMARY

> run-scoped: `test_reports/f702/f/f1/run-20261127T040439Z/`
> 角色：面-E 测量链执行叶 · 通道 B（MDLT live，CDP 真实 UI 注入）
> recipe/manifest：`f702_f1` v1.0.0 / `references/manifests/f702_f1.md`，`--mdlt-gate hard`（manifest_ok=true）
> 实例：**dev-16**（`EUREKA_ISOLATION=full`，own truth DB）vite 5189 / cdp 9349 / api 23349(+1 23350) / kernel 23352 / bridge 8786 / hsg 8795
> 判定：**PASS**（21/21 turn_pass，attempted=21，skipped=0）；**待独立复核**（本叶判定≠实现者）。

## 一、双证据（本栈 fresh + 既有引用）

| 来源 | 结论 | 关键数 | 证据 |
|---|---|---|---|
| **本栈 fresh（dev-16，本 run）** | PASS | 21/21 turn_pass；attempted=21 skipped=0 fill_failed=0 | `adapter_run/f1_full21_dev16/case_result.json` + `result.json`；adapter `summary.json` counts PASS=1 |
| **既有 full21（引用）** | PASS（审计称 01:21:35） | 21/21；adapter hard；red_first all_ok | `test_reports/f702/f/f1fix/run-20261126T171856Z/full21/`（P2 @ local 2026-11-27 01:21:35） |

> 两路一致 ⇒ F1 = PASS 双证。既有 full21 为任务指定「可复用」主证；本栈 fresh 为独立佐证（同判据）。

## 二、21/21 结果（本栈）

| 指标 | 值 |
|---|---|
| attempted / target_n | 21 / 21 |
| assistant_visible | 21 |
| settled | 21 |
| turn_pass | **21/21** |
| skipped_due_prev_unsettled | 0 |
| fill_failed | 0 |
| red_first | RED value=0（AssertionError 成立）/ GREEN value=21（ok）/ all_ok=true |
| selfcheck | ok=true（fill_readbacks=21 / kernel_needle_seen=21 / madoka=true） |

## 三、时延（n=21，只记录，不判红）

| 指标 | 本栈（dev-16） | 既有 full21（dev-15，引用） | S1 参照 1914.4ms |
|---|---|---|---|
| first_visible p50 | **1837.5ms** | 1544.7ms | +? 仅记录 |
| first_visible p95 | **2705.1ms** | 3064.0ms | 仅记录 |
| done p50 | **3722.9ms** | 3148.3ms | — |
| done p95 | **4518.0ms** | 4840.1ms | — |

> 按面红线：S1 为跨窗参考，仅记录、不做硬比较/红绿。

## 四、墙体 / 资源 / 清理前状态

- adapter：case_wall=120s，whole_wall=120s；`wall_actual_total=94.427s`（natural exit）。
- 代码级墙：`f1_probe_settle.py` `wall_s=108`，`actual_elapsed_s=93.662`，`watchdog_fired=false`，`per_turn_cap_s=30`。
- 资源门：adapter preflight `avail_mb=7584 ≥ 6144`；`rss_limit_mb=1024`；未越门。
- `orphans.json`：`[]`（探针不 spawn 子进程，仅连 CDP 并关闭 ws）。

## 五、四值

`PASS`（adapter `counts PASS=1`；probe `result.json.verdict=PASS`；`red_first.all_ok=true`；每 turn `assistant_visible ∧ settled`）。
未把 `needle>0` / `rc=0` 单独当 PASS。

## 六、器械/残差注记（不改变 F1 四值）

1. `selfcheck.kernel_sid=""`：state0 内核会话映射未解析（既有 #5 仪器缺口，与本修无关）；kernel 侧 needle 由 `kernel_turn_evidence` 独立命中 21/21（supporting）。
2. 网关 `b7.persistentInconsistencies=16`（global submission ledger 序列缺口既有残差 #3）；本 run full 隔离自有 ledger，桥健康 `kernelChannel=up`，F1 不受影响。
3. 判定 owner = 本测量叶；实现/修复者（面-B B5/G20）≠ 判定者；最终独立复核另案。

## 七、三段交接

- **(1) 工程过程**：起 dev-16（full 隔离）→ P0 健康（kernel/bridge/cdp/vite 全 200）→ 冻结 F1 prereg（先于采样）→ 复制既有 full21 探针 → adapter hard 跑 n=21 → 21/21 PASS → 落证据。
- **(2) 交接状态**：F1 本栈 fresh PASS；已清理 dev-16（见 face-E SUMMARY 清理节）；offset 16 已登记 RELEASED。
- **(3) 最终结果**：F1 = `PASS`（fresh 21/21 + 引用 full21 21/21）；四值未压扁；证据 run-scoped 唯一。
