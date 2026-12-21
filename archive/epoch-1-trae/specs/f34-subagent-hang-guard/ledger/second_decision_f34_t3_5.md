# 二次裁决草案 · SD-f34-idempotency（T3-5 / N13 · D_proj <300ms 的可达性）

> **类型**：条件升级 R 的独立二次裁决草案（不裁、不执行；等待人类裁决）。
> **触发**：`s5-finalization/ledger/decision_reconciliation/second_decision/00_README_zero_R.md §三` 登记的条件 —— 「三档测量后仍存在无法由三条原则裁定的设计分叉（含 >秒级滞后 + 架构级取舍）」。
> **来源**：F34-TAIL 测量叶（2026-11-08，dev-47 / offset 47）+ N13-FIX。
> **性质**：只呈证据、选项、代价、推荐；**不自行裁决**，不改产品/契约。

---

## 一、背景（测量结论，证据见 §六）

1. **N13「D_total ≥1s」缺陷线已不再越过**（N13-FIX + 本叶复测）：
   - general `n=11`：D_total min 282.2 / p50 345.7 / p95 415.3 / **max 419.1ms**，**11/11 <1s**。
   - extreme `n=11`：D_total min 153.2 / p50 502.4 / p95 585.8 / **max 616.9ms**，**11/11 <1s**。
2. **`<300ms`（人类无感目标）未达**：
   - D_total：general **2/11 <300ms**、extreme **1/11 <300ms**（合计 3/22）。
   - D_proj：general p50 690.7 / max 756.7ms（**0/11 <300ms**，11/11 <1s）；extreme p50 1127.4 / **max 1292.9ms**（**0/11 <300ms**，仅 3/11 <1s，**8/11 ≥1s**）。
3. **结构性下限（关键）**：`D_record` 在全部有效样本中**恒为负**（general −374…−296ms；extreme −702…−349ms），即 `terminalProjection.confirmedAt`（record 落戳）**早于**核 `message.completed`；而终态帧发射相对 record 仍晚约 0.3s，随后才是 IPC 投递 + React commit。⇒ `D_proj = t_ui − t_record` 包含「record→帧发射→IPC→commit」的固定链时延，**与渲染层优化无关**，渲染层已在上批（N13-FIX）把 D_proj 从 ~5.1s 压到 ~0.7–1.3s。

---

## 二、核心问题（要人类裁的那一件事）

> **`<300ms` 是对 `D_total`（人类可感主指标）的硬目标，还是要对 `D_proj`（record→UI）也硬 <300ms？**

- 若是前者：当前已接近/局部达标（D_total 3/22 <300ms、22/22 <1s），继续在渲染层做**无语义变更**的 commit 降噪即可，不需设计分叉。
- 若是后者：`D_proj <300ms` 在**现有跨进程时序语义**下**结构不可达**（record 落戳固定早于帧可消费时刻 ~0.3s+），必须改「`confirmedAt` 落戳语义 = 帧可被 renderer 消费的时刻」，这是**跨进程时序语义/契约级**变更，需 s0601 + 人类裁决。

---

## 三、选项与代价

| 选项 | 内容 | 代价 / 风险 | 是否动契约 |
|---|---|---|---|
| **A（现状 + 分段口径）** | 保留 `confirmedAt` 现有语义；`<300ms` 只作 `D_total` 目标并显式分段上报 D_record/D_proj；D_proj 作诊断，不单独判红 | 放弃「D_proj <300ms」硬指标；D_proj extreme 8/11≥1s 作为既有残差登记 | 否 |
| **B（record 落戳对齐帧可消费时刻）** | 把 `terminalProjection.confirmedAt` 改为「帧可被 renderer 消费」时刻（或新增 `rendererConsumableAt`），主进程/桥/渲染层同批适配 | 跨进程时序契约 MINOR 变更 + Geass + 回归（TerminalRecord 全部消费者：f34/f27/f39/模块12）；改变「record 早于 kernel idle」既有事实语义 | **是**（s0601） |
| **C（预终止态 / 乐观预投影）** | 在 record 确认前先发 `pre_terminating` 非终态预投影，把「人类可感」从 D_proj 移到「预投影出现时刻」；record 后转终态 | 引入预终止态状态机（w3i design §2.7）；必须显式、非终态、不得伪装；与「2G/预终止态」讨论合并 | 可能（UI 状态/事件） |
| **D（口径澄清，配合 A）** | 明确 `<300ms` 施加于「record 已确认后的 UI commit 段」，并给 `D_record` 设独立上限（当前 −296…−702ms 说明 record 段本就快） | 仅口径，零代码 | 否 |

---

## 四、推荐（不裁，供人类选择）

- **短期推荐 = A + D**：`<300ms` 作为 **D_total** 目标 + 分段口径；不把 D_proj 强判红。理由：D_total 已 22/22 <1s，D_proj 的 fixed chain latency 是跨进程结构事实，渲染层已无「无语义变更」的压缩空间。
- **若人类坚持 `D_proj <300ms` 硬指标 → 选 B**（跨进程时序语义，s0601 + 人类裁决），并保留 **C** 作为重尾/预终止态的补充。
- **不推荐**在未裁 B/C 前，由执行叶自行改 `confirmedAt` 语义或用预终止态「凑绿」——那会改变设计取舍且可能伪装终态。

---

## 五、影响与不裁后果

- **影响面（选 B/C 时）**：`terminalProjection.confirmedAt` 语义 → TerminalRecord / RootTerminalRecord 消费者（f34 guard、f27 集群树、f39 投影、模块12）；预终止态 → UI 9 态状态机与 N13/T3-5 判据。
- **三原则无法裁定**：第 2 原则（人类无感）与第 3 原则（预终止态仅在技术幂等尽头）在「D_proj 固定链时延」上冲突，需人类在「改时序语义」与「接受 D_total 口径」之间取一。
- **不裁后果**：`<300ms` 目标持续未达；`D_proj extreme 8/11≥1s` 作为既有残差登记；**T3-5 闭合仍不成立**（需人类对 <300ms 与预终止态口径裁决）。本草案**不阻断** D_total 已达标与一般/极端双档测量证据。

---

## 六、证据入口

- 测量聚合：`test_reports/f34/w3i/f34tail/summary.json`（分位数 + <1s/<300ms 计数）。
- 明细 timeline：`test_reports/f34/w3i/f34tail/{general_t1,general_t2,general_t3,extreme_t1,extreme_t2,extreme_t3,reload_a1,reload_a2,reload_a3,repeat_a2,repeat_a3}/timeline.json`。
- F40 证据：`test_reports/f34/w3i/f34tail/*_f40/`（九件/案）。
- 前序：`.trae/specs/f34-subagent-hang-guard/ledger/n13_fix_brief.md`；`test_reports/f34/w3i/w5l5c/n13fix/**`。

---

*SD-f34-idempotency｜2026-11-08｜只呈裁不执行｜<300ms 对 D_total 还是 D_proj｜A+D 短期 / B 需 s0601 / C 需预终止态｜不动 confirmedAt 语义、不凑绿*
