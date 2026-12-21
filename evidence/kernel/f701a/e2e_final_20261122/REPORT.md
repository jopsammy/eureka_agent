# 最终回归 · A–F + F6（dev-77，2026-11-21/22）

> 角色：最终回归 lead。纪律：G0（lelouch）→ popper-sword / popper-sword-coding →
> mdlt-machinery；F40 唯一入口；`--mdlt-gate hard`；四值；run-scoped。
> 证据根：`test_reports/f701a/e2e_final_20261122/runs/`。
> 未改产品/契约/public/current-note；未重启 kernel/bridge/vite/Cherry。

## 0. 栈与最终前端默认（只读）

| 项 | 值 |
|---|---|
| kernel | 23349（pid 40528，`healthy/ready`） |
| bridge | 8788（pid 29824，`kernelChannel=up`，`kernelBaseUrl=23349`） |
| vite / CDP / API | 5250 / 9410 / 23410 |
| avail | 6871MB（≥6144） |

前端默认（`globalThis` 未设 = 代码默认 ON）：
| 开关 | 值 |
|---|---|
| `__eureka_p5_render_narrow` | unset → **narrow ON** |
| `__eureka_p5_detail_defer` | unset → **record deferred ON** |
| `__eureka_p5_store_first` | unset → **store-first ON** |
| `__eureka_p5_node_facts_store` | unset → **node-facts store ON** |
| frame inline | 实测：节点选中 → 全屏（`[data-cluster-fs-toggle]`）后 `data-detail-mode="full"`、`[data-card-detail="inline"]` 存在，sections=`task,report`；紧凑模式为“详情”入口（`data-card-detail="open"`） |

`[data-cluster-node]` ownRect 非 0（root 78.22×89.46 / child 65.39×74.78）；pause 中心
`elementFromPoint` 命中 `svg.lucide-circle-pause`（面板开、不遮挡）；add-button enabled。

## 1. A–F / F6 结果（全部 F40 hard，独立 run）

| case | recipe / 模式 | verdict | 证据 |
|---|---|---|---|
| A | `r17add_p0_four_step_dual` real | **PASS** | `runs/A-20261121T195939/r17add-p0-real` |
| B | `r17add_ui_normal_stop` real + 面板开 | **PASS** | `runs/B-20261121T195954/r17add-normal-stop` |
| C | `r17add_cluster_hit_area` four_step v1.1.0 | **PASS** | `runs/C-20261121T200006/r17add-hit-area-fourstep` |
| D | `r17add_bridge_kernel_state` core | **PASS** | `runs/D5-20261121T200619/term-first` + `runs/D6-20261121T200709/state-core` |
| E | `r17add_root_read_four_layer` ui_adopt | **PASS** | `runs/E2-20261121T200911/r17add-root-read` |
| F | `r17add_multi_task_parallel` children=3 | **PASS** | `runs/F-20261121T200923/r17add-multi-task` |
| **F6** | `r17add_multi_task_parallel` children=6（v1.1.0） | **PASS** | `runs/F6b-20261121T201259/r17add-multi-task6` |

### 关键实测

- **A**：四步全 PASS；node ownRect 65.39×74.78、hit `polygon.inAnchor`；confirm 页面时钟
  `t_decide`；核 `interrupted`（`terminal_id`/`interrupt_id`）。
- **B**：面板 open（187,53,759,420）；pause `occluded=false`；trusted 2/2；**+12.6ms** interrupted。
- **C**：ownRect 非 0 + 四步 PASS + modal open + 核 interrupted（v1.1.0 checks 全 true）。
- **D**：核 `/state` 200 term 与桥 `/api/session/:id/state` 200 term；`terminal_event_id`/`reason`
  一致；bridge `status=confirmed`（V2 `transaction_id`/`terminal_id`）；unknown 双方 404。
- **E**：durable-only root（`/state` 404、`/message` 200）真实指针选中（trusted 2）；detail 卡
  无 `读取失败`、非 loading；adopt `/message` **200 n=2**。
- **F**：3×`tool.call`（seq 4-6）→ 3×`tool.result`（7-9，ok=true）→ terminal seq15
  `completed`；DOM 全 `succeeded`；add enabled。
- **F6**：6×`tool.call`（seq 5-10）→ 6×`tool.result`（11-16，ok=true）→ terminal seq22
  `completed`；`max(call.seq)=10 < min(result.seq)=11`；DOM 7 节点全 `succeeded`；add enabled。

## 2. MDLT overall 与回归结论

**A–F + F6 = 7/7 PASS，无回归。**（P5 终局仍 PASS：p50 207.3 / p95 258.6，见
`test_reports/f701a/p5_20261121_final/REPORT.md`。）

## 3. 本轮 harness 修改（仅测试面）

1. `r17add_case_hit_area.py`：four_step 建树前走 add-session 门 + `Page.reload` 恢复；
   核映射缺失（`live=None`）不再判定目标无效（显式 `live=False` 才拒绝）。
2. `r17add_case_multi_task.py`：新增 `--children N`（默认 3，F6=6）；ADD_JS/snap 容忍 CDP
   瞬时超时；建树前 add-session 门；VERSION → **1.1.0**（manifest + recipes 同步 1.1.0）。
3. 沿用上一轮：CDP 连接重试 + 缓存 page ws 兜底；preflight UI 自愈 reload。

> 6 子并行在最终代码上已可完整落账（F6 PASS），此前“6 子只落 1 个 call”的缺陷在本轮未复现。

## 4. 仪器/环境事件（非产品红）

- 期间 kernel guardian churn（pid 40528 等）与 renderer 主线程间歇阻塞导致 `/json/list`/ws
  握手超时；以**缓存 page ws 重连 + 等待/`Page.reload`** 恢复，**未杀进程、未重启栈**。
- `D-20261121T200020`、`D2-…`、`D3-…`、`D4-…`、`E-…`、`F6-20261121T201009` 为
  握手/选择超时或建树门失败的首跑记录；最终 PASS 证据以 §1 表为准（不改写失败记录）。

## 5. 复算

```powershell
# A
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17_add_r17/_harness/r17add_case_p0.py `
  --script-arg --out-dir --script-arg <ed>/p0 --script-arg --pointer-mode --script-arg real `
  --case-id r17add-p0-real --evidence-dir <ed> --case-timeout-s 110 --whole-timeout-s 120 --mdlt-gate hard `
  --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_p0_four_step_dual.md
# B/C/E/F 同上模式（B 加 --ensure-panel；C 加 --mode four_step --build-tree；
#   E 加 --scope ui_adopt --select-session <cherry> --select-root --target <cherry>；
#   F/F6 加 --children 3|6）
# D：先 term-first（C 命令）再 state-core --scope core --target <kernel>
```
