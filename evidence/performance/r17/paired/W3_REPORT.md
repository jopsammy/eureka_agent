# R17-A · W3 — 测量报告（C0 基线 / C2 paired / 分解）

> 叶：**W3（测量）**。拉起方 = R17-A group lead（中层）。
> 四锚：`.trae/specs/r17-dtotal-under-300/{spec,topology,tasks,checklist}.md`（已逐份读原文；
> 重点 = spec §3 停止语义固定 + §4 不变量）。
> 纪律：G0（lelouch）→ popper-sword → popper-sword-coding；先布探针后判定；红归因锚；四值。
> M4/TSL：单线执行（未跨支线、未重启共享核/桥）→ **不适用**。
> 写面：`test_reports/r17/{paired,baseline,decomp,causal,arms}/**` + OFFSET_REGISTRY 领用/释放行。
> 未改产品代码 / `public/` / 核 / 桥 / 主进程 / `current-note.md`。

---

## 0. 结论（四值）

| 项 | 判定 | 依据 |
|---|---|---|
| 器械（实例 / bridge / kernel / CDP / provider）就绪 | **PASS** | readiness 8/8、preflight 全绿（每个 case 内复核） |
| **C0/C2 pre-boot 注入链路** | **PASS** | CDP `Page.addScriptToEvaluateOnNewDocument` + `Page.reload`；`timeOrigin` 变化 + `nav=reload` + `flag==requested`（RED/GREEN 双跑） |
| **主臂 root-stop：C0/C2 1 对 valid** | **BLOCKED（未成立）** | 6 次尝试：gate 命中 1（C2 p02，10/3/busy），**C0 0 次**；p02 的 root 节点终态 DOM 翻转 = 无 → 按固定 KPI 不构成 valid |
| **主臂产品 `D_total`** | **UNDECIDABLE** | root 节点无终态 DOM 状态（见 §4）；固定口径下 `t_ui(root)=null` |
| **辅助臂 child-stop（非 KPI）** | **PASS（1 valid）** | `w3-a02-child`：`D_total=436.2ms`，terminal=1，MO=1，selfcheck ok |
| `D_total < 300ms`（产品 KPI） | **未达成（pilot n=1，语义待裁决）** | 辅助臂 436.2ms；root-stop 派生口径 690.1ms；两者均 >300 |
| 恒等式 `D_total = A_main + B_render` | **当前不可判定（口径缺口）** | 本 harness 无主进程终态帧时间戳；只有渲染层 ingress 代理口径，见 §6 |
| 不变量 I-1/I-2/I-3 | PASS（两样本） | terminal=1、flip=1、节点 id 去重 |
| C2 相对 C0 的配对增益 | **当前不可判定** | 无 C0 valid ⇒ 无 paired |

**一句话**：C0/C2 注入链路成立；但「root-stop × ≥10 树 × root busy」窗口仍极窄（6 次仅 1 次命中），且命中样本暴露一个**结构性 KPI 缺口：root 节点没有终态 DOM**（root == 主会话），因此固定口径的 `D_total` 在 root-stop 上不可得。辅助臂（child-stop，非产品 KPI）取得 1 个 valid 样本：**D_total = 436.2ms**（代表树 10 nodes / 3 labels）。

---

## 1. 器械与实例（本轮冻结）

| 项 | 值 |
|---|---|
| offset / tag | **70 / dev-70** |
| vite / cdp / api | 5243 / 9403 / 23403 |
| 专用桥 / 隔离核 | 8781 → 23342 |
| 臂 | `clean`（sessions 0 起；两次 provision） |
| 共享面 | 23336(pid 10508) / 8770(pid 23188) / 23333 / 4096：**只读 attach，全程未启动/未重启，owner 前后一致** |
| 唯一入口 | `test_reports/_harness/test_entry_adapter.py`（每 case 九件套齐全） |
| 器械脚本 | 复用 W2 harness；新增 `pair` 包装 `01_paired_stop_r17.py` 与 aux 副本 `02_child_stop_r17.py`（原件未改） |

---

## 2. 尝试矩阵（每号独立，未 retry 同号）

### 2.1 主臂（产品 KPI：输入栏 pause = root stop-all）

| case | C2 | order | leaf ping | node | label | root_busy | busy_n | 判定 | 原因 |
|---|---|---|---|---|---|---|---|---|---|
| w3-p01-c0 | off | 1 | 12 | 2 | 0 | false | 0 | UNDECIDABLE | `invalid(root_idle_before_gate)`（`lease_expired`） |
| **w3-p02-c2** | on | 2 | 1 | **10** | **3** | **true** | **2** | UNDECIDABLE | **gate 命中** → `no_terminal_dom_flip_observed`（root flip=null，见 §4） |
| w3-p03-c0 | off | 3 | 1 | 9 | 0 | false | 0 | UNDECIDABLE | `invalid(root_idle_before_gate)`（`lease_expired`） |
| w3-p04-c0 | off | 4 | 1 | 1 | 0 | false | 0 | UNDECIDABLE | 同上（模型未委派） |
| w3-p05-c0 | off | 5 | 1 | 9 | 0 | false | 0 | UNDECIDABLE | 同上 |
| w3-p06-c2 | on | 6 | 1 | 8 | 0 | false | 0 | UNDECIDABLE | 同上 |

- **gate 命中率：1/6 = 16.7%**（C2 1/2，C0 0/4）。
- **C0 valid = 0** ⇒ 主臂 1 对链路**不成立**；按契约停主臂（不再烧预算）。

### 2.2 辅助臂（`auxiliary_child_stop`；**非产品 KPI**，仅作 KPI 语义裁决输入）

> 器械变更（明确记录）：aux 副本把 gate 改为「`node≥10 ∧ label>1 ∧ 有 busy 后代`」（不要求 root busy，符合「child-stop 不需要 root busy」），
> 并把最后一个叶子设为长任务（`ping -n 45`）以制造**忙后代窗口**；fullscreen 在 `node≥10` 时即进入（root idle 也继续观察）。

| case | node | label | busy_n | 判定 | 原因 / 结果 |
|---|---|---|---|---|---|
| w3-a01-child | 8 | 0 | 0 | UNDECIDABLE | `invalid(root_idle_before_gate)` |
| **w3-a02-child** | **10** | **3** | **3** | **PASS** | **`D_total = 436.2ms`**（target child terminate） |
| w3-a03-child | — | — | — | UNDECIDABLE | `root_not_resolved`（器械 D-T2） |
| w3-a04-child | 6 | 2 | 0 | UNDECIDABLE | `invalid(root_idle_before_gate)` |
| w3-a05-child | 8 | 0 | 0 | UNDECIDABLE | 同上 |
| w3-a06-child | — | — | — | UNDECIDABLE | `root_not_resolved`（器械 D-T2） |

- **valid 1/6 = 16.7%**；tree≥10 命中 1/6。`root_not_resolved` 2/6 = 器械缺陷（非产品红）。

---

## 3. C0/C2 链路验证（PASS）

- 注入方式：**pre-boot**（`Page.addScriptToEvaluateOnNewDocument` 设 `globalThis.__eureka_c2='off'|'on'`，再 `Page.reload`）。
  **禁止**运行中事后改（会污染同一样本）——本轮全部按 pre-boot 执行。
- 器械自检（每次 case）：`performance.timeOrigin` 跨 reload **改变** + `navigation.type == 'reload'` + `flag == requested` + `preboot marker == true`。
- 红先证（每 case，双跑）：断言 `flag==requested ∧ preboot`；反事实期望（相反值）→ `AssertionError`；正向 → 通过。
  证据：各 case 的 `preboot` 块（如 `w3-p02-c2/paired_stop.json`：`reload_observed=true, flag=on, live_red_ok=true, live_green_ok=true`）。
- 局限：**C2 的 live 功能差异（per-node vs global 订阅）未被独立观测**（无渲染计数探针）→ 该子项 `当前不可判定`；
  读取路径的单元证据在 W1 K2（`readC2Enabled` 优先读 `globalThis.__eureka_c2`，file:line = `subagentState.ts:870-887`）。

---

## 4. 主臂关键发现：root-stop 没有 root 终态 DOM（结构性）

`w3-p02-c2`（gate 命中：10 nodes / 3 labels / root busy / pause 可点）：

| 观测 | 值 |
|---|---|
| `t_stop`（pause click） | `1795088489386.2` |
| root `session.terminal` | **count=1**，`reason=interrupted`，`terminal_seq=12` |
| 渲染层 `eureka:cluster-terminal`（root） | +**412.2ms** |
| 渲染层 `eureka:cluster-terminal`（被中止子节点） | +**411.2ms** |
| **root 节点 DOM 终态翻转** | **无（null）** |
| 首个**子节点** DOM 终态翻转 | +**690.1ms**（`session_1795088482367_thkckq12n`） |
| `flip_count` | 1 |
| 分解（渲染层代理） | ingress 411.2ms + render→DOM 278.9ms = 690.1ms（恒等） |

**解释**：产品语义中 root == 主会话自身（`root_terminate_affordance.count=0`），root 节点不渲染 `cancelled/failed/terminated` 状态；
stop-all 的可见终态由**在跑的子节点**承担。⇒ 按 spec §3 固定口径（root 终态 DOM），`t_ui(root)=null`，`D_total` **不可得**。
这不是器械假红：MO 命中=1、terminal ingress=1、process/port owner 自检通过；root 的 `data-cluster-state` 从未进入终态集合。

---

## 5. 辅助臂 valid 样本（`w3-a02-child`，PASS）

| 字段 | 值 |
|---|---|
| 树 | `node=10`、`label=3`、`quota_dom={0:1,1:3,2:6}`、busy_n=3 |
| 目标 | `session_1795089450161_iqfswmqsp`（kernel `ses_nrf5lg3...`，is_child=true） |
| 动作 | 选中节点 → `terminate('subtree')` → confirm |
| `t_stop`（confirm click） | `1795089458605.4` |
| `t_ui`（目标节点终态 DOM） | `1795089459041.6` |
| **`D_total`** | **436.2ms** |
| 渲染层 ingress（`eureka:cluster-terminal`） | +**185.1ms** |
| ingress → DOM | +**251.1ms** |
| 恒等式 | 185.1 + 251.1 = **436.2**（`|Δ|=0.0ms ≤ 2ms`） |
| terminal | count=**1**，`reason=interrupted`，`terminal_seq=7` |
| MO | target hits=1、`mut=3` |
| commit_seq | `null` + `reason=product_seq_mark_absent` |
| runId / terminalId | `null` + `not_exposed_by_probe` / `null`（产品 terminal_id 为空） |
| selfcheck | `mo_hits_gt0=true, terminal_ingress_gt0=true, process ok=true` → **ok** |

**判读**：436.2ms 是 **child terminate**（非产品 KPI）口径下的「点击确认 → 节点终态可见」。单样本 pilot，不足以代表分布；
但已明确给出：**即便在「最容易可见」的节点级终止路径上，D_total 仍 >300ms**（>136ms 差距），且末段 render→DOM ≈ 251ms 是主要构成。

---

## 6. 口径 / 恒等式 / 不变量

| 项 | 结果 |
|---|---|
| `D_total = A_main + B_render`（**主进程口径**） | **当前不可判定**：本 harness 无主进程终态帧时间戳（`kernel_timing.count=0`）。仅可给**渲染层代理**：`D_total = D_ingress(渲染层 cluster-terminal 事件) + D_render_dom`，逐样本恒等（a02：Δ=0.0ms；p02 派生：Δ=0.0ms） |
| `p50` 可加性 | 未做聚合（n=1），不作 p50 声明 |
| I-1 terminal==1 | PASS（a02 child=1；p02 root=1） |
| I-2 DOM flip==1 | PASS（a02 `flip_count=1`；p02 `flip_count=1`，root=0） |
| I-3 无重复节点 | PASS（a02 `ids_at_stop` 10 个唯一 id；quota 1/3/6） |
| I-4 exactly-once | 部分：terminal 事件 1 次；notify 计数未采（C3 反馈臂未启用）→ 该子项 `UNDECIDABLE` |
| I-5 `layout_hash` 可比 | `node_count/label_count` 可比（10/3）；`layout_hash` **null+reason**（stop 探针未计算） |
| I-6 runId/terminalId | `null + reason` 如实记录 |
| clean/storm | 只跑 clean（sessions 0 起）；未混池 |
| 每轮增益 | **无**（W3 未改产品代码；C2 默认 ON 属 W1 既有交付）；C2 paired gain UNDECIDABLE |
| invalid 不计分母 / 不 retry | 遵守；每号只跑一次 |

---

## 7. 红先证 / 器械自检（证据路径）

- **分析判据红先证**（双跑，确定性回放）：`test_reports/r17/paired/redfirst_analysis.json`
  - P1 gate（node≥10 ∧ label≥2）RED/GREEN = true/true
  - P2 terminal==1 RED/GREEN = true/true
  - P3 `D_total` 端点（非 null ∧ 0<D<60000）RED/GREEN = true/true
  - P4 恒等式 ≤2ms RED/GREEN = true/true
  - P5 C2 override RED/GREEN = true/true
  - `all_pair_ok = true`
- **C2 preboot 红先证（live）**：`w3-p0*/paired_stop.json → preboot{reload_observed, live_red_ok, live_green_ok}`
- **器械自检**：各 case `child_stop.json / paired_stop.json` 的 `selfcheck`；adapter 九件套（`resources.json`、`time_wall.json`、`orphans.json`…）。

---

## 8. 时间墙 / 资源 / 清理

| 项 | 实测 |
|---|---|
| 单案 wall | 37.6 – 80.7s（全部 <118s 限；adapter `wall_violation=false`） |
| STALL / TIMEOUT | 0 |
| 代码级墙 | preboot 25s + SP 内墙 72s + total 112s；aux 总墙 100s；adapter 118/120/30/30 |
| 资源 | avail 最低 10596.9MB（≥6144）；adapter RSS 峰值 28.5MB；child 树 RSS 峰值 128.2MB（<1024） |
| 清理 | `run_r17.py --stop` → `verdict=PASS`、`residue=[]`；5243/9403/23403/23404/8781/23342 **全 FREE**；共享面 23336(10508)/8770(23188) owner 不变 |
| 清理证据 | `test_reports/r17/paired/cleanup_final.json` |

---

## 9. 残差 / 下一最小可行改动（含闸门标注）

| # | 项 | 性质 / 归属 |
|---|---|---|
| R-1 | **root-stop 无 root 终态 DOM**：固定 KPI `t_ui(root)` 结构性不可得 | **产品语义 / 人类裁决**（KPI 是否改为「首个在跑子节点终态可见」或「树收起」，或产品给 root 加终态标记）。非 W3 可改 |
| R-2 | ≥10 树 ∧ root busy 窗口极窄（1/6），根因 = AEP lease 30s vs 登记/渲染滞后 | **核代码（BLOCKED 写面）**：`modules/模块i_EurekaProkaryon/aep/controller.py:104` `lease_ttl_ms=30000` 无可配旋钮 → **闸门包**（建议 `EUREKA_AEP_LEASE_TTL_MS`，默认不变，仅测量实例放宽） |
| R-3 | 模型委派不稳定（6 次中 2 次不建树；常少 1 节点 → 8/9） | 测量变异，非产品缺陷；建议用「3 child × 3 grandchild」提高 ≥10 概率（会改变树型，需与 C0/C2 同型约束一起裁决） |
| R-4 | `root_not_resolved` 2/6（aux） | **器械缺陷 D-T2**（root 解析；W2 域）；建议解析前强制刷新面板并把 depth-0 与 kernel 映射双源校验 |
| R-5 | `A_main` 不可测（无主进程终态帧时间戳） | 仪器缺口；若产品 KPI 要按 A_main/B_render 分解，需在桥/主进程加只读时间戳（**主进程/桥 = BLOCKED 写面 → 闸门包**） |
| R-6 | C2 配对增益 | **当前不可判定**（无 C0 valid）。若 R-1/R-2 裁决后重测，本报告脚本可直接复用（同栈交错 + preboot） |

> 本线程只宣称「R17-A W3 组级交付（测量证据包）」，不宣称产品闭合 / 全局闭合；`G2 = N/A（execution thread）`。
