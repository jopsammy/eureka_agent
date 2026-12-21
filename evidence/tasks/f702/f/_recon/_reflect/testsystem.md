# 测试体系形态调查：为什么「测试全绿」而产品离可落地巨大？

> **角色**：叶（测试体系形态调查叶）。只读分析，**未改任何代码 / 规则 / 锚点 / `public/` / `.eureka` / 既有 `test_reports` 文件**；唯一写入 = 本文件。未跑 dev、未起进程、未连端口。
> **元纪律**：已显式加载 `G0-zero-mask-meta-discipline-ritual`（别名 Zero/lelouch），按叶角色自查；本任务为单一可验收闭合（一份 findings），不向下委派（不造空壳层）。
> **证据源（只读）**：`test_reports/f702/f/_recon/**`（`SEM_GAP_vs_136.md` / `SEM_BASELINE_CONTRACT.md` / `audit_A..D` / `residual_inventory.md` / `release_calendar.md` / `prereg_draft.md` / `DISPATCH_LIST.md` / `3-01_3-09_status.md` / `3-03_backend_status.md` / `READINESS_INDEX.md` / `CROSS_FACE_HANDOFF.md`）、`test_reports/f702/f/_recon/_reflect/symptom_history.md` / `symptom_arbitration.md`、`test_reports/f702/f/button-audit-GUI-20261127T095228Z/BAD_BUTTONS.md`、`sem_GUI_stats.json`、`test_reports/f702/f/f1fix/**`、`test_reports/f702/f/_recon` 内 `sem_GUI.md`/`sem_bridge.md`/`sem_kernel.md`（**抽样**：只读合成件与统计，未逐条通读 36K/50K 正文）、`.opencode/rules/rules-MDLT.md`、`AGENTS.md §4.10/§4.13/§4.14`、`start_dev.py:4197-4244`、`.trae/documents/20261120_模块0_新核新桥看护机制落地.md`、`.trae/documents/20261120_模块0_dev链路全局恢复与启动面缺陷.md`、`.trae/documents/20261121_模块0_dev实例seed与历史加载.md`、`.trae/documents/20261127_模块3_Homura提示词自动起v2.md`、`.trae/documents/20261127_模块3_账本字段校核.md`。
> **判定值**：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`（不压扁）；本文件结论为**描述性诊断**，不是产品红绿判定。

---

## 〇、一句话主诊断

**测试体系缺的不是「更多用例」，而是「整机会话状态完整性」这一层（L4-G 黄金路径端到端 + 会话不变量套件 + 默认路径硬门）**：现有约 1900+ 单测/契约测试与 638 条元素级语义（每个按钮/协议帧）把「零件在受控条件下对不对」做到了相当密度，但**没有一个 run 把真核 + 真桥 + 真渲染 + 真 DB 同跑，走完「新建会话→发消息→看历史→触发裁决→桥存活→重启恢复」的真实用户旅程**，也没有把「一 session 一历史 / 一 session 一裁决中心 / 桥存活 / 重启映射不丢 / 一 session 一登记」钉成可自动红绿的**不变量**。于是元素级补绿可以无限增长，而产品在流程层断掉时仍「全绿」——因为断点落在**用例之间的接缝与序列、持久化与默认路径**上，正是这类测试的结构性盲区。

---

## 一、测试层次现状表（层 / 规模 / 证据 / 有无整机 e2e）

> 分层口径沿用 `AGENTS §4.10`（L0–L5）+ 人类活测。规模为**证据域读码/统计的近似量级**（非精确用例计数；见 §七 不确定项）。

| 层 | 定义 | 规模（近似证据） | 证据落点 | 有无「整机 e2e」 | 四值健康度（现状） |
|---|---|---|---|---|---|
| **L0 静态契约 / 类型 / 构建门** | typecheck、契约投影、打包门 | `typecheck_both.json`={node rc0, web rc0}；`build:unpack rc=0 143.2s`；`public/schema` 契约投影测试 | `test_reports/f702/pkg/typecheck_web_20261126/**`、`pkg/build05_stdgate/**`；`audit_A_gate.md §1.4` | 否（单门） | 真绿（1-01a 已解 TS6133，见 audit_A） |
| **L1 进程内单测** | 模块内纯逻辑单测 | 全仓 `test_*.py` / `*.test.ts(x)` 约 **1900+ 文件**（排除 node_modules/build 后逐模块统计：模块0≈389 / 模块i≈239 / 模块14≈413 / 模块8≈85 / 模块16≈40 / …） | `modules/<模块>/tests/**`、`modules/*/test_*.py` | 否 | 多数绿；但**含大量口径过时红**（见 §三-c） |
| **L2 跨进程契约** | schema 投影 / 事件帧 / 信封三值 | `event_envelope` 1.1.0、`sse_error_frame` 1.0.0/13 码闭集；`test_a1_model.py::byte_budget` 等 | `public/schema/prokaryon/**`、模块间契约测试 | 否（消费方 schema 钉死，非整机） | 契约真在；但**只钉单接口，不钉「接口×流程」** |
| **L3 真实进程集成** | 真子进程/main-process harness，逐点 | D1/D2/D3 = vitest main + 真核/桥；4-01 集成子集实跑得 **599 fail / 10 文件**（9 条 Homura 口径过时 + 1 条账本快照口径） | `test_reports/f702/livebackfill/l1..l5`、`docs 20261127_模块3_*` | **部分**：真进程，但**逐点/子集**，不是旅程 | 混合：真缺陷已修若干（A5/D1/adapter），但子集一跑就红（多为假红，§三-c） |
| **L4 全栈 e2e（元素级）** | 真 dev + 真桥 + 渲染（CDP/浏览器）逐按钮/逐帧 | GUI 176 条真机审计：**PASS 59 / FAIL 3 / BLOCKED 113 / UNDECIDABLE 1**；TUI/桥/核合计 638 语义 | `button-audit-GUI-20261127T095228Z/BAD_BUTTONS.md`、`sem_GUI_stats.json`、`sem_bridge.md`、`sem_kernel.md` | **否（元素级，非旅程）** | 元素级：462「绿」实为**静态读码+可定位测**（非人类签收、非 live 全绿）；真机 113 BLOCKED 因需真实回合/待决事件/委派 |
| **L4-G 全栈 e2e（黄金路径/整机旅程）** | 真核+真桥+真渲染+真 DB，走完整用户旅程 | **未发现存在**（最接近：F1 `full21` 21/21，但只覆盖「文本可见/settle 可达」，非旅程全链；S2GUI 为元素级浏览器审计） | `test_reports/f702/f/f1fix/**`、`f/s2gui/**` | **否——这就是缺口** | `BLOCKED`/`UNDECIDABLE`（无器械覆盖整机旅程） |
| **L5 故障注入** | 杀进程/注入 stall/断连/drift | 安全阀 4 阀（provider stall 注入）、C1 drift 注入、A5 自死锁、guardian 杀核/杀桥复活（隔离 24xxx/8xxx）、红队 50 案/36 点 | `b/b1`、`c/c1`、`a/a5*`、`test_reports/guardian_land/**`、`f702/red/cases.jsonl` | 否（逐机制注入） | 机制级 PASS，多处「注入/隔离」非默认路径（§三） |
| **H 人类活测** | 观感/体感/价值/座签 | 4-03 座签、f26 真人 UI、HSG 签收 | `test_reports/f702/release/**`（待建）、`f26/**` | 否（终验场） | 多数**未发生 / BLOCKED**（H1–H6 待在 `DISPATCH_LIST.md §二`） |

### 1.1 直接回答「有没有整机 golden-path 活测？」

**没有。** 证据域检索与 recon 文档中，**不存在任何单次 run** 同时满足「真核 + 真桥 + 真渲染（Electron/Cherry）+ 真 DB 同跑」并走完下列整条旅程：

> 新建会话 → 发消息（真模型回合）→ **打开历史可见** → 触发 governance 裁决卡（且只归本会话）→ 桥全程存活（默认路径、无回退 env）→ 重启后 mapping/历史仍在 → 恢复后可继续。

最接近的三个「像 e2e」的东西都差一层：

1. **F1 `full21`（21/21）**：证据为「主进程 app.log + 核真值双证据」，覆盖的是 **H1 文本可见 / H2 settle 可达率**，不含历史加载、裁决中心隔离、桥默认路径、重启恢复。`audit_D_render.md §1.2/§1.4`。
2. **S2 GUI 真机审计（176 按钮）**：真 dev + 浏览器，但**逐元素**，且 113/176 因「需真实模型回合 / 待决事件卡 / 委派集群数据」而 BLOCKED（`BAD_BUTTONS.md`）——即元素检查本身必须依赖「先有一个真实流程」才能跑。
3. **4-01 集成回归**：**设计为**跨面双通道回归（`release_calendar.md §二`），但当前 `BLOCKED(core_dependency)`；仅跑了 f42 子集就暴露 599 fail（多为假红），说明「集成层」尚未真正建立。

> 结论：缺的正是 **L4-G 整机旅程层**。638 元素级与 1900+ 单测都停在「零件」与「单接口」，没有「零件装配后整机跑一段真实人生」。

---

## 二、「638 元素级为何换不来可用」论证（带例子）

### 2.1 638 是什么、绿是什么

`SEM_GAP_vs_136.md`：**638 = GUI176 + TUI193 + 桥134 + 核135**；状态 **绿462 / 黄124 / 未测43 / 未实现9 / 红0**。其定义明确写着：**绿 = 「实现 + 有可定位测」，非人类签收**（§一注）；且枚举为「静态读码 + spec，未复跑」（§五边界）。

也就是说，**「462 绿」不是 462 次真实通过，而是 462 条被判定为「代码在、似乎有测」的语义条目**。真正在真机上跑元素的 GUI 审计结果完全不同量级：**176 条 → PASS 59 / FAIL 3 / BLOCKED 113 / UNDECIDABLE 1**（`BAD_BUTTONS.md §0`）。

### 2.2 元素级绿 ≠ 流程可用：三个具体例子

| 元素/机制级（绿或 PASS） | 整机流程实际断点 | 证据 |
|---|---|---|
| **历史加载组件**：`AgentSessionMessages` / `EurekaAgentService.getHistoryEnvelope` 的单测全绿（信封三值、404→fetch-error 逻辑正确） | **GUI 历史不加载**：Cherry `agents.db` 持久 `agent_session_id` 指向核 `rm_session` 已不存在的会话 → `GET /message` 404 → `fetch-error` banner + 空白（实测 46 行中 17/27 mapping 是陈旧指针；`session_messages` 表 0 行，本地 agent 消息 memory-only） | `_reflect/symptom_history.md §一/§二`；dev-68 日志 15:32:46-47 |
| **裁决卡组件**：`U6AdjudicationCenter` / `u6Adjudication` store / 过滤器的单测全绿 | **裁决中心跨 session 堆一起**：store 是全局单例，主路径（pull/push/持久化）产出的条目**不带 `channel_session_id`**，过滤器 `!e.channel_session_id || === sessionId` 把「无戳」当「所有会话可见」；去重竞态又不回填戳 → 每个会话都看到全部无戳条目 | `_reflect/symptom_arbitration.md §一/§链路表` |
| **桥代码 + guardian 单测**：`test_kernel_guardian_prokaryon.py`(16) / `test_u0_bridge_standalone_detach.py`(17) / `test_start_dev_guardian_ensure.py`(9) 合计 106 passed；隔离环境杀核/杀桥复活测试 PASS | **桥永不在线**：`start_dev` 默认路径 = 「探测→拉起 `u0_bridge_standalone`→attach-only」，**standalone 不可用即 fail-loud、不回落**；运维只能靠 `EUREKA_LEGACY_BRIDGE_GUARD=1` 回退到栈内 supervisor 才起得来。文档自承「全量 `start_dev` shared-attach 端到端未执行」 | `start_dev.py:4199-4244`；`20261120_模块0_新核新桥看护机制落地.md §2.2/§5.4` |

### 2.3 为什么元素级结构性抓不到

- **元素检查测的是「单点函数在给定输入下的输出」**；三大症状都是 **序列/状态/持久化/默认路径** 问题：陈旧指针跨存储代际、全局 store 的分区键缺失、启动默认路径与回退 env 的差别。它们不在任何单个元素的输入域里。
- **更糟的是测试把 bug 写成了 expected**：`U6AdjudicationCenter.test.tsx`（E26-2）刻意造无戳条目并断言「无戳在所有会话都显示」；`getHistoryEnvelope.test.ts` 把 mapping 与核拉取都 mock 成 200/500，从不构造「mapping 指向的 id 在真核不存在」的真实态；`SessionService` 用 `:memory:` 自造「mapping 与核同代匹配」。见 `symptom_arbitration.md §测试盲区`、`symptom_history.md §三`。
- **粒度用错了地方**：`SEM_GAP` 已量化——136 行为剧本「live 覆盖仅 28/136」（`3-01_3-09_status.md §1.1-1-3`：`behavioral_total=136 / execution_covered=28 / uncovered=108`），而 638 元素级「净增 433 是 136 未覆盖」。资源投向「把 433 个元素点补绿」，而不是「把 136 条或一条整机旅程真正 live 化」，是本末倒置。

> 一句话：**638 回答的是「零件清单是否齐全、单个零件能否按规格动作」，产品可用问的是「这堆零件装起来、加满油、走一段真实路会不会散架」。前者补到 100% 也不会自动回答后者。**

---

## 三、假绿机制盘点（回退 env / mock / 口径过时）

> 「假绿」此处指**证据层显示绿/PASS，但不能代表默认产品路径真实可用**。分三类，各带证据与量级。

### 3.1 三类总表

| 类别 | 机制 | 证据（file/line 或文档） | 量级（可点数） | 对「可用」的掩盖方式 |
|---|---|---|---|---|
| **(a) 回退 env** | 用环境开关/参数把「默认失败路径」绕成「旧路径可用」 | `EUREKA_LEGACY_BRIDGE_GUARD=1` / `--legacy-bridge-guard`（`start_dev.py:4199-4244`；`20261120…看护机制落地.md §2.2`）；`EUREKA_KERNEL_BACKEND` / `--legacy-kernel`；`EUREKA_SUBMISSION_LEDGER_PATH`（隔离账本）、`EUREKA_KERNEL_WRITE_LAG_MS_MAX`（缓解 lag）、`__eureka_subtree_legacy_bfs`（旧 BFS）、`EUREKA_TASK_ASYNC_DEFAULT=0`（同步臂） | **≥6 个**可点名的回退/隔离开关（上述）；桥默认路径 1 个是「主线级」回退 | 测试/活测在回退 env 下绿，**默认路径仍坏**；交付时未强制「unset 回退 env 后仍绿」 |
| **(b) mock 桥/核/DB** | 用替身替代真实依赖 | `laneF` **fake-kernel** 剖面（R-4-b 冷首调 4.7ms）vs 真核 641ms/602ms（`audit_B_core.md` ④）；D1/D2/D3 = **main-process harness** 非 Electron（⑤/§4-6）；D5 = **事件流等效到 store**，非 Electron DOM（§4-1）；历史/裁决单测 mock mapping/fetch/db/store（`symptom_*.md`） | 面-B 22 点中 **19 点**为「机制级 / live 等效 / 注入，待独立复核」；D5 只到 store；`laneF` 是明确「不是 e2e」的 fake 剖面 | 「机制 PASS / live 等效」被收口口径表述为「闭合」，掩盖「最后一跳真实 UI/真核」缺失 |
| **(c) 口径过时** | 测试断言没跟上有意变更，或快照拼接错时点 | **4-01 子集 599 fail / 10 文件**：9 条 Homura prompt 测试（prompt 于 2026-11-19 已改 v2，测试仍断言 S3a 时代 v1）；1 条 `submission_store` 测试（拿 17:58 旧快照 vs 22:02 新账本全投影比，属快照拼接错）；f29 索引 oracle 仍以 `sessions.index.jsonl` 为基线而实况已迁 `.db`；`residual_inventory` 3-09 行沿用旧 spec v6 口径（WP2/4/5 已闭合却记未闭合） | 单次 4-01 子集：**599 fail / 10 文件，其中 ≥9 文件为假红**；f29 至少 3 个静态 oracle 会因 jsonl→db 直接红；`residual_inventory` 1 处旧口径 | 「一跑就红」被误读为产品红/质量差，或反向——「测试没红」被当成产品对（口径没覆盖真实变更语义） |

### 3.2 三类各一句结论

- **(a) 回退 env**：默认路径（尤其桥 standalone-attach、账本隔离、异步默认臂）在真实使用中经常跑不通，靠 env/参数回退才可用；**测试纪律未要求「无回退 env 的默认路径必须绿」**，故回退路径被当成交付可用路径。
- **(b) mock 桥/核/DB**：大量「闭合」建立在 main-process harness、事件流等效、fake-kernel、mock mapping/store 之上，**真实 UI 最后一跳（Electron DOM）与真核冷路径反复被标成「待独立复核/accepted residual」而不是钉死**。
- **(c) 口径过时**：4-01 子集「一跑就炸」主要是**假红**（Homura prompt v2、账本快照、索引 jsonl→db），说明测试与产品变更之间**没有版本/指纹联动**；这类红既浪费诊断力，又掩盖真红。

---

## 四、缺失的「会话状态完整性不变量」清单

> 不变量 = 「无论怎么操作/重启，都必须恒成立的断言」。下面每条都问：**有没有测试把它钉死？** 现状：**基本没有**（除零散的机制测试）。

| # | 不变量 | 应有语义 | 现有测试能否钉死？ | 证据 |
|---|---|---|---|---|
| INV-1 | **一 session 一历史** | 打开某 session → 历史要么如实加载出该 session 的消息，要么显式「核侧已不存在」；**不能静默空/错误 banner 且无限重试** | **否**。单测 mock mapping/fetch，无「跨存储代际陈旧指针」用例 | `symptom_history.md §三`（5 条盲区） |
| INV-2 | **一 session 一裁决中心** | 任一会话的裁决中心**只显示归属本会话**的 pending；无归属键的条目进显式「孤儿/未归属」桶，**不得全会话可见** | **否，且测试把 bug 当 expected** | `symptom_arbitration.md §测试盲区`（E26-2 断言无戳全显示） |
| INV-3 | **桥存活（默认路径）** | 不设任何回退 env 时，`start_dev` 默认路径能拉起并保持健康桥（含写平面，非只看 `/healthz` 200） | **否**。有隔离杀进程复活测试，但默认 shared-attach 全量 e2e 未跑；默认失败即 fail-loud | `20261120…看护机制落地.md §5.4`；`start_dev.py:4203-4244` |
| INV-4 | **重启后 mapping 不丢** | 重启核/桥/Cherry 后，cherry session ↔ kernel session 映射、历史、登记仍一致；陈旧 mapping 被标记而非反复 404 | **否**。只在 `:memory:` 自造同代数据；无跨代/重启持久化验证 | `symptom_history.md §三-3`；`3-09_status §2.2`（`sessions.index.db` 5341 行、3264 未命名、`parent_session_id` 非空=0） |
| INV-5 | **一 session 一登记** | 每个核 `session.created` 都在 Cherry 登记（K2C=0）；无幽灵/孤儿 | **否（K2C 是对账口径，非自动测试）**。`AGENTS §4.14` 定义「K2C 应为 0」，但靠人工/blackbox 对账；实测有「出生-登记缺口」（WP9：核 46→新增 2，Cherry 46→46） | `AGENTS §4.14`；`symptom_history.md §四-3` |
| INV-6 | **一 session 一终止 / 无孤儿** | 父停止→子在途中断；进程级硬崩溃也无孤儿 | **部分**。B4 场景内 daemon 覆盖，**进程级硬崩溃孤儿仍开**（`audit_C_capability.md` R-C） | `audit_C_capability.md §三` |
| INV-7 | **池有界** | `_sessions` 与 `aep/pool.sessions` 都随终态收敛，不单调增长 | **部分/未闭合**。B9 只覆盖 `_sessions`，`aep/pool.sessions` 第二增长路径**未闭合且从终表丢失** | `audit_B_core.md §5-1` |

> 结论：**7 条里没有一条以「会话不变量套件」的形式被自动钉死**；INV-1/2/4/5 直接对应三大症状，正是缺口核心。

---

## 五、「默认路径必须绿」硬门：规则原文 vs 实践差距

### 5.1 规则原文（现状）

- **`.opencode/rules/rules-MDLT.md`**：定义适用范围、四值（PASS/FAIL/BLOCKED/UNDECIDABLE）、唯一入口（`test_entry_adapter.py`）、四阶段 P0–P3、manifest 字段、红先证、器械自检、时间墙/资源门。**全文没有任何条款要求「默认路径（无回退 env）必须绿才算过」**，也没有禁止在测试/活测中使用 `EUREKA_LEGACY_*` 一类回退开关。
- **`AGENTS.md §4.10`**：L0–L5 分层 + 三硬约束（契约级测试、权限在真实核运行期求值、饱和定义）。**未含默认路径硬门**。
- **`AGENTS.md §4.13`**：双通道闸门、判定值冻结、唯一入口、新事物驱动、真实 provider 固定 `deepseek-flash`。**未含默认路径硬门**。
- **唯一接近的不变量**：`AGENTS §4.14`「K2C 应为 0」（出生-登记），但它是**对账口径**，明确「落地后由 blackbox 自动执行」，**不是每个 run 的硬门**。

### 5.2 实践差距

| 规则侧 | 实践侧 | 差距 |
|---|---|---|
| 只要求「判定值不压扁 + 证据自检」 | 活测/证据常带 `EUREKA_LEGACY_BRIDGE_GUARD=1`、`EUREKA_SUBMISSION_LEDGER_PATH`、`EUREKA_KERNEL_WRITE_LAG_MS_MAX`、`__eureka_subtree_legacy_bfs` 等回退/隔离 env | **无「clean env」执行档位**；回退路径绿 = 证据绿 |
| 未定义「默认路径」概念 | 桥默认 `standalone-attach` 失败即 fail-loud；运维回退 `legacy-stack` 才可用 | **默认路径坏可被回退 env 长期掩盖** |
| accepted residual 合法（人类可接受残余） | R-4-c 602ms、R-9 纯长 +71%、D5 非 DOM、B9 pool 未闭合等被接受 | accepted residual **未被要求「至少有一条默认路径不依赖回退 env」兜底** |
| K2C=0 是口径 | 实测存在出生-登记缺口 | **口径未升级为自动硬门** |

> **结论**：规则**允许带回退 env 交付**——没有任何条文把「unset 全部回退/隔离 env，默认路径仍绿」设为 go/no-go。因此「测试全绿」完全可以是「回退模式下全绿」，与用户实际默认路径无关。这是产品「绿而不可用」的**制度级缺口**。

---

## 六、C 段（测试体系增强方案）初步建议

> 只给方向与层次，不写实现、不改规则。按「补哪一层」组织，优先级从高到低。

### 6.1 必补：L4-G 整机黄金路径 e2e（最高优先）

- **一个 run 走完整旅程**：真核 + 真桥 + 真 Cherry 渲染 + 真 DB；步骤固定为「新建会话 → 发一条真模型消息 → 打开历史可见 → 触发一张 governance 裁决卡（验只归本会话）→ 桥 `/healthz`+写平面存活 → 重启核/桥/Cherry → mapping/历史仍在 → 恢复后可继续发」。
- **判定**：全程 `PASS` 才算过；任一环 `BLOCKED`/`UNDECIDABLE` 不得记产品绿；以 `test_entry_adapter.py` 为唯一入口、run-scoped 证据。
- **为什么是它**：它一次性覆盖 §二 三大症状与 §四 INV-1/2/3/4/5，是「零件→整机」的唯一桥。

### 6.2 必补：会话状态不变量套件（INV-1..5）

- 把 §四 每条不变量变成一个**独立、可自动红绿、且能红（red-first）**的用例：
  - INV-1 一 session 一历史：构造「mapping 指向死核」→ 期望显式 `session-gone` 而非无限 `fetch-error`。
  - INV-2 一 session 一裁决中心：构造多会话 pending（含无戳条目）→ 期望只在本会话可见 / 无戳进孤儿桶。
  - INV-4 重启持久化：重启前后 mapping/历史/登记三方对账。
  - INV-5 一 session 一登记：`session.created` vs Cherry 登记差分为 0（K2C 升级为自动断言）。
- **关键**：用例必须**跑真实数据/真实路径**，不得再 mock 掉 mapping/fetch/db/store 的主路径（否则重蹈 §三-b）。

### 6.3 必补：默认路径硬门（clean-env gate）

- 设一个**专用 job**：`unset` 所有 `EUREKA_LEGACY_*` / 隔离 / 缓解 env，只保留真实 provider key，跑 6.1 的黄金路径 + 关键 L3/L4 套件；**此 job 绿才算「默认路径绿」**。
- 回退 env 只允许用于**分诊/排障**，**不得作为交付绿证据**。
- 在 go/no-go 里加一句可断言判据：`default_path_green = (golden_path_run with no fallback env) == PASS`。

### 6.4 必补：多会话隔离测试

- N 个并发会话：历史互不串、裁决卡只归本会话、池不串、登记不串；专门针对 §二-2 与 INV-2。

### 6.5 必补：重启/持久化测试

- 覆盖「核重启（会话面不可逆）」「桥重启（可逆）」「Cherry 重启」三种；验证 mapping/历史/登记/命名回填在重启后一致，陈旧指针被标记并自愈（§四 INV-4）。

### 6.6 治理性：反 mock 审计 + 陈旧 oracle 卫生

- **反 mock 审计**：凡标「e2e/live」的证据，必须标注它 mock 了什么（桥/核/DB/渲染）；每个关键流程至少一条**非 mock twin**。
- **陈旧 oracle 卫生**：给测试与它断言的产品制品建**指纹/版本联动**（如 prompt 版本 hash、索引存储类型），产品有意变更时**自动把旧断言标为 stale**，而不是让 4-01 一跑 599 假红或静默假绿。对齐 §三-c。

### 6.7 优先级与依赖（粗）

```
P0: 6.3 clean-env gate（先量出默认路径真实红绿）
P0: 6.1 L4-G 黄金路径 e2e（哪怕先只覆盖「发消息→历史→桥存活」）
P1: 6.2 会话不变量套件（INV-1/2/4/5，red-first）
P1: 6.5 重启持久化
P2: 6.4 多会话隔离
P2: 6.6 反 mock 审计 + 陈旧 oracle 卫生
```

---

## 七、不确定项（显式标注，不凑结论）

1. **「1900+ 测试文件」为近似量级**：按模块排除 `node_modules/dist/build/target/.venv/__pycache__` 统计；未含根 `tests/`、`tools/` 的全部文件，且部分模块测试目录可能含生成物。**非精确用例计数**。
2. **回退 env 的「占比」未量化**：我只能点名 ≥6 个回退/隔离开关与其文档，**没有统计「多少 run 用了回退 env」**（需聚合 run 元数据 / 启动命令，本轮只读未做）。故 §三-a 的「量级」是「可点数」，不是百分比。
3. **三大症状证据来自任务背景 + `_reflect/symptom_*.md` 兄弟件**：历史与裁决我有逐环 file:line 根因件；桥「默认路径坏」有 `start_dev.py` 与 20261120 文档，但**没有单篇文档同时命名三症状**。我未起 dev 复现，结论为**静态/证据域**判定。
4. **`sem_GUI.md` / `sem_bridge.md`（36K）/ `sem_kernel.md`（50K）/ `sem_TUI.md` 未逐条通读**：只读 `SEM_GAP_vs_136.md` 合成 + `sem_GUI_stats.json` + GUI 真机 `BAD_BUTTONS.md`。§一/§二 的 638 数字取自合成件，**抽样非全文**。
5. **「4-01 子集 599/10」的完整 run 报告未定位**：来自 `20261127_模块3_Homura…v2.md` 与 `20261127_模块3_账本字段校核…` 的引用；未见单一 `4-01` 总报告（可能未落或在他处）。
6. **「无整机 golden-path 活测」是「未发现」而非「证明不存在」**：基于证据域与 recon 文档检索；不排除存在未落 recon 的私有 run。若后续发现，请以该 run 证据覆盖本结论。
7. **F1 `full21` 的「真渲染」程度**：`audit_D_render.md` 称其为主进程 app.log + 核真值双证据；是否含真 Electron DOM 未在本次逐字确认（D5 明确只到 store）。我按「文本可达，非完整旅程」处理。

---

## 八、三段交接（强制）

### (1) 工程过程
1. 显式加载 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch），读 leaf 参考，判定保持叶（单一可验收闭合）。
2. 只读 `test_reports/f702/f/_recon/**` 全部关键件：SEM 合成/契约、audit_A–D、residual_inventory、release_calendar、prereg_draft、DISPATCH_LIST、3-01/3-09、3-03、READINESS、CROSS_FACE_HANDOFF。
3. 只读兄弟诊断件 `_reflect/symptom_history.md` / `symptom_arbitration.md`，取其逐环根因与测试盲区。
4. 读 GUI 真机审计 `BAD_BUTTONS.md`（PASS59/FAIL3/BLOCKED113/UNDEC1）与 `sem_GUI_stats.json`。
5. 读规则原文（`rules-MDLT.md`、`AGENTS §4.10/§4.13/§4.14`）确认「默认路径硬门缺失」。
6. 读 `start_dev.py:4197-4244` 与 `20261120_模块0_新核新桥看护机制落地.md` 确认桥默认/回退双路。
7. 读 `20261121_模块0_dev实例seed与历史加载.md`、`20261127_模块3_Homura…v2.md`、`20261127_模块3_账本字段校核…` 确认历史症状与 4-01 假红口径。
8. 逐模块统计测试文件量级（排除 node_modules 等）。

### (2) 交接状态
- **已闭合（诊断面）**：本叶闭合 = 「测试层次表 + 638 元素级论证 + 假绿三类 + 缺失不变量 + 默认路径硬门差距 + C 段建议」。三值状态 = **已闭合（诊断面）**；诊断本身**待独立复核**（本叶 owner ≠ 验证者）。
- **未闭合 / 不确定**：§七 1–7；「是否存在未落 recon 的整机 run」不可判定；回退 env 占比未量化。

### (3) 最终结果
- 产物：本文件 `test_reports/f702/f/_recon/_reflect/testsystem.md`。
- 主诊断：缺 **L4-G 整机黄金路径 e2e + 会话不变量套件 + clean-env 默认路径硬门** 这一层。
- 假绿三类结论：回退 env（默认路径靠回退才可用）、mock 桥/核/DB（最后一跳真实 UI/真核缺失）、口径过时（4-01 子集 599 假红）。
- 建议补层：整机 golden-path e2e / 会话不变量 / 默认路径硬门 / 多会话隔离 / 重启持久化 / 反 mock 审计 + 陈旧 oracle 卫生。
- 回退点：本叶仅新建本文件；回退 = 删除本文件，无其他副作用。

---

## 九、自检（本叶）

- [x] 只读：未改产品码 / `public/` / `.eureka` / 四锚 / 既有 `test_reports` 文件；唯一写入 = 本文件。
- [x] 未起 dev / 未起进程 / 未连端口 / 未跑 pytest/vitest/playwright。
- [x] 未把 `BLOCKED`/`UNDECIDABLE` 写成 PASS/绿；未把「机制级/等效/注入」写成技术全绿。
- [x] 大文件抽样已标注（`sem_bridge/sem_kernel/sem_TUI` 未逐条通读）。
- [x] 不确定项显式登记（§七），未省略。
- [x] 三段交接齐（§八）。
