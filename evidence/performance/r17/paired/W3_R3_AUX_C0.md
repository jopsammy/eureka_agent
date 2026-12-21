# R17-A · W3-R3 — 辅助臂 **C0**（pre-boot `__eureka_c2='off'`）补样本

> 叶：**W3（测量）**，同一叶续接。拉起方 = R17-A group lead。
> **本臂 = `auxiliary_child_stop`，不是产品 KPI**（child terminate ≠ 输入栏 pause；spec §3 固定辅助语义）。
> 纪律：G0（lelouch）→ popper-sword → popper-sword-coding；先布探针后判定；红归因锚；四值。
> M4 / TSL：单线执行（未跨支线、未重启共享核/桥）→ **不适用**。
> 写面：`test_reports/r17/paired/**` + OFFSET_REGISTRY 领用/释放行；未改产品 / `public/` / 核 / 桥 / 主进程 / `current-note.md`。

---

## 0. 结论（四值）

| 项 | 判定 | 依据 |
|---|---|---|
| aux **C0** valid（目标 2–3） | **BLOCKED（0 valid）** | 8 个新号：gate 命中 **1**（`w3-e08`，10/3）但目标节点 **DOM flip 未出现**；其余 4 次树 <10、2 次 preflight、2 次注入不可建立 |
| C0/C2 aux 描述性对照 | **不可计算**（C0 无 `D_total`） | C2 有 2 样本（436.2 / 390.3），C0 0 样本 |
| 是否可判 C2 优于/劣于 C0 | **不可判**（且**不作因果**） | n 小、C0 无值、模板/进程状态混叠 |
| 器械自检（e08） | PASS | MO hits=1、root terminal=1、process/port owner ok；**flip=0**（真实观测结果） |
| 时间墙 / 清理 | PASS | 单案最大 79.2s；`residue=[]`；端口全 FREE；共享 owner 不变 |
| 流程偏离（如实登记） | **有 1 处** | `e05/e06/e07` 已连续 3 次 invalid，`e08` 在核对前已发出 → 违反「连续 3 次 invalid 即停」；`e08` 不计入预算结论 |

**一句话**：aux C0 在 8 次新号内**未取得 valid**——唯一命中 gate 的 `w3-e08` 出现「terminal 事实已到（count=1）但目标节点 DOM flip 未观测到」的**异常候选**；不得据此判产品红，C0/C2 aux 对照 `BLOCKED`。

---

## 1. 尝试矩阵（8 新号；`auxiliary_child_stop`，≥10 树 + busy child terminate）

| case | 判定 | 原因 | node | label | busy | `D_total` | terminal | flip(target) |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| w3-e01-auxc0 | BLOCKED | `preflight_failed:kernel_api_200`（**器械 D-T2**：wrapper 导入顺序致 `L.KERNEL=4096`） | — | — | — | — | — | — |
| w3-e02-auxc0 | BLOCKED | 同上 | — | — | — | — | — | — |
| w3-e03-auxc0 | UNDECIDABLE | `injection_not_established`（Enter 未提交） | — | — | — | — | — | — |
| w3-e04-auxc0 | UNDECIDABLE | `injection_not_established`（同上；实测 send 控件为 `i.icon-ic_send`） | — | — | — | — | — | — |
| w3-e05-auxc0 | UNDECIDABLE | `invalid(root_idle_before_gate)` | 8 | 0 | 0 | — | — | — |
| w3-e06-auxc0 | UNDECIDABLE | `gate_not_reached_while_busy` | 5 | 0 | 1 | — | — | — |
| w3-e07-auxc0 | UNDECIDABLE | `gate_not_reached_while_busy` | 7 | 0 | 1 | — | — | — |
| **w3-e08-auxc0** | UNDECIDABLE | **`no_terminal_dom_flip_observed`**（gate 命中） | **10** | **3** | **3** | — | **1** | **false** |

- **gate 命中率：1/8 = 12.5%**；valid **0/8**。
- invalid 分层：树未达 10 → 3（e05/e06/e07）；器械 preflight → 2（e01/e02）；器械注入 → 2（e03/e04）；gate 命中但无 DOM flip → 1（e08）。

### 1.1 `w3-e08` 近失样本（**异常候选，不作结论**）

| 观测 | 值 |
|---|---|
| gate | `node=10, label=3, busy_n=3, root_busy=true` |
| 目标 | `session_1795093025332_ton0l3fwl`（kernel `ses_hcelf37hogwyu27eaksccdiv`，is_child=true） |
| affordance / action / confirm | `count=1` / `ok=true, t_action=…468.5` / `ok=true, decide=…567.2`（`t_stop`） |
| truth DB terminal（目标会话） | **count=1**（`interrupted`, `terminal_seq=9`, `interrupt_id=int_4lu7k24r…`） |
| 渲染层 `eureka:cluster-terminal`（目标） | **无事件**（`read.evt={}`，12s 窗口） |
| 目标 DOM flip | **false**（`flips={}`、MO `mut=7`、observer hits[target]=1） |
| 器械自检 | `mo_hits=1`、`terminal_ingress_gt1`、process/port owner ok → ok |

**含义（候选解释，须复核）**：终止动作与终态事实均真实发生且 exactly-once，但在 12s 观察窗内该节点的终态既未产生 `eureka:cluster-terminal` 事件、也未出现终态 DOM 属性。
可能是（a）该节点的终态投影被抑制/未派发；（b）节点在终止后从当前回合渲染集中移除（没有「终态节点」可翻）；（c）观察目标 id 与渲染 id 不同源。
**按 popper-sword：这是观测到的异常候选，不是产品红**；需独立复现（≥3 样本）才能立项。

---

## 2. 器械缺陷与修复（测试侧，D-T2）

| # | 缺陷 | 归因（file:line / 证据） | 修复 |
|---|---|---|---|
| D-T2-a | `kernel_api_200` 恒假（e01/e02） | 05 wrapper `import f02deep_common` 早于 `build_tree_r17`（后者设 `F34_KERNEL_BASE`）→ `L.KERNEL` 落到默认 `127.0.0.1:4096`；warm-up codes `[0,0,0]` | 调整导入顺序（先加载 aux 模块再导入 common）；修复后 `KERNEL=23342`、`code=200`、warm-up `[200]` |
| D-T2-b | 注入后 Enter 不提交（e03/e04） | `inject_robust` 走 `Input.insertText`+CDP Enter；reload 后偶发 React state 未同步 → Enter 被吞；实测产品发送控件 = `i.icon-ic_send[aria-label=发送]`，`aria-disabled` 可作 state oracle | 新增 `inject_hardened`：原生 setter + `input` 事件（同步 React state）→ 读 `aria-disabled` → 点 `icon-ic_send`；证据 `e05.inject={via:"native_setter+send_click", after.value_empty:true}` |

> 两处均为**测试侧缺陷**，不判产品红；修复不改变任何产品代码。

---

## 3. aux C0 vs C2（**aux 语义 · 非产品 KPI · n 小 · 不作因果**）

| 臂 | valid `D_total` | 中位数 | n |
|---|---|---:|---:|
| aux **C2**（默认 ON） | 436.2 / 390.3 ms | **413.25 ms** | 2 |
| aux **C0**（`__eureka_c2='off'`） | —（无 valid） | — | 0 |

- **差值**：不可计算（C0 无值）。
- **观察（描述性、不作因果）**：本轮 C0 的 tree≥10 命中为 1/8，C2 为 2/8；唯一命中的 C0 样本还出现 DOM flip 缺失。样本量过小且器械缺陷（e01–e04）占用 4 次预算，**不支持任何 C2 结论**。
- 明确声明：**这不是产品 KPI 对照**；child terminate 与 root pause 是两种语义。

---

## 4. 不变量 / 器械自检

| 项 | e08 结果 |
|---|---|
| terminal exactly-once（目标子会话） | PASS（count=1） |
| DOM flip | **false（观测结果如实记录）** |
| 器械 | `observer.present=true`、`hits[target]=1`、`mut=7`、process/port owner ok |
| `commit_seq` | `null + product_seq_mark_absent` |
| `layout_hash` | 不适用（无 flip 未走到后处理；`ids_at_stop` 10 个唯一 id） |

---

## 5. 时间墙 / 资源 / 清理

| 项 | 实测 |
|---|---|
| 单案 wall（8 案） | 15.0 / 26.9 / 33.5 / 33.5 / 71.6 / 77.1 / 78.7 / **79.2s**（限 118s） |
| STALL / TIMEOUT | 0 |
| 资源 | avail 最低 **10068.5MB**（≥6144）；child 树 RSS 峰 **120.1MB**（<1024） |
| 清理 | `--stop` → `verdict=PASS`、`residue=[]`；5243/9403/23403/23404/8781/23342 **全 FREE**；共享 23336(10508)/8770(23188) owner 不变 |
| 清理证据 | `paired/cleanup_final_r3.json` |

---

## 6. 未取得项 / 下一步

| # | 项 | 建议 |
|---|---|---|
| U-1 | aux C0 valid = 0 | 重开一轮（新号，≤8，**严格 3 连 invalid 停臂**）；预算前 4 次器械缺陷已消耗，修复后命中率应回归 ~25% |
| U-2 | `w3-e08` DOM flip 缺失 | 独立复现 ≥3 例再立项；查终态投影/回合渲染集/节点 id 对齐（**只读诊断**，不改产品） |
| U-3 | aux C0/C2 对照 | 至少各 3 valid 后再报描述性中位数；仍**不作因果**、不作产品 KPI |
| U-4 | 流程偏离 | 本轮 e08 在 3 连 invalid 后发出；后续严格执行停臂判定（先判后跑） |

> 本线程只宣称「R17-A W3-R3 组级交付（aux C0 补测证据包）」，不宣称产品/全局闭合；`G2 = N/A（execution thread）`。
