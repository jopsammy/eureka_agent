# R17-A · W3-R2 — 算子化 `t_ui` 下的 root-stop 重测（C0/C2）

> 叶：**W3（测量）**，同一叶续接。拉起方 = R17-A group lead。
> 四锚：`.trae/specs/r17-dtotal-under-300/{spec,topology,tasks,checklist}.md`（已读；spec §3 停止语义不变，`t_ui` 按 Lead 裁决**算子化**）。
> 纪律：G0（lelouch）→ popper-sword → popper-sword-coding；先布探针后判定；红先证；四值。
> M4 / TSL：单线执行（未跨支线、未重启共享核/桥）→ **不适用**。
> 写面：`test_reports/r17/paired/**`、`{baseline,decomp,causal,arms}/**`、OFFSET_REGISTRY 领用/释放行。
> 未改产品代码 / `public/` / 核 / 桥 / 主进程 / `current-note.md`。

---

## 0. 结论（四值）

| 项 | 判定 | 依据 |
|---|---|---|
| 新 `t_ui` 谓词实现 + 红先证 | **PASS** | `tui_predicate_r17.py` + `redfirst_tui_desc.json`（RED×2/GREEN/layout_hash 判别全过） |
| C0/C2 pre-boot 注入 | **PASS** | 每 case `preboot{reload_observed, flag==requested, live_red_ok, live_green_ok}` |
| root-stop 主臂 3 个 valid 对 | **BLOCKED（未达成）** | 8 次新号：PASS 1（C0 `w3-d03-c0`）；C2 0 valid；**C2 臂连续 3 次 invalid → 按规则停臂** ⇒ 无对 |
| C0 基线（新谓词） | **已取得 1 valid** | `w3-d03-c0`：`D_total = 566.1ms`（10 nodes / 3 labels，终止节点 depth=1） |
| C2（新谓词） | **0 valid（fresh）** | d02 BLOCKED(preflight `kernel_api_200`)、d04/d06/d08 invalid（3 连） |
| C2 是否改善 C0 | **当前不可判定** | 无 valid 对（不得以单侧推断） |
| 负收益回滚判读（spec §5） | **不触发** | 无 paired 中位；且 W3 未改产品代码 |
| 辅助臂 child-stop（非 KPI） | **2 valid（累计）** | `w3-a02-child 436.2ms`、`w3-a07-child 390.3ms` |
| 6 项必填字段 | 已记录 | 见 §3 逐样本表（`D_DOM`/`D_commit`/`runId`/`terminalId` 按 `null+reason`） |
| `D_total = A_main + B_render`（主进程口径） | **UNDECIDABLE(no_main_process_terminal_frame_ts)** | 未用渲染层代理冒充 |
| 时间墙 / 清理 | **PASS** | 单案最大 62.5s；`residue=[]`；端口全 FREE；共享 owner 不变 |

**一句话**：算子化 `t_ui` 已实现并红先证；主臂在 8 次新号内取得 **1 个 C0 valid（566.1ms）**，但 C2 臂连续 3 次 invalid 触发停臂，**3 个 valid 对未达成** ⇒ C2 增益 `当前不可判定`。

---

## 1. 算子化定义（Lead 裁决）与实现位置

> `t_ui` := 点击输入栏 pause（root stop-all）后，集群树中**第一个非 root 节点**的终态 DOM flip
> 被 MutationObserver 观察到的时刻（`data-cluster-state ∈ {cancelled,failed}` 或 `data-cluster-terminated=true`）。
> `t_ui_root` 保留为 `null + root_no_terminal_affordance`（root == 主会话，无 terminate affordance）。
> 该算子化为 **KPI 口径细化，待人类 [V] 确认**；不得据此判产品红，也不得隐去「root 无终态」事实。

**实现（单一真相源）**：`test_reports/r17/paired/tui_predicate_r17.py`

```python
def first_descendant_flip(flips: dict, root_id: str):
    """Return (t_ui, node_id) of the earliest non-root terminal DOM flip, else None."""
    best = None
    for node_id, t in (flips or {}).items():
        if not node_id or node_id == root_id or t is None:
            continue
        if best is None or float(t) < float(best[0]):
            best = (float(t), node_id)
    return best
```

调用点：`03_paired_stop_desc_r17.py::postprocess()`（读 W2 原件记录的 `inner.flips`，不改 W2 逻辑）。
布局指纹：`layout_hash = sha256(join(sorted(node_ids)) + '|' + label_count)[:16]`
（**与 W2 的 `85fa61…` 算法不同，不可字节比较**；本轮 C0/C2 同算法可比）。

---

## 2. 红先证（新判据）

`test_reports/r17/paired/redfirst_tui_desc.json`（确定性回放，双跑）：

| 检查 | RED（反事实期望 → `AssertionError`） | GREEN（正向） | 结论 |
|---|---|---|---|
| 仅 root flip（无后代 flip）却断言有值 | **raised** | — | 谓词非恒真 |
| 有后代 flip 却故意期望 null | **raised** | — | 期望可区分 |
| 最早非 root flip 选取（`c2=120, c1=110` → 110/c1） | — | pass | 语义正确 |
| `layout_hash` 与 id 顺序无关 / 随 label 变化 | — | pass | 可复算且判别 |
| `pair_ok` | — | **true** | — |

每个 live case 另带 `red_first_predicate`（同上实现）与 `preboot` 的 live RED/GREEN（反事实期望必然 `AssertionError`）。

---

## 3. 逐样本表（round-2）

> 完整字段见 `cases_desc.json`；`retro` 行 = 上一轮 p02 的**原始 MO flips** 在新谓词下的回放（**不计入本轮配对**）。

| case | 臂 | C2 | order | verdict | node | label | `D_total` | 终止节点 | depth | terminal | flip | layout_hash |
|---|---|---|---|---|---:|---:|---:|---|---:|---:|---|---|
| w3-d01-c0 | root-stop | off | 1 | UNDECIDABLE | — | — | — | — | — | — | — | — |
| w3-d02-c2 | root-stop | on | 2 | BLOCKED(preflight `kernel_api_200`) | — | — | — | — | — | — | — | — |
| **w3-d03-c0** | root-stop | **off** | 3 | **PASS** | **10** | **3** | **566.1** | `session_1795091007251_h022ye81t` | **1** | **1** | **2** | `d8eceeb985cb31e1` |
| w3-d04-c2 | root-stop | on | 4 | UNDECIDABLE | — | — | — | — | — | — | — | — |
| w3-d05-c0 | root-stop | off | 5 | UNDECIDABLE | — | — | — | — | — | — | — | — |
| w3-d06-c2 | root-stop | on | 6 | UNDECIDABLE | 9 | 0 | — | — | — | — | — | — |
| w3-d07-c0 | root-stop | off | 7 | UNDECIDABLE | 2 | 0 | — | — | — | — | — | — |
| w3-d08-c2 | root-stop | on | 8 | UNDECIDABLE（C2 臂 3 连停臂） | 1 | 0 | — | — | — | — | — | — |
| w3-a02-child | aux | on(默认) | — | PASS | 10 | 3 | 436.2 | `…_iqfswmqsp` | — | 1 | 1 | — |
| w3-a07-child | aux | on(默认) | — | PASS | 10 | 3 | 390.3 | `…_zbahqti4z` | — | 1 | 1 | — |
| w3-p02-c2 | root-stop | on | 2 | **PASS(retro, 不计配对)** | 10 | 3 | **690.1** | `…_thkckq12n` | — | 1 | 1 | — |

**w3-d03-c0（C0 valid）明细**：
`t_stop=1795091013239.7`，`t_ui=1795091013805.8`，`D_total=566.1ms`；
`t_ui_root=null+root_no_terminal_affordance`；终止节点 depth=1、after-state=`cancelled`；
`terminal_count=1`；`dom_flip={root:false, descendant:true, flip_count:2}`；`mo_desc_hits=9`；
`commit_seq=null+product_seq_mark_absent`；`D_DOM=null+no_commit_timestamp`；`D_commit=null+no_commit_timestamp`；
`runId=null+not_exposed_by_probe`；`terminalId=null`（产品 terminal_id 为空）。
终止节点 ingress（`eureka:cluster-terminal`）= +572.0ms（机制参考，**不是** `A_main`）。

**w3-a07-child（aux 新增 valid）**：`D_total=390.3ms`；ingress 87.1ms；ingress→DOM 303.2ms；`terminal_count=1`；`mo_hits=1`。

---

## 4. 命中率与停臂

| 臂 | attempted（新号） | PASS | invalid | BLOCKED | 停臂 |
|---|---:|---:|---:|---:|---|
| C0（root-stop） | 4（d01/d03/d05/d07） | 1 | 3（`root_idle_before_gate`） | 0 | 未触发（末段 2 连） |
| C2（root-stop） | 4（d02/d04/d06/d08） | **0** | 3 连（d04/d06/d08）+ 1 preflight BLOCKED | 1 | **已停（连续 3 次 invalid）** |
| aux（child-stop） | 8（a01–a08，两轮累计） | 2 | 4 短树 + 2 `root_not_resolved` | 0 | 本轮新增 2 次（1 PASS） |

- 主臂整体 gate/hit：**1/8 = 12.5%**（C0 1/4 = 25%；C2 0/4 = 0%）。
- invalid 主因（全部 `root_idle_before_gate`，`lease_expired`）：模型委派不稳定 → 树 1/2/3/4/9 节点；登记/渲染滞后吃掉窗口。
- `d02` 的 `kernel_api_200=false` 为**瞬时**（随后独立复核 200），属环境 BLOCKED，不作产品红。

---

## 5. C0/C2 判读（Lead 要求）

- **是否可以判 C2 改善/无差异/恶化**：**不可以**。无同栈交错 valid 对（C2 0 fresh）。
- 描述性观察（**不作因果**）：C0 valid 566.1ms（n=1，本轮）；C2 retro 690.1ms（n=1，上一轮不同 boot/模板，**不构成配对**）。
  两者差 124.0ms 不可归因于 C2（boot/模板/样本差异全部混叠）。
- **负收益回滚（spec §5）**：**不触发、也不判读**——无 paired 中位；且 W3 未改产品代码（回滚裁决归 lead）。

---

## 6. 不变量与口径（本轮）

| # | 本轮状态 |
|---|---|
| I-1 `terminal` 事实每样本 1 次 | PASS（d03：**root session** terminal count=1；子会话被 stop-all 中止另有自身终态，未计入该计数） |
| I-2 终态 DOM flip | **语义改写（显式）**：stop-all 下多个非 root 节点并发翻转属预期；新判据 = 「`t_ui` 目标节点在观察窗内唯一翻转」；d03 `flip_count=2`（两个不同节点各 1 次），目标节点 1 次 |
| I-3 无重复节点 | PASS（d03 `ids_at_stop` 10 唯一 id；quota 1/3/6） |
| I-4 exactly-once | 部分：root terminal 1 次；notify 计数未采 → 子项 `UNDECIDABLE` |
| I-5 `layout_hash/label/node` 可比 | `layout_hash=d8eceeb985cb31e1`（本轮算法）、10/3；C2 无 fresh 样本 ⇒ 跨臂不可比 |
| I-6 `runId/terminalId` | `null + reason` 如实记录 |

---

## 7. 时间墙 / 资源 / 清理

| 项 | 实测 |
|---|---|
| 单案 wall（d/a 本轮 10 案） | 最大 **62.5s**（限 118s）；STALL/TIMEOUT = 0 |
| 资源 | avail 最低 **10192.0MB**（≥6144）；child 树 RSS 峰 **119.5MB**（<1024） |
| 清理 | `--stop` → `verdict=PASS`、`residue=[]`；5243/9403/23403/23404/8781/23342 **全 FREE**；共享 23336(10508)/8770(23188) owner 不变 |
| 清理证据 | `paired/cleanup_final_r2.json` |

---

## 8. 未取得项 / 下一最小可行改动

| # | 项 | 归属 |
|---|---|---|
| U-1 | **3 个 valid 对未达成**（C2 0 fresh；C2 臂 3 连 invalid 停臂） | 测量预算 + 模型委派方差；需重开一轮（新号、同模板、交错） |
| U-2 | `A_main` / `B_render` 不可测 | **主进程/桥 = BLOCKED 写面 → 闸门包**（需终态帧时间戳） |
| U-3 | 树规模不稳（1/2/3/4/9 节点） | 模型行为方差；可选「c1/c2 各 3 孙」提高下限（会改树型，需与配对口径一并裁决） |
| U-4 | `root_not_resolved`（aux a03/a06/a08） | 器械 D-T2（W2 harness）；建议刷新面板 + depth-0×kernel 双源校验 |
| U-5 | `kernel_api_200=false` 瞬时阻断（d02） | 器械/环境；建议 preflight 重试 1 次（限时）后再判 BLOCKED |

> 本线程只宣称「R17-A W3-R2 组级交付（测量证据包）」，不宣称产品/全局闭合；`G2 = N/A（execution thread）`。
