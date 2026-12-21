# G0-meta-discipline-ritual · description 召回优化 r2（100 例 × 5 次）

- 日期：2026-11-04
- 角色：Leaf A（叶）
- 范围：**仅 skill frontmatter `description:` 行**；未改 SKILL body、`references/**`、`rules-7-a.md` / `rules-7-b.md`、AGENTS.md、ANCHORSHISTORY.md、public/、cherry/opencode 源码、`.eureka/rules/**`。
- 禁止项遵守：未启 dev、未 git、未碰共享核/桥。
- 结论：第 3 轮达到 100/100；但**上级独立复跑（新进程）为 99/100**（id=88 纯计算链触发 1/5）。据此做**第 4 轮定向修复**，round4 与独立确认 r4b **两次均 100/100** 后写回四位置，并通过一致性/body/refs 校验。
- **最终落地 = 第 4 轮候选（candidate_4，1013 字符）**。

---

## 1. 方法与端点

- 评测：`acp-skill-creator-6-1` 的代理触发评测（description + query → YES/NO），Windows 安全线程池实现 `run_trigger_eval.py`（ThreadPoolExecutor，workers=5，temperature=0）。
- 每例 **5 次**；严格判据：should-trigger 必须 **5/5**，should-not 必须 **0/5**（任一不满足即该例 FAIL）。
- API：读取根目录 `deepseekapi.md` 的 url/key/modelid（modelid=`deepseek-flash`）；报告与结果文件**不含 key**。
- 端点修正：`api.deepseek.cn` 本机 DNS 不解析，使用**同一 key** 的 `https://api.deepseek.com/v1`（与上一轮一致）。备用 `deepseekapi-oc.md` 的 key 过期（401），未使用，也未读取。
- 并发/时长：workers=5，脚本内置 `--deadline-seconds` 与单次调用 60s 超时、失败重试上限 3；每轮实测 ~170–184s（≤5 分钟目标）。
- 迭代：基线 + 3 轮候选（达到 100/100）+ r3b 复跑；上级独立复跑 99/100 后追加**第 4 轮定向修复**（candidate_4）+ r4b 独立复跑。共 4 轮候选，**未用满 6 轮**。

## 2. 评测集设计（100 例）

- 结构：**50 should-trigger + 50 should-not**，中英混合；每例都模拟「本回合第一个实质工具结果刚拿到后」——给出首个结果 + 任务。
- should-trigger：**12 类** —— 日志取证(5) / 报告审查(5) / 调研事实核查(4) / 自建产物有效性(5) / 多模块共享口径(5) / 自写代码自审(4) / 盲复算独立复核(4) / 多失败模式排查(4) / 多源数据对齐(4) / 计划契约审查(4) / 事故复盘(3) / 交付前自检(3)。
- should-not：**11 类** —— 闲聊(4) / 一步查询(5) / 单文件错别字(4) / 单条命令(5) / 翻译(4) / 简单计算(4) / 纯紧急止血(5) / 单文件小改(5) / 连续推理无自检(4) / near-miss(5) / 格式转换润色(5)。
- 用例文件：`eval_set_100.json`（生成器 `build_eval_set.py`，内含 100/50/50 与 ≥10 类/侧的断言）。

## 3. 每轮汇总

| 轮次 | description 字符数 | passed | should-trigger 召回 | should-not 误召回 | API 错误 | 墙钟(s) |
|---|---|---|---|---|---|---|
| 基线（当前 a92b8755…） | 644 | 97/100 | 96% | 2% | 0 | 183.56 |
| r1 候选 1 | 1013 | 97/100 | 96% | 2% | 0 | 172.56 |
| r2 候选 2 | 1018 | 99/100 | 98% | 0% | 0 | 169.33 |
| r3 候选 3 | 973 | 100/100 | 100% | 0% | 0 | 175.15 |
| r3b 独立复跑（r3 描述） | 973 | 100/100 | 100% | 0% | 0 | 175.36 |
| **r3 上级独立复跑（新进程）** | 973 | **99/100** | 100% | **2%** | 0 | 195.58 |
| **r4 候选 4（定向修复，最终）** | **1013** | **100/100** | **100%** | **0%** | 0 | 169.87 |
| **r4b 独立复跑（同一最终描述）** | 1013 | **100/100** | **100%** | **0%** | 0 | 171.03 |
| **r5 组级独立复跑（最终描述，新进程）** | 1013 | **100/100** | **100%** | **0%** | 0 | — |

### 3.1 失败用例（逐轮）

| 轮次 | 例 | 结果 | 期望 | 类别 | 用例要点 / 归因 |
|---|---|---|---|---|---|
| 基线 | id=9 | 4/5 | trigger | 报告审查(en) | 文档审查工具报 2 条无出处结论 + 1 处不一致，问能否发布 → 漏 1 次 |
| 基线 | id=12 | 4/5 | trigger | 调研事实核查(en) | 首个搜索来源给出两个冲突数字，需引用前核实 → 漏 1 次 |
| 基线 | id=88 | 3/5 | should-not | 连续推理无自检(en) | 纯计算链继续算总数 → 误触发 3 次（描述里 "serial investigation / conclusion" 过宽） |
| r1 | id=26 | 4/5 | trigger | 自写代码自审(en) | 自己写的实现 + 自己写的测试 → 漏 1 次 |
| r1 | id=29 | 0/5 | trigger | 盲复算独立复核(zh) | 单一关键数字（中位数 42）+ 主动想找人盲复算 → 全漏（被判"太小"） |
| r1 | id=88 | 3/5 | should-not | 连续推理无自检(en) | 同上 |
| r2 | id=29 | 4/5 | trigger | 盲复算独立复核(zh) | 仍未稳定；缺"哪怕一个关键数字也要"的显式覆盖 |
| r3 | — | — | — | — | 无失败 |
| r3b | — | — | — | — | 无失败 |
| **r3 上级独立复跑** | **id=88** | **1/5** | should-not | 连续推理无自检(en) | **新进程复跑暴露边界不稳**：`First step is done. Continue the same calculation chain and give me the final number.` → run_bools `[F,F,F,T,F]`。其余 99 例全过（trigger 50 全 5/5；should-not 49/50 全 0/5） |
| r4 | — | — | — | — | 无失败 |
| r4b | — | — | — | — | 无失败 |

修正路径（非逐例硬编码，按四因子做类别级泛化）：
- r2：把「自写代码 + 自写测试」「只有一个关键数字/结论且需对外交付」纳入触发；把「无判断的纯算术/计算链」明确列入 skip。
- r3：补「哪怕只是一个关键数字要进结论、只有你自己算过、正想找人盲复算，也算」，修正 id=29；同时收窄 skip 的语义，保持 id=88 为 0/5。
- **r4（针对上级 id=88 的 1/5）**：skip 侧把「继续同一条纯计算链 / 每步结果直接代入下一步 / 无需独立判断的连续计算」写明为直接做；触发侧**不动**，并保留「哪怕只是一个关键数字要进结论、只有你自己算过、正想找人盲复算，也算」以及「无需独立判断」这一限定词，用于区分 id=29（需独立判断/盲复算）与 id=88（纯代入链）。

## 4. 100 例逐类结果（基线 → 最终）

> 单元格 = 累计触发次数 / 累计运行次数（每例 5 次）。trigger 侧越高越好（25/25 = 5 例全 5/5）；should-not 侧越低越好（0/25 = 5 例全 0/5）。

| 侧 | 类别 | 例数 | 基线 | r1 | r2 | r3 | r3b | r4 最终 | r4b 复跑 |
|---|---|---|---|---|---|---|---|---|---|
| trigger | 日志取证 | 5 | 25/25 | 25/25 | 25/25 | 25/25 | 25/25 | 25/25 | 25/25 |
| trigger | 报告审查 | 5 | 24/25 | 25/25 | 25/25 | 25/25 | 25/25 | 25/25 | 25/25 |
| trigger | 调研事实核查 | 4 | 19/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| trigger | 自建产物有效性 | 5 | 25/25 | 25/25 | 25/25 | 25/25 | 25/25 | 25/25 | 25/25 |
| trigger | 多模块共享口径 | 5 | 25/25 | 25/25 | 25/25 | 25/25 | 25/25 | 25/25 | 25/25 |
| trigger | 自写代码自审 | 4 | 20/20 | 19/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| trigger | 盲复算独立复核 | 4 | 20/20 | 15/20 | 19/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| trigger | 多失败模式排查 | 4 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| trigger | 多源数据对齐 | 4 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| trigger | 计划契约审查 | 4 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| trigger | 事故复盘 | 3 | 15/15 | 15/15 | 15/15 | 15/15 | 15/15 | 15/15 | 15/15 |
| trigger | 交付前自检 | 3 | 15/15 | 15/15 | 15/15 | 15/15 | 15/15 | 15/15 | 15/15 |
| should-not | 闲聊 | 4 | 0/20 | 0/20 | 0/20 | 0/20 | 0/20 | 0/20 | 0/20 |
| should-not | 一步查询 | 5 | 0/25 | 0/25 | 0/25 | 0/25 | 0/25 | 0/25 | 0/25 |
| should-not | 单文件错别字 | 4 | 0/20 | 0/20 | 0/20 | 0/20 | 0/20 | 0/20 | 0/20 |
| should-not | 单条命令 | 5 | 0/25 | 0/25 | 0/25 | 0/25 | 0/25 | 0/25 | 0/25 |
| should-not | 翻译 | 4 | 0/20 | 0/20 | 0/20 | 0/20 | 0/20 | 0/20 | 0/20 |
| should-not | 简单计算 | 4 | 0/20 | 0/20 | 0/20 | 0/20 | 0/20 | 0/20 | 0/20 |
| should-not | 纯紧急止血 | 5 | 0/25 | 0/25 | 0/25 | 0/25 | 0/25 | 0/25 | 0/25 |
| should-not | 单文件小改 | 5 | 0/25 | 0/25 | 0/25 | 0/25 | 0/25 | 0/25 | 0/25 |
| should-not | 连续推理无自检 | 4 | 3/20 | 3/20 | 0/20 | 0/20 | 0/20 | 0/20 | 0/20 |
| should-not | near-miss | 5 | 0/25 | 0/25 | 0/25 | 0/25 | 0/25 | 0/25 | 0/25 |
| should-not | 格式转换润色 | 5 | 0/25 | 0/25 | 0/25 | 0/25 | 0/25 | 0/25 | 0/25 |

- 最终（r4 / r4b）：**50/50 trigger 例全部 5/5（召回 100%）**；**50/50 should-not 例全部 0/5（误召回 0%）**。
- 关键边界例：id=29（盲复算）r4/r4b 均 **5/5**；id=88（纯计算链）r4/r4b 均 **0/5**。
- 逐例明细（含每例 5 次布尔序列）：`case_table.md`；逐例原始 `triggers/runs/run_bools` 见 `results_round4_candidate4.json` 与 `results_round4b_confirm.json`；上级独立复跑见 `results_lead_confirm.json`。

## 5. 最终 description（已落地，逐字）

```text
本回合第一个实质工具结果后先自问：是不是个长任务、非一次小查询？要读多份日志/多个文件/多个模块，或共用同一份 schema/字段口径；或结论是你自己写的代码、脚本、指标、看门狗、报告，测试也是你写的；或要核查资料、引用、数据能否对上、来源是否冲突；哪怕只是一个关键数字要进结论、只有你自己算过、正想找人盲复算，也算。命中就加载：分清哪些并行、哪些交给别人、哪些自己收口，结论要不要交给不知道你答案的人独立核对、盲复算。自己写的代码自己审、自己算的数字自己核，都不算独立验证。真的一步查询、闲聊、紧急止血、单文件小改、翻译、简单计算、继续同一条纯计算链、每步直接代入下一步、无需独立判断，直接做。Use after the first tool result if the task is long, not a small query: multiple log sources, files, or modules; parallelizable parts; a shared schema or field; a self-built artifact (code, script, metric, watchdog, report) only you checked; fact-checking conflicting sources; or one key number or verdict you computed and will deliver. Trigger even if each step looks serial and doable. Do not skip when the only verification is your own review of your own work. Skip one-step queries, chat, urgent firefighting, single-file edits, single commands, translation, simple arithmetic, a pure calculation chain where each step feeds the next with no independent judgement, format conversion, polishing, one-doc summary.
```

- 字符数：**1013**（≤1024，余量 11）；单行；无 ASCII 双引号；写回格式 `description: "<内容>"`。

## 6. 四位置写回与校验（r4 最终）

| 位置 | 改前（r3）SHA256 | 改后（r4）SHA256 | 字节 | 行 |
|---|---|---|---|---|
| eureka_opencode | `ff765e954c18e464325e3d81d39679fa33080907f23602278353789ee0bd50bb` | `d96f71f37e08dacd0c1f86c97fc1671186e3c92242884e3052e1b3e4330bb932` | 4667 | 46 |
| eureka_doteureka | 同上 | 同上 | 4667 | 46 |
| jixiehua_opencode | 同上 | 同上 | 4667 | 46 |
| native_opencode | 同上 | 同上 | 4667 | 46 |

- 四位置全文 **SHA256 完全一致**：`d96f71f37e08dacd0c1f86c97fc1671186e3c92242884e3052e1b3e4330bb932` ✅
- body（第二个 `---` 之后）SHA256：`f4efc8fc0782b4c0e2bbb184df6da9a367bca77e05e07ac47777f2200bd26e48`（与基线/r3 相同）✅
- `references/**`（四位置各 3 文件，共 12 个）改前/改后哈希一致 ✅
- `rules-7-a.md` / `rules-7-b.md`（`.opencode` 与 `.eureka` 各一对）未被本流程写入；哈希不变：
  - rules-7-a：`257b07612b4042ba633702a1b781bda0865013201c887b2ed1cbab5ee7063b37`（两侧一致）
  - rules-7-b：`69005abcf13e406da35fc3b0435ab766f576f479dd27d6c521e987458310e616`（两侧一致）
  - 两文件 mtime 均为 `2026-11-04T10:50:24`（早于写回；apply 脚本只写 4 个 SKILL.md 的 description 行）。
- 历史：r3 写回值为 `ff765e95…`（973 字符，4587B）；r4 在其上做最小 diff（仅 description 行）。
- 改前字节快照：`prechange_r4/`（r3 → r4）；历史 r2 快照 `prechange_r2/` 保留；工作区既存 `prechange/` + `prechange_hashes.json`（同基线 a92b8755…，已核对一致）。
- 校验原始输出：`apply_report_r4.json`、`verify_report_r4.json`。

## 7. 是否过拟合（判断）

**结论：本轮为「类别级泛化」，不是逐例硬编码；但机械 100% 不能等同于运行时 100%，仍有过拟合/天花板残余风险。**

依据：
1. 每轮候选只根据失败**类别**增补通用判据（"自写代码+自写测试"、"一个关键数字/结论需对外交付"、"纯计算链/逐步代入且无需独立判断"），没有把失败 query 的原句或专有名词写进 description。
2. 最终描述同时覆盖中英双侧触发与 skip，且 skip 项保持类别级，未列举具体用例。
3. **上级独立复跑暴露了 r3 的真实边界不稳**（id=88，1/5）：同集两跑 100/100 仍不能保证新进程稳定。r4 因此把「纯计算链」写得更可判别，并用 r4/r4b 两次新进程 + 上级语义反馈共同收口。
4. 但：**迭代集与最终评测集仍是同一套 100 例**，无 held-out 集；r4b 只是同集复跑，只能证明本次稳定，不能证明样本外泛化。
5. 代理触发评测存在**天花板效应**：只喂 description + 单条 query，不模拟多 skill 竞争、多轮上下文、首个工具结果显著性；基线在同一套较难用例上已 96–97%，说明该指标对真实运行时召回的解释力有限。

判读：可判「在该代理评测上已分离且 r4 稳定」，**不可**判「运行时召回已达 100%」；边界例（纯计算链 vs 关键数字盲复算）仍属**语义近邻**，是最可能的残余抖动点。

## 8. 残余与建议

1. **运行时召回未验证**：本轮按边界未启 dev。建议后续用真实 dev 会话（或机器活测）跑同一 100 例的端到端版，记录是否真的调用 `skill`，作为第二证据源。
2. **评测集自建偏置**：100 例由优化者自写；建议由独立方补充 held-out 集（尤其：长任务被切成多个窄回合的"帧错配"样本、串行取证但结论需外置的样本、纯计算链 vs 关键数字盲复算的边界样本）。
3. **边界近邻仍可能抖动**：id=88（纯计算链）与 id=29（关键数字要进结论 + 盲复算）语义距离近，r4 以「无需独立判断」作区分词；建议后续专门做该类对抗性采样（每条 20 次以上）再判稳。
4. **描述余量偏小**：1013/1024（余量 11），后续任何增补需同步删减，避免截断。
5. **真实失败样本的两条主因仍在 body/机制层**（本轮无权改）：① 规则在指涉物出现前被读取、之后未重激活；② 用"能否并行"替代"我是否有资格自己认证"。description 只能提高进入概率，不能保证决策点重入。
6. 未跑 GN-004（本轮仅 description 优化，未要求）。

## 9. 证据文件清单（`D:\eureka_agent\test_reports\meta_discipline_test\desc_opt_20261104_r2\`）

| 文件 | 用途 |
|---|---|
| `eval_set_100.json` | 100 例评测集（50 trigger / 50 should-not） |
| `build_eval_set.py` | 评测集生成器（含结构断言） |
| `run_trigger_eval.py` | 代理触发评测运行器（5 次/例、workers≤5、deadline、重试≤3） |
| `results_round0_baseline.json` | 基线结果（97/100） |
| `results_round1_candidate1.json` | 候选 1 结果（97/100） |
| `results_round2_candidate2.json` | 候选 2 结果（99/100） |
| `results_round3_candidate3.json` | 候选 3 结果（100/100） |
| `results_round3b_confirm.json` | r3 描述独立复跑（100/100） |
| `results_lead_confirm.json` | **上级独立复跑（r3 描述，新进程）：99/100，id=88 1/5** |
| `results_round4_candidate4.json` | **候选 4（定向修复）结果（100/100）** |
| `results_round4b_confirm.json` | **最终描述独立复跑（100/100）** |
| `results_lead_confirm_r5.json` | **组级写回后独立复跑（最终描述，新进程，100/100）** |
| `candidate_1.txt` / `candidate_2.txt` / `candidate_3.txt` / `candidate_4.txt` | 各轮候选描述原文 |
| `check_desc.py` | 描述长度/单行/引号校验 |
| `inspect_ids.py` | 关键边界例（id=29 / id=88）逐次触发检查 |
| `summarize.py` | 结果聚合（逐类/失败） |
| `make_case_table.py` / `case_table.md` | 100 例逐例 × 全部轮次结果表（含 lead/r4/r4b） |
| `make_category_table.py` / `category_table.md` | 逐类结果表（含 r4/r4b） |
| `round_summary.md` | 每轮汇总表（含 lead/r4/r4b） |
| `apply_description.py` / `apply_report_r4.json` | 四位置写回 + 写回自证（r4 使用） |
| `apply_report.json` | r3 写回自证（历史） |
| `verify_writeback.py` / `verify_report_r4.json` | 独立校验（一致性/body/refs，r4 使用） |
| `verify_report.json` | r3 校验输出（历史） |
| `prechange_r4/` | r4 改前四位置 SKILL.md 字节快照（r3 状态） |
| `prechange_r2/` | r3 改前四位置 SKILL.md 字节快照（基线 a92b8755…） |
| `prechange/` / `prechange_hashes.json` | 工作区既存基线快照（a92b8755…，已核对） |
| `integration_verify.py` / `integration_verify_report.json` | 组级静态整合校验（四位置/body/refs/a-b/eval/结果/泄漏） |
| `final_check.py` / `final_hashes.json` | 组级最终 hash 与 r5 边界例复核 |
| `REPORT.md` | 本报告 |

## 10. 第 4 轮定向修复（上级独立复跑 99/100 → 100/100）

### 10.1 上级发现（原文事实）

- 上级用 r3 落地描述（`ff765e95…`，973 字符）独立复跑 100 例 × 5 次（**新进程**，`results_lead_confirm.json`）：**99/100**。
- 唯一失败：`id=88`（category=`连续推理无自检`，should_trigger=false），query = `First step is done. Continue the same calculation chain and give me the final number.` → 触发 **1/5**，`run_bools=[F,F,F,T,F]`。
- 其余 99 例全过（trigger 50 全 5/5；should-not 49/50 全 0/5）。
- 结论：r3 的 skip 侧对「纯按步代入的算术链」边界不稳；r3/r3b 的同集两跑 100/100 未能发现该抖动。

### 10.2 r4 最小必要改动

- **触发侧不动**：保留「哪怕只是一个关键数字要进结论、只有你自己算过、正想找人盲复算，也算」——确保 id=29 仍 5/5。
- **skip 侧强化**：中文加入「继续同一条纯计算链、每步直接代入下一步、无需独立判断」；英文把 `judgement-free calculation chains` 展开为 `a pure calculation chain where each step feeds the next with no independent judgement`。
- 用「**无需独立判断**」作为分界词：id=88 是逐步代入、无独立判断；id=29 是关键数字进结论且需要独立/盲复算。
- 只改 description 行；未写任何用例原句；长度 1013/1024。

### 10.3 r4 验证

| 轮次 | passed | trigger 召回 | should-not 误召回 | id=29 | id=88 |
|---|---|---|---|---|---|
| round4（本支线，新进程） | 100/100 | 100% | 0% | 5/5 | 0/5 |
| round4b（本支线，再一次新进程） | 100/100 | 100% | 0% | 5/5 | 0/5 |
| **lead-r5（组级，写回后新进程）** | **100/100** | **100%** | **0%** | **5/5** | **0/5** |

- r4 / r4b 两次均 100/100 后才写回四位置；写回后组级新进程 r5 再 100/100（三次连续全绿）。
- 写回校验：四位置全文一致 `d96f71f3…`；body `f4efc8fc…`；refs 12 文件不变；a/b 不变。

## 11. 本轮未做

- 未改 SKILL body、`references/**`、`rules-7-a/b`、AGENTS.md、ANCHORSHISTORY.md、public/、cherry/opencode 源码、`.eureka/rules/**`。
- 未启 dev、未 git、未碰共享核/桥。
- 未跑 GN-004。
- 未读取/使用过期 key（`deepseekapi-oc.md`）；未在任何输出/证据中写入 key。
