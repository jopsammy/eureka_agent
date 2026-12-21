# F701-a 统一端到端收口 · 执行报告（dev-77）

> 角色：F701-a 统一端到端收口 lead（general）。纪律：G0（lelouch）→ popper-sword /
> popper-sword-coding → mdlt-machinery；F40 `test_entry_adapter.py` 唯一入口；四值；
> run-scoped；代码级墙；`--mdlt-gate hard` + 每 recipe manifest。只修 harness，未改产品代码。
> 时间：2026-11-21 11:30–11:48 (UTC)。证据根：`test_reports/f701a/e2e_closeout_20261121/runs/`。

## 0. 栈只读核对（P0 前置，事实）

| 项 | 值 |
|---|---|
| kernel 23349 LISTEN owner | **10668**（与 `/api/health.pid` 一致；随后 guardian churn 到 30680，以实时 health 为准） |
| bridge 8788 LISTEN owner | **11452**（`/healthz.kernelBaseUrl=http://127.0.0.1:23349`，`kernelChannel=up`） |
| vite 5250 / CDP 9410 / API 23410 owner | 17304 / 34184 / 34184 |
| `/api/health` | 200 healthy/ready |
| 人类 Cherry 23333 | 未触碰；未重启 kernel/bridge/vite/Cherry |

前端新代码加载判据（实测，非声明）：`[data-cluster-node]` ownRect 由 0×0 → **65.39×74.78**
（root 78.22×89.46）；composer pause 中心 `elementFromPoint` 命中 `svg.lucide-circle-pause`
（面板开时不遮挡）；confirm→kernel interrupted 8–21ms。

## 1. A–E 逐项 verdict

| case | recipe / 参数 | verdict | 关键实测 |
|---|---|---|---|
| **A** | `r17add_p0_four_step_dual` `--pointer-mode real`（起始面板关闭） | **PASS** | 四步 real PASS（node ownRect 65.39×74.78 / hit `polygon.inAnchor`；terminate BUTTON；modal open；confirm BUTTON）；`t_decide=1795260742542.9` 页面时钟；核 `reason=interrupted`、`terminal_id=term_0a00…`、`interrupt_id=int_56zy…`；DOM 终态 +427.6ms |
| **B** | `r17add_ui_normal_stop` `--pointer-mode real --ensure-panel` | **PASS** | 面板 open（187,53,759,420；底 473 < composer 499）；pause 中心 hit=`svg.lucide-circle-pause`、`occluded=false`；trusted 2/2；`delta=7.8ms` 核 `interrupted`（非 completed） |
| **C** | `r17add_cluster_hit_area` `--mode four_step --build-tree`（v1.1.0） | **PASS** | ownRect `65.39×74.78`（非 0）、hit inAnchor、四步 PASS、modal open、核 `interrupted`（`term_b327…`），`t_app-t_decide≈21ms` |
| **D** | `r17add_bridge_kernel_state` `--scope core`（同 run 前置 term-first 终止） | **PASS** | 核 `/state` 200 `state=terminal`；桥 `/api/session/:id/state` 200 `state=terminal`；`terminal_event_id` 与 `reason=interrupted` 一致；bridge `status=confirmed` + `transaction_id/terminal_id`（V2）；unknown 核/桥均 **404** |
| **E** | `r17add_root_read_four_layer` `--scope ui_adopt --select-session/--select-root` | **PASS** | durable-only root（kernel 不在 runtime）侧栏真实指针选中 trusted 2；detail 卡存在、无 `读取失败`、非 loading；桥 `/message` **200 n=2**（adopt 生效）；核 `/state` 404 属设计（`/state` 不 adopt） |

**MDLT overall**：A–E **5/5 PASS**（各自独立 run、hard gate、run-scoped）。
这不是产品域 KPI 结论：`<300ms` 等 KPI 仅由 P5 在 `valid_n>=21` 时给出。

## 2. FAIL / BLOCKED 归因

本轮没有产品红。中途出现的非 PASS 全部为**器械/环境**，已修 harness 或记录：

| 现象 | 归因 | 处置 |
|---|---|---|
| A 首跑 `tree_gate_not_reached`、nodeCount=0 | 器械：`[data-cluster-node]` 仅面板挂载时存在，gate 先于开面板 | p0 gate 前 `ensure_panel`（已修） |
| B 首跑 `NameError` | 器械：GREEN 函数名不符 | 修名（已修） |
| C 沿用 1.0.0 判据 `own_rect_zero` → 与前端修复冲突 | 判据过时 | 新增 `four_step` 模式 + manifest/registry **1.1.0**（已修） |
| D 首跑 `ERR`（核/桥/ghost 全 ERR） | 器械：`r17f_lib.http_json` 把 4xx 折叠成 ERR | 新增 `http_json_status` 保留 404（已修） |
| D 再跑 `no_terminal_session_in_runtime` | 环境：guardian churn 后 `/state` 不 adopt | 改为同 run 内先终止再读（term-first + state-core） |
| E 首跑 `target_node_absent` / `detail_empty_after_adopt` | 器械：面板只展示所选会话树；compact 卡无正文 | 增 `--select-session`；compact 无正文仅作 note（已修） |
| **DOM stuck running**（11:40–11:43） | **异常候选（产品/前端）**：核 `state=idle` 无 terminal，DOM 节点 `running`，“添加会话” disabled | **未改产品**；`Page.reload` 恢复（running/disabled → succeeded/enabled）；证据 `ANOMALY_STUCK_RUNNING.md` → 闸门包 |
| kernel guardian churn（10668→30680…） | 环境（已知） | 每 case 重读 `/api/health.pid`；`/message` 走 adopt |

## 3. 四层对照摘要（真实指针 vs DOM / ownRect / busy / trusted / terminal）

| case | real_pointer | dom_click | ownRect | busy_at_click | trusted | terminal |
|---|---|---|---|---|---|---|
| A | 四步 PASS | 未跑（破坏性；拆分 case） | node 65.39×74.78；confirm 52×20 | true（核侧未终态） | 6（5 in target） | interrupted, `t_app`≈t_decide |
| B | pause PASS | 未跑（拆分 case） | pause 20×20 | 流式中（pause seen） | 2/2 | interrupted, +7.8ms |
| C | 四步 PASS | 未跑（破坏性） | 65.39×74.78 | true | 2（step1） | interrupted, +21ms |
| D | 无点击（state 只读） | 无 | — | — | — | 核/桥 event id + reason 一致 |
| E | 选项 PASS | 无 | 选项 item | 会话 succeeded | 2 | adopt `/message` 200 |

## 4. P5（child-stop n≥21）评估：**先不跑 KPI**

- 单样本实测 ≈ 6–8s（四步 + 读回；建树另 ~3s/树，每树 3 子）。
- 21 valid ≈ **170–200s**；单 case 墙 110s ⇒ 必须 **2–3 个 ≤110s case 串行**，
  用 `--samples-file` 聚合 + `--finalize`；`valid_n>=21` 且 p50/p95 均 <300ms 才可给 KPI。
- 资源：共享 dev 栈，CDP 单页 ⇒ **严格串行**，不可并行；单进程 RSS 小，avail 充足。
- 风险：guardian churn（本次 ~15min 内多次）可能重置 runtime 会话 ⇒ 批次背靠背、
  失败 `UNDECIDABLE(insufficient_valid_samples)` 不凑数；`identity` 需 `t_main` 源，
  首个 smoke 先核 `t_main_source`，缺则显式 `--no-require-identity` 并注明非 KPI。
- 结论：**本窗口未开 P5**；不声称 `<300ms` 达标。建议下一窗口先跑 1 个 smoke 样本。

## 5. 复算命令

```powershell
# A（面板关 -> case 内开）
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17_add_r17/_harness/r17add_case_p0.py `
  --script-arg --out-dir --script-arg <ed>/p0 --script-arg --pointer-mode --script-arg real `
  --case-id r17add-p0-real --evidence-dir <ed> --case-timeout-s 110 --whole-timeout-s 120 `
  --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_p0_four_step_dual.md

# B（面板开）
... r17add_case_normal_stop.py ... --pointer-mode real --ensure-panel ...
  --manifest .../r17add_ui_normal_stop.md

# C（ownRect 非0 + 四步）
... r17add_case_hit_area.py ... --mode four_step --build-tree ...
  --manifest .../r17add_cluster_hit_area.md      # v1.1.0

# D（同 run：先终止再读 state）
... r17add_case_hit_area.py ... --mode four_step --build-tree --case-id term-first ...
  --script ... r17add_case_state_compare.py ... --scope core --target auto --case-id state-core ...
  --manifest .../r17add_bridge_kernel_state.md

# E（durable-only root + adopt）
... r17add_case_root_read.py ... --scope ui_adopt --select-session <cherry> --select-root --target <cherry> ...
  --manifest .../r17add_root_read_four_layer.md
```

## 6. 闸门包（产品缺陷候选，需裁决）

**DOM stuck running / 新建会话禁用**：证据与影响见
`test_reports/f701a/e2e_closeout_20261121/ANOMALY_STUCK_RUNNING.md`。
选项：A 核侧补“tool_calls 未派发即结束”的终态；B 渲染侧在 kernel idle 且无 active message 时清 running；
C idle 时允许新建会话。**本支线未修改任何产品代码。**
