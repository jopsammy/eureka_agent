# R16.6 · BASELINE

> **可信产品基线 = 未取得（`UNDECIDABLE`）。** 代表树已能渲染到 **12 nodes / 6 labels**，但「在既有代表树 root 上注入并锚定新子节点」的测量链在 live 上未闭合 → 代表树各批 `0 valid`。
> micro 的 14 个 valid 是 **2-node pilot**，只用于器械/口径校验，**不是产品基线**。
> `null` = 未测，不是 0。

## 1. micro 2-node pilot（验收：器械可用；非产品结论）

| 臂 | observer | attempted | valid | `D_total` p50 | p95 | `D_DOM_MO` p50 | `D_DOM_paint` p50 | `A_main` p50 | `B_render` p50 | `D_commit` p50 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C0-OFF | off | 10 | **7** | 599.9 | 792.4 | 259.5 | — | 123.3 | 412.9 | 177.9 |
| C0-ON | on | 11 | **7** | 417.2 | 621.1 | 181.1 | 408.7 | 110.1 | 345.3 | 180.1 |

- 逐样本恒等式 `|D_total − (A_main+B_render)|` **max = 0.0ms**（tol 2ms）。
- `node_count = 2` / `label_count = 1`（全样本恒定，符合 2-node 对照预期）。
- **observer ON/OFF**：`D_total` p50 差 **−182.7ms**（ON 更快）。>15ms ⇒ 按 H-O **OFF 为产品基线**；但此差值与采样时序/暖机混淆（OFF 样本偏早、ON 偏晚），不足以断言 observer 开销；记录为口径事实，不作因果。
- invalid（7）：`c03 route_mismatch` / `c913 UNDECIDABLE` / `c903..c907 STALL(cdp connect during renderer boot)`；`c08` 系统崩溃零填充 → 已隔离（`partial_crash/`），**不计分母**。

## 2. 代表树（H-T）— 器械门已过，测量链未闭合

| 项 | 值 |
|---|---|
| fixture | `fixture/rep_tree_trim/userData/Data/agents.db`（12 sessions，真实子树） |
| root | `session_1793630831973_zltz278vw`（6 个 depth-1 分支，depth 3） |
| db sha256 | `a6f1ae48c04289508e1ba4e85bbf2156f253c76cdac5eef67e3619638ce80443` |
| 实测 `node_count` | **12** |
| 实测 `label_count`（集群全屏后） | **6** |
| 代表树门 `node_count≥10 ∧ label_count≥2` | **PASS**（case c953/c954 `representative_tree_gate.ok=true`） |
| `layout_hash` | 未落（样本未成立） |
| 代表树 D_total | **未测**（0 valid） |

**未闭合点**：既有 root 激活成功、注入成功（kernel child `ses_np6tpe4dpa4tyxdi3532obpy` busy），但 UI 未在 15s 内出现该 child 的集群节点（`ui_anchor_zero_no_render_defect_claim`）→ `t_export/t_commit/t_ui` 全 null。器械自检不成立 ⇒ 该案只能 `UNDECIDABLE`，**不得报产品红/绿**。

## 3. 代表树各批状态（attempted / valid）

| 批次 | attempted | valid | 结论 |
|---|---:|---:|---|
| B1a C0-OFF vs C0-ON | 5 / 0 | 0 / 0 | `BLOCKED(representative_tree_anchor_ui_zero)` |
| B1b 代表树 C0-OFF 21 | 0（含于 B1a） | 0 | `UNDECIDABLE` |
| B1c invalid 分层 | — | — | 仅 micro pilot 的 7 个 invalid 可分层；代表树 invalid 未产生 |
| B1d PAINT-IND 21 | 0 | 0 | `NOT_RUN`（依赖代表树链） |
| B1e C2 vs C0 7→21 | 0 | 0 | `NOT_RUN` |
| B1f INSTR | 0 | 0 | `NOT_RUN`（micro 有 `instr_off` 语义证据，无 live 值） |
| C0 storm 21 | 0 | 0 | `NOT_RUN` |

## 4. invalid 分层（B1c，micro pilot 部分）

| reason | n | 与快慢相关 | 备注 |
|---|---:|---|---|
| `stall_no_heartbeat:30.0s`（cdp connect 卡在 renderer 启动期） | 5 | 不适用（未产生 t_ui） | 器械/环境，非产品 |
| `route_mismatch:None!=chunk` | 1 | 不适用 | face 早退类 |
| `UNDECIDABLE`（c913，无样本字段） | 1 | 不适用 | 观测未成立 |
| 系统崩溃零填充（c08） | 1 | — | 隔离，不计分母 |

## 5. 口径（冻结，续跑照此）

1. `D_total = t_ui − t_decide` = 产品 KPI（首屏）；`D_DOM_MO = t_ui − t_commit`；`D_DOM_paint = t_paint_raf − t_commit`。
2. 逐样本 `|D_total − (A_main+B_render)| ≤ 2ms`；p50 不可加。
3. 同栈 paired；clean/storm 分池；observer OFF 为基线。
4. invalid 不计分母；不 retry 同号；`BLOCKED`/`UNDECIDABLE` 不写 PASS。

## 6. R16.5 参考（非 R16.6 结论）

R16.5 clean n=21：`D_total 481.8 / D_DOM_MO 197.1 / A_main 114.6 / B_render 369.3 / D_commit 169.7`；storm n=22：`580.7 / 199.75`。跨轮 harness/observer/ramp 不同，不可直接比较。
