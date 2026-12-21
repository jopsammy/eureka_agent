# 面-E · 测量链执行叶 — 总 SUMMARY（dev-16 单栈）

> 人类授权：「开新 dev、全速」。本叶在**新 DEV-SI 单栈 dev-16（EUREKA_ISOLATION=full）** 上执行 F1 核验 + F2 八段计时 + F4 基线（best-effort）。
> 证据根：`test_reports/f702/f/run-20261127T040439Z/`（meta）；各点 `test_reports/f702/f/{f1,f2,f4}/run-20261127T040439Z/`。
> 判定值不压扁：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`。

## 一、四值总表

| 点 | 四值 | 关键结论 | 证据 |
|---|---|---|---|
| **F1** S2 H1/H2 可达率 | **PASS** | 本栈 fresh **21/21 turn_pass**（attempted 21 / skipped 0 / fill_failed 0 / selfcheck ok / red_first ok）；既有 full21（01:21:35）亦 21/21 引用 | `f1/run-20261127T040439Z/`（adapter_run + result.json） |
| **F2** 八段计时 Σ≈D_total | **UNDECIDABLE** | 八段不可得：现有实证装置仅 click/DOM/kernel-terminal/renderer-event；缺 main/bridge-recv/kernel-recv/store/commit 5 段；按 prereg fallback 归 UNDECIDABLE（不写 PASS/FAIL） | `f2/run-20261127T040439Z/instrument_audit.json` + `VERDICT.md` |
| **F4** Baseline v1（n=31/BC1–BC6） | **BLOCKED** | prereg 未冻结：metric_defs / bc_distribution 未在任何冻结锚点定义（V6 仅场景名；sample_builders 仅占位；manifest 为 SKELETON）⇒ 前置不满足、未进入采样 | `f4/run-20261127T040439Z/prereg_status.json` + `VERDICT.md` |

## 二、关键数

- **F1**：turn_pass 21/21；first_visible p50/p95 = 1837.5 / 2705.1ms；done p50/p95 = 3722.9 / 4518.0ms（仅记录，不跨窗判红）；adapter case/whole wall 120s，total 94.4s，natural exit；orphans []。
- **F2**：器械分段审计——`required=8`，`present=4`（click/DOM/kernel-terminal/renderer-event），`missing=5`；3 段 DECOMP 恒等 `D_total=A+B+C` 属构造恒真，不得替 8 段 Σ。
- **F4**：n 计划 31；BC1–BC6 = B1建会话 / B3首文本 / B7经桥 / B9停止 / BC5长任务 / BC6嵌套；缺口 = 每格 metric_defs + bc_distribution 未冻结。

## 三、实例 / 端口 / offset

- **dev-16**（full 隔离，own kernel/bridge/hsg/truth DB）：vite 5189 / cdp 9349 / api 23349(+1 23350) / kernel 23352 / bridge 8786 / hsg 8795。
- P0：kernel `/healthz` 200 ready(offset16) · bridge `/healthz` 200 kernelChannel=up(base 23352) · CDP 200 · vite 200 · truth DB + agents.db 存在 · madoka=true · provider present · avail 7584MB(adapter preflight) · RSS<1GB。
- offset 16：`OFFSET_REGISTRY.md` 已登记 **IN USE → RELEASED**。

## 四、清理证据（按自身 PID 树）

- `python start_dev.py --stop --json`（offset16/full）：killed start_dev child 37900 / dev 18596 / bridge 11336 / hsg 21192；`guard_stops` kernel+bridge rc=0；`ports_released=true`。
- 实测 dev-16 七口 **全 FREE**（5189/9349/23349/23350/23352/8786/8795）。
- **共享面未触**：23336=18600 / 8770=28544 / 8779=27472 / 23333=32644；dev-11 5184=26584 / 9344=8784 / 23344=8784（前后不变）。
- 证据：`run-20261127T040439Z/cleanup.json`、`owners_pre_cleanup`（见 cleanup 内嵌）。

## 五、BLOCKED / UNDECIDABLE 原因（不写 PASS）

- **F2 UNDECIDABLE**：8 段观测**未仪器化**（缺 5 个时间戳）。解锁 = 在 child-stop 路径补 main/bridge-recv/kernel-recv/store/commit 探针后重跑。
- **F4 BLOCKED**：prereg `metric_defs` / `bc_distribution` **未冻结**（设计口径决策，需 leader + 人类 [V]/独立复核）。解锁 = leader 冻结后可采样 n=31（拆多案 ≤120s / 整轮 ≤300s）。

## 六、残差注记（不改四值）

1. F1 `selfcheck.kernel_sid=""`（state0 内核会话映射未解析，既有 #5 仪器缺口）；kernel needle 独立命中 21/21。
2. 桥 `b7.persistentInconsistencies=16`（global submission ledger 序列缺口既有残差；full 隔离自有 ledger，桥健康，F1 不受影响）。
3. **dev-16 内核 shard 孤儿**：`start_dev --stop` 停核后 `aep.shard_worker` pid 38908（parent=dev-16 核 16728，临时口 11463）一度存活 → 已按**精确 PID** `taskkill /PID 38908 /F`；口 11463 实测 FREE，本实例孤儿=0。机器上另有 ~60 个既有 `aep.shard_worker`（部分 parent=共享核 18600）为历史残差，**非本实例，未触碰**（见 `cleanup.json.orphan_remediation`）。
4. F1 判定 owner = 本测量叶；实现/修复者（面-B B5/G20）≠ 判定者；最终独立复核另案。

## 七、三段交接

- **(1) 工程过程**：领 offset16 → 起 dev-16 full → P0 健康 → 冻结 F1 prereg → adapter hard 跑 F1 n=21（21/21 PASS）→ 审计 F2 器械（缺 5 段，UNDECIDABLE）→ 审计 F4 prereg（未冻结，BLOCKED）→ 按自身 PID 树清理 → 释放 offset16。
- **(2) 交接状态**：F1 PASS（fresh+引用）；F2 UNDECIDABLE（器械缺口）；F4 BLOCKED（prereg 未冻结）；dev-16 已清理、offset 16 RELEASED。**待独立复核**（不宣称全局闭合）。
- **(3) 最终结果**：见上四值总表 + 证据路径；未伪造 PASS、未硬凑数据、未触共享面。
