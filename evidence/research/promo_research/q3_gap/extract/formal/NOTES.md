# R3 · spec `[V]` + 治理台账 human 事件 · 提取说明（NOTES）

> 叶 R3（本文件只读声明与口径，不宣称全局闭合）。截止 2026-12-07。
> 写面：仅 `test_reports/promo_research/q3_gap/extract/formal/`。
> 产物：`decisions_formal.json`（结构化）+ 本文件 + `extract_formal.py`（可复算）。

## 一、结论速览

| 项 | 值 |
|---|---|
| spec `[V]` 唯一决策点（开发侧 `.trae/specs`） | **69**（25 个 spec.md） |
| spec `[V]` 唯一决策点（产品侧 `.eureka/specs`，去重后） | **47**（8 个 spec.md） |
| **spec `[V]` 唯一决策点合计** | **116** |
| 其中「已裁」明证 | **53**（行内高置信 **32** + spec 扫描中/低置信 **21**） |
| 其中「被推翻」明证 | **5**（全部 spec 扫描，中/低置信） |
| 其中「未明确」 | **58**（≠ 未裁；只是无明证标记） |
| 治理台账真实非探针 human 决策（按 submission） | **8**（同决策重提去重后 **6** 个 distinct 决策） |
| 治理台账 borderline（单列，未计入） | 2 |
| 跨源精确重复（spec↔gov） | **0** |
| **去重后 L1 正式裁决** | **122**（116 + 6 distinct）／按 submission 口径 **124**（116 + 8） |

## 二、spec `[V]` 口径与去噪

- **只读 `spec.md`**（不读 topology/tasks 里的 `[V]` 引用）。
- **排除**：`.eureka/specs/_template`（模板占位 1 行）；产品侧双版本 `eureka-prokaryon` 与 `F701_eureka-prokaryon` 视为同一组 V1–V6，仅保留后者（省 6）；`.anchors/specs` 副本未读（受保护，按与 `.eureka/specs` 同源不另计）。本仓无 `_freeze` 重复目录（`f24-beta-final-freeze`/`unfreeze-tune-anchor-purification` 是任务名，不是重复副本）。
- **[V] 节点识别**：表头含 `[V]` 的表，或标题含 `[V]` 且含「价值/节点」；`[P]/[V]` 任务表只计行内真带 `[V]` 的行；另加少量内联 `[V]` 闸门（清单见脚本 `INLINE`）。
- **按 spec + V-id 去重**：同一 spec 内同一 V 编号的多张表（汇总表/明细表/回退矩阵）合并为 1 个决策点。这是 116 而非「字样数」的关键：全量 `[V]` 字样约 1,388（dev）/428（product），去噪到 spec.md 后仍含大量引用与重复表。
- **层级**：spec `[V]` 均为 L1 正式裁决（定义即双闸门形式裁决）。表中「执行态」不等于「声明态」——声明是本体，执行态另判。

### 状态（已裁/被推翻/未明确）诚实边界

- **行内高置信**：`status_source=row`，即该 V 行所在单元格里直接写了 `已裁=…/已批准（日期）/被推翻/实测推翻`。产品侧 27 条、开发侧 5 条（合计 32 条已裁，0 条被推翻）。
- **spec 扫描中/低置信**：`status_source=spec_scan`，在 spec 全文里按 V-id 边界匹配 + 过去的裁决/拒绝关键词 + 日期。噪声来源：回退矩阵（「V1/V2/V3/V4 裁决推翻当前规划」是**条件式回退路径**而非已推翻）、门禁描述（「GN-004 通过」「拒绝必须带理由」）、同 spec 相近编号（已用词边界 `(?![0-9A-Za-z])` 降低 V2↔V2b 混淆）。**已知可疑**：f29 V2（易与 V2b 混淆）、f30 V5/V5b/V5c（扫描命中通用交接状态行）、f9 V1（命中含「已批准」的行却曾误判）、f38 V1 / f39 V3 / product F701 V1/V4（多为回退/重开语境，可能真也可能误）。
- **「未明确」≠「未裁」**：58 条无任何明证，既不能判已裁也不能判未裁；下游如需要精确执行态，须逐点读 spec 裁决记录（GAP 亦指出「执行级需再判」）。

## 三、治理台账 human 事件口径

- 源：`modules/模块3_控制面闸门/data/submission_events.jsonl`，**4,545 行 / 1,026 submission**。
- 漏斗：含 `human_approved/rejected` 的 submission 860 → 剔 `skip_human_review` 自动批准 −230 = 630 → 剔非 `source=human`（madoka/madness 预授权） −28 = 602 → 剔机制探针 **−590** = **12 候选** → 人工判读：**8 GENUINE / 2 BORDERLINE / 2 PROBE**。
- **与 GAP 的 44 差异**：GAP 的机器漏斗只剔到 44（保守），本叶把探针签名扩到 `f13t/f42w8/e27/f7-live/cosmology/adhoc/debug/c19-an/verify-adjudication/f24w1b` 等，故候选降到 12；人工再判后真实数与 GAP「~10–12」同带。
- **去重单位**：按 `submission_id`（不是事件行）。同一决策的多次重提（f27 IPC 契约 1.0.0 提报 3 次：`…20261017 / …20261020 / …20261020b`）在 `genuine_dedup` 合并为 1 个 distinct 决策（保留首提日期，`resubmissions` 记录其余）。

### GENUINE（8 submission / 6 distinct 决策）

| 决策 | submission | 日期 | decision | target |
|---|---|---|---|---|
| F21 M4 ide_panel IPC MINOR | `F21:M4:contract-minor-01` | 2026-10-09 | rejected | public/schema/ide_panel/ipc.schema.json |
| f23 U0 question-reply MINOR | `f23-e5b3-u0-question-reply-minor-20261017` | 2026-10-17 | rejected | public/interface_stub/U0_kernel_adapter.pyi |
| f27 cluster IPC 契约 1.0.0（3 重提=1 决策） | `f27-cluster-ipc-v1.0.0-20261017`(+`…20261020`/`…20261020b`) | 2026-10-17 | approved | public/schema/subagent/subagent_cluster_actions.schema.json |
| f36 kernel sidecar 契约 1.0.0 | `f36-kernel-sidecar-1.0.0-20261020` | 2026-10-20 | approved | public/schema/kernel/kernel_sidecar.schema.json |
| m13 TerminalRecord 契约 1.1.0 | `m13-terminal-record-1.1.0-20261023` | 2026-10-23 | approved | public/schema/subagent/subagent_cluster_actions.schema.json |
| f27-r6 blackbox clusterTree snapshot | `f27-r6-blackbox-cluster-tree-20261025` | 2026-10-25 | rejected | public/schema/blackbox/snapshot.schema.json |

### BORDERLINE（单列，不计入 6）

- `ADV-E-COORD-T36-001-B-L2-BLOCK`（2026-10）— 跨支线协同「阻塞穿透 L2」上送；为真实协调信号但非项目内容裁决（rejected）。
- `adv-gn004-lane-20261025-01`（2026-10-25）— GN-004 三实例「身份自报」测试任务的处理口径（元/测试任务，rejected；rationale 却写「批准」，账本自相矛盾，存疑）。

### 人工判为 PROBE（机器候选里剔除）2 条

- `ADV-20261017-01`（用户「试一下发起一个裁决」通道试用）
- `adv-20261008-f20-600s-exemption-01`（F20 活测单轮 600s 时长豁免，测试装置）

> 另：F7-live policy schema 三笔（target 落 public/schema 但标注「F7 联合活测」）被归 PROBE；若按「最终是否产出真实契约」口径可争议，见存疑。

## 四、交叉对账

- spec `[V]` 与治理台账**无精确重复**：治理项是「契约提交事务」（Geass 落 public/schema），spec `[V]` 是「双闸门价值裁决」，对象与形态不同。
- 潜在同族（**不扣减**，仅提示）：`f27-cluster-ipc` 契约 ↔ `f27-agent-cluster-tree` spec 的 `[V]`（F1 标签预算 / F5 呼吸态阈值）——**主题不同**；`f27-r6` blackbox snapshot ↔ `f9-blackbox` spec 的 `[V]`（P0/P7/R22/闭合）——**主题不同**；`f23 U0` 契约 ↔ `f23-ac-paradigm-migration` 的 V-f23-1..4——需人工确认是否同一决策（默认按不同处理）。`f36`/`m13`/`F21 M4` 无对应 spec.md。
- 故 `cross_source_overlap_detected = 0`；`L1_formal_deduped_distinct = 116 + 6 = 122`。

## 五、存疑 / 未闭合（交主线程）

1. **spec 执行态为启发式**：53 已裁 / 5 被推翻 / 58 未明确 中，仅 32 条为行内高置信；其余需逐点读裁决记录。已知可疑点见二节。
2. **治理候选阈值**：本叶探针签名比 GAP 更宽，候选 12（GAP 44）；若主线程要覆盖 GAP 的 44 口径，需把 F7-live/E27 等「活测但可能产出真实契约」的条目重新人工复核。
3. **f23 U0 rejected 但 rationale/why 称「已批准」**：账本自相矛盾，需回溯 `note`/变更档确认真实终态。
4. **verdict 判读依赖人工**：GENUINE/BORDERLINE 由本叶人工标注（`verdict` + `verdict_reason`），非机器可判；建议下游抽样复核。

## 六、复算

```
python test_reports/promo_research/q3_gap/extract/formal/extract_formal.py
# -> extract/formal/decisions_formal.json
```
