# G0 改名 / 别名 / 31 例召回 · 叶汇总（g0）

> 本文件为叶级结论；不宣称整体闭合（组级另行整合）。

## 1. 改名与四位置一致性

| 项 | 值 |
|---|---|
| 旧名 | `G0-meta-discipline-ritual` |
| 新名 | `G0-zero-mask-meta-discipline-ritual` |
| 四位置 | `.opencode/skills/`、`.eureka/skills/`、`D:\机械化内存整理\.opencode\skills\`、`D:\opencode与deepseek原生输出测试\.opencode\skills\` |
| references | 随目录迁移，四位置均存在 |
| 旧目录 | 四位置 `Test-Path` = False |
| 四份 SKILL.md sha256 | 全等：`8eddc49ab4de5d07f92407dae8dffb268a49feba9f0c67baf8fc74d62c0e3e49` |

## 2. description（新，全文）

> 本回合第一个实质工具结果后先自问：是不是长任务、非一次小查询？要读多份日志/文件/模块，或共用同一 schema/口径；或结论是你自己写的代码/脚本/指标/看门狗/报告，测试也是你写的；或要核查资料、引用、数据能否对上、来源是否冲突；哪怕只有一个关键数字要进结论、只有你算过、正想找人盲复算，也算。命中就加载：分清哪些并行、哪些交别人、哪些自己收口，结论要不要交不知道你答案的人独立核对、盲复算。自己写的代码自己审、自己算的数字自己核，都不算独立验证。一步查询、闲聊、紧急止血、单文件小改、翻译、简单计算、同一条纯计算链直接做。本skill别名lelouch/suzaku/Zero。Use after the first tool result if the task is long, not a small query: multiple log sources, files, or modules; parallelizable parts; a shared schema or field; a self-built artifact (code, script, metric, watchdog, report) only you checked; fact-checking conflicting sources; or one key number or verdict you computed and will deliver. Trigger even if each step looks serial and doable. Do not skip when the only verification is your own review of your own work. Skip one-step queries, chat, urgent firefighting, single-file edits, single commands, translation, simple arithmetic, a pure calculation chain where each step feeds the next with no independent judgement, format conversion, polishing, one-doc summary.

- desc_len = **1007**（≤1024）
- raw line（含 `description: ` 与引号）= **1022**（≤1024）
- value with quotes = **1009**

## 3. 指纹（改前 / 改后）

| 项 | 改前（旧名+旧 desc） | 改后（新名+新 desc） |
|---|---|---|
| desc_len | 1013 | 1007 |
| desc_sha256 | `731ff9d9876fd211c239328f869be71ffca81e7f1929722a2bdc8fed5f293f3a` | `a886516373d2950bc7300f9857cdb98da9323d023a2133a3e6c85a0b0b2b83c2` |
| body_sha256 | `f4efc8fc0782b4c0e2bbb184df6da9a367bca77e05e07ac47777f2200bd26e48` | `11b25d881024fb7061b2c2999b6569cac10e6070102640614794b45c6636c6f3` |
| file_sha256 | `d96f71f37e08dacd0c1f86c97fc1671186e3c92242884e3052e1b3e4330bb932` | `8eddc49ab4de5d07f92407dae8dffb268a49feba9f0c67baf8fc74d62c0e3e49` |

> **body 说明（如实）**：任务要求「正文标题同步新名、body 其余逐字节不变」。标题行变更导致 `body_sha256` 变化；**去掉首行标题后**的 body sha256 改前=改后=`c8f43790f6e383aefa10676de346559548fc3e9c7deddd54d260befb232911fb`，证明仅标题行变动。

## 4. 活动引用更新与旧名残留

| 面 | 结果 |
|---|---|
| 四仓 `rules-7-b.md` L75 | 已换新名；四份 L75 逐字节一致；四文件 sha256 全等 `e55293e3…` |
| `AGENTS.md` §4.1.1 L111 + §4.17 L575 | 已换新名（3+1 处）；旧名活动引用 = 0 |
| `ANCHORSHISTORY.md` | 追加「v45+ G0 改名（2026-11-06）」；v40~v44 历史行旧名**保留未改** |
| `.opencode/**` + `.eureka/**`（排除 archive） | 旧名命中 **0** |
| `current-note.md` | 子代理只读；L39/L43 旧名原文与建议替换见 `current_note_suggestions.md`（待主线程应用） |
| 历史文件 | `.trae/documents/**`、`.trae/specs/**` 共 73 文件 / 189 处旧名，**保守保留**（清单见下） |

历史旧名文件（按目录归类，节选代表路径）：
- `.trae/documents/20261104_模块0_元纪律与仪式落地.md`（17）
- `.trae/documents/meta-discipline-ritual_20261104/**`（acceptance_package / snapshots / p2a~p6a 等，约 70 文件）
- `.trae/specs/**`（历史任务四锚/note 中的旧名）

## 5. 召回评测（F40 适配器 + eval_trigger.py，31×5）

| 阶段 | 名称/描述 | trigger | not | failed | aborted | outstanding | wall |
|---|---|---|---|---|---|---|---|
| baseline | 旧名 + 旧 desc | 16/16 | 15/15 | 无 | None | 0 | 81.1s |
| final | 新名 + 新 desc | **16/16** | **15/15** | 无 | None | 0 | 72.6s |

- 别名：t01(lelouch)=5/5、t02(suzaku)=5/5、t03(Zero)=5/5。
- 长度桶（最终）：short 11 / medium 17 / long 3；domain 10 类。
- 判据读 `out.json` 的 `summary`：final `trigger_pass=16/16`、`not_pass=15/15`、`failed=[]`、`outstanding_runs=0`。

> **口径冲突说明（如实）**：SPEC §1 规定「基线 31/31 → 记录无需改 description 并保留原文」；本叶任务 TASK A 明确要求改名 + 追加别名，故仍执行 description 变更，并以 final 31/31 验证不回归。

## 6. GN-004 聚集性专项审查

- `task_id`：`ses_e4dc386adffe8raslVimxpBnDg`
- 结论：**警示放行（CAUTION-PASS）**，无 HARD；SOFT_BLOCK×1 + SOFT×4 + 观察×3。
- 详见 `gn004_cluster.md`；本叶已做低风险响应（别名入 description、删除部分题面否定语、n13 改近邻 not、t12 改真实角色场景）。

## 7. s0401 写前闸门记录

- 目标：四位置 G0 skill 目录（`.opencode/skills` / `.eureka/skills` / 两个外部测试工程）、四仓 `rules-7-b.md`、根 `AGENTS.md`、`ANCHORSHISTORY.md`。
- 场景归类：**核心资产**（全局 `AGENTS.md`、规则仓、`.eureka/skills` 受控白名单）+ **破坏性动作**（目录改名）→ 本叶任务含人类显式授权 → **ALLOWED**（轻量判定，路径命中授权清单）。
- 未触碰：`.trae/**`、`.eureka` 其他 skill、`.opencode` 其他 skill/rules（G0 引用除外）、`public/`、cherry、opencode 源码；未 git、未启 dev。

## 8. 证据清单

- `cases.json` / `cases.md` / `baseline_cases.json`
- `gn004_cluster.md`
- `snapshots/{opencode,eureka,mechanized,native}/SKILL.md`（改前）
- `baseline_desc.txt` / `baseline_results.json` / `baseline_fingerprint.json` / `baseline_ckpt.jsonl`
- `final_desc.txt` / `final_results.json` / `final_fingerprint.json` / `final_ckpt.jsonl`
- `adapter_baseline/` / `adapter_final/`
- `current_note_suggestions.md`
- `summary.md`（本文件）

## 9. 残余 / 风险

1. 别名负例缺失：`Zero` 为高频词，未覆盖「含别名但非元任务」的 not，存在 fail-open 理论风险。
2. 自主触发未测：31 例 trigger 均由题面给出元动作/触发条件，GN-004 SOFT-4 未响应。
3. 域级结论不成立：域样本量不足（GN-004 SOFT-5）。
4. `current-note.md` L39/L43 仍有旧名，待组级主线程应用建议替换（子代理只读）。
5. 历史文件旧名保留（73 文件），按纪律不改。
6. SPEC 与叶任务的 description 变更口径差异已登记（见 §5）。
