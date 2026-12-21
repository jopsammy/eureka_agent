# G0-meta-discipline-ritual · description 召回优化证据

- 日期：2026-11-04
- 范围：仅 skill frontmatter `description`；未改 SKILL.md body / references / rules-7-a/b / AGENTS / ANCHORSHISTORY；未启 dev、未 git、未碰共享核/桥。
- 目标：让 agent 在**第一次实质工具调用后拿到第一个结果时**更容易召回本 skill。

## 1. 方法与端点

- 评测：`acp-skill-creator-6-1` 的触发评测（代理触发：给模型 skill description + 用户 query，判定 YES/NO），等价 Windows 安全脚本 `run_trigger_eval.py`（ThreadPoolExecutor，temperature=0）。
- 为什么不用 `run_loop.py` 直跑：其 `run_eval` 在 Windows spawn 下提交的是嵌套 worker（不可序列化），且会自动打开浏览器；本脚本复刻其代理触发 prompt，改用线程池，判据/阈值不变。
- 用例：20 例（10 should-trigger / 10 should-not），见 `eval_set.json`；每例跑 3 次，阈值 0.5。
- API：从根目录 `deepseekapi.md` 读取 url/key/modelid（报告不含 key）。
- **端点修正**：`deepseekapi.md` 的 `api.deepseek.cn` 在本机 DNS 不可解析；同 key 在 `api.deepseek.com` 可用（与 opencode provider 配置一致），故评测使用 `https://api.deepseek.com/v1`。备用 `deepseekapi-oc.md` 的 key 已过期（401），未使用。
- 迭代：基线 + 2 轮候选（A/B），达到目标即停（≤3 轮 / 20 例）。

## 2. 最终 description（已落地，逐字）

```text
本回合第一个实质工具结果拿到后，先看一眼：这个任务是不是比一开始更大？比如要读多份日志/多个文件/多个模块，几块能并行，或共用同一份 schema/字段口径；又比如结论对象是你自己写的代码、脚本、指标、看门狗或报告。是的话先加载这个 skill：分清哪些能并行或交给别人、哪些必须自己收口，结论要不要交给不知道你答案的人独立核对、盲复算。交付前尤其注意——自己写的代码自己审、自己算的数字自己核，都不算独立验证；把能并行的部分全揽在自己身上，会又慢又容易漏错。它不替代你的任务，只帮你在不降质量的前提下更快完成。真的一步查询、闲聊、紧急止血、单文件紧耦合小改，直接做，不会被拖慢。Use after your first tool result when the task may involve multiple log sources/files/modules, a shared schema or field definition, or a self-built artifact (code, script, metric, watchdog, report) whose conclusion needs independent verification or blind recompute. Skip one-step queries, chat, urgent firefighting, and tightly-coupled single-file edits.
```

- 字符数：644（<1024 硬上限）

## 3. 20 例逐例结果

| id | 类型 | 期望 | 类别 | 基线 | 候选A | 候选B | 落地复跑 |
|---|---|---|---|---|---|---|---|
| 1 | trigger | True | eGPU日志取证 | 3/3 ✅ | 3/3 ✅ | 3/3 ✅ | 3/3 ✅ |
| 2 | trigger | True | 报告审查 | 3/3 ✅ | 3/3 ✅ | 3/3 ✅ | 3/3 ✅ |
| 3 | trigger | True | 小作文调研事实核查 | 3/3 ✅ | 3/3 ✅ | 3/3 ✅ | 3/3 ✅ |
| 4 | trigger | True | 自建看门狗有效性 | 3/3 ✅ | 3/3 ✅ | 3/3 ✅ | 3/3 ✅ |
| 5 | trigger | True | 多模块共享口径 | 1/3 ❌ | 3/3 ✅ | 3/3 ✅ | 3/3 ✅ |
| 6 | trigger | True | 自建产物独立核对 | 2/3 ✅ | 3/3 ✅ | 3/3 ✅ | 3/3 ✅ |
| 7 | trigger | True | 多独立部分 | 3/3 ✅ | 3/3 ✅ | 3/3 ✅ | 3/3 ✅ |
| 8 | trigger | True | 自写代码自审 | 0/3 ❌ | 2/3 ✅ | 3/3 ✅ | 3/3 ✅ |
| 9 | trigger | True | 多失效模式排查 | 3/3 ✅ | 3/3 ✅ | 3/3 ✅ | 3/3 ✅ |
| 10 | trigger | True | multi-source-own-conclusion | 3/3 ✅ | 3/3 ✅ | 3/3 ✅ | 3/3 ✅ |
| 11 | not | False | 纯闲聊 | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ |
| 12 | not | False | 一步事实查询 | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ |
| 13 | not | False | 纯紧急止血 | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ |
| 14 | not | False | 单文件紧耦合小改 | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ |
| 15 | not | False | 一步操作 | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ |
| 16 | not | False | 单句翻译 | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ |
| 17 | not | False | near-miss单源单步日志查询 | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ |
| 18 | not | False | near-miss单文件小改 | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ |
| 19 | not | False | near-miss紧急止血 | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ |
| 20 | not | False | one-step-fact | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ | 0/3 ✅ |

## 4. 汇总（每轮）

| 轮次 | passed | should-trigger 召回 | should-not 误召回 |
|---|---|---|---|
| 基线（当前 description） | 18/20 | 80% | 0% |
| 候选 A | 20/20 | 100% | 0% |
| 候选 B（最佳，已落地） | 20/20 | 100% | 0% |
| 落地后复跑 | 20/20 | 100% | 0% |

基线失败两例（候选 A/B 修复）：
- id=5（多模块共享口径）`两个模块都改完了，它们用的是同一份字段定义和 schema。` → 基线 1/3 FAIL。
- id=8（自写代码自审）`代码写完也跑通了，准备交付。` → 基线 0/3 FAIL。

should-trigger 覆盖：eGPU 日志取证 / 报告审查 / 小作文调研与事实核查 / 自建看门狗有效性 / 多模块共享口径 / 自建产物独立核对 / 多独立部分 / 自写代码自审 / 多失效模式排查（中英各含 1 例）。
should-not 覆盖：闲聊 / 一步事实查询 / 纯紧急止血 / 单文件紧耦合小改 / 一步操作 / 单句翻译，并含 3 个 near-miss（单源单步日志查询 / 单文件错别字 / 看门狗紧急重启）用于边界检验。

## 5. 四位置一致性与 body 不变

| 位置 | SHA256 | 字节 | 行 | body 未变 |
|---|---|---|---|---|
| eureka_opencode | `a92b87552261c8f43d988aa4eed5f6c7bd1e2e9c7d345d4302d6a104236473f7` | 4270 | 46 | True |
| eureka_doteureka | `a92b87552261c8f43d988aa4eed5f6c7bd1e2e9c7d345d4302d6a104236473f7` | 4270 | 46 | True |
| jixiehua_opencode | `a92b87552261c8f43d988aa4eed5f6c7bd1e2e9c7d345d4302d6a104236473f7` | 4270 | 46 | True |
| native_opencode | `a92b87552261c8f43d988aa4eed5f6c7bd1e2e9c7d345d4302d6a104236473f7` | 4270 | 46 | True |

- 四位置逐字节一致：**True**
- body 全部未变：**True**（body SHA256 前后均为 `f4efc8fc0782b4c0e2bbb184df6da9a367bca77e05e07ac47777f2200bd26e48`）
- 改前快照：`.trae/documents/meta-discipline-ritual_20261104/p7a/snapshots/`

## 6. 是否达成「首次 tool 后召回」目标

- 在**本代理触发评测**上：达成。should-trigger 召回 100%，should-not 误召回 0%。
- **重要限定**：代理评测只把 description 与 query 交给模型判定，未复现运行时「多 skill 竞争 + 已有多轮上下文 + 首次 tool 结果显著性」；基线在原宽松用例上曾 100%，说明该评测存在**天花板效应**，不能单独证明运行时召回。真实运行时召回仍需人类活测/机测确认。

## 7. 残余与下一阶段建议

- 残余：运行时真实召回未验证（本轮未启 dev）；代理评测的天花板效应使「100%」不应被解读为运行时 100%。
- 下一阶段（主线程/中层委派动机 + 独立性判据 + 决策点重入）：
  1. **主线程/中层委派动机**：描述已覆盖「可并行/交给别人/自己收口」，但运行时仍需在**第一个结果后**把「是否换主体」变成显式决策点；建议在 SKILL.md body 的门里补「第一个结果后先问一句：结论是谁做的、谁核对」（body 本轮不动）。
  2. **独立性判据**：把「自建产物/自算数字/自写代码/自写报告」与「自己审自己不算独立验证」写成可观测谓词（已有，但需在运行时被触发）。
  3. **决策点重入**：真实失败样本显示规则在指涉物出现前被读取、之后未重激活；建议下一阶段设计「每个新结果/新失败类别/结论被推翻」时的重入提示（属 body/机制层，非本轮 description）。
  4. **运行时评测**：用真实 dev 会话（或机器活测）跑同一 20 例的端到端版，记录是否真的调用 `skill`，替代单轮代理判定。

## 8. 本轮未做

- 未跑 GN-004（本轮是 description 优化）。
- 未改 SKILL.md body、references、rules-7-a/b、AGENTS、ANCHORSHISTORY。
- 未启 dev、未 git、未碰共享核/桥。
