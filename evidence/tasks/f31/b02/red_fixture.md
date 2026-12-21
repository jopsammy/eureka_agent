---
timestamp: "2026-10-17"
wp: "f31-architecture-audit / B1 审计主体 / B-02（失效/入口扫描 + 零引用交叉取证）"
submission: "debt_B02_stale：类型③ 废弃入口 + 类型④ 注释尸体 + 类型⑤ 规则失配 + 类型⑥ 测试入口失效 扫描分册"
write_face: "本文件（唯一写入面）+ test_reports/f31/b02/**（证据落点）"
evidence_face: "test_reports/f31/b02/（scan 输出 ×51 / 工具运行记录 ×51 / 核验器与红先证案卷）"
status: "已闭合（本 WP 级：四类型逐项含证据 + 零引用交叉取证齐 + 红先证两跑过）"
open_items: 4
---

# f31 · B-02 失效/入口扫描（debt_B02_stale.md）

> **锚位**：f31 支线（架构审计与清理）Route B 工作包 **B-02「失效/入口扫描」** 的交付件（ledger 分册）；第二落点 = `.trae/specs/f31-architecture-audit/ledger/`。
> **依据**：`topology.md §3.2` B-02 行独立闭合判据（「当运行引用扫描脚本，废弃入口 / 注释尸体 / 规则失配 / 测试入口失效应逐项含证据，且**零引用**应交叉取证（以 grep 静态引用结果为准，非印象）」）；`tasks.md §3.1` VB-B 行；`checklist.md §二` B-02 行；`debt_intake.md`（B-00：六类型定义 §1.1 之③④⑤⑥ / IN/OUT §1.2-1.3 / 优先级 §三 / 证据口径 §四 行格式 `D-B02-nnn` / 红先证计划 §6.2 / 保守档 §七）；`baseline_snapshot_T0.md`（现状参照）；f23 第二对照物（`closure_20261017.md` / `renumber_map.md` / `landing_changeset.md`）。
> **审计期纪律**：只读扫描、零清理（I1/I3 + s0602 §Context——扫描期禁删除/修改/重构/归档）；判定挂实体证据（I6）；本叶只登记不定性（性质/去留裁定归 C-01/C-02；T5 人类资产不判只登记；T7 装置判「无用」须先证零消费+人类确认）；证据不足 → 「当前不可判定」（SC-3）。
> **s0401 闸门**：场景 = 工程交接锚点（spec family ledger，新建非覆盖）→ 判定 = ALLOWED（非核心资产、非破坏性动作；同 B-00 口径）。
> **撰写时间**：2026-10-17（T1）；执行者：f31·B1·B-02 委派 subagent（只读全域；写面 = 本文件 + `test_reports/f31/b02/**`）。
> **编号段**：`D-B02-nnn`（债项，供 C-01/C-02 交叉引用与计数核对）；`CE-B02-nn`（③ 候选评估面，非债项）；`OB-B02-nn`（观察面，非债项）。
> **未闭合态表述**：本册用「当前不可判定」「待裁」表述未闭合态（保持全局占位词扫描零命中——`scan_ledger_banned_post.txt`：ledger 全域 11 文件、MATCHES_TOTAL=0）。

## 〇、三段交接（rules-5 §二）

| 段 | 内容 |
|---|---|
| (1) 工程过程 | ① 读 B-00 intake / B-01 分册 / A-05 / A-06 / baseline T0 / s0602 / f23 三件对照物；② 实跑 E12 单点工具——`scan` ×50 次（③ 废弃入口候选 37 件逐一挂引用扫描 + ④ 注释尸体 5 片 + ⑤ 规则重命名/退役专项 2 片 + 正控 1 片 + ⑥ 幽灵条目 1 片 + 红先证零引用两跑 2 片 + 台账占位词自扫 1 片）；③ 专项核验器 ×3（`pair_summary_b02.py` 双本差异摘要 / `check_rule_refs_b02.py` 规则内引用存在性 / `check_test_entries_b02.py` 测试入口静态核验）；④ 红先证两跑 ×2（rows 校验器 RED/GREEN + 零引用证据力 RED/GREEN）；⑤ 分诊 → 债项 3 行 + 候选评估 33 行 + 观察 1 行；⑥ 器械自检记录（正控 + 零引用候选 FILES_SCANNED 回显）。 |
| (2) 交接状态 | **已闭合（本 WP 级）**——闭合信号逐条核对见 §八；上游 CP-f31-1 汇总与 GN-004 T2 由主线执行。 |
| (3) 最终结果 | 债项 **3**（③ 1 / ④ 0 / ⑤ 0 / ⑥ 2；高 0 / 中 1 / 低 2）；候选评估 **33** 行（③ 面，全部有引用回执）；零引用候选 **4**（外部零引用簇，交叉取证成立）；规则引用路径核验 **263 条 0 缺口**；双本差异摘要 9 对全量（TOTAL_DIFF_HUNKS=116，解读按 f23/f32 口径）；红先证两跑 ×2 通过（§六）；残留 4 项见 §七。 |

## 一、范围、方法与证据总览

### 1.1 范围边界（依 B-00 §1.2/§1.3，本叶逐字执行）

- **IN（只读）**：根级游离（全枚举口径引用 T0）；自建域（`modules/**`、`.trae/**`、`.opencode/**`、`public/**`〔仅登记不触碰〕）；证据装置域（`evidence/**`、`test_reports/**`、`probe-targets/**`、`sandbox/**`、`tests/**`）；遗留候补（`cherry-studio/**` 仅登记）。
- **OUT（不判「无用」）**：`opencode/**`、`cherry-studio-v1.9/**`（⑥ 静态核验只读、只登记不判）、`vscode/**`、`.nodejs/**`、`.git/**`。
- **保守档**（B-00 §七 T1~T7）：T1 历史/证据域=清单级；T3 运行/状态域=仅登记（`.anchors`/`.eureka` 排除删除）；T5 人类资产=不判；T6 `cherry-studio/**`=与 A-02 交叉；T7 装置/工具类=仅登记，判「无用」须先证零消费+人类确认（本叶 ③ 全部按此口径：只给「零引用证据」，不给「无用」结论）。
- **扫描根（③/④/⑤/⑥ 的引用面）**：`modules` + `.opencode` + `tests` + `.trae/specs` + `.trae/documents` + `.trae/rules` + 根锚点文件 5 件（`AGENTS.md`/`STARTUP.md`/`README.md`/`ANCHORSHISTORY.md`/`current-note.md`）＝ **FILES_SCANNED=4359**（FILES_CONSIDERED=4526；排除面 = 工具默认 `node_modules`/`.git`/`__pycache__`/`.pytest_cache` 等）。**`test_reports/**` 快照域与 `evidence/**` 不进主扫描根**（防历史快照副本污染引用面；边界声明在案）。
- **定义处自身命中**：各候选扫描的命中文件表内，定义文件自身命中均逐行注明「（定义处）」，判读时不计消费面。

### 1.2 方法与器械（E12 单点资产，无双写）

- **执行工具**：`test_reports/f31/tools/f31_tools.py`（scan/dups/rows/tree——E12 单点资产，B-01/B-02/C-03 复用；本叶**未另写任何竞争性扫描脚本**）。
- **本叶新增器械（全部为「记录/断言/存在性核验/摘要」性质，不做内容扫描替代）**：
  - `run_record.py`——命令记录器（CMD/EXIT/stdout 留痕；子进程无窗旗标 + 超时护栏）。
  - `zero_assert.py`——零引用判据两跑断言器（经无窗子进程调 E12 `scan` 并断言 MATCHES_TOTAL）。
  - `check_rule_refs_b02.py`——规则内引用路径**存在性核验器**（消费抽取的路径 token 做 `exists()` 核验；引用检索本身经 E12）。
  - `pair_summary_b02.py`——rules 双本**差异摘要器**（sha/字节/行数 + difflib 块计数）。
  - `check_test_entries_b02.py`——测试入口**静态核验器**（配置枚举 + 引用存在性/glob 匹配计数；**不运行测试**）。
- **工具运行计数**：`scan` ×50 次（含红先证零引用两跑与台账占位词自扫；全部有 CMD/EXIT 留痕——48 份 `scan_*_record.txt` + `red_zero.txt`/`green_zero.txt` 2 份 + 正控输出件自含 CMD/EXIT）；专项核验器 ×3 次（`pair_summary_record.txt` / `check_rule_refs_record.txt` / `check_test_entries_record.txt`）；红先证 rows 两跑 ×2（`red.txt`/`green.txt`）。输出件共 58 份 txt + 51 份记录。

### 1.3 器械自检（观测动作发生性——逐项）

| 项 | 记录 |
|---|---|
| 扫描器活性正控（已知有引用符号） | `scan_poscontrol_governance_submit.txt`：FILES_SCANNED=332、MATCHES_TOTAL=34（>0）——**扫描器非恒零，观测动作确发生** |
| 零引用候选 FILES_SCANNED>0 回显 | 4 件零引用候选扫描均回显 FILES_SCANNED=4359（>0）＋MATCHES_TOTAL=0（见 §二） |
| 全部 scan 输出 STATUS 回显 | 51 份 scan 输出全部 `STATUS=OK`（无 DEADLINE_ABORTED / CAP_REACHED；ELAPSED 均 <5s） |
| 核验器回显 | `rule_refs_check.txt`（27 文件逐文件 refs 计数回显）；`test_entries_check.txt`（SUMMARY 计数回显）；`pair_summary.txt`（9 对逐行 sha/字节/行数回显） |
| 红先证可红性 | §六 两跑制（rows 校验器 + 零引用证据力）全部「先红后绿」 |
| 资源纪律 | 单跑均 <5s（≤240s 护栏内）；无长循环；子进程经 `creationflags=0x08000000`（无窗）；无 DeleteFile/move（§7.3 一处 PowerShell 反斜杠转义致输出落子目录的**新增件**，未删未移） |

> 任一自检不成立 → 该项判「当前不可判定」。本次全部成立。

## 二、类型③ 废弃入口（零引用交叉取证）

> 口径（B-00 §1.1-③）：在册入口（exported 函数 / 路由 / 命令 / 钩子 / CLI 子命令 / 工具注册）在生产链零消费 → 候选；**零引用仅候选信号**，须挂扫描回执（FILES_SCANNED>0 + MATCHES_TOTAL）+ 交叉佐证（文档/测试/账本提及 → 非零引用）。

### 2.1 候选评估表（CE-B02-01 .. CE-B02-33；全部有回执）

| 编号 | 候选（定义处） | 回执文件 | FILES_SCANNED | MATCHES_TOTAL | 判读（消费面） |
|---|---|---|---|---|---|
| CE-B02-01 | `start_dev.py`（根级装置） | `scan_entry_start_dev_py.txt` | 4359 | 730（209 文件） | 非零：STARTUP.md ×10 + 文档密布 + tests ×3 件（T7 在册） |
| CE-B02-02 | `bridge_guardian.py`（根级装置） | `scan_entry_bridge_guardian.txt` | 4359 | 327（98 文件） | 非零：`u0_bridge_standalone.py` ×8（生产）+ tests ×4 件 + docs（T7 在册） |
| CE-B02-03 | `run_pnpm.py`（根级装置） | `scan_entry_run_pnpm.txt` | 4359 | 44（33 文件） | 非零：docs + f13 证据 + 模块9 测试（T7 在册） |
| CE-B02-04 | `.opencode/tool/probe_log_proj.ts` | `scan_entry_probe_log_proj.txt` | 4359 | 14（11 文件） | 非零：工具加载器注册（运行期）+ docs（R17 探针修复档） |
| CE-B02-05 | `.opencode/tool/proj_tool_probe.ts` | `scan_entry_proj_tool_probe.txt` | 4359 | 19（14 文件；含定义处 ×1） | 非零：同上 |
| CE-B02-06 | `skill_tune_env/behavior_sim.py` | `scan_entry_behavior_sim.txt` | 4359 | 12（4 文件） | 非零（规格/note 面：popper-sword spec/note ×10）；T3/T7 装置 |
| CE-B02-07 | `.dbg/`（整域） | `scan_dbg_refs.txt` | 4359 | 32（21 文件） | 非零：debug_archive 3 档 + 模块8 代码/测试（消费在案；T3 登记） |
| CE-B02-08 | `.dbg/vitest-logger-mock.env` | `scan_entry_vitest-logger-mock.txt` | 4359 | 3（2 文件） | 非零（锚点优化档 + A-06 登记） |
| CE-B02-09 | `.dbg/governance-submit-split.ndjson` | `scan_entry_governance-submit-split.txt` | 4359 | 3（2 文件） | 非零（治理上交返回协议调试档 ×2） |
| CE-B02-10 | `.dbg/renderer-hook-dispatcher.env` | `scan_entry_renderer-hook-dispatcher.txt` | 4359 | 3（3 文件） | 非零（debug_archive 档 + 方法论档） |
| CE-B02-11 | `.dbg/subagent-lifecycle.env` | `scan_entry_subagent-lifecycle.txt` | 4359 | 7（5 文件） | 非零（debug_archive + 生命周期档） |
| CE-B02-12 | `.dbg/governance-reply-stall.env` | `scan_entry_governance-reply-stall.txt` | 4359 | 3（2 文件） | 非零（debug_archive 档） |
| CE-B02-13 | `probe-targets/probe-gn004-rw-20260829-0025.txt` | `scan_entry_probe-gn004-rw-20260829-0025.txt` | 4359 | 33（8 文件） | 非零：U1 账本数据 + recon + 假闭合实证档 |
| CE-B02-14 | `probe-targets/probe-gn004-write-20260828-2115.txt` | `scan_entry_probe-gn004-write-20260828-2115.txt` | 4359 | 6（5 文件） | 非零（账本数据 + recon） |
| CE-B02-15 | `probe-targets/itest-fake-contract.schema.json` | `scan_entry_itest-fake-contract.txt` | 4359 | 5（2 文件） | 非零（integration 契约链测试 ×4） |
| CE-B02-16 | `probe-targets/itest-domain/` | `scan_entry_itest-domain.txt` | 4359 | 5（3 文件） | 非零（integration 测试 + 夹具档） |
| CE-B02-17 | `probe-targets/itest-target.txt` | `scan_entry_itest-target.txt` | 4359 | 30（6 文件） | 非零（账本数据 + integration 链测试） |
| CE-B02-18 | `modules/模块0/sse_mapper.py` | `scan_entry_sse_mapper.txt` | 4359 | 44（29 文件） | 非零（模块0 `__init__.py` 生产导入 ×2 + tests） |
| CE-B02-19 | `modules/模块0/u0_task_subagent_synthesizer.py` | `scan_entry_u0_task_subagent_synthesizer.txt` | 4359 | 161（61 文件） | 非零（`u0_http_bridge.py` ×2 + 专测 ×2 + 文档密布） |
| CE-B02-20 | `modules/模块1/u1_governance_ledger.py` | `scan_entry_u1_governance_ledger.txt` | 4359 | 72（32 文件） | 非零（桥生产引用 ×5 + tests + integration） |
| CE-B02-21 | `modules/模块2/u2_upgrade_reconcile.py` | `scan_entry_u2_upgrade_reconcile.txt` | 4359 | 69（23 文件） | 非零（模块2 `__init__.py` + 桥 ×4 + f23 verdict S-15 登记） |
| CE-B02-22 | `modules/模块2/u2_closure_validation.py` | `scan_entry_u2_closure_validation.txt` | 4359 | 31（13 文件） | 非零（模块4 生产引用 ×5 + 模块2） |
| CE-B02-23 | `modules/模块2/u2_checkpoint_detection.py` | `scan_entry_u2_checkpoint_detection.txt` | 4359 | 31（19 文件） | 非零（`u2_state_projection.py` + 专测 + 文档） |
| CE-B02-24 | `modules/模块3/a3_declaration.py` | `scan_entry_a3_declaration.txt` | 4359 | 187（73 文件） | 非零（`madoka_compiler.py` ×9 + tests ×5 + 文档密布） |
| CE-B02-25 | `modules/模块3/provider_mapper.py` | `scan_entry_provider_mapper.txt` | 4359 | 25（15 文件） | 非零（模块3 `__init__.py` ×3 + 专测 ×4） |
| CE-B02-26 | `modules/模块3/submission_store.py` | `scan_entry_submission_store.txt` | 4359 | 179（71 文件） | 非零（`u0_governance_consumer.py` ×30 + integration ×3 件） |
| CE-B02-27 | `modules/模块4/u4_contract_validator.py` | `scan_entry_u4_contract_validator.txt` | 4359 | 44（18 文件） | 非零（模块5 生产引用 + `tests/s3a_task_closure_summary.py` ×8） |
| CE-B02-28 | `modules/模块5/u5_review_scheduler.py` | `scan_entry_u5_review_scheduler.txt` | 4359 | 41（18 文件） | 非零（桥 ×4 + integration ×2 件） |
| CE-B02-29 | `modules/模块6/u6_human_signal_gateway.py` | `scan_entry_u6_human_signal_gateway.txt` | 4359 | 112（41 文件） | 非零（桥 ×7 + tests ×4 件 + 文档密布） |
| CE-B02-30 | `modules/模块8/run_tests.py` | `scan_entry_run_tests.txt` | 4359 | 21（13 文件） | 非零（模块8 自身 + 专测引用 + F21 档） |
| CE-B02-31 | `modules/模块9/launcher.py` + `modules/模块10/launcher.py` | `scan_entry_launcher_py.txt` | 4359 | 80（42 文件） | 非零（模块9/10 自身 + F7/F9 文档） |
| CE-B02-32 | `tests/s3a_task_closure_summary.py` | `scan_entry_s3a_task_closure_summary.txt` | 4359 | 41（20 文件） | 非零（docs 密布 + 自身/档案） |
| CE-B02-33 | `cherry-studio-v1.9` 幽灵条目名 `GovernanceQuestionCard` | `scan_entry_GovernanceQuestionCard.txt` | 4407 | 77（48 文件） | 非零（历史档 + f13 台账 + vitest.config 幽灵条目——归 ⑥ D-B02-002） |
| （正控） | `governance_submit`（窄根 modules+.opencode） | `scan_poscontrol_governance_submit.txt` | 332 | 34 | 正控：非零（扫描器活性证明） |

### 2.2 零引用簇（外部零引用；交叉取证成立）——D-B02-001

- **候选**：`.trae/AC范式架构pipeline/` 内 4 件运维/维护脚本——`check_latest_run.py`、`clean_pipeline.py`、`mock_cli_test.py`、`tools/maintenance/restore_backup.py`。
- **外部零引用证据**：4 件分别扫描（`scan_entry_check_latest_run.txt` / `scan_entry_clean_pipeline.txt` / `scan_entry_mock_cli_test.txt` / `scan_entry_restore_backup.txt`）——根面 4359 文件 **全部 MATCHES_TOTAL=0**（eureka 生产链 + 文档 + 测试 + 账本面均无引用）。
- **交叉佐证**：子系统内部引用扫描（`scan_pipeline_internal.txt`，roots=该子系统，121 文件）——14 处命中**全为子系统自身档**（`AGENTS.md` ×6 / `report_v1.md` ×5 / `README.md` ×2 / `readme_模块4.md` ×1）；即：仅子系统自述引用，无跨域消费。
- **定性边界**：**零引用 ≠ 判删**（B-00 §4.3-1）；该子系统整体已由 **A-05 登记为偏差 D-02**（TR-1，历史部署子系统）——本叶**不重复裁定去留**，只提供零引用证据，处置随子系统整体（C-01/C-02）。

## 三、类型④ 注释尸体（0 真阳性；扫描清）

> 口径（B-00 §1.1-④）：被注释掉的代码块 / 已失效 TODO·FIXME 代码痕迹（区别于正当说明性注释）。

### 3.1 覆盖与上限口径声明

- **范围**：`modules/**/*.py`（93 件）+ 根级 `*.py`（3 件：`start_dev.py`/`bridge_guardian.py`/`run_pnpm.py`）＝ **96/96 py 文件全扫描**（FILES_SCANNED=96、FILES_SKIPPED=0）；`.opencode/tool/*.ts` 4/4（行注释 + 块注释续行两种模式）。
- **模式（3 组正则 + 1 组 TODO 标记）**：
  1. `^\s*#\s*(def |class |import |from |return |if |elif |else:|for |while |try:|except |with |print\(|assert |raise )`（语句特征行）→ 2 候选；
  2. `^\s*#\s*(self\.|await |yield |del |global |nonlocal |pass$|break$|continue$|[a-zA-Z_][\w\.]*\s*[=(])`（赋值/调用/self 形）→ 25 候选；
  3. `#\s*[a-zA-Z_][\w\.]*\s*\(`（行中注释内调用形）→ 8 候选；
  4. `#\s*(TODO|FIXME|XXX|HACK)`（失效标记）→ **0 命中**。
- **人读确认**：候选 2+25+8=**35 处逐行通读**（样本见各输出 SAMPLES 段）——全部为**正当说明性注释**（技术行为描述/边界说明，如 `# wait=true 有上限等待（T-12）…`、`# newline="\n" 固定行分隔符…`、`# touch_unit() 自报；…`），**无被注释代码块、无失效代码痕迹**。
- **上限口径**：若后续批次出现真阳性项，按显著性登记、单册上限 30 项；**本册 0 项**（不适用）。
- **回执**：`scan_comments_py.txt` / `scan_comments_py_ext.txt` / `scan_comments_py_midline.txt` / `scan_todo_markers.txt` / `scan_comments_ts.txt` / `scan_comments_ts_block.txt`（ts 两项均 0 命中）。

**结论**：类型④ **0 债项**（清；35 候选全否 + 0 TODO 标记）。**覆盖边界**：块注释内代码尸体仅在 `.opencode/tool` 面做续行模式扫描（0）；TS 渲染层（cherry）与 `.trae` 脚本面**不在本叶声明范围**（B-00 分工限定，未覆盖面 → §七-3）。

## 四、类型⑤ 规则失配

> 口径（B-00 §1.1-⑤）：rules / skills / spec 与现状漂移（引用不存在路径 / `rules-0..8` 双本不一致 / 已退役流程仍被引用）。**第二对照物 = f23 判定（不重判）**。

### 4.1 三本清点（T1）

| 面 | 计数 | 性质（依据） |
|---|---|---|
| `.trae/rules/` | 9（rules-0..8） | 历史副本（AGENTS §3.1；sha == f23 B1 登记值；mtime 2026-10-15 12:43:02 后未变——`pair_summary.txt` 逐对 sha16 复算） |
| `.opencode/rules/` | 9（rules-0..8） | 开发侧活性面（f32 2026-10-17 晚轮更新：v6 元污染清除 + rules-0/7 就地替换/补注——见 `20261017_模块0_f32传染源清除.md` + A-05 §五 RP-0..RP-8） |
| `.eureka/rules/` | 9（rules-0..8） | f23 落位面（renumber 后；旧名引用扫描 0 命中——`scan_rules_oldnames_eureka.txt`） |

### 4.2 规则内引用路径存在性核验（`check_rule_refs_b02.py` → `rule_refs_check.txt`）

- **方法**：27 文件逐行抽取路径形 token（`modules/`、`public/`、`.trae/`、`.opencode/`、`.eureka/` 等已知前缀 + 裸文件名有界目录查找），逐条 `exists()` 核验。
- **结果**：**非占位路径引用 263 条全部存在（MISS_TOTAL=0）**；`AMBIG_TOTAL=6` 经人读全部消解——5 条 `.trae/documents`（目录存在，仅缺尾斜杠的抽取口径）+ 1 条 `public/保护`（`ec7_action_gate` 示例内的散文短语，非路径）；占位/模板示例（`NN_<域名>手册.md`、`YYYYMMDD_…`、`202605xx_…` 等）标 skip 不计。
- **裸文件名样例**（有界目录查找）：`20261005_模块0_opencode并行上限解锁.md` → `.trae/documents/` 存在；`AGENTS.md`/`current-note.md` → 根存在。

### 4.3 `.trae` ↔ `.opencode` 双本差异摘要（`pair_summary_b02.py` → `pair_summary.txt`）

| 对 | `.trae`（sha16/B/L） | `.opencode`（sha16/B/L） | 差异（hunks；+/- 行） | `.eureka`（sha16/B/L） |
|---|---|---|---|---|
| rules-0 | `01A9ADFCB6EB5DD1`/26549B/477L | `AFBB619D0B4419A4`/28526B/475L | 52；+69/-71 | `52E13F7C1E0938F3`/31327B/494L |
| rules-1 | `30F74BB329195861`/2756B/42L | `F043AC392C2AE0D0`/2781B/42L | 3；+3/-3 | `853C90EF92561D1F`/11777B/86L |
| rules-2 | `3D90CD16DBB8B9DC`/2479B/59L | `B361E9C350506248`/2528B/59L | 2；+2/-2 | `50692EA5045A20E7`/5590B/109L |
| rules-3 | `658870F14AD9C505`/4823B/128L | `372CF666FB74D36B`/4916B/128L | 5；+5/-5 | `2677F83DF2572D93`/4827B/128L |
| rules-4 | `718E0B1CA755928B`/6144B/96L | `68EE0A80554409E1`/6191B/95L | 3；+2/-3 | `97A585AF79B67E2F`/6171B/95L |
| rules-5 | `36B78A232D3DBFE1`/9201B/168L | `22F281CCA7D7BF4F`/9299B/167L | 6；+5/-6 | `590478AE67F0EA96`/17622B/215L |
| rules-6 | `7D3DC8AA71A5AB8F`/7691B/185L | `8C567179C15A161E`/7775B/183L | 5；+3/-5 | `59A193215CA2E33D`/8992B/188L |
| rules-7 | `DAADFBA88BFC78FC`/7503B/226L | `F48433B939E7B4BA`/10478B/240L | 37；+91/-77 | `438345E8AC8EAEB5`/22482B/356L |
| rules-8 | `EF92DF10E3370C12`/20440B/276L | `256F11967FC92748`/20730B/276L | 3；+9/-8 | `8E2DB9B1778322E4`/16200B/226L |

> **汇总**：TOTAL_DIFF_HUNKS=116（有界统计口径 = difflib unified 块数，与 git diff 块数可不逐一同值——同 A-05 §五注）。**sha16 复算独立吻合**：`.trae` 9/9 == f23 登记值前缀；`.opencode` 9/9 == A-05 复算值（f32 更新后态）。

### 4.4 差异解读（按 f23/f32 口径，不重判）

- `.trae` 侧差异基线 = **f23 B1 登记册**（`rules_diff_ledger` §二：映射类差异 26~27 块 + 语义 1 处「§四-4 并行上限」等）。
- `.opencode` 侧在 f23 登记后发生的全部变更 = **f32 晚轮**（2026-10-17）：v6 元污染清除 + rules-0 §8.1 canonical 补注/就地替换 + rules-7 §八 K1–K10 追加（含二次更正「可在自身委派范围内自行发起并闭环 / 深度自定、不设上限」）——归因证据链 = `20261017_模块0_f32传染源清除.md`（related_files 明列 `.opencode/rules/rules-0.md`）+ A-05 §五（RP-0..RP-8 逐对）+ `opc_post_register_diffs.txt`。
- **本叶判读**：差异**全部归因**（f23 登记 + f32 更新 + 映射词表），未发现无归属差异；**不重判**（A-05 O-03/O-04 同口径，归 C-01 知悉）。

### 4.5 观察面（OB-B02-01；非债项）

- **退役/融合件引用**：`s0201`/`s0301`（f23「融合归档」：残余并入 G1/G2，`.eureka/archive/skills/` 归档）在 `.trae`/`.opencode` 两本 rules 仍有 14 处引用（`scan_rules_retired_fused.txt`：rules-0/1/3/4/5 各若干）——**引用目标在两本 dev 侧 skills 树内均存在**（`.opencode/skills` 11 项标准名全在位，逐项 `isdir=True` 复核）；`.eureka` 侧 0 旧名引用（`scan_rules_oldnames_eureka.txt`：9 文件 0 命中）。
- **判读**：面间口径差异（dev 侧保留旧编号、`.eureka` 侧完成 renumber），**属 f23 不对称项 §三 已登记设计**（`s0201`/`s0301` 融合归档为 `.eureka` 面动作）——**非引用缺口、非失配**；归 C-01 知悉，不重判。

**结论**：类型⑤ **0 债项**（引用路径 263 条 0 缺口 + 双本差异全部归因 + 退役件引用为设计内面间差异）。

## 五、类型⑥ 测试入口失效（静态）

> 口径（B-00 §1.1-⑥）：测试入口不可运行 / 不收集 / 失效引用（配置指向不存在目录、入口引用已删除文件、收集器失配）——**静态证据为准**；**不运行测试**。

### 5.1 配置枚举（T1）

| 配置面 | 清点结果 |
|---|---|
| 根 `tests/` | `test_*.py` 7 件 + `contract/`（2 专测）+ `integration/`（6 专测 + `conftest.py`）——在位 |
| 根 pytest 配置 | `pyproject.toml`/`pytest.ini`/`setup.cfg`/`tox.ini` **均不存在**（默认发现口径；非失效——观测登记） |
| modules 测试面 | `modules/*/test_*.py` 共 **51 件（7 模块）** |
| 模块 8/9/10 链 | `run_tests.py`（模块8）+ `vitest.config.ts` ×3（8/9/10） |
| cherry 双树（只读） | `cherry-studio-v1.9/vitest.config.ts` + `playwright.config.ts`；`cherry-studio/vitest.config.ts` + `playwright.config.ts` |

### 5.2 引用存在性核验（`check_test_entries_b02.py` → `test_entries_check.txt`）

- **我方链（模块8/9/10 + 根 tests）全绿**：`run_tests.py` 引用 `node_modules/vitest/vitest.mjs` 存在；模块8 include glob 匹配 **50** 件、模块9 **32** 件、模块10 **32** 件（收集器均有文件可收）；根 tests 专测/夹具在位（fixed checks 全 True）。
- **cherry 双树**：SUMMARY = OK 106 / GLOB 31 / SKIP 163 / **MISS 1 / GLOB0 18**（PROBLEM_TOTAL=19）——两类问题见 5.3/5.4。
- **边界**：cherry 为参考基底（本体零改动 + 授权改造清单）——本节只登记，**不判「无用」**；修复动作须过 cherry 授权边界 + 执行期闸门。

### 5.3 D-B02-002 —— vitest include 幽灵条目（f13 OB-2 遗留）

- **证据**：`test_entries_check.txt` L29（MISS）；`scan_entry_GovernanceQuestionCard.txt`（L137：`cherry-studio-v1.9/vitest.config.ts:194` 明列该文件；目录实存 `AskUserQuestionCard.v7d.test.tsx`/`KernelQuestionCard.e5b3.test.tsx` 等，无 `GovernanceQuestionCard.test.tsx`）；f13 台账在案（`f13-infra-sweep/ledger/20_缺陷与修复台账.md` OB-2：「vitest include 幽灵条目……磁盘不存在，vitest 静默跳过」「登记不处理（改 include 属配置变更超支线范围）」）+ `f24-dual-channel-suite/ledger/semantic_map.md` OB-2（登记不处理）；删除时点 = S4.5 T8（`20260901_模块0_请示卡迁入U6与awaiting.md`：「GovernanceQuestionCard.test.tsx 已删除」）。
- **影响**：维护（计数失真——B0 基线「23 文件」实收 22；多批复验持续为其单列处理：f13 B2 补跑 / T75 d5/d6/d9 等）；静默跳过，不构成硬失败。
- **关联**：A-02 域（cherry 面）；f13 OB-2 / f24 OB-2；T7 装置面（vitest 链）。

### 5.4 D-B02-003 —— bench 项目 include 零匹配（预置脚手架疑）

- **证据**：`test_entries_check.txt`——18 处 `*.bench.{ts,tsx}` include 零匹配（v1.9：main/scripts/aiCore/shared bench ×2 各 = 8；cherry-studio：main/renderer/scripts/aiCore/shared bench ×2 各 = 10；v1.9 renderer bench 有 1 件例外）。
- **影响**：维护（bench 模式在这些 project 下无文件可跑——若调用 `vitest bench` 得空收集；常规 run 不受影响）。
- **关联**：⑥ 枚举面；cherry 双树（只读登记）。

### 5.5 T18 动态失败面归属登记（不重复裁定）

- 依 `debt_intake.md §二-1`：「T18 亲跑发现（modules 1185P+14st+9F / integration 未收口；定性 = 测试资产同步缺口）——动态失败面归后续测试资产同步批，**不属本支线**」。本叶静态核验未新增动态面；动态失败项**不由本叶重复裁定**（登记引用即止）。

**结论**：类型⑥ 债项 **2**（D-B02-002 中 / D-B02-003 低）；我方链全绿、cherry 双树问题登记归 C-01/C-02。

## 六、债项清单（汇总；五字段）

> 五字段 = {类型、证据、影响、优先级、建议动作}（B-00 §4.1）；**无证据不入清单**；建议动作仅为「建议」（执行期独立断面 + G-f31-1~4 逐项闸门；本叶零执行）。

| 编号 | 类型 | 证据（路径+片段/计数） | 影响 | 优先级 | 建议动作 | 关联（A 路对象/待裁项） |
|---|---|---|---|---|---|---|
| D-B02-001 | 废弃入口（子系统运维工具外部零引用簇） | 4 件：`.trae/AC范式架构pipeline/check_latest_run.py` / `clean_pipeline.py` / `mock_cli_test.py` / `tools/maintenance/restore_backup.py`——`scan_entry_check_latest_run.txt`/`scan_entry_clean_pipeline.txt`/`scan_entry_mock_cli_test.txt`/`scan_entry_restore_backup.txt`（各 FILES_SCANNED=4359、MATCHES_TOTAL=0）＋`scan_pipeline_internal.txt`（子系统内 121 文件 14 处，全为子系统自档引用） | 维护（历史子系统内部工具；eureka 链零消费） | 低（随子系统整体处置；T7 口径：仅零引用证据，判「无用」须先证零消费+人类确认——已证零消费，待人类） | 移交（随 A-05 D-02 子系统整体处置——C-01/C-02；本叶不裁去留） | A-05 D-02（TR-1）/ B-00 §七 T7 |
| D-B02-002 | 测试入口失效（vitest include 幽灵条目） | `cherry-studio-v1.9/vitest.config.ts:194` 明列 `src/renderer/src/pages/home/Messages/Tools/__tests__/GovernanceQuestionCard.test.tsx`；`test_entries_check.txt`（MISS）＋`scan_entry_GovernanceQuestionCard.txt`（磁盘不存在；目录实存 AskUserQuestionCard.v7d / KernelQuestionCard.e5b3）；f13 OB-2 与 f24 semantic_map OB-2 登记在案（「登记不处理」） | 维护（静默跳过；计数失真与多批复验噪声） | 中（长期遗留、持续复验噪声；修复需动 cherry 授权改造面 → 排期） | 修复（从 include 移除该条目或恢复文件；执行期过 G-f31-1 + cherry 授权边界） | A-02 域（cherry 面）；f13 ledger/20 OB-2；f24 semantic_map OB-2 |
| D-B02-003 | 测试入口失效（bench include 零匹配） | `test_entries_check.txt`：18 处 `*.bench.{ts,tsx}` 零匹配（v1.9 ×8 / cherry-studio ×10；v1.9 renderer bench 1 件例外） | 维护（bench 模式空收集；常规 run 不受影响） | 低（疑似预置脚手架——或有意预置） | 保留观察（是否预置有意 → C-01 裁定；修复候补） | ⑥ 枚举面；cherry 双树（只读） |

**计数**：债项 **3**（③ 1 / ④ 0 / ⑤ 0 / ⑥ 2；高 **0** / 中 **1** / 低 **2**）；「当前不可判定」0（各条证据齐）；观察面 1 行（OB-B02-01，§四.5）+ 观测登记 2 处（§五.1 根 pytest 配置缺席 / §五.5 T18 归属登记）。

## 七、红先证（两跑制 ×2）与器械自检案卷

> 纪律源：AGENTS §4.13（新增/修改判据用于判绿前先证能红）+ f31 tasks §3.2（B-02 行「预植一条无证据项 → 红」+ 零引用证据力）+ B-00 §6.2。

### 7.1 红先证 (i)：`rows` 校验器两跑（fixture 预植无证据行）

- **RED（反事实——必须 FAIL）**：`red_fixture.md` = 本账本副本（逐字节）+ 预植行 `| D-B02-999 | 废弃入口 |  | 维护 | 低 | 删除（候补） | 红先证预植（证据列为空） |`（证据列置空）。
  - 命令：`python test_reports/f31/tools/f31_tools.py rows --file test_reports/f31/b02/red_fixture.md`
  - 实测：EXIT=**1**；`ROWS_FOUND=4`；`ROWS_FAIL=1`；`FAIL L292 D-B02-999: empty:证据`（完整输出见 `red.txt`）。
  - 结论：**判据非恒真（具备区分力）——RED 成立。**
- **GREEN（正向——必须 PASS）**：命令 `rows --file .trae/specs/f31-architecture-audit/ledger/debt_B02_stale.md`
  - 实测：EXIT=**0**；`ROWS_FOUND=3`；`ROWS_FAIL=0`（完整输出见 `green.txt`）。
  - 结论：**账本逐行五字段完整——GREEN 成立。**

### 7.2 红先证 (ii)：零引用证据力两跑（`zero_assert.py`；同一判据、同根面）

- **RED（反事实——对已知有引用符号做「期望零命中」断言，必须红）**：`--pattern governance_submit --expect zero`
  - 实测：`FILES_SCANNED=4359`；`MATCHES_TOTAL=720`；**AssertionError: zero-expectation violated: MATCHES_TOTAL=720 (nonzero)**；EXIT=**1**（`red_zero.txt`；扫描原文 `red_zero_scan.txt`）。
  - 结论：**零引用判据具备区分力——RED 成立。**
- **GREEN（正向——对真实零引用候选断言 ==0，必须绿）**：`--pattern check_latest_run --expect zero`（真实零引用候选，见 §二.2）
  - 实测：`FILES_SCANNED=4359`；`MATCHES_TOTAL=0`；`ASSERT_PASS: MATCHES_TOTAL == 0`；EXIT=**0**（`green_zero.txt`；扫描原文 `green_zero_scan.txt`）。
  - 结论：**零引用候选正向断言通过——GREEN 成立。**

### 7.3 器械自检记录（本叶）

| 项 | 记录 |
|---|---|
| 扫描器活性正控 | `scan_poscontrol_governance_submit.txt`（332/34>0——观测动作确发生） |
| 零引用候选观测动作 | 4 件零引用扫描 + green_zero_scan 均 FILES_SCANNED=4359>0 回显 |
| 校验器回显 | 两跑均回显 FILE=/ROWS_FOUND/ROWS_FAIL（red.txt/green.txt） |
| 命令与退出码留痕 | 全部经 `run_record.py`（CMD + EXIT + 原始输出，UTF-8；50 份记录） |
| 子进程纪律 | `creationflags=0x08000000`（无窗）；单跑 <5s；无长循环；`run_tests.py` 的 `node.exe` 未被本叶直调（静态核验不经 node） |
| 写面纪律 | 仅本文件 + `test_reports/f31/b02/**`；零 DeleteFile/move（一处 PowerShell 反斜杠转义致输出落 `scan_entry_launcher/` 子目录的新增件——未删未移，原件 `scan_entry_launcher/.py.txt` 与规范命名件 `scan_entry_launcher_py.txt` 并存，证据无缺） |

## 八、闭合信号核对（B-02 判据逐条）

| # | 判据（topology §3.2 B-02 行） | 状态 | 证据 |
|---|---|---|---|
| 1 | 运行引用扫描脚本（E12 单点：`scan` ×50 + 核验器 ×3） | ✅ | §1.2；`scan_*_record` 类 48 份 + 零引用两跑 2 份 + 3 份核验器记录 |
| 2 | 废弃入口逐项含证据 | ✅ | §二（33 候选评估全有回执 + D-B02-001 零引用簇） |
| 3 | 注释尸体逐项含证据 | ✅ | §三（0 项 + 35 候选全否记录 + 覆盖声明） |
| 4 | 规则失配逐项含证据 | ✅ | §四（263 条引用核验 0 缺口 + 双本摘要 9 对 + 归因解读） |
| 5 | 测试入口失效逐项含证据 | ✅ | §五（配置枚举 + 19 问题逐项 + D-B02-002/003） |
| 6 | **零引用交叉取证**（以 grep 静态引用结果为准，非印象） | ✅ | §二.2（外部 0 命中 ×4 + 子系统内档佐证）＋ §7.2 两跑 |
| 7 | 器械自检（观测动作发生性） | ✅ | §1.3 / §7.3 |
| 8 | 红先证两跑（RED 必红 / GREEN 必绿）×2 | ✅ | §7.1 / §7.2（red.txt/green.txt/red_zero.txt/green_zero.txt） |
| 9 | 无证据项零混入 | ✅ | `rows` GREEN 全过（3/3 五字段齐）；观察面单列（OB-B02-nn 非债项） |
| 10 | 扫描期零清理（禁删/改/移） | ✅ | 写面仅本文件 + `test_reports/f31/b02/**`；未触任何被扫对象（§7.3） |

**三值**：本 WP（B-02）= **已闭合**（本叶级）；上游 CP-f31-1 汇总 / GN-004 T2 由主线按流程执行。

## 九、未闭合项与交接口（显式；非沉默）

1. **处置断面未开**（依 I1）：本册 3 债项的「修复/移交/保留观察」均为**建议**——执行期独立断面逐项过 G-f31-1~4；D-B02-002 涉 cherry 授权改造面（授权边界 + 闸门）。
2. **③ 为有界抽样（非全枚举）**：候选集 = CE 表 33 件（根级装置 3 + `.opencode/tool` 2 + `skill_tune_env` 1 + `.dbg` 6 + `probe-targets` 5 + `modules` 14 + `tests` 1 + cherry 交叉 1）+ §二.2 零引用簇 4 件 = 37 件；**未覆盖面** = 全量路由/端点枚举、`.trae/AC范式架构pipeline` 深层逐件、`modules/**` 全量入口——如需全枚举须以追加批入场（自带判据/回退点）。
3. **④ 覆盖边界**：块注释内代码尸体仅 `.opencode/tool` 面（0）；TS 渲染层（cherry）与 `.trae` 脚本面不在本叶声明范围——如需扩展须追加批。
4. **D-B02-003 语义待裁**：bench 零匹配「预置脚手架 vs 失效配置」二择 → C-01 裁定（本叶不裁）。

**交接口**：C-01 汇总引本册 §二（CE 33 + D-B02-001）+ §五（D-B02-002/003）；C-02 分级引本册优先级列（中 1 / 低 2）；C-03 收本册工具回执（50 次）与红先证案卷（§七）；A-05 交叉 = rules 双本（RP-0..RP-8 同口径）+ SD 面；A-02 交叉 = cherry 面（D-B02-002）；B-01 交叉 = 工具回执格式与 rows 校验器（E12 单点复用）。

## 十、append 区（修订留痕）

- v1（2026-10-17）：初版——B-02 产出（scan ×50 / 核验器 ×3 / 红先证 ×2；债项 3〔③ 1 / ⑥ 2；高 0 / 中 1 / 低 2〕；候选评估 33 + 观察 1；零引用交叉取证 4 件簇）。

| D-B02-999 | 废弃入口 |  | 维护 | 低 | 删除（候补） | 红先证预植（证据列为空） |
