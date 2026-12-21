# W52 Leaf1 — 真实 step trace 字段勘察

- 生成：2026-11-27T09:59:58Z（脚本 `trace_fields.py` 复跑，deadline 120s，实际 3.07s）
- 角色：执行叶（W52 Leaf1，独立特征勘察；只读他人产物，只写本 leaf 目录）
- claim = **model-conditional**（v3 声明式潜风险崩溃模型；不推真实世界 / 不宣称闭合）

## 召回口令（本叶，勘察节点）
翁法罗斯之环=M4-ringofamphoreus(角色=执行叶,节点=勘察,§一触发即读) ｜ TSL=cross-branch-coordination(共享面只读,本叶只读他人产物,不改他线) ｜ lelouch=G0-zero-mask-meta-discipline-ritual(叶参考 leaf.md §一/§二,自成闭合/不越级声称闭合)。本节点产物=`trace_fields.py`+`fields.json`+`NOTE.md`；证据落点=本目录。

---

## 1. 扫描范围（真实文件，可复核）

- 主目标：`test_reports/f38/**/step_trace.jsonl` —— **扫描 102 个文件 / 共 840 行**，全部 JSON 解析 0 坏行。
- 任务起点提到的 `f38b_w40b_arms_*`：真实存在，含 `window_keys.jsonl`(23 行) + 每 case 的 `step_trace.jsonl`（c2b/c2c/c3a/c3b/c3c/c3d/tB1b/tB2b，共 87 行）。
- **discrepancy（必须记录）**：`f38b_w15_calib_*` **没有 step_trace.jsonl**，只有 `pooled_windows.jsonl`（72 行×2 份拷贝，**window 级聚合**，非 step 级）与 `report/*`。任务 description 里“w15_calib 有 step_trace.jsonl”与事实不符 → 已用 pooled_windows 的 window 级字段作为补充，不足处标注 `[当前不可判定]`。
- 补充：`pooled_windows.jsonl`(2 文件)、`window_keys.jsonl`(11 文件)。

## 2. 字段并集与分类（step_trace，16 键）

分类口径：value 派生 = 直接由工作量价值 (bytes) 派生，作风险特征即泄漏；结构化位置 = 流内/窗内定位；审计-元数据 = 实验/采样记账；风险相关 = 崩溃/失败压力信号（**预期应为空**）。

| key | 类型 | per-step / 常量 | 分类 | 样例 |
|---|---|---|---|---|
| `bytes_logical` | int | **per-step**(95 文件变) | **value 派生(禁用)** | 1287,1402,1277 |
| `arm_id` | str | 常量(会话级) | 结构化位置 | S0/S2/S3 |
| `session_id` | str | 大多常量 | 结构化位置 | ses_... |
| `step.seq` | int | per-step | 结构化位置 | 1,2,3… |
| `trigger_id` | str | per-step | 结构化位置 | step:ses_...:N |
| `window_index` | int | per-step | 结构化位置 | 1,2,3… |
| `counted` | bool | 常量 true | 审计-元数据 | true |
| `emitted` | bool | 常量 true | 审计-元数据 | true |
| `verified` | bool | 常量 true | 审计-元数据 | true |
| `coverage` | str | per-step | 审计-元数据 | complete/partial |
| `decision_event` | str | per-step | 审计-元数据 | tool_event/window_close |
| `decision_rule` | str | per-step | 审计-元数据 | per_k/idle/random_same_density |
| `propensity` | float/null | per-step | 审计-元数据 | null/0.333/1.0 |
| `seed` | int | 常量(会话级) | 审计-元数据 | 7,13,11… |
| `paths` | list | per-step | 审计-元数据(触及文件清单) | ["sandbox/..."] |
| `_missing` | list | 常量 [] | 审计-元数据 | [] |

> `paths` / `_missing` 仅出现在早期 10 个文件（w9/w10/w11/w12 时代）；w40b_arms 无此二键。补齐后并集仍是这 16 键。

补充（window 级，`pooled_windows.jsonl`）：`arm`/`session`/`window`(结构)、`logical_cost`/`n_writes`/`per_write_logical`(**value 派生**)、`tools`/`checkpoints`/`is_empty_window`/`source_run`/`case`(审计/结构)。
补充（`window_keys.jsonl`）：`window_key`/`arm`/`arm_key`/`session_id`/`window_index`/`step_seq`/`decision_event`/`split_v9_new`/`empty_class`/`trials_in_window`/`trials`/`h`/`step_records`/`hash_pred_unverified`/`split_frozen` —— 全为结构/审计，无风险字段。

## 3. 明确判定：是否存在“与价值无关、但与该步崩溃风险相关”的真实字段？

**结论：不存在（[已证实]）。** `risk_related_fields_found = []`。

逐字段举证（无 err/fail/retry/duration/permission/context/concurrency 等键）：
- 全 102 个 step_trace 文件里唯一命中子串 `fail` 的是 `f38b_w38b2_arms_20261126T122242Z/s2i5/step_trace.jsonl` —— 但 `fail` 在 **session_id 值** `ses_6dwamht4dxtponaflyfefail` 内，是**巧合子串**，非字段、非风险语义（[已证实]，见该文件第 1 行）。
- `bytes_logical` 是 value 量（per-step 变化、与工作量价值同源）——**不得**当风险特征；同理 window 级 `logical_cost`/`n_writes`/`per_write_logical`。
- 其余全部落在 结构化位置 / 审计-元数据 两类，均不携带崩溃/失败压力信息。

⇒ 现有真实 trace **没有**任何“风险独立信息”字段；风险估计器的输入若只用真实字段，只能拿到结构/审计信息。

## 4. 最小必记字段清单（产品侧应新增记录什么；按信息量排序，且不泄漏价值）

目标：给 q̂ 独立的风险信息，同时**不把工作量价值 v(bytes) 带进来**。核心判据 = 记录“这一步**有多危险/有多受挤压**”，而非“这一步**做了多少逻辑工作**”。

排序（信息量从高到低）：

1. **错误码 / 错误类别**（error_code / error_class）——失败结果本身，对“是否已崩/将崩”近乎直接观测；与 bytes 逻辑正交（bytes 小也能报错，bytes 大也可成功）。
2. **权限拒绝**（permission_denied, bool）——治理层失败信号，二元强指示；非价值量。
3. **重试次数 / 连续失败数**（retry_count / consecutive_failures）——累积压力，级联崩溃前兆；正交于单步价值。
4. **距上次失败时间**（time_since_last_failure）——失败近因，时间维度风险；非价值量。
5. **调用时长 / 是否超时**（duration_ms / timed_out）——超时压力；**注意**与 bytes 弱相关（大工作量更久），须验证偏相关正交性后再用。
6. **tool 名称 / 类型**（tool_name / tool_type）——类别化 base-rate 风险；不直接暴露 bytes 数值（但 tool 与产出规模可能弱相关，按类别用、别按量用）。
7. **上下文占用率**（context_utilization）——资源压力；与 bytes 有弱相关风险，作为**压力**信号而非**量**信号使用，需正交性校验。
8. **并发数**（concurrency）——资源争用压力；正交性较强。

泄漏边界说明：第 1–4 项是与价值近似正交的“结果/失败”信号（最推荐）；第 5–8 项是“资源压力”信号，与 bytes 存在**弱相关的可能**，推荐先做偏相关/正交化再入模型，避免变相 value 泄漏。

## 5. 信息增益门槛判断（独立推理，引用 W52 组级 r* 与 null 带）

引用组级（`w52_results.json` / `SUMMARY.md`，只读）：
- `verdict.eat_bar_pp = 2.7`；`real_features_raw_max_dq_dp_pp = 6.028`（best cell `S3|rho0|bytes|k1|d1`）。
- 随机权重 null 带：`null_mean_pp = 4.202`，`null_p95_pp = 7.447`。
- `struct_auc_rho0 = 0.443`（<0.5），`struct_pearson_true_hazard_rho0 = −0.367`（**负相关**！结构特征在 rho0 与真实风险反向）。
- `info_gate_auc_ge_0.55 = False`；`above_random_null_p95 = False`；`real_features_can_eat_attributable = False`。
- `proxy_rstar.S3.r_star = 0.331`（crossed=True）；`risk_oracle_max_pp = 8.511`。
- 代理通道 `dq_pp_by_sigma`(S3)：corr=1.0→5.319pp；corr≈0.91→5.319pp；corr≈0.81→3.901pp；corr≈0.97→4.255pp。

独立判断（[推断]，基于上述数字的算术/逻辑，非复算新实验）：
1. **“吃掉 2.7pp”与“可归因地吃掉 2.7pp”是两回事。** 2.7pp 是 eat_bar，但“可归因”要求 raw 增益**超过随机权重 null 带**。null 带均值 4.20pp、p95 7.45pp —— **2.7pp 远在噪声带内**。现存最优结构估计器 raw 6.03pp 仍 < null_p95 7.45pp ⇒ `above_random_null_p95=False`，故不可归因。
2. **门槛从 2.7pp 实质上抬到 ≈7.45pp（null p95）**，约 2.75×。要让新字段“可归因地”吃到 ≥2.7pp，新特征必须把 raw Δq_dp 推过 ~7.45pp。
3. **需要的可观测相关量级**：代理通道显示即便 corr=1.0（完美可观测代理）在 k1/d1/S3 也只到 **5.32pp < 7.45pp null p95**；corr 0.8–0.97 区间落在 3.9–5.3pp。**没有一个可观测代理档位能到 null p95**。只有 `risk_oracle`（直接观测真实风险 hazard，非代理）在某 cell 到 8.51pp——即**要可归因，需要接近 oracle 级别的直接风险观测**，而**不是** r*≈0.33 级别的弱相关。结论：**新字段需要的不是“corr≥0.33”，而是强到接近 oracle 的风险信号（corr 高且直接）**。
4. **仅靠 19 点画布该门槛是否可证？→ 不可证（[推断]，强结论）。** 理由：(a) eat_bar 2.7pp < null_mean 4.20pp < null_p95 7.45pp，**门槛低于画布噪声地板**；(b) n≈19 的 held-out 点上，连完美代理(corr=1.0)也只有 5.32pp < 7.45pp，**理想特征都无法被声明为可归因**。⇒ 2.7pp 的“可归因”门槛在 19 点画布上**结构性地不可证**；要证必须同时：(i) 增大 held-out 点数压窄 null 带，(ii) 引入接近 oracle 级的直接风险观测字段（见 §4 第 1–3 项最接近）。

## 6. 与 W52 组级结论的一致性 / discrepancy

- **一致**：本叶独立得到“真实字段无风险信息”（组级 `value_features_forbidden` 禁 bytes，`struct` 仅 5 个结构特征且 AUC 0.443 < 0.5、pearson −0.367 负相关）——与组级“结构特征不足以可归因吃增益”同向。
- **一致**：组级 `real_features_can_eat_attributable=False`、`above_random_null_p95=False` 与本叶“门槛被 null 带吞没”判断一致。
- **补充/差别**：本叶把组级 r*≈0.331 进一步解释为“**仅够够到 2.7pp eat_bar，远不够到可归因门槛（≈null p95 7.45pp）**”，并指出“完美代理(corr=1.0)在 19 点也仅 5.32pp < 7.45pp”这一**更强的不可证结论**——这是本叶独立推理的相对增量，非与组级冲突。
- **discrepancy（数据事实）**：`f38b_w15_calib_*` 实为 window 级 `pooled_windows.jsonl`（无 step 级 `step_trace.jsonl`），与任务 description 不符；本叶据此未把 w15_calib 当 step 级来源，如实标注。

## 7. 三值状态

- 字段并集 / 类型 / per-step 判定 / “无风险字段”：**[已证实]**（脚本直算 + 逐文件证据）。
- 最小必记字段清单的“信息量排序”：**[推断]**（基于风险语义正交性论证，非实测增益）。
- “仅靠 19 点画布 2.7pp 可归因门槛不可证”：**[推断]**（基于 w52_results 数字的算术/逻辑；未做新实验复算）。
- `f38b_w15_calib` 的 step 级真实字段：**[当前不可判定]**（该目录无 step_trace，只有 window 级聚合）。

## 8. 证据文件（绝对路径）

- 脚本：`D:\eureka_agent\test_reports\f38\f38b_w52_leaf1_features_20261127T095854Z\trace_fields.py`
- 字段清单：`D:\eureka_agent\test_reports\f38\f38b_w52_leaf1_features_20261127T095854Z\fields.json`
- 运行日志：`D:\eureka_agent\test_reports\f38\f38b_w52_leaf1_features_20261127T095854Z\run.stdout.log`
- 本结论：`D:\eureka_agent\test_reports\f38\f38b_w52_leaf1_features_20261127T095854Z\NOTE.md`
- 只读引用：`...\f38b_w52_group_20261127T132000Z\w52_results.json`、同目录 `SUMMARY.md`
- 真实 trace 样例（行级）：
  - `...\f38b_w40b_arms_20261126T143105Z\c3c\step_trace.jsonl` 第 1–2 行（S3，bytes_logical 1287/1402，全字段可见）
  - `...\f38b_w40b_arms_20261126T143105Z\tB1b\step_trace.jsonl` 第 1–2 行（S2，propensity=null）
