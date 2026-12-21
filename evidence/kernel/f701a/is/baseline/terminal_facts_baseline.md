# F701-a-IS · 旧 terminal facts / 渲染基线登记（只读引用；P0）

> **性质**：`IS-P0` **只读基线登记**。**不重算、不重跑、不当新证据**。
> **用途**：为 IS-2/IS-5 的设计提供「现状量级」参照，防止把基线当成"IS 已达成"。
> **纪律**：本文件任何数字**不得**写入 `FC-IS-*` 的 PASS 证据；引用时必须带来源路径与"只读"标注。

## 1. 引用来源（只读）

| 来源 | 路径 | 版本 / 状态 |
|---|---|---|
| R13.5c 直接分段 | `test_reports/f34/r13_5c/analysis/summary_r135c.json` | `campaign=R13.5c`，`generated_at=2026-11-14T03:22:31+08:00`，`n=21` |
| R13.5c 报告 | `test_reports/f34/r13_5c/report.md` | 只读 |
| R13.5c 收口 | `test_reports/f34/r13_5c/closure/commit_to_paint.json` 等 | 只读 |
| R13.5b 合并报告 | `test_reports/f34/r13_5b/report.md`、`analysis/summary.json` | 只读 |
| F701-a 已验证层 | `subs/F701-a-IS/spec.md §1.3`、`../../topology.md §十二` | 锚点登记口径 |

## 2. 本次可直接复算（只读 JSON 字段，非重跑）

> 下列数字**直接读自** `summary_r135c.json` 的 `brender.segments.*`（`n=21`）；只做字段读取与抄录，**未重算**、未重跑。

| 指标（R13.5c，brender） | p50 | p95 | min | max | 字段 |
|---|---|---|---|---|---|
| `render_end → commit` | **121.1** | 230.3 | 97.8 | 324.4 | `segments.render_end_to_commit` |
| 其中 `label_end → label_layout` | **100.8** | 150.1 | 79.3 | 170.9 | `segments.label_end_to_label_layout` |
| 其中 `label_layout → iso` | 4.9 | 31.3 | 3.5 | 32.6 | `segments.label_layout_to_iso` |
| 其中 `iso → commit` | 0.0 | 0.1 | 0.0 | 0.1 | `segments.iso_to_commit` |
| `commit → UI`（= `D_DOM`） | **36.0** | 69.3 | 27.2 | 95.2 | `segments.commit_to_ui` / `D_DOM` |
| `commit → paint` | 52.8 | **289.1** | 35.2 | 308.5 | `segments.commit_to_paint` |
| `D_commit` | 132.2 | 233.6 | 100.0 | 327.4 | `segments.D_commit` |
| `B_render` | 190.6 | 467.7 | 139.0 | 619.6 | `segments.B_render` |

**口径警告（来自 R13.5c 自身）**：`percentile_artifact.note = "p50 of a sum != sum of p50s"`，且 `identity.nature = "definitional/telescoping ... NOT a semantic proof"`。⇒ **不得**把分段 p50 相加当成端到端 p50；**不得**把端点一致性当语义证明。

## 3. 锚点已验证层引用（**未本地复算**）

| 事实 | 出处 | 本次处置 |
|---|---|---|
| label solver 中位 ≈**1.4ms** | `subs/F701-a-IS/spec.md §1.3`（标注来源 R13.5b/R13.5c raw 复算）；`../../topology.md §十二 已验证层` | **引用**，未复算；不得写成"本次实测" |
| `CLUSTER_ISO_MAX_NODES=160`；`>160` → `fallback-large`（`windowLimit=24`） | 只读代码 `view/ClusterTreeArchive.tsx:28` | 代码事实，已本地核对常量 |
| N++ 开关 `__eureka_r13_nplus` 默认 **OFF** | 只读代码 `view/ClusterTreeCanvas.tsx`（`isR13NPlusEnabled`）/ F02 变更档 | 代码事实；运行期默认值未在本轮启动 dev 验证 |
| R13 实测 `NOT_MET`（single p50 ON 439.6 / OFF 263.8） | F34 R13 变更档 / 主 spec §1.4 | **锚点引用**，未复跑 |

## 4. 这些数字**不能**说明什么（反误用）

1. **不能说明** IS 已实现对象级增量 —— 它们测的是**当前默认全树路径**（N++ OFF 时的渲染链）。
2. **不能说明** label 是唯一根因 —— `label_end→label_layout` 100.8ms 与 `render_end→label_end` 13.3ms(p50) 是**不同段**；根因归属待 MB/IS-P1。
3. **不能**拿 `commit→paint` p95 289.1ms 当"IS 优化目标"或"SLO 基线"——SLO 由 V4 冻结（`judgement=pending`）。
4. **不能**把本文件数字搬进 `evidence_manifest.json` 当 IS 证据（那是 R13.5c 的证据，不是 IS 的）。

## 5. 与 IS 设计的关系（一跳）

| IS 点 | 用到哪条基线 | 用法 |
|---|---|---|
| IS-1 | 无（纯模型） | — |
| IS-2 | `render_end→commit` 量级 | 说明"状态-only 若仍全量重算，成本在此段"；不构成判据 |
| IS-3 | `iso→commit` p50 0.0 | 说明 rails/iso 不是当前主段；不能因此跳过增量 |
| IS-4 | `label_end→label_layout` 100.8 | 说明 placement 重解代价大 → L-1/L-2 有实际意义 |
| IS-5 | `commit→UI` 36.0 | 说明"最小终态先提交"的可感知窗口量级 |
| IS-6 | 全部 | **重新测量**；本文件不替代 N 扫描 |

## 6. 交接（三段）

- **(1) 工程过程**：只读 `summary_r135c.json` 抄录 8 条分段指标；核对 `CLUSTER_ISO_MAX_NODES=160` 与 N++ 默认 OFF 代码事实；标注 anchor-only 项（1.4ms / R13 NOT_MET）。
- **(2) 交接状态**：基线登记 = `只读引用完成`；**非** IS 证据；未重跑。
- **(3) 最终结果**：本文件可作为 IS 设计输入；IS-6 必须重新测量，不得引用本文件作 SLO 判据。
