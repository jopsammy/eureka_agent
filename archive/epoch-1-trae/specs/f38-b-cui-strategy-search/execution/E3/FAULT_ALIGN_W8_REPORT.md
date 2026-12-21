# f38-b · W8-D 对齐 holdout 故障注入报告（FAULT_ALIGN_W8_REPORT）

> **角色**：W8-D 执行叶（叶；不建代表、不主持协商、不裁定）。
> **性质**：task 1「把 W7-B 6 类真注入重放到 v5 holdout 窗口范围内（私实例 kernel+bridge、真路径、MDLT hard）」的执行结论。
> **claim**：`product_conclusion=NOT_RUN`；本文件**不**宣称产品可用/九成/causal；**不**把 record-level 模型当真实注入。
> **证据（run-scoped）**：`test_reports/f38/f38b_w8_faults_aligned_20261125T061923Z/`（`fault_align_manifest.json` / `FAULT_ALIGN_W8.md`）。

---

## §1 结论（一句话）

**6 类对齐 holdout 真注入 = `BLOCKED`**：所需 **MDLT 注入 recipe/manifest 不存在**（`f38b_trace_acq` 是**采集**配方、非注入，且未注册于 `.opencode/skills/mdlt-machinery/references/manifests/`），真实私实例 file-tearing 注入无法经 MDLT hard 路径安全执行；**未以 off 冒充 hard、未伪造、未用 record-level 模型冒充真实注入**。

## §2 6 类对齐表（四值不压扁）

| 故障类 | 对齐注入次数 | 器械证据 | 四值 | 原因 |
|---|---:|---|---|---|
| crash | 0 | — | **BLOCKED** | no_registered_injection_recipe |
| write_interrupt | 0 | — | **BLOCKED** | no_registered_injection_recipe |
| storage_window | 0 | — | **BLOCKED** | no_registered_injection_recipe |
| silent_corruption | 0 | — | **BLOCKED** | no_registered_injection_recipe |
| event_loss | 0 | — | **BLOCKED** | no_registered_injection_recipe |
| total_loss | 0 | — | **BLOCKED** | no_registered_injection_recipe |

> `would_tear`（若执行应对目标）：journal / blob / ROOT / checkpoint。

## §3 MDLT 状态（hard 真生效，未 off 冒充）

| 项 | 值 |
|---|---|
| 请求 recipe | `f38b_trace_acq` |
| recipe 类型 | **采集（acquisition），非注入** |
| 注册于 `.opencode` manifests | **否**（仅 `.trae/specs/.../execution/E3/manifests/f38b-trace-acq.md` 草案；`mdlt_runner` 默认解析 `references/manifests/<recipe_id>.md` 不存在） |
| mdlt_gate 请求 | `hard` |
| mdlt 运行状态 | **BLOCKED**（未起真实私实例；注入无 recipe ⇒ 无法经 hard 执行） |
| off 冒充 hard | **未发生** |

> 结论：**MDLT-hard 真实注入证据不存在**（因无法运行），**不声称**已过 MDLT-hard。

## §4 record-level 模型说明（不替代真实）

- `bench/f38b/inject.py` 的 6 类**确定性 record-level 故障模型**存在，但它是**记录层模型，非真实 file tearing**，**不满足**「real 对齐注入」要求。
- 且 W8-A 各臂仅产出 `arm_round_report.json`（`windows_detail` 聚合），**无 step-level rd-trace / §4 逐步记录**；W6 holdout 仅 4 窗有 step trace ⇒ 即便 record-level 对齐也无法覆盖全部 holdout（W8-A 7 窗缺 step trace）。
- 因此**未执行** record-level holdout 对齐，**更未**将其当真实注入四值。

## §5 解锁条件（需人类/上游）

1. 注册一个**注入** recipe/manifest（非采集），进入 `.opencode/skills/mdlt-machinery/references/manifests/`，含 P0–P3 与 hard 闸门；
2. 私实例 prokaryon 核 + standalone 桥 + 真 provider 编排（私端口、前后快照、精确清理、不碰 23333/共享核桥）；
3. W8-A 补产 step-level holdout §4 记录（供对齐注入与 coverage@loss）。

> 以上均**不改** J/阈值/产品默认；属数据/器械层面的人类取舍。
