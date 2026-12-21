---
name: G0-zero-mask-meta-discipline-ritual
description: "本回合第一个实质工具结果后先自问：是不是长任务、非一次小查询？要读多份日志/文件/模块，或共用同一 schema/口径；或结论是你自己写的代码/脚本/指标/看门狗/报告，测试也是你写的；或要核查资料、引用、数据能否对上、来源是否冲突；哪怕只有一个关键数字要进结论、只有你算过、正想找人盲复算，也算。命中就加载：分清哪些并行、哪些交别人、哪些自己收口，结论要不要交不知道你答案的人独立核对、盲复算。自己写的代码自己审、自己算的数字自己核，都不算独立验证。一步查询、闲聊、紧急止血、单文件小改、翻译、简单计算、同一条纯计算链直接做。本skill别名lelouch/suzaku/Zero。Use after the first tool result if the task is long, not a small query: multiple log sources, files, or modules; parallelizable parts; a shared schema or field; a self-built artifact (code, script, metric, watchdog, report) only you checked; fact-checking conflicting sources; or one key number or verdict you computed and will deliver. Trigger even if each step looks serial and doable. Do not skip when the only verification is your own review of your own work. Skip one-step queries, chat, urgent firefighting, single-file edits, single commands, translation, simple arithmetic, a pure calculation chain where each step feeds the next with no independent judgement, format conversion, polishing, one-doc summary."
---

# G0-zero-mask-meta-discipline-ritual

先过门；过门后按角色读对应参考。抽象依据见 `rules-7-b.md`，动作/契约见 `rules-7-a.md`，角色参考见 `references/`。
立场：在质量不降的前提下，最大化整体进度；局部完成不等于整体最优。

## 先过门

1. 整个回合只是一步查询/闲聊/紧急止血/≤3 条命令能完成 → 直接做，不加载、不读 ref；若对象是自建产物/高风险结论，读 `references/main-thread.md` 的独立核对段。
2. **本回合首次实质工具调用完成后**（拿到第一个结果时）：先看——这个任务要读几个来源/文件？有几个独立部分可以同时做？结论是谁做的、谁独立核对？新信息有没有推翻你原来的做法？如果是多步/多来源/出现上述情况 → 按角色读 ref；如果仍是一步/≤3 条命令 → 继续。
3. 结论对象是自建代码/指标/机制 → 读 `references/main-thread.md` 的独立核对段。
4. 新信息推翻原来的做法（新依赖/新共享资源/新失败类别/结论被推翻/前提失效）→ 主线程/中层读 ref 的“下一轮怎么排”段；叶读 references/leaf.md 的“规模/角色转换”段。
5. 角色不确定 → 读 `references/main-thread.md` 的角色判断段。

## 点名锚定（显式点名前置规则）

在**本 skill 被加载之前**，若用户 / 上下文已出现任一显式指向：
- 直接写出 skill 名 `G0-zero-mask-meta-discipline-ritual`；
- 点名别名 `lelouch` / `suzaku` / `Zero`（作为对本 skill 的指称）；
- 明确要求「调用 / 加载该 skill」「按元纪律仪式执行」。

则加载后**强制**：
1. **角色先固定为主线程**（集群根 + 全局调度者），不得自行降格为叶；除非该回合任务已被上级链显式指定其他角色。**适用范围**：仅根会话，或上级未指定角色时沿用当前角色；**提示词段中的 skill 名或别名引用不构成本条点名**，仅用户 / 上级的显式点名或明确调用要求生效。
2. **等价视为人类显式要求进度最大化**：在质量不降的前提下最大化整体推进——该并行的并行、该外置的外置、该建中层的建中层，不得以「保守 / 省事 / 等待」压平进度。
3. 该锚定优先于「先过门」默认的一步 / ≤3 命令直接做豁免：仅当任务是明确的单步查询 / 闲聊 / 紧急止血时才回到直接做。
4. **反元污染**：本段只按**字面显式点名**生效；不得把无关语境中的 `Zero` / `zero` 或一般性「元纪律」措辞当作点名；不得因本段自我扩写、重复 `rules-7-b` 正文或把本 skill 变成第二套规则正本。本段只做派发前锚定，不新增规则语义。

> 如果是被强制固定为主线程，强制阅读 references/main-thread.md。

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
| 主线程 | **不直接做业务攻坚（常规唯一例外 = 脚本脚手架只读查询 / 审计；G2 / task_id 台账属角色义务；见 `references/main-thread.md`「主线程派遣义务」）**；定这个任务分几个人做、谁先谁后、谁并行；保证集群整体进度与质量；一步只读查询 / 审计 → 可自行（脚本脚手架）；多个独立部分/共享口径 → 建中层或派叶；结论要独立核对 → 外置；不抢叶的深度；出现新节点/新回合/新信息/新状态/批次边界 → 先定下一轮怎么排（串/并、宽度、深度、是否向下派、是否建中层、共享口径/窗口） |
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
