# f27 R8 topology（2026-10-26）

## 目标
把人类 5 项复测反馈收口到「可人类复测」，每项有独立证据；不宣称 T3/全闭合。

## 结构（group lead = 子代理承载；主线程不代做）

```
R8 group lead（共享：harness v1 / GROUP_CONTRACT / 集成 / closure matrix / GN-004）
├─ E1 speed        （独立叶：测量，写 test_reports/f27/r8/speed）
├─ E2 subtree      （叶：主进程+渲染层终止；写 EurekaAgentService/useClusterTreeActions）
├─ E3 report       （叶：来源选择/解析；写 useClusterChildDetail/ClusterTreeTrigger/模块12 NodeDetailCard）
└─ E4 reactivate   （叶：run 维度/重开；写 terminalFacts/useSubagentRunning/SubagentBlock/subagentCallbacks/useClusterTerminalFacts）
```

## 为什么保留中层（§4.17-1）
- ≥2 叶共享组级产物：**活测 harness**（E1/E2/E3/E4 全部用）+ **run identity / terminal fact 有效性门**（E2/E3/E4 读）+ **汇报三态口径**（E3 写、E2/E4 读）。
- 故由 group lead 持有组级契约、冻结接口、集成与最终闭包；不把 3/4 塞主线程，也不把共享契约丢给任一叶单方定义。

## 写面互斥
| 文件 | owner |
|---|---|
| `test_reports/f27/r8/**`（含 live harness） | group lead |
| `test_reports/f27/r8/speed/**` | E1 |
| `EurekaAgentService.ts`（终止段）+ `useClusterTreeActions.ts` | E2 |
| `useClusterChildDetail.ts` + `ClusterTreeTrigger.tsx`(hostDetailOf) + `modules/模块12.../NodeDetailCard.tsx` + `ClusterTreeReviewDrawer.tsx`(仅来源文案) | E3 |
| `terminalFacts.ts` + `useSubagentRunning.ts` + `SubagentBlock.tsx` + `subagentCallbacks.ts` + `useClusterTerminalFacts.ts` | E4 |

E3 对 terminalFacts 只读（import `terminalFactText`/`isStaleTerminalDecision`）。E4 不改 `hostDetailOf`；若需其消费 run 门，由 group lead 在集成时接线。

## 依赖与并行
- E1 完全独立，先发。
- E2/E3/E4 并行；共同前提 = GROUP_CONTRACT §1/§2/§3（已冻结）。
- E4 的 `TerminalFact` 新增字段为 optional，E2/E3 不受阻。
- E2 的 subtree facts 依赖 E4 的有效性门语义；E2 先按契约写，集成时由 group lead 校验。

## 装置 / 共享面
- 只连本实例 CDP 9333（page websocket）；不杀共享核 4096 / 桥 8770；不动 public/。
- 单轮 ≤5min；spawn 前资源门（当前 avail 13159MB，通过）；结束精确清理自有装置。
