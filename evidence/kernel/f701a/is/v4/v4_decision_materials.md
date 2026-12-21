# F701-a-IS · IS-CP1b / V4 人类裁决材料（P0 输出；**不替人类裁决**）

> **性质**：`IS-P0` 收口的**材料包**。本文件只提供候选、影响与推荐；**裁决权在人类**（V4）+ GN-004（独立审查）。
> **门**：V4 未过 ⇒ **不得**写 IS-P1 产品码；`FC-IS-6` = `当前不可判定`；对象模型保持 `v0 草案`。
> **纪律**：所有 SLO 数字一律 `judgement = pending`；不得用本文件把候选阈值写成"已达标/已冻结"。

## 0. 待裁决清单（编号选择题，EC-7）

| # | 问题 | 选项 | 影响 | 推荐（**非裁决**） |
|---|---|---|---|---|
| **V4-Q1** | 场景对象模型与 12 键是否按 `v0` 冻结？ | **A** 原样冻结（8 类对象 + K-1..K-13）<br>**B** 冻结但要求改键（须列出改哪个键及理由）<br>**C** 暂不冻结（IS-P1 不启动） | A/B 决定 IS-1 是否收口、IS-2 能否开工；C 使 IS 停在 P0 | **A**（桩已覆盖 7 类反例；改动会连带 IS-2..5） |
| **V4-Q2** | N 档位与每档采样数 | **A** `10/20/50/100/160/200` × 每档 **≥21** 有效样本<br>**B** 同档位但 N=200 单列（不进主表，只做路径验证）<br>**C** 减档（如去掉 160） | 影响 IS-6 工作量与统计力；减档会失去 iso 边界证据 | **A**（与 `spec §7.3` 一致；21 ≈ 可算 p50/p95 的最小可用样本） |
| **V4-Q3** | SLO 阈值 | **A** 采用 `spec §7.3` 候选表（FPS/long task/`D_commit`/label/terminal/camera）<br>**B** 放宽（逐项给新值）<br>**C** 收紧（逐项给新值） | 决定 IS-6 的 `met/not_met`；**改阈值 = 重开 V4** | **A**（候选已按 N 分档；B/C 须给出每项数值） |
| **V4-Q4** | 提交预算参数 | **A** 采用候选：P0 ≤16ms / P1 ≤8ms(p95) / P2 ≤16ms / P3 ≤16ms（超时按分片延后）<br>**B** 只冻结 P0（其余执行期调）<br>**C** 全部执行期调（不冻结） | 决定"超预算"判定与分片行为；不冻结则不得在 IS-6 判超预算 | **A**（预算不冻结 → IS-6 无法判超预算，只能报分布） |
| **V4-Q5** | 大 N 底座取舍 | **A** 保持 DOM/SVG iso + `>160` fallback（24 行窗口）<br>**B** 先做预算/裁剪（label cap、非可见延迟、动画降级）再评估<br>**C** 评估 WebGL/Canvas 重写 | C 超出 IS-P1 闭合范围（`J-IS-5` / `IS-AP9`），需先过 `spec §7.5` 步骤 1–3 | **A**（当前无证据要求换底座；B 作为 A 不达标后的下一步） |

> **裁决记录要求**：每项须写明 `decision_id`、选择、理由、日期、裁决人；写入 `decision_register.md`（最终报告包）或 PL 记录。本文件**不预填**结论。

## 1. 对象模型冻结候选（v0 → 待冻结）

| 冻结项 | 内容 | 状态 |
|---|---|---|
| 对象集合 | Node / Edge / Label / Camera / Animation / Selection / Terminal / Stats（8 类） | 候选 |
| 身份 | `Node = nodeId @ incarnation`；Edge 随子节点；Label 随节点；Terminal = `nodeId + terminalId` | 候选 |
| 版本 | `structV / stateV / displayV / edgeGeomV / edgeStateV / labelPlacementV / labelStateV / cameraV / selectionV / terminalV / statsKey` | 候选 |
| 键 | K-1..K-13（`structuralKeyOf` / `stateKeyOf` / `nodeValueEqual` / `displayKeyOf` / `edgeGeomKeyOf` / `edgeStateKeyOf` / `labelPlacementKeyOf` / `labelStateKeyOf` / `cameraV` / `selectionV` / `terminalV` / `statsKey` / `clusterTreeValueEqual`） | 候选 |
| 转义/数值 | G-1 转义（`%` `;` `|` `,` `=`）；G-2 `num2`（2 位小数） | 候选 |
| 提交矩阵 | 9 行（节点/边/placement/label state/相机/动画/选中/最小终态/结构变更） | 候选 |
| 写主 | 6 条单一写主纪律（J-IS-9） | 候选 |
| 已知差异 | `D-IS-1..6`（未转义 / 无 order digest / 比较器白名单 / overlay 非终态 / 160 边界） | 登记 |

**冻结后指纹**：对 `test_reports/f701a/is/model/{object_model.md,keys_spec.md,criteria.md}` + 桩文件计算 SHA256，写入 `checklist.md`（V4 记录）。

## 2. N 档位 / 路径 / 采样（候选）

| N | 路径（预期） | 每档有效样本 | 说明 |
|---|---|---|---|
| 10 | iso | ≥21 | 小 N 基线；禁止 worker/WebGL/窗口 |
| 20 | iso | ≥21 | 小 N 上界 |
| 50 | iso | ≥21 | 中等 |
| 100 | iso | ≥21 | N++ Phase-3 对照档 |
| 160 | iso 边界（`CLUSTER_ISO_MAX_NODES=160`） | ≥21 | 边界；须记录 `data-cluster-iso` |
| 200 | **fallback-large**（`windowLimit=24`） | ≥21 | 必须 fallback；显式 `data-cluster-omitted`；**不得**用 iso 数据冒充 |

**每档必记**：`data-cluster-iso` / `data-cluster-window-count` / `data-cluster-window-total` / `data-cluster-omitted` / `__eureka_is_force_path`（是否强制，强制不得冒充真实 n）/ env（offset、端口、核/桥、avail、RSS）/ 结果 p50·p95·max / 异常样本单列不过滤。

**采样纪律（沿用 MB §3.1）**：warmup 2 次不计入 → 连续采 ≥21 有效样本；样本间恢复基准 + 重挂载；同档同 `env_id`；不得跨 env 合并。

## 3. SLO 候选阈值（`threshold_ref = "V4-pending"`，`judgement = "pending"`）

| N | FPS p50/p95 | long task（5s 突发） | 状态-only `D_commit` p95 | label p50 | terminal `D_total` p50 | camera |
|---|---|---|---|---|---|---|
| 10 / 20 | ≥55 / ≥45 | 0 | ≤50ms | ≤8ms | <300ms | 状态-only `fit=0` |
| 50 | ≥50 / ≥40 | ≤1 | ≤80ms | ≤12ms | <300ms | 同上 |
| 100 | ≥45 / ≥35 | ≤2 | ≤120ms | ≤20ms | <300ms | 同上 |
| 160 | ≥30 / ≥25 | ≤3 | ≤200ms | ≤30ms | <450ms | 同上 |
| 200（fallback） | ≥30 / ≥25 | ≤3 | ≤80ms（窗口内） | ≤12ms | <450ms | 同上 |

> **未冻结时的正确写法**：`judgement = pending`（不是 `met`，也不是 `not_met`）。冻结后填 `V4:<decision_id>` 并重算；**不得**执行中调参（`IS-AP6`）。
> **全链要求（L-1）**：任何"收益"结论必须同时报 render / commit / paint / terminal feedback 分段，只报单段 = 可疑。

## 4. 本材料**不**包含（防止越权）

- 不包含"对象模型已冻结"的结论；
- 不包含"阈值已达标"的结论；
- 不包含"N SLO 已测"的数据（IS-6 未启动）；
- 不包含 WebGL 评估建议（`J-IS-5`：未过 `§7.5` 步骤 1–3 不得评估）；
- 不包含任何人类裁决的代替。

## 5. 建议的 V4 会签顺序（程序性，非裁决）

1. GN-004 对 P0 材料（本文件 + `model/` + `diff/` + `node_edge/` + `label_camera/` + `terminal_ui/` + `baseline/`）做**独立审查**（硬触发：对象模型冻结前）。
2. 人类对 `V4-Q1..Q5` 逐项裁决（选择题，须给 `decision_id`）。
3. 裁决落 `decision_register.md` + `checklist.md` V4 指纹 → `IS-CP1b` 状态更新。
4. **之后**才允许 CP1 写面登记与 IS-P1 产品码。

## 6. 交接（三段）

- **(1) 工程过程**：把 `spec §7.1/§7.3` 的档位/阈值转成裁决材料；补采样数、路径记录字段、预算候选、底座选项；把对象模型/键的冻结候选列出并登记差异。
- **(2) 交接状态**：V4 = `未开始`（材料就绪）；IS-CP1b = `未闭合`；IS-P1 = `未启动`。
- **(3) 最终结果**：5 个编号选择题 + 冻结候选 + N 表 + SLO 候选（`pending`）；**无人类裁决**。
