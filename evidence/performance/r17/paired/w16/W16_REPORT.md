# R17-A3 · W16 叶报告 —— 长窗 n≥21 真实树 C0/C2 paired（offset 71）

> 角色：**R17-A3 叶 W16**（live 测量）。拉起方 = R17-A group lead（中层）。
> 唯一测试入口：`test_reports/_harness/test_entry_adapter.py`（F40，逐案）。
> 证据根：`test_reports/r17/paired/w16/**`。
> 纪律：G0（lelouch/Zero）→ popper-sword → popper-sword-coding；先布探针后判定；红归因锚；四值；不把探测候选写成结论。

---

## 0. 召回台账（每节点显式召回）

| 节点 | 召回（G0 / TSL / M4） | 执行卡/条款 | 本节点产物 | 证据落点 |
|---|---|---|---|---|
| N0 勘察 | G0（leaf 卡）/ TSL / M4=**不适用**（单线叶，无跨支线 parent-lead 协同） | 叶闭合；先布探针后判定 | 环境/端口/前置勘察 | 本报告 §1；`summary_w16.json` |
| N1 器械改造 | G0/TSL/M4=N/A | coding 域：器械自检（D-T2） | offset-71 参数化（additive，默认仍 dev-70） | `_harness/*` diff |
| N2 前置 | G0/TSL/M4=N/A | 骨架步骤②（观测面/基线） | lease span 180s / 窗口 env 四键 / key 注入 / readiness | `arms/clean/gate/{kernel_launch,readiness}.json` |
| N3 采样 | G0/TSL/M4=N/A | 四值 + 器械自检 + 不变量 | 7 spawned attempts / 1 operationalised valid | `cases/**`、`samples_w16.jsonl` |
| N4 收口 | G0/TSL/M4=N/A | 清理纪律（按自身 PID 树） | 释放 + 残差 + registry | `run_r17 --stop` PASS |

- **M4-ringofamphoreus：不适用**（单线执行，无跨支线 parent-lead 协同节点）。
- **TSL：已召回、未触发**（共享核 23336 / 桥 8770 全程只读 attach、未重启，owner 前后一致 10508/23188；他线 dev-59 5232 未触碰）。

---

## 1. 前置（新 offset 71，全栈隔离）—— PASS

| 项 | 实测/证据 | 判定 |
|---|---|---|
| offset 领用 | 71：vite 5244 / cdp 9404 / api 23404(+23405) / bridge 8782 / kernel 23343；领用前全 FREE，已 append `OFFSET_REGISTRY` | PASS |
| 资源门 | 开工 avail 14160MB；boot 后 10528MB；清理后 13924MB（均 ≥6144） | PASS |
| provider key | `provider_key_injected=true`（len 35，未落盘） | PASS |
| 窗口 env | `EUREKA_LEASE_TTL_MS=180000`、`TASK_MAX_DEPTH=3`、`MAX_TOOL_ROUNDS=6`、`MAX_MODEL_CALLS=12`（kernel_launch.json window_env 四键） | PASS |
| lease span ≥180000 | kernel truth `aep_lease` span=180194ms（承 W10 接线） | PASS |
| readiness | cdp/store/route/madoka/model_pinned/agent_api/kernel_session_status 全 true | PASS |
| commit mark（C2） | p01 `__r17commit` applied/committed，`commit_seq=1`，`D_commit=148.5ms`，`D_DOM=29.0ms` | PASS |

> 器械改造：为 offset-71 对 `_harness/{f02deep_common,kernel_launcher,launch_dev70,run_r17,provision_arm,stop_pilot,timing_decomp,build_tree}` 做 **env 参数化**（`R17_OFFSET/INSTANCE_TAG/VITE/CDP/API/API_PLUS1/BRIDGE/KERNEL`），**默认值保持 dev-70 不变**（W12 可复现）；新增 `tree_prompt_longwindow`（root 3 task 一发→child 各 2 task 一发→root `ping -n 70`→长总结）与 pause-gated 谓词、0.3s 轮询。`py_compile` 全绿。

---

## 2. 长窗配方验证（p01 C2 = 一次有效 gate hit）

- 新根扇出 3×2=6 孙 + 3 子 + root = 10 节点；root 紧接 `ping -n 70` 保持 busy。
- 观测：DOM `node_count` 于 **t≈64.7s** 达 10（trace）；`root_busy=true`（busy_n=3）；进 fullscreen 后 `label_count=3`；pause 可用 → **gate reached**。
- 器械自检：`selfcheck.ok=true`（mo_hits>0、terminal_ingress>0、process owner 去重、cdp owner 命中）；red-first `pair_ok` 通过。
- 结论：**长窗配方在模型满扇出时确定可达 gate**（W14 的 ~79s 滞后在本 fresh kernel 实测约 65s）。

---

## 3. 样本表（7 spawned attempts）与分布

> 口径：**operationalised valid** = gate(node≥10 ∧ label≥2 ∧ root_busy) ∧ terminal_count≥1 ∧ selfcheck.ok ∧ (t_ui_root 或 t_ui_first_nonroot 有限)。**strict-root valid**（t_ui_root 有限）单列。C0 = pre-boot `__eureka_c2='off'`（reload 自检 timeOrigin 变、nav=reload、flag=off）。

| case | arm | gate(n/l/busy) | trace max node | t_main | t_ui_root | t_ui_first_nonroot | t_ui_adopted | D_total | A_main | B_render | Δ | D_commit | D_DOM | seq | term | selfcheck | reason | wall |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **w16-p01-c2** | **C2** | **10/3/true** | 10 | 1795110947829.0 (confirmedAt) | **null** | 1795110948355.8 | first_nonroot | **638.4** | 111.6 | 526.8 | **0.0** | 148.5 | 29.0 | 1 | 1(interrupted) | ok | timing_decomposed_pending_root_marker | 93.1s |
| w16-p02-c0 | C0 | — | — | — | — | — | — | — | — | — | — | — | — | — | — | — | total_wall_exceeded_112.0s | 112.0s |
| w16-p04-c0 | C0 | 未达(reached=false) | 7 | — | — | — | — | — | — | — | — | — | — | — | — | — | t_main_missing:t_click_missing | 110.0s |
| w16b-005-c0 | C0 | 未达 | — | — | — | — | — | — | — | — | — | — | — | — | — | — | root_not_resolved | 48.4s |
| w16b-006-c2 | C2 | 未达 | 8 (kernel~9) | — | — | — | — | — | — | — | — | — | — | — | — | — | gate_not_reached_while_busy | 98.5s |
| w16b-007-c0 | C0 | 未达 | 9 (kernel~9) | — | — | — | — | — | — | — | — | — | — | — | — | — | gate_not_reached_while_busy | 109.9s |
| w16b-008-c2 | C2 | 未达 | 6 (kernel~9) | — | — | — | — | — | — | — | — | — | — | — | — | — | gate_not_reached_while_busy | 99.4s |

**分布（operationalised）**
- C2：n=1 → D_total ∈ {638.4}（p50=p95=min=max=mean=638.4；**n=1 无统计力**）。
- C0：**n=0 valid** → 无 C0 分布。
- **C2 vs C0：UNDECIDABLE（0 对）**。

---

## 4. C2 分解与 C0 null+reason

- **C2（p01）完整分解**：`A_main=111.6ms`（click→主进程 confirm）+ `B_render=526.8ms`（主进程→首个非根终态 DOM）+ `D_total=638.4ms`；逐样本恒等式 `|D_total−(A_main+B_render)|=0.0ms`（≤2ms ✓）；`D_commit=148.5`、`D_DOM=29.0`、`commit_seq=1`。
- **strict-root KPI**：`t_ui_root=null` —— 根节点（==主会话）无终态 DOM（承 W12 **R-C0-ROOT**）；故 strict-root valid = **0**，operationalised 以 `first_nonroot` 采纳并双报。
- **C0**：无有效样本；C0 legacy 路径不产生主进程 terminal record → `A_main/B_render=null+reason=c0_no_root_record`（承 W12 **R-C0-MAIN**）。

---

## 5. `<300ms` 判定

**未达成。** 唯一有效 C2 样本 `D_total=638.4ms`（B_render 526.8 主导，A_main 111.6）。n=1 **不得**据此断言产品是否可达 <300ms。

---

## 6. 命中率与 invalid 分层（7 spawned / 1 valid = **14.3%**）

| 分层 | 计数 | 案例 | 归因（证据） |
|---|---|---|---|
| **valid (operationalised)** | 1 | p01 C2 | 10/3/busy，满扇出 |
| D-T1/产品：gate 未达（**模型欠扇出**） | 4 | p04(7)、b006(8/kernel9)、b007(9/kernel9)、b008(6/kernel9) | kernel 侧本回合会话≈**9（差 1 个孙）**，非 10 → 模型非确定性（R-MODEL, L6） |
| 面板滞后（R-PANEL，次因） | (b008) | b008 kernel≈9 vs DOM 6 | 登记/渲染滞后，非模型 |
| 器械 D-T2：root_not_resolved | 1 | b005 | 新根解析失败（非模型树，可重跑） |
| 器械 D-T3：outer wall（预 boot） | 1 | p02 C0 | 预 boot+inner 105 > outer 112；**已修**（outer 116/118，inner 100），此后未再触发 |
| 预算配置（pre-spawn） | 1 | p03 C0 | adapter 拒绝 whole=122>120（未 spawn，不计 case） |

- **连续 4 次 non-valid（b005→b008）触发父规则止步** → Batch B（n≥21）**未进入**。
- **主因 = 模型欠扇出 1 节点**（10 节点门槛对模型方差极脆），次因 = 面板滞后；与 W12（14%）一致。

---

## 7. 时间墙 / 资源 / 清理 / 写面

| 项 | 实测 |
|---|---|
| 单案 wall | 48.4–112.0s（p02 超 outer 112 已判 invalid；其余 ≤110s）；无 STALL/TIMEOUT（除 p02 的 wall_exceeded 判 invalid） |
| 批界 | chunk b1 = 4 cases / 359.2s；驱动 per-case subprocess timeout + 每案前 whole deadline + 连败止损 + 资源断言（代码级） |
| 资源 | avail 最低 10528MB（≥6144）；driver RSS <1024MB；无泄漏 |
| 清理 | `run_r17 --stop` verdict=**PASS**；residue=[]；5244/9404/23404/23405/8782/23343 **FREE**；`record_only_unchanged` 8770(23188)/23336(10508)=true；23333/4096 空；他线 dev-59 5232(5160) + 8779 未触碰；avail after 13924MB |
| 无窗 | 探针/适配器子进程 `creationflags=0x08000000`；无弹窗 |
| **写面自查** | 仅写 `test_reports/r17/**` + `_harness/**`（additive）+ `instances/OFFSET_REGISTRY.md`（append）；**未写**产品/public/主进程/核/桥/current-note |

---

## 8. 残差与建议（供父层裁决；本叶未实施）

| # | 残差 | 证据 | 影响 |
|---|---|---|---|
| R-MODEL | 模型本回合欠扇出 ~1 孙（kernel≈9/10） | b006/7/8 kernel≈9；p04 DOM 7 | 10 节点 gate 命中率 ~14%，n≥21 不可在当前配方下稳定获得 |
| R-PANEL | 面板滞后（b008 kernel 9→DOM 6） | trace max 6 vs kernel 9 | 抬高 gate miss；承 W14 R-PANEL |
| R-ROOTKPI | 根节点无终态 DOM（t_ui_root=null） | p01 t_ui_root=null | strict-root KPI 缺失；只能 operationalised（first_nonroot） |
| R-C0-MAIN | C0 无主进程 terminal record | 无有效 C0 | C0 A_main/B_render 不可算；C0/C2 只能比 D_total |

**建议（不自动实施）**：长窗配方本身已验证可达 gate（≈65s），瓶颈是 **10 节点代表树的模型扇出可靠性**。要满足 n≥21，需父层在两条路线中裁决：① 提升模型满扇出稳定性（提示/skill 强化，属 L6）；② 就「根无终态 DOM / 10 节点门槛」与产品闭环（不可用 fixture 冒充真实树，低于任务规定的真实树口径）。**不得**为过 gate 而下调门槛（属移动判据）。
