---
timestamp: "2026-10-17"
wp: "f31-architecture-audit / B1 审计主体 / B-01（冗余/重复扫描）"
submission: "debt_B01_redundant：类型① 冗余文件 + 类型② 重复实现 扫描分册"
write_face: "本文件（唯一写入面）+ test_reports/f31/b01/**（证据落点）"
evidence_face: "test_reports/f31/b01/（dups ×12 / scan ×7 / pairs_check / counts_check / tree ×2 / 红先证案卷）"
status: "已闭合（本 WP 级：逐项五字段在案 + 证据路径齐 + 红先证两跑过）"
open_items: 3
---

# f31 · B-01 冗余/重复扫描（debt_B01_redundant.md）

> **锚位**：f31 支线（架构审计与清理）Route B 工作包 **B-01「冗余/重复扫描」** 的交付件（ledger 分册）；第二落点 = `.trae/specs/f31-architecture-audit/ledger/`。
> **依据**：`topology.md §3.2` B-01 行独立闭合判据（「当运行引用扫描脚本，冗余文件 / 备份临时文件 / 重复实现应逐项含{类型、证据、影响、优先级、建议动作}，且每项有实体证据路径」）；`tasks.md §3.1` VB-B 行；`checklist.md §二` B-01 行；`debt_intake.md`（B-00：六类型定义 §1.1 / IN/OUT §1.2-1.3 / 优先级 §三 / 证据口径 §四 / 分工 §五 / 红先证计划 §6.2 / 保守档 §七）；`baseline_snapshot_T0.md`（现状参照）。
> **审计期纪律**：只读扫描、零清理（I1/I3 + s0602 §Context——扫描期禁删除/修改/重构/归档）；判定挂实体证据（I6）；本叶只登记不定性（性质/去留裁定归 C-01/C-02；不判「无用」的口径按 B-00 §七 保守档执行）；证据不足 → 「当前不可判定」（SC-3）。
> **撰写时间**：2026-10-17（T1）；执行者：f31·B1·B-01 委派 subagent（只读全域；写面 = 本文件 + `test_reports/f31/b01/**`）。
> **证据总目录**：`test_reports/f31/b01/`（dups_* / scan_* / pairs_check / counts_check / tree_* / red.txt / green.txt / red_fixture.md）。
> **编号段**：`D-B01-nnn`（债项，供 C-01/C-02 交叉引用与计数核对）；`RG-B01-nn`（保守档登记面，非债项）。

## 〇、三段交接（rules-5 §二）

| 段 | 内容 |
|---|---|
| (1) 工程过程 | ① 读 B-00 intake / A-05 / A-06 分册 / baseline T0 / s0602（Action Flow 1–2 口径已在 B-00 固化为范围+优先级+证据口径）；② 实跑 E12 单点工具分片——`dups` ×12 片（根级单文件组 / 隐藏域组 / `.trae/specs` / `modules` / `evidence`+`tests`+`sandbox` / skills 双树含分侧 / rules 三本 / `.trae/documents` / `public` / `test_reports`）+ `scan` ×7 片（`.trae/skills` 引用面 / `seq_X*` 溯源 / 时间戳串 / `f17_r3_seq` 溯源 / `dummy` 溯源 / `deepseekapi` 溯源）；③ 近重复对件 md5/size 抽查（pairs_check）；④ 计数与树回执（counts_check + tree×2）；⑤ 分诊 → 债项 15 行 + 登记面 30 行；⑥ 红先证两跑（红：fixture 预植无证据行必须 FAIL；绿：原账本必须 PASS）。 |
| (2) 交接状态 | **已闭合（本 WP 级）**——闭合信号逐条核对见 §八；上游 CP-f31-1 汇总与 GN-004 T2 由主线执行。 |
| (3) 最终结果 | 债项 **15**（类型① 14 / 类型② 1；高 1 / 中 3 / 低 11）+ 保守档登记 **30** 行（T1~T7 及跨域）；工具运行 **19** 次全有回执；红先证两跑通过（§六）；残留 3 项见 §七。 |

## 一、范围、方法与证据总览

### 1.1 范围边界（依 B-00 §1.2/§1.3，本叶逐字执行）

- **IN（只读）**：根级游离（**全枚举 24 件**，`baseline_snapshot_T0.md §三-6` 口径，本叶复核计数一致）；自建域（`modules/**`、`.trae/**`、`.opencode/**`、`public/**`〔**仅登记不触碰**〕）；证据装置域（`evidence/**`、`test_reports/**`、`probe-targets/**`、`sandbox/**`、`tests/**`）；遗留候补（`cherry-studio/**` 仅登记，呼应 A-02）。
- **OUT（不判「无用」）**：`opencode/**`、`cherry-studio-v1.9/**`、`vscode/**`、`.nodejs/**`、`.git/**`。
- **保守档**（B-00 §七 T1~T7，未裁决前一律执行）：T1 历史/证据域=清单级；T2 生成物/缓存=仅观察登记；T3 运行/状态域=仅登记（`.anchors`/`.eureka` 排除删除）；T4 依据/资料域=排除出「无用」判定仅登记；T5 人类资产类=不判（只登记）；T6 `cherry-studio/**`=与 A-02 交叉不单独判；T7 装置/工具类=仅登记，判「无用」须先证零消费+人类确认。

### 1.2 方法与器械（E12 单点资产，无双写）

- **执行工具**：`test_reports/f31/tools/f31_tools.py`（scan/dups/rows/tree——E12 单点资产，B-01/B-02/C-03 复用；本叶未另写任何扫描脚本）。
- **`dups` 分片 ×12**（同 size 再同 md5 分组；排除 node_modules/.git/`__pycache__`/`.pytest_cache` 等默认面）：

| # | 片（roots） | FILES | DUP_GROUPS | WASTED_BYTES | STATUS | 回执 |
|---|---|---|---|---|---|---|
| 1 | 根级 24 文件（逐一列举） | 24 | 1 | 0 | OK | `dups_1_root_files.txt` |
| 2 | `.dbg`+`skill_tune_env`+`probe-targets` | 42 | 0 | 0 | OK | `dups_2_dbg_tune_probe.txt` |
| 3 | `.trae/specs` | 237 | 0 | 0 | OK | `dups_3_trae_specs.txt` |
| 4 | `modules` | 434 | 1 | 20 | OK | `dups_4_modules.txt` |
| 5 | `evidence`+`tests`+`sandbox` | 14646 | 23 | 142921 | OK | `dups_5_evidence_tests_sandbox.txt` |
| 6 | `.trae/skills`+`.opencode/skills`（交叉） | 241 | **85** | 922512 | OK | `dups_6_skills_pair.txt` |
| 6a | `.trae/skills`（单侧） | 113 | 0 | 0 | OK | `dups_6a_trae_skills_only.txt` |
| 6b | `.opencode/skills`（单侧） | 128 | 0 | 0 | OK | `dups_6b_opencode_skills_only.txt` |
| 7 | `.trae/rules`+`.opencode/rules`+`.eureka/rules` | 27 | 0 | 0 | OK | `dups_7_rules_multi.txt` |
| 8 | `.trae/documents` | 3678 | **75** | 1594717 | OK | `dups_8_trae_documents.txt` |
| 9 | `public` | 36 | 0 | 0 | OK | `dups_9_public.txt` |
| 10 | `test_reports` | 200001 | ≥8348 | ≥2514960339 | **CAP_REACHED**（边界在案，§7-2） | `dups_10_test_reports.txt` |

- **`scan` 引用面 ×7**（literal/regex；默认排除面同 dups）：

| # | pattern | roots | SCANNED | 命中 | 回执 |
|---|---|---|---|---|---|
| 1 | `\.trae[/\\]skills`（regex） | `.opencode`+`.trae/specs` | 382 | 56 文件 / 134 处 | `scan_1_trae_skills_refs.txt` |
| 2 | `seq_X[12]`（regex） | `.trae/documents`+`.trae/specs` | 3749 | 5 文件 / 8 处（**全为本支线自身件**） | `scan_2_seq_refs.txt` |
| 3 | `1759600000000` | `.trae` | 3992 | 5 文件 / 6 处（**全为本支线自身件**） | `scan_3_timestamp_refs.txt` |
| 4 | `1759600000000` | `.opencode`+`modules`+`tests` | 595 | **0** | `scan_4_timestamp_refs_wide.txt` |
| 5 | `f17_r3_seq` | `.trae/documents`+`.trae/specs` | 3749 | 2 文件 / 4 处（**来源档在案**：`20261005_模块0_F17_R3兜底设计与注入验证.md`） | `scan_5_f17r3seq_refs.txt` |
| 6 | `dummy` | `.trae` | 3992 | 5 文件 / 8 处（**全为本支线自身件**） | `scan_6_dummy_refs.txt` |
| 7 | `deepseekapi` | `.trae/specs`+`.trae/documents` | 3749 | 72 文件 / 134 处（**授权与使用登记密布在案**——T5 登记依据） | `scan_7_deepseekapi_refs.txt` |

- **注**：`dups`/`scan` 的排除面按工具默认（`node_modules`/`.git`/`__pycache__`/`.pytest_cache` 等）；`public` 面排除 9 件 `.pyc` 后计 36 文件（全量 45，见 D-B01-013）。

### 1.3 器械自检（观测动作发生性——逐项）

| 项 | 记录 |
|---|---|
| 工具运行输出非空 | 19 次运行全部有回执（§1.2 两表逐行；`stats` 计数均回显 > 0） |
| `dups` FILES 计数 > 0 | 最小片 = 24（根级）；最大 = 200001（片 10） |
| `scan` FILES_SCANNED > 0 | 最小 = 382（片 1）；最大 = 3992（片 3/6） |
| 枚举非空 | 根级 24 文件全枚举（`counts_check.txt`：FILES=24/DIRS=27 与 T0 一致）；`tree_trae_specs_top.txt` 41 目录 + 3 文件；`tree_test_reports_top.txt` 顶层 1069 文件 + 63 目录 |
| 正控（判据非恒零能力） | 片 1=1 组 / 片 4=1 组 / 片 5=23 组 / 片 6=85 组 / 片 8=75 组 / 片 10=≥8348 组（**六片分别给出非零组数**，扫描器活性对证） |
| 边界显式 | 片 10 = CAP_REACHED（cap 命中即停；下限已量化——§7-2） |

> 任一自检不成立 → 该项判「当前不可判定」。本次全部成立（唯片 10 为**有界截断**，已按「下界量化 + 边界在案」处理）。

## 二、根级游离文件逐项评估（24 件全枚举）

> 枚举口径 = `counts_check.txt`（24 文件与 T0 逐名一致，零漂移）。分诊列：指向债项 `D-B01-nnn`；或登记面（T5/T7 等）；或「非本叶类型」（落位/裁定归 A-06/C-01）。

| # | 对象（根级） | 体量（B） | 分诊 | 依据/证据（详证见对应行） |
|---|---|---|---|---|
| 1 | `.gitignore` | 822 | 非本叶类型（合规在案） | R18 授权例外（A-06 RF-01 同判；本叶不复判） |
| 2 | `1759600000000` | 0 | **D-B01-002** | 0B 时间戳名；零引用证据齐 |
| 3 | `AGENTS.md` | 73010 | 非本叶类型（常驻锚点） | AGENTS §4.1（A-06 RF-03） |
| 4 | `ANCHORSHISTORY.md` | 52947 | 非本叶类型（锚点） | AGENTS §4.1/§4.3（A-06 RF-04） |
| 5 | `OPENCODE_MIGRATION.md` | 13155 | 登记（RG-B01-30） | f23 S-18 判「历史来源」（不读取不依赖）；去留归 C-01 |
| 6 | `README.md` | 10668 | 非本叶类型（锚点） | rules-5 锚点#1（A-06 RF-06） |
| 7 | `STARTUP.md` | 22504 | 非本叶类型（授权在案） | 20261008 档 + AGENTS 头注（A-06 RF-07） |
| 8 | `bridge_guardian.py` | 41136 | 登记（T7，RG-B01-25） | 20260928 档 E17 桥守护（A-06 RF-08） |
| 9 | `current-note.md` | 31551 | 非本叶类型（锚点） | rules-5 七字段（A-06 RF-09） |
| 10 | `debug-blackbox-bringup-flash.md` | 6152 | **D-B01-012** | 调试会话主档；去留/归档归 C-02 |
| 11 | `debug-u6-question-card-lost.md` | 10495 | **D-B01-012** | 同上 |
| 12 | `deepseekapi-oc.md` | 150 | 登记（T5，RG-B01-19） | f22 E3a 授权在案；值不转写 |
| 13 | `deepseekapi.md` | 115 | 登记（T5，RG-B01-19） | f16~f22 系列授权在案；scan_7 密布引用 |
| 14 | `dummy` | 56359 | **D-B01-003** | 游离副本；与 AgentChat.tsx 非同文（md5 异） |
| 15 | `run_pnpm.py` | 781 | 登记（T7，RG-B01-25） | 20260901 档 workaround 固化载体（A-06 RF-15） |
| 16 | `seq_X1.log` | 1162 | **D-B01-001** | f17 R3 序列复跑残留（内容自证 + scan_5 来源档） |
| 17 | `seq_X1_err.log` | 0 | **D-B01-001** | 空件（与 #18 及 #2 同组 md5） |
| 18 | `seq_X2.log` | 0 | **D-B01-001** | 空件 |
| 19 | `seq_X2_err.log` | 96 | **D-B01-001** | 报错残留（`can't open file 'D:\eureka_agent\f17_r3_seq.py'`——根目录误跑证据） |
| 20 | `start_dev.py` | 43141 | 登记（T7，RG-B01-25） | 20260920 档一键启动体系（A-06 RF-20） |
| 21 | `不要阅读的人类备忘.md` | 14682 | 登记（T5，RG-B01-21） | 本审计未读取其内容（A-06 RF-21） |
| 22 | `人类S5前备忘笔记.md` | 16704 | 登记（T5，RG-B01-22） | s5-finalization 效力来源 |
| 23 | `人类关于S5启动提示词版.md` | 3217 | 登记（T5，RG-B01-23） | 同上 |
| 24 | `资本论_读书笔记.md` | 86313 | 登记（T5，RG-B01-20） | 来源登记在案（A-06 RF-24） |

**小结**：24/24 逐条有分诊；根级发案债项 = D-B01-001（4 件簇）/ 002 / 003 / 012（2 件）——共 4 条、覆盖 8 文件；其余 16 件为登记面（T5/T7/跨域）或非本叶类型。违例 0；「当前不可判定」0（各条证据齐）。

## 三、债项清单 · 类型①（冗余文件）

> 五字段 = {类型、证据、影响、优先级、建议动作}（B-00 §4.1）；**无证据不入清单**；建议动作仅为「建议」（执行期独立断面 + G-f31-1~4 逐项闸门；本叶零执行）。

| 编号 | 类型 | 证据（路径+片段/计数） | 影响 | 优先级 | 建议动作 | 关联（A 路对象/待裁项） |
|---|---|---|---|---|---|---|
| D-B01-001 | 冗余文件（临时/日志残留簇） | 4 件簇：`seq_X1.log` 1162B（首行 `[22:28:03] prep seed: …f17_userdata`）；`seq_X1_err.log` 0B；`seq_X2.log` 0B；`seq_X2_err.log` 96B（`python: can't open file 'D:\eureka_agent\f17_r3_seq.py'`）——`pairs_check.txt`（逐件 md5/size）+ `dups_1_root_files.txt`（0B 三件同组 md5=d41d8cd9…）+ `scan_5_f17r3seq_refs.txt`（来源档 = `20261005_模块0_F17_R3兜底设计与注入验证.md`） | 维护（根级游离；非运行面） | 低（生成物/日志类；无功能影响） | 删除（候补；执行期过 G-f31-1 闸门） | A-06 RF-16..19（同对象多维证据；去留归 C-01/C-02） |
| D-B01-002 | 冗余文件（0B 时间戳游离件） | `1759600000000` 0B；`dups_1_root_files.txt`（与两空 seq 同组 md5=d41d8cd98f00b204e9800998ecf8427e）；零引用证据：`scan_3_timestamp_refs.txt`（`.trae` 3992 文件仅命中 f31 自身 6 处）+ `scan_4_timestamp_refs_wide.txt`（`.opencode`+`modules`+`tests` 595 文件 0 命中） | 维护（根级游离；非运行面） | 低（空件、无消费面） | 删除（候补；执行期过 G-f31-1 闸门） | A-06 RF-02 |
| D-B01-003 | 冗余文件（游离源码副本） | `dummy` 56359B / md5=`f656a67d3ccf5394755b71210a08a868`；对位 `cherry-studio-v1.9/src/renderer/src/pages/agents/AgentChat.tsx` 71239B / md5=`88756ff8b5f9fcb47a913cf07054163b`（**非同文**：尺寸/md5 双异，首行同为 `import { loggerService } from '@logger'`）——`pairs_check.txt`；溯源：`scan_6_dummy_refs.txt`（`.trae` 3992 文件 8 处命中全为本支线自身件，无来源登记） | 维护（根级游离；来源未明，存误读风险） | 中（游离副本、体量较大、溯源空） | 删除（候补；因来源未明，建议 C-01 复核后执行） | A-06 RF-14（同对象；A-06 判「游离候选」） |
| D-B01-004 | 冗余文件（空壳 spec 目录） | `.trae/specs/f23-rules-reconciliation/` **0 项**——`tree_trae_specs_top.txt`（0 entries）+ `counts_check.txt`（0 项复核）；内容已并入现行支线（`f24-dual-channel-suite/ledger/coordination_boundary.md` L90 在案） | 维护（结构整洁；零功能影响） | 低（空目录） | 删除（候补；执行期过 G-f31-1 闸门） | A-05 SP-16（D-01 同对象）；f24 coordination_boundary L90 |
| D-B01-005 | 冗余文件（空壳 spec 目录） | `.trae/specs/f24-ac-skill-alignment/` **0 项**——`tree_trae_specs_top.txt` + `counts_check.txt`；依据同上 L90（历史立项残留） | 维护 | 低（空目录） | 删除（候补；执行期过 G-f31-1 闸门） | A-05 SP-17（D-01）；verdict_S-07 旁证 |
| D-B01-006 | 冗余文件（空壳 spec 目录） | `.trae/specs/f25-prompt-methodology-unify/` **0 项**——`tree_trae_specs_top.txt` + `counts_check.txt`；依据同上 L90（内容已并入现行支线） | 维护 | 低（空目录） | 删除（候补；执行期过 G-f31-1 闸门） | A-05 SP-20（D-01） |
| D-B01-007 | 冗余文件（空壳 spec 目录） | `.trae/specs/f26-s-cluster-generalization/` **0 项**——`tree_trae_specs_top.txt` + `counts_check.txt`；依据同上 L90 | 维护 | 低（空目录） | 删除（候补；执行期过 G-f31-1 闸门） | A-05 SP-22（D-01） |
| D-B01-008 | 冗余文件（模块脚手架同文配置） | `modules/模块10_黑盒真相感知/.gitignore` == `modules/模块9_IDE监视宿主/.gitignore`（各 20B；同组 md5=`4ebeaea4b6d938afe4ecf061b7c6cd94`）——`dups_4_modules.txt`（modules 片唯一组） | 无（常规脚手架形态） | 低（登记性重复） | 保留观察（模块各自持有 `.gitignore` 为常规形态，无动作价值） | A-03 域（modules 全量 434 文件仅此 1 组） |
| D-B01-009 | 冗余文件（测试夹具竖版复制堆存） | `sandbox`/`evidence` 片 23 组中 **sandbox 19 组**（总额外拷贝 142921B）：`FA2隔离环境_归档_20261008/…作业区一/二` + `snapshot_rollup{,_w41,_w42}` 多套同文——含 `tools/verify.py` ×4（md5=731fc9cf…）、任务书/说明/纪要 8 类 ×4、`shared/interface.json` ×4、`README.md` ×5、`data/raw_input.csv` ×6、archive 台账 ×4、`keep.txt` ×3、`modify.md` ×2——`dups_5_evidence_tests_sandbox.txt` | 维护（装置域内；非运行） | 低（T7 装置域；判「无用」须先证零消费+人类确认） | 保留观察（T7 保守档；处置归 C-01/C-02） | A-06 RD-20（sandbox）；B-00 §七 T7 |
| D-B01-010 | 冗余文件（导出包内复跑重复） | `evidence/T9N` **4 组**：`e29/…new_export*/app_log_tail.txt` ×4（md5=b035e95d…，25991B×3 额外）、`e27/pre_fix_snapshot/governance_submit.{global.pre_delete,repo}.ts` ×2（6172B）、`e31/ch6.txt`==`e34/reg_typecheck_node.txt`（249B）、`e31/ch5.txt`==`e36/regression_typecheck_web.txt`（246B）——`dups_5_evidence_tests_sandbox.txt` | 维护（证据域内） | 低（T1 历史证据域清单级） | 保留观察（T1 保守档；处置归 C-01/C-02） | A-06 RD-15/EV-01（evidence 落点在案） |
| D-B01-011 | 冗余文件（案卷/快照重复堆存） | `.trae/documents` **75 组**逐字节重复（FILES=3678；额外拷贝 1594717B）——主体 = `archive/assets/skill/*改前快照` 多轮同版（如 `craft_audit.py` ×4、`purify_scan.py` ×3、`HISTORY.md` 组 ×2 多对）+ f13 证据包多轮复跑（如 `T9B/b1_fixsnap`==`b4_presnap` 多对、`T9A` importgraph ×4）+ 活档↔归档同文 2 例（`20261007_模块0_跨支线协同纪律skill设计.md`==`archive/assets/skill/20261007_…_v2批准留档.md` md5=9e02bbe4…；`methodology/report_波普尔之剑…`==`archive/anchors/methodology/…v1.2快照.md` md5=a0b8d381…）——`dups_8_trae_documents.txt` | 维护（留痕域内） | 低（T1 清单级；机制性快照留存为主） | 保留观察（T1 保守档；处置归 C-01/C-02） | A-05 DOC-1（documents 计数宿主） |
| D-B01-012 | 冗余文件（调试会话档去留） | `debug-blackbox-bringup-flash.md` 6152B / md5=`ece80ba848201303c3d45bf54306ab03`；`debug-u6-question-card-lost.md` 10495B / md5=`373bc5548a62acc9972ae87f5d99f0ae`（两件内容各自唯一、非同文）——`pairs_check.txt`；主档登记：20260920/20260921/20260904 档（A-06 RF-10/11） | 维护（根级游离历史工作档） | 低（历史草稿类；无运行影响） | 归档（候补；排期归 C-02） | A-06 RF-10/11（同对象） |
| D-B01-013 | 冗余文件（受保护边界内生成物堆存） | `public/interface_stub/__pycache__/` **9 件 `.pyc`**（U0~U7+U5p 同名对应；6092/2409/4252/2464/4651/3691/3415/2732/2400 B）——glob `public/interface_stub/__pycache__/*` 逐件命中 + `baseline_snapshot_T0.md §三-4`；生成归属静态不可追溯（A-04 O-A04-04） | 无（不进运行面；受保护边界内的整洁项） | **高（受保护边界内的混乱——§三 高③ 条款；仅登记，**任何处置须 G-f31-4 人类显式授权**） | 保留观察（仅登记；零例外禁删——rules-0 §四-10） | A-04 D-A04-01（同对象；落位镜头判偏差 L1）；B-00 §七 T2（生成物）＋§三 高③（保护边界条款升级） |
| D-B01-014 | 冗余文件（证据域体量/重复总量级） | `test_reports` 顶层 FILES=1069 / DIRS=63（`tree_test_reports_top.txt`）；单件峰值 `start_dev_latest.log`=2162124310B（≈2.06GB）、`start_dev_stdout.log`=90437495B、`start_dev_dev-300.log`=107930465B、`start_dev_dev-100.log`=31422516B；`dups_10_test_reports.txt`（CAP_REACHED：FILES_CONSIDERED=200001 / DUP_GROUPS=**≥8348** / WASTED=**≥2514960339B**；样本簇 = `f17_r4` 基准包内嵌仓库子树快照（同一文件 ×53/54 副本，如 `.trae/documents/20260922_模块0_锚点体系建立.md`、`test_reports/f13_*` 各 ×53）+ `userdata`×8 实例 Cache_Data/IndexedDB 二进制块组） | 维护（磁盘/备份/检索负载；非运行） | 中（持续加重维护负载；规模量化下界已立） | 保留观察（T1 清单级；体量与重复数据已列档；处置与轮转归 C-01/C-02） | A-06 RD-22/DT-02（计数宿主）；B-00 §七 T1 |

## 四、债项清单 · 类型②（重复实现）

| 编号 | 类型 | 证据（路径+片段/计数） | 影响 | 优先级 | 建议动作 | 关联（A 路对象/对照面） |
|---|---|---|---|---|---|---|
| D-B01-015 | 重复实现（双树近似整体重复） | `.trae/skills`（27 目录/113 文件）↔ `.opencode/skills`（29 目录/128 文件）：交叉 **85 组逐字节相同对**（WASTED=922512B）；分侧复核 `.trae`=113 文件 0 内部组、`.opencode`=128 文件 0 内部组 ⇒ **85 组均为跨树 1:1 对**（`dups_6_skills_pair.txt`/`dups_6a`/`dups_6b`）；`counts_check.txt`：公共 27 目录两树各 113 文件（其中 85 对同文、每侧 28 文件无对侧同文）；`.opencode` 独有 2 目录 15 文件（`cross-branch-coordination` 9 + `trae-to-opencode-migration` 6）；消费面证据：`scan_1_trae_skills_refs.txt`（134 处/56 文件——迁移 skill 视 `.trae` 为 source/canonical；`anchor-purification` 路由校验默认扫描面含 `.trae/skills`；f23 以 `.opencode` 单侧为对象面） | 维护（双维护负载；两树各有登记在册角色） | 中（重复规模明确、差异面受 f23 登记覆盖；收敛涉及迁移链/晋升路径语义） | 移交（C-01 裁定收敛策略；f23 对照，不重判） | A-05 §六 SD-1/SD-2；f23 `renumber_map.md`/`landing_changeset.md`/`redirect_20261016.md`；S-08 §五-3（投影差异登记）、S-13 §三(b)（源侧滞后）、S-02 §五-2（残留）——差异面均已受 f23 登记覆盖 |

**候选评估记录（评而未立债——防"漏评"，非"漏项"）**：

| 候选 | 评估结论 | 证据 |
|---|---|---|
| spec 双目录族 4 对（f23/f24/f25/f26 各 ×2） | 重复实体 = 4 个空壳目录（已逐项列 D-B01-004..007）；活族内容**零重复**（`.trae/specs` 237 文件 0 组）→ 不另立债项 | `dups_3_trae_specs.txt`；`tree_trae_specs_top.txt` |
| rules 三本并存（`.trae`/`.opencode`/`.eureka` 各 9） | 27 文件**0 逐字节相同**——"重复"在字节面不成立；三线并存及差异收敛受 f23 R-01..R-09 差分册治理（A-05 §五核验）→ 不另立债项（登记为准） | `dups_7_rules_multi.txt`；A-05 §五 |
| `deepseekapi.md` vs `deepseekapi-oc.md` 近重复 | 非同文（115B vs 150B；域名不同：`api.deepseek.cn` vs `opencode.ai/zen/go`）；T5 人类资产 → 不立债项（登记 RG-B01-19） | `pairs_check.txt` |
| `seq_X1.log` vs `seq_X1_err.log` 近重复 | 已并入 D-B01-001（簇级） | `pairs_check.txt` |
| `debug-*` 两件近重复 | 非同文；已列 D-B01-012 | `pairs_check.txt` |
| `.dbg/` 13 件 | 0 重复组（`dups_2`）；T3 运行/调试域 → 登记（RG-B01-13） | `dups_2_dbg_tune_probe.txt` |

## 五、保守档登记面（非债项；不判「无用」、不设处置建议）

> 依据 = B-00 §七 保守档（T1~T7）与 §1.3 排除面。本区**只登记**（计数/体量/依据），逐项处置归 C-01/C-02 流程；`public`/`.anchors`/`.eureka` 等对象**排除删除**（星空纪律见 I3/§一.1）。

| 登记号 | 对象 | 计数/体量 | 保守档 | 登记依据（证据） | 交口 |
|---|---|---|---|---|---|
| RG-B01-01 | `evidence/`（根级） | 2 项（`T75/`+`T9N/`；递归 399 条在案） | T1 清单级 | A-06 EV-01..04（`a06_evidence_tree.txt`）；本叶 `dups_5` 计其内 4 组（已列 D-B01-010） | C-01/C-02 |
| RG-B01-02 | `test_reports/`（根级） | 顶层 1069 文件 + 63 目录 | T1 清单级 | `tree_test_reports_top.txt`；体量/重复面已单列 D-B01-014 | C-01/C-02 |
| RG-B01-03 | `.trae/documents/` | 顶层 647（files 636 + dirs 11） | T1 清单级 | A-05 DOC-1；重复面已单列 D-B01-011 | C-01/C-02 |
| RG-B01-04 | `.trae/documents/test_reports/`（内嵌） | 24 项（T9 期原始日志 7 件 + frontend_gate 等 18 目录 + t9 红跑日志 2 件） | T1 清单级 | `counts_check.txt`；非现行落点惯例（现行证据域 = 根 `test_reports/`，f31 自身即例） | C-01/C-02（去留/归并） |
| RG-B01-05 | 根 `__pycache__/` | 2 件（随桥守护/启动脚本） | T2 仅观察 | `counts_check.txt`；A-06 RD-11 | C-02 |
| RG-B01-06 | 根 `.pytest_cache/` | 1 项（`v/`） | T2 仅观察 | `counts_check.txt`；A-06 RD-08 | C-02 |
| RG-B01-07 | `.tsc-verify/` | 1 项（仅 `node_modules/`；mtime 2026-08-07） | T2 仅观察 | A-06 RD-10（游离候选，来源未取证） | C-01/C-02 |
| RG-B01-08 | `modules` 生成物堆 | `__pycache__` 122 文件（模块0~6）+ `.pytest_cache` 37 文件（含顶层 `.pytest_cache`） | T2 仅观察 | `counts_check.txt`；A-03 A3-D-10（低优先·生成物散落） | C-02 |
| RG-B01-09 | `modules/模块8_IDE协同面/dist` 等构建产物 | 模块8/9/10 dist 在位（有消费：cherry alias / launcher） | T2 仅观察 | A-03；B-00 §七 T2（「dist 有消费，不可判删」） | C-01/C-02 |
| RG-B01-10 | `.anchors/` | 82 项（.gitkeep + 81 锚点 json） | T3（**排除删除**） | A-06 RD-01/HD-01 | C-01 知悉 |
| RG-B01-11 | `.eureka/` | 8 项（f23 落位） | T3（**排除删除**） | A-06 §四-4.2 对账；A-05 §6.3 | C-01 知悉 |
| RG-B01-12 | `.eureka-self-iteration/` | 4 实例数据根（含已知旧路径遗物登记项） | T3 | A-06 RD-04/§4.3；20261008 档 L127 | C-02（实例生命周期） |
| RG-B01-13 | `.dbg/` | 13 项（5 `.env` + 7 `trae-debug-log-*.ndjson` + 1） | T3 | `dups_2`（0 组）；A-06 RD-02 | C-02 |
| RG-B01-14 | `skill_tune_env/` | 6 项（`behavior_sim.py`/三画布/README/runs/） | T3/T7 | `dups_2`（0 组）；A-06 RD-21（popper-sword 隔离环境） | C-01 知悉 |
| RG-B01-15 | `eureka规划前置思考与资料/` | 8 项 | T4（排除出「无用」判定） | A-06 RD-14 | C-01 知悉 |
| RG-B01-16 | `工程预思考/` | 3 项（六稿所在域） | T4 | A-06 RD-26；AGENTS §4.2 | C-01 知悉 |
| RG-B01-17 | `理论基础/` | 3 项（论文源） | T4 | A-06 RD-27；AGENTS §〇/§4.3 | C-01 知悉 |
| RG-B01-18 | `关于aisdk的useChat与长程实践的理解/` | 1 项（196 行理论对照） | T4 | A-06 RD-25（A-06 判游离候选；本叶按 T4 登记） | C-01 |
| RG-B01-19 | `deepseekapi.md` + `deepseekapi-oc.md` | 115B + 150B（三字段；**值不转写**） | T5（不判只登记） | `scan_7`（134 处授权/使用登记）；f17~f22 系列 + 20261007 档；域名口径勘误登记（20261005 档 V-6） | 人类自决（禁 LLM 判删） |
| RG-B01-20 | `资本论_读书笔记.md` | 86313B / 706 行 | T5 | A-06 RF-24（来源登记在案） | 人类自决 |
| RG-B01-21 | `不要阅读的人类备忘.md` | 14682B | T5 | A-06 RF-21（未读取内容） | 人类自决 |
| RG-B01-22 | `人类S5前备忘笔记.md` | 16704B | T5 | A-06 RF-22（S5 效力来源） | 人类自决 |
| RG-B01-23 | `人类关于S5启动提示词版.md` | 3217B | T5 | A-06 RF-23 | 人类自决 |
| RG-B01-24 | `cherry-studio/`（非 v1.9） | 52 项 | T6（与 A-02 交叉） | A-02 判「在册·功能宿主」；A-06 RD-12 | A-02 / C-01 |
| RG-B01-25 | 根级装置脚本组 | `start_dev.py` 43141B / `run_pnpm.py` 781B / `bridge_guardian.py` 41136B | T7 | A-06 RF-08/15/20（授权链在案）；`tests/` 内同名单测在位 | C-01 知悉 |
| RG-B01-26 | `tests/` | 12 项（含 `contract/`、`integration/`） | T7 | A-06 RD-23 | C-01 知悉 |
| RG-B01-27 | `probe-targets/` | 10 项（GN-004 探针留存 + itest 夹具） | T7 | A-06 RD-18；`dups_2`（0 组） | C-01/C-02 |
| RG-B01-28 | `.trae/AC范式架构pipeline/` | 19 项（历史部署子系统） | 跨域登记 | A-05 TR-1/D-02（偏差 L1） | C-01 |
| RG-B01-29 | `.trae/tmp_leveldb/` | 7 项（`gn004_*.log` ×6 + `node_modules/`） | 跨域登记（生成物残留） | A-05 TR-6/D-03 | C-01 |
| RG-B01-30 | `OPENCODE_MIGRATION.md` | 13155B | 跨域登记 | f23 S-18（历史来源判定；不读取不依赖）；A-06 RF-05 | C-01 |

**OUT 边界声明（不判「无用」）**：`opencode/**`、`cherry-studio-v1.9/**`（含 `out-offset-*` ×18 生成物——归 A-02 D-A02-DEV-03，本叶只作边界声明）、`vscode/**`、`.nodejs/**`、`.git/**`。

## 六、红先证（两跑制）与器械自检案卷

> 纪律源：AGENTS §4.13（新增/修改判据用于判绿前先证能红）+ f31 tasks §3.2（B-01 行「预植一条无证据项 → 红」）+ B-00 §6.2。器械 = `f31_tools.py rows`（六列非空校验；证据列长度 ≥4）。

### 6.1 RED（反事实——必须 FAIL）

- **构造**：`red_fixture.md` = 本账本副本 + 预植行 `| D-B01-999 | 冗余文件 |  | 维护 | 低 | 删除（候补） | 红先证预植（证据列为空） |`（证据列置空）。
- **命令**：`python test_reports/f31/tools/f31_tools.py rows --file test_reports/f31/b01/red_fixture.md`
- **期望**：exit=1；`ROWS_FAIL` ≥1；FAIL 行含 `D-B01-999`（empty:证据）。
- **实测**：exit=**1**；`ROWS_FOUND=16`；`ROWS_FAIL=1`；`FAIL L251 D-B01-999: empty:证据`（完整输出见 `red.txt`）。
- **结论**：**判据非恒真（具备区分力）——RED 成立。**

### 6.2 GREEN（正向——必须 PASS）

- **命令**：`python test_reports/f31/tools/f31_tools.py rows --file .trae/specs/f31-architecture-audit/ledger/debt_B01_redundant.md`
- **期望**：exit=0；`ROWS_FAIL=0`；`ROWS_FOUND=15`（债项行数）。
- **实测**：exit=**0**；`ROWS_FOUND=15`；`ROWS_FAIL=0`（完整输出见 `green.txt`）。
- **结论**：**账本逐行五字段完整——GREEN 成立。**

### 6.3 器械自检记录（本叶）

| 项 | 记录 |
|---|---|
| 校验器回显（观测动作发生性） | 两跑均回显 `FILE=`、`ROWS_FOUND`、`ROWS_FAIL`（见 red.txt/green.txt；GREEN 回显 ROWS_FOUND=15 > 0） |
| fixture 与账本关系 | fixture = 本账本副本（逐字节）+ 1 预植行；副本落 `test_reports/f31/b01/`（写面内） |
| 命令与退出码留痕 | red.txt / green.txt 含 CMD + EXIT + 原始输出（UTF-8） |
| 子进程纪律 | 记录器经 Python `subprocess` + `creationflags=0x08000000`（无窗）拉起；单跑 < 5s；无长循环 |

## 七、未闭合项与交接口（显式；非沉默）

1. **处置断面未开**（依 I1）：本册 15 债项的「删除/归档/合并/保留」均为**建议**——执行期独立断面逐项过 G-f31-1~4；`public` 涉项须人类显式授权（D-B01-013）。
2. **`test_reports` 全量重复规模 = 当前不可判定**：`dups_10` 触 CAP（FILES_CONSIDERED=200001 / 组输出截断）——**已量化下界** = ≥8348 组、≥2514960339B 额外拷贝；如需全量精确值，须另排「分批全量重扫」（提高 `--max-files` 或按子目录分片；建议随 C-03 或追加批）。
3. **B-00 §七 七项待裁**（T1~T7）未裁期间，本叶按保守档执行（已遵）；若后续裁决调整深度/口径，本册对应行须重评（重开条件随 f31 checklist §六）。

**交接口**：C-01 汇总引本册 §三/§四（15 债项含五字段）+ §五（登记 30 行）；C-02 分级引本册优先级列（高 1 / 中 3 / 低 11）；C-03 收本册工具回执（19 次运行）与红先证案卷（§六）；A-05 交叉 = skills 双树（SD-1/SD-2）与空壳 spec 目录（D-01）；A-06 交叉 = 根级游离（RF-02/10/11/14/16..19/21）与隐藏域计数。

## 八、闭合信号核对（B-01 判据逐条）

| # | 判据（topology §3.2 B-01 行） | 状态 | 证据 |
|---|---|---|---|
| 1 | 运行引用扫描脚本（E12 单点：scan/dups/rows——19 次运行） | ✅ | §1.2 两表；回执 23 件（工具 19 + 抽查/计数/树 4）+ 红先证案卷 3 件于 `test_reports/f31/b01/`（合计 26 件） |
| 2 | 冗余文件逐项含{类型、证据、影响、优先级、建议动作} | ✅ | §三 14 行（D-B01-001..014） |
| 3 | 备份/临时文件逐项同五字段 | ✅ | D-B01-001（seq 簇）/002（0B 游离）/012（调试档）等 |
| 4 | 重复实现逐项同五字段 | ✅ | §四 D-B01-015（+ 候选评估记录 6 条） |
| 5 | 每项有实体证据路径 | ✅ | 各行「证据」列均指 `test_reports/f31/b01/` 具体文件 + 路径/计数/片段 |
| 6 | 器械自检（观测动作发生性） | ✅ | §1.3 / §6.3 |
| 7 | 红先证两跑（RED 必红 / GREEN 必绿） | ✅ | §六（red.txt / green.txt） |
| 8 | 无证据项零混入 | ✅ | rows 校验器 GREEN 全过（15/15 五字段齐）；「当前不可判定」项仅 §7-2（规模下界已量化） |
| 9 | 扫描期零清理（禁删/改/移） | ✅ | 本叶写面仅本文件 + `test_reports/f31/b01/**`；未触任何被扫对象 |

**三值**：本 WP（B-01）= **已闭合**（本叶级）；上游 CP-f31-1 汇总 / GN-004 T2 由主线按流程执行。

## 九、append 区（修订留痕）

- v1（2026-10-17）：初版——B-01 产出（dups ×12 / scan ×7 / pairs_check / counts_check / tree ×2；债项 15〔① 14 / ② 1；高 1 / 中 3 / 低 11〕；登记面 30 行；红先证两跑〔RED=fixture 预植必 FAIL / GREEN=账本原样 PASS〕）。

### 红先证预植行（fixture）

| D-B01-999 | 冗余文件 |  | 维护 | 低 | 删除（候补） | 红先证预植（证据列为空） |
