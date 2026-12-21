# R13.5b 契约（预注册 / 归因）

> 性质：归因分析（不是性能验收 / 不是 R14 优化 / 不改 N++ 默认 / 不写 public / 不改 `r12_equiv3/**`）。
> 方法：popper-sword 六步 + coding 域 + G0 元纪律（中层；本回合向下委派 1 静态叶）。
> 时间：2026-11-14。

## 1. 唯一问题

R13.5/R13.5a 的 152ms 与两个未拆机制（preflight ~59ms 窗口、post_idle_confirm mirror/SSE）落在**新核 / 新核配套（bridge/U0/adapter/lease/turn）/ 渲染 / 测量** 的哪一类？并解释 R13.5 报告里所有未拆机制，未解释 ms = 0 或 `UNDECIDABLE`。

## 2. 度量定义（预注册）

```text
A_main          = t_frame_emit - t_decide                 (F34)
A_main_kernel   = bridge t_idle_confirmed - t_interrupt_request (U0)
preflight       = pf_done - pf_kind_start                 (F02R9B)
  kind          = pf_kind_end - pf_kind_start
  gov           = pf_gov_end - pf_gov_start
  truth         = pf_truth_end - pf_truth_start
  busy          = truth_busy_end - truth_busy_start
pre_dispatch    = (first confirm_poll_end - A_main_kernel) - pf_done
post_idle       = first confirm_poll_end -> t_frame_emit   (main-side; bridge-side = stop_end - t_idle_confirmed)
store→commit    = t_commit - t_store_post
  render_wait / render_body / render_commit / label_solve / iso_layout
D_DOM           = t_ui - t_commit
```

- `A_main_kernel` 是 `A_main` 的严格子区间；`A_main - A_main_kernel` **不是**帧路径。
- 缺失 = `null`，禁止 0；p50 分量不可相加；逐样本闭环 max err ≤2ms 为时间戳级闭合。
- 归属四类：`core` / `companion`（bridge/U0/adapter/lease/turn/SSE）/ `renderer` / `measurement`。

## 3. 臂

| 臂 | 来源 | n | 说明 |
|---|---|---:|---|
| B-new | 本 campaign dev-51 + bridge 8771 + prokaryon 23336 | 21 | 1 样本/案，21 案；F40；F02R9B 插桩 |
| B-old | `r13_5/raw/b_old`（P6，同探针，独立旧核栈） | 21 | **复用**，不重跑（共享旧核 DOWN） |
| A0 dev | `r13_5/raw/a0_static`（P9） | 100 | 复用 + 复算 |
| A0 nplus | `r13_5b/a0_static` | 100 | F40 |
| A0 prod | `r13_5b/a0_static` | 100 | F40；Profiler no-op → 仅观察 |
| A2 quiescent | `r13_5/raw/a2_quiescent_p13` | 21 | 复用（旧核栈） |

## 4. 判据 / 停手

- 时间戳级闭合：逐样本 `decide→preflight + preflight + pre_dispatch + A_main_kernel + post_idle ≈ A_main`，max err ≤2ms。
- 机制级：preflight 必须落到具体腿；post_idle 必须落到 mirror fast / coalesced / SSE 事件；store→commit 必须落到具体渲染子段。
- 未解释 ms：0 或 `UNDECIDABLE` + 原因；不得写 0/绿。
- 停手：接线/读数失败、clock skew 超阈、资源门失败、需改产品默认 → 停手上报。
- 先红后绿：每类判据至少 1 红 1 绿（`analysis/redfirst.json` 6/6）。

## 5. 边界 / 墙

- 不写 `public/`、不写 `.eureka/`、不改 `r12_equiv3/**`、不改 N++ 默认、不做 R14 优化。
- 共享 4096/8770 若 DOWN：使用独立栈（本 campaign 用独立 prokaryon 23336 + bridge 8771）；不碰人类 Cherry 23333。
- F40 唯一入口；case 120s / whole 120s / step 30s / stall 30s；avail≥6144、RSS<1GB；finally 精确 PID 清理。
- key 只读注入，不打印/不落盘/不进 argv；模型固定 `deepseek-flash`。
- **已知偏差**：编码事故恢复（不含 O2/O3）；片墙 377/387/390/446s 超 300s（过程违规）；B-old/A2 复用旧栈；顺序非随机。

## 6. 交付

`r13_5b/{report.md, contract.md, arms.json, hypotheses.json, metrics_schema.json, analysis/**, raw/**, f40/**, a0_static/**, incident/**, R13_5_R13_5a_R13_5b_MERGED.html}`；R13.5/R13.5a 原报告保留不动。
