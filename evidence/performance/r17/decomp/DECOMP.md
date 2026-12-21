# R17-A · W3 分解（D_total 分段）

> 口径：`D_total` = 点击停止（root: pause / aux: terminate confirm）→ 目标节点终态 DOM 可见。
> **主进程段 `A_main` 本 harness 无时间戳**（`kernel_timing.count=0`），故只能用**渲染层代理**分解：
> `D_total = D_ingress + D_render_dom`，其中
> `D_ingress` = t(`eureka:cluster-terminal` 事件) − t_stop；`D_render_dom` = t_ui − t(该事件)。

## 1. 有效样本（aux child-stop，`w3-a02-child`，PASS）

| 段 | ms | 说明 |
|---|---:|---|
| `D_ingress`（click → 渲染层收到 cluster-terminal 事件） | **185.1** | 含主进程终态生成 + 桥/SSE 投递 + 渲染层事件派发（未细分） |
| `D_render_dom`（事件 → 目标节点 `data-cluster-state` 终态） | **251.1** | MO 观测：React 提交 + 布局/属性写入 |
| **合计** | **436.2** | 恒等式 `|Δ|=0.0ms`（容差 2ms） |

## 2. root-stop 派生样本（`w3-p02-c2`，gate 命中但按固定 KPI 无 root t_ui）

| 段 | ms |
|---|---:|
| root cluster-terminal 事件 | 412.2 |
| 子节点 cluster-terminal 事件 | 411.2 |
| 首个子节点 DOM 终态 | **690.1** |
| `D_ingress`（子节点代理） | 411.2 |
| `D_render_dom` | 278.9 |
| 恒等式 | 411.2 + 278.9 = 690.1（Δ=0.0ms） |

## 3. 判读

1. **≥300ms 的差距主要不在「最后一跳渲染」**：渲染段 251–279ms 是主要构成之一，但 ingress 已 185–411ms。
2. 两样本的 `D_render_dom` 接近（251 / 279ms），提示下一杠杆应在 **ingress（主进程终态 → 渲染层事件）** 和 **React 提交 → DOM 写入** 两段分别定位；
   但 `A_main` 未测，**不得**把 `D_ingress` 冒充 `A_main`。
3. 物理下限：**当前不可判定**（缺主进程段；且 root-stop 口径结构性缺失）。

## 4. 证据

`w3-a02-child/child_stop.json`（`read.evt`、`flips`、`t_stop`、`t_ui`）、`redfirst_analysis.json`（P4 恒等式）。
