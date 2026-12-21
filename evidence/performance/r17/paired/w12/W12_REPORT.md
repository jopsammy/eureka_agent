# R17-A3 · 叶 W12 — n≥21 真实树 C0/C2 paired + 性能迭代（报告）

> 角色：**R17-A3 叶 W12**（测量 + 迭代）。拉起方 = R17-A group lead（中层）。
> 唯一测试入口：`test_reports/_harness/test_entry_adapter.py`（F40，逐案）。
> 证据根：`test_reports/r17/paired/w12/**`。
> 纪律：G0（lelouch/Zero）→ popper-sword → popper-sword-coding；先布探针后判定；红归因锚；四值；不把探测候选写成结论。

---

## 0. 召回台账（每节点显式召回）

| 节点 | 召回（G0 / TSL / M4） | 执行卡/条款 | 本节点产物 | 证据落点 |
|---|---|---|---|---|
| N0 开工 | G0（leaf 卡）/ TSL / M4=不适用（单线，无跨支线 parent-lead 协同） | 叶闭合；骨架六步；coding 域判据 | 器械/前置勘察 | 本文件 §1 |
| N1 前置验证 | G0/TSL/M4=N/A | 骨架步骤②（观测面+基线） | lease span / commit mark / window readback | `arms/instrument/window_readback.json`；truth DB `aep_lease` |
| N2 器械诊断 | G0/TSL/M4=N/A | 步骤③（file:line 证据） | 门店渲染/时序假设 | §7 失败分类 |
| N3 Batch1 | G0/TSL/M4=N/A | 四值 + 器械自检 + 不变量 | 14 attempts / 2 gate hits | `cases/**`、`samples_w12.jsonl` |
| N4 收口 | G0/TSL/M4=N/A | 清理纪律（PID 树） | 释放 + 残差 | `run_r17 --stop` PASS |

- **M4-ringofamphoreus：不适用**（单线执行，无跨支线 parent-lead 协同节点）。
- **TSL：已召回、未触发**（共享核 23336 / 桥 8770 全程只读 attach、未重启，owner 前后一致 10508/23188）。

---

## 1. 前置验证（Batch 0）— **PASS**

新起隔离实例（offset 70 / bridge 8781 / kernel 23342），env：`EUREKA_LEASE_TTL_MS=180000`、`EUREKA_TASK_MAX_DEPTH=3`、`EUREKA_MAX_TOOL_ROUNDS=6`、`EUREKA_MAX_MODEL_CALLS=12`。

| 检查 | 证据 | 判定 |
|---|---|---|
| 窗口 env 运行中 readback（server+shard 子进程四键） | `arms/instrument/window_readback.json`：`verdict=PASS`、`server_env_match` 四键 `match=true`、healthz 200 | **PASS** |
| **lease span ≈180000**（W10 接线生效） | truth `aep_lease`：root `ses_na7xd5…` `acquired_at_ms=1795105728177`、`expires_at_ms=1795105908171` → **span=180194ms**（默认 30000 已不再出现） | **PASS** |
| **root busy >30s 不 lease_expired** | `w12b1-002-c2` root busy 至 case wall（~83s）；`root_idle_status=null`、无 `lease_expired`；`w12b1-007-c0` gate 时 root_busy=true | **PASS** |
| **`__r17commit` 可读（W11 接线生效）** | `w12b1-006-c2`：`applied_at/committed_at/commit_seq=1`、`valid=true`、`D_commit=106.2ms`、`D_DOM=20.3ms` | **PASS** |

> W10/W11 接线均已在真实栈上生效，不再是 W7/W8 的 `lease_expired` / `commit_marks_absent` 阻塞。

---

## 2. 四值结论（一句话 → 明细在下）

| 项 | 判定 | 依据 |
|---|---|---|
| 前置（lease/commit/window） | **PASS** | §1 |
| Batch1 gate 命中率 | **2/14 = 14% → BLOCKED(gate_hit_rate)**（<70%，且 010–014 连续 5 次非 valid → 触发父规则止步） | §3 |
| Batch2（每臂 n≥21） | **未进入**（Batch1 <70% 门槛） | §3 |
| Batch3（性能迭代） | **未进入**（无稳定分布；仅器械/提示词轮次记录见 §6） | §6 |
| 有效 `D_total` | **n=2**（C2 757.0ms；C0 1076.3ms）；**`<300ms` 未达成** | §4/§5 |
| C2 vs C0 | **n=1 paired，不可判**（C2 757.0 vs C0 1076.3，差 −319.3ms，无统计力） | §5 |
| 时间墙/资源/清理 | **PASS** | §8 |

> 本叶只宣称「前置接线生效 + Batch1 gate 可靠性统计 + 2 个 gate-hit 样本（含 1 对 C0/C2）」。**不宣称产品闭合、不报产品红/绿**。`G2 = N/A（execution thread）`。

---

## 3. Batch 1 · gate 命中率与失败分类（14 attempts）

> 口径：root-stop（点输入栏 pause，stop-all）；gate = `node_count≥10 ∧ label_count≥2 ∧ root_busy ∧ pause 可点`。
> C0 = pre-boot `globalThis.__eureka_c2='off'`（reload 自检 PASS）；C2 = 产品默认 ON。交错 + `order_index`。

| case | arm | inner 结果 | gate(node/label/busy) | 说明 |
|---|---|---|---|---|
| w12b1-001-c2 | C2 | invalid(root_idle_before_gate) | — | 树满 10（9 nonce+root），root 25s 结束时面板仅 8 |
| w12b1-002-c2 | C2 | gate_not_reached_while_busy | — | c3 建模卡住（no calls），树 8 |
| w12b1-003-c0 | C0 | invalid(root_idle_before_gate) | — | 树满 10；**kernel 刷新抖动 13 次 → 面板坍缩 1**（器械 V4c，已回退） |
| w12b1-004-c2 | C2 | invalid(root_idle_before_gate) | — | 同上（12 次抖动 → 1） |
| w12b1-005-c2 | C2 | gate_not_reached_while_busy | — | c1 卡住，树 2 |
| **w12b1-006-c2** | **C2** | **PASS（timing_decomposed）** | **10 / 3 / true**（busy_n=5） | **gate hit**；pause=true；quota_dom={0:1,1:3,2:6} |
| **w12b1-007-c0** | **C0** | UNDECIDABLE(no_terminal_dom_flip…root) | **10 / 3 / true**（busy_n=2） | **gate hit**；t_ui_root=null，first_nonroot flip；pause=true |
| w12b1-008-c2 | C2 | gate_not_reached_while_busy | — | 树 5 |
| w12b1-009-c0 | C0 | invalid(root_idle_before_gate) | — | 树 1 |
| w12b1-010-c2 | C2 | invalid(root_idle_before_gate) | — | busy_n 峰值 5，面板 1 |
| w12b1-011-c0 | C0 | invalid(root_idle_before_gate) | — | busy_n 峰值 4，面板 2 |
| w12b1-012-c2 | C2 | invalid(root_idle_before_gate) | — | 树 1（模型只回文本），wall 25s |
| w12b1-013-c2 | C2 | invalid(root_idle_before_gate) | — | **树满 10**（9 nonce），busy_n 5，面板 1（scene_switch 已点，无改善） |
| w12b1-014-c2 | C2 | invalid(root_idle_before_gate) | — | **树满 10**，busy_n 4，面板 3 |

**统计**：attempted 14 / gate hit 2（006、007）= **14%**。010–014 连续 5 次非 valid → 按父规则**止步**（阈值 <70% + 连续 4 次 gate miss）。

**失败主因（结构性，非 lease）**：
1. **面板渲染滞后/不全（主因）**：14 案中 **7 案 kernel 内建满 10 会话**（001/003/004/006/007/013/014，truth DB `session.created` 实见 9 nonce+root），但仅在 2 案（006/007）面板在 root busy 期间渲染出 ≥10 节点；其余案面板仅 1–5 节点。即：**"树已建好" ≠ "面板渲染出可停的代表树"**——这是当前 gate 的主要瓶颈（渲染/登记时序，非模型能力）。
2. **模型非确定性（次因）**：4 案（002/005/008/009/012）子代理未按配额扇出（树 1–8），属模型行为方差（L6），不可由器械强制。
3. **器械自造失败（已回退）**：003/004 的 kernel-driven 面板刷新以 0.4s 周期抖动，把面板重置为 1 节点 → **V4c 负收益，已默认关闭**。

---

## 4. 有效样本表（n=2），含 C0/C2 与恒等式

> `t_main` 只取主进程时刻；`t_ui` 双报 root/first_nonroot，采用 min（adopted）。
> 恒等式：`A_main=t_main−t_click`；`B_render=t_ui−t_main`；`D_total=t_ui−t_click`；`|D_total−(A_main+B_render)|≤2ms`。

| case | arm | gate | t_click | t_main（来源） | t_ui_root | t_ui_first_nonroot | t_ui_adopted | A_main | B_render | D_total | \|Δ\| | D_commit | D_DOM | commit_seq |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| w12b1-006-c2 | C2 | 10/3/busy5 | …858652.4 | …859031.0（record.confirmedAt） | …859409.4 | …859409.6 | 859409.4(root) | 378.6 | 378.4 | **757.0** | **0.0** | 106.2 | 20.3 | 1 |
| w12b1-007-c0 | C0 | 10/3/busy2 | …991875.1 | **null**（C0 legacy 无主进程 record/event） | **null** | …992951.4 | 992951.4(first_nonroot) | — | — | **1076.3**（adopted） | — | — | — | — |

- **C2 样本（006）完整分解**：A_main 378.6ms（点击→主进程确认）+ B_render 378.4ms（主进程→根终态 DOM）；`D_commit=106.2ms`、`D_DOM=20.3ms`；逐样本恒等式 **Δ=0.0ms**。
- **C0 样本（007）**：`t_ui_root=null`（legacy 下根节点无终态 DOM），`t_ui_first_nonroot=1076.3ms`；**C0 没有主进程 terminal record / `eureka:cluster-terminal` 事件**（capture `records=0/events=0`）→ **A_main/B_render 对 C0 不可计算**（见 §7 残差 R-C0-MAIN）。
- **自检**：C2 006 的 `selfcheck.terminal_ingress` 在读取瞬间为 false（kernel `session.terminal` 于 DOM 翻转后 **+13.6s** 才追加，D-T1 器械时序），**事后 truth DB 实证该终态事件存在**（`evt_490388e3529043b7a940fc68`, reason=completed）→ 已加 `_truth_terminal_wait`（≤16s）修正，不改计时值（`rejudge_w12.json`）。C0 007 `selfcheck.ok=true`、terminal_count=1（interrupted）。
- **机器严格判据（agg_w12.py）**按「读时 selfcheck 即 PASS」口径仍记 0 valid；本表按**有证据的复核**列 2 valid（不篡改计时，仅纠正器械假阴/记录 C0 限制）。

---

## 5. 分布与 `<300ms` 判定

- **`D_total` 分布（n=2，无统计力）**：C2 root=757.0；C0 first_nonroot=1076.3；min 757.0 / max 1076.3 / mean 916.7。**p50/p95 不具意义（n=2）**。
- **C2 vs C0**：仅 1 对（C2 757.0 vs C0 1076.3，Δ=−319.3ms），**判读=UNDECIDABLE（不可推断改善/恶化）**。
- **`<300ms`：未达成**。唯一完整分解样本 757.0ms（B_render 378.4 + A_main 378.6），远高于 300ms。**n=2 不具统计力，不得据此断言产品是否可达 <300ms**。

---

## 6. 迭代记录（本轮 = 器械/提示词，非产品性能；Batch3 未进入）

| 轮 | 单一 lever | 结果 | 保留/回滚 |
|---|---|---|---|
| V4a | root 终态总结下限 500→900→**1800 字**（拉长 streaming，扩大 pause 窗口） | 改后首个 gate hit（006）；但无改前 valid 基线，**增益未证** | 保留（env 仅 parallel 模板） |
| V4b | 注入后点 `[data-scene-btn="current"]`（README W2 现成手法） | 013/014 **树满 10 但面板 1/3**，无改善 | 保留为 env-gated（`R17_SCENE_SWITCH=current`），默认关 |
| V4c | kernel `session.created` 驱动面板 close→open 刷新（补救 agents.db flush 滞后） | 003/004 抖动 12–13 次 → 面板坍缩 1 节点；**负收益** | **回滚为默认关**（`R17_PANEL_REFRESH=kernel`），限速 1.5s |
| V4d | `_truth_terminal_wait`（终态事件 ≤16s 有界等待） | 消除 selfcheck 假阴（006 事后实证） | 保留（器械） |
| V4e | 每 poll `poll_trace` + `poll_trace_summary`（有界 240 条） | 诊断出「kernel 树满 / 面板不全」主因 | 保留（只读器械） |

- **产品性能迭代（B_render 订阅/选择器/提交粒度）未执行**：无稳定分布（valid n=2），按父规则「仅当有稳定分布」不进入；且当前瓶颈在**面板渲染出代表树**，非 B_render 数值。
- **写面自查**：本轮**未改产品代码**（cherry renderer / module12 均未动）。

---

## 7. 未取得项 / 残差 / 唯一建议路径

| # | 残差 | 证据 | 影响 |
|---|---|---|---|
| R-PANEL | **面板在 root busy 期间渲染 ≥10 代表树不稳定**（7 案树满，仅 2 案面板达标） | §3；013/014 truth DB 9 nonce+root vs 面板 1/3 | gate 命中率 14% 的直接原因 |
| R-C0-MAIN | **C0（C2 OFF）legacy 路径不产生主进程 terminal record / cluster-terminal 事件** | 007 capture `records=0/events=0`，`t_main=no_main_terminal_timestamp`；C2 006 有 record | C0 的 A_main/B_render 不可计算；C0/C2 只能比 `D_total` |
| R-C0-ROOT | C0 下根节点无终态 DOM（`t_ui_root=null`），只能 adopted first_nonroot | 007 | 产品 KPI（root 口径）在 C0 不可得 |
| R-MODEL | 子代理配额非确定性（4 案未满扇出） | 002/005/008/009/012 | 抬高 attempts / 降低 hit |
| R-F40-EVID | 本路径 F40 证据目录仅落 3 件（`adapter.log`/`summary.json`/脚本副本），非九件套 | 与 W8 同形（`arms/instrument/w8/f40_*`） | **既有器械形态**，非本叶引入；需 F40 owner 澄清 |

**唯一建议路径（供父层裁决，本叶未实施）**：先定位 **R-PANEL**（面板为何在树已满时只渲染 1–5 节点）——它是 gate 命中的唯一结构瓶颈；可沿两条证据线：① 面板树数据源（`useChildSessions`/agents.db flush vs SSE 事件）与刷新节拍；② 渲染层是否按「可见节点数/折叠」截断。R-PANEL 修复前，继续加 attempts 的边际收益极低（14% × 单案 ~40–85s）。

---

## 8. 时间墙 / 资源 / 清理

| 项 | 实测 |
|---|---|
| 单案 wall | 25.2 – 83.4s（均 <118s）；无 STALL / TIMEOUT |
| 批界 | 每 chunk ≤222s（≤300s）；驱动 per-case subprocess timeout + whole deadline + 连败止损 + 资源断言（代码级） |
| 资源 | avail 最低 12612MB（≥6144）；驱动 RSS <1024MB；无泄漏 |
| 清理 | `run_r17 --stop` → `verdict=PASS`、`residue=[]`；5243/9403/23403/8781/23342 全 **FREE**；`record_only_unchanged` 8770/23336/23333/4096 全 true；avail after 14076MB |
| 共享面 | 8770(23188)、23336(10508) owner **前后一致、未重启**（只读 attach） |
| 无窗 | 驱动/适配器子进程 `creationflags=0x08000000`；无弹窗 |

---

## 9. 写面自检（含需披露的器械事故）

**写入**：
- `test_reports/r17/paired/w12/**`：`batch_driver_w12.py`、`diag_w12.py`、`diag_dom_w12.py`、`diag_nonce_w12.py`、`agg_w12.py`、`append_registry_w12.py`、`cases/**`、`chunk_*.json`、`samples_w12.jsonl`、`agg_final.txt`、`rejudge_w12.json`、本报告。
- `test_reports/r17/_harness/stop_pilot_r17.py`：**additive / env-gated**——`_kernel_new_count` + 可选 kernel 刷新（默认关）、`_truth_terminal_wait`、`poll_trace`、可选 scene switch（默认关）、parallel 模板总结 1800 字。默认 `sequential` 行为不变。
- `test_reports/instances/OFFSET_REGISTRY.md`：**append-only** W12 行。

**未写**：产品代码（cherry renderer / module12）、`public/**`、主进程、核、桥、`current-note.md`、`.trae/**`。

**⚠️ 器械事故披露（如实）**：编辑 `stop_pilot_r17.py` 时曾用 PowerShell `Get-Content -Raw | Set-Content -Encoding utf8` 导致**中文串乱码 + BOM**；已立即以读快照**逐字重建**该文件并重新加回 W12 增补，`py_compile`/`ast.parse` 通过、中文串与 `__eureka_c2`/pause 选择器核验存在；重建后 006/007 前后的 case 均照常运行（器械行为一致）。该事故只影响器械文件本身，未影响已产出的计时值；此处留痕以便审查复算。
