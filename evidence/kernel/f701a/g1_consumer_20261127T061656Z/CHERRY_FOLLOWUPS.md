# 渲染侧 follow-up（供人类 / 他线下单；本批不写 cherry）

来源：只读审计（叶 `ses_de45e29c9ffeZP8o1NChix0Nsu`）+ group lead 独立抽样复核。
`modules/模块8_IDE协同面` 与 `modules/模块12_集群树可视化` 均**不消费核 `session.status` 做 settle**
（8 = PTY/monaco 状态；12 = 节点活动投影 `domain/state.ts:323+`），无缺口。

| # | 文件:行 | 缺口 | 建议动作 | 风险 |
|---|---|---|---|---|
| R1 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:2382-2399` | settle **完全忽略 `reason`**；依赖「lease_expired 必为非 canonical」的隐性前提。若未来桥把该 idle 标 `canonical:true`，会 `return false` → 只能靠看门狗兜底 | 在 `isTurnComplete` 显式把 `reason === 'lease_expired'` 纳入终态判据（与 G1=A 对齐），或加断言「lease_expired ⇒ 不得 canonical」 | 中：误伤需要在真实回合验证 |
| R2 | `EurekaAgentService.ts:1786-1802` | settle 后 `settled=true` 会 DROP 后续事件；回收在 flight 中可能晚到尾部 text | 人类已裁决 lease_expired = 终态，可接受；若要保留尾部文本，需在 settle 前加短 drain 窗口（不建议本轮做） | 高（涉及渲染时序） |
| R3 | `EurekaAgentService.ts:3073-3084` | 子代理判定 `isSubagentTurnComplete` 对 idle **不排除 canonical**，与主判定口径双源 | 统一口径（改为复用同一 helper） | 低 |

备注：R1 若不做，当前行为仍正确（因为 `_bp3_is_terminal_bearing` 不会给普通 `session.status`
置 canonical）；R1 属**防御性加固**，不是阻塞缺口。
