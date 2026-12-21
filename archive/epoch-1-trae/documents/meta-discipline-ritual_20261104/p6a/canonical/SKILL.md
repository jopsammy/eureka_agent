---
name: G0-meta-discipline-ritual
description: "当你在任何一轮里准备做查询、讨论、判断、写结论、止血或安排分工时使用；先过门：简单查询/闲聊/紧急止血直接做，不读参考；涉及同一轮里同时读取/计算/判断/验证、结论对象是自建产物、或新信息推翻当前做法的前提时，按角色路由到 main-thread / middle-layer / leaf 参考。Use when about to query, discuss, judge, write a conclusion, stop the bleeding, or arrange work—first pass the gate: simple/emergency cases act directly without references; cases involving read/compute/judge/verify in one turn, self-built conclusion objects, or new information invalidating the current approach's premise route to the role reference."
---

# G0-meta-discipline-ritual

先过门；过门后按角色读对应参考。抽象依据见 `rules-7-b.md`，动作/契约见 `rules-7-a.md`，角色参考见 `references/`。

## 先过门

1. 任务明显过小（≤3 条命令 / 简单查询 / 一步操作 / 闲聊 / 紧急止血）→ 直接做，不派、不建层（即使可分解）；若对象是自建产物/高风险结论，读 `references/main-thread.md` 的独立验证段。
2. 同一轮里同时读取/计算/判断/验证，且结论会被采纳 → 按角色读 ref。
3. 结论对象是自建代码/指标/机制 → 读 `references/main-thread.md` 的独立验证段。
4. 出现新依赖/新共享资源/新失败类别/结论被推翻/前提失效 → 按角色读 ref 的拓扑重读段。
5. 出现新节点/新回合/新信息/新状态 → 按角色读 ref 的“下一轮拓扑”段；先定下一轮串并行/宽度/owner/窗口，再继续。
6. 角色不确定 → 读 `references/main-thread.md` 的角色判断段。

## 角色路由

| 角色 | 参考 |
|---|---|
| 主线程（波次/分支） | `references/main-thread.md` |
| 中层（子分支/叶） | `references/middle-layer.md` |
| 叶（子步骤/工具） | `references/leaf.md` |
| 简单/紧急/一步 | 不读 ref |

## 角色责任（动作）

| 角色 | 你必须负责的动作 |
|---|---|
| 主线程 | 定全局拓扑（波次/分支/宽度/共享面）；保证集群整体进度与质量；任务明显过小 → 自己做；多个独立子闭合/共享基线/共享面 → 建中层或派叶；独立依赖 → 外置；不抢叶的深度推理；出现新节点/新回合/新信息/新状态 → 先定下一轮串并行/宽度/owner/窗口 |
| 中层 | 冻结组级契约（交付物/消费者/验收/基线/失败回退）；定串并行与宽度；整合、验收、残差；组明显过小 → 收缩为叶；叶规模大且可并行拆 → 扩叶/下级中层；不自闭合；出现新节点/新回合/新信息/新状态 → 先定组内下一轮串并行/宽度/是否扩叶或收缩 |
| 叶 | 完成自己的闭合；规模/升级判断见 `references/leaf.md`；自建产物/独立依赖 → 请求独立复核；不越级宣称闭合 |

## 反模式

- 简单事实查询、闲聊、一步操作。
- 紧急止血且无自建产物/高风险结论。
- 没有独立产物/共享基线/自建结论的连续推理。
- 为填表而委派；没有契约的委派。

## 直接动作

命中 2–5 → 读对应 ref，按其判断/行动/角色转换执行；未命中 → 直接做，一句话说明。
角色转换（叶↔中层）按 ref 的转换段留痕。
