# R17-A3 · W16 续接报告 —— 补偿式扇出 v2（offset 71）

> 角色：**R17-A3 叶 W16**（live 测量，续接）。拉起方 = R17-A group lead（中层）。
> 唯一入口：`test_reports/_harness/test_entry_adapter.py`（F40）。证据根：`test_reports/r17/paired/w16/**`。
> 纪律：G0（lelouch/Zero）→ popper-sword → popper-sword-coding；先布探针后判定；红归因锚；四值；探测候选 ≠ 结论。

## 0. 召回台账（每节点）
| 节点 | G0 / TSL / M4 | 卡/条款 | 产物 | 证据 |
|---|---|---|---|---|
| N0 启动 | G0 leaf / TSL（未触发）/ M4=不适用（单线） | 先布探针后判定 | offset-71 复核 + 器械改造 | 本报告 §1/§2 |
| N1 前置 | 同上 | 步骤②（观测/基线） | env readback PASS | `arms/instrument/window_readback_w16v2.json` |
| N2 BatchA | 同上 | 四值 + 器械自检 | 10 C2 attempts / 0 gate | `batchA_v2_summary.json`, `cases/**` |
| N3 收口 | 同上 | 清理纪律（PID 树） | 释放 + 残差 | `run_r17 --stop` PASS |

**M4＝不适用**（单线）；**TSL＝已召回未触发**（共享 23336/8770 只读 attach、未重启，owner 10508/23188 前后一致）。

---

## 1. 新 env readback —— PASS
| 键 | 注入 | 父进程实测 | 3 子进程 |
|---|---|---|---|
| EUREKA_LEASE_TTL_MS | 180000 | 180000 ✓ | ✓ |
| EUREKA_TASK_MAX_DEPTH | 3 | 3 ✓ | ✓ |
| EUREKA_MAX_TOOL_ROUNDS | **12** | 12 ✓ | ✓ |
| EUREKA_MAX_MODEL_CALLS | **16** | 16 ✓ | ✓ |
判定：`window_readback_w16v2.json` value=**PASS**，kernel /healthz=200。

## 2. 新提示词（v2 补偿式）与器械事故
- `tree_prompt_longwindow_v2`（净模块 `_harness/w16_v2_prompt.py`）：root ①同一消息并发 3 task；②读回 child `grandchild_ids`；③**补偿**：子<3 或 孙<6 时继续补发 `TREE-TOPUP` 直到满足；④尽力 depth3（每孙再发 1 task，被 `task_depth_exceeded` 拒绝则退回 1+3+6=10）；⑤root `ping -n 70`；⑥≥1800 字长流式总结。prompt_len=3808；含 ping-70 / TOPUP / depth3 容错。经 monkey-patch 注入到已加载的 `stop_pilot_r17.tree_prompt_longwindow`。
- **器械事故（如实登记，D-T2/流程）**：一次用 PowerShell `Get-Content | -replace | Set-Content -Encoding utf8` 做替换，PS5.1 以 GBK 读取 UTF-8 源 → `stop_pilot_r17.py` 中文串被不可逆污染（py_compile 在 line149 报 unterminated）。
  - **恢复**：从 `__pycache__/stop_pilot_r17.cpython-313.pyc`（1:50 快照，含 offset 参数化+v1）**无源加载**；v2 由 `w16_v2_prompt.py` 以 monkey-patch 注入。污染源保留为 `stop_pilot_r17.py.CORRUPT_20261120`（取证用，未删）。
  - **教训**：UTF-8 源必须用 `edit` 工具改，禁用 PS `Set-Content` 回写。此事故不影响本轮计时/判据（v2 逻辑以净模块重写并已加载验证）。

---

## 3. Batch A（可靠性，C2 × 10）—— **gate 0/10 → BLOCKED**

| case | kernel_sessions_at_gate | DOM max_node | gate reached | 失败原因 |
|---|---|---|---|---|
| w16a2-001 | 10 | 9 | 否 | gate_not_reached |
| w16a2-002 | 5 | n/a | 否 | root_not_resolved |
| w16a2-003 | 12 | 8 | 否 | gate_not_reached |
| w16a2-004 | 14 | 6 | 否 | gate_not_reached |
| w16a2-005 | 3 | 1 | 否 | root_idle_before_gate |
| w16a2-006 | 9 | 3 | 否 | gate_not_reached |
| w16a2-007 | 21 | 3 | 否 | gate_not_reached |
| w16a2-008 | 17 | 1 | 否 | gate_not_reached |
| w16a2-009 | 14 | 1 | 否 | gate_not_reached |
| w16a2-010 | 10 | 1 | 否 | gate_not_reached |

- **gate 命中 0/10（<5/10）→ 按 A 规则停，不进入 B。** 无有效样本 → n=0；`<300ms` 本轮**不可判定**（上一轮唯一 C2 分解 D_total=638.4ms，n=1 无统计力）。

### 3.1 三层数量对照（关键发现，来自第二证据源）
| 层 | 范围 | 证据 |
|---|---|---|
| kernel sessions | 9–21（7/10 ≥10） | `kernel_session_count_at_gate` |
| agents.db 子树行 | 11–16 | agents.db `sessions` 父链子树计数（007=11, 001=16） |
| **DOM node_count** | **1–9（从未 ≥10）** | `poll_trace_summary.max_node` |

⇒ **模型扇出不是瓶颈**：v2 把 kernel 会话抬到 10–21（补偿+depth3 生效），但 **DOM 面板只渲染 1–9**。瓶颈在 **kernel→agents.db→DOM 的登记/渲染链**（承 W14 R-PANEL），**不是模型欠扇出**。父层 W16 的 1/7 主因判断（模型欠扇出）被本轮证伪/修正。

### 3.2 运行内退化（异常候选，未定论）
- chunk1（001–005）DOM 曾达 8–9；chunk2（006–010，给到 ~104s 观察）DOM 反而 1–3。
- 两种待分假设（**均为候选，不作结论**）：① 产品面板登记/渲染 fail-closed（R-PANEL，永久截断）；② 本 dev 实例/面板状态随多 root 累积而退化（可经「重建 dev 实例/切 current scene」恢复）。
- 区分实验（未做，建议父层裁决）：仅重启 dev（保 kernel/bridge）后跑 1–2 C2；若 DOM 回到 8–9 → 属状态退化（可周期重建换 n）；若仍 1–3 → 属产品 R-PANEL。

---

## 4. `<300ms` 判定 / 物理剩余
- 本轮无 gate/无有效样本 → **不可判定**；不报产品红/绿。上一轮唯一 C2（v1）=638.4ms（未达 <300，n=1）。
- 物理剩余：Batch A 已用 10/10；**Batch B 未进入**（0/10 < 5/10）。

## 5. 清理 / 越界自查
- `run_r17 --stop` **PASS**：residue=[]；5244/9404/23404/23405/8782/23343 **FREE**；共享 23336(10508)/8770(23188) owner 未变、未重启；他线 dev-59 5232(5160)/8779 未触碰；avail 13837MB。
- 写面：仅 `test_reports/r17/**`（含 `_harness/w16_v2_prompt.py` 新增、`kernel_launcher`/`timing_decomp` additive env）+ `OFFSET_REGISTRY` append；**未写**产品/public/主进程/核/桥/current-note。污染恢复仅动 `_harness` 内 `stop_pilot` 源（保留 `.CORRUPT` 备份）。

## 6. 结论
**BLOCKED(fanout_reliability)**（A=0/10 gate；附统计）。**修正归因**：可靠性缺口不在模型扇出（kernel 10–21），而在 **DOM 面板的登记/渲染链**（kernel≫db≫DOM），并观察运行内退化。**不调 gate、不充数**。建议父层：先做 §3.2 的 dev-重启区分实验，据此决定「周期重建实例换 n≥21」还是「立案 R-PANEL 产品闭环」，再做 Batch B。
