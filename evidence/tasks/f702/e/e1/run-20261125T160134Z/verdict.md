# F702-E1 · ①契约支线（E1 模块侧同步）· verdict

- run: `run-20261125T160134Z`（UTC 2026-11-25T16:01:34Z）
- 角色：叶（E1-sync，`T-contract-event` 模块内契约部分唯一写者）
- 范围：S1 / S2 / S3 / S10 / S14 / S15（仅此 6 项）
- **E1 整体不得宣称闭合**：E1 闭合需 E2 的 S4–S9 与 live 契约测试（属他人）。

## 一、逐项三值

| 项 | 三值 | 证据摘要 |
|---|---|---|
| S1 event_types_final | **已闭合** | `durable_min_set` 含 started/delta/ended；`forbidden_in_ledger` 删除 delta 排除条；`ordering_invariant` 显式双形。red_first.json GREEN 5/5 断言通过。 |
| S2 model_execution_plane 字面 | **已闭合** | `:76` provider 支持 stream（默认开启）；`:91/:92` 文本双形 + delta 窗口合并落账；无「非流式/不逐 token churn」残留（drift grep NO-MATCH）。 |
| S3 R-A1 / out_of_scope | **已闭合** | R-A1（`:160`）与 out_of_scope 原条目（`:172-176`）历史事实保留不改；新增 `R-A1_note`（`:161`）与 out_of_scope 注记（`:177`）。 |
| S10 truth_hot 0.3.0 + changelog | **已闭合（契约面）** | `version`→0.3.0（`:5`），changelog 首条 0.3.0（`:9-14`）四要素齐（change/reason/impact+date/type）；结构约束未改。**关联消费者测试 test_r15 版本硬钉过期 → 见 §五-①，非本叶可修**。 |
| S14 compat 提案标记取代 | **已闭合** | `event_envelope.schema.json` 增 `x-superseded`（`:6`）+ description 前缀；`proposed CHANGELOG.md:4` 取代横幅；**文件保留未删**。 |
| S15 s0601 G-1 回填 | **已闭合** | `compat/s0601_materials.md:158` G-1 回填「已落盘 create→1.1.0（2026-11-25 F702-E1）」。 |

无任一 S 项为 `当前不可判定`。

## 二、变更文件（绝对路径 + 行号）

1. `D:\eureka_agent\modules\模块i_EurekaProkaryon\contracts\architecture_contract@1.json`
   - `:5` version `1.0.0`→`1.1.0`；`:11` change_scope 追加 1.1.0 说明；`:12-21` 新增 `changelog`（1.1.0 MINOR 四要素）
   - S1：`:54-65` durable_min_set 增 started/delta/ended；`:66-68` 删除 delta 排除条（仅留状态帧条）；`:69` ordering_invariant 双形
   - S2：`:76` protocol（stream 默认开启）；`:91` turn_flow 调用 provider；`:92` turn_flow 文本双形 + 窗口合并
   - S3：`:160` R-A1 原值保留；`:161` 新增 R-A1_note；`:177` out_of_scope 注记（原 `:172-176` 不动）
2. `D:\eureka_agent\modules\模块i_EurekaProkaryon\contracts\architecture_contract@1.md`（S1–S3 叙事镜像，见 §五-②）
   - `:37-41` part.text 双形 + started/delta/ended 行；`:45` 禁止入账段（delta 旧口径废止）；`:50` 顺序双形；`:54` seq 口径；`:59` 协议 stream；`:71/:72` 单轮流程双形；`:135` R-A1 注记；`:141` out_of_scope 注记
3. `D:\eureka_agent\modules\模块i_EurekaProkaryon\contracts\truth_hot_contract@0.json`
   - `:5` version→`0.3.0`；`:9-14` changelog 新增 0.3.0（事件类型集扩展（生命周期））；结构/DDL/append 未改
4. `D:\eureka_agent\modules\模块i_EurekaProkaryon\compat\proposed_schemas\prokaryon\event_envelope.schema.json`
   - `:5` description 前缀「已被取代」；`:6-13` 新增 `x-superseded`（文件保留）
5. `D:\eureka_agent\modules\模块i_EurekaProkaryon\compat\proposed_schemas\prokaryon\CHANGELOG.md`
   - `:4` 新增「已取代（2026-11-25，F702-E1）1.1.0」横幅
6. `D:\eureka_agent\modules\模块i_EurekaProkaryon\compat\s0601_materials.md`
   - `:158` G-1 行回填实际落盘事实

**未触碰**（正控）：`public/**` 零写入；`session/execution.py`、`session/model_runner.py`、`session/test_a1_model.py`、`readmodel/projector.py`、`session/event_port.py`、`u0_http_bridge.py`、cherry 全部未改。`session/test_r15_run_contract.py` 未改（sha256 `7B3F1D28…E3CF8`）。

## 三、红先证（RED / GREEN 两跑）

见 `red_first.json`（完整）+ `verify.txt §3`。关键：
- **RED**（before 契约）：`accepts_new=false`；`missing_in_durable_min_set=[started,delta,ended]`；`exclusion_entries=[…仅保留给 runner=None…不属生产事件集]`；断言按预期 `AssertionError`（改前拒绝新能力）。
- **GREEN**（after 契约）：started/delta/ended 均在 `durable_min_set`；`forbidden_in_ledger` 无 delta 排除；`ordering_invariant` 双形；5/5 断言通过。
- verdict：**RED-first VALID**。

## 四、证据目录

`D:\eureka_agent\test_reports\f702\e\e1\run-20261125T160134Z\`
- `before/`（6 文件改前快照）、`after/`（6 文件改后副本 + SHA256 见 verify.txt §5）
- `red_first.json`、`drift_check.txt`、`consumer_test_raw.txt`、`verify.txt`、`verdict.md`

## 五、冲突 / 风险

1. **【主冲突】`session/test_r15_run_contract.py` 版本硬钉过期**：该测试 `:129` 断言 `truth["version"]=="0.2.0"`、`:131/:132` 断言 changelog[0]=("0.2.0","2026-11-18")。S10 按任务要求升 0.3.0 后，`python -m pytest` 结果 `1 failed, 4 passed`（仅 `test_truth_hot_contract_is_run_level` 失败，其余 4 绿）。本叶**禁改**该测试，故如实登记为**下游测试漂移**，owner = R15/E2 测试维护方（将版本断言改为「≥0.3.0」或按最新 changelog 首条断言）。**在任何双通道绿之前必须先由 owner 修此断言**；S10 契约面本身已按 S10 要求完成。
2. **`architecture_contract@1.md` 同步（超出 .json 字面列举）**：E1-sync 组级写面（face-topology §9.3）只列 `architecture_contract@1.json`；但 (a) 验收 #2 要求「全仓 `contracts/` 不再出现仅保留给 runner=None 类排除语义」，而 `.md:42` 原文含同一排除语义；(b) `.md` 头声明「机器可读正本 = .json」，留旧述会与改后 .json 自相矛盾。故按 S1–S3 语义同步 `.md`。`.md` 不在任何禁写清单内，且非任何测试的消费对象（已 grep 确认）。**如面-B leader 认为该镜像超出授权，可回退 `.md`（before/ 有快照），但届时验收 #2 会在 `.md` 上不通过。**
3. **`architecture_contract@1.json` 版本化（1.0.0→1.1.0 + changelog）**：任务 S1–S3 文本未显式要求版本号，但 rules-3 §六 要求契约变更含「版本号/变更内容/变更原因/影响范围」，验收 #5 亦要求四要素；E1 变更档 S1 行亦建议「1.0.0→1.1.0」。该文件无任何消费者测试钉版本（已 grep 确认），无回归风险。
4. **与公共 1.1.0 契约一致性**：本叶 `durable_min_set`（10 型，含 `part.text.delta`）与 `public/schema/prokaryon/event_envelope.schema.json` 1.1.0 `type.enum`（10 型：session.created/message.user/message.assistant/part.text/part.text.started/part.text.delta/part.text.ended/tool.call/tool.result/session.terminal）逐一对齐；双形互斥、delta 窗口合并、ended 后禁 delta、terminal 末条等不变量与公共 schema `x-lifecycle-invariants` 同口径。**未发现与公共契约不一致处**。措辞差异：公共 schema 将「生产事件集」表述为「durable_min_set 7 类 + started/ended，delta 同批由仅合成升为生产成员」；本叶把 delta 显式列入 `durable_min_set`（验收 #3 要求 started/ended/流式 delta 均在 durable_min_set），语义等价、无字段级冲突。
5. **E1 整体不闭合**：S4–S9（test_a1_model.py / execution.py / projector.py）属 E2；live 契约测试未跑。本叶仅交付模块内契约同步。

## 六、三段交接

- **(1) 工程过程**：读四锚（INDEX_f/face-spec/face-topology/face-tasks/face-checklist）+ E1 变更档 + 公共 1.1.0 → before 快照 → S1/S2/S3（+ .md 镜像）/S10/S14/S15 → JSON parse + drift + 红先证 + 消费者测试 → 证据落盘。
- **(2) 交接状态**：S1/S2/S3/S10(契约面)/S14/S15 `已闭合`；**E1 整体 `未闭合`**（E2 S4–S9 + live 待他人）；test_r15 版本断言漂移为**开放冲突**（owner R15/E2）。
- **(3) 最终结果**：6 项模块内契约同步完成并可复算（verify.txt / red_first.json / before-after 副本）；公共 `public/**` 零写入；其余禁止文件未触碰。
