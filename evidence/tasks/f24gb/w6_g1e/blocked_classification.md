# W6-G1e · 23 BLOCKED 分类与可修性（静态，不跑 live）

> 证据源：`test_reports/f24gb/channelB/live/chains/path_status.json`（`six_value=BLOCKED` 23 条）。
> 分类口径与 w6g1b §四一致：**16 超墙/结构受限 + 3 缺 oracle + 3 缺前置 + 1 资源 = 23**。
> 本文件只做分类与「可执行 patch / 明确不可修」判定；**不把任何 BLOCKED 写成 PASS**。

---

## 一、16 超墙 / 结构受限（16）

| 子类 | case | reason_code | 处置 | 可执行 patch / 不可修理由 |
|---|---|---|---|---|
| 长窗分片（12） | B03-D11, B04-F01, B04-F02, B04-F03, B04-F04, B04-F05, B04-F06, B04-F08, B04-F12, B04-F13, B05-E07, B05-E10 | `exceeds_mdlt_case_wall` | **不可修（本叶）** | 设计已在 `chains/long_shards.json`（4-phase：preflight/inject/observe/reconcile，每片 ≤120s，chain ≤300s）。逐探针 shard handler **未实现**（12 个探针结构各异）；本叶不伪造 runnable。下一批按 long_shards 逐案落 handler。B04-F08 另需 SI 私有桥 8775 + 跨线协同。 |
| 端口断言 + 长窗（1） | B05-E05 | `exceeds_mdlt_case_wall_and_baseline_port_assert` | **可执行 patch（设计已定）** | case64 `ports_green()` 的 `dev_5173/cdp_9333` 断言改 offset 门；`wait_done 900s` 拆 inject/observe/reconcile 三片；case65-67 每片 ≤120s。patch 锚点已在 `w6_g1c/shard_plan.json` 的 `supplemental_plans`。本叶未改 case64 探针源码（避免无 live 的盲改）。 |
| 非 offset 参数化 + 共享输出（1） | B05-E11 | `probe_not_offset_parameterized_shared_output` | **明确不可修（共享面）** | 压测探针写共享输出 + 驱动共享桥 8770 负载；不改共享面。只能另立 SI 私有桥窗口 + 独立输出域后分片。默认 BLOCKED。 |
| 共享面受限（2） | B04-F10, B04-F11 | `shared_surface_restricted` | **明确不可修（共享面）** | registry 标记：kill 共享核 4096 / 桥 8770 在本窗口禁止。需专用窗口 + 人类授权；不是代码 patch 能解决。 |

---

## 二、3 缺 oracle / 缺探针（3）

| case | reason_code | 处置 | 说明 |
|---|---|---|---|
| B05-E12 | `probe_not_produced` | **明确不可修（本叶）** | 探针脚本尚不存在（B1 brief P-N3/P-N4/P-N5）。需新探针 + 红先证，另批。 |
| B05-E13 | `probe_not_produced` | **明确不可修（本叶）** | 同上。 |
| B05-E15 | `probe_not_produced` | **明确不可修（本叶）** | 处置规程/格式登记，人工判据；无二元 oracle。 |

> 禁止：为让它们「可跑」而伪造 oracle 或把观测写成 PASS。

---

## 三、3 缺前置 / override 未打平（3）

| case | reason_code | 处置 | 可执行 patch / 不可修理由 |
|---|---|---|---|
| B04-F07 | `composite_partial_override_ready` | **可执行（已注册）** | case38-45/48/49 在 `run_case_override.SPECS` 中 `ready`，每脚本一个 adapter case 即可跑；case46 会 kill/restart dev 5173 → 需专用重启窗口（**不可修于共享窗口**）。 |
| B04-F16 | `partial_override_ready_heavy_regression_split` | **可执行（已注册）** | `test_reports/f13_d4b_live.py` = `ready`（短 live，可跑）；`f13_d4b_regress.py` = 14 文件 vitest（per-file 900s）→ **通道 A / heavy-runner**，不属 ≤120s MDLT。已在 `run_case_override.SPECS` 分置。 |
| B05-E03 | `override_unresolvable_fixed_session_shared_side_effects` | **明确不可修（本叶）** | case60 改共享 sandbox 并断言 watched-root lock 语义；case61 固定 SID + WAIT_ANCHOR_S=360。需专用窗口 + 探针改造（改 oracle 语义才可），不在本叶。 |

---

## 四、1 资源（1）

| case | reason_code | 处置 | 说明 |
|---|---|---|---|
| B02-V01 | `resource_avail_low` | **可修（环境门，非代码）** | adapter 在 avail<6144MB 时按资源门 kill。资源恢复（avail ≥6144，目标 ≥8192）后按 heavy-case 分片复跑即可；**不是代码缺陷**。 |

---

## 五、本次相对可跑增量的净判定（不伪造）

- **因本叶器械修复而真正「可跑新增」**：B02-V13（锚点重定向，单跑仍有 3-ask 墙风险）、B03-D06/B03-D08（prewarm 端点修复 + 观测自检）、B01-G02（round shard）、B03-D02（act/settle，观察）、B05-E04（act/settle，动态 SID）、B05-E06（结构 trim，观察）。
- **23 BLOCKED 中本叶不改判**：16 超墙/受限里只有 B05-E05 有「设计级 patch」；F10/F11/E11 共享面不可修；E12/E13/E15 需新探针；E03 不可修；F07/F16 早已 override-ready（可跑但不属本叶新增）；V01 资源门。
- **未把任何 BLOCKED 改为 PASS/可跑**。

---

**声明**：本文件为分类与可修性判定，非 case 判据；不宣称 B2/V-GB-2/GB1/136↔65 闭合；未跑 live。
