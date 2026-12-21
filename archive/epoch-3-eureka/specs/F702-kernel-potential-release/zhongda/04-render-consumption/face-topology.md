# 面-D · 渲染消费与集群树面 · face-topology（结构面，派生）

> **派生**：派生自 F702 v2.2 topology §一（工作图）/§三（D6–D8 矩阵）/§六（T-render 令牌）。

## 一、面内工作图

```mermaid
flowchart TD
  A2A3["← A2/A3 canonical（面-B 接口）"] --> D6["D6 canonical 终态消费"]
  C1IN["← C1 busy（面-B 接口）"] --> D8["D8 收敛哨兵"]
  D7["D7 集群树 BFS + 子树契约"]
  D6 --> RE["→ 面-E 测量（UI 可达）"]
  D8 --> RE
  D7 --> RE
```

- **实线=接口消费；三文件文件级隔离，可并行。**

## 二、点级矩阵（面内）

| 点 | 写面 | 装置 | 依赖 | 独立闭合判据 |
|---|---|---|---|---|
| D6 | subagentState.ts | RB/SI | A2/A3（面-B 接口） | canonical→terminal（非 settling）；runId 门；生产 caller 存在；fast_terminal>0 |
| D7 | useChildSessions/api-agent/routes | RB | 子树契约（s0601） | 批量/增量；无 256/2s 截断；事件不触发全扫 |
| D8 | turnConvergenceSentinel.ts | RB | C1（面-B 接口） | 哨兵单会话/订阅；≤374B；无假终态 |

## 三、冲突图 + 独立集

- **同文件串行边（面内）**：无（D6/D7/D8 写不同文件 → 文件级隔离）。
- **面内独立集**：`{D6, D7, D8}` 可并行（三文件互异；RB ≤2 → 同时最多 2 个，第三个错峰）。
- **装置**：RB ≤2（D6/D8 或 D7 任两点并行，第三点错峰）。
- **跨面**：仅接口消费（canonical/busy from 面-B），无写面共享。

## 四、锚点支线树（面内委派）

```
面-D leader（Stream B 渲染）
├─ ①终态/哨兵消费支线（D6、D8）   [可交子代理；文件级隔离，RB≤2 错峰]
└─ ②集群树支线（D7）              [可交子代理；子树契约]
```

## 五、调度

- **W3/W4 面内**：D6 ∥ D8（RB≤2，文件异）→ D7 错峰；D7 可先行（仅依赖子树契约）。
- **令牌**：T-render-sub（D6）/ T-render-sentinel（D8）/ T-render-hooks（D7）；**本面不持核心产品令牌**。
- **资源**：RB ≤2；renderer 2048MB 例外需审批。

## 六、回退点

| 点 | 回退 |
|---|---|
| D6 | legacy 分支 |
| D7 | 256 BFS（记录成本） |
| D8 | 全表 busy（记录成本） |

## 七、三段交接（强制）

- **(1) 工程过程**：派生自 topology §一/三/六。
- **(2) 交接状态**：`未闭合`——首波调度实测：D7 与 D8 同起（RB 2/2），D6 错峰（RB 独占）；三文件写面互异复核成立（D7 改 useChildSessions + 测；D8 改 turnConvergenceSentinel + 测；D6 改 subagentState + 测；api/agent.ts / kernelTruth / messageThunk / subagentCallbacks 未改）。
- **(3) 最终结果**：面内 DAG+矩阵+独立集+支线树+调度+回退在案；渲染三文件文件级隔离经执行验证；D7/D8/D6 均返回「待独立复核」，无跨面写面越界（EurekaAgentService/adapter 的近期 mtime 为面-B 并行改动，早于本面开工）。

## 八、变更区（append-only）

> v0（2026-11-24）：新建面-D（D6/D7/D8 从原面-B 拆出，cherry-renderer 文件级独立）。
> v1（2026-11-26）：首波调度实测复核——D7+D8 并行、D6 错峰；文件级隔离成立；无跨面写面越界。拓扑结构调整 = 无（原结构适配）。
