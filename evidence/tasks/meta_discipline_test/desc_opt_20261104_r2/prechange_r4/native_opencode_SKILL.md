---
name: G0-meta-discipline-ritual
description: "本回合第一个实质工具结果拿到后先自问：这是不是个长任务、不是一次小查询？要读多份日志/多个文件/多个模块，或共用同一份 schema/字段口径；或结论对象是你自己写的代码、脚本、指标、看门狗、报告，测试也是你自己写的；或要核查资料、引用、数据能否对上、几份来源冲突；哪怕只是一个关键数字要进结论、只有你自己算过、正想找人盲复算，也算。命中就加载：分清哪些并行、哪些交给别人、哪些自己收口，结论要不要交给不知道你答案的人独立核对、盲复算。自己写的代码自己审、自己算的数字自己核，都不算独立验证。真的一步查询、闲聊、紧急止血、单文件小改、翻译、简单计算直接做。Use after the first tool result when the task is a long task, not a small query: multiple log sources, files, or modules; parallelizable parts; a shared schema or field; a self-built artifact (code, script, metric, watchdog, report) only you checked; fact-checking conflicting sources or data; or one key number or verdict you computed yourself and will deliver. Trigger even if each step looks serial and doable alone. Do not skip when the only verification is your own review of your own work. Skip one-step queries, chat, urgent firefighting, single-file edits, single commands, translation, simple arithmetic, judgement-free calculation chains, format conversion, polishing, one-doc summary."
---

# G0-meta-discipline-ritual

先过门；过门后按角色读对应参考。抽象依据见 `rules-7-b.md`，动作/契约见 `rules-7-a.md`，角色参考见 `references/`。
立场：在质量不降的前提下，最大化整体进度；局部完成不等于整体最优。

## 先过门

1. 整个回合只是一步查询/闲聊/紧急止血/≤3 条命令能完成 → 直接做，不加载、不读 ref；若对象是自建产物/高风险结论，读 `references/main-thread.md` 的独立核对段。
2. **本回合首次实质工具调用完成后**（拿到第一个结果时）：先看——这个任务要读几个来源/文件？有几个独立部分可以同时做？结论是谁做的、谁独立核对？新信息有没有推翻你原来的做法？如果是多步/多来源/出现上述情况 → 按角色读 ref；如果仍是一步/≤3 条命令 → 继续。
3. 结论对象是自建代码/指标/机制 → 读 `references/main-thread.md` 的独立核对段。
4. 新信息推翻原来的做法（新依赖/新共享资源/新失败类别/结论被推翻/前提失效）→ 主线程/中层读 ref 的“下一轮怎么排”段；叶读 references/leaf.md 的“规模/角色转换”段。
5. 角色不确定 → 读 `references/main-thread.md` 的角色判断段。

## 角色路由

| 角色 | 参考 |
|---|---|
| 主线程（波次/分支） | `references/main-thread.md` |
| 中层（小组/子分支） | `references/middle-layer.md` |
| 叶（子步骤/工具） | `references/leaf.md` |
| 简单/紧急/一步 | 不读 ref |

## 角色责任（动作）

| 角色 | 你必须负责的动作 |
|---|---|
| 主线程 | 定这个任务分几个人做、谁先谁后、谁并行；保证集群整体进度与质量；一步查询/≤3 命令 → 自己做；多个独立部分/共享口径 → 建中层或派叶；结论要独立核对 → 外置；不抢叶的深度；出现新节点/新回合/新信息/新状态/批次边界 → 先定下一轮怎么排（串/并、宽度、深度、是否向下派、是否建中层、共享口径/窗口） |
| 中层 | 冻结小组口径/基线；定谁先谁后、谁并行；整合、验收、残差；小组过小 → 收缩为叶；叶规模大且可并行 → 扩叶/下级中层；不自闭合；出现新节点/新回合/新信息/新状态/批次边界 → 先定组内下一轮怎么排 |
| 叶 | 完成自己的闭合；保证叶的进度与质量；规模大 → 转中层以最大化整体进度；规模/升级判断见 `references/leaf.md`；自建产物/独立核对 → 请求独立复核；不越级宣称闭合 |

## 反模式

- 一步查询、闲聊、一步操作。
- 紧急止血且无自建产物/高风险结论。
- 没有独立产物/共享口径/自建结论的连续推理。
- 为填表而委派；没有契约的委派。

## 直接动作

命中 2–4 → 读对应 ref，按其判断/行动/角色转换执行；未命中 → 直接做，一句话说明。
角色转换（叶↔中层）按 ref 的转换段留痕。
