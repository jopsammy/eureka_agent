# F701-a-IS · 独立审阅 V2（producer≠verifier）

> **审阅人**：V2 独立审阅叶（只读）。**审阅对象**：`IS-P0` 增量 VM 设计 + 参考桩 + 两跑制执行器 + r2 跑次证据。
> **召回记录**（每节点显式）：node-0 加载 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）→ 角色 = 叶（读 `references/leaf.md`）；node-0 同时按「测量/验证/器械/结论」纪律加载 `popper-sword` 骨架 + `popper-sword-coding` 域适配。后续每个检查点复核：叶身份不升格、不下放（无下级委派，无召回块传递需求）。
> **结论**：`有阻断`（1×H / 11×M / 6×L；无越级闭合主张）。

---

## 一、范围与方法（声明）

| 项 | 声明 |
|---|---|
| 只读 | 是。**未运行任何测试 / 探针 / 被测代码**；未执行 `run_is_stub_tests.py`；未执行 vitest；未启动实例 |
| 未复算 | 是。**未复算原始运行**（不重跑、不重编证据）。所有结论仅基于既有证据文件的静态核对 |
| 辅助动作 | 仅以 Python 只读方式解析既有 JSON（提取 `failureMessages`）；仅列目录、读 `preflight.json` / `time_wall.json`（超出必读 7 件，用于核对器械面，已在此披露） |
| 写面 | 唯一写入 = 本文件。未触碰 `modules/**`、`.eureka/**`、`.anchors/**`、`public/**`、`current-note.md` |
| 方法 | 骨架六步的步骤 ①-③ 静默实例化：① 标尺 = 设计文档 §4/§7/§8 自己声明的判据与反例；② 观测面 = 既有 JSON 报告 + 源码行；③ 证据勘察 = 逐行对读（设计表 ↔ `checkR` ↔ 断言 ↔ 报告 `failureMessages`）。步骤 ④-⑥（注入/先红/收口）不在本轮职权内，**本轮不产生、也不替代任何红绿结论** |
| 证据粒度 | 一律 `file:line` 或 `json 路径 + 字段` |

**必读 7 件均实读**：`diff/delta_design.md`（172 行）、`src/__tests__/isDelta.test.ts`（525 行）、`is/model/run_is_stub_tests.py`（355 行）、`runs/20261115_is_p0_stub_r2/summary_is_p0.json`、`vitest_isDelta.test_red.json`、`vitest_isDelta.test_green.json`、`f40/is_p0_stub/result.json`。

---

## 二、逐项结论（A–F）

### A. 红先证归因 —— 成立（7/7 命中，均为目标断言）

证据：`vitest_isDelta.test_red.json`（`numTotalTests=13`、`numFailedTests=11`、`failureMessages` 逐条抽取）。**采集面正常**：13 条断言全部被收集执行，无 import / 编译 / collect 级错误（若为加载期失败则不会有 13 条 `assertionResults`）。

| RF | 失败消息首行 | 断言位置 |
|---|---|---|
| RF-R2 | `AssertionError: expected [ 'R2', 'R3', 'R4', 'R5', 'R6', …(4) ] to not include 'R2'` | `isDelta.test.ts:433:28` |
| RF-R3 | `AssertionError: expected [ 'R2', 'R3', 'R4', 'R5', 'R6', …(4) ] to not include 'R3'` | `isDelta.test.ts:437:43` |
| RF-R4 | `AssertionError: expected [ 'R2', 'R3', 'R4', 'R5', 'R6', …(4) ] to not include 'R4'` | `isDelta.test.ts:441:43` |
| RF-R5 | `AssertionError: expected [ 'R2', 'R3', 'R4', 'R5', 'R6', …(4) ] to not include 'R5'` | `isDelta.test.ts:445:43` |
| RF-R6 | `AssertionError: expected [ 'R2', 'R3', 'R4', 'R5', 'R6', …(4) ] to not include 'R6'` | `isDelta.test.ts:449:43` |
| RF-R7 | `AssertionError: expected [ 'R2', 'R3', 'R4', 'R5', 'R6', …(4) ] to not include 'R7'` | `isDelta.test.ts:453:43` |
| RF-R8 | `AssertionError: expected 1 to be greater than or equal to 2` | `isDelta.test.ts:462:28` |

非门控但同跑红：`M-14` `expected [...] to deeply equal []` @468:39；`R1/R8/R9/R10` `expected [ 'R8', 'R8b', 'R9' ] to deeply equal []` @473:108；`C-2` `expected 'P3' to be 'P0'` @504:50；`B-4` vm JSON 不等 @523:40。

**A 的关键限定（并入 M-1/M-5）**：RF-R2…R7 的 6 条失败**同源于单点故障**——`IS_IMPL=bad` 时 `applyStateOnly` 只走 `rebuildAll`（`isDelta.test.ts:184-189`），违反数组恒为 9 项（R2…R7 + R8/R8b/R9）。因此 A 只证明「每条判据在其坏实现下会被点亮」，**不证明 7 类反例是 7 个独立注入**（见「无法判定」）。

### B. R1–R10 可复算性与 `checkR` 一致性

| 判据 | 表（`delta_design.md` §7） | 实现（`checkR`） | 一致性 | 恒真风险 |
|---|---|---|---|---|
| R1 | `structuralKeyOf(prev)===structuralKeyOf(next)`（K-1 键） | `isDelta.test.ts:248`，键为本文件**简化键**（`:76-81`，仅 rootId/order/parentId/depth/children） | 形态一致、**键不是 K-1** | **是**（本文件全跑无 R1 红；坏实现下结构未变，键相等） |
| R2 | 新对象数 ≤ 脏节点数+1 | `:249` + `newObjectCount` `:226-233` | 一致（含表外额外 `+1` 分支 `:231`，见 L-2） | 否（红成立：4 > 2） |
| R3 | `prev.layout===next.layout` | `:250` | 一致 | 否 |
| R4 | iso、points 引用不变 | `:251` | 一致 | 否 |
| R5 | 引用比较 + 逐 rail `d` 比较 | `:252-256` | 一致（`rail===next` 已蕴含 `d` 相等，`d` 比较冗馀但等价） | 否 |
| R6 | 键比较 + **per-label 值比较** | `:257`（键 + `placement` **引用**相等） | **弱于表**：无 per-label `labelStateKey`/值比较 | 否（但语义面少于表） |
| R7 | `cameraV` 不变、`fitCalls===0`、`applyCameraCalls===0` | `:259-261`（三者"无变化"） | 形态一致、口径差异（初值 1，判"不变"非"=0"，见 L-5） | 否 |
| R8 | touched ⊆ 脏 ∪ 祖先（**仅 stats**）+ `domMutations ≤ 6` | `:262-265`（`R8` / `R8b`） | **半真**：祖先未限"仅 stats"；`domMutations` 为**自报常量** | **R8b 恒真**（见 M-2） |
| R9 | 渲染体计数 ≤ 脏节点 + 可见 chrome | `:266`（上界取自 `next.chromeRenders`） | 形式一致 | **是**（阈值与被测值同源，见 M-2） |
| R10 | "本次更新无 `terminal` 参与" | `:267-270`（用 `terminalV` / 任意 `terminated` 代理；另推表外 `R10-shape`） | **与表不一致** | **是**（本文件无 R10 红，见 M-4） |

**恒真（器械）总括**：`domMutations`（`buildScene:160` 无关，`applyStateOnly:215` 固定 `3`，`rebuildAll:173` 写 `order.length*4`）、`isoNodeRenders`（`:215` 固定 `1`）、`chromeRenders`（`:160` 固定 `0` 且被用作 R9 阈值）**全部由被测代码自己赋值**，无任何 DOM / 渲染观测面。削弱：R8 的「DOM mutation 有上界」整条不成立（仅 touched 子判据为真）；R9 全条可被"抬高 `chromeRenders`"绕过。**R1、R10 在本文件无红证**，其中 R1 的跨文件覆盖（`isObjectModel` M-2）覆盖的是**另一份键函数**，不覆盖本文件简化键。

### C. 批处理 B-1…B-4

| 规则 | 是否有断言 | 区分力 | 证据 |
|---|---|---|---|
| B-1 同 tick 合并 | 有 | **无**（RED 下也 PASS） | `:507-514` 仅断言 `flushes.length===1` + `ids`。坏实现把所有 delta 塞进同一 P3 flush，天然满足"1 次"。且未断言 `kinds`（表 §4 要求"`kinds` 含全部输入"，`delta_design.md:83`） |
| B-2 终止不等待 | 有 | 有 | `:462-464`（`length ≥ 2` 且 `[0].priority==='P0'`）——但只证**结构顺序**，不证"立即/时间"，无时序锚 |
| B-3 不跨可见步 | 有 | 有（与 B-2 同一断言） | 同上；`flushes=[P0,P3]` |
| B-4 结果等价 | 有 | 有 | `:516-524`，坏实现因去重丢后到 state 而红；比较 `vm` 逐字段（与表一致） |

**问：`mergedFlushes` 后处理会不会把终止 flush 与后续 flush 合并？→ 不会（该缺陷不存在）。** 保护在 `isDelta.test.ts:391`：`flush.priority !== 'P0'`。实测控制流下该后处理为**事实死代码**：`ensurePending`（`:342-348`）已保证不会产出相邻同优先级段，P0 段又被排除，故该循环永不合并任何对象（见 L-1）。**真正的语义缺口在别处**：`ensurePending` 在优先级切换时**开新 flush**（`:343`），所以 `state(P1) → stats(P2) → state(P1)` 在同 tick 内产出 **3 个 flush**，与 B-1「同一窗口内非终止 delta 合并为**一次** flush」冲突；测试只用两条同 `state` delta 覆盖，未暴露（见 M-5）。另：`reduceDeltas` 无 tick 概念，"同 tick / 不跨可见步" 均未建模。

### D. runner 判读逻辑

| 检查 | 结论 | 证据 |
|---|---|---|
| `--wall-s` 强制 ≤120 | **成立**（`>120` 直接 `return 2` 不 spawn） | `run_is_stub_tests.py:280-282`；r2 实际 `wall_s=100`（未传参用默认），适配器 `wall_limit=120`、`wall_actual=25.08`（`f40/is_p0_stub/result.json`、`time_wall.json`） |
| `green_ok` 可平凡满足 | **可**：只查 `status==PASS` 且 `failed` 为空；**不校验 `passed_count>0`、不校验 `numPendingTests`** → 全部 `it.skip` 或零用例也能 PASS | `:315` |
| `red_ok` 可平凡满足 | **可（两处）**：① `expected_red` 为空时 `all([])==True`，`red_ok` 退化为"退出码非 0"（未登记文件即命中此路径，`RED_EXPECT.get(test_file, [])` `:304`）；② 只做**测试名子串**匹配（`:317`），**不读 `failureMessages`** → 名字命中但实为基建/无关异常也会算红 | `:316-318` |
| 本次是否被平凡满足 | **否**：5 文件 `expected_red` 均非空；`isDelta` 7 项 `red_hits` 齐全（`summary_is_p0.json:52-60`）；本人已逐条核对 `failureMessages`（见 A）。风险是**门本身的**，未影响 r2 | — |

### E. 非终止复跑（FC-IS-2.f）

**存在且确为非终止路径**：`isDelta.test.ts:467-469`（`M-14`）；`next = applyStateOnly(prev,'a','succeeded')`（`:428`）、`dirty = {nodes:['a'], terminal:false}`（`:429`）→ 无 `terminal` delta、无 `terminated` 写入。**形式要求满足**。限定：只有一个非终止场景（`running→succeeded`）且单脏节点，未覆盖第二种非终止迁移或复脏节点（见 M-6）。

### F. 越界主张

**未发现越级表述。** 证据：`delta_design.md:5`（`状态：未闭合`）、§9（五项 `未证明`/`当前不可判定`，`:158-166`）、`summary_is_p0.json:593` `scope_note`（"不是产品级增量证据，不能据此主张 FC-IS-1..5 PASS"）、`isDelta.test.ts:5-7`（"不证明产品已增量"）。两处**措辞风险**（非越界）：`summary` 顶层 `status: "PASS"` 不带限定词（靠同级 `scope_note` 缓解，L）；`RF-R8` 标题声称覆盖 B-3/B-2，实际只做结构顺序（L-3）。

---

## 三、发现表

| id | 等级 | 位置 | 现象 | 证据 | 影响 | 建议 |
|---|---|---|---|---|---|---|
| **H-1** | **H** | `diff/delta_design.md:156` | §8 声称"六类 + 批处理必须在 RED 跑中**全部命中**……实际结果见 `diff/runs/**/summary_is_p0.json`"，但该路径下唯一跑次 `debug_delta1` **未命中 RF-R8**、只覆盖 2/5 文件，判读却为 `PASS` | `diff/runs/debug_delta1/summary_is_p0.json`：`tests` 仅 2 项；`isDelta` `red_hits` = RF-R2…RF-R7（无 RF-R8）、`red_missing` = `[]`、`status` = `PASS` | 设计文档的**证据指针指向不满足该主张的唯一产物**；同时实证 `RED_EXPECT` 的不完整可静默 PASS（当时的期望清单缺 RF-R8）——证据链断裂 + 门可弱化 | 引用改指 `model/runs/20261115_is_p0_stub_r2/`；`debug_*` 标注为中间跑并声明不得作证；期望清单纳入版本化留痕（改动须留旧值） |
| **M-1** | M | `isDelta.test.ts:184-189`、`466-474` | RED 下 R2–R7 全部由**同一单点故障**（`rebuildAll`）触发，违反数组恒为同样 9 项 | RED `failureMessages` 6 条首行均为同一数组 `['R2','R3','R4','R5','R6',…(4)]`，仅断言的 `R#` 不同 | 每条判据的"**独立**区分力"未被证明；若某条判据与另一条弱耦合，本次 RED 无法分辨（D-T1 邻域） | 按变因对照法拆分注入：每个 RF 只激活目标故障（如只重算 layout、只 fit 一次），使违反数组为单项 |
| **M-2** | M | `isDelta.test.ts:160,173,215,266` | `domMutations` / `isoNodeRenders` / `chromeRenders` 均由**被测代码自报**（good 路径固定 `3` / `1` / `0`），无任何 DOM / 渲染观测 | `:215` `domMutations: 3, isoNodeRenders: 1`；`:160` `chromeRenders: 0`；`:266` 以 `next.chromeRenders` 作 R9 阈值 | 削弱 **R8 的 DOM 上界子判据（整条不成立）** 与 **R9 全条**（可抬高 `chromeRenders` 绕过）；属 popper-sword "自报指标 / 无标定窗口常量" 禁例 | 在桩内引入**独立计数器**（由 apply 路径逐次 +1，不参与返回值构造），或明确在 §7 标注"该子判据在 P0 为**占位**、当前不可判定" |
| **M-3** | M | `isDelta.test.ts:248`、`:76-81` | R1 在本文件**无红**；`checkR` 用简化键，非表所述 K-1 键 | RED 下 `R1/R8/R9/R10` 用例句违反数组 = `['R8','R8b','R9']`（无 R1）；简化键仅 5 字段 | R1 在本桩内**恒真**；"R1 由 `isObjectModel` M-2 覆盖"覆盖的是**另一键函数**，不覆盖此简化键 | 给简化键补一个结构变更反例（同文件内），或把 R1 从本文件判据集中移除并显式标注"跨文件覆盖、本桩不证" |
| **M-4** | M | `isDelta.test.ts:267-270` | R10 用 `terminalV` / 任意 `terminated` 作**代理**，与表"dirty 记录中无 `terminal`"不一致；另推表外 `R10-shape` | 表：`delta_design.md:140`；实现 `:267-270`；RED 下 R10 未入违反数组 → 无红 | R10 在本桩内无区分力，且复算口径偏离设计表 → §7 的"可复算"对该行不成立 | 改为断言"脏集合中无 `terminal` 键"（直接读 `reduceDeltas().dirty`）；`R10-shape` 写入表或删除 |
| **M-5** | M | `isDelta.test.ts:342-348,507-514`；`delta_design.md:83` | B-1 判据无区分力（RED 下 PASS）；未断 `kinds`；跨优先级同 tick 不合并 | RED 报告 `B-1 ... status=passed`；`ensurePending` 优先级切换即开新 flush（`:343`） | B-1「同 tick 合并为**一次** flush」在混合 `kinds` 下不成立且无测试；表承诺的 `kinds` 校验缺失 | 补混合优先级同 tick 用例（断言 flush 数与 `kinds` 并集）；B-1 增加可红反例（新开 flush 即红） |
| **M-6** | M | `isDelta.test.ts:429,262` | `dirty` 由测试**手写常量**（`{nodes:['a'],terminal:false}`），非 `reduceDeltas` 输出 | `:429`；`reduceDeltas` 的 `dirty` 仅在 C-2 用到 | R2/R8/R9 的"脏节点数"未经实现侧验证 → "脏集合→提交范围"这一环完全未被判据覆盖 | `checkR` 的 `dirty` 改为由 `reduceDeltas` 产出注入；补复脏节点（≥2）用例 |
| **M-7** | M | `run_is_stub_tests.py:315` | `green_ok` 不校验 `passed_count>0` / pending 数 | `:315`；`summary` 有 `passed_count` 但从不参与判定 | 全 `skip` / 零用例可报绿（器械假绿 D-T1） | 加 `passed_count>0` 与期望用例数比对；pending>0 判 `UNDECIDABLE` |
| **M-8** | M | `run_is_stub_tests.py:43-49,304,318` | `RED_EXPECT.get(test_file, [])` 缺省空清单 → `all([])==True` 使红门平凡满足；`red_ok` 仅名字子串 | `:304,316-318`；H-1 的 `debug_delta1` 为"清单不全仍 PASS"的实证 | 新增/未登记测试文件的红先证门形同虚设；期望清单可被就地改写而不留痕 | 未登记文件直接 `BLOCKED(unregistered_test)`；期望清单外置为受版本控制的数据文件并留旧值 |
| **M-9** | M | `run_is_stub_tests.py:226-232` | stall 检测恒不触发：`last_beat` 在写 `PROGRESS` 的同一循环里更新（自产心跳） | `:230-232` | `stall_s=30` 是**无效墙**，子进程挂死时只能等 `wall_s=100` | 心跳改由**子进程输出增长**或独立 watchdog 线程产生；明确 stall 观测面 |
| **M-10** | M | `run_is_stub_tests.py:273,302-312,349` | 脚本只有逐跑墙（100s），**无整轮墙/分片**；最坏 5 文件×2 跑×100s 远超适配器整轮 120s；`summary` 仅在末尾写入 | `:280`（仅校 `wall_s`）；`:349` | 最坏路径靠外层强杀，中途被杀则**无 `summary_is_p0.json`**（证据半失）；与 §4.13"脚本内建整轮墙/分片"口径不符 | 加整轮 deadline（≤120 与适配器对齐）+ 按文件分片写增量 summary |
| **M-11** | M | `isDelta.test.ts:191-216` | 参考实现每状态更新**全量重算 stats**（遍历 `order`）并复制 `nodes`/`railStates`（O(N)） | `:191`（`nodes` 复制）、`:192-207`（stats 全扫）、`:212`（`railStates` 复制） | 增量粒度仅"节点对象"；**stats 全扫 / map 全复制无任何判据覆盖**（R8/R9 只看节点渲染与 domMutations）→ IS-AP1 邻域盲区 | 明确声明增量粒度边界；补一条"stats 只按脏节点增量、其扫描次数可观测"的判据或显式登记为不可判定 |
| **L-1** | L | `isDelta.test.ts:387-397` | `mergedFlushes` 后处理为**事实死代码**（`ensurePending` 已保证无相邻同优先级段；P0 被 `:391` 排除） | `:342-348,391` | 不构成缺陷，但会让审查者误判"存在跨步合并逻辑"；被问及的"终止 flush 被合并"**不存在** | 删除或加注释说明其不可达；B-2/B-3 的保护改为显式断言（`flushes.filter(p==='P0').length===1`） |
| **L-2** | L | `isDelta.test.ts:231` | `newObjectCount` 额外 `+1`（节点键数不等）超出表定义 | `:231`；表 `delta_design.md:132` | 阈值口径与表不完全一致（偏松） | 表内补该分支或删除 |
| **L-3** | L | `delta_design.md:154`；`run_is_stub_tests.py:45` | `RF-R8`（实为 B-3/B-2 反例）与判据 `R8` 命名碰撞；红门只门控 `RF-R8`，**不门控** `R8`(touched) 红 | `RF-R8` 断言在 `:462`（flush 数），R8 touched 红出现在未门控的 `R1/R8/R9/R10` 用例 | 极易被读成"R8 已红证"，实际 R8 的 touched 红不在门内 | 重命名 `RF-B3`；把 `R8`/`R9`/`R10`/`B-1` 的红纳入期望清单 |
| **L-4** | L | `run_is_stub_tests.py:273` | `--wall-s` 默认 100 ≠ 适配器 case 120（强制上界本身成立） | `:273`、`time_wall.json` | 口径不一致，无功能影响 | 默认值改 120 或显式传参 |
| **L-5** | L | `isDelta.test.ts:259-261`；`delta_design.md:137` | R7 实现判"无变化"，表写 `fitCalls===0`（实际初值 1） | 同左 | 语义等价、字面不一致 | 表改为"本次更新无增量调用" |
| **L-6** | L | `diff/runs/debug_delta1/` | 正式证据域中存在 `debug_` 命名的中间跑并被设计文档引用 | 目录名 + H-1 | provenance 卫生 | 移入 `_debug/` 或加 `README` 声明不可作证 |

**等级计数**：H = 1，M = 11，L = 6。

---

## 四、无法判定项（本轮职权/观测面之外）

1. **各 RF 反例的独立性**：RED 下 R2–R7 同源于单点 `rebuildAll`，无法判定各判据的独立区分力是否达到设计意图（需按变因对照法**分离注入**重跑；本轮 read-only 不执行）。
2. **R1 的跨文件红**：`isObjectModel.test.ts` M-2 是否真正红测"结构键不随状态变化"，从而兑现对 R1 的覆盖——该文件不在必读 7 件内，本轮未读，**不外推**。
3. **真实 DOM 维度上界（R8b/R9）**：P0 无任何真实 DOM/渲染观测面 → **当前不可判定**（与 `delta_design.md:158-166` 的"产品态未证明"一致，非新问题）。
4. **终止路径的真实顺序（`t_terminal_commit < t_retree_commit`）**：设计自认"只做合成 marks，native 段当前不可判定"（`delta_design.md:122`）——本轮接受该自认，不另行判定。
5. **nine-piece 其余 8 件的内容合规**：仅确认存在（9 件齐全），抽读 `preflight.json`（`approval_ok/script_ok/resource_ok=true`、`avail_mb=14619.5`）与 `time_wall.json`（`case/whole=120`、`wall_actual=25.08`、`wall_violation=false`、`natural_exit`）；`progress.txt` / `resources.json` / `orphans.json` / `cmd.json` / stdout / stderr **未逐件审阅**（`stderr` 长度 0，已确认）。
6. **器械自检（§4.13）对本审阅不适用**：本轮不产生新观测（未注入、未复跑），故无"观测动作是否发生"可自检；本审阅的结论强度上限 = **对既有证据的静态一致性核对**，不构成该证据的重新取得。

---

## 五、结论

- **三值判定：`有阻断`**（H-1）。阻断点 = 设计文档 §8 的**证据指针**指向唯一一个不满足该主张的跑次（`debug_delta1`：仅 2 文件、缺 RF-R8、却 PASS），同处暴露"期望清单不全仍可 PASS"的门缺陷。
- 其余为**判据强度/器械面**问题（M 11 项）：自报常量使 R8b/R9 恒真、R1/R10 与 B-1 无区分力、脏集合与 `kinds` 未闭环、runner 三道门的平凡满足路径。
- **F 项无越级表述**；A 项红归因对 7 个门控项**成立**；E 项非终止复跑**存在且合格**；C 项"终止 flush 被合并"的怀疑**经代码核对不成立**。

> **明确声明**：本审阅**不构成 FC-IS-2 闭合**，**不替代 GN-004**，**不替代 V4**。本文件仅为独立只读审阅意见，供上游裁决使用。
