
## 2026-10-25 GN-004 复审后的更正（以本段为准）

- GN-004 结论：阻断（SB-B 假闭合证据），主因是本轮 #5/#7 的终止后状态/工时 live 证据反证 + 矩阵损坏 + 过度声称 live。
- 已修：终止成功后由 `useClusterTreeActions` 发 `eureka:cluster-terminal` 宿主事实事件；Trigger 以 `terminalFacts` 覆盖 VM 状态、childActive、work span endedAt，并写入 `sessionStorage` 防 reload 丢失。
- 已验：hook `R2-09` 12/12；终端事件消费后节点 cancelled、HUD terminated、工时冻结（手工事件用正确 UTC 复算）；typecheck web/node 0。
- 未完成/不可判定：真实治理首停腿 live、orbit live 采样、M1/M2 归档卡内容 live；不冒充已证。
- 证据修正：`R5_ROUND2_MATRIX.md` 已重写 UTF-8；`R5_CLOSURE_MATRIX.md` 已重写；`ClusterTreeTurnMeta.r5b.test.tsx` 的 formatDuration(0)=null 已登记。
- 当前人类活测：可做观感/终止/归档/工时，但 #7 终止冻结需现场确认（本次修复后尚未再做一次完整真实动作）。
